import os
import time
import logging
from fastapi import HTTPException
from google import genai
from google.genai.errors import APIError, ClientError
from dotenv import load_dotenv

from app.core.config import settings

logger = logging.getLogger(__name__)

# Max retries and backoff settings for 429 rate-limit errors
_MAX_RETRIES = 5
_INITIAL_BACKOFF = 10   # seconds
_BACKOFF_MULTIPLIER = 2


def _is_rate_limit_error(err_msg: str) -> bool:
    return "429" in err_msg or "resource_exhausted" in err_msg.lower()

def _is_transient_error(err_msg: str, exc: Exception) -> bool:
    err_str = f"{type(exc).__name__}: {str(exc)} {err_msg}".lower()
    return (
        "429" in err_str
        or "resource_exhausted" in err_str
        or "10053" in err_str
        or "connection" in err_str
        or "timeout" in err_str
        or "readerror" in err_str
        or "connecterror" in err_str
        or "abort" in err_str
        or "reset" in err_str
    )


def _embed_with_retry(client, model_name: str, contents, operation_name: str):
    """
    Call client.models.embed_content with exponential backoff on transient network or 429 errors.
    """
    backoff = _INITIAL_BACKOFF
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            return client.models.embed_content(
                model=model_name,
                contents=contents
            )
        except (ClientError, APIError) as e:
            err_msg = str(e)
            if _is_rate_limit_error(err_msg):
                if attempt == _MAX_RETRIES:
                    raise HTTPException(
                        status_code=429,
                        detail=(
                            f"Gemini API rate limit exceeded after {_MAX_RETRIES} retries. "
                            "Please wait a moment and try again."
                        )
                    )
                logger.warning(
                    f"[{operation_name}] Rate limited (attempt {attempt}/{_MAX_RETRIES}). "
                    f"Retrying in {backoff}s..."
                )
                time.sleep(backoff)
                backoff *= _BACKOFF_MULTIPLIER
            elif "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid Gemini API key. Please check your GEMINI_API_KEY in the .env file."
                )
            else:
                if attempt < _MAX_RETRIES and _is_transient_error(err_msg, e):
                    logger.warning(
                        f"[{operation_name}] Transient API error: {err_msg} (attempt {attempt}/{_MAX_RETRIES}). "
                        f"Retrying in {backoff}s..."
                    )
                    time.sleep(backoff)
                    backoff *= _BACKOFF_MULTIPLIER
                else:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Gemini API Embedding Error: {err_msg}"
                    )
        except HTTPException:
            raise
        except Exception as e:
            err_msg = str(e)
            if attempt < _MAX_RETRIES and _is_transient_error(err_msg, e):
                logger.warning(
                    f"[{operation_name}] Transient network error: {err_msg} (attempt {attempt}/{_MAX_RETRIES}). "
                    f"Retrying in {backoff}s..."
                )
                time.sleep(backoff)
                backoff *= _BACKOFF_MULTIPLIER
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Embedding error: {str(e)}"
                )


class EmbeddingService:
    """
    Service responsible for generating embeddings
    using Google's Gemini embedding model.
    Includes automatic exponential backoff retry logic for 429 rate-limit errors.
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        load_dotenv(override=True)
        api_key = os.getenv("GEMINI_API_KEY", settings.gemini_api_key)
        if not api_key or api_key == "your_gemini_api_key_here":
            raise HTTPException(
                status_code=400,
                detail="GEMINI_API_KEY is not configured. Please set your Gemini API key in the .env file."
            )
        self._client = genai.Client(api_key=api_key)
        return self._client

    def _resolve_model_name(self) -> str:
        model_name = os.getenv("GEMINI_EMBEDDING_MODEL", settings.gemini_embedding_model)
        if not model_name.startswith("models/"):
            model_name = f"models/{model_name}"
        return model_name

    def embed_text(self, text: str) -> list[float]:
        """
        Generate an embedding for a single piece of text.
        Retries automatically on 429 rate-limit errors.
        """
        client = self._get_client()
        model_name = self._resolve_model_name()
        response = _embed_with_retry(client, model_name, text, "embed_text")
        return response.embeddings[0].values

    def embed_documents(
        self,
        documents: list[str],
        batch_size: int = 20
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple documents in batches.
        Uses a smaller default batch size (20) to stay within free-tier rate limits,
        and retries each batch automatically on 429 errors with exponential backoff.
        """
        if not documents:
            return []

        client = self._get_client()
        model_name = self._resolve_model_name()

        all_embeddings = []
        total_batches = (len(documents) + batch_size - 1) // batch_size

        for batch_index, i in enumerate(range(0, len(documents), batch_size), start=1):
            batch = documents[i : i + batch_size]
            logger.info(f"Embedding batch {batch_index}/{total_batches} ({len(batch)} chunks)...")

            response = _embed_with_retry(
                client, model_name, batch,
                f"embed_documents batch {batch_index}/{total_batches}"
            )
            for emb in response.embeddings:
                all_embeddings.append(emb.values)

            # Small inter-batch pause to respect free-tier RPM limits
            if batch_index < total_batches:
                time.sleep(1)

        return all_embeddings
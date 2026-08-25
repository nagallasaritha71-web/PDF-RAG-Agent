import logging
import os
import time
from dotenv import load_dotenv
from fastapi import HTTPException
from google import genai
from google.genai.errors import APIError, ClientError

from app.core.config import settings
from app.prompts.rag_prompt import RAG_PROMPT
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)

_MAX_RETRIES = 5
_INITIAL_BACKOFF = 3


def _generate_with_retry(client, model_name: str, contents: str):
    backoff = _INITIAL_BACKOFF
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            return client.models.generate_content(
                model=model_name,
                contents=contents
            )
        except (ClientError, APIError) as e:
            err_msg = str(e)
            if attempt < _MAX_RETRIES and ("429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "503" in err_msg or "UNAVAILABLE" in err_msg):
                logger.warning(f"Rate limited or unavailable during generate_content. Retrying in {backoff}s...")
                time.sleep(backoff)
                backoff *= 2
            else:
                raise HTTPException(status_code=400, detail=f"Gemini LLM Error: {err_msg}")
        except HTTPException:
            raise
        except Exception as e:
            err_msg = str(e)
            if attempt < _MAX_RETRIES:
                logger.warning(f"Transient error during generate_content: {err_msg}. Retrying in {backoff}s...")
                time.sleep(backoff)
                backoff *= 2
            else:
                raise HTTPException(status_code=500, detail=f"LLM Generation Error: {err_msg}")


class RAGService:

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_service = VectorService()
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        load_dotenv(override=True)
        api_key = os.getenv("GEMINI_API_KEY", settings.gemini_api_key)
        if not api_key or api_key == "your_gemini_api_key_here":
            raise HTTPException(
                status_code=400,
                detail="GEMINI_API_KEY is not configured in .env file."
            )
        self._client = genai.Client(api_key=api_key)
        return self._client


    def ask(self, question: str):

        # 1. Convert question into embedding
        question_embedding = (
            self.embedding_service.embed_text(question)
        )

        # 2. Search similar chunks
        results = self.vector_service.search(
            query_embedding=question_embedding,
            top_k=settings.top_k
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        if not documents:
            return {
                "answer": (
                    "I could not find relevant information "
                    "in the uploaded documents."
                ),
                "sources": []
            }

        # 3. Build context
        context_parts = []

        for index, document in enumerate(documents):

            metadata = metadatas[index]

            context_parts.append(
                f"""
Document: {metadata['document']}
Page: {metadata['page']}

Content:
{document}
"""
            )

        context = "\n\n".join(context_parts)

        # 4. Build RAG prompt
        prompt = RAG_PROMPT.format(
            context=context,
            question=question
        )

        client = self._get_client()
        model_name = os.getenv("GEMINI_LLM_MODEL", settings.gemini_llm_model)
        response = _generate_with_retry(client, model_name, prompt)

        # 6. Prepare sources
        sources = []

        for index, document in enumerate(documents):

            metadata = metadatas[index]

            sources.append({
                "document": metadata["document"],
                "page": metadata["page"],
                "content": document
            })

        return {
            "answer": response.text,
            "sources": sources
        }
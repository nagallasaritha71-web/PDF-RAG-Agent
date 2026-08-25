import os
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import (
    QuestionRequest,
    QuestionResponse,
    UploadResponse
)

from app.services.pdf_service import PDFService
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService


router = APIRouter()

pdf_service = PDFService()
embedding_service = EmbeddingService()
vector_service = VectorService()
rag_service = RAGService()

PDF_DIRECTORY = "./data/pdfs"

os.makedirs(PDF_DIRECTORY, exist_ok=True)


@router.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "PDF RAG QA Agent"
    }


@router.post(
    "/upload",
    response_model=UploadResponse
)
def upload_pdf(
    file: UploadFile = File(...)
):
    try:
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported."
            )

        file_path = os.path.join(
            PDF_DIRECTORY,
            file.filename
        )

        content = file.file.read()

        with open(file_path, "wb") as output_file:
            output_file.write(content)

        chunks = pdf_service.create_chunks(
            pdf_path=file_path,
            filename=file.filename
        )

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in PDF."
            )

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        metadatas = [
            chunk["metadata"]
            for chunk in chunks
        ]

        embeddings = (
            embedding_service.embed_documents(texts)
        )

        ids = [
            str(uuid.uuid4())
            for _ in chunks
        ]

        vector_service.add_documents(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )

        return {
            "filename": file.filename,
            "chunks_created": len(chunks),
            "message": "PDF uploaded and indexed successfully."
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process PDF: {str(exc)}"
        )


@router.post(
    "/ask",
    response_model=QuestionResponse
)
def ask_question(
    request: QuestionRequest
):

    try:

        result = rag_service.ask(
            request.question
        )

        return result

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root():

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["message"] == (
        "PDF RAG QA Agent is running"
    )


def test_health():

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_pdf_service_chunk_text():
    from app.services.pdf_service import PDFService

    pdf_service = PDFService()
    chunks = pdf_service.chunk_text("Hello world!", chunk_size=5, overlap=2)
    assert len(chunks) > 0
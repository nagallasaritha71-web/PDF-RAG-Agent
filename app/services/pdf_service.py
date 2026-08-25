from typing import List
import pypdf
from app.core.config import settings


class PDFService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extract all text content from a PDF file."""
        reader = pypdf.PdfReader(file_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    @staticmethod
    def chunk_text(text: str, chunk_size: int = settings.chunk_size, overlap: int = settings.chunk_overlap) -> List[str]:
        """Split raw text into overlapping chunks."""
        chunks = []
        start = 0
        text_length = len(text)
        step = max(1, chunk_size - overlap)

        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start += step

        return chunks

    def create_chunks(self, pdf_path: str, filename: str) -> List[dict]:
        """Extract text page by page and split into chunks with metadata."""
        reader = pypdf.PdfReader(pdf_path)
        chunks = []

        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if not text:
                continue

            page_chunks = self.chunk_text(text)

            for chunk in page_chunks:
                chunks.append({
                    "text": chunk,
                    "metadata": {
                        "document": filename,
                        "page": page_num
                    }
                })

        return chunks


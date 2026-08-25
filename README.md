# PDF RAG QA Agent

A Retrieval-Augmented Generation (RAG) based Question Answering Agent that allows users to upload PDF documents and ask questions about their content.

The application extracts text from PDFs, splits the text into chunks, generates embeddings using Google's Gemini embedding model, stores the embeddings in ChromaDB, retrieves relevant chunks for a user question, and uses Gemini LLM to generate a grounded answer.

## Project Overview

The application follows this RAG pipeline:

```text
PDF Upload
    ↓
Extract PDF Text
    ↓
Chunking
    ↓
Gemini Embeddings
    ↓
ChromaDB Vector Storage
    ↓
User Question
    ↓
Question Embedding
    ↓
Similarity Search
    ↓
Relevant PDF Chunks
    ↓
RAG Prompt
    ↓
Gemini LLM
    ↓
Final Answer
```

## Technology Stack

| Technology               | Purpose                     |
| ------------------------ | --------------------------- |
| Python                   | Application development     |
| FastAPI                  | REST API framework          |
| Google Gemini            | Embeddings and LLM          |
| ChromaDB                 | Vector database             |
| PyMuPDF                  | PDF text extraction         |
| LangChain Text Splitters | Text chunking               |
| Pydantic                 | Request/response validation |
| Uvicorn                  | Application server          |
| Pytest                   | Testing                     |

## Project Structure

```text
pdf-rag-qa-agent/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── pdf_service.py
│   │   ├── embedding_service.py
│   │   ├── vector_service.py
│   │   └── rag_service.py
│   │
│   └── prompts/
│       ├── __init__.py
│       └── rag_prompt.py
│
├── data/
│   ├── pdfs/
│   │   └── .gitkeep
│   │
│   └── chroma/
│       └── .gitkeep
│
├── tests/
│   └── test_api.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run.py
```

## Prerequisites

Make sure you have the following installed:

* Python 3.10+
* pip
* Google Gemini API key

Check Python:

```powershell
python --version
```

Check pip:

```powershell
pip --version
```

## Create Virtual Environment

From the project root:

```powershell
python -m venv venv
```

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

You should see:

```text
(venv) PS C:\...\pdf-rag-qa-agent>
```

## Install Dependencies

Install all required Python packages:

```powershell
pip install -r requirements.txt
```

## Configure Environment Variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key_here

GEMINI_LLM_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001

CHROMA_PATH=./data/chroma

CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K=5
```

Replace:

```text
your_gemini_api_key_here
```

with your actual Gemini API key.

**Never commit your `.env` file to Git.**

## Run the Application

From the project root:

```powershell
python run.py
```

The application will start at:

```text
http://127.0.0.1:8000
```

## Swagger API Documentation

FastAPI automatically provides Swagger documentation.

Open:

```text
http://127.0.0.1:8000/docs
```

You can test all APIs directly from Swagger UI.

## API Endpoints

### 1. Health Check

```text
GET /api/health
```

Example response:

```json
{
    "status": "healthy",
    "service": "PDF RAG QA Agent"
}
```

### 2. Upload PDF

```text
POST /api/upload
```

Upload a PDF using the `file` field.

Example response:

```json
{
    "filename": "sample.pdf",
    "chunks_created": 25,
    "message": "PDF uploaded and indexed successfully."
}
```

The upload process is:

```text
PDF
 ↓
PyMuPDF
 ↓
Extract Text
 ↓
Chunking
 ↓
Gemini Embeddings
 ↓
ChromaDB
```

### 3. Ask Question

```text
POST /api/ask
```

Request:

```json
{
    "question": "What is the main purpose of this document?"
}
```

Example response:

```json
{
    "answer": "The document explains...",
    "sources": [
        {
            "document": "sample.pdf",
            "page": 2,
            "content": "Relevant text from the document..."
        }
    ]
}
```

## RAG Process

### Step 1: Upload PDF

The user uploads a PDF through:

```text
POST /api/upload
```

The PDF is saved in:

```text
data/pdfs/
```

### Step 2: Extract Text

PyMuPDF reads the PDF and extracts text page by page.

```text
Page 1 → Extracted text
Page 2 → Extracted text
Page 3 → Extracted text
```

### Step 3: Chunking

Large text is divided into smaller chunks.

```text
Document
    |
    ├── Chunk 1
    ├── Chunk 2
    ├── Chunk 3
    └── Chunk 4
```

The application uses:

```text
Chunk Size    = 1000
Chunk Overlap = 200
```

### Step 4: Generate Embeddings

Each chunk is converted into a numerical vector using the Gemini embedding model.

Conceptually:

```text
"Python is a programming language"
                ↓
        Embedding Model
                ↓
[0.12, -0.45, 0.73, ...]
```

### Step 5: Store in ChromaDB

The following information is stored:

```text
Chunk Text
    +
Embedding
    +
Document Name
    +
Page Number
    +
Chunk Number
```

The persistent ChromaDB data is stored in:

```text
data/chroma/
```

### Step 6: User Asks a Question

Example:

```text
What is Python used for?
```

The question is converted into an embedding:

```text
Question
   ↓
Embedding Model
   ↓
Question Vector
```

### Step 7: Similarity Search

The question vector is compared with vectors stored in ChromaDB.

The most relevant chunks are retrieved:

```text
Question
   ↓
ChromaDB
   ↓
Chunk 7  ← Highly relevant
Chunk 15 ← Relevant
Chunk 21 ← Relevant
Chunk 3  ← Relevant
Chunk 18 ← Relevant
```

The application retrieves the top 5 chunks by default.

### Step 8: Build RAG Prompt

The retrieved chunks are added to the prompt:

```text
System Instructions
        +
Retrieved Context
        +
User Question
        ↓
      Gemini
```

The model is instructed to answer using the retrieved context.

### Step 9: Generate Answer

Gemini generates the final answer along with source information such as:

```text
Document: sample.pdf
Page: 2
```

This makes the answer traceable to the original document.

## Important Files

### `main.py`

Creates the FastAPI application and registers API routes.

### `routes.py`

Defines the REST endpoints:

```text
/api/health
/api/upload
/api/ask
```

### `pdf_service.py`

Responsible for:

```text
PDF → Text → Chunks
```

### `embedding_service.py`

Responsible for:

```text
Text → Embedding Vector
```

### `vector_service.py`

Responsible for:

```text
Embedding → ChromaDB
```

and:

```text
Question Embedding → Similarity Search
```

### `rag_service.py`

Coordinates the complete question-answering process:

```text
Question
   ↓
Embedding
   ↓
Vector Search
   ↓
Relevant Chunks
   ↓
Prompt
   ↓
Gemini
   ↓
Answer
```

### `rag_prompt.py`

Contains the prompt template used to control the LLM.

### `schemas.py`

Contains Pydantic models used for API request and response validation.

### `config.py`

Loads application configuration from the `.env` file.

## Testing

Run the tests:

```powershell
pytest
```

## End-to-End Flow

```text
1. Start application
        ↓
2. Open Swagger
        ↓
3. Upload PDF
        ↓
4. Extract PDF text
        ↓
5. Split text into chunks
        ↓
6. Generate embeddings
        ↓
7. Store vectors in ChromaDB
        ↓
8. Ask question
        ↓
9. Generate question embedding
        ↓
10. Search relevant chunks
        ↓
11. Build RAG prompt
        ↓
12. Send context + question to Gemini
        ↓
13. Generate answer
        ↓
14. Return answer + sources
```

## Security Considerations

For production deployment:

* Never commit API keys.
* Store secrets using a secret manager.
* Validate uploaded files.
* Limit PDF file size.
* Validate PDF content.
* Add authentication and authorization.
* Add rate limiting.
* Sanitize filenames.
* Add structured logging.
* Handle API failures gracefully.
* Add monitoring and metrics.

## Future Improvements

The current project is a basic RAG implementation.

Future improvements can include:

* Multiple PDF support
* Metadata filtering
* Hybrid search
* Reranking
* Cross-encoder reranking
* Query rewriting
* Conversation history
* Streaming responses
* Authentication
* Docker deployment
* Cloud deployment
* Batch embedding generation
* Better chunking strategies
* RAG evaluation
* Citation validation
* Monitoring and observability

## Project Goal

The goal of this project is to demonstrate a complete RAG-based Question Answering system:

```text
PDF
 ↓
Document Processing
 ↓
Chunking
 ↓
Embedding
 ↓
Vector Database
 ↓
Semantic Retrieval
 ↓
LLM
 ↓
Grounded Answer
```

This project can be extended into a production-grade document Question Answering application.

import socket

# Apply IPv4 patch on Windows to avoid IPv6 DNS/socket connection hangs with Google APIs
_old_getaddrinfo = socket.getaddrinfo
def _ipv4_getaddrinfo(*args, **kwargs):
    responses = _old_getaddrinfo(*args, **kwargs)
    return [res for res in responses if res[0] == socket.AF_INET]
socket.getaddrinfo = _ipv4_getaddrinfo

from fastapi import FastAPI

from app.api.routes import router


app = FastAPI(
    title="PDF RAG QA Agent",
    description=(
        "A Retrieval Augmented Generation API "
        "for answering questions from PDF documents."
    ),
    version="1.0.0"
)


app.include_router(
    router,
    prefix="/api"
)


@app.get("/")
def root():

    return {
        "message": "PDF RAG QA Agent is running"
    }
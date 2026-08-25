import os
from google import genai
from dotenv import load_dotenv

load_dotenv("c:/Users/qwertyui/Documents/AI_RELATED_DOCS/PDF RAG Agent/pdf-rag-agent/.env", override=True)
api_key = os.getenv("GEMINI_API_KEY")
print("API KEY length:", len(api_key) if api_key else "None")

client = genai.Client(api_key=api_key)
try:
    response = client.models.embed_content(
        model='models/gemini-embedding-001',
        contents=["hello world", "test string two"]
    )
    print("Num embeddings:", len(response.embeddings))
except Exception as e:
    print("Error:", e)

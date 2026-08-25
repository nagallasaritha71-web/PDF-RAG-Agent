from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str

    gemini_llm_model: str = "gemini-flash-latest"
    gemini_embedding_model: str = "gemini-embedding-001"

    chroma_path: str = "./data/chroma"

    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()
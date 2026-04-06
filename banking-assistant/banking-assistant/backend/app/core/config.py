"""Application configuration using environment variables."""

import os
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True

    # Database - PostgreSQL (primary) or MongoDB (alternative)
    DB_TYPE: str = "postgresql"  # "postgresql" or "mongodb"

    # PostgreSQL
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "banking_assistant"

    @property
    def POSTGRES_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # MongoDB (alternative)
    MONGO_URL: str = "mongodb://localhost:27017"
    MONGO_DB: str = "banking_assistant"

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "*",  # Remove in production
    ]

    # RAG / Embeddings
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    FAISS_INDEX_PATH: str = "app/data/faiss_index"
    KNOWLEDGE_BASE_PATH: str = "app/data/banking_knowledge.json"
    TOP_K_RESULTS: int = 4

    # LLM - using free Ollama or HuggingFace
    LLM_PROVIDER: str = "huggingface"  # "ollama" or "huggingface"
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:1b"
    HF_MODEL: str = "google/flan-t5-base"  # Free, lightweight

    # TTS
    TTS_PROVIDER: str = "gtts"  # "gtts" (Google TTS, free)

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
print("DB PASSWORD LOADED:", settings.POSTGRES_PASSWORD)
print("DB NAME LOADED:", settings.POSTGRES_DB)


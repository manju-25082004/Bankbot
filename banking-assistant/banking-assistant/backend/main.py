"""
NovaMind Banking Assistant - FastAPI Backend
Bilingual (Tamil + English) AI Banking Assistant
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.routes import router
from app.core.config import settings
from app.core.database import init_db
from app.services.rag_service import rag_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    print("🚀 Starting NovaMind Banking Assistant...")
    await init_db()
    await rag_service.initialize()
    print("✅ All services ready.")
    yield
    print("🛑 Shutting down...")


app = FastAPI(
    title="NovaMind Banking Assistant API",
    description="Bilingual Tamil + English AI Banking Assistant with RAG",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow all origins in dev, restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {
        "app": "NovaMind Banking Assistant",
        "version": "1.0.0",
        "status": "running",
        "languages": ["Tamil (ta-IN)", "English (en-IN)"],
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
    )

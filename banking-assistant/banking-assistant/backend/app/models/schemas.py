"""Pydantic models for API request/response validation."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Unique session identifier")
    message: str = Field(..., min_length=1, max_length=2000, description="User query text")
    language: str = Field("en-IN", description="Selected language: 'en-IN' or 'ta-IN'")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc-123",
                "message": "What is the interest rate for home loans?",
                "language": "en-IN",
            }
        }


class ChatResponse(BaseModel):
    session_id: str
    message_id: str
    user_message: str
    ai_response: str
    detected_language: str
    selected_language: str
    audio_base64: Optional[str] = None   # Base64 encoded MP3 for TTS
    audio_format: str = "mp3"
    sources: List[str] = []              # RAG source references
    timestamp: datetime

    class Config:
        from_attributes = True


class MessageRecord(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    language: str
    detected_language: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    session_id: str
    messages: List[MessageRecord]
    total: int


class HealthResponse(BaseModel):
    status: str
    version: str
    rag_ready: bool
    db_ready: bool
    services: dict

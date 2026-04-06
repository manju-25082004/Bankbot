"""Chat history service — save/retrieve messages from PostgreSQL."""

import uuid
from typing import List, Optional
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import ChatMessage, ChatSession


class HistoryService:
    async def get_or_create_session(self, db: AsyncSession, session_id: str, language: str) -> ChatSession:
        result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
        session = result.scalar_one_or_none()
        if not session:
            session = ChatSession(id=session_id, language=language)
            db.add(session)
            await db.flush()
        return session

    async def save_message(
        self,
        db: AsyncSession,
        session_id: str,
        role: str,
        content: str,
        language: str,
        detected_language: Optional[str] = None,
        audio_url: Optional[str] = None,
    ) -> ChatMessage:
        message = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            language=language,
            detected_language=detected_language,
            audio_url=audio_url,
        )
        db.add(message)
        await db.flush()
        return message

    async def get_history(
        self,
        db: AsyncSession,
        session_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ChatMessage]:
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    async def get_all_sessions(self, db: AsyncSession, limit: int = 20) -> List[ChatSession]:
        result = await db.execute(
            select(ChatSession).order_by(desc(ChatSession.created_at)).limit(limit)
        )
        return result.scalars().all()


history_service = HistoryService()

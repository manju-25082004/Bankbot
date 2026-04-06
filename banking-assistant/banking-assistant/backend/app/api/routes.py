"""
API Routes
- POST /api/chat       — Process user query and return AI response with audio
- GET  /api/history    — Retrieve chat history for a session
- GET  /api/health     — Service health check
"""

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    HistoryResponse,
    MessageRecord,
    HealthResponse,
)
from app.services.rag_service import rag_service
from app.services.tts_service import tts_service
from app.services.history_service import history_service

router = APIRouter()


# ─── /health ──────────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(db: AsyncSession = Depends(get_db)):
    """Check health of all services."""
    db_ready = False
    try:
        from sqlalchemy import text
        await db.execute(text("SELECT 1"))
        db_ready = True
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if (rag_service.is_ready and db_ready) else "degraded",
        version="1.0.0",
        rag_ready=rag_service.is_ready,
        db_ready=db_ready,
        services={
            "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
            "vector_db": "FAISS",
            "llm": "google/flan-t5-base",
            "tts": "gTTS",
            "languages": ["en-IN", "ta-IN"],
        },
    )


# ─── /chat ────────────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    """
    Process a user message:
    1. Detect language
    2. Retrieve relevant context via RAG
    3. Generate AI response
    4. Synthesize voice output
    5. Persist to database
    6. Return response with audio
    """
    try:
        # 1. Detect language
        detected_lang = rag_service.detect_language(request.message)
        # Use selected language for response, detected for analytics
        response_lang = request.language
        if response_lang == "ta-IN":
                step_word = "படி"
                done_text = "முடித்ததும் சொல்லுங்கள்."
                guide_text = "கவலைப்பட வேண்டாம் 😊 நான் உங்களுக்கு படிப்படியாக உதவுகிறேன்."
                great_text = "சரி 👍"
                finish_text = "🎉 நீங்கள் படிவத்தை வெற்றிகரமாக முடித்துவிட்டீர்கள்!"
                all_steps_text = "படிவத்தை நிரப்ப வேண்டிய அனைத்து படிகளும்:"

        else:
                step_word = "Step"
                done_text = "Tell me once you complete it 😊"
                guide_text = "Don’t worry 😊 I will guide you step by step."
                great_text = "Great 👍"
                finish_text = "🎉 You have completed the form successfully!"
                all_steps_text = "Here are all the steps to fill the form:"
        # 2. Retrieve context
        context_entries = rag_service.retrieve(request.message, top_k=4)

        # 3. Generate response
        ai_response, sources = rag_service.generate_response(
            query=request.message,
            context_entries=context_entries,
            language=response_lang,
        )

        

        # 4. Persist to DB
        
        session = await history_service.get_or_create_session(
    db, request.session_id, request.language
        )

        from app.services.form_service import form_service

        message_lower = request.message.lower()

        interactive_keywords = ["step by step", "one by one", "interactive", "slowly", "guide me", "help me with", "assist me with"]

        # ---- Continue interactive mode ----
        continue_keywords = ["done", "next", "ok", "completed", "finished", "done with step", "completed step", "next step","முடிந்தது","அடுத்து","சரி","முடித்தேன்",]

        if session.current_form and any(word in message_lower for word in continue_keywords):
        
            session.current_step += 1
            await db.commit()
            next_step_text = form_service.get_step(
    session.current_form,
    session.current_step
            )

            if next_step_text:
                 

                 ai_response = (
                    f"{great_text}\n\n"
                    f"{step_word} {session.current_step+1}:\n"
                    f"{next_step_text}\n\n"
                    f"{done_text}"
             )
                 sources = []

            else:
                session.current_form = None
                session.current_step = 0
                await db.commit()

                ai_response = finish_text
                sources = []

        # ---- Start interactive mode ----
        elif any(word in message_lower for word in interactive_keywords):

            detected_form = form_service.detect_form(request.message)

            if detected_form:
                 session.current_form = detected_form
                 session.current_step = 0
                 await db.commit()

                 first_step = form_service.get_step(detected_form, 0, response_lang)

                 ai_response = (
                     f"{guide_text}\n\n"
                     f"{step_word} 1:\n{first_step}\n\n"
                      f"{done_text}"
                 )
                 sources = []
            else:
        # fallback to normal RAG
                 context_entries = rag_service.retrieve(request.message, top_k=4)
                 ai_response, sources = rag_service.generate_response(
                    query=request.message,
                    context_entries=context_entries,
                    language=response_lang,
             )

        elif session.current_form:
            ai_response = "Please type 'done' once you complete the step 😊"
            sources = []

        # ---- Normal mode ----
        else:
            detected_form = form_service.detect_form(request.message)

            if detected_form:
                if response_lang == "ta-IN":
                    steps = form_service.forms[detected_form].get("guide_ta")
                else:
                    steps = form_service.forms[detected_form].get("guide_en")

                formatted_steps = ""
                for i, step in enumerate(steps):
                    formatted_steps += f"{step_word} {i+1}: {step}\n\n"

                ai_response = (
                    f"{all_steps_text}\n\n"
                    f"{formatted_steps}"
                )
                sources = []

            else:
                # fallback to RAG
                context_entries = rag_service.retrieve(request.message, top_k=4)
                ai_response, sources = rag_service.generate_response(
                    query=request.message,
                    context_entries=context_entries,
                    language=response_lang,
                )
        # 5. TTS synthesis
        print("FINAL AI RESPONSE:", ai_response)
        audio_b64 = await tts_service.synthesize(ai_response, response_lang)

        
        
        

        await history_service.save_message(
            db=db,
            session_id=request.session_id,
            role="user",
            content=request.message,
            language=request.language,
            detected_language=detected_lang,
        )

        ai_msg = await history_service.save_message(
            db=db,
            session_id=request.session_id,
            role="assistant",
            content=ai_response,
            language=response_lang,
            detected_language=detected_lang,
        )

        return ChatResponse(
            session_id=request.session_id,
            message_id=ai_msg.id,
            user_message=request.message,
            ai_response=ai_response,
            detected_language=detected_lang,
            selected_language=response_lang,
            audio_base64=audio_b64,
            audio_format="mp3",
            sources=sources,
            timestamp=datetime.utcnow(),
        )

    except Exception as e:
        print(f"❌ Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# ─── /history ─────────────────────────────────────────────────────────────────

@router.get("/history", response_model=HistoryResponse, tags=["Chat"])
async def get_history(
    session_id: str = Query(..., description="Session ID to fetch history for"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve chat history for a given session."""
    messages = await history_service.get_history(db, session_id, limit, offset)
    records = [
        MessageRecord(
            id=m.id,
            session_id=m.session_id,
            role=m.role,
            content=m.content,
            language=m.language,
            detected_language=m.detected_language,
            created_at=m.created_at,
        )
        for m in messages
    ]
    return HistoryResponse(
        session_id=session_id,
        messages=records,
        total=len(records),
    )


# ─── /session/new ─────────────────────────────────────────────────────────────

@router.post("/session/new", tags=["Chat"])
async def new_session():
    """Generate a new session ID."""
    return {"session_id": str(uuid.uuid4())}

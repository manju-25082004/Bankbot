"""
Text-to-Speech Service
Supports Tamil and English using gTTS (Google Text-to-Speech, free).
Returns base64-encoded MP3 audio.
"""

import base64
import io
from typing import Optional

from app.core.config import settings


class TTSService:
    LANG_MAP = {
        "ta-IN": "ta",
        "en-IN": "en",
        "ta": "ta",
        "en": "en",
    }

    async def synthesize(self, text: str, language: str) -> Optional[str]:
        """
        Convert text to speech. Returns base64-encoded MP3 or None on failure.
        """
        try:
            from gtts import gTTS

            lang_code = self.LANG_MAP.get(language, "en")
            tts = gTTS(text=text, lang=lang_code, slow=False)

            buffer = io.BytesIO()
            tts.write_to_fp(buffer)
            buffer.seek(0)

            audio_bytes = buffer.read()
            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
            return audio_b64

        except Exception as e:
            print(f"⚠️  TTS synthesis failed: {e}")
            return None


tts_service = TTSService()

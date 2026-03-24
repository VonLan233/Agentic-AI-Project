"""API route for accessing pre-computed translations of session data.

Translations are pre-computed during the pipeline (translate_output node).
This endpoint simply returns the cached translation for the requested language.
"""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.session_store import _sessions

logger = logging.getLogger(__name__)

router = APIRouter()


class TranslateRequest(BaseModel):
    target_language: str = Field(..., pattern="^(en|zh|ms)$")


@router.post("/sessions/{session_id}/translate")
async def translate_session(session_id: str, body: TranslateRequest):
    """Return pre-computed translation for the requested language."""
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    translations = session.get("translations", {})
    lang_data = translations.get(body.target_language)

    if not lang_data:
        # Fallback to English
        lang_data = translations.get("en", {})

    return lang_data

"""API routes for exporting analysis results as Word/PDF/Markdown documents."""

import copy
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.api.session_store import get_session
from src.export.word_export import generate_word_report
from src.export.pdf_export import generate_pdf_report

logger = logging.getLogger(__name__)

router = APIRouter()

# Map full language names (as stored by language_detect / translate_output) to ISO codes
_LANG_NAME_TO_CODE = {
    "english": "en",
    "chinese (simplified)": "zh",
    "chinese (traditional)": "zh",
    "malay": "ms",
    "bahasa melayu": "ms",
}


class ExportRequest(BaseModel):
    format: str = Field(..., pattern="^(word|pdf|markdown)$")
    type: str = Field(default="full", pattern="^(full|summary)$")
    language: str = Field(default="en", pattern="^(en|zh|ms|auto)$")


def _prepare_session(session: dict, lang: str) -> dict:
    """Apply pre-computed translation to session data before export."""
    translations = session.get("translations", {})
    lang_data = translations.get(lang, translations.get("en", {}))

    session = copy.deepcopy(session)
    if lang_data:
        session["requirements"] = lang_data.get("requirements", session.get("requirements", []))
        session["report_translated"] = lang_data.get("document", session.get("requirements_document", ""))
        qr = session.get("quality_report", {})
        qr["all_issues"] = lang_data.get("issues", qr.get("all_issues", []))
        session["quality_report"] = qr
        session["supplementary_questions"] = lang_data.get("questions", session.get("supplementary_questions", []))
    return session


@router.post("/sessions/{session_id}/export")
async def export_document(session_id: str, body: ExportRequest):
    """Export session results as a downloadable document.

    Supported formats: word (.docx), pdf (.pdf), markdown (.md).
    Uses pre-computed translations — no on-demand LLM calls.
    """
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Resolve language — normalize full names like "Chinese (Simplified)" to ISO codes
    lang = body.language
    if lang == "auto":
        raw = session.get("output_language") or session.get("detected_language") or "en"
        lang = _LANG_NAME_TO_CODE.get(raw.lower(), raw if len(raw) <= 3 else "en")

    # Apply pre-computed translation to session data
    session = _prepare_session(session, lang)

    if body.format == "word":
        buffer = generate_word_report(session, report_type=body.type, language=lang)
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename=SRS_Report_{lang}_{session_id[:8]}.docx"},
        )

    elif body.format == "pdf":
        buffer = generate_pdf_report(session, report_type=body.type, language=lang)
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=SRS_Report_{lang}_{session_id[:8]}.pdf"},
        )

    elif body.format == "markdown":
        document = session.get("report_translated") or session.get("requirements_document", "")
        if not document:
            raise HTTPException(status_code=404, detail="No document available for this session")
        import io
        buffer = io.BytesIO(document.encode("utf-8"))
        return StreamingResponse(
            buffer,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=SRS_Report_{lang}_{session_id[:8]}.md"},
        )

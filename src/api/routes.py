"""API endpoints for the Requirements Analysis Agent.

Endpoints:
- POST /analyze/text — Analyze requirements from text input
- POST /analyze/document — Analyze requirements from PDF/DOCX upload
- POST /analyze/audio — Analyze requirements from voice recording
- WS /ws/analyze — Stream analysis progress via WebSocket (text)
- WS /ws/analyze/document — Stream analysis progress via WebSocket (document upload)
- WS /ws/analyze/audio — Stream analysis progress via WebSocket (audio upload)
"""

import os
import uuid
import tempfile
import logging

from fastapi import APIRouter, UploadFile, File, WebSocket, WebSocketDisconnect, HTTPException

from functools import lru_cache

from src.graph import compile_graph
from src.api.schemas import TextAnalysisRequest, RequirementsReport
from src.api.session_store import save_session

logger = logging.getLogger(__name__)

router = APIRouter()


@lru_cache(maxsize=1)
def _get_app():
    """Cached singleton of the compiled graph."""
    logger.info("Compiling graph (singleton)")
    return compile_graph()


def _build_report(session_id: str, result: dict) -> RequirementsReport:
    """Build a RequirementsReport from graph execution results."""
    # Persist to session store for editing
    result["session_id"] = session_id
    save_session(session_id, result)

    return RequirementsReport(
        session_id=session_id,
        total_requirements=len(result.get("requirements", [])),
        quality_score=result.get("quality_score", 0.0),
        requirements=result.get("requirements", []),
        quality_report=result.get("quality_report", {}),
        document=result.get(
            "report_translated", result.get("requirements_document", "")
        ),
        output_language=result.get("output_language", "en"),
        original_transcript=result.get("original_transcript", ""),
        supplementary_questions=result.get("supplementary_questions", []),
        translations=result.get("translations", {}),
        thinking_log=result.get("thinking_log", []),
    )


@router.post("/analyze/text", response_model=RequirementsReport)
async def analyze_text(request: TextAnalysisRequest):
    """Analyze requirements from text input.

    Accepts raw text in any supported language (Chinese, English, Malay).
    Returns structured requirements, quality report, and SRS document.
    """
    session_id = str(uuid.uuid4())
    logger.info("Starting text analysis, session=%s, length=%d", session_id, len(request.text))

    try:
        app = _get_app()
        result = await app.ainvoke(
            {"raw_input": request.text},
            config={"configurable": {"thread_id": session_id}},
        )
        return _build_report(session_id, result)
    except Exception as e:
        logger.error("Text analysis failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/analyze/document", response_model=RequirementsReport)
async def analyze_document(file: UploadFile = File(...)):
    """Analyze requirements from an uploaded PDF or DOCX document.

    Accepts file uploads with .pdf, .docx, or .doc extensions.
    """
    session_id = str(uuid.uuid4())
    filename = file.filename or "upload"

    # Validate file extension
    ext = os.path.splitext(filename)[1].lower()
    supported_docs = (".pdf", ".docx", ".doc", ".pptx", ".txt", ".md")
    if ext not in supported_docs:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: '{ext}'. Supported: {', '.join(supported_docs)}",
        )

    logger.info("Starting document analysis, session=%s, file=%s", session_id, filename)

    # Save uploaded file to temp location
    suffix = ext if ext else ".pdf"
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        app = _get_app()
        result = await app.ainvoke(
            {"document_path": tmp_path},
            config={"configurable": {"thread_id": session_id}},
        )
        return _build_report(session_id, result)
    except Exception as e:
        logger.error("Document analysis failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
    finally:
        # Clean up temp file
        if "tmp_path" in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/analyze/audio", response_model=RequirementsReport)
async def analyze_audio(file: UploadFile = File(...)):
    """Analyze requirements from a voice recording.

    Accepts audio file uploads (.wav, .mp3, .m4a, .webm, .ogg).
    Audio is transcribed using Whisper API before analysis.
    """
    session_id = str(uuid.uuid4())
    filename = file.filename or "upload.wav"

    ext = os.path.splitext(filename)[1].lower()
    supported_audio = (".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac")
    if ext not in supported_audio:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format: '{ext}'. Supported: {', '.join(supported_audio)}",
        )

    logger.info("Starting audio analysis, session=%s, file=%s", session_id, filename)

    suffix = ext if ext else ".wav"
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        app = _get_app()
        result = await app.ainvoke(
            {"audio_path": tmp_path},
            config={"configurable": {"thread_id": session_id}},
        )
        return _build_report(session_id, result)
    except Exception as e:
        logger.error("Audio analysis failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
    finally:
        if "tmp_path" in locals() and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/analyze/documents", response_model=list[RequirementsReport])
async def analyze_documents(files: list[UploadFile] = File(...)):
    """Analyze requirements from multiple uploaded documents (batch).

    Accepts multiple files and processes them sequentially.
    """
    supported_docs = (".pdf", ".docx", ".doc", ".pptx", ".txt", ".md")
    results = []

    for file in files:
        session_id = str(uuid.uuid4())
        filename = file.filename or "upload"
        ext = os.path.splitext(filename)[1].lower()

        if ext not in supported_docs:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: '{ext}' for file '{filename}'. Supported: {', '.join(supported_docs)}",
            )

        suffix = ext if ext else ".pdf"
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                content = await file.read()
                tmp.write(content)
                tmp_path = tmp.name

            app = _get_app()
            result = await app.ainvoke(
                {"document_path": tmp_path},
                config={"configurable": {"thread_id": session_id}},
            )
            results.append(_build_report(session_id, result))
        except Exception as e:
            logger.error("Batch document analysis failed for '%s': %s", filename, str(e), exc_info=True)
            raise HTTPException(status_code=500, detail=f"Analysis failed for '{filename}': {str(e)}")
        finally:
            if "tmp_path" in locals() and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    return results


# Supervisor-level nodes to skip (only emit inner worker nodes)
_SUPERVISOR_NODES = {"preprocessing", "structuring", "quality", "output"}


def _extract_detail(node_name: str, output: dict) -> str | None:
    """Extract a human-readable summary from node output."""
    match node_name:
        case "language_detect":
            lang = output.get("detected_language", "")
            return f"Detected: {lang}" if lang else None
        case "req_splitter":
            reqs = output.get("raw_requirements", [])
            return f"Split into {len(reqs)} requirements"
        case "req_structurer":
            reqs = output.get("requirements", [])
            return f"Structured {len(reqs)} requirements"
        case "req_classifier":
            reqs = output.get("requirements", [])
            func = sum(1 for r in reqs if r.get("type") == "functional")
            return f"{func} functional, {len(reqs)-func} non-functional"
        case "ambiguity_check":
            issues = output.get("ambiguity_issues", [])
            return f"Found {len(issues)} ambiguity issues"
        case "conflict_check":
            issues = output.get("conflict_issues", [])
            return f"Found {len(issues)} conflicts"
        case "completeness_check":
            issues = output.get("completeness_issues", [])
            return f"Found {len(issues)} completeness gaps"
        case "quality_merge":
            score = output.get("quality_score", 0)
            total = output.get("quality_report", {}).get("total_issues", 0)
            return f"Score: {round(score*100)}%, {total} issues"
        case "question_generate":
            qs = output.get("supplementary_questions", [])
            return f"Generated {len(qs)} questions"
        case "doc_generate":
            doc = output.get("requirements_document", "")
            return f"Generated {len(doc)} chars"
        case "translate_output":
            lang = output.get("output_language", "")
            return f"Output: {lang}" if lang else None
    return None


async def _ws_stream_graph(websocket: WebSocket, session_id: str, invoke_input: dict):
    """Shared helper: stream graph execution over WebSocket with subgraphs=True."""
    app = _get_app()
    final_state = None

    async for namespace, event in app.astream(
        invoke_input,
        config={"configurable": {"thread_id": session_id}},
        stream_mode="updates",
        subgraphs=True,
    ):
        for node_name, node_output in event.items():
            if node_name in _SUPERVISOR_NODES:
                continue  # skip supervisor-level, only emit inner nodes
            final_state = node_output
            detail = _extract_detail(node_name, node_output)
            msg = {"node": node_name}
            if detail:
                msg["detail"] = detail
            await websocket.send_json(msg)

    # Build full report from final state
    if final_state is None:
        final_state = {}
    try:
        state_snapshot = await app.aget_state(
            config={"configurable": {"thread_id": session_id}}
        )
        full_state = state_snapshot.values if state_snapshot else final_state
    except Exception:
        full_state = final_state

    report = _build_report(session_id, full_state)
    await websocket.send_json({
        "status": "complete",
        "session_id": session_id,
        "result": report.model_dump(),
    })


@router.websocket("/ws/analyze")
async def websocket_analyze(websocket: WebSocket):
    """Stream analysis results via WebSocket (text input).

    Client sends a JSON message with {"text": "..."} to start analysis.
    Server streams node-by-node progress updates as JSON messages:
    - {"node": "node_name", "detail": "..."} for each completed sub-step
    - {"status": "complete", "session_id": ..., "result": {...}} when finished
    - {"status": "error", "detail": "..."} on failure
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())

    try:
        data = await websocket.receive_json()
        text = data.get("text", "")

        if not text:
            await websocket.send_json({"status": "error", "detail": "No text provided"})
            await websocket.close()
            return

        logger.info("WebSocket text analysis started, session=%s", session_id)
        await _ws_stream_graph(websocket, session_id, {"raw_input": text})

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected, session=%s", session_id)
    except Exception as e:
        logger.error("WebSocket analysis failed: %s", str(e), exc_info=True)
        try:
            await websocket.send_json({"status": "error", "detail": str(e)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/analyze/document")
async def ws_analyze_document(websocket: WebSocket):
    """Stream analysis results via WebSocket (document upload).

    Client sends:
    1. JSON message with {"filename": "...", "size": ...}
    2. Binary message with raw file content
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())

    try:
        meta = await websocket.receive_json()
        filename = meta.get("filename", "upload")
        file_bytes = await websocket.receive_bytes()

        ext = os.path.splitext(filename)[1].lower()
        supported_docs = (".pdf", ".docx", ".doc", ".pptx", ".txt", ".md")
        if ext not in supported_docs:
            await websocket.send_json({
                "status": "error",
                "detail": f"Unsupported file format: '{ext}'. Supported: {', '.join(supported_docs)}",
            })
            await websocket.close()
            return

        suffix = ext if ext else ".pdf"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        logger.info("WebSocket document analysis started, session=%s, file=%s", session_id, filename)

        try:
            await _ws_stream_graph(websocket, session_id, {"document_path": tmp_path})
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected, session=%s", session_id)
    except Exception as e:
        logger.error("WebSocket document analysis failed: %s", str(e), exc_info=True)
        try:
            await websocket.send_json({"status": "error", "detail": str(e)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/analyze/audio")
async def ws_analyze_audio(websocket: WebSocket):
    """Stream analysis results via WebSocket (audio upload).

    Client sends:
    1. JSON message with {"filename": "...", "size": ...}
    2. Binary message with raw audio content
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())

    try:
        meta = await websocket.receive_json()
        filename = meta.get("filename", "upload.wav")
        file_bytes = await websocket.receive_bytes()

        ext = os.path.splitext(filename)[1].lower()
        supported_audio = (".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac")
        if ext not in supported_audio:
            await websocket.send_json({
                "status": "error",
                "detail": f"Unsupported audio format: '{ext}'. Supported: {', '.join(supported_audio)}",
            })
            await websocket.close()
            return

        suffix = ext if ext else ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        logger.info("WebSocket audio analysis started, session=%s, file=%s", session_id, filename)

        try:
            await _ws_stream_graph(websocket, session_id, {"audio_path": tmp_path})
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected, session=%s", session_id)
    except Exception as e:
        logger.error("WebSocket audio analysis failed: %s", str(e), exc_info=True)
        try:
            await websocket.send_json({"status": "error", "detail": str(e)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass

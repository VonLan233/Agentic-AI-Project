"""In-memory session store for persisting analysis results.

Provides CRUD operations for requirements editing (add/update/delete/reorder)
and question status management. Demo-grade storage — no persistence across restarts.
"""

import copy
import logging
import uuid
from typing import Any

logger = logging.getLogger(__name__)

# In-memory store: session_id -> session data dict
_sessions: dict[str, dict[str, Any]] = {}


def save_session(session_id: str, result: dict) -> None:
    """Save analysis results to the session store."""
    _sessions[session_id] = copy.deepcopy(result)
    logger.info("Session saved: %s (%d requirements)", session_id, len(result.get("requirements", [])))


def get_session(session_id: str) -> dict | None:
    """Retrieve session data by ID."""
    return copy.deepcopy(_sessions.get(session_id))


def list_sessions() -> list[dict]:
    """List all session IDs and basic metadata."""
    return [
        {
            "session_id": sid,
            "total_requirements": len(data.get("requirements", [])),
            "quality_score": data.get("quality_score", 0),
        }
        for sid, data in _sessions.items()
    ]


def update_requirement(session_id: str, req_id: str, updates: dict) -> dict | None:
    """Update fields of a specific requirement.

    Args:
        session_id: Session ID.
        req_id: Requirement ID to update.
        updates: Dict of fields to update (title, description, type, category, priority, acceptance_criteria).

    Returns:
        Updated requirement dict, or None if not found.
    """
    session = _sessions.get(session_id)
    if not session:
        return None

    requirements = session.get("requirements", [])
    for req in requirements:
        if req.get("req_id") == req_id:
            allowed_fields = {"title", "description", "type", "category", "priority", "acceptance_criteria"}
            for key, value in updates.items():
                if key in allowed_fields:
                    req[key] = value
            logger.info("Updated requirement %s in session %s", req_id, session_id)
            return copy.deepcopy(req)

    return None


def add_requirement(session_id: str, requirement: dict) -> dict | None:
    """Add a new requirement to a session.

    Args:
        session_id: Session ID.
        requirement: Requirement data (title, description, etc.).

    Returns:
        The new requirement with generated req_id, or None if session not found.
    """
    session = _sessions.get(session_id)
    if not session:
        return None

    requirements = session.setdefault("requirements", [])

    # Generate next req_id
    existing_ids = [r.get("req_id", "") for r in requirements]
    max_num = 0
    for rid in existing_ids:
        if rid.startswith("REQ-"):
            try:
                max_num = max(max_num, int(rid.split("-")[1]))
            except (ValueError, IndexError):
                pass

    new_req = {
        "req_id": f"REQ-{max_num + 1:03d}",
        "title": requirement.get("title", "New Requirement"),
        "description": requirement.get("description", ""),
        "type": requirement.get("type", "functional"),
        "category": requirement.get("category", ""),
        "priority": requirement.get("priority", "medium"),
        "acceptance_criteria": requirement.get("acceptance_criteria", []),
        "source": "manual",
        "original_language": "en",
    }
    requirements.append(new_req)
    logger.info("Added requirement %s to session %s", new_req["req_id"], session_id)
    return copy.deepcopy(new_req)


def delete_requirement(session_id: str, req_id: str) -> bool:
    """Delete a requirement from a session.

    Returns:
        True if deleted, False if not found.
    """
    session = _sessions.get(session_id)
    if not session:
        return False

    requirements = session.get("requirements", [])
    original_len = len(requirements)
    session["requirements"] = [r for r in requirements if r.get("req_id") != req_id]

    deleted = len(session["requirements"]) < original_len
    if deleted:
        logger.info("Deleted requirement %s from session %s", req_id, session_id)
    return deleted


def reorder_requirements(session_id: str, req_ids: list[str]) -> bool:
    """Reorder requirements according to the given ID sequence.

    Args:
        session_id: Session ID.
        req_ids: Ordered list of requirement IDs.

    Returns:
        True if reordered successfully.
    """
    session = _sessions.get(session_id)
    if not session:
        return False

    requirements = session.get("requirements", [])
    req_map = {r.get("req_id"): r for r in requirements}

    reordered = []
    for rid in req_ids:
        if rid in req_map:
            reordered.append(req_map.pop(rid))

    # Append any requirements not in the provided list
    reordered.extend(req_map.values())
    session["requirements"] = reordered
    logger.info("Reordered requirements in session %s", session_id)
    return True


def update_question_status(session_id: str, req_id: str, question_idx: int, status: str) -> bool:
    """Update the status of a supplementary question.

    Args:
        session_id: Session ID.
        req_id: Requirement ID the question belongs to.
        question_idx: Index of the question within that req_id's questions.
        status: New status ("open" or "resolved").

    Returns:
        True if updated successfully.
    """
    session = _sessions.get(session_id)
    if not session:
        return False

    questions = session.get("supplementary_questions", [])
    # Filter questions for this req_id
    req_questions = [q for q in questions if q.get("req_id") == req_id]

    if 0 <= question_idx < len(req_questions):
        req_questions[question_idx]["status"] = status
        logger.info("Updated question status: session=%s, req=%s, idx=%d, status=%s",
                     session_id, req_id, question_idx, status)
        return True

    return False


def add_comment(session_id: str, req_id: str, comment: str, author: str = "user") -> dict | None:
    """Add a comment to a requirement.

    Returns:
        The new comment dict, or None if session/requirement not found.
    """
    session = _sessions.get(session_id)
    if not session:
        return None

    requirements = session.get("requirements", [])
    for req in requirements:
        if req.get("req_id") == req_id:
            comments = req.setdefault("comments", [])
            new_comment = {
                "id": str(uuid.uuid4())[:8],
                "text": comment,
                "author": author,
            }
            comments.append(new_comment)
            logger.info("Added comment to %s in session %s", req_id, session_id)
            return new_comment

    return None

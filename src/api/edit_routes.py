"""API routes for session management and requirements editing."""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.session_store import (
    get_session,
    update_requirement,
    add_requirement,
    delete_requirement,
    reorder_requirements,
    update_question_status,
    add_comment,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# --- Request Models ---

class RequirementUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    type: str | None = None
    category: str | None = None
    priority: str | None = None
    acceptance_criteria: list[str] | None = None


class RequirementCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: str = ""
    type: str = "functional"
    category: str = ""
    priority: str = "medium"
    acceptance_criteria: list[str] = Field(default_factory=list)


class ReorderRequest(BaseModel):
    req_ids: list[str]


class QuestionStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(open|resolved)$")


class CommentCreate(BaseModel):
    text: str = Field(..., min_length=1)
    author: str = "user"


# --- Endpoints ---

@router.get("/sessions/{session_id}")
async def get_session_data(session_id: str):
    """Get full session data including requirements, quality report, and questions."""
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.put("/sessions/{session_id}/requirements/{req_id}")
async def update_requirement_endpoint(session_id: str, req_id: str, body: RequirementUpdate):
    """Update fields of a specific requirement."""
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = update_requirement(session_id, req_id, updates)
    if result is None:
        raise HTTPException(status_code=404, detail="Session or requirement not found")
    return result


@router.post("/sessions/{session_id}/requirements")
async def add_requirement_endpoint(session_id: str, body: RequirementCreate):
    """Add a new requirement to the session."""
    result = add_requirement(session_id, body.model_dump())
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return result


@router.delete("/sessions/{session_id}/requirements/{req_id}")
async def delete_requirement_endpoint(session_id: str, req_id: str):
    """Delete a requirement from the session."""
    deleted = delete_requirement(session_id, req_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session or requirement not found")
    return {"status": "deleted", "req_id": req_id}


@router.put("/sessions/{session_id}/requirements/reorder")
async def reorder_requirements_endpoint(session_id: str, body: ReorderRequest):
    """Reorder requirements according to the given ID sequence."""
    success = reorder_requirements(session_id, body.req_ids)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "reordered"}


@router.put("/sessions/{session_id}/questions/{req_id}/{idx}")
async def update_question_status_endpoint(session_id: str, req_id: str, idx: int, body: QuestionStatusUpdate):
    """Update the status of a supplementary question."""
    success = update_question_status(session_id, req_id, idx, body.status)
    if not success:
        raise HTTPException(status_code=404, detail="Session, requirement, or question not found")
    return {"status": "updated"}


@router.post("/sessions/{session_id}/requirements/{req_id}/comments")
async def add_comment_endpoint(session_id: str, req_id: str, body: CommentCreate):
    """Add a comment to a requirement."""
    result = add_comment(session_id, req_id, body.text, body.author)
    if result is None:
        raise HTTPException(status_code=404, detail="Session or requirement not found")
    return result

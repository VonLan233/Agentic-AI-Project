"""Detect completeness gaps in the requirement set."""

import json
import logging
from pathlib import Path

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "completeness_check.txt"


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a requirement quality analyst specializing in completeness analysis.

Analyze the requirement set for gaps: missing error handling, missing non-functional requirements, incomplete CRUD, missing user roles, missing data validation, missing integration details.

For each gap found, return:
- req_id (or "GENERAL"), issue_type: "incomplete", severity, description, suggestion

Return ONLY valid JSON: {"issues": [...]}
Return an empty issues list if no completeness gaps are found."""


async def completeness_check(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    prompt = _load_prompt()
    reqs = state["requirements"]
    logger.info("Running completeness check on %d requirements", len(reqs))

    # Slim input: completeness analysis needs global view but only req_id + description
    slim_reqs = [{"req_id": r.get("req_id"), "description": r.get("description", "")} for r in reqs]

    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=json.dumps(slim_reqs, indent=2)),
    ]
    result, thinking = await invoke_json(llm, messages)
    issues = result.get("issues", [])

    logger.info("Found %d completeness issues", len(issues))
    out: dict = {"completeness_issues": issues}
    if thinking:
        out["thinking_log"] = [{"node": "completeness_check", "thinking": thinking}]
    return out

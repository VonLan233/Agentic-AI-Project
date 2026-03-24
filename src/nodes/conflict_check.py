"""Detect conflicts and contradictions between requirements."""

import json
import logging
from pathlib import Path

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "conflict_check.txt"


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a requirement quality analyst specializing in conflict detection.

Analyze the FULL set of requirements together to find inter-requirement conflicts: direct contradictions, resource conflicts, priority conflicts, boundary overlaps, dependency gaps.

For each conflict found, return:
- req_id, related_req_ids, issue_type: "conflict", severity, description, suggestion

Return ONLY valid JSON: {"issues": [...]}
Return an empty issues list if no conflicts are found."""


async def conflict_check(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    prompt = _load_prompt()
    reqs = state["requirements"]
    logger.info("Running conflict check on %d requirements", len(reqs))

    # Slim input: conflict detection needs global view but only req_id + description
    slim_reqs = [{"req_id": r.get("req_id"), "description": r.get("description", "")} for r in reqs]

    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=json.dumps(slim_reqs, indent=2)),
    ]
    result, thinking = await invoke_json(llm, messages)
    issues = result.get("issues", [])

    logger.info("Found %d conflict issues", len(issues))
    out: dict = {"conflict_issues": issues}
    if thinking:
        out["thinking_log"] = [{"node": "conflict_check", "thinking": thinking}]
    return out

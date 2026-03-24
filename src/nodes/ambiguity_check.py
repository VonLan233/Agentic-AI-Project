"""Detect ambiguous or vague language in requirements."""

import logging
from pathlib import Path

from src.config import get_llm
from src.json_utils import invoke_json_batched
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "ambiguity_check.txt"
_BATCH_SIZE = 25


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a requirement quality analyst specializing in ambiguity detection.

Analyze each requirement for vague quantifiers, subjective terms, weak verbs, incomplete references, passive voice without actor, and missing boundary conditions.

For each issue found, return:
- req_id, issue_type: "ambiguity", severity: "error"|"warning"|"info", description, suggestion

Return ONLY valid JSON: {"issues": [...]}
Return an empty issues list if no ambiguity issues are found."""


async def ambiguity_check(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    prompt = _load_prompt()
    reqs = state["requirements"]
    logger.info("Running ambiguity check on %d requirements", len(reqs))

    issues, thinking = await invoke_json_batched(
        llm, prompt, reqs, _BATCH_SIZE, "issues",
    )

    logger.info("Found %d ambiguity issues", len(issues))
    out: dict = {"ambiguity_issues": issues}
    if thinking:
        out["thinking_log"] = [{"node": "ambiguity_check", "thinking": thinking}]
    return out

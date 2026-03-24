"""Classify requirements into functional/non-functional and assign categories."""

import logging
from pathlib import Path

from src.config import get_llm
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "req_classifier.txt"


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a software requirements classifier.

For each requirement, determine:
- **type**: "functional" or "non_functional"
- **category**: One of: "business_logic", "user_interface", "data_management", "integration", "authentication", "reporting", "performance", "security", "scalability", "usability", "reliability", "maintainability", "compliance"

Input: a JSON list of structured requirements.
Output: the same list with "type" and "category" fields added to each requirement.

IMPORTANT: Return ALL original fields for each requirement. Only ADD the type and category fields.

Return ONLY valid JSON with no additional text or markdown formatting.
Return JSON: {"requirements": [...]}"""


_BATCH_SIZE = 25


async def req_classifier(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    prompt = _load_prompt()
    original = state["requirements"]
    logger.info("Classifying %d requirements", len(original))

    # Process in batches to avoid context-window overflow
    from src.json_utils import invoke_json_batched
    classified_list, thinking = await invoke_json_batched(
        llm, prompt, original, _BATCH_SIZE, "requirements",
    )

    # Merge type/category from LLM back onto original requirements (prevents data loss)
    classified = {r.get("req_id"): r for r in classified_list}
    merged = []
    for req in original:
        update = classified.get(req.get("req_id"), {})
        merged_req = {**req}
        if "type" in update:
            merged_req["type"] = update["type"]
        if "category" in update:
            merged_req["category"] = update["category"]
        merged.append(merged_req)

    logger.info("Classification complete, merged %d requirements", len(merged))
    out: dict = {"requirements": merged}
    if thinking:
        out["thinking_log"] = [{"node": "req_classifier", "thinking": thinking}]
    return out

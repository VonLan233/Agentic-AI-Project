"""Structure each raw requirement into a formal requirement with ID, title, acceptance criteria."""

import math
import logging
from pathlib import Path

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "req_structurer.txt"
_BATCH_SIZE = 20


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a senior software requirements engineer.

For each raw requirement, produce a structured requirement with:
- **req_id**: Sequential ID (REQ-001, REQ-002, ...)
- **title**: Short descriptive title (max 10 words)
- **description**: Clear requirement statement using "The system shall..." format
- **priority**: "critical" | "high" | "medium" | "low"
- **acceptance_criteria**: List of 2-4 testable conditions

Return ONLY valid JSON with no additional text or markdown formatting.
Return JSON: {"requirements": [{"req_id": "...", "title": "...", "description": "...", "priority": "...", "acceptance_criteria": ["...", ...]}, ...]}"""


async def req_structurer(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    raw_reqs = state["raw_requirements"]
    prompt = _load_prompt()
    logger.info("Structuring %d raw requirements", len(raw_reqs))

    total_batches = math.ceil(len(raw_reqs) / _BATCH_SIZE)
    all_requirements = []
    all_thinking = []

    for batch_idx in range(total_batches):
        start = batch_idx * _BATCH_SIZE
        end = start + _BATCH_SIZE
        batch = raw_reqs[start:end]

        # Use global offset so REQ-IDs don't collide across batches
        numbered = "\n".join(f"{start + i + 1}. {r}" for i, r in enumerate(batch))
        logger.info("Structuring batch %d/%d (%d items, starting at %d)",
                     batch_idx + 1, total_batches, len(batch), start + 1)

        messages = [SystemMessage(content=prompt), HumanMessage(content=numbered)]
        result, thinking = await invoke_json(llm, messages)

        # Fix REQ-IDs to use global offset
        for req in result["requirements"]:
            idx = len(all_requirements) + 1
            req["req_id"] = f"REQ-{idx:03d}"
            all_requirements.append(req)

        if thinking:
            all_thinking.append(thinking)

    logger.info("Structured %d requirements total", len(all_requirements))
    out: dict = {"requirements": all_requirements}
    if all_thinking:
        out["thinking_log"] = [{"node": "req_structurer", "thinking": "\n---\n".join(all_thinking)}]
    return out

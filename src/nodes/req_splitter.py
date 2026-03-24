"""Split bulk text into individual atomic requirements."""

import logging
from pathlib import Path

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "req_splitter.txt"


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a software requirements analyst.

Given a block of text containing software requirements, split it into individual atomic requirements.

Rules:
1. Each requirement should describe ONE testable behavior or constraint.
2. If a sentence contains multiple requirements, split them.
3. Remove filler words and non-requirement text.
4. Preserve all technical details, numbers, and constraints exactly as stated.
5. Do NOT invent requirements that aren't in the original text.
6. Rewrite each requirement as a clear, standalone statement.

Return ONLY valid JSON with no additional text or markdown formatting.
Return JSON: {"requirements": ["requirement 1 text", "requirement 2 text", ...]}"""


async def req_splitter(state: RequirementsState) -> dict:
    llm = get_llm(json_mode=True)
    prompt = _load_prompt()
    logger.info("Splitting requirements from text of length %d", len(state["english_text"]))

    messages = [SystemMessage(content=prompt), HumanMessage(content=state["english_text"])]
    result, thinking = await invoke_json(llm, messages)
    requirements = result["requirements"]

    logger.info("Split into %d atomic requirements", len(requirements))
    out = {"raw_requirements": requirements}
    if thinking:
        out["thinking_log"] = [{"node": "req_splitter", "thinking": thinking}]
    return out

"""Generate a structured requirements document (SRS-style) in Markdown.

Produces a professional Software Requirements Specification document
including sections for functional requirements, non-functional requirements,
quality report, traceability matrix, and glossary.
"""

import json
import logging
from pathlib import Path

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import get_thinking
from src.state import RequirementsState

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "doc_generate.txt"


def _load_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return FALLBACK_PROMPT


FALLBACK_PROMPT = """You are a senior technical writer producing a Software Requirements Specification (SRS) document.

Given structured requirements and a quality report, generate a professional Markdown document with the following sections:

1. **Document Header** — Title, date, version, quality score displayed prominently
2. **Executive Summary** — Total number of requirements, breakdown by type (functional/non-functional) and category, overall quality score with interpretation
3. **Functional Requirements** — Grouped by category (business_logic, user_interface, data_management, etc.), each requirement with:
   - ID, Title, Priority (as badge)
   - Description
   - Acceptance Criteria (numbered list)
   - Quality issues (if any, displayed as warnings/notes)
4. **Non-Functional Requirements** — Same structure as functional, grouped by category (performance, security, scalability, etc.)
5. **Quality Report**
   - Summary statistics table (total issues, errors, warnings, info)
   - Issues breakdown by type (ambiguity, conflict, completeness)
   - Detailed issues table with columns: Req ID, Issue Type, Severity, Description, Suggestion
6. **Traceability Matrix** — Table mapping Requirement ID to Category, Priority, Type, and Quality Status (pass/issues found)
7. **Appendix** — Glossary of technical terms if any were preserved during translation

Use clean Markdown formatting with proper tables, headers (##, ###), bullet lists, and emphasis. Be concise but complete. Do not add requirements or information not present in the input data."""


async def doc_generate(state: RequirementsState) -> dict:
    """Generate a complete SRS-style Markdown document.

    Args:
        state: Current graph state with requirements, quality_report, and quality_score.

    Returns:
        Dict with requirements_document containing the formatted Markdown.
    """
    llm = get_llm()
    prompt = _load_prompt()

    # Build context for the LLM
    preserved_terms = state.get("preserved_terms", [])
    context_parts = [
        f"## Requirements\n{json.dumps(state['requirements'], indent=2)}",
        f"\n\n## Quality Report\n{json.dumps(state['quality_report'], indent=2)}",
        f"\n\n## Quality Score: {state['quality_score']}",
    ]
    if preserved_terms:
        context_parts.append(
            f"\n\n## Preserved Technical Terms\n{json.dumps(preserved_terms)}"
        )

    context = "".join(context_parts)

    logger.info("Generating SRS document for %d requirements", len(state["requirements"]))

    response = await llm.ainvoke([
        SystemMessage(content=prompt),
        HumanMessage(content=context),
    ])

    thinking = get_thinking(response)
    logger.info("SRS document generated, length: %d chars", len(response.content))
    out = {"requirements_document": response.content}
    if thinking:
        out["thinking_log"] = [{"node": "doc_generate", "thinking": thinking}]
    return out

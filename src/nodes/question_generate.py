"""Generate supplementary clarification questions for requirements with quality issues."""

import json
import logging

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a requirements analyst. Given a list of requirements and their quality issues,
generate targeted clarification questions that a business analyst should ask stakeholders to resolve
the identified defects.

For each requirement that has error or warning level issues, generate 1-2 specific questions.

Return JSON:
{
  "questions": [
    {
      "req_id": "REQ-001",
      "question": "What is the maximum acceptable response time for the login endpoint?",
      "target_defect": "ambiguity — vague performance requirement"
    }
  ]
}

Rules:
- Only generate questions for requirements with error or warning severity issues
- Questions should be specific, actionable, and directly address the identified defect
- Each question should help eliminate ambiguity, resolve conflicts, or fill gaps
- Return an empty questions list if there are no error/warning issues"""


async def question_generate(state: RequirementsState) -> dict:
    """Generate supplementary questions based on quality check results.

    Args:
        state: Current graph state with requirements and quality_report populated.

    Returns:
        Dict with supplementary_questions list.
    """
    quality_report = state.get("quality_report", {})
    all_issues = quality_report.get("all_issues", [])
    requirements = state.get("requirements", [])

    # Only process requirements with error/warning issues
    actionable_issues = [
        i for i in all_issues if i.get("severity") in ("error", "warning")
    ]

    if not actionable_issues:
        logger.info("No error/warning issues — skipping question generation")
        return {"supplementary_questions": []}

    # Build context for LLM
    req_map = {r.get("req_id", ""): r for r in requirements}
    context_items = []
    for issue in actionable_issues:
        rid = issue.get("req_id", "")
        req = req_map.get(rid, {})
        context_items.append({
            "req_id": rid,
            "title": req.get("title", ""),
            "description": req.get("description", ""),
            "issue_type": issue.get("issue_type", ""),
            "severity": issue.get("severity", ""),
            "issue_description": issue.get("description", ""),
        })

    llm = get_llm(json_mode=True)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=json.dumps(context_items, indent=2)),
    ]

    result, thinking = await invoke_json(llm, messages)
    questions = result.get("questions", [])

    # Add status field to each question
    for q in questions:
        q["status"] = "open"

    logger.info("Generated %d supplementary questions", len(questions))

    out: dict = {"supplementary_questions": questions}
    if thinking:
        out["thinking_log"] = [{"node": "question_generate", "thinking": thinking}]
    return out

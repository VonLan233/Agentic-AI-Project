"""Merge quality check results into a unified quality report.

This is a pure Python function (no LLM call) that:
- Aggregates issues from ambiguity, conflict, and completeness checks
- Computes a quality score using the formula:
  score = 1.0 - (errors * 0.15 + warnings * 0.05 + info * 0.01) / total_reqs
- Groups issues by requirement ID for easy lookup
- Produces summary statistics by type and severity
"""

import logging

from src.state import RequirementsState

logger = logging.getLogger(__name__)


async def quality_merge(state: RequirementsState) -> dict:
    """Merge all quality check results into a unified report with score.

    This node runs after the three parallel quality checks fan-in.
    It aggregates all issues, computes statistics, and calculates
    an overall quality score.

    Args:
        state: Current graph state with ambiguity_issues, conflict_issues,
               and completeness_issues populated.

    Returns:
        Dict with quality_report (summary + all issues) and quality_score (0.0-1.0).
    """
    ambiguity_issues = state.get("ambiguity_issues", [])
    conflict_issues = state.get("conflict_issues", [])
    completeness_issues = state.get("completeness_issues", [])

    all_issues = ambiguity_issues + conflict_issues + completeness_issues

    total_reqs = len(state.get("requirements", []))
    error_count = sum(1 for i in all_issues if i.get("severity") == "error")
    warning_count = sum(1 for i in all_issues if i.get("severity") == "warning")
    info_count = sum(1 for i in all_issues if i.get("severity") == "info")

    # Quality score: start at 1.0, deduct for issues relative to total requirements
    score = 1.0
    if total_reqs > 0:
        deduction = (
            (error_count * 0.15 + warning_count * 0.05 + info_count * 0.01)
            / total_reqs
        )
        score -= deduction
    score = max(0.0, min(1.0, score))

    # Group issues by requirement ID for easy lookup
    issues_by_req: dict[str, list[dict]] = {}
    for issue in all_issues:
        rid = issue.get("req_id", "GENERAL")
        issues_by_req.setdefault(rid, []).append(issue)

    quality_report = {
        "total_requirements": total_reqs,
        "total_issues": len(all_issues),
        "errors": error_count,
        "warnings": warning_count,
        "info": info_count,
        "issues_by_type": {
            "ambiguity": len(ambiguity_issues),
            "conflict": len(conflict_issues),
            "completeness": len(completeness_issues),
        },
        "issues_by_requirement": issues_by_req,
        "all_issues": all_issues,
    }

    logger.info(
        "Quality merge complete: %d total issues (E:%d W:%d I:%d), score=%.2f",
        len(all_issues),
        error_count,
        warning_count,
        info_count,
        score,
    )

    return {
        "quality_report": quality_report,
        "quality_score": round(score, 2),
    }

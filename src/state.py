"""Agent state definition for the Requirements Analysis workflow.

Defines the full TypedDict state that flows through the LangGraph StateGraph,
along with structured types for individual requirements and quality issues.
"""

import operator
from typing import Annotated, TypedDict, Literal, Optional


class Requirement(TypedDict, total=False):
    """A single structured requirement."""

    req_id: str                       # e.g., "REQ-001"
    title: str                        # Short title
    description: str                  # Full requirement text
    type: Literal["functional", "non_functional"]
    category: str                     # e.g., "performance", "security", "UI", "business_logic"
    priority: Literal["critical", "high", "medium", "low"]
    acceptance_criteria: list[str]    # Testable conditions
    source: str                       # Original text / speaker
    original_language: str            # Language of the source


class QualityIssue(TypedDict, total=False):
    """A quality issue found in a requirement."""

    req_id: str
    issue_type: Literal["ambiguity", "conflict", "incomplete", "untestable"]
    severity: Literal["error", "warning", "info"]
    description: str
    suggestion: str                   # How to fix it
    related_req_ids: list[str]        # For conflicts


class RequirementsState(TypedDict, total=False):
    """Full state flowing through the requirements analysis graph.

    Fields are grouped by pipeline stage. All fields use total=False
    since different nodes populate different subsets.
    """

    # --- Input ---
    input_type: Literal["text", "voice", "document"]
    raw_input: str                    # Original user input (text)
    audio_path: Optional[str]         # Path to uploaded audio file
    document_path: Optional[str]      # Path to uploaded PDF/DOCX

    # --- Preprocessing ---
    raw_text: str                     # Transcribed or parsed text
    detected_language: str            # e.g., "en", "zh", "ms", "Chinese (Simplified)"
    english_text: str                 # Standardized English text
    preserved_terms: list[str]        # Technical terms kept untranslated

    # --- Splitting ---
    raw_requirements: list[str]       # Individual requirement texts (split from bulk)

    # --- Structuring ---
    requirements: list[Requirement]   # Structured requirements

    # --- Quality Checks ---
    ambiguity_issues: list[QualityIssue]
    conflict_issues: list[QualityIssue]
    completeness_issues: list[QualityIssue]

    # --- Merged Quality Report ---
    quality_report: dict              # Summary stats + all issues
    quality_score: float              # 0.0 - 1.0

    # --- Supplementary Questions ---
    supplementary_questions: list[dict]  # [{req_id, question, target_defect, status}]

    # --- Original Transcript ---
    original_transcript: str          # Original-language transcript before translation

    # --- Output ---
    requirements_document: str        # Final structured Markdown document
    report_translated: str            # Document in user's original language
    output_language: str              # Target output language
    translations: dict                # {en/zh/ms: {requirements, issues, questions, document}}

    # --- Thinking Chain (accumulated across nodes) ---
    thinking_log: Annotated[list[dict], operator.add]  # [{node, thinking}, ...]

    # --- Session ---
    session_id: str
    error: Optional[str]

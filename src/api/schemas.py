"""API request and response models for the Requirements Analysis Agent."""

from pydantic import BaseModel, Field


class TextAnalysisRequest(BaseModel):
    """Request body for text-based requirement analysis."""

    text: str = Field(
        ...,
        description="Raw requirements text to analyze. Can be in any supported language.",
        min_length=1,
    )
    language: str | None = Field(
        default=None,
        description="Optional language hint (e.g., 'zh', 'en', 'ms'). Auto-detected if omitted.",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "text": (
                        "The system should allow users to register with email and password. "
                        "Users must be able to reset their password via email link."
                    ),
                    "language": None,
                }
            ]
        }
    }


class RequirementDetail(BaseModel):
    """A single structured requirement in the response."""

    req_id: str
    title: str
    description: str
    type: str | None = None
    category: str | None = None
    priority: str | None = None
    acceptance_criteria: list[str] = Field(default_factory=list)


class RequirementsReport(BaseModel):
    """Full analysis report returned by all analysis endpoints."""

    session_id: str = Field(description="Unique session identifier for this analysis run")
    total_requirements: int = Field(description="Number of requirements extracted")
    quality_score: float = Field(
        description="Overall quality score from 0.0 (poor) to 1.0 (excellent)",
        ge=0.0,
        le=1.0,
    )
    requirements: list[dict] = Field(description="List of structured requirements")
    quality_report: dict = Field(description="Detailed quality analysis report")
    document: str = Field(description="Generated SRS-style Markdown document")
    output_language: str = Field(
        description="Language of the output document (same as input language)"
    )
    original_transcript: str = Field(
        default="",
        description="Original-language transcript before translation"
    )
    supplementary_questions: list[dict] = Field(
        default_factory=list,
        description="Clarification questions generated from quality issues"
    )
    translations: dict = Field(
        default_factory=dict,
        description="Pre-computed translations {en/zh/ms: {requirements, issues, questions, document}}"
    )
    thinking_log: list[dict] = Field(
        default_factory=list,
        description="Thinking chain from each workflow node (when using thinking-capable models)"
    )

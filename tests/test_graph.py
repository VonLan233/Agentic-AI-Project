"""End-to-end integration tests for the full requirements analysis workflow.

These tests require LLM API access and are intended to be run
with valid API keys configured in the environment.

Mark with @pytest.mark.integration to separate from unit tests.
"""

import pytest

from src.graph import compile_graph


@pytest.mark.asyncio
@pytest.mark.integration
async def test_full_text_workflow():
    """End-to-end test: English text input through the full pipeline.

    Verifies that the complete workflow produces:
    - Structured requirements with IDs
    - Quality score between 0 and 1
    - A requirements document
    - Ambiguity detection (the word "quickly" should be flagged)
    """
    app = compile_graph()
    result = await app.ainvoke(
        {
            "raw_input": (
                "The system should allow users to register with email and password. "
                "Users must be able to reset their password via email link. "
                "The dashboard should load quickly. "
                "Admin users can view all user activity logs."
            ),
        },
        config={"configurable": {"thread_id": "test-e2e-1"}},
    )

    # Should extract at least 3 requirements
    assert len(result.get("requirements", [])) >= 3

    # Quality score should be computed
    assert result.get("quality_score") is not None
    assert 0.0 <= result["quality_score"] <= 1.0

    # Should generate a document
    assert result.get("requirements_document")
    assert len(result["requirements_document"]) > 100

    # "quickly" should trigger at least one ambiguity issue
    assert len(result.get("ambiguity_issues", [])) > 0

    # Quality report should exist
    assert result.get("quality_report") is not None
    assert "total_issues" in result["quality_report"]


@pytest.mark.asyncio
@pytest.mark.integration
async def test_chinese_input_workflow():
    """End-to-end test: Chinese text input with language detection and translation.

    Verifies that:
    - Language is detected as Chinese
    - Requirements are extracted from translated text
    - Output is translated back to Chinese
    """
    app = compile_graph()
    result = await app.ainvoke(
        {
            "raw_input": (
                "系统需要支持用户注册和登录功能，使用JWT认证。"
                "管理员可以管理所有用户的权限。"
                "系统要支持至少1000个并发用户。"
            ),
        },
        config={"configurable": {"thread_id": "test-e2e-zh"}},
    )

    # Should detect Chinese
    detected = result.get("detected_language", "").lower()
    assert any(
        lang in detected for lang in ("zh", "chinese", "chinese (simplified)")
    ), f"Expected Chinese, got: {detected}"

    # Should extract requirements
    assert len(result.get("requirements", [])) >= 3

    # Should have a translated output
    assert result.get("report_translated")
    assert len(result["report_translated"]) > 100

    # Quality score should be present
    assert result.get("quality_score") is not None


@pytest.mark.asyncio
async def test_graph_compiles_successfully():
    """Verify that the graph compiles without errors."""
    app = compile_graph()
    assert app is not None

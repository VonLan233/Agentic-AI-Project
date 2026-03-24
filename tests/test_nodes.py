"""Unit tests for individual workflow nodes.

Tests input_router (pure logic) and quality_merge (pure computation)
without requiring LLM API calls.
"""

import pytest

from src.nodes.input_router import input_router
from src.nodes.quality_merge import quality_merge


class TestInputRouter:
    """Tests for the input_router node."""

    @pytest.mark.asyncio
    async def test_routes_text_input(self):
        """Text input should set input_type='text' and pass raw_input to raw_text."""
        state = {"raw_input": "The system shall support user login"}
        result = await input_router(state)
        assert result["input_type"] == "text"
        assert result["raw_text"] == "The system shall support user login"

    @pytest.mark.asyncio
    async def test_routes_audio_input(self):
        """Audio input should set input_type='voice'."""
        state = {"audio_path": "/tmp/test.wav"}
        result = await input_router(state)
        assert result["input_type"] == "voice"
        assert "raw_text" not in result

    @pytest.mark.asyncio
    async def test_routes_document_input(self):
        """Document input should set input_type='document'."""
        state = {"document_path": "/tmp/requirements.pdf"}
        result = await input_router(state)
        assert result["input_type"] == "document"
        assert "raw_text" not in result

    @pytest.mark.asyncio
    async def test_audio_takes_precedence_over_document(self):
        """When both audio and document are present, audio takes precedence."""
        state = {"audio_path": "/tmp/test.wav", "document_path": "/tmp/doc.pdf"}
        result = await input_router(state)
        assert result["input_type"] == "voice"

    @pytest.mark.asyncio
    async def test_empty_state_defaults_to_text(self):
        """Empty state should default to text input with empty raw_text."""
        state = {}
        result = await input_router(state)
        assert result["input_type"] == "text"
        assert result["raw_text"] == ""


class TestQualityMerge:
    """Tests for the quality_merge node."""

    @pytest.mark.asyncio
    async def test_merges_all_issues(self, sample_quality_state):
        """Should aggregate issues from all three quality checks."""
        result = await quality_merge(sample_quality_state)

        report = result["quality_report"]
        assert report["total_issues"] == 4
        assert report["errors"] == 1
        assert report["warnings"] == 2
        assert report["info"] == 1

    @pytest.mark.asyncio
    async def test_quality_score_calculation(self, sample_quality_state):
        """Quality score should follow the formula: 1.0 - (E*0.15 + W*0.05 + I*0.01) / total_reqs."""
        result = await quality_merge(sample_quality_state)

        # 4 requirements, 1 error, 2 warnings, 1 info
        # score = 1.0 - (1*0.15 + 2*0.05 + 1*0.01) / 4 = 1.0 - 0.26/4 = 1.0 - 0.065 = 0.935
        expected_score = round(1.0 - (0.15 + 0.10 + 0.01) / 4, 2)
        assert result["quality_score"] == expected_score

    @pytest.mark.asyncio
    async def test_quality_score_bounds(self):
        """Quality score should be clamped to [0.0, 1.0]."""
        # Many errors on a single requirement should not go below 0
        state = {
            "requirements": [{"req_id": "REQ-001"}],
            "ambiguity_issues": [
                {"req_id": "REQ-001", "severity": "error", "issue_type": "ambiguity"}
                for _ in range(20)
            ],
            "conflict_issues": [],
            "completeness_issues": [],
        }
        result = await quality_merge(state)
        assert result["quality_score"] >= 0.0
        assert result["quality_score"] <= 1.0

    @pytest.mark.asyncio
    async def test_perfect_score_no_issues(self):
        """No issues should result in a perfect score of 1.0."""
        state = {
            "requirements": [{"req_id": "REQ-001"}, {"req_id": "REQ-002"}],
            "ambiguity_issues": [],
            "conflict_issues": [],
            "completeness_issues": [],
        }
        result = await quality_merge(state)
        assert result["quality_score"] == 1.0
        assert result["quality_report"]["total_issues"] == 0

    @pytest.mark.asyncio
    async def test_issues_by_type_breakdown(self, sample_quality_state):
        """Should correctly count issues by type."""
        result = await quality_merge(sample_quality_state)

        by_type = result["quality_report"]["issues_by_type"]
        assert by_type["ambiguity"] == 2
        assert by_type["conflict"] == 0
        assert by_type["completeness"] == 2

    @pytest.mark.asyncio
    async def test_issues_grouped_by_requirement(self, sample_quality_state):
        """Should group issues by requirement ID."""
        result = await quality_merge(sample_quality_state)

        by_req = result["quality_report"]["issues_by_requirement"]
        assert "REQ-003" in by_req
        assert len(by_req["REQ-003"]) == 2
        assert "GENERAL" in by_req
        assert len(by_req["GENERAL"]) == 1

    @pytest.mark.asyncio
    async def test_empty_requirements_list(self):
        """Should handle empty requirements gracefully."""
        state = {
            "requirements": [],
            "ambiguity_issues": [],
            "conflict_issues": [],
            "completeness_issues": [],
        }
        result = await quality_merge(state)
        assert result["quality_score"] == 1.0
        assert result["quality_report"]["total_requirements"] == 0

    @pytest.mark.asyncio
    async def test_missing_issue_lists(self):
        """Should handle missing issue lists gracefully."""
        state = {
            "requirements": [{"req_id": "REQ-001"}],
        }
        result = await quality_merge(state)
        assert result["quality_score"] == 1.0
        assert result["quality_report"]["total_issues"] == 0

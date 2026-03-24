"""End-to-end tests with mocked LLM — no API keys needed.

Patches get_llm() at every node module to return a FakeLLM.
Validates the full pipeline including parallel quality checks.
"""

import json
from unittest.mock import patch

import pytest
from langchain_core.messages import AIMessage


_LLM_PATCH_TARGETS = [
    "src.nodes.language_detect.get_llm",
    "src.nodes.req_splitter.get_llm",
    "src.nodes.req_structurer.get_llm",
    "src.nodes.req_classifier.get_llm",
    "src.nodes.ambiguity_check.get_llm",
    "src.nodes.conflict_check.get_llm",
    "src.nodes.completeness_check.get_llm",
    "src.nodes.doc_generate.get_llm",
    "src.nodes.translate_output.get_llm",
]


class FakeChatModel:
    """Mock LLM that routes responses based on system prompt content."""

    async def ainvoke(self, messages, **kwargs):
        system = messages[0].content if messages else ""
        human = messages[1].content if len(messages) > 1 else ""

        # language_detect (detection phase)
        if "language detection" in system.lower():
            return AIMessage(content=json.dumps({
                "detected_language": "English",
                "english_text": human,
                "preserved_terms": ["API", "JWT", "CRUD"],
            }))

        # req_splitter
        if "split" in system.lower() and "atomic" in system.lower():
            return AIMessage(content=json.dumps({
                "requirements": [
                    "The system shall allow users to register with email and password",
                    "The system shall allow users to reset their password via email link",
                    "The dashboard shall load within 2 seconds",
                    "Admin users shall be able to view all user activity logs",
                ]
            }))

        # req_structurer
        if "req_id" in system and "acceptance_criteria" in system:
            return AIMessage(content=json.dumps({
                "requirements": [
                    {
                        "req_id": "REQ-001", "title": "User Registration",
                        "description": "The system shall allow users to register with email and password.",
                        "priority": "high",
                        "acceptance_criteria": ["Valid email+password → account created", "Duplicate email → error"],
                    },
                    {
                        "req_id": "REQ-002", "title": "Password Reset",
                        "description": "The system shall allow users to reset their password via email link.",
                        "priority": "high",
                        "acceptance_criteria": ["Registered email → reset link sent", "Valid link → password updated"],
                    },
                    {
                        "req_id": "REQ-003", "title": "Dashboard Performance",
                        "description": "The dashboard shall load within 2 seconds.",
                        "priority": "medium",
                        "acceptance_criteria": ["Dashboard loads within 2s under normal conditions"],
                    },
                    {
                        "req_id": "REQ-004", "title": "Admin Activity Logs",
                        "description": "Admin users shall be able to view all user activity logs.",
                        "priority": "medium",
                        "acceptance_criteria": ["Admin sees log with timestamps", "Non-admin access denied"],
                    },
                ]
            }))

        # req_classifier
        if "functional" in system and "non_functional" in system and "category" in system:
            return AIMessage(content=json.dumps({
                "requirements": [
                    {"req_id": "REQ-001", "title": "User Registration",
                     "description": "The system shall allow users to register with email and password.",
                     "priority": "high", "type": "functional", "category": "authentication",
                     "acceptance_criteria": ["Valid email+password → account created"]},
                    {"req_id": "REQ-002", "title": "Password Reset",
                     "description": "The system shall allow users to reset their password via email link.",
                     "priority": "high", "type": "functional", "category": "authentication",
                     "acceptance_criteria": ["Registered email → reset link sent"]},
                    {"req_id": "REQ-003", "title": "Dashboard Performance",
                     "description": "The dashboard shall load within 2 seconds.",
                     "priority": "medium", "type": "non_functional", "category": "performance",
                     "acceptance_criteria": ["Dashboard loads within 2s"]},
                    {"req_id": "REQ-004", "title": "Admin Activity Logs",
                     "description": "Admin users shall be able to view all user activity logs.",
                     "priority": "medium", "type": "functional", "category": "reporting",
                     "acceptance_criteria": ["Admin sees activity log"]},
                ]
            }))

        # ambiguity_check
        if "ambiguity" in system.lower() and "vague" in system.lower():
            return AIMessage(content=json.dumps({
                "issues": [
                    {
                        "req_id": "REQ-003", "issue_type": "ambiguity", "severity": "warning",
                        "description": "'within 2 seconds' lacks network condition spec.",
                        "suggestion": "Specify network conditions and concurrent users.",
                    },
                ]
            }))

        # conflict_check
        if "conflict" in system.lower() and "contradiction" in system.lower():
            return AIMessage(content=json.dumps({"issues": []}))

        # doc_generate (check BEFORE completeness — both may contain "completeness")
        if "SRS" in system or "Software Requirements Specification" in system:
            return AIMessage(content=(
                "# Software Requirements Specification\n\n"
                "## 1. Executive Summary\n"
                "4 requirements extracted. Quality score: 0.97.\n\n"
                "## 2. Functional Requirements\n"
                "- REQ-001: User Registration [HIGH]\n"
                "- REQ-002: Password Reset [HIGH]\n"
                "- REQ-004: Admin Activity Logs [MEDIUM]\n\n"
                "## 3. Non-Functional Requirements\n"
                "- REQ-003: Dashboard Performance [MEDIUM]\n\n"
                "## 4. Quality Report\n"
                "| ID | Type | Severity |\n"
                "|-----|------|----------|\n"
                "| REQ-003 | ambiguity | warning |\n"
                "| GENERAL | incomplete | warning |\n"
            ))

        # completeness_check (after doc_generate to avoid false match)
        if "completeness" in system.lower() and "gap" in system.lower():
            return AIMessage(content=json.dumps({
                "issues": [
                    {
                        "req_id": "GENERAL", "issue_type": "incomplete", "severity": "warning",
                        "description": "No security requirements specified.",
                        "suggestion": "Add data encryption requirements.",
                    },
                    {
                        "req_id": "REQ-001", "issue_type": "incomplete", "severity": "info",
                        "description": "No password complexity requirements.",
                        "suggestion": "Add password policy.",
                    },
                ]
            }))

        # translate_output: structured translation (JSON array with "idx" keys)
        if "translator" in system.lower() and '"idx"' in human:
            items = json.loads(human)
            if not isinstance(items, list):
                items = []
            # Detect which type based on fields
            if items and "title" in items[0]:
                result = {"requirements": [
                    {"idx": r["idx"], "title": f"translated_{r['title']}", "description": f"translated_{r['description']}",
                     "acceptance_criteria": [f"translated_{c}" for c in r.get("acceptance_criteria", [])]}
                    for r in items
                ]}
            elif items and "suggestion" in items[0]:
                result = {"issues": [
                    {"idx": iss["idx"], "description": f"translated_{iss['description']}", "suggestion": f"translated_{iss['suggestion']}"}
                    for iss in items
                ]}
            elif items and "question" in items[0]:
                result = {"questions": [
                    {"idx": q["idx"], "question": f"translated_{q['question']}"}
                    for q in items
                ]}
            else:
                result = {}
            return AIMessage(content=json.dumps(result))

        # translate_output: document translation (plain text)
        if "translator" in system.lower():
            return AIMessage(content="# Translated Document\n\nTranslated content.")

        return AIMessage(content="{}")


def _apply_patches(fake_llm):
    patches = [patch(t, return_value=fake_llm) for t in _LLM_PATCH_TARGETS]
    return patches


@pytest.mark.asyncio
async def test_full_text_workflow_mocked():
    """Full E2E: English text → structured requirements + quality report + 3-language translations."""
    fake = FakeChatModel()
    patches = _apply_patches(fake)
    for p in patches:
        p.start()

    try:
        from src.graph import compile_graph
        app = compile_graph()

        result = await app.ainvoke(
            {
                "raw_input": (
                    "The system should allow users to register. "
                    "Users must reset their password. "
                    "The dashboard should load within 2 seconds. "
                    "Admin users can view activity logs."
                ),
            },
            config={"configurable": {"thread_id": "mock-1"}},
        )

        # Pipeline completed
        assert result["input_type"] == "text"
        assert result["detected_language"] == "English"
        assert len(result["requirements"]) == 4
        assert result["requirements"][0]["req_id"] == "REQ-001"
        assert result["requirements"][0]["type"] == "functional"

        # Quality checks
        assert len(result["ambiguity_issues"]) == 1
        assert len(result["conflict_issues"]) == 0
        assert len(result["completeness_issues"]) == 2

        # Quality merge
        assert result["quality_report"]["total_issues"] == 3
        assert 0.0 <= result["quality_score"] <= 1.0

        # Document generated
        assert "Software Requirements Specification" in result["requirements_document"]

        # Translations dict with all 3 languages
        translations = result["translations"]
        assert "en" in translations
        assert "zh" in translations
        assert "ms" in translations

        # English version has original content
        assert translations["en"]["requirements"][0]["title"] == "User Registration"
        assert "Software Requirements Specification" in translations["en"]["document"]

        # zh/ms versions have translated content
        assert "translated_" in translations["zh"]["requirements"][0]["title"]
        assert "translated_" in translations["ms"]["requirements"][0]["title"]

        # Backward compat
        assert result["output_language"] == "English"
    finally:
        for p in patches:
            p.stop()


@pytest.mark.asyncio
async def test_parallel_quality_checks():
    """Verify all 4 agent subgraphs execute in the correct order."""
    fake = FakeChatModel()
    patches = _apply_patches(fake)
    for p in patches:
        p.start()

    try:
        from src.graph import compile_graph
        app = compile_graph()

        executed_nodes = []
        async for event in app.astream(
            {"raw_input": "The system shall support login."},
            config={"configurable": {"thread_id": "mock-parallel"}},
            stream_mode="updates",
        ):
            for node_name in event:
                executed_nodes.append(node_name)

        # All 4 agent subgraphs must execute
        assert "preprocessing" in executed_nodes
        assert "structuring" in executed_nodes
        assert "quality" in executed_nodes
        assert "output" in executed_nodes

        # Correct ordering: preprocessing → structuring → quality → output
        assert executed_nodes.index("preprocessing") < executed_nodes.index("structuring")
        assert executed_nodes.index("structuring") < executed_nodes.index("quality")
        assert executed_nodes.index("quality") < executed_nodes.index("output")
    finally:
        for p in patches:
            p.stop()


@pytest.mark.asyncio
async def test_chinese_input_triggers_translation():
    """Chinese input → detect language → pre-translate to all 3 languages."""

    class ChineseFake(FakeChatModel):
        async def ainvoke(self, messages, **kwargs):
            system = messages[0].content if messages else ""
            human = messages[1].content if len(messages) > 1 else ""
            if "language detection" in system.lower():
                return AIMessage(content=json.dumps({
                    "detected_language": "Chinese (Simplified)",
                    "english_text": "The system shall support user registration and login with JWT.",
                    "preserved_terms": ["JWT", "API"],
                }))
            # language_detect translation phase (to English, plain text mode)
            if "professional translator" in system.lower() and "to english" in system.lower():
                return AIMessage(content="The system shall support user registration and login with JWT.")
            # translate_output: structured translation (JSON array with "idx" keys)
            if "translator" in system.lower() and '"idx"' in human:
                items = json.loads(human)
                if not isinstance(items, list):
                    items = []
                if items and "title" in items[0]:
                    result = {"requirements": [
                        {"idx": r["idx"], "title": f"翻译_{r['title']}", "description": f"翻译_{r['description']}",
                         "acceptance_criteria": [f"翻译_{c}" for c in r.get("acceptance_criteria", [])]}
                        for r in items
                    ]}
                elif items and "suggestion" in items[0]:
                    result = {"issues": [
                        {"idx": iss["idx"], "description": f"翻译_{iss['description']}", "suggestion": f"翻译_{iss['suggestion']}"}
                        for iss in items
                    ]}
                elif items and "question" in items[0]:
                    result = {"questions": [
                        {"idx": q["idx"], "question": f"翻译_{q['question']}"}
                        for q in items
                    ]}
                else:
                    result = {}
                return AIMessage(content=json.dumps(result))
            # translate_output: document translation (plain text)
            if "technical translator" in system.lower():
                return AIMessage(content="# 软件需求规格说明书\n\n翻译后的中文文档。")
            return await super().ainvoke(messages, **kwargs)

    fake = ChineseFake()
    patches = _apply_patches(fake)
    for p in patches:
        p.start()

    try:
        from src.graph import compile_graph
        app = compile_graph()

        result = await app.ainvoke(
            {"raw_input": "系统需要支持用户注册和登录功能，使用JWT认证。"},
            config={"configurable": {"thread_id": "mock-zh"}},
        )

        assert "chinese" in result["detected_language"].lower()
        assert result["output_language"] == "Chinese (Simplified)"
        assert "软件需求规格说明书" in result["report_translated"]

        # All 3 language versions should be pre-computed
        translations = result["translations"]
        assert "en" in translations
        assert "zh" in translations
        assert "ms" in translations

        # English version has original (English) content
        en_reqs = translations["en"]["requirements"]
        assert en_reqs[0]["title"] == "User Registration"

        # zh/ms versions have translated content
        zh_reqs = translations["zh"]["requirements"]
        assert "翻译_" in zh_reqs[0]["title"]
    finally:
        for p in patches:
            p.stop()


@pytest.mark.asyncio
async def test_quality_score_computation():
    """Verify quality score = 1.0 - (errors*0.15 + warnings*0.05 + info*0.01) / total_reqs."""
    fake = FakeChatModel()
    patches = _apply_patches(fake)
    for p in patches:
        p.start()

    try:
        from src.graph import compile_graph
        app = compile_graph()

        result = await app.ainvoke(
            {"raw_input": "The system shall support login."},
            config={"configurable": {"thread_id": "mock-score"}},
        )

        # 4 requirements, 0 errors, 2 warnings, 1 info
        # score = 1.0 - (0*0.15 + 2*0.05 + 1*0.01) / 4 = 1.0 - 0.11/4 = 0.9725 → 0.97
        expected = round(1.0 - (0.10 + 0.01) / 4, 2)
        assert result["quality_score"] == expected
    finally:
        for p in patches:
            p.stop()

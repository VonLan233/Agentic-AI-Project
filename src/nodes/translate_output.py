"""Translate the requirements document and structured data to all supported languages.

Produces a `translations` dict with pre-computed en/zh/ms versions so the
frontend can switch languages instantly without additional API calls.
"""

import asyncio
import copy
import json
import logging

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json
from src.state import RequirementsState

logger = logging.getLogger(__name__)

LANGUAGES = {
    "en": "English",
    "zh": "Chinese (Simplified)",
    "ms": "Bahasa Melayu (Malay)",
}

DOC_TRANSLATE_PROMPT = """You are a professional technical translator for software documentation.

Translate the requirements document from English to {target_language}.

Rules:
- Preserve ALL technical terms untranslated: {preserved_terms}
- Preserve requirement IDs (REQ-001, REQ-002, etc.) exactly as-is
- Preserve code identifiers, API names, variable names, and acronyms
- Maintain the original Markdown formatting exactly (tables, headers, lists, bold, italic)
- Use formal/professional register appropriate for technical documents
- For Chinese: use Simplified Chinese unless the original was Traditional Chinese
- For Malay: use standard Bahasa Melayu
- Do NOT translate column headers in tables that are standard technical terms
- Translate section headers and descriptive text while keeping technical content intact"""

TRANSLATE_REQS_PROMPT = """You are a professional technical translator.

Translate the following JSON array from English to {target_language}.
Preserve ALL technical terms untranslated: {preserved_terms}
Preserve requirement IDs (REQ-001 etc.), code identifiers, and API names exactly as-is.

Each item has "idx", "title", "description", "acceptance_criteria".
Translate title, description, and each item in acceptance_criteria.

IMPORTANT: Do NOT use double quotes (") inside translated text. Use single quotes (') or angle quotes (《》) instead.

Return a JSON object: {{"requirements": [...]}} with the same "idx" values.
Do NOT add or remove any entries. Return ONLY valid JSON."""

TRANSLATE_ISSUES_PROMPT = """You are a professional technical translator.

Translate the following JSON array from English to {target_language}.
Preserve ALL technical terms untranslated: {preserved_terms}

Each item has "idx", "description", "suggestion". Translate description and suggestion.

IMPORTANT: Do NOT use double quotes (") inside translated text. Use single quotes (') or angle quotes (《》) instead.

Return a JSON object: {{"issues": [...]}} with the same "idx" values.
Do NOT add or remove any entries. Return ONLY valid JSON."""

TRANSLATE_QUESTIONS_PROMPT = """You are a professional technical translator.

Translate the following JSON array from English to {target_language}.
Preserve ALL technical terms untranslated: {preserved_terms}

Each item has "idx", "question". Translate the question field.

IMPORTANT: Do NOT use double quotes (") inside translated text. Use single quotes (') or angle quotes (《》) instead.

Return a JSON object: {{"questions": [...]}} with the same "idx" values.
Do NOT add or remove any entries. Return ONLY valid JSON."""


async def translate_output(state: RequirementsState) -> dict:
    """Translate the final document and structured data to all supported languages.

    Always produces translations for en, zh, and ms so that the frontend
    can switch languages instantly.
    """
    llm = get_llm()
    preserved = ", ".join(state.get("preserved_terms", []))

    reqs = state.get("requirements", [])
    quality_report = state.get("quality_report", {})
    all_issues = quality_report.get("all_issues", [])
    questions = state.get("supplementary_questions", [])
    en_doc = state["requirements_document"]
    detected = state.get("detected_language", "English")

    # English version — always available from the processing pipeline
    en_version = {
        "requirements": copy.deepcopy(reqs),
        "issues": copy.deepcopy(all_issues),
        "questions": copy.deepcopy(questions),
        "document": en_doc,
    }
    translations = {"en": en_version}

    # Translate to zh and ms concurrently (each translates structured + document)
    non_en = [("zh", "Chinese (Simplified)"), ("ms", "Bahasa Melayu (Malay)")]

    async def translate_one(code: str, lang_name: str) -> tuple[str, dict]:
        try:
            struct_task = _translate_structured(
                llm, lang_name, preserved, reqs, all_issues, questions,
            )
            doc_task = _translate_doc(llm, lang_name, preserved, en_doc)
            structured, translated_doc = await asyncio.gather(struct_task, doc_task)
            structured["document"] = translated_doc
            return code, structured
        except Exception:
            logger.exception("Translation to %s failed, using English fallback", lang_name)
            return code, copy.deepcopy(en_version)

    logger.info("Translating to all languages (%d reqs, %d issues, %d questions)",
                len(reqs), len(all_issues), len(questions))

    results = await asyncio.gather(*(translate_one(c, n) for c, n in non_en))
    for code, version in results:
        translations[code] = version

    logger.info("All translations complete")

    # Determine primary output language for backward compat
    _code_map = {"english": "en", "chinese (simplified)": "zh",
                 "chinese (traditional)": "zh", "malay": "ms", "bahasa melayu": "ms"}
    detected_code = _code_map.get(detected.lower(), "en")
    primary = translations.get(detected_code, en_version)

    return {
        "translations": translations,
        "report_translated": primary["document"],
        "output_language": detected,
    }


async def _translate_structured(
    llm, lang_name: str, preserved: str,
    reqs: list[dict], all_issues: list[dict], questions: list[dict],
) -> dict:
    """Translate structured data to a specific language via separate small calls."""
    terms = preserved or "(none specified)"

    logger.info("Translating structured data to %s (%d reqs, %d issues, %d questions)",
                lang_name, len(reqs), len(all_issues), len(questions))

    # Build small batches for each type
    reqs_batch = [
        {"idx": i, "title": r.get("title", ""), "description": r.get("description", ""),
         "acceptance_criteria": r.get("acceptance_criteria", [])}
        for i, r in enumerate(reqs)
    ]
    issues_batch = [
        {"idx": i, "description": iss.get("description", ""), "suggestion": iss.get("suggestion", "")}
        for i, iss in enumerate(all_issues)
    ]
    questions_batch = [
        {"idx": i, "question": q.get("question", "")}
        for i, q in enumerate(questions)
    ]

    # Run 3 small translation calls concurrently
    async def translate_reqs():
        if not reqs_batch:
            return {"requirements": []}
        prompt = TRANSLATE_REQS_PROMPT.format(target_language=lang_name, preserved_terms=terms)
        result, _ = await invoke_json(llm, [
            SystemMessage(content=prompt),
            HumanMessage(content=json.dumps(reqs_batch, indent=2)),
        ])
        return result

    async def translate_issues():
        if not issues_batch:
            return {"issues": []}
        prompt = TRANSLATE_ISSUES_PROMPT.format(target_language=lang_name, preserved_terms=terms)
        result, _ = await invoke_json(llm, [
            SystemMessage(content=prompt),
            HumanMessage(content=json.dumps(issues_batch, indent=2)),
        ])
        return result

    async def translate_questions():
        if not questions_batch:
            return {"questions": []}
        prompt = TRANSLATE_QUESTIONS_PROMPT.format(target_language=lang_name, preserved_terms=terms)
        result, _ = await invoke_json(llm, [
            SystemMessage(content=prompt),
            HumanMessage(content=json.dumps(questions_batch, indent=2)),
        ])
        return result

    t_reqs, t_issues, t_questions = await asyncio.gather(
        translate_reqs(), translate_issues(), translate_questions(),
    )

    # Build translated copies
    result_reqs = copy.deepcopy(reqs)
    for item in t_reqs.get("requirements", []):
        idx = item.get("idx")
        if idx is not None and 0 <= idx < len(result_reqs):
            result_reqs[idx]["title"] = item.get("title", result_reqs[idx]["title"])
            result_reqs[idx]["description"] = item.get("description", result_reqs[idx]["description"])
            if item.get("acceptance_criteria") and isinstance(item["acceptance_criteria"], list):
                result_reqs[idx]["acceptance_criteria"] = item["acceptance_criteria"]

    result_issues = copy.deepcopy(all_issues)
    for item in t_issues.get("issues", []):
        idx = item.get("idx")
        if idx is not None and 0 <= idx < len(result_issues):
            result_issues[idx]["description"] = item.get("description", result_issues[idx]["description"])
            result_issues[idx]["suggestion"] = item.get("suggestion", result_issues[idx]["suggestion"])

    result_questions = copy.deepcopy(questions)
    for item in t_questions.get("questions", []):
        idx = item.get("idx")
        if idx is not None and 0 <= idx < len(result_questions):
            result_questions[idx]["question"] = item.get("question", result_questions[idx]["question"])

    return {
        "requirements": result_reqs,
        "issues": result_issues,
        "questions": result_questions,
    }


async def _translate_doc(llm, lang_name: str, preserved: str, doc: str) -> str:
    """Translate the SRS document to a specific language."""
    prompt = DOC_TRANSLATE_PROMPT.format(
        target_language=lang_name,
        preserved_terms=preserved or "(none specified)",
    )
    response = await llm.ainvoke([
        SystemMessage(content=prompt),
        HumanMessage(content=doc),
    ])
    return response.content

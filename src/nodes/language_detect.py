"""Detect input language and translate to English for downstream processing.

Split into two phases to avoid context overflow on large documents:
1. Language detection — uses a small text sample (~1000 chars)
2. Conditional translation — English passes through; non-English is chunk-translated
"""

import asyncio
import logging
import re as _re

from langchain_core.messages import SystemMessage, HumanMessage

from src.config import get_llm
from src.json_utils import invoke_json, get_thinking
from src.state import RequirementsState

logger = logging.getLogger(__name__)

DETECT_PROMPT = """You are a language detection expert.
Detect the language of the following text sample.
Return ONLY valid JSON with no additional text or markdown.

Return JSON: {"detected_language": "..."}

The detected_language must be one of: "English", "Chinese (Simplified)", "Chinese (Traditional)", "Malay"."""

TRANSLATE_PROMPT = """You are a professional translator.
Translate the following {source_lang} text to English.
Preserve the following types of terms untranslated:
- Technical terms: API, SDK, REST, GraphQL, OAuth, JWT, CRUD, CI/CD, HTTP, HTTPS, SQL, NoSQL, WebSocket, gRPC, Docker, Kubernetes
- Product names and proper nouns
- Code identifiers, variable names, class names
- Acronyms defined in the document

Return ONLY the translated English text, nothing else."""

CHUNK_SIZE = 1500

# Known technical terms to extract from translated text
_TECH_TERMS = {
    "API", "SDK", "REST", "GraphQL", "OAuth", "JWT", "CRUD", "CI/CD",
    "HTTP", "HTTPS", "SQL", "NoSQL", "WebSocket", "gRPC", "Docker",
    "Kubernetes", "SRS", "UML", "JSON", "XML", "YAML", "CSV", "PDF",
}
_TECH_TERMS_PATTERN = _re.compile(
    r'\b(' + '|'.join(_re.escape(t) for t in sorted(_TECH_TERMS, key=len, reverse=True)) + r')\b'
)
PAGE_BREAK = "---PAGE BREAK---"


def _extract_sample(text: str, max_chars: int = 1000) -> str:
    """Extract a representative sample: first 500 + middle 500 chars."""
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    mid_start = len(text) // 2 - half // 2
    return text[:half] + "\n...\n" + text[mid_start : mid_start + half]


def _split_oversized(text: str, chunk_size: int) -> list[str]:
    """Split an oversized paragraph by sentence boundaries, then hard-cut."""
    # Split on sentence-ending punctuation (Chinese and English)
    sentences = _re.split(r'(?<=[。！？.!?])\s*', text)
    chunks = []
    current = ""
    for sent in sentences:
        if not sent:
            continue
        # If a single sentence exceeds chunk_size, hard-cut it
        if len(sent) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            for start in range(0, len(sent), chunk_size):
                chunks.append(sent[start:start + chunk_size])
            continue
        if len(current) + len(sent) + 1 > chunk_size and current:
            chunks.append(current.strip())
            current = ""
        current += sent + " "
    if current.strip():
        chunks.append(current.strip())
    return chunks


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE) -> list[str]:
    """Split text into chunks at paragraph/page-break boundaries."""
    chunks = []
    current = ""

    # Split on page breaks first, then paragraphs within each section
    sections = text.split(PAGE_BREAK)
    for i, section in enumerate(sections):
        paragraphs = section.split("\n\n")
        for para in paragraphs:
            # Hard-split oversized paragraphs
            if len(para) > chunk_size:
                if current:
                    chunks.append(current.strip())
                    current = ""
                chunks.extend(_split_oversized(para, chunk_size))
                continue
            if len(current) + len(para) + 2 > chunk_size and current:
                chunks.append(current.strip())
                current = ""
            current += para + "\n\n"
        # Add page break marker between sections (not after last)
        if i < len(sections) - 1:
            current += PAGE_BREAK + "\n"

    if current.strip():
        chunks.append(current.strip())

    return chunks if chunks else [text]


async def _detect_language(sample: str) -> tuple[str, str]:
    """Detect language from a text sample. Returns (language, thinking)."""
    llm = get_llm(json_mode=True)
    messages = [SystemMessage(content=DETECT_PROMPT), HumanMessage(content=sample)]
    result, thinking = await invoke_json(llm, messages)
    return result["detected_language"], thinking


def _extract_preserved_terms(text: str) -> list[str]:
    """Extract known technical terms found in translated text."""
    return list(dict.fromkeys(_TECH_TERMS_PATTERN.findall(text)))


async def _translate_chunk(chunk: str, source_lang: str) -> tuple[str, str]:
    """Translate a single chunk using plain text mode. Returns (translated_text, thinking)."""
    llm = get_llm(json_mode=False)
    prompt = TRANSLATE_PROMPT.format(source_lang=source_lang)
    messages = [SystemMessage(content=prompt), HumanMessage(content=chunk)]
    response = await llm.ainvoke(messages)
    thinking = get_thinking(response)
    return response.content.strip(), thinking


TRANSLATION_CONCURRENCY = 3


async def _translate_chunked(text: str, source_lang: str) -> tuple[str, list[str], list[str]]:
    """Translate text in chunks concurrently. Returns (full_translated_text, all_preserved_terms, thinking_parts)."""
    chunks = _chunk_text(text)
    logger.info("Translating %d chunks from %s (concurrency=%d)", len(chunks), source_lang, TRANSLATION_CONCURRENCY)

    semaphore = asyncio.Semaphore(TRANSLATION_CONCURRENCY)
    results: list[tuple[str, str]] = [("", "")] * len(chunks)

    async def _do_chunk(idx: int, chunk: str):
        async with semaphore:
            logger.info("Translating chunk %d/%d (%d chars)", idx + 1, len(chunks), len(chunk))
            translated, thinking = await _translate_chunk(chunk, source_lang)
            results[idx] = (translated, thinking)

    await asyncio.gather(*[_do_chunk(i, c) for i, c in enumerate(chunks)])

    translated_parts = [r[0] for r in results]
    all_thinking = [r[1] for r in results if r[1]]

    full_translation = "\n\n".join(translated_parts)
    preserved_terms = _extract_preserved_terms(full_translation)
    return full_translation, preserved_terms, all_thinking


async def language_detect(state: RequirementsState) -> dict:
    raw_text = state["raw_text"]
    logger.info("Detecting language for text of length %d", len(raw_text))

    # Phase 1: Detect language using a small sample
    sample = _extract_sample(raw_text)
    detected, detect_thinking = await _detect_language(sample)
    logger.info("Detected language: %s", detected)

    thinking_parts = []
    if detect_thinking:
        thinking_parts.append(detect_thinking)

    # Phase 2: Translate if needed
    if detected == "English":
        logger.info("English detected — skipping translation (passthrough)")
        english_text = raw_text
        preserved_terms = []
    else:
        logger.info("Non-English detected (%s) — translating in chunks", detected)
        english_text, preserved_terms, translate_thinking = await _translate_chunked(
            raw_text, detected
        )
        thinking_parts.extend(translate_thinking)

    out = {
        "detected_language": detected,
        "english_text": english_text,
        "preserved_terms": preserved_terms,
        "original_transcript": raw_text,  # S1: preserve original-language text
    }
    if thinking_parts:
        out["thinking_log"] = [
            {"node": "language_detect", "thinking": "\n---\n".join(thinking_parts)}
        ]
    return out

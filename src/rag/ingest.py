"""Ingest requirement patterns and templates into the knowledge base.

Provides two ingestion methods:
- ingest_patterns(): Load predefined requirement pattern templates for common categories
  (authentication, performance, data management, i18n, API integration)
- ingest_directory(): Load custom requirement documents from a file directory

Run directly: python -m src.rag.ingest
"""

import os
import logging

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from src.rag.vectorstore import get_vectorstore

logger = logging.getLogger(__name__)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
)

# Predefined requirement patterns for the knowledge base.
# Each pattern includes a template with placeholders and quality notes
# about what must be specified for a complete requirement.
REQUIREMENT_PATTERNS = [
    {
        "category": "authentication",
        "pattern": (
            "The system shall support user authentication via [OAuth2/JWT/SAML]. "
            "Sessions shall expire after [N] minutes of inactivity. "
            "Failed login attempts shall be limited to [N] before account lockout. "
            "Password policy shall require minimum [N] characters with [complexity rules]. "
            "Multi-factor authentication shall be supported via [method]."
        ),
        "quality_notes": (
            "Must specify: auth protocol, session timeout, lockout threshold, "
            "password policy (min length, complexity), MFA method, "
            "password reset flow, account recovery process."
        ),
    },
    {
        "category": "performance",
        "pattern": (
            "The system shall respond to [action] within [N] milliseconds "
            "under [N] concurrent users. Page load time shall not exceed [N] seconds "
            "on a [bandwidth] connection. Database queries shall complete within [N]ms. "
            "API endpoints shall handle [N] requests per second."
        ),
        "quality_notes": (
            "Must specify: exact response time per action, concurrency level, "
            "network conditions, database query limits, throughput targets, "
            "acceptable degradation under peak load."
        ),
    },
    {
        "category": "data_management",
        "pattern": (
            "The system shall support CRUD operations for [entity]. "
            "Data shall be validated against [schema/rules] before persistence. "
            "Soft delete shall be used with [N]-day retention before permanent removal. "
            "Data export shall be available in [formats]. "
            "Audit trail shall log all data modifications with timestamp and user."
        ),
        "quality_notes": (
            "Must specify: all CRUD operations per entity, validation rules, "
            "retention policy, export formats, audit logging requirements, "
            "data backup frequency, recovery point objective (RPO)."
        ),
    },
    {
        "category": "internationalization",
        "pattern": (
            "The system shall support [list of languages] with runtime switching. "
            "All user-facing strings shall be externalized for translation. "
            "Date/time/currency formats shall follow locale conventions. "
            "RTL layout support shall be provided for [languages]. "
            "Content translation workflow shall support [process]."
        ),
        "quality_notes": (
            "Must specify: supported languages, RTL support if needed, "
            "locale-specific formatting rules, translation workflow, "
            "string externalization method, fallback language."
        ),
    },
    {
        "category": "api_integration",
        "pattern": (
            "The system shall integrate with [external system] via [REST/GraphQL/gRPC]. "
            "Authentication shall use [method]. Retry logic: [N] attempts with [N]s backoff. "
            "Circuit breaker threshold: [N] failures in [N] seconds. "
            "Request timeout: [N] seconds. Rate limiting: [N] requests per [period]."
        ),
        "quality_notes": (
            "Must specify: protocol, auth method, error handling strategy, "
            "timeout values, rate limits, retry policy with backoff, "
            "circuit breaker configuration, data format (JSON/XML/Protobuf)."
        ),
    },
]


def ingest_patterns() -> int:
    """Ingest predefined requirement patterns into ChromaDB.

    Returns:
        Number of documents ingested.
    """
    vs = get_vectorstore("req_patterns")
    docs = []

    for pattern in REQUIREMENT_PATTERNS:
        content = (
            f"Category: {pattern['category']}\n\n"
            f"Pattern:\n{pattern['pattern']}\n\n"
            f"Quality Notes:\n{pattern['quality_notes']}"
        )
        docs.append(
            Document(
                page_content=content,
                metadata={"category": pattern["category"], "type": "pattern"},
            )
        )

    vs.add_documents(docs)
    logger.info("Ingested %d requirement patterns", len(docs))
    print(f"Ingested {len(docs)} requirement patterns")
    return len(docs)


def ingest_directory(directory: str, collection_name: str = "req_templates") -> int:
    """Ingest requirement document templates from a directory.

    Reads .md and .txt files, splits them into chunks, and adds to ChromaDB.

    Args:
        directory: Path to directory containing template files.
        collection_name: ChromaDB collection name. Defaults to "req_templates".

    Returns:
        Number of document chunks ingested.
    """
    vs = get_vectorstore(collection_name)
    all_docs = []

    if not os.path.isdir(directory):
        logger.warning("Directory does not exist: %s", directory)
        return 0

    for filename in sorted(os.listdir(directory)):
        if not filename.endswith((".md", ".txt")):
            continue

        filepath = os.path.join(directory, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        if not text.strip():
            continue

        chunks = text_splitter.split_text(text)
        for chunk in chunks:
            all_docs.append(
                Document(
                    page_content=chunk,
                    metadata={"source": filename, "type": "template"},
                )
            )

    if all_docs:
        vs.add_documents(all_docs)
        logger.info("Ingested %d chunks from %s", len(all_docs), directory)
        print(f"Ingested {len(all_docs)} chunks from {directory}")

    return len(all_docs)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Ingesting requirement patterns...")
    ingest_patterns()

    templates_dir = "./data/patterns"
    if os.path.isdir(templates_dir):
        print("Ingesting requirement templates...")
        ingest_directory(templates_dir)
    else:
        print(f"No templates directory found at {templates_dir}, skipping.")

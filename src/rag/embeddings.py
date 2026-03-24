"""Embedding model setup for the RAG knowledge base.

Uses OpenAI text-embedding-3-large by default, which provides strong
multilingual embedding support for Chinese, English, and Malay text.
"""

from src.config import get_embeddings


def get_embedding_model():
    """Return the configured embedding model.

    This is a convenience wrapper around config.get_embeddings()
    for use within the RAG module.

    Returns:
        An OpenAIEmbeddings instance configured via environment variables.
    """
    return get_embeddings()

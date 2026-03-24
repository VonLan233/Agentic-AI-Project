"""ChromaDB vector store for requirement patterns knowledge base.

Provides:
- get_vectorstore(): Raw ChromaDB access for adding/querying documents
- get_retriever(): LangChain retriever with MMR search for diverse results
"""

import os
import logging

from langchain_chroma import Chroma

from src.config import get_embeddings

logger = logging.getLogger(__name__)


def get_vectorstore(collection_name: str = "req_patterns") -> Chroma:
    """Get a ChromaDB vector store instance.

    Args:
        collection_name: Name of the ChromaDB collection.
            Defaults to "req_patterns" for requirement pattern templates.

    Returns:
        A LangChain Chroma vector store instance with persistence.
    """
    persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_requirements")

    logger.debug(
        "Initializing ChromaDB: collection=%s, persist_dir=%s",
        collection_name,
        persist_dir,
    )

    return Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=persist_dir,
    )


def get_retriever(collection_name: str = "req_patterns", k: int = 5):
    """Return an MMR retriever for requirement patterns.

    Uses Maximal Marginal Relevance (MMR) search to ensure diverse
    results that cover different aspects of requirement patterns.

    Args:
        collection_name: Name of the ChromaDB collection to search.
        k: Number of documents to retrieve. Defaults to 5.

    Returns:
        A LangChain retriever configured for MMR search.
    """
    vs = get_vectorstore(collection_name)
    return vs.as_retriever(
        search_type="mmr",
        search_kwargs={
            "k": k,
            "fetch_k": 15,
            "lambda_mult": 0.7,  # Balance between relevance and diversity
        },
    )

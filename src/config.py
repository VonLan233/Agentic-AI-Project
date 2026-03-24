"""Unified LLM & embedding configuration with OpenAI / Claude / Ollama switching."""

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def get_llm(temperature: float = 0, json_mode: bool = False):
    """Return the configured LLM based on LLM_PROVIDER env var.

    Args:
        temperature: Sampling temperature. Defaults to 0 for deterministic output.
        json_mode: If True, force JSON output (Ollama format="json"). Use for nodes
                   that parse JSON. Leave False for free-text nodes (doc_generate, translate).

    Returns:
        A LangChain chat model instance (ChatOpenAI, ChatAnthropic, or ChatOllama).

    Raises:
        ValueError: If LLM_PROVIDER is not 'openai', 'anthropic', or 'ollama'.
    """
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            temperature=temperature,
        )
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            temperature=temperature,
        )
    elif provider == "ollama":
        from src.ollama_thinking import OllamaThinkingChat

        return OllamaThinkingChat(
            model=os.getenv("OLLAMA_MODEL", "qwen3.5"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=temperature,
            format="json" if json_mode else None,
        )
    else:
        raise ValueError(
            f"Unsupported LLM_PROVIDER: '{provider}'. Use 'openai', 'anthropic', or 'ollama'."
        )


@lru_cache(maxsize=1)
def get_embeddings():
    """Return the configured embedding model based on EMBEDDING_PROVIDER env var.

    Defaults to OpenAI text-embedding-3-large. Can be switched to Ollama
    (e.g. nomic-embed-text) for fully offline operation.

    Note: Switching embedding models requires re-ingesting the ChromaDB data.
    """
    embedding_provider = os.getenv("EMBEDDING_PROVIDER", "openai").lower()

    if embedding_provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(
            model=os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            client_kwargs={"trust_env": False},
        )
    else:
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large"),
        )

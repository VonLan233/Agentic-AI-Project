"""Custom Ollama LLM wrapper that preserves thinking chain from models like qwen3.5.

The official langchain_ollama package discards the 'thinking' field from Ollama responses.
This wrapper calls the Ollama API directly via requests (avoiding httpx proxy issues)
and exposes thinking content in additional_kwargs for downstream use.
"""

import asyncio
import logging
from typing import Any, List, Optional

import requests as req
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatResult, ChatGeneration

logger = logging.getLogger(__name__)


class OllamaThinkingChat(BaseChatModel):
    """Chat model that calls Ollama API directly, preserving thinking output."""

    model: str = "qwen3.5:9b"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.0
    format: Optional[str] = None  # "json" to force JSON output
    timeout: int = 1200

    @property
    def _llm_type(self) -> str:
        return "ollama-thinking"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        ollama_messages = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                ollama_messages.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                ollama_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                ollama_messages.append({"role": "assistant", "content": msg.content})

        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.temperature,
                "presence_penalty": 0,
                "top_p": 0.9,
                "num_predict": -1,
                "num_ctx": 32768,
            },
        }
        if self.format:
            payload["format"] = self.format
        if stop:
            payload["options"]["stop"] = stop

        resp = req.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()

        msg_data = data.get("message", {})
        content = msg_data.get("content", "")
        thinking = msg_data.get("thinking", "")

        additional_kwargs = {}
        if thinking:
            additional_kwargs["thinking"] = thinking

        ai_msg = AIMessage(content=content, additional_kwargs=additional_kwargs)

        return ChatResult(
            generations=[ChatGeneration(message=ai_msg)],
        )

    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        # Run sync requests in thread pool so multiple ainvoke() calls can overlap
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._generate, messages, stop, run_manager,
        )

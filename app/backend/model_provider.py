from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Protocol

from ollama_client import OllamaClient, OllamaError


@dataclass
class StreamStats:
    first_token_s: float | None = None
    elapsed_s: float | None = None
    output_tokens: int | None = None
    prompt_tokens: int | None = None
    tokens_per_s: float | None = None
    stopped: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


class ModelProvider(Protocol):
    name: str

    async def list_models(self) -> list[dict[str, Any]]: ...
    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> AsyncIterator[dict[str, Any]]: ...


class OllamaProvider:
    name = "ollama"

    def __init__(self, client: OllamaClient) -> None:
        self.client = client

    async def list_models(self) -> list[dict[str, Any]]:
        return await self.client.list_models()

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        keep_alive = None
        prefix = None
        if options:
            keep_alive = options.get("keep_alive")
            prefix = options.get("prompt_prefix")
        final_messages = list(messages)
        if prefix and isinstance(prefix, str) and prefix.strip():
            p = prefix.strip()
            if not final_messages or final_messages[0].get("role") != "system":
                final_messages = [{"role": "system", "content": p}] + final_messages
            else:
                sys = str(final_messages[0].get("content", ""))
                if p not in sys:
                    final_messages = [{"role": "system", "content": p + "\n\n" + sys}] + final_messages[1:]
        async for chunk in self.client.stream_chat(
            model=model, messages=final_messages, tools=tools, keep_alive=str(keep_alive or "30m")
        ):
            yield chunk

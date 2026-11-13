"""Async client for the local Ollama API (ADR-002).

Ollama is an external, separately managed dependency: we detect its endpoint,
report diagnostics, and never duplicate or modify model files.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
REQUEST_TIMEOUT = httpx.Timeout(connect=5.0, read=None, write=30.0, pool=5.0)

# Tags that are embedding models, not chat models.
_EMBEDDING_MARKERS = ("embed", "bge", "minilm")


class OllamaError(Exception):
    """User-presentable Ollama failure."""


class OllamaClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL) -> None:
        self.base_url = base_url.rstrip("/")

    async def version(self) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                r = await client.get(f"{self.base_url}/api/version")
                r.raise_for_status()
                return r.json().get("version")
        except (httpx.HTTPError, ValueError):
            return None

    async def list_models(self) -> list[dict[str, Any]]:
        """Chat-capable models, flagged as cloud when they run in the Ollama cloud."""
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                models = r.json().get("models", [])
        except httpx.HTTPError as exc:
            raise OllamaError(
                "Cannot reach Ollama at " + self.base_url
                + " — make sure it is running (ollama serve).") from exc
        except ValueError as exc:
            raise OllamaError("Ollama returned an unreadable response.") from exc

        out: list[dict[str, Any]] = []
        for m in models:
            name = m.get("name", "")
            lowered = name.lower()
            if any(marker in lowered for marker in _EMBEDDING_MARKERS):
                continue
            is_cloud = name.endswith(":cloud") or m.get("size") == 0
            out.append({
                "name": name,
                "cloud": is_cloud,
                "size_bytes": m.get("size"),
                "digest": (m.get("digest") or "")[:12] or None,
                "modified": m.get("modified_at"),
            })
        # Installed/local models first, cloud after; both alphabetical.
        out.sort(key=lambda m: (m["cloud"], m["name"].lower()))
        return out

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        keep_alive: str = "30m",
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield incremental chat chunks; the final item carries Ollama's stats.

        Chunks may carry message.tool_calls when the model proposes tool use.
        """
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": True,
            "keep_alive": keep_alive,
        }
        if tools:
            payload["tools"] = tools
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat",
                                         json=payload) as response:
                    if response.status_code == 404:
                        raise OllamaError(f"Model '{model}' is not available in Ollama.")
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            chunk = json.loads(line)
                        except ValueError:
                            continue
                        if chunk.get("error"):
                            raise OllamaError(str(chunk["error"]))
                        yield chunk
        except OllamaError:
            raise
        except httpx.HTTPStatusError as exc:
            raise OllamaError(f"Ollama returned {exc.response.status_code} for model '{model}'.") from exc
        except httpx.HTTPError as exc:
            raise OllamaError(
                "Lost connection to Ollama mid-generation — make sure it is still running.") from exc

"""Async client for the local Ollama API (ADR-002).

Ollama is an external, separately managed dependency: we detect its endpoint,
report diagnostics, and never duplicate or modify model files.

V1 cloud adapter: OpenAI-compatible, disabled by default, per-request approval
via the approval chip. Keys are read from Windows Credential Manager; never
hard-coded or placed in .env. Zero traffic without consent.
"""

from __future__ import annotations

import json
import os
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

    async def embed(self, texts: list[str], *, model: str = "nomic-embed-text:latest"
                    ) -> list[list[float]]:
        """Embed local text with Ollama's current batch embedding API.

        The legacy endpoint fallback keeps AgentSys compatible with older
        Ollama versions. Callers may catch :class:`OllamaError` and continue
        with lexical-only retrieval when the external service is unavailable.
        """
        if not texts:
            return []
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.post(
                    f"{self.base_url}/api/embed",
                    json={"model": model, "input": texts},
                )
                if response.status_code == 404:
                    vectors: list[list[float]] = []
                    for text in texts:
                        legacy = await client.post(
                            f"{self.base_url}/api/embeddings",
                            json={"model": model, "prompt": text},
                        )
                        legacy.raise_for_status()
                        vectors.append(legacy.json()["embedding"])
                    return vectors
                response.raise_for_status()
                data = response.json()
                vectors = data.get("embeddings")
                if not isinstance(vectors, list):
                    raise OllamaError("Ollama returned an invalid embedding response.")
                return vectors
        except OllamaError:
            raise
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise OllamaError(
                "Cannot generate local embeddings — make sure Ollama and the embedding model are available."
            ) from exc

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
        except httpx.TimeoutException as exc:
            raise OllamaError(
                "Timed out waiting for Ollama — the model may be loading or the system is busy. "
                "Try again once Ollama is responsive.") from exc
        except httpx.HTTPStatusError as exc:
            raise OllamaError(f"Ollama returned {exc.response.status_code} for model '{model}'.") from exc
        except httpx.ConnectError as exc:
            raise OllamaError(
                "Cannot reach Ollama — make sure it is running (ollama serve) and try again.") from exc
        except httpx.HTTPError as exc:
            raise OllamaError(
                "Lost connection to Ollama mid-generation — make sure it is still running.") from exc

# -- Cloud adapter (OpenAI) -----------------------------------------------------

_OPENAI_BASE_URL = "https://api.openai.com/v1"
_ANTHROPIC_BASE_URL = "https://api.anthropic.com"
_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

def _credential_manager_write(target: str, secret: str) -> bool:
    """Store a generic credential in Windows Credential Manager (CredWriteW).

    Non-interactive; overwrites an existing credential with the same target.
    The secret is never returned, logged, or echoed. Returns True on success.
    """
    import ctypes
    import ctypes.wintypes as wt

    # Full definition mirrors _credential_manager_read.
    class CRED(ctypes.Structure):
        _fields_ = [
            ("Flags", wt.DWORD), ("Type", wt.DWORD), ("TargetName", wt.LPWSTR),
            ("Comment", wt.LPWSTR), ("LastWritten", wt.FILETIME),
            ("CredentialBlobSize", wt.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wt.DWORD), ("AttributeCount", wt.DWORD),
            ("Attributes", ctypes.c_void_p), ("TargetAlias", wt.LPWSTR),
            ("UserName", wt.LPWSTR),
        ]

    blob = secret.encode("utf-16-le")
    buf = (ctypes.c_byte * len(blob)).from_buffer_copy(blob)
    cred = CRED()
    cred.Flags = 0
    cred.Type = 1  # CRED_TYPE_GENERIC
    cred.TargetName = target
    cred.Comment = "AgentSys managed key"
    cred.CredentialBlobSize = len(blob)
    cred.CredentialBlob = ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))
    cred.Persist = 2  # CRED_PERSIST_LOCAL_MACHINE
    cred.AttributeCount = 0
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    return bool(advapi32.CredWriteW(ctypes.byref(cred), 0))


def _credential_manager_delete(target: str) -> bool:
    """Delete a generic credential (CredDeleteW). True if deleted."""
    import ctypes
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    return bool(advapi32.CredDeleteW(target, 1, 0))


def _credential_manager_read(target: str) -> str | None:
    """Read a generic credential's secret from Windows Credential Manager.

    Uses the Windows API (CredReadW) directly via ctypes - non-interactive;
    unlike Get-Credential this never pops a dialog. The user stores the key
    once, e.g.:
        cmdkey /generic:AgentSys-OpenAI /user:openai /pass:<API key>
    Returns the secret or None if the credential does not exist.
    Never falls back to .env or environment variables.
    """
    import ctypes
    import ctypes.wintypes as wt

    class CREDENTIAL(ctypes.Structure):
        _fields_ = [
            ("Flags", wt.DWORD),
            ("Type", wt.DWORD),
            ("TargetName", wt.LPWSTR),
            ("Comment", wt.LPWSTR),
            ("LastWritten", wt.FILETIME),
            ("CredentialBlobSize", wt.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wt.DWORD),
            ("AttributeCount", wt.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wt.LPWSTR),
            ("UserName", wt.LPWSTR),
        ]

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    cred_ptr = ctypes.POINTER(CREDENTIAL)()
    if not advapi32.CredReadW(target, 1, 0, ctypes.byref(cred_ptr)):
        return None  # ERROR_NOT_FOUND (1168) or access denied - no key stored
    try:
        cred = cred_ptr.contents
        if not cred.CredentialBlobSize:
            return None
        raw = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
        # cmdkey stores generic secrets as UTF-16LE
        return raw.decode("utf-16-le", errors="replace")
    finally:
        advapi32.CredFree(cred_ptr)


class CloudAdapterError(Exception):
    """User-presentable cloud adapter failure."""


class OpenAIAdapter:
    """OpenAI-compatible cloud model adapter.

    - Disabled by default; no outbound traffic until the UI approval chip is
      answered affirmatively for a specific request.
    - Keys are read from Windows Credential Manager (never from .env).
    - Each request is prefixed with an exact-payload preview shown to the user.
    - The adapter is registered in the tool registry under the name
      ``openai_chat`` and is treated as a non-read-only tool (requires approval).
    """

    def __init__(self) -> None:
        self._api_key = _credential_manager_read("AgentSys-OpenAI")
        self.last_usage: dict[str, Any] | None = None  # token usage of the last chat()
        self._client = (
            httpx.AsyncClient(
                timeout=httpx.Timeout(connect=5.0, read=60.0, write=30.0, pool=5.0),
                headers={"Authorization": f"Bearer {self._api_key}"} if self._api_key else {},
            )
            if self._api_key
            else None
        )

    @property
    def configured(self) -> bool:
        """True only when an API key was found (never from .env)."""
        return bool(self._api_key)

    async def chat(self, model: str, messages: list[dict[str, Any]]) -> str:
        """Send a chat request to OpenAI.

        Returns the model's textual response. Must only be called after the
        approval chip has been acknowledged by the user for this specific
        request. Raises CloudAdapterError if the adapter is not configured.
        """
        if self._client is None:
            raise CloudAdapterError(
                "OpenAI adapter not configured: no API key in Windows Credential Manager."
            )
        payload = {"model": model, "messages": messages, "stream": False}
        try:
            response = await self._client.post(
                f"{_OPENAI_BASE_URL}/chat/completions", json=payload
            )
            response.raise_for_status()
            data = response.json()
            usage = data.get("usage") or {}
            self.last_usage = {"prompt_tokens": usage.get("prompt_tokens"),
                               "output_tokens": usage.get("completion_tokens")}
            return data["choices"][0]["message"]["content"] or ""
        except httpx.HTTPStatusError as exc:
            raise CloudAdapterError(
                f"OpenAI API error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except Exception as exc:
            raise CloudAdapterError(f"OpenAI adapter failed: {exc}") from exc

    async def list_models(self) -> list[str]:
        """Model ids this key can see (GET /v1/models). Raises CloudAdapterError."""
        if self._client is None:
            raise CloudAdapterError("OpenAI adapter not configured.")
        try:
            response = await self._client.get(f"{_OPENAI_BASE_URL}/models")
            response.raise_for_status()
            return [str(m.get("id")) for m in response.json().get("data", [])
                    if m.get("id")]
        except Exception as exc:
            raise CloudAdapterError(f"OpenAI model list failed: {exc}") from exc

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()


class AnthropicAdapter:
    """Anthropic Messages API adapter (staged second, ADR-009).

    Same contract as OpenAIAdapter: disabled without a Credential Manager key,
    one request per approved call, never auto-executed.
    """

    def __init__(self) -> None:
        self._api_key = _credential_manager_read("AgentSys-Anthropic")
        self.last_usage: dict[str, Any] | None = None  # token usage of the last chat()
        self._client = (
            httpx.AsyncClient(
                timeout=httpx.Timeout(connect=5.0, read=60.0, write=30.0, pool=5.0),
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": "2023-06-01",
                } if self._api_key else {},
            )
            if self._api_key
            else None
        )

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def chat(self, model: str, messages: list[dict[str, Any]]) -> str:
        if self._client is None:
            raise CloudAdapterError(
                "Anthropic adapter not configured: no API key in Windows Credential Manager."
            )
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        turns = [{"role": m["role"], "content": m["content"]}
                 for m in messages if m["role"] in ("user", "assistant")]
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": 1024,
            "messages": turns,
        }
        if system:
            payload["system"] = system
        try:
            response = await self._client.post(
                f"{_ANTHROPIC_BASE_URL}/v1/messages", json=payload
            )
            response.raise_for_status()
            data = response.json()
            usage = data.get("usage") or {}
            self.last_usage = {"prompt_tokens": usage.get("input_tokens"),
                               "output_tokens": usage.get("output_tokens")}
            return "".join(block.get("text", "") for block in data.get("content", []))
        except httpx.HTTPStatusError as exc:
            raise CloudAdapterError(
                f"Anthropic API error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except Exception as exc:
            raise CloudAdapterError(f"Anthropic adapter failed: {exc}") from exc

    async def list_models(self) -> list[str]:
        """Model ids this key can see (GET /v1/models). Raises CloudAdapterError."""
        if self._client is None:
            raise CloudAdapterError("Anthropic adapter not configured.")
        try:
            response = await self._client.get(f"{_ANTHROPIC_BASE_URL}/v1/models")
            response.raise_for_status()
            return [str(m.get("id")) for m in response.json().get("data", [])
                    if m.get("id")]
        except Exception as exc:
            raise CloudAdapterError(f"Anthropic model list failed: {exc}") from exc

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()


class GeminiAdapter:
    """Google Gemini API adapter (free-tier friendly).

    Key is read from Windows Credential Manager target ``AgentSys-Gemini``.
    The key is sent as a query parameter, so it is never placed in logs or
    response bodies.
    """

    def __init__(self) -> None:
        self._api_key = _credential_manager_read("AgentSys-Gemini")
        self.last_usage: dict[str, Any] | None = None  # token usage of the last chat()
        read_timeout = float(os.environ.get("AGENTSYS_GEMINI_READ_TIMEOUT", "120"))
        self._client = (
            httpx.AsyncClient(
                timeout=httpx.Timeout(connect=5.0, read=read_timeout, write=30.0, pool=5.0),
            )
            if self._api_key
            else None
        )

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def chat(self, model: str, messages: list[dict[str, Any]]) -> str:
        if self._client is None:
            raise CloudAdapterError(
                "Gemini adapter not configured: no API key in Windows Credential Manager."
            )
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [
            {"role": "user" if m["role"] == "user" else "model",
             "parts": [{"text": m["content"]}]}
            for m in messages if m["role"] in ("user", "assistant")
        ]
        payload: dict[str, Any] = {"contents": contents}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        try:
            response = await self._client.post(
                f"{_GEMINI_BASE_URL}/models/{model}:generateContent",
                params={"key": self._api_key},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            usage = data.get("usageMetadata") or {}
            self.last_usage = {"prompt_tokens": usage.get("promptTokenCount"),
                               "output_tokens": usage.get("candidatesTokenCount")}
            return "".join(
                part.get("text", "")
                for candidate in data.get("candidates", [])
                for part in candidate.get("content", {}).get("parts", [])
            )
        except httpx.HTTPStatusError as exc:
            raise CloudAdapterError(
                f"Gemini API error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except Exception as exc:
            raise CloudAdapterError(f"Gemini adapter failed: {exc}") from exc

    async def list_models(self) -> list[str]:
        """Chat-capable model ids this key can see (GET /v1beta/models).

        Returns bare ids (``gemini-2.5-flash``) matching the names stored in
        the ``gemini_models`` setting — the ``models/`` prefix is stripped.
        """
        if self._client is None:
            raise CloudAdapterError("Gemini adapter not configured.")
        try:
            response = await self._client.get(
                f"{_GEMINI_BASE_URL}/models", params={"key": self._api_key})
            response.raise_for_status()
            out: list[str] = []
            for m in response.json().get("models", []):
                methods = m.get("supportedGenerationMethods") or []
                if "generateContent" not in methods:
                    continue
                name = str(m.get("name", "")).removeprefix("models/")
                if name:
                    out.append(name)
            return out
        except Exception as exc:
            raise CloudAdapterError(f"Gemini model list failed: {exc}") from exc

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()


# -- Scout-only providers (discovery + probe, NOT usable for chat) --------------
#
# These adapters exist so the model scout/doctor can list provider catalogs and
# send one-token probes. They are deliberately kept out of the chat/approval
# path: ``_cloud_adapters()`` in main.py only exposes the three chat adapters.

_MISTRAL_BASE_URL = "https://api.mistral.ai/v1"
_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
_COHERE_CHAT_BASE_URL = "https://api.cohere.ai/compatibility/v1"
_COHERE_API_BASE_URL = "https://api.cohere.ai/v1"
_TENCENT_BASE_URL = "https://api.hunyuan.cloud.tencent.com/v1"


class OpenAICompatAdapter:
    """Minimal OpenAI-compatible adapter for scout/doctor use only.

    Same key discipline as the chat adapters: the key comes from Windows
    Credential Manager (``cred_target``), never from .env, and the client is
    only built when a key exists. ``chat`` exists solely so the scout/doctor
    can send a one-token probe — it is not registered as a chat tool.
    """

    def __init__(self, *, name: str, base_url: str, cred_target: str,
                 models_path: str = "/models") -> None:
        self.name = name
        self._base_url = base_url.rstrip("/")
        self._models_path = models_path
        self._api_key = _credential_manager_read(cred_target)
        self._client = (
            httpx.AsyncClient(
                timeout=httpx.Timeout(connect=5.0, read=60.0, write=30.0, pool=5.0),
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
            if self._api_key
            else None
        )

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def chat(self, model: str, messages: list[dict[str, Any]]) -> str:
        """One-shot chat call used by probes. Raises CloudAdapterError."""
        if self._client is None:
            raise CloudAdapterError(f"{self.name} adapter not configured.")
        payload = {"model": model, "messages": messages, "stream": False}
        try:
            response = await self._client.post(
                f"{self._base_url}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"] or ""
        except Exception as exc:
            raise CloudAdapterError(f"{self.name} chat failed: {exc}") from exc

    async def list_models(self) -> list[str]:
        """Model ids from GET {base}/models (OpenAI ``data[].id`` shape)."""
        if self._client is None:
            raise CloudAdapterError(f"{self.name} adapter not configured.")
        try:
            response = await self._client.get(f"{self._base_url}{self._models_path}")
            response.raise_for_status()
            return [str(m.get("id")) for m in response.json().get("data", [])
                    if m.get("id")]
        except Exception as exc:
            raise CloudAdapterError(f"{self.name} model list failed: {exc}") from exc

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()


class CohereAdapter(OpenAICompatAdapter):
    """Cohere: chat via the OpenAI-compat endpoint, catalog via native v1 API.

    ``/compatibility/v1/models`` returns Cohere's native shape, so listing
    uses ``GET /v1/models?endpoint=chat`` and takes ``models[].name``.
    """

    def __init__(self) -> None:
        super().__init__(name="cohere", base_url=_COHERE_CHAT_BASE_URL,
                         cred_target="AgentSys-Cohere")
        # Native API client shares the key but hits api.cohere.ai/v1.
        self._native_client = (
            httpx.AsyncClient(
                timeout=httpx.Timeout(connect=5.0, read=60.0, write=30.0, pool=5.0),
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
            if self._api_key
            else None
        )

    async def list_models(self) -> list[str]:
        if self._native_client is None:
            raise CloudAdapterError("cohere adapter not configured.")
        try:
            response = await self._native_client.get(
                f"{_COHERE_API_BASE_URL}/models",
                params={"endpoint": "chat", "page_size": 1000})
            response.raise_for_status()
            out: list[str] = []
            for m in response.json().get("models", []):
                if m.get("is_deprecated"):
                    continue
                name = str(m.get("name", ""))
                endpoints = m.get("endpoints") or []
                if name and (not endpoints or "chat" in endpoints):
                    out.append(name)
            return out
        except Exception as exc:
            raise CloudAdapterError(f"cohere model list failed: {exc}") from exc

    async def close(self) -> None:
        await super().close()
        if self._native_client:
            await self._native_client.aclose()


# Scout-only provider registry: name -> (adapter factory kwargs). These are
# discovered/probed by the scout but are NOT chat adapters.
SCOUT_PROVIDER_SPECS: dict[str, dict[str, Any]] = {
    "mistral": {"base_url": _MISTRAL_BASE_URL, "cred_target": "AgentSys-Mistral"},
    "groq": {"base_url": _GROQ_BASE_URL, "cred_target": "AgentSys-Groq"},
    "nvidia": {"base_url": _NVIDIA_BASE_URL, "cred_target": "AgentSys-NVIDIA"},
    "cohere": {"native": True},
    "tencent": {"base_url": _TENCENT_BASE_URL, "cred_target": "AgentSys-Tencent"},
}

SCOUT_PROVIDER_NAMES = tuple(SCOUT_PROVIDER_SPECS)


def build_scout_adapters() -> dict[str, Any]:
    """Instantiate scout-only adapters; unconfigured keys yield None."""
    out: dict[str, Any] = {}
    for name, spec in SCOUT_PROVIDER_SPECS.items():
        if spec.get("native"):
            adapter = CohereAdapter()
        else:
            adapter = OpenAICompatAdapter(name=name, **{
                k: v for k, v in spec.items() if k != "native"})
        out[name] = adapter if adapter.configured else None
    return out


# Global instance so the backend can import it
_openai_adapter: OpenAIAdapter | None = None
_anthropic_adapter: AnthropicAdapter | None = None
_gemini_adapter: GeminiAdapter | None = None


def init_openai_adapter() -> OpenAIAdapter | None:
    """Initialize the OpenAI adapter (called once at startup).

    Returns the adapter instance only if an API key is actually stored;
    otherwise None (no key = cloud unconfigured, zero traffic possible).
    This is intentionally cheap - no network I/O, just reads the credential.
    """
    global _openai_adapter
    if _openai_adapter is None:
        adapter = OpenAIAdapter()
        if adapter.configured:
            _openai_adapter = adapter
    return _openai_adapter


def get_openai_adapter() -> OpenAIAdapter | None:
    """Return the initialized OpenAI adapter, or None."""
    return _openai_adapter


def init_anthropic_adapter() -> AnthropicAdapter | None:
    """Initialize the Anthropic adapter (called once at startup)."""
    global _anthropic_adapter
    if _anthropic_adapter is None:
        adapter = AnthropicAdapter()
        if adapter.configured:
            _anthropic_adapter = adapter
    return _anthropic_adapter


def get_anthropic_adapter() -> AnthropicAdapter | None:
    """Return the initialized Anthropic adapter, or None."""
    return _anthropic_adapter


def init_gemini_adapter() -> GeminiAdapter | None:
    """Initialize the Gemini adapter (called once at startup)."""
    global _gemini_adapter
    if _gemini_adapter is None:
        adapter = GeminiAdapter()
        if adapter.configured:
            _gemini_adapter = adapter
    return _gemini_adapter


def get_gemini_adapter() -> GeminiAdapter | None:
    """Return the initialized Gemini adapter, or None."""
    return _gemini_adapter
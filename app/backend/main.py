"""AgentSys prototype backend.

FastAPI app that serves the React frontend's /api endpoints and streams chat
from local Ollama models (and Ollama-hosted cloud models) over SSE.
"""

from __future__ import annotations

import asyncio
import httpx
import json
import os
import time
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ollama_client import DEFAULT_BASE_URL, OllamaClient, OllamaError, init_openai_adapter, get_openai_adapter
from ollama_client import CloudAdapterError, OpenAIAdapter
from store import Store

app = FastAPI(title="AgentSys", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    # The UI is served independently (static server on 8176; Vite dev on 5173),
    # so browser origins must be allow-listed for the API on 8175.
    allow_origins=[
        "http://127.0.0.1:8176", "http://localhost:8176",
        "http://127.0.0.1:5173", "http://localhost:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OllamaClient(DEFAULT_BASE_URL)
store = Store()
openai_adapter = init_openai_adapter()


class ConversationIn(BaseModel):
    model: str | None = None


class ChatIn(BaseModel):
    conversation_id: str
    model: str
    content: str = Field(min_length=1)


def sse(event: dict[str, Any]) -> str:
    return "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"


# -- system -------------------------------------------------------------------

@app.get("/api/health")
async def health() -> dict[str, Any]:
    version = await client.version()
    return {"ok": True, "ollama": version is not None, "ollama_version": version,
            "base_url": client.base_url}


# -- resource guard diagnostics (T-09, Architecture v1.3.2) --------------------

import psutil

_MARGIN_MB = 3072  # 3 GB load margin from the proposed resource guard


def _get_free_ram_mb() -> int:
    """Return free physical memory in MiB."""
    return int(psutil.virtual_memory().available / (1024 * 1024))


def _get_cpu_load_percent() -> float:
    """Return current CPU load as a percent (per-core average)."""
    try:
        return float(psutil.cpu_percent(interval=0.1))
    except Exception:
        return 0.0


async def _get_ollama_models() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (installed_models, loaded_models) with sizes in MiB.

    Installed comes from /api/tags ('size'); loaded (resident) comes from
    /api/ps. The resource-guard warning is evaluated against loaded models,
    since that is what actually consumes RAM right now.
    """
    installed: list[dict[str, Any]] = []
    loaded: list[dict[str, Any]] = []
    try:
        async with httpx.AsyncClient(timeout=10.0) as hc:
            r = await hc.get(f"{client.base_url}/api/tags")
            r.raise_for_status()
            for m in r.json().get("models", []):
                installed.append({"name": m.get("name", ""),
                                  "size_mb": int((m.get("size") or 0) / (1024 * 1024))})
            r2 = await hc.get(f"{client.base_url}/api/ps")
            r2.raise_for_status()
            for m in r2.json().get("models", []):
                loaded.append({"name": m.get("name", ""),
                               "size_mb": int((m.get("size") or 0) / (1024 * 1024))})
    except (httpx.HTTPError, ValueError):
        pass
    return installed, loaded


def _diagnostic_warning(loaded_models: list[dict[str, Any]], free_ram_mb: int) -> str:
    """Resource-guard warning per the model-resident-size + 3 GB margin rule."""
    if not loaded_models:
        return ""
    over = [m for m in loaded_models
            if m["size_mb"] and free_ram_mb < m["size_mb"] + _MARGIN_MB]
    if over:
        names = ", ".join(m["name"] for m in over)
        return (f"Loaded model(s) {names} leave less than a 3 GB margin over free RAM "
                f"({free_ram_mb} MB). Recommendation: load only one model at a time.")
    if len(loaded_models) > 1:
        return ("More than one model is loaded. Recommendation: load only one "
                "model at a time.")
    return ""


@app.get("/api/diagnostics", response_model=dict[str, Any])
async def diagnostics() -> dict[str, Any]:
    """Read-only diagnostics: free RAM, Ollama models, CPU load, guard warning."""
    free_ram_mb = _get_free_ram_mb()
    installed_models, loaded_models = await _get_ollama_models()
    cpu_load = _get_cpu_load_percent()
    return {
        "free_ram_mb": free_ram_mb,
        "cpu_load_percent": cpu_load,
        "ollama_models_installed": installed_models,
        "ollama_models_loaded": loaded_models,
        "warning": _diagnostic_warning(loaded_models, free_ram_mb),
    }


# -- models -------------------------------------------------------------------

@app.get("/api/models")
async def models() -> dict[str, Any]:
    try:
        return {"ok": True, "models": await client.list_models()}
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# -- conversations ------------------------------------------------------------

@app.post("/api/conversations")
async def create_conversation(body: ConversationIn | None = None) -> dict[str, Any]:
    return store.create_conversation(model=body.model if body else None)


@app.get("/api/conversations")
async def list_conversations() -> dict[str, Any]:
    return {"conversations": store.list_conversations()}


@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str) -> dict[str, Any]:
    conv = store.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": conv, "messages": store.get_messages(conversation_id)}


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str) -> dict[str, Any]:
    if not store.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"ok": True}


# -- chat (SSE) ---------------------------------------------------------------

def _history(conversation_id: str) -> list[dict[str, str]]:
    """Full prior turns for the model, from durable storage."""
    history: list[dict[str, str]] = []
    for m in store.get_messages(conversation_id):
        if m["role"] in ("user", "assistant") and m["content"]:
            history.append({"role": m["role"], "content": m["content"]})
    return history


@app.post("/api/chat")
async def chat(body: ChatIn) -> StreamingResponse:
    conv = store.get_conversation(body.conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    store.add_message(body.conversation_id, "user", body.content)
    messages = _history(body.conversation_id)
    started = time.monotonic()
    parts: list[str] = []

    async def stream() -> AsyncIterator[str]:
        nonlocal parts
        assistant_id = None
        yield sse({"type": "start"})
        try:
            async for chunk in client.stream_chat(model=body.model, messages=messages):
                if chunk.get("done"):
                    final = chunk
                    break
                delta = (chunk.get("message") or {}).get("content") or ""
                if delta:
                    parts.append(delta)
                    yield sse({"type": "delta", "content": delta})
            else:
                final = {}

            content = "".join(parts)
            eval_count = final.get("eval_count") or 0
            eval_duration = final.get("eval_duration") or 0
            stats: dict[str, Any] = {
                "elapsed_s": round(time.monotonic() - started, 2),
            }
            if eval_count and eval_duration:
                stats["output_tokens"] = eval_count
                stats["tokens_per_s"] = round(eval_count / (eval_duration / 1e9), 2)
            if final.get("prompt_eval_count"):
                stats["prompt_tokens"] = final["prompt_eval_count"]

            saved = store.add_message(body.conversation_id, "assistant", content,
                                      model=body.model, stats=stats)
            assistant_id = saved["id"]
            yield sse({"type": "done", "message_id": assistant_id, "stats": stats})
        except asyncio.CancelledError:
            # Client disconnected (Stop button) — persist the partial answer.
            content = "".join(parts)
            if content:
                saved = store.add_message(body.conversation_id, "assistant", content,
                                          model=body.model,
                                          stats={"elapsed_s": round(time.monotonic() - started, 2),
                                                 "stopped": True})
                assistant_id = saved["id"]
            raise
        except OllamaError as exc:
            if "".join(parts):
                store.add_message(body.conversation_id, "assistant", "".join(parts),
                                  model=body.model, stats={"stopped": True})
            yield sse({"type": "error", "detail": str(exc)})
        except Exception as exc:  # noqa: BLE001 — surfaced to the UI as a generic failure
            yield sse({"type": "error", "detail": f"Unexpected backend error: {exc}"})

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


# -- frontend production build -------------------------------------------------
# The UI is served independently (AgentSysStart.bat runs a static file server on
# port 8176 against app/frontend/dist), so this backend exposes the API only.

# -- agent loop (read-only tools, deterministic — ADR-004) ----------------------
#
# phi4-mini's Ollama template renders tool definitions only from a system
# message field, so the native `tools` API parameter is silently ignored for
# this model (verified against Ollama 0.40.16). The agent loop therefore uses a
# prompted JSON tool protocol — the same approach as the Phase 0 benchmark,
# which measured 100% JSON validity and tool selection for phi4-mini.

from tools import (TOOLS, allowed_roots, execute, ollama_tool_specs,
                   requires_approval, add_root, remove_root)
from web_tools import WEB_TOOLS as WEB_TOOLS_SPEC, web_configured, execute as web_execute

MAX_AGENT_STEPS = 6          # bounded: max tool calls per run
TOOL_RESULT_PREVIEW = 300    # chars shown in the UI chip tooltip

# Web switch: default OFF per privacy. When ON, web_search + fetch_page are
# offered to the model (requires TAVILY_API_KEY in .env / environment).
web_enabled: bool = False


def _web_switch_file() -> Path:
    base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    p = Path(base) / "AgentSys" / "prototype" / "web_switch.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_web_switch() -> bool:
    try:
        return bool(json.loads(_web_switch_file().read_text(
            encoding="utf-8")).get("enabled"))
    except (OSError, ValueError):
        return False


def _save_web_switch(enabled: bool) -> None:
    _web_switch_file().write_text(json.dumps({"enabled": enabled}), encoding="utf-8")


web_enabled = _load_web_switch()

# Deterministic tool gate (ADR-004: the backend authorizes tool use).
# phi4-mini reliably over-calls tools when they are offered for casual chat
# (adds ~10-15 s of latency), so tools are only offered for requests that
# plausibly need them. Broaden this heuristic deliberately over time.
import re
_TOOL_HINTS = re.compile(
    r"(?i)\b(time|date|today|current|now|day\b|file|files|folder|folders|"
    r"director(y|ies)|dir\b|read|opens?\b|lists?\b|contents?|size|sizes|"
    r"count|how many|scan|find\b|show\b|check\b|summarize|summary|"
    r"tools?\b|paths?\b|\.[a-z]{2,4}\b)")
# Web-related hints — only consulted when the Web switch is ON.
_WEB_HINTS = re.compile(
    r"(?i)\b(search|web|internet|online|browse|lookup|look up|"
    r"weather|news|price|prices|current events|headlines|"
    r"what is|who is|where is|when did|how many)\b")


def _wants_tools(content: str) -> bool:
    if _TOOL_HINTS.search(content):
        return True
    if web_enabled and _WEB_HINTS.search(content):
        return True
    return False


class AgentIn(BaseModel):
    conversation_id: str
    model: str
    content: str = Field(min_length=1)


def _build_tool_system_prompt() -> str:
    lines = ["You are AgentSys, a local Windows assistant. You can call these tools:"]
    for spec in ollama_tool_specs():
        fn = spec["function"]
        lines.append(f'- {fn["name"]}: {fn["description"]} '
                     f'Arguments JSON schema: {json.dumps(fn["parameters"])}')
    # Web tools (only when the Web switch is ON).
    if web_enabled:
        for name, spec in WEB_TOOLS_SPEC.items():
            lines.append(f'- {name}: {spec["description"]} '
                         f'Arguments JSON schema: {json.dumps(spec["parameters"])}')
    lines += [
        "",
        f"Approved folders: {', '.join(str(r) for r in allowed_roots()) or 'none'}.",
        "When the user mentions a file or folder inside an approved folder, use that "
        "folder-relative path (for example 'app\\backend'), not a guessed absolute path.",
        'To call a tool, reply with ONLY a single JSON object '
        '{"tool": "<name>", "arguments": {...}} and no other text.',
        "After you are given the tool results, give the final answer in normal prose.",
    ]
    if web_enabled:
        lines.append(
            "Web tools are available (the user enabled them). For ANY question that "
            "needs current or external information - share/stock prices, news, "
            "weather, sports scores, recent events, live data of any kind - you MUST "
            "call web_search first (and optionally fetch_page on a promising result). "
            "NEVER answer such questions from memory, NEVER say you lack internet "
            "access or a knowledge cutoff, and NEVER tell the user to look the answer "
            "up elsewhere: you have web tools for exactly this. Only reply directly "
            "without tools for questions you can fully answer without current data.")
    lines += [
        "Call a tool ONLY when the request clearly needs it: current date/time, "
        "listing a folder, reading a file in the approved scope"
        + (" or, as described above, current/external information via web_search"
           if web_enabled else "") + ". For greetings, "
        "small talk, opinions, or anything you already know, reply directly with "
        "normal prose and do NOT call any tool.",
        "If a tool result reports an error (for example a path outside the approved "
        "folders), explain that limitation to the user in plain language.",
    ]
    return "\n".join(lines)


def _extract_tool_call(text: str) -> tuple[str, dict[str, Any]] | None:
    """Parse a {"tool": ..., "arguments": ...} JSON object out of model text."""
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`").strip()
        if s.lower().startswith("json"):
            s = s[4:].strip()
    if not s.startswith("{"):
        return None
    depth = 0
    end = -1
    in_str = False
    escaped = False
    for i, ch in enumerate(s):
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end == -1:
        return None
    try:
        obj = json.loads(s[:end + 1])
    except ValueError:
        return None
    if isinstance(obj, dict) and (obj.get("tool") in TOOLS
                                  or obj.get("tool") == "openai_chat"):
        args = obj.get("arguments")
        return str(obj["tool"]), args if isinstance(args, dict) else {}
    if web_enabled and isinstance(obj, dict) and obj.get("tool") in WEB_TOOLS_SPEC:
        args = obj.get("arguments")
        return str(obj["tool"]), args if isinstance(args, dict) else {}
    return None


@app.get("/api/tools")
async def tools_info() -> dict[str, Any]:
    """Transparency endpoint: which tools exist and which folders are readable."""
    tool_list = [{"name": name, "description": spec["description"]}
                 for name, spec in TOOLS.items()]
    if web_enabled:
        tool_list += [{"name": name, "description": spec["description"]}
                      for name, spec in WEB_TOOLS_SPEC.items()]
    return {
        "tools": tool_list,
        "roots": [str(r) for r in allowed_roots()],
        "max_steps": MAX_AGENT_STEPS,
    }


class ScopeIn(BaseModel):
    path: str = Field(min_length=1)


@app.get("/api/scope")
async def get_scope() -> dict[str, Any]:
    """Which folders the file tools may read."""
    return {"roots": [str(r) for r in allowed_roots()]}


@app.post("/api/scope")
async def approve_scope(body: ScopeIn) -> dict[str, Any]:
    try:
        roots = add_root(body.path)
    except ToolError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"roots": [str(r) for r in roots]}


@app.delete("/api/scope")
async def revoke_scope(body: ScopeIn) -> dict[str, Any]:
    try:
        roots = remove_root(body.path)
    except ToolError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"roots": [str(r) for r in roots]}


# -- web switch -------------------------------------------------------------------

class WebIn(BaseModel):
    enabled: bool


@app.get("/api/web")
async def get_web() -> dict[str, Any]:
    """Whether the Web switch is ON and whether Tavily is configured."""
    return {"enabled": web_enabled, "configured": web_configured()}


@app.post("/api/web")
async def set_web(body: WebIn) -> dict[str, Any]:
    """Enable or disable the Web switch (web_search + fetch_page tools)."""
    global web_enabled
    if body.enabled and not web_configured():
        raise HTTPException(
            status_code=400,
            detail="TAVILY_API_KEY is not configured. Add it to "
                   "%LOCALAPPDATA%\\AgentSys\\prototype\\.env, D:\\Keys\\.env, "
                   "or D:\\AgentSys\\.env.",
        )
    web_enabled = body.enabled
    _save_web_switch(web_enabled)
    return {"enabled": web_enabled, "configured": web_configured()}


@app.get("/api/cloud")
async def cloud_status() -> dict[str, Any]:
    """Whether an OpenAI adapter key is stored (Credential Manager).

    The adapter itself makes no network calls; this only reports whether the
    cloud path is configured. Cloud stays OFF until the user approves a request
    (ADR-009); the approval chip is Phase 1 work.
    """
    return {"configured": openai_adapter is not None, "adapter": "openai"}


@app.post("/api/agent")
async def agent(body: AgentIn) -> StreamingResponse:
    """Agent loop: chat plus bounded, backend-authorized tool use (ADR-004).

    Events: start, delta, tool_start, tool_end, done, error.
    While a turn looks like a tool-call JSON it is buffered (not streamed);
    once it parses as a tool call it is executed and never shown as answer text.
    """
    conv = store.get_conversation(body.conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    store.add_message(body.conversation_id, "user", body.content)
    base_messages = _history(body.conversation_id)
    started = time.monotonic()
    tools_enabled = _wants_tools(body.content)
    system_prompt = _build_tool_system_prompt() if tools_enabled else None

    async def stream() -> AsyncIterator[str]:
        parts: list[str] = []   # final answer text only (tool-call JSON excluded)
        steps: list[dict[str, Any]] = []
        yield sse({"type": "start"})
        try:
            messages: list[dict[str, Any]] = (
                ([{"role": "system", "content": system_prompt}] if system_prompt else [])
                + list(base_messages))
            final: dict[str, Any] = {}
            for iteration in range(MAX_AGENT_STEPS + 1):
                iter_parts: list[str] = []
                streamed = 0  # chars of this turn already sent as deltas
                async for chunk in client.stream_chat(model=body.model,
                                                      messages=messages):
                    delta = (chunk.get("message") or {}).get("content") or ""
                    if not delta:
                        if chunk.get("done"):
                            final = chunk
                        continue
                    iter_parts.append(delta)
                    joined = "".join(iter_parts)
                    lead = joined.lstrip()
                    if streamed == 0 and (lead.startswith("{") or lead.startswith("```")):
                        if chunk.get("done"):
                            final = chunk
                        continue  # looks like a tool call — keep buffering
                    if streamed == 0:
                        yield sse({"type": "delta", "content": joined})
                        streamed = len(joined)
                    elif len(joined) > streamed:
                        yield sse({"type": "delta", "content": joined[streamed:]})
                        streamed = len(joined)
                    if chunk.get("done"):
                        final = chunk
                # reader exhausted without break — keep `final` from the done chunk

                text = "".join(iter_parts)
                call = _extract_tool_call(text) if iteration < MAX_AGENT_STEPS else None
                if call is None:
                    if streamed < len(text):  # buffered turn turned out to be an answer
                        yield sse({"type": "delta", "content": text[streamed:]})
                    parts.append(text)
                    break  # answer complete

                name, args = call
                t0 = time.monotonic()
                if name == "openai_chat":
                    # ADR-009 Phase 1 path: cloud calls are never auto-executed.
                    # No approval chip exists yet, so nothing is sent — the step
                    # records the pending-approval state with a payload preview.
                    if openai_adapter is None:
                        result, ok = ("OpenAI adapter not configured: no API key in "
                                      "Windows Credential Manager. Store it with "
                                      "cmdkey /generic:AgentSys-OpenAI."), False
                    else:
                        result, ok = (f"Cloud call 'openai_chat' requires one-time user "
                                      f"approval. Preview: model={model}, "
                                      f"{len(messages)} message(s). Not sent."), False
                elif name not in TOOLS and name not in WEB_TOOLS_SPEC:
                    # ADR-004: deny unknown tools without executing.
                    result, ok = f"Unknown tool '{name}'.", False
                elif requires_approval(name) and not (
                        name in WEB_TOOLS_SPEC and web_enabled):
                    # ADR-004 amendment rule (4): proposals outside the
                    # read-only set and web-when-switch-on are denied until the
                    # Phase 1 approval-chip UI exists.
                    result, ok = (
                        f"Tool '{name}' requires one-time user approval, which is "
                        "not yet available. Only read-only file tools and, with "
                        "the Web switch on, web tools can run in Phase 0."), False
                elif name in TOOLS:
                    result, ok = await asyncio.to_thread(execute, name, args)
                else:
                    result, ok = await asyncio.to_thread(web_execute, name, args)
                duration_ms = int((time.monotonic() - t0) * 1000)
                step = {"name": name, "args": args, "ok": ok,
                        "duration_ms": duration_ms,
                        "summary": result[:TOOL_RESULT_PREVIEW]}
                steps.append(step)
                yield sse({"type": "tool_start", "name": name, "args": args})
                yield sse({"type": "tool_end", "name": name, "ok": ok,
                           "duration_ms": duration_ms,
                           "summary": result[:TOOL_RESULT_PREVIEW]})
                messages.append({"role": "assistant", "content": text})
                messages.append({"role": "user",
                                 "content": f"[Tool result for {name}, ok={ok}]\n{result}"})
                # loop continues: next iteration produces the final answer

            content = "".join(parts)
            eval_count = final.get("eval_count") or 0
            eval_duration = final.get("eval_duration") or 0
            stats: dict[str, Any] = {"elapsed_s": round(time.monotonic() - started, 2)}
            if eval_count and eval_duration:
                stats["output_tokens"] = eval_count
                stats["tokens_per_s"] = round(eval_count / (eval_duration / 1e9), 2)
            if final.get("prompt_eval_count"):
                stats["prompt_tokens"] = final["prompt_eval_count"]
            if steps:
                stats["steps"] = steps

            saved = store.add_message(body.conversation_id, "assistant", content,
                                      model=body.model, stats=stats)
            yield sse({"type": "done", "message_id": saved["id"], "stats": stats})
        except asyncio.CancelledError:
            content = "".join(parts)
            if content or steps:
                stats = {"elapsed_s": round(time.monotonic() - started, 2), "stopped": True}
                if steps:
                    stats["steps"] = steps
                store.add_message(body.conversation_id, "assistant", content,
                                  model=body.model, stats=stats)
            raise
        except OllamaError as exc:
            if "".join(parts):
                store.add_message(body.conversation_id, "assistant", "".join(parts),
                                  model=body.model, stats={"stopped": True})
            yield sse({"type": "error", "detail": str(exc)})
        except Exception as exc:  # noqa: BLE001 — surfaced as a generic failure
            yield sse({"type": "error", "detail": f"Unexpected backend error: {exc}"})

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


def main() -> None:  # pragma: no cover — convenience launcher
    import os
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8175")))


if __name__ == "__main__":  # pragma: no cover
    main()

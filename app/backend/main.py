"""AgentSys prototype backend.

FastAPI app that serves the React frontend's /api endpoints and streams chat
from local Ollama models (and Ollama-hosted cloud models) over SSE.
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ollama_client import DEFAULT_BASE_URL, OllamaClient, OllamaError
from store import Store

app = FastAPI(title="AgentSys", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OllamaClient(DEFAULT_BASE_URL)
store = Store()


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
# When the React production build exists, serve it from this process so the
# AgentSysStart.bat launcher only needs the Python backend (no Node at runtime).

FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def frontend(full_path: str) -> Any:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found.")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")


def main() -> None:  # pragma: no cover — convenience launcher
    import os
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))


if __name__ == "__main__":  # pragma: no cover
    main()

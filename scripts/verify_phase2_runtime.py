"""Phase 2 runtime validation against live Ollama (the session-skipped checks).

Verifies, per PendingList.md section 5 (Phase 2 "skipped/not run"):
  1. Multi-turn fully offline chat on live Ollama (context carried across turns).
  2. Metrics capture: TTFT (first_token_s), tokens/s, output tokens.
  3. Second-call TTFT / prompt-eval drop (prefix/cache reuse observation).
  4. Cancel-within-seconds: abort mid-stream, partial text is captured.
  5. History survives restart: Store round-trip across close/reopen (temp DB).

Writes one JSONL result per check to .work/phase2_runtime_results.jsonl.
Never prints or stores conversation content beyond short verification markers.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

from model_provider import OllamaProvider, StreamStats  # noqa: E402
from ollama_client import OllamaClient  # noqa: E402
from store import Store  # noqa: E402

MODEL = "phi4-mini:4b"
OUT = Path(__file__).resolve().parents[1] / ".work" / "phase2_runtime_results.jsonl"


def emit(check: str, result: dict) -> None:
    result["check"] = check
    result["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(result) + "\n")
    print(json.dumps(result))


def extract_stats(final: dict) -> dict:
    return {
        "prompt_tokens": final.get("prompt_eval_count"),
        "output_tokens": final.get("eval_count"),
        "prompt_eval_s": round(final.get("prompt_eval_duration", 0) / 1e9, 3) or None,
        "eval_s": round(final.get("eval_duration", 0) / 1e9, 3) or None,
    }


async def drain(provider: OllamaProvider, messages: list, options: dict | None = None):
    """Stream a turn; returns (text, first_token_s, final_chunk|None)."""
    text_parts: list[str] = []
    first_token_s = None
    final = None
    t0 = time.perf_counter()
    async for chunk in provider.stream_chat(model=MODEL, messages=messages, options=options):
        if chunk.get("done"):
            final = chunk
            break
        content = (chunk.get("message") or {}).get("content") or ""
        if content and first_token_s is None:
            first_token_s = round(time.perf_counter() - t0, 3)
        text_parts.append(content)
    return "".join(text_parts), first_token_s, final


async def check_multiturn(provider: OllamaProvider) -> None:
    """Turn 1 plants a marker, turn 2 asks for it back with no reminder."""
    marker = "PINEAPPLE-42"
    history: list[dict] = []
    t1, ttft1, fin1 = await drain(provider, history + [
        {"role": "user", "content": f"Remember this code word: {marker}. Reply with exactly: SAVED"}])
    history += [{"role": "user", "content": f"Remember this code word: {marker}. Reply with exactly: SAVED"},
                {"role": "assistant", "content": t1}]
    t2, ttft2, fin2 = await drain(provider, history + [
        {"role": "user", "content": "What code word did I give you? Reply with only the code word."}])
    carried = marker in t2
    emit("multi_turn_context", {
        "ok": carried, "turn2_reply_contains_marker": carried,
        "ttft_turn1_s": ttft1, "ttft_turn2_s": ttft2,
        "stats_turn1": extract_stats(fin1) if fin1 else None,
        "stats_turn2": extract_stats(fin2) if fin2 else None,
    })


async def check_prefix_reuse(provider: OllamaProvider) -> None:
    """Same short prompt twice back-to-back; observe TTFT / prompt-eval change."""
    msgs = [{"role": "user", "content": "Reply with exactly: OK"}]
    a_ttft, a_fin = None, None
    _, a_ttft, a_fin = await drain(provider, msgs)
    b_ttft, b_fin = None, None
    _, b_ttft, b_fin = await drain(provider, msgs)
    emit("second_call_ttft", {
        "ttft_first_s": a_ttft, "ttft_second_s": b_ttft,
        "prompt_eval_first": (a_fin or {}).get("prompt_eval_duration"),
        "prompt_eval_second": (b_fin or {}).get("prompt_eval_duration"),
        "prompt_tokens_first": (a_fin or {}).get("prompt_eval_count"),
        "prompt_tokens_second": (b_fin or {}).get("prompt_eval_count"),
        "note": "observation only; drop in TTFT/prompt-eval indicates cache reuse",
    })


async def check_cancel(provider: OllamaProvider) -> None:
    """Abort after ~2 s; the loop-break path must yield captured partial text."""
    parts: list[str] = []
    t0 = time.perf_counter()
    aborted_at = None
    try:
        async for chunk in provider.stream_chat(
                model=MODEL, options={"keep_alive": "30m"},
                messages=[{"role": "user", "content": "Count from 1 to 30, one number per line."}]):
            if chunk.get("done"):
                break
            c = (chunk.get("message") or {}).get("content") or ""
            if c:
                parts.append(c)
            if aborted_at is None and time.perf_counter() - t0 > 2.0:
                aborted_at = round(time.perf_counter() - t0, 3)
                break
    except Exception as exc:  # loop-break must not raise
        emit("cancel_within_seconds", {"ok": False, "error": repr(exc)})
        return
    partial = "".join(parts)
    emit("cancel_within_seconds", {
        "ok": aborted_at is not None and len(partial) > 0,
        "aborted_after_s": aborted_at,
        "partial_chars": len(partial),
        "note": "partial text captured; persistence of partials covered by tests",
    })


def check_history_restart() -> None:
    """Store round-trip: write, close, reopen, verify messages survive."""
    db = Path(".work") / "phase2_restart_test.db"
    if db.exists():
        db.unlink()
    cid = None
    s = Store(str(db))
    try:
        cid = s.create_conversation()["id"]
        s.add_message(cid, "user", "hello")
        s.add_message(cid, "assistant", "hi")
        n_first = len(s.get_messages(cid))
        schema_first = s.schema_version
    finally:
        s.close()  # WAL checkpoint on close
    s2 = Store(str(db))  # "restart"
    try:
        msgs = s2.get_messages(cid)
        n_reopen = len(msgs)
        schema_reopen = s2.schema_version
    finally:
        s2.close()
    db.unlink()
    emit("history_survives_restart", {
        "ok": n_first == n_reopen == 2 and schema_first == schema_reopen,
        "messages_before": n_first, "messages_after": n_reopen,
        "schema_before": schema_first, "schema_after": schema_reopen,
    })


async def main() -> None:
    client = OllamaClient()
    provider = OllamaProvider(client)
    models = await provider.list_models()
    if not any(m.get("name", "").startswith(MODEL.split(":")[0]) for m in models):
        emit("preflight", {"ok": False, "error": f"{MODEL} not offered by Ollama"})
        return
    emit("preflight", {"ok": True, "model": MODEL, "models_seen": len(models)})
    await check_multiturn(provider)
    await check_prefix_reuse(provider)
    await check_cancel(provider)
    check_history_restart()


if __name__ == "__main__":
    asyncio.run(main())

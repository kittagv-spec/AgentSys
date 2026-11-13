#!/usr/bin/env python3
"""AgentSys Phase 0 model benchmark (stdlib only). Talks to a local Ollama server.

Usage:  python bench.py --models qwen3:4b gemma3:4b --ctx 4096 --runs 3
Output: bench_results.jsonl (raw) and a printed summary table.
Measures: load time, time to first token (client side), prefill and generation
speed (from Ollama counters), prefix-cache reuse, structured-output validity,
tool-selection accuracy, and Ollama process RAM. Quality/RAG scoring comes later
with the golden set.
"""
import argparse, json, statistics as st, subprocess, sys, time, urllib.request, urllib.error

HOST = "http://127.0.0.1:11434"

def call(path, body=None, stream=False, timeout=900):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def get_json(path, body=None):
    with call(path, body) as r:
        return json.loads(r.read())

def generate(model, prompt, ctx, think=False, fmt=None, num_predict=200, keep_alive="10m"):
    """Streaming generate. Returns dict with ttft, text, and Ollama counters."""
    body = {"model": model, "prompt": prompt, "stream": True, "keep_alive": keep_alive,
            "options": {"num_ctx": ctx, "temperature": 0, "num_predict": num_predict}}
    if fmt is not None:
        body["format"] = fmt
    if think is not None:
        body["think"] = think
    t0 = time.perf_counter()
    try:
        resp = call("/api/generate", body)
    except urllib.error.HTTPError as e:
        if think is not None and e.code == 400:          # model without thinking support
            body.pop("think", None)
            resp = call("/api/generate", body)
        else:
            raise
    ttft, text, final = None, [], {}
    with resp:
        for line in resp:
            if not line.strip():
                continue
            chunk = json.loads(line)
            piece = chunk.get("response", "")
            if piece and ttft is None:
                ttft = time.perf_counter() - t0
            text.append(piece)
            if chunk.get("done"):
                final = chunk
    total = time.perf_counter() - t0
    ns = 1e9
    pe, pd = final.get("prompt_eval_count", 0), final.get("prompt_eval_duration", 0)
    ec, ed = final.get("eval_count", 0), final.get("eval_duration", 0)
    return {"ttft_s": ttft, "total_s": total, "text": "".join(text),
            "load_s": final.get("load_duration", 0) / ns,
            "prompt_tokens": pe, "prefill_tps": (pe / (pd / ns)) if pd else None,
            "gen_tokens": ec, "gen_tps": (ec / (ed / ns)) if ed else None}

def unload(model):
    try:
        call("/api/generate", {"model": model, "keep_alive": 0, "prompt": ""}).read()
    except Exception:
        pass

def ollama_ram_gb():
    try:
        cmd = ["powershell", "-NoProfile", "-Command",
               "(Get-Process | Where-Object {$_.ProcessName -like 'ollama*'} | Measure-Object WorkingSet64 -Sum).Sum"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
        return round(int(out) / 1024**3, 2) if out else None
    except Exception:
        return None

FILLER = ("The maintenance log for line 3 records the following events. Pump P-114 was inspected on "
          "12 March and showed bearing noise; the vendor advised replacement within 30 days. The "
          "conveyor guard on station 7 was found worn and flagged for replacement. Invoice INV-2024-0031 "
          "covers the spare parts. ")
def long_prompt(target_tokens, question):
    reps = max(1, int(target_tokens / 75))                # roughly 75 tokens per filler paragraph
    return FILLER * reps + "\n\nQuestion: " + question

TOOLS = [
 {"name": "calculator", "args": {"expression": "string"}},
 {"name": "document_search", "args": {"query": "string"}},
 {"name": "read_document", "args": {"document_id": "string"}},
 {"name": "none", "args": {}},
]
TOOL_PROMPT = ("You route requests to tools. Tools: " + json.dumps(TOOLS) +
               "\nReply with JSON {\"tool\": <name>, \"arguments\": {...}} only.\nRequest: ")
TOOL_CASES = [
 ("What is 18% of 2450?", "calculator"), ("Find the invoice for pump spares in my documents", "document_search"),
 ("Compute (125*8)/5 + 17", "calculator"), ("Search my files for the warranty terms", "document_search"),
 ("Open document doc_0042 and show it", "read_document"), ("Say hello", "none"),
 ("How many days between 3 March and 29 April?", "calculator"), ("Which report mentions bearing noise?", "document_search"),
 ("Read the document with id doc_0007", "read_document"), ("Thanks, that's all", "none"),
]
SCHEMA = {"type": "object", "properties": {"tool": {"type": "string", "enum": [t["name"] for t in TOOLS]},
          "arguments": {"type": "object"}}, "required": ["tool", "arguments"]}

def bench_model(model, ctx, runs, think):
    rec = {"model": model, "ctx": ctx, "think": think, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    tags = {m["name"]: m for m in get_json("/api/tags").get("models", [])}
    t = tags.get(model, {})
    rec["digest"] = (t.get("digest") or "")[:12]
    rec["quant"] = t.get("details", {}).get("quantization_level")
    rec["ollama"] = get_json("/api/version").get("version")

    unload(model); time.sleep(2)
    cold = generate(model, "Reply with the single word: ready", ctx, think=think, num_predict=8)
    rec["cold_load_s"] = round(cold["load_s"], 2); rec["cold_ttft_s"] = round(cold["ttft_s"] or 0, 2)

    def agg(vals): return round(st.median(vals), 2) if vals else None
    short, longp, tps_g, tps_p = [], [], [], []
    for _ in range(runs):
        r = generate(model, "Explain in two sentences why the sky is blue.", ctx, think=think, num_predict=80)
        short.append(r["ttft_s"] or 0); tps_g.append(r["gen_tps"] or 0)
        r = generate(model, long_prompt(1500, "Which pump needs replacement and within how many days?"),
                     ctx, think=think, num_predict=40)
        longp.append(r["ttft_s"] or 0); tps_p.append(r["prefill_tps"] or 0)
        rec["long_prompt_tokens"] = r["prompt_tokens"]
    rec.update(short_ttft_p50=agg(short), short_ttft_max=round(max(short), 2),
               long_ttft_p50=agg(longp), long_ttft_max=round(max(longp), 2),
               gen_tps_p50=agg(tps_g), prefill_tps_p50=agg(tps_p))

    # prefix reuse: same long prefix, different question
    a = generate(model, long_prompt(1500, "Which invoice covers spare parts?"), ctx, think=think, num_predict=20)
    b = generate(model, long_prompt(1500, "Which station has a worn guard?"), ctx, think=think, num_predict=20)
    rec["prefix_first_ttft_s"] = round(a["ttft_s"] or 0, 2); rec["prefix_second_ttft_s"] = round(b["ttft_s"] or 0, 2)
    rec["prefix_second_prompt_tokens_evaluated"] = b["prompt_tokens"]; rec["prefix_first_prompt_tokens"] = a["prompt_tokens"]

    # structured output + tool selection
    valid = correct = 0
    for q, want in TOOL_CASES:
        r = generate(model, TOOL_PROMPT + q, ctx, think=think, fmt=SCHEMA, num_predict=80)
        try:
            obj = json.loads(r["text"]); valid += 1
            if obj.get("tool") == want: correct += 1
        except Exception:
            pass
    n = len(TOOL_CASES)
    rec["json_valid_pct"] = round(100 * valid / n); rec["tool_correct_pct"] = round(100 * correct / n)
    rec["ollama_ram_gb"] = ollama_ram_gb()
    return rec

def main():
    global HOST
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--ctx", type=int, default=4096)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--think", choices=["off", "on", "both"], default="off")
    ap.add_argument("--host", default=HOST)
    ap.add_argument("--out", default="bench_results.jsonl")
    a = ap.parse_args()
    HOST = a.host
    modes = {"off": [False], "on": [True], "both": [False, True]}[a.think]
    rows = []
    for m in a.models:
        for th in modes:
            print(f"\n>>> {m}  ctx={a.ctx}  think={th}", flush=True)
            try:
                rec = bench_model(m, a.ctx, a.runs, th)
            except Exception as e:
                rec = {"model": m, "think": th, "error": str(e)}
                print("   FAILED:", e)
            rows.append(rec)
            with open(a.out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            unload(m)
    cols = ["model", "think", "cold_load_s", "short_ttft_p50", "long_ttft_p50", "gen_tps_p50", "prefill_tps_p50",
            "prefix_first_ttft_s", "prefix_second_ttft_s", "prefix_second_prompt_tokens_evaluated",
            "json_valid_pct", "tool_correct_pct", "ollama_ram_gb"]
    print("\n" + " | ".join(cols))
    for r in rows:
        print(" | ".join(str(r.get(c, "-")) for c in cols))
    print(f"\nRaw results appended to {a.out}. Close other apps first and keep the PC on mains power.")

if __name__ == "__main__":
    main()

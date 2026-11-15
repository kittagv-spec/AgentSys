#!/usr/bin/env python3
"""AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).

Round 3 protocol (section 6.3, Execution Plan v1.3.2):
  * clean run: close browsers/IDEs/AI tools, stop loaded models, confirm >=10 GB free,
    then run python bench2.py --models phi4-mini:4b gemma3:4b qwen3.5:4b qwen3.5:2b-unsloth --ctx 4096
  * typical-desktop run: same command with --force while usual applications are open

Fixes from round 2:
  * cold prefill measured on UNIQUE prompts (each size runs twice to separate warm-up from steady state)
  * agent-loop pattern: stable prefix + growing observations, step by step
  * RAM from /api/ps (model size resident) plus system free RAM
  * thinking-mode output read from the 'thinking' field
  * tool test checks required argument presence
  * --force skips machine-state checks (for typical-desktop run)
  * checks ollama ps and stops loaded models before benchmarking (clean run)

Usage:
  Clean run:    python bench2.py --models phi4-mini:4b gemma3:4b qwen3.5:4b qwen3.5:2b-unsloth --ctx 4096 --out bench_clean.jsonl
  Typical run:  python bench2.py --models phi4-mini:4b gemma3:4b qwen3.5:4b qwen3.5:2b-unsloth --ctx 4096 --force --out bench_typical.jsonl
"""
import argparse, json, random, statistics as st, string, subprocess, time, urllib.error, urllib.request

CFG = {"host": "http://127.0.0.1:11434"}
MIN_FREE_GB = 10.0  # section 6.3: confirm at least 10 GB free before a clean run

def call(path, body=None, timeout=1200):
    req = urllib.request.Request(CFG["host"] + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def get_json(path, body=None):
    with call(path, body) as r:
        return json.loads(r.read())

def generate(model, prompt, ctx, think=False, fmt=None, num_predict=64, keep_alive="10m"):
    body = {"model": model, "prompt": prompt, "stream": True, "keep_alive": keep_alive,
            "options": {"num_ctx": ctx, "temperature": 0, "num_predict": num_predict}}
    if fmt is not None:
        body["format"] = fmt
    body["think"] = think
    t0 = time.perf_counter()
    try:
        resp = call("/api/generate", body)
    except urllib.error.HTTPError as e:
        if e.code == 400:                        # model has no thinking switch
            body.pop("think", None)
            resp = call("/api/generate", body)
        else:
            raise
    first_any = first_answer = None
    text, final = [], {}
    with resp:
        for line in resp:
            if not line.strip():
                continue
            ch = json.loads(line)
            r, th = ch.get("response", ""), ch.get("thinking", "")
            now = time.perf_counter() - t0
            if (r or th) and first_any is None:
                first_any = now
            if r and first_answer is None:
                first_answer = now
            text.append(r)
            if ch.get("done"):
                final = ch
    ns = 1e9
    pd, ed = final.get("prompt_eval_duration", 0), final.get("eval_duration", 0)
    return {"ttft": first_any, "ttft_answer": first_answer, "total": time.perf_counter() - t0, "text": "".join(text),
            "load_s": final.get("load_duration", 0) / ns, "prompt_tokens": final.get("prompt_eval_count", 0),
            "prefill_tps": (final.get("prompt_eval_count", 0) / (pd / ns)) if pd else None,
            "gen_tokens": final.get("eval_count", 0), "gen_tps": (final.get("eval_count", 0) / (ed / ns)) if ed else None}

def unload(model):
    try:
        call("/api/generate", {"model": model, "keep_alive": 0, "prompt": ""}).read()
    except Exception:
        pass

def stop_loaded_models():
    try:
        models = get_json("/api/ps").get("models", [])
        for m in models:
            name = m.get("name") or m.get("model")
            if name:
                try:
                    unload(name)
                    print(f"   Unloaded model: {name}")
                except Exception:
                    pass
    except Exception as e:
        print(f"   Warning: could not query /api/ps: {e}")

def free_ram_gb():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
              "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,2)"],
              capture_output=True, text=True, timeout=20).stdout.strip()
        return round(float(out) / 1024, 2) if out else None
    except Exception:
        return None

def resident_and_free_ram(model):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=10))

PARA = ("The maintenance log for line 3 records the following events. Pump P-114 was inspected on 12 March and "
        "showed bearing noise; the vendor advised replacement within 30 days. The conveyor guard on station 7 was "
        "found worn and flagged for replacement. Invoice INV-2024-0031 covers the spare parts. ")      # about 73 tokens

def filler(tokens, tag):
    return f"Session {tag}. " + PARA * max(1, round(tokens / 73))

def resident_and_free_ram(model):
    res = None
    try:
        for m in get_json("/api/ps").get("models", []):
            if m.get("name") == model or m.get("model") == model:
                res = round(m.get("size", 0) / 1024**3, 2)
    except Exception:
        pass
    free = free_ram_gb()
    return res, free

def check_machine_state(force: bool):
    problems = []
    try:
        loaded = get_json("/api/ps").get("models", [])
        if loaded:
            names = [m.get("name") or m.get("model") or "?" for m in loaded]
            problems.append(f"Ollama has loaded models: {names} (run will stop them unless --force)")
    except Exception as e:
        problems.append(f"Could not query Ollama /api/ps: {e}")
    free = free_ram_gb()
    if free is not None and free < MIN_FREE_GB:
        problems.append(f"Free RAM {free} GB < {MIN_FREE_GB} GB minimum for a clean run")
    if problems:
        print("Machine state check:")
        for p in problems:
            print(f"  ! {p}")
        if force:
            print("  --force set: proceeding anyway (typical-desktop run)")
            return True
        print("  Aborting. Close apps, stop models, free RAM, then re-run without --force.")
        return False
    print(f"Machine state OK: free RAM = {free} GB, no loaded models")
    return True

def nonce():
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=10))

TOOLS = [{"name": "calculator", "args": {"expression": "string"}},
         {"name": "document_search", "args": {"query": "string"}},
         {"name": "read_document", "args": {"document_id": "string"}},
         {"name": "none", "args": {}}]
TOOL_PROMPT = ("You route requests to tools. Tools: " + json.dumps(TOOLS) +
               "\nReply with JSON {\"tool\": <name>, \"arguments\": {...}} only.\nRequest: ")
REQ_ARG = {"calculator": "expression", "document_search": "query", "read_document": "document_id", "none": None}
CASES = [
 ("What is 18% of 2450?", "calculator"), ("Find the invoice for pump spares in my documents", "document_search"),
 ("Compute (125*8)/5 + 17", "calculator"), ("Search my files for the warranty terms", "document_search"),
 ("Open document doc_0042 and show it", "read_document"), ("Say hello", "none"),
 ("How many days between 3 March and 29 April?", "calculator"), ("Which report mentions bearing noise?", "document_search"),
 ("Read the document with id doc_0007", "read_document"), ("Thanks, that's all", "none"),
 ("Add 120, 85 and 40, then take 18 percent tax on the total", "calculator"),
 ("Do my documents say anything about the conveyor guard?", "document_search"),
 ("Show me the contents of doc_0113", "read_document"), ("What can you help me with?", "none"),
 ("Convert 2.5 hours to minutes", "calculator"), ("Look up the vendor's name from the March inspection", "document_search"),
 ("Fetch doc_0310", "read_document"), ("Good morning", "none"),
 ("What is 7 squared minus 12?", "calculator"), ("Which files mention INV-2024-0031?", "document_search"),
]
SCHEMA = {"type": "object", "properties": {"tool": {"type": "string", "enum": [t["name"] for t in TOOLS]},
          "arguments": {"type": "object"}}, "required": ["tool", "arguments"]}

def bench(model, a):
    rec = {"model": model, "ctx": a.ctx, "think": a.think == "on", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    think = a.think == "on"
    tags = {m["name"]: m for m in get_json("/api/tags").get("models", [])}
    t = tags.get(model, {})
    rec.update(digest=(t.get("digest") or "")[:12], quant=t.get("details", {}).get("quantization_level"),
               ollama=get_json("/api/version").get("version"))

    unload(model); time.sleep(2)
    c = generate(model, "Reply with one word: ready", a.ctx, think, num_predict=8)
    rec["cold_load_s"] = round(c["load_s"], 1)
    rec["resident_gb"], rec["free_ram_gb"] = resident_and_free_ram(model)

    # generation speed (two runs, 150 tokens)
    g = [generate(model, "Write about 120 words on how rolling bearings fail.", a.ctx, think, num_predict=150)["gen_tps"] or 0
         for _ in range(2)]
    rec["gen_tps"] = round(st.median(g), 2)

    # cold prefill on UNIQUE prompts
    for n in a.sizes:
        tt = []
        for _ in range(a.reps):                  # each rep uses a fresh unique prompt, so none can be cached
            r = generate(model, filler(n, nonce()) + "\nQuestion: which pump needs replacement?", a.ctx, think, num_predict=4)
            tt.append(round(r["ttft"] or 0, 1))
        rec[f"cold_ttft_{n}_s"] = tt             # first entry includes any one-off warm-up cost
        rec[f"cold_prefill_tps_{n}"] = round(r["prompt_tokens"] / (r["ttft"] or 1), 1)   # from the last rep
        rec[f"cold_tokens_{n}"] = r["prompt_tokens"]

    # agent-loop pattern: stable prefix, observations appended each step
    tag = nonce()
    prefix = filler(a.prefix, tag) + "\nYou are the agent. Decide the next action.\n"
    obs, ttfts = "", []
    for k in range(1, a.steps + 1):
        r = generate(model, prefix + obs + f"Next action (step {k}):", a.ctx, think, num_predict=4)
        ttfts.append(round(r["ttft"] or 0, 1))
        obs += f"Observation {k}: " + PARA[:110].replace("Pump", f"Unit{k}") + "\n"
    rec["loop_ttfts_s"] = ttfts
    rec["loop_reuse_ok"] = bool(len(ttfts) > 2 and st.median(ttfts[1:]) < 0.5 * ttfts[0])

    if not a.skip_tools:
        tool_ok = args_ok = valid = 0
        for q, want in CASES:
            r = generate(model, TOOL_PROMPT + q, a.ctx, think, fmt=SCHEMA, num_predict=80)
            try:
                o = json.loads(r["text"]); valid += 1
                if o.get("tool") == want:
                    tool_ok += 1
                    need = REQ_ARG[want]
                    if need is None or (isinstance(o.get("arguments"), dict) and str(o["arguments"].get(need, "")).strip()):
                        args_ok += 1
            except Exception:
                pass
        n = len(CASES)
        rec.update(json_valid_pct=round(100 * valid / n), tool_correct_pct=round(100 * tool_ok / n), tool_and_args_pct=round(100 * args_ok / n))
    return rec

def main():
    ap = argparse.ArgumentParser(description="AgentSys Phase 0 benchmark v2.1")
    ap.add_argument("--models", nargs="+", default=["phi4-mini:4b", "gemma3:4b", "qwen3.5:4b", "qwen3.5:2b-unsloth"],
                    help="Models to benchmark (default: phi4-mini:4b gemma3:4b qwen3.5:4b qwen3.5:2b-unsloth)")
    ap.add_argument("--ctx", type=int, default=4096)
    ap.add_argument("--sizes", type=int, nargs="+", default=[300, 800, 1500])
    ap.add_argument("--reps", type=int, default=2, help="unique prompts per size; rep 1 shows warm-up, later reps steady state")
    ap.add_argument("--prefix", type=int, default=800, help="stable prefix tokens for the loop test")
    ap.add_argument("--steps", type=int, default=5)
    ap.add_argument("--think", choices=["off", "on"], default="off")
    ap.add_argument("--skip-tools", action="store_true")
    ap.add_argument("--force", action="store_true", help="skip machine-state checks (typical-desktop run)")
    ap.add_argument("--host", default=CFG["host"])
    ap.add_argument("--out", default="bench2_results.jsonl")
    a = ap.parse_args()
    CFG["host"] = a.host
    if not a.force:
        if not check_machine_state(force=False):
            return 1
    stop_loaded_models()
    time.sleep(2)
    for m in a.models:
        print(f"\n>>> {m}  ctx={a.ctx}  think={a.think}", flush=True)
        try:
            rec = bench(m, a)
        except Exception as e:
            rec = {"model": m, "error": str(e)}
            print("   FAILED:", e)
        rows.append(rec)
        with open(a.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)
        unload(m)
    keys = ["model", "gen_tps", "cold_load_s", "resident_gb", "free_ram_gb"] + \
           [f"cold_ttft_{n}_s" for n in a.sizes] + ["loop_ttfts_s", "loop_reuse_ok", "json_valid_pct", "tool_correct_pct", "tool_and_args_pct"]
    print("\n" + " | ".join(keys))
    for r in rows:
        print(" | ".join(str(r.get(k, "-")) for k in keys))
    print(f"\nRaw results appended to {a.out}")

if __name__ == "__main__":
    main()

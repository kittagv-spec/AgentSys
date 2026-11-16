#!/usr/bin/env python3
"""AgentSys requirements audit (static evidence + optional Ollama runtime probe).

Usage:
    python agentsys_compliance.py /path/to/AgentSys
    python agentsys_compliance.py /path/to/AgentSys --ollama-probe
    python agentsys_compliance.py /path/to/AgentSys --format json --output audit.json

IMPORTANT: Source-code keywords are only evidence that an implementation may exist.
They are not proof that a UI, security control, data source, or workflow works.
Review every CANDIDATE/PARTIAL item using its acceptance check and run the project's
own test suite. Missing keyword evidence can also be a false negative when code uses
an unusual name or delegates behavior to a separate service.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Requirement:
    id: str
    area: str
    title: str
    evidence_groups: tuple[tuple[str, ...], ...]
    acceptance_check: str
    module_plan: str


# Each evidence group is an OR-list; all groups must be represented for a
# CANDIDATE result. Terms are case-insensitive and searched in implementation files.
R = Requirement
REQUIREMENTS = [
    R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compatible model.", "Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI."),
    R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through successful model readiness; verify errors and retry.", "Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks."),
    R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent launches use it.", "Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space."),
    R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.", "Create a deterministic diagnostics module using OS/hardware probes and a documented hardware-to-model rules table; show the rationale and allow override."),
    R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.", "Keep onboarding logic in deterministic code (hardware checks, provider checks, fixed wizard states); make any small model optional, never a prerequisite."),
    R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.", "Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check."),
    R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuity.", "Implement a chat UI backed by a conversation service with streaming/loading/error states and accessible controls."),
    R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool request; confirm only configured providers and enabled tools are reachable.", "Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default."),
    R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first useful answer and record required user actions; remove nonessential setup steps.", "Provide sensible local-first defaults, a short guided setup, and defer optional integrations until needed."),
    R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.", "Add a document-library settings screen with folder selection/import, validation, and persisted path."),
    R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")), "Index a folder, add/edit/delete files, and verify only affected documents update; test interruption/resume.", "Implement a background job queue plus file watcher or scan manifest (content hash/mtime/size); track file IDs, versions, and deletions."),
    R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed documents; verify retrieved chunks are actually passed to generation.", "Add parser → chunker → embedding/index → retriever → grounded answer pipeline; keep retrieval and generation interfaces replaceable."),
    R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify readable text/tables are extracted or a clear unsupported-file error is shown.", "Create format-specific parsers (PDF, DOCX, XLSX, CSV, TXT/Markdown) behind a common ingestion interface; report parser failures per file."),
    R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters."),
    R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known PDF pages, spreadsheet sheets, and Markdown headings; click/open each cited source.", "Preserve source URI and location metadata through retrieval; render clickable citations and implement open-file actions where the OS permits."),
    R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, status/progress, and document deletion; ensure deleted content is removed from the index.", "Expose idempotent index-job controls and document lifecycle APIs; remove embeddings and metadata transactionally."),
    R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.", "Add a market workspace with separate index/sector/flow/watchlist/portfolio/news/research/alert components; define data contracts and mark simulated data conspicuously."),
    R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.", "Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh."),
    R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provider credentials and verify no synthetic price is shown as live; validate timestamps and source attribution.", "Use only an official NSE interface where available or an NSE-authorised vendor; store source, timestamp, delay, and status with every quote; fail closed on missing data."),
    R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval")), "Configure a provider, test valid/invalid credentials, save refresh settings, and verify secrets are not displayed again.", "Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls."),
    R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/document retrieval still work while online market/news features report unavailable/stale.", "Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators."),
    R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools are blocked; re-enable and confirm user choice persists.", "Add a global web-access policy setting enforced by the request/tool layer, not merely hidden in the UI."),
    R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and block another; test connectivity and confirm policy applies to every web tool.", "Implement source allowlists and provider health checks in a shared network policy service."),
    R("NET-03", "Internet/web", "Online use is optional; local features remain available offline", (("offline", "network unavailable"), ("local", "offline mode"), ("document", "chat", "rag")), "Run core local workflows without network access and verify no hidden network dependency blocks them.", "Keep local inference, files, and indexes independent of online services; add offline integration tests."),
    R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the key is protected and not echoed.", "Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI."),
    R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a cloud/local preference, observe routing across representative tasks, then manually override and verify the override wins.", "Implement an explicit routing policy with configurable target share and user override; document that percentages are targets, not guarantees."),
    R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blocked/falls back per policy; inspect provider/model on each request.", "Add usage metering, price tables, budget enforcement before calls, and per-request provider/model/token/cost metadata."),
    R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.", "Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny."),
    R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approval.", "Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths."),
    R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "manual")), "Test local/cloud provider availability, task categories, policy changes, and manual override; inspect chosen model before dispatch.", "Build a provider-neutral model router that evaluates task, availability, privacy, budget, and user override; return a visible route decision."),
    R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud is not called and a useful local/unavailable response is given.", "Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation."),
    R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a preference and project decision, restart, and verify only intended information is available in context.", "Implement scoped, persistent memory with provenance and retention rules; keep sensitive financial data opt-in."),
    R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and verify deleted data is not retrieved or present in backups per policy.", "Add a memory-management UI/API with per-item edit/delete and deletion propagation to derived indexes/caches."),
    R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, and verify access controls.", "Persist conversation metadata/messages and provide full-text search, pagination, and retention/export controls."),
    R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("document retrieval", "retriever"), ("reminder", "schedule reminder"), ("computer action", "computer use")), "Exercise each promised tool; verify unavailable tools are clearly reported and all actions pass through a permission gate.", "Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests."),
    R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes and verify no write occurs before confirmation.", "Add a dry-run/preview stage for side effects; show target, diff, and risk before an execution token is granted."),
    R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk actions without approval; ensure deny-by-default and test revoked approvals.", "Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI."),
    R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, failure, and cancellation; confirm timestamps and secrets/prompt-sensitive data are redacted.", "Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy."),
    R("TOOL-05", "Tools/actions", "No unrestricted shell/arbitrary command execution", (("shell", "subprocess", "command execution"), ("allowlist", "sandbox", "restricted", "disabled", "approval")), "Search for shell execution paths and test policy bypasses; ensure arbitrary commands are denied or tightly sandboxed/allowlisted.", "Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit."),
    R("PRINC-01", "Core principles", "Local-first defaults; cloud and internet optional/controlled", (("local",), ("default",), ("cloud", "internet"), ("optional", "opt-in", "consent")), "Run disconnected with cloud keys configured; verify ordinary workflows stay local and online features remain opt-in.", "Centralize local-first defaults and enforce opt-in for each outbound provider/tool."),
    R("PRINC-02", "Core principles", "Transparent provider selection and capability-unavailable status", (("provider", "model"), ("status", "unavailable", "not configured"), ("display", "ui", "response")), "Inspect normal, fallback, and failure states; verify provider/model and reason are visible to the user.", "Return route/provider metadata and structured capability states to the UI; never silently switch providers."),
    R("PRINC-03", "Core principles", "User-selected storage for models and document libraries", (("storage", "directory", "folder", "path"), ("model",), ("document", "library")), "Configure separate model and library paths; restart and confirm both remain in effect.", "Persist separate validated model and library paths; show disk usage, permissions, and migration behavior."),
    R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data; ensure timestamps/status labels and estimates are explicit.", "Attach provenance, timestamp, delay status, and estimation flag to data; render those fields beside answers and charts."),
    R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/provider errors and verify actionable messages, progress, retry, cancellation, and recovery.", "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."),
    R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run tests safely, inspect diffs, and verify risky changes require approval.", "Add an isolated coding workspace with project file access controls, diff preview, test runner sandbox, and optional git integration."),
    R("ADD-02", "Additional capabilities", "Schedule recurring jobs and workflows", (("schedule", "scheduler", "cron"), ("recurring", "interval", "workflow")), "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and execution logs.", "Add a scheduler service with explicit timezone, safe task permissions, pause controls, idempotency, and run history."),
    R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read permitted data, then attempt sending/changing/deleting without approval and verify the action is blocked.", "Add least-privilege email/calendar connectors; separate read/write scopes and require per-action approval for sends and event changes."),
    R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and diagram; compare extracted text and ensure OCR failures are surfaced.", "Add image/PDF page extraction plus OCR/vision adapters; preserve page/image coordinates and keep OCR text linked to its source."),
    R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each listed area, data import/export, calculations, and explicit disclaimers; test that financial actions are not silently executed.", "Add a finance module with separate ledgers/planning tools and audited formulas; keep user data local/private by default and distinguish estimates from advice."),
    R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("index", "vector"), ("integrity", "checksum", "hash")), "Back up all listed data, corrupt a copy, verify integrity failure is detected, and restore into a clean profile.", "Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test."),
    R("ADD-07", "Additional capabilities", "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory", (("security", "permissions"), ("api key", "secret", "credential"), ("audit",), ("privacy",), ("redact", "prompt", "log", "memory")), "Inspect UI permissions and logs; use a canary secret to verify it never appears in prompts, logs, memory, or error reports.", "Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests."),
    R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.", "Add a notification adapter and user controls; do not include sensitive content in OS notifications by default."),
    R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tailscale", "vpn"), ("localhost", "public internet", "bind")), "Verify remote access is off by default, authenticated/encrypted when enabled, and backend is not bound publicly without explicit secure configuration.", "Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration."),
    R("ADD-10", "Additional capabilities", "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls", (("plugin", "extension"), ("permission",), ("input", "schema"), ("output",), ("risk",), ("enable", "disable")), "Install a test plugin, inspect declared permissions/risk, deny a permission, disable/uninstall, and verify it cannot retain access.", "Define a versioned plugin manifest and capability sandbox; require explicit enablement and validate input/output schemas and risk levels."),
    R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and check content, citations, formatting, and error handling.", "Add format-specific exporters behind one report model; test round-trip readability and source citations."),
    R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable", "disable", "settings")), "Test microphone permission, transcription, spoken reply, mute/disable, and offline/privacy behavior.", "Add opt-in speech-to-text and text-to-speech adapters, device permission handling, and a global voice toggle."),
]

SOURCE_SUFFIXES = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java",
    ".kt", ".go", ".rs", ".cs", ".cpp", ".c", ".h", ".hpp", ".swift",
    ".rb", ".php", ".vue", ".svelte", ".html", ".css", ".scss", ".sql",
    ".toml", ".yaml", ".yml", ".json", ".ini", ".cfg", ".xml", ".sh", ".ps1",
    ".dockerfile", ".env.example",
}
SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", ".venv", "venv", "__pycache__", ".next", "coverage", "site-packages"}
MAX_FILE_BYTES = 2_000_000


def source_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(root)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            suffix = path.suffix.lower()
            if suffix not in SOURCE_SUFFIXES and path.name.lower() not in {"dockerfile", "makefile"}:
                continue
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            yield path
        except (OSError, ValueError):
            continue


def terms_match(text: str, term: str) -> bool:
    term = term.lower()
    if term.startswith("\\."):
        return term[1:] in text.lower()
    # Phrase-like terms tolerate spaces, underscores, and hyphens.
    parts = [re.escape(p) for p in re.split(r"[\s_-]+", term) if p]
    if not parts:
        return False
    pattern = r"\b" + r"[\s_-]*".join(parts) + r"\b"
    return re.search(pattern, text.lower()) is not None


def collect_evidence(root: Path):
    files = list(source_files(root))
    texts = {}
    for path in files:
        try:
            texts[path] = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            pass
    results = []
    for req in REQUIREMENTS:
        matched_groups = []
        matched_terms = []
        hits = []
        for group in req.evidence_groups:
            found = next((term for term in group if any(terms_match(text, term) for text in texts.values())), None)
            matched_groups.append(found is not None)
            if found:
                matched_terms.append(found)
                for path, text in texts.items():
                    if terms_match(text, found):
                        line = next((i for i, row in enumerate(text.splitlines(), 1) if terms_match(row, found)), None)
                        if line:
                            hits.append({"file": str(path.relative_to(root)), "line": line, "term": found})
                            break
        if all(matched_groups):
            status = "CANDIDATE — verify at runtime"
        elif any(matched_groups):
            status = "PARTIAL EVIDENCE — verify/add missing pieces"
        else:
            status = "NO IMPLEMENTATION EVIDENCE FOUND"
        results.append({
            **asdict(req),
            "status": status,
            "matched_evidence_terms": matched_terms,
            "evidence_locations": hits,
            "acceptance_check": req.acceptance_check,
            "module_plan": req.module_plan,
        })
    return files, results


def probe_ollama(base_url: str, timeout: float = 3.0):
    base_url = base_url.rstrip("/")
    result = {"url": base_url, "reachable": False, "version": None, "models": [], "error": None}
    try:
        req = urllib.request.Request(base_url + "/api/version", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            version_data = json.loads(response.read().decode("utf-8", errors="replace"))
        result["version"] = version_data.get("version")
        req = urllib.request.Request(base_url + "/api/tags", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            tag_data = json.loads(response.read().decode("utf-8", errors="replace"))
        result["models"] = [m.get("name", "<unnamed>") for m in tag_data.get("models", [])]
        result["reachable"] = True
        if not result["models"]:
            result["error"] = "Ollama is reachable, but no local models are listed."
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        result["error"] = str(exc)
    return result


def build_report(root: Path, ollama_url: Optional[str]):
    files, findings = collect_evidence(root)
    counts = {
        "candidate": sum(x["status"].startswith("CANDIDATE") for x in findings),
        "partial": sum(x["status"].startswith("PARTIAL") for x in findings),
        "no_evidence": sum(x["status"].startswith("NO IMPLEMENTATION") for x in findings),
    }
    return {
        "project_root": str(root.resolve()),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files_scanned": len(files),
        "requirements_total": len(findings),
        "summary": counts,
        "ollama_runtime_probe": probe_ollama(ollama_url) if ollama_url else None,
        "limitations": [
            "This is a heuristic source scan, not proof of working behavior or security.",
            "CANDIDATE means all configured evidence groups were found; run the acceptance check before marking compliant.",
            "NO IMPLEMENTATION EVIDENCE may be a false negative if the feature is implemented in another repository/service or uses different names.",
            "Market-data licensing/source authorization, privacy guarantees, and safe action approvals require human review and integration tests.",
        ],
        "findings": findings,
    }


def markdown_report(report):
    lines = [
        "# AgentSys Requirements Audit", "",
        f"- **Project:** `{report['project_root']}`",
        f"- **Generated (UTC):** {report['generated_at_utc']}",
        f"- **Source files scanned:** {report['files_scanned']}",
        f"- **Requirements:** {report['requirements_total']}",
        f"- **Candidate evidence:** {report['summary']['candidate']}",
        f"- **Partial evidence:** {report['summary']['partial']}",
        f"- **No evidence found:** {report['summary']['no_evidence']}", "",
        "> A candidate is not a pass. The scan detects code vocabulary; perform the acceptance check and run tests before claiming the feature works.", "",
    ]
    if report.get("ollama_runtime_probe"):
        p = report["ollama_runtime_probe"]
        lines += ["## Ollama runtime probe", "", f"- URL: `{p['url']}`", f"- Reachable: **{p['reachable']}**", f"- Version: `{p['version']}`", f"- Models: {', '.join('`'+x+'`' for x in p['models']) or 'none'}"]
        if p["error"]:
            lines.append(f"- Note: {p['error']}")
        lines.append("")
    lines += ["## Findings", ""]
    for item in report["findings"]:
        lines += [f"### {item['id']} — {item['title']}", "", f"**Area:** {item['area']}  \n**Status:** {item['status']}"]
        if item["evidence_locations"]:
            refs = ", ".join(f"`{x['file']}:{x['line']}` ({x['term']})" for x in item["evidence_locations"])
            lines += [f"**Evidence:** {refs}"]
        lines += ["", f"**How to verify:** {item['acceptance_check']}", "", f"**If missing/partial, incorporate:** {item['module_plan']}", ""]
    lines += ["## Limitations", ""] + [f"- {x}" for x in report["limitations"]]
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Audit AgentSys implementation evidence against the attached first-run and product requirements.")
    parser.add_argument("project", type=Path, help="Path to the AgentSys repository/source tree")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Report format (default: markdown)")
    parser.add_argument("--output", type=Path, help="Write report to this path; otherwise print it")
    parser.add_argument("--ollama-probe", action="store_true", help="Probe Ollama at localhost:11434 at runtime")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="Ollama base URL used with --ollama-probe")
    args = parser.parse_args()
    root = args.project.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        parser.error(f"project path is not a directory: {root}")
    report = build_report(root, args.ollama_url if args.ollama_probe else None)
    output = json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else markdown_report(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + ("\n" if not output.endswith("\n") else ""), encoding="utf-8")
        print(f"Report written to {args.output.resolve()}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())

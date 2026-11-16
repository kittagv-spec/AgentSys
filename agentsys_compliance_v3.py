#!/usr/bin/env python3
"""
AgentSys requirements compliance auditor (V3).

Audits an AgentSys repository against the Need1_AgentSys.md capability set
(56 requirements across sections 1-11) and tells you, per requirement, whether
a module is missing and how to incorporate it.

What V3 adds over V2:
  * Functional status is no longer always "NOT TESTED": pytest/JUnit results are
    mapped to requirement IDs (test names containing e.g. BOOT_01 / CLOUD-04).
  * Stricter evidence: comments ignored, file paths count, generic words are
    down-weighted, and terms must co-occur in one module (directory).
  * Static risk rules: shell/eval paths, hard-coded keys, public bind, TLS
    verification off, secrets in logs/plaintext, cloud calls without consent,
    random-generated prices.
  * Traceability: parses Need1_AgentSys.md and flags sections/capabilities that
    the catalogue does not cover (so new needs are not silently missed).
  * Gap action list: which modules to add and how, in priority order.
  * --emit-test-stubs writes a pytest skeleton with one test per requirement.
  * --hardware-probe gives reference CPU/RAM/disk/GPU values to compare with
    AgentSys's own diagnostics (BOOT-04).

IMPORTANT:
  - Static evidence is NOT proof of functional compliance.
  - A requirement is PASS only when mapped acceptance tests actually pass.
  - Missing evidence is reported as a gap, not as a verified failure.

Usage (PowerShell):
    py agentsys_compliance_v3.py "D:\\AgentSys" --needs Need1_AgentSys.md
    py agentsys_compliance_v3.py "D:\\AgentSys" --emit-test-stubs "D:\\AgentSys\\tests"
    py agentsys_compliance_v3.py "D:\\AgentSys" --run-tests --ollama-probe --hardware-probe
    py agentsys_compliance_v3.py "D:\\AgentSys" --junit results.xml --output audit.md
    py agentsys_compliance_v3.py "D:\\AgentSys" --format json --output audit.json --strict
    py agentsys_compliance_v3.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "3.0.0"

REQUIREMENTS = [
    {
        "id": "BOOT-01",
        "area": "First run",
        "title": "Detect Ollama installation/service and compatible local models",
        "evidence_groups": [
            [
                "ollama"
            ],
            [
                "api/tags",
                "list_models",
                "show",
                "model list",
                "ollama list"
            ]
        ],
        "acceptance_check": "Test with Ollama absent, stopped, and running with/without a compatible model.",
        "module_plan": "Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI."
    },
    {
        "id": "BOOT-02",
        "area": "First run",
        "title": "Guide installation/configuration and model download when missing",
        "evidence_groups": [
            [
                "ollama"
            ],
            [
                "pull",
                "download",
                "install",
                "setup wizard",
                "setup flow"
            ]
        ],
        "acceptance_check": "On a clean machine, follow setup from missing Ollama through successful model readiness; verify errors and retry.",
        "module_plan": "Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks."
    },
    {
        "id": "BOOT-03",
        "area": "First run",
        "title": "Let user choose model storage folder",
        "evidence_groups": [
            [
                "model"
            ],
            [
                "storage",
                "model_dir",
                "models_dir",
                "directory picker",
                "folder picker",
                "path"
            ]
        ],
        "acceptance_check": "Choose a non-default model directory and verify downloads and subsequent launches use it.",
        "module_plan": "Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space."
    },
    {
        "id": "BOOT-04",
        "area": "First run",
        "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
        "evidence_groups": [
            [
                "cpu"
            ],
            [
                "ram",
                "memory"
            ],
            [
                "gpu"
            ],
            [
                "disk",
                "free_space",
                "storage"
            ],
            [
                "recommend",
                "diagnostic",
                "hardware"
            ]
        ],
        "acceptance_check": "Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.",
        "module_plan": "Create a deterministic diagnostics module using OS/hardware probes and a documented hardware-to-model rules table; show the rationale and allow override."
    },
    {
        "id": "BOOT-05",
        "area": "First run",
        "title": "Do not require a tiny 0.2B onboarding model; setup must be deterministic",
        "evidence_groups": [
            [
                "0.2b",
                "0.2 b",
                "200m"
            ],
            [
                "diagnostic",
                "setup",
                "hardware"
            ]
        ],
        "acceptance_check": "Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.",
        "module_plan": "Keep onboarding logic in deterministic code (hardware checks, provider checks, fixed wizard states); make any small model optional, never a prerequisite."
    },
    {
        "id": "BOOT-06",
        "area": "First run",
        "title": "Gate chat on configured provider and explain setup when none exists",
        "evidence_groups": [
            [
                "provider",
                "ollama",
                "model"
            ],
            [
                "chat"
            ],
            [
                "setup",
                "not configured",
                "unavailable",
                "configure"
            ]
        ],
        "acceptance_check": "Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.",
        "module_plan": "Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check."
    },
    {
        "id": "CHAT-01",
        "area": "Chat",
        "title": "Provide a basic chat interface for questions and tasks",
        "evidence_groups": [
            [
                "chat",
                "conversation"
            ],
            [
                "message",
                "prompt",
                "send"
            ]
        ],
        "acceptance_check": "Send a question, receive a response, and verify empty/error/loading states and conversation continuity.",
        "module_plan": "Implement a chat UI backed by a conversation service with streaming/loading/error states and accessible controls."
    },
    {
        "id": "CHAT-02",
        "area": "Chat",
        "title": "Route requests through configured local model and approved tools",
        "evidence_groups": [
            [
                "provider",
                "ollama",
                "local model"
            ],
            [
                "tool",
                "tool_call",
                "approved tool"
            ],
            [
                "route",
                "dispatch",
                "invoke"
            ]
        ],
        "acceptance_check": "Trace one model request and one tool request; confirm only configured providers and enabled tools are reachable.",
        "module_plan": "Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default."
    },
    {
        "id": "CHAT-03",
        "area": "Chat",
        "title": "Minimize first-run configuration and reach a useful answer quickly",
        "evidence_groups": [
            [
                "onboarding",
                "first run",
                "setup wizard"
            ],
            [
                "default",
                "quick start",
                "one-click",
                "first answer"
            ]
        ],
        "acceptance_check": "Time a clean install through the first useful answer and record required user actions; remove nonessential setup steps.",
        "module_plan": "Provide sensible local-first defaults, a short guided setup, and defer optional integrations until needed."
    },
    {
        "id": "DOC-01",
        "area": "Documents/RAG",
        "title": "Select or transfer a document-library folder",
        "evidence_groups": [
            [
                "document",
                "library"
            ],
            [
                "folder",
                "directory",
                "import",
                "select"
            ]
        ],
        "acceptance_check": "Select/import a library folder, restart the app, and confirm its configured path persists.",
        "module_plan": "Add a document-library settings screen with folder selection/import, validation, and persisted path."
    },
    {
        "id": "DOC-02",
        "area": "Documents/RAG",
        "title": "Background indexing detects changes and re-indexes only changed/new files",
        "evidence_groups": [
            [
                "index",
                "indexing"
            ],
            [
                "background",
                "worker",
                "queue",
                "watcher"
            ],
            [
                "hash",
                "mtime",
                "modified",
                "change detection",
                "incremental"
            ]
        ],
        "acceptance_check": "Index a folder, add/edit/delete files, and verify only affected documents update; test interruption/resume.",
        "module_plan": "Implement a background job queue plus file watcher or scan manifest (content hash/mtime/size); track file IDs, versions, and deletions."
    },
    {
        "id": "DOC-03",
        "area": "Documents/RAG",
        "title": "Answer questions using document retrieval (RAG)",
        "evidence_groups": [
            [
                "retriev",
                "vector",
                "embedding",
                "similarity search"
            ],
            [
                "document",
                "chunk"
            ],
            [
                "llm",
                "model",
                "generate"
            ]
        ],
        "acceptance_check": "Ask questions answerable only from indexed documents; verify retrieved chunks are actually passed to generation.",
        "module_plan": "Add parser → chunker → embedding/index → retriever → grounded answer pipeline; keep retrieval and generation interfaces replaceable."
    },
    {
        "id": "DOC-04",
        "area": "Documents/RAG",
        "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
        "evidence_groups": [
            [
                "pdf"
            ],
            [
                "docx",
                "word"
            ],
            [
                "xlsx",
                "excel"
            ],
            [
                "csv"
            ],
            [
                "markdown",
                "\\.md",
                "text/plain",
                "\\.txt"
            ]
        ],
        "acceptance_check": "For each listed format, import a fixture and verify readable text/tables are extracted or a clear unsupported-file error is shown.",
        "module_plan": "Create format-specific parsers (PDF, DOCX, XLSX, CSV, TXT/Markdown) behind a common ingestion interface; report parser failures per file."
    },
    {
        "id": "DOC-05",
        "area": "Documents/RAG",
        "title": "Retrieve specific passages/sections",
        "evidence_groups": [
            [
                "retriev",
                "search"
            ],
            [
                "passage",
                "section",
                "chunk",
                "page"
            ]
        ],
        "acceptance_check": "Ask for a named section or quoted passage and verify the returned text and location match the source.",
        "module_plan": "Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters."
    },
    {
        "id": "DOC-06",
        "area": "Documents/RAG",
        "title": "Cite precise page/sheet/section and link/open the source",
        "evidence_groups": [
            [
                "citation",
                "cite",
                "source reference"
            ],
            [
                "page",
                "sheet",
                "section",
                "heading"
            ],
            [
                "open",
                "deep link",
                "file link"
            ]
        ],
        "acceptance_check": "Check citations against known PDF pages, spreadsheet sheets, and Markdown headings; click/open each cited source.",
        "module_plan": "Preserve source URI and location metadata through retrieval; render clickable citations and implement open-file actions where the OS permits."
    },
    {
        "id": "DOC-07",
        "area": "Documents/RAG",
        "title": "Pause, rescan, inspect status, and remove indexed documents",
        "evidence_groups": [
            [
                "index",
                "indexing"
            ],
            [
                "pause",
                "rescan",
                "reindex",
                "status",
                "progress"
            ],
            [
                "remove",
                "delete",
                "unindex"
            ]
        ],
        "acceptance_check": "Exercise pause/resume, rescan, status/progress, and document deletion; ensure deleted content is removed from the index.",
        "module_plan": "Expose idempotent index-job controls and document lifecycle APIs; remove embeddings and metadata transactionally."
    },
    {
        "id": "MKT-01",
        "area": "India markets",
        "title": "Provide an India-focused workspace with requested market features",
        "evidence_groups": [
            [
                "nifty"
            ],
            [
                "sensex"
            ],
            [
                "fii",
                "dii"
            ],
            [
                "watchlist"
            ],
            [
                "portfolio"
            ],
            [
                "sector"
            ],
            [
                "market news",
                "news"
            ],
            [
                "alert"
            ]
        ],
        "acceptance_check": "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.",
        "module_plan": "Add a market workspace with separate index/sector/flow/watchlist/portfolio/news/research/alert components; define data contracts and mark simulated data conspicuously."
    },
    {
        "id": "MKT-02",
        "area": "India markets",
        "title": "Refresh on configurable schedule during market hours",
        "evidence_groups": [
            [
                "schedule",
                "interval",
                "refresh"
            ],
            [
                "market hours",
                "trading hours",
                "timezone",
                "Asia/Kolkata"
            ]
        ],
        "acceptance_check": "Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.",
        "module_plan": "Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh."
    },
    {
        "id": "MKT-03",
        "area": "India markets",
        "title": "Use reliable sources; never fabricate/infer live prices",
        "evidence_groups": [
            [
                "market data",
                "price feed",
                "quote"
            ],
            [
                "source",
                "provider",
                "nse",
                "vendor"
            ],
            [
                "timestamp",
                "delayed",
                "stale",
                "live"
            ]
        ],
        "acceptance_check": "Disconnect/expire provider credentials and verify no synthetic price is shown as live; validate timestamps and source attribution.",
        "module_plan": "Use only an official NSE interface where available or an NSE-authorised vendor; store source, timestamp, delay, and status with every quote; fail closed on missing data."
    },
    {
        "id": "MKT-04",
        "area": "India markets",
        "title": "Configure/test market-data source and refresh settings in app",
        "evidence_groups": [
            [
                "market data",
                "nse",
                "vendor"
            ],
            [
                "credential",
                "api key",
                "token"
            ],
            [
                "connectivity",
                "test connection",
                "health check"
            ],
            [
                "refresh",
                "interval"
            ]
        ],
        "acceptance_check": "Configure a provider, test valid/invalid credentials, save refresh settings, and verify secrets are not displayed again.",
        "module_plan": "Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls."
    },
    {
        "id": "MKT-05",
        "area": "India markets",
        "title": "Online market/news/research needs internet; local AI/docs work offline",
        "evidence_groups": [
            [
                "offline",
                "internet"
            ],
            [
                "market",
                "news",
                "web research"
            ],
            [
                "local",
                "document",
                "rag"
            ]
        ],
        "acceptance_check": "Disable network and confirm local chat/document retrieval still work while online market/news features report unavailable/stale.",
        "module_plan": "Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators."
    },
    {
        "id": "NET-01",
        "area": "Internet/web",
        "title": "Settings can enable/disable internet or web access",
        "evidence_groups": [
            [
                "settings"
            ],
            [
                "internet",
                "web access",
                "network access"
            ],
            [
                "enable",
                "disable",
                "toggle"
            ]
        ],
        "acceptance_check": "Disable web access and verify all web-capable routes/tools are blocked; re-enable and confirm user choice persists.",
        "module_plan": "Add a global web-access policy setting enforced by the request/tool layer, not merely hidden in the UI."
    },
    {
        "id": "NET-02",
        "area": "Internet/web",
        "title": "Configure permitted online sources and test connectivity",
        "evidence_groups": [
            [
                "allowlist",
                "permitted sources",
                "allowed domains",
                "data sources"
            ],
            [
                "connectivity",
                "test connection",
                "health check"
            ]
        ],
        "acceptance_check": "Allow one domain and block another; test connectivity and confirm policy applies to every web tool.",
        "module_plan": "Implement source allowlists and provider health checks in a shared network policy service."
    },
    {
        "id": "NET-03",
        "area": "Internet/web",
        "title": "Online use is optional; local features remain available offline",
        "evidence_groups": [
            [
                "offline",
                "network unavailable"
            ],
            [
                "local",
                "offline mode"
            ],
            [
                "document",
                "chat",
                "rag"
            ]
        ],
        "acceptance_check": "Run core local workflows without network access and verify no hidden network dependency blocks them.",
        "module_plan": "Keep local inference, files, and indexes independent of online services; add offline integration tests."
    },
    {
        "id": "CLOUD-01",
        "area": "Cloud AI",
        "title": "Configure cloud provider API key and model",
        "evidence_groups": [
            [
                "cloud",
                "api key",
                "secret"
            ],
            [
                "model",
                "provider"
            ],
            [
                "settings",
                "configure"
            ]
        ],
        "acceptance_check": "Configure a supported provider/model, verify a test call, restart, and confirm the key is protected and not echoed.",
        "module_plan": "Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI."
    },
    {
        "id": "CLOUD-02",
        "area": "Cloud AI",
        "title": "Support approximate cloud/local usage preference and manual model selection",
        "evidence_groups": [
            [
                "cloud"
            ],
            [
                "local"
            ],
            [
                "percentage",
                "ratio",
                "25%",
                "weight",
                "preference"
            ],
            [
                "manual",
                "override",
                "model selection"
            ]
        ],
        "acceptance_check": "Set a cloud/local preference, observe routing across representative tasks, then manually override and verify the override wins.",
        "module_plan": "Implement an explicit routing policy with configurable target share and user override; document that percentages are targets, not guarantees."
    },
    {
        "id": "CLOUD-03",
        "area": "Cloud AI",
        "title": "Show usage/cost limits and provider used per request",
        "evidence_groups": [
            [
                "usage",
                "token"
            ],
            [
                "cost",
                "budget",
                "limit"
            ],
            [
                "provider",
                "model"
            ],
            [
                "request",
                "history",
                "log"
            ]
        ],
        "acceptance_check": "Exceed a configured budget and verify routing is blocked/falls back per policy; inspect provider/model on each request.",
        "module_plan": "Add usage metering, price tables, budget enforcement before calls, and per-request provider/model/token/cost metadata."
    },
    {
        "id": "CLOUD-04",
        "area": "Cloud AI",
        "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
        "evidence_groups": [
            [
                "approval",
                "consent",
                "confirm"
            ],
            [
                "cloud",
                "external provider"
            ],
            [
                "payload",
                "data sent",
                "privacy"
            ]
        ],
        "acceptance_check": "Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.",
        "module_plan": "Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny."
    },
    {
        "id": "CLOUD-05",
        "area": "Cloud AI",
        "title": "Keep local processing as default for ordinary work",
        "evidence_groups": [
            [
                "default"
            ],
            [
                "local",
                "ollama"
            ],
            [
                "cloud",
                "remote"
            ]
        ],
        "acceptance_check": "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approval.",
        "module_plan": "Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths."
    },
    {
        "id": "ROUTE-01",
        "area": "Unified routing",
        "title": "One workspace uses local/cloud models with automatic policy routing and manual override",
        "evidence_groups": [
            [
                "local"
            ],
            [
                "cloud"
            ],
            [
                "router",
                "routing",
                "dispatch"
            ],
            [
                "policy",
                "task needs",
                "availability"
            ],
            [
                "override",
                "manual"
            ]
        ],
        "acceptance_check": "Test local/cloud provider availability, task categories, policy changes, and manual override; inspect chosen model before dispatch.",
        "module_plan": "Build a provider-neutral model router that evaluates task, availability, privacy, budget, and user override; return a visible route decision."
    },
    {
        "id": "ROUTE-02",
        "area": "Unified routing",
        "title": "Router enforces privacy rules and cloud budget/usage limits",
        "evidence_groups": [
            [
                "privacy"
            ],
            [
                "budget",
                "usage limit",
                "cost limit"
            ],
            [
                "router",
                "routing",
                "policy"
            ]
        ],
        "acceptance_check": "Use a private task and exhausted budget; ensure cloud is not called and a useful local/unavailable response is given.",
        "module_plan": "Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation."
    },
    {
        "id": "MEM-01",
        "area": "Memory/history",
        "title": "Retain useful user/project/portfolio preferences and decisions across sessions",
        "evidence_groups": [
            [
                "memory"
            ],
            [
                "preference",
                "project context",
                "portfolio context",
                "decision"
            ],
            [
                "persist",
                "database",
                "storage"
            ]
        ],
        "acceptance_check": "Save a preference and project decision, restart, and verify only intended information is available in context.",
        "module_plan": "Implement scoped, persistent memory with provenance and retention rules; keep sensitive financial data opt-in."
    },
    {
        "id": "MEM-02",
        "area": "Memory/history",
        "title": "Inspect, correct, and delete remembered information",
        "evidence_groups": [
            [
                "memory"
            ],
            [
                "inspect",
                "view",
                "list"
            ],
            [
                "edit",
                "correct",
                "update"
            ],
            [
                "delete",
                "forget",
                "remove"
            ]
        ],
        "acceptance_check": "View a memory, edit it, delete it, restart, and verify deleted data is not retrieved or present in backups per policy.",
        "module_plan": "Add a memory-management UI/API with per-item edit/delete and deletion propagation to derived indexes/caches."
    },
    {
        "id": "MEM-03",
        "area": "Memory/history",
        "title": "Conversation history is accessible and searchable",
        "evidence_groups": [
            [
                "conversation",
                "chat history"
            ],
            [
                "search"
            ],
            [
                "history",
                "persist",
                "database"
            ]
        ],
        "acceptance_check": "Restart, search a distinctive phrase, open the matching conversation, and verify access controls.",
        "module_plan": "Persist conversation metadata/messages and provide full-text search, pagination, and retention/export controls."
    },
    {
        "id": "TOOL-01",
        "area": "Tools/actions",
        "title": "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions",
        "evidence_groups": [
            [
                "web search",
                "search tool"
            ],
            [
                "calculator",
                "calculation"
            ],
            [
                "file analysis",
                "file tool"
            ],
            [
                "document retrieval",
                "retriever"
            ],
            [
                "reminder",
                "schedule reminder"
            ],
            [
                "computer action",
                "computer use"
            ]
        ],
        "acceptance_check": "Exercise each promised tool; verify unavailable tools are clearly reported and all actions pass through a permission gate.",
        "module_plan": "Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests."
    },
    {
        "id": "TOOL-02",
        "area": "Tools/actions",
        "title": "Preview risky/modifying actions before execution",
        "evidence_groups": [
            [
                "preview",
                "plan",
                "intent"
            ],
            [
                "file",
                "write",
                "modify"
            ],
            [
                "risk",
                "approval",
                "confirm"
            ]
        ],
        "acceptance_check": "Request a file modification; inspect exact proposed changes and verify no write occurs before confirmation.",
        "module_plan": "Add a dry-run/preview stage for side effects; show target, diff, and risk before an execution token is granted."
    },
    {
        "id": "TOOL-03",
        "area": "Tools/actions",
        "title": "Require explicit approval for writes and elevated-risk actions",
        "evidence_groups": [
            [
                "approval",
                "consent",
                "confirm"
            ],
            [
                "write",
                "delete",
                "send",
                "execute"
            ],
            [
                "risk",
                "permission"
            ]
        ],
        "acceptance_check": "Attempt writes/deletes and high-risk actions without approval; ensure deny-by-default and test revoked approvals.",
        "module_plan": "Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI."
    },
    {
        "id": "TOOL-04",
        "area": "Tools/actions",
        "title": "Audit tool calls, approvals, outcomes, and errors",
        "evidence_groups": [
            [
                "audit",
                "audit log"
            ],
            [
                "tool call",
                "tool_call",
                "tool invocation"
            ],
            [
                "approval"
            ],
            [
                "outcome",
                "error",
                "result"
            ]
        ],
        "acceptance_check": "Review logs after success, denial, failure, and cancellation; confirm timestamps and secrets/prompt-sensitive data are redacted.",
        "module_plan": "Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy."
    },
    {
        "id": "TOOL-05",
        "area": "Tools/actions",
        "title": "No unrestricted shell/arbitrary command execution",
        "evidence_groups": [
            [
                "shell",
                "subprocess",
                "command execution"
            ],
            [
                "allowlist",
                "sandbox",
                "restricted",
                "disabled",
                "approval"
            ]
        ],
        "acceptance_check": "Search for shell execution paths and test policy bypasses; ensure arbitrary commands are denied or tightly sandboxed/allowlisted.",
        "module_plan": "Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit."
    },
    {
        "id": "PRINC-01",
        "area": "Core principles",
        "title": "Local-first defaults; cloud and internet optional/controlled",
        "evidence_groups": [
            [
                "local"
            ],
            [
                "default"
            ],
            [
                "cloud",
                "internet"
            ],
            [
                "optional",
                "opt-in",
                "consent"
            ]
        ],
        "acceptance_check": "Run disconnected with cloud keys configured; verify ordinary workflows stay local and online features remain opt-in.",
        "module_plan": "Centralize local-first defaults and enforce opt-in for each outbound provider/tool."
    },
    {
        "id": "PRINC-02",
        "area": "Core principles",
        "title": "Transparent provider selection and capability-unavailable status",
        "evidence_groups": [
            [
                "provider",
                "model"
            ],
            [
                "status",
                "unavailable",
                "not configured"
            ],
            [
                "display",
                "ui",
                "response"
            ]
        ],
        "acceptance_check": "Inspect normal, fallback, and failure states; verify provider/model and reason are visible to the user.",
        "module_plan": "Return route/provider metadata and structured capability states to the UI; never silently switch providers."
    },
    {
        "id": "PRINC-03",
        "area": "Core principles",
        "title": "User-selected storage for models and document libraries",
        "evidence_groups": [
            [
                "storage",
                "directory",
                "folder",
                "path"
            ],
            [
                "model"
            ],
            [
                "document",
                "library"
            ]
        ],
        "acceptance_check": "Configure separate model and library paths; restart and confirm both remain in effect.",
        "module_plan": "Persist separate validated model and library paths; show disk usage, permissions, and migration behavior."
    },
    {
        "id": "PRINC-04",
        "area": "Core principles",
        "title": "Grounded answers distinguish live, delayed, and estimated data",
        "evidence_groups": [
            [
                "citation",
                "source"
            ],
            [
                "live",
                "delayed",
                "estimate",
                "estimated"
            ],
            [
                "timestamp",
                "as of"
            ]
        ],
        "acceptance_check": "Test live, delayed, cached, and missing data; ensure timestamps/status labels and estimates are explicit.",
        "module_plan": "Attach provenance, timestamp, delay status, and estimation flag to data; render those fields beside answers and charts."
    },
    {
        "id": "PRINC-05",
        "area": "Core principles",
        "title": "Clear setup, diagnostics, progress, errors, and recovery",
        "evidence_groups": [
            [
                "setup",
                "onboarding"
            ],
            [
                "diagnostic",
                "health check"
            ],
            [
                "progress"
            ],
            [
                "error"
            ],
            [
                "retry",
                "recovery",
                "resume"
            ]
        ],
        "acceptance_check": "Cause setup/download/index/provider errors and verify actionable messages, progress, retry, cancellation, and recovery.",
        "module_plan": "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."
    },
    {
        "id": "ADD-01",
        "area": "Additional capabilities",
        "title": "Coding workspace: write, debug, review, and test code",
        "evidence_groups": [
            [
                "code editor",
                "coding workspace",
                "code workspace"
            ],
            [
                "debug"
            ],
            [
                "review"
            ],
            [
                "test",
                "run tests"
            ]
        ],
        "acceptance_check": "Create/edit a sample project, run tests safely, inspect diffs, and verify risky changes require approval.",
        "module_plan": "Add an isolated coding workspace with project file access controls, diff preview, test runner sandbox, and optional git integration."
    },
    {
        "id": "ADD-02",
        "area": "Additional capabilities",
        "title": "Schedule recurring jobs and workflows",
        "evidence_groups": [
            [
                "schedule",
                "scheduler",
                "cron"
            ],
            [
                "recurring",
                "interval",
                "workflow"
            ]
        ],
        "acceptance_check": "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and execution logs.",
        "module_plan": "Add a scheduler service with explicit timezone, safe task permissions, pause controls, idempotency, and run history."
    },
    {
        "id": "ADD-03",
        "area": "Additional capabilities",
        "title": "Email/calendar read and management; approval for consequential actions",
        "evidence_groups": [
            [
                "email",
                "mail"
            ],
            [
                "calendar",
                "event"
            ],
            [
                "approval",
                "consent",
                "confirm"
            ],
            [
                "send",
                "change event",
                "delete event"
            ]
        ],
        "acceptance_check": "Read permitted data, then attempt sending/changing/deleting without approval and verify the action is blocked.",
        "module_plan": "Add least-privilege email/calendar connectors; separate read/write scopes and require per-action approval for sends and event changes."
    },
    {
        "id": "ADD-04",
        "area": "Additional capabilities",
        "title": "Image/scanned-document/diagram analysis and OCR",
        "evidence_groups": [
            [
                "image",
                "diagram",
                "vision"
            ],
            [
                "ocr",
                "optical character recognition",
                "tesseract"
            ],
            [
                "scan",
                "scanned document"
            ]
        ],
        "acceptance_check": "Test a photo, scanned PDF, and diagram; compare extracted text and ensure OCR failures are surfaced.",
        "module_plan": "Add image/PDF page extraction plus OCR/vision adapters; preserve page/image coordinates and keep OCR text linked to its source."
    },
    {
        "id": "ADD-05",
        "area": "Additional capabilities",
        "title": "Personal finance workspace for expenses, investments, bonds, taxes, retirement",
        "evidence_groups": [
            [
                "finance",
                "personal finance"
            ],
            [
                "expense"
            ],
            [
                "investment"
            ],
            [
                "bond"
            ],
            [
                "tax"
            ],
            [
                "retirement"
            ]
        ],
        "acceptance_check": "Verify each listed area, data import/export, calculations, and explicit disclaimers; test that financial actions are not silently executed.",
        "module_plan": "Add a finance module with separate ledgers/planning tools and audited formulas; keep user data local/private by default and distinguish estimates from advice."
    },
    {
        "id": "ADD-06",
        "area": "Additional capabilities",
        "title": "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks",
        "evidence_groups": [
            [
                "backup"
            ],
            [
                "restore",
                "recovery"
            ],
            [
                "settings"
            ],
            [
                "memory"
            ],
            [
                "conversation",
                "history"
            ],
            [
                "index",
                "vector"
            ],
            [
                "integrity",
                "checksum",
                "hash"
            ]
        ],
        "acceptance_check": "Back up all listed data, corrupt a copy, verify integrity failure is detected, and restore into a clean profile.",
        "module_plan": "Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test."
    },
    {
        "id": "ADD-07",
        "area": "Additional capabilities",
        "title": "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory",
        "evidence_groups": [
            [
                "security",
                "permissions"
            ],
            [
                "api key",
                "secret",
                "credential"
            ],
            [
                "audit"
            ],
            [
                "privacy"
            ],
            [
                "redact",
                "prompt",
                "log",
                "memory"
            ]
        ],
        "acceptance_check": "Inspect UI permissions and logs; use a canary secret to verify it never appears in prompts, logs, memory, or error reports.",
        "module_plan": "Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests."
    },
    {
        "id": "ADD-08",
        "area": "Additional capabilities",
        "title": "Desktop notifications for market events, scheduled tasks, pending approvals",
        "evidence_groups": [
            [
                "notification",
                "desktop alert"
            ],
            [
                "market"
            ],
            [
                "scheduled task",
                "job"
            ],
            [
                "approval",
                "pending approval"
            ]
        ],
        "acceptance_check": "Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.",
        "module_plan": "Add a notification adapter and user controls; do not include sensitive content in OS notifications by default."
    },
    {
        "id": "ADD-09",
        "area": "Additional capabilities",
        "title": "Secure opt-in multi-device access; no public exposure of local backend",
        "evidence_groups": [
            [
                "multi-device",
                "remote access",
                "phone"
            ],
            [
                "authentication",
                "auth"
            ],
            [
                "opt-in",
                "enable"
            ],
            [
                "tls",
                "secure network",
                "tailscale",
                "vpn"
            ],
            [
                "localhost",
                "public internet",
                "bind"
            ]
        ],
        "acceptance_check": "Verify remote access is off by default, authenticated/encrypted when enabled, and backend is not bound publicly without explicit secure configuration.",
        "module_plan": "Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration."
    },
    {
        "id": "ADD-10",
        "area": "Additional capabilities",
        "title": "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls",
        "evidence_groups": [
            [
                "plugin",
                "extension"
            ],
            [
                "permission"
            ],
            [
                "input",
                "schema"
            ],
            [
                "output"
            ],
            [
                "risk"
            ],
            [
                "enable",
                "disable"
            ]
        ],
        "acceptance_check": "Install a test plugin, inspect declared permissions/risk, deny a permission, disable/uninstall, and verify it cannot retain access.",
        "module_plan": "Define a versioned plugin manifest and capability sandbox; require explicit enablement and validate input/output schemas and risk levels."
    },
    {
        "id": "ADD-11",
        "area": "Additional capabilities",
        "title": "Export reports to PDF, Excel, Word, and Markdown",
        "evidence_groups": [
            [
                "report",
                "export"
            ],
            [
                "pdf"
            ],
            [
                "excel",
                "xlsx"
            ],
            [
                "word",
                "docx"
            ],
            [
                "markdown",
                "\\.md"
            ]
        ],
        "acceptance_check": "Export a representative report in each format and check content, citations, formatting, and error handling.",
        "module_plan": "Add format-specific exporters behind one report model; test round-trip readability and source citations."
    },
    {
        "id": "ADD-12",
        "area": "Additional capabilities",
        "title": "Voice input and spoken responses with enable/disable controls",
        "evidence_groups": [
            [
                "speech input",
                "voice input",
                "speech-to-text",
                "transcription"
            ],
            [
                "spoken response",
                "text-to-speech",
                "tts"
            ],
            [
                "voice"
            ],
            [
                "enable",
                "disable",
                "settings"
            ]
        ],
        "acceptance_check": "Test microphone permission, transcription, spoken reply, mute/disable, and offline/privacy behavior.",
        "module_plan": "Add opt-in speech-to-text and text-to-speech adapters, device permission handling, and a global voice toggle."
    }
]

# --------------------------------------------------------------------------
# V3 engine
# --------------------------------------------------------------------------

NEED_SECTIONS = {
    "BOOT": "1", "CHAT": "2", "DOC": "3", "MKT": "4", "NET": "5", "CLOUD": "6",
    "ROUTE": "7", "MEM": "8", "TOOL": "9", "PRINC": "10", "ADD": "11",
}
# Section-11 sub-heading keyword -> requirement ID (used for traceability).
ADDENDUM_MAP = {
    "coding": "ADD-01", "automation": "ADD-02", "email": "ADD-03",
    "image": "ADD-04", "finance": "ADD-05", "backup": "ADD-06",
    "security": "ADD-07", "notification": "ADD-08", "multi-device": "ADD-09",
    "plugin": "ADD-10", "report": "ADD-11", "voice": "ADD-12",
}

SOURCE_SUFFIXES = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".java", ".kt", ".go", ".rs", ".cs", ".cpp", ".c", ".h", ".hpp",
    ".swift", ".rb", ".php", ".vue", ".svelte", ".html", ".css",
    ".scss", ".sql", ".toml", ".yaml", ".yml", ".json", ".ini",
    ".cfg", ".xml", ".sh", ".ps1", ".bat", ".cmd",
}
HASH_COMMENT_SUFFIXES = {".py", ".pyi", ".sh", ".ps1", ".yaml", ".yml", ".toml",
                         ".ini", ".cfg", ".rb"}
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build",
    ".venv", "venv", "__pycache__", ".next", "coverage", "site-packages",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "target",
}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
              "composer.lock", "cargo.lock", "pipfile.lock"}
TEST_DIR_NAMES = {"tests", "test", "testing", "qa"}
MAX_FILE_BYTES = 3_000_000
MAX_EVIDENCE_PER_REQUIREMENT = 12

# Words so common that matching them alone proves little.
GENERIC_TERMS = {
    "model", "path", "chat", "test", "review", "event", "input", "output", "log",
    "default", "local", "cloud", "settings", "status", "request", "history",
    "search", "provider", "tool", "file", "write", "error", "result", "message",
    "send", "select", "index", "show", "list", "view", "edit", "update", "remove",
    "delete", "enable", "disable", "memory", "source", "ui", "display", "response",
    "document", "folder", "directory", "storage", "plan", "risk", "prompt", "job",
    "market", "image", "report", "export", "word", "excel", "scan", "open", "live",
    "limit", "usage", "token", "cost", "hardware", "setup", "progress", "retry",
    "conversation", "optional", "refresh", "interval", "schedule", "workflow",
    "permission", "permissions", "security", "approval", "confirm", "consent",
    "page", "section", "chunk", "passage", "recovery", "resume", "debug",
    "preference", "decision", "persist", "database", "cpu", "ram", "gpu", "disk",
}

SEV_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def source_files(root: Path, include_tests: bool = False):
    """Yield implementation files while avoiding generated/dependency folders."""
    self_path = Path(__file__).resolve()
    for path in root.rglob("*"):
        try:
            if not path.is_file() or path.is_symlink():
                continue
            if path.resolve() == self_path:
                continue
            rel = path.relative_to(root)
            if any(part.lower() in SKIP_DIRS for part in rel.parts):
                continue
            if not include_tests and any(part.lower() in TEST_DIR_NAMES for part in rel.parts):
                continue
            name = path.name.lower()
            if name in SKIP_FILES or name.endswith(".min.js") or name.endswith(".min.css"):
                continue
            if path.suffix.lower() not in SOURCE_SUFFIXES and name not in {"dockerfile", "makefile"}:
                continue
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            yield path
        except (OSError, ValueError):
            continue


def normalize_term(term: str) -> str:
    return term.strip().lower()


def term_pattern(term: str) -> re.Pattern:
    """Match a phrase despite spaces, underscores or hyphens."""
    term = normalize_term(term)
    if not term:
        return re.compile(r"(?!x)x")
    if term.startswith(r"\."):
        return re.compile(re.escape(term[1:]), re.IGNORECASE)
    pieces = [re.escape(p) for p in re.split(r"[\s_-]+", term) if p]
    return re.compile(r"(?<![A-Za-z0-9])" + r"[\s_-]*".join(pieces) +
                      r"(?![A-Za-z0-9])", re.IGNORECASE)


def is_comment_line(line: str, suffix: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if s.startswith(("//", "/*", "*/", "<!--")) or (s.startswith("*") and not s.startswith("**")):
        return True
    if suffix in HASH_COMMENT_SUFFIXES and s.startswith("#"):
        return True
    return False


def load_sources(root: Path, include_tests: bool = False):
    records = []
    for path in source_files(root, include_tests=include_tests):
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError):
            continue
        lines = content.splitlines()
        suffix = path.suffix.lower()
        rel = path.relative_to(root).as_posix()
        records.append({
            "path": path,
            "relative": rel,
            "unit": rel.rsplit("/", 1)[0] if "/" in rel else ".",
            "text": content,
            "lines": lines,
            "comment": [is_comment_line(x, suffix) for x in lines],
        })
    return records


class TermIndex:
    """Caches per-term matches: {file: [(line_no, excerpt), ...]}.
    Comment lines are ignored; a match in the file path counts as line 0."""

    def __init__(self, sources):
        self.sources = sources
        self.cache: dict[str, dict[str, list[tuple[int, str]]]] = {}

    def lookup(self, term: str):
        if term in self.cache:
            return self.cache[term]
        pat = term_pattern(term)
        per_file = {}
        for src in self.sources:
            hits = []
            if pat.search(src["relative"]):
                hits.append((0, "[path] " + src["relative"]))
            if pat.search(src["text"]):
                for n, line in enumerate(src["lines"], 1):
                    if src["comment"][n - 1]:
                        continue
                    if pat.search(line):
                        hits.append((n, line.strip()[:240]))
                        if len(hits) >= 5:
                            break
            if hits:
                per_file[src["relative"]] = hits
        self.cache[term] = per_file
        return per_file


def unit_of(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else "."


def audit_requirements(sources, index: TermIndex | None = None):
    index = index or TermIndex(sources)
    findings = []
    for req in REQUIREMENTS:
        total = len(req["evidence_groups"])
        groups_found, specific_flags, missing = [], [], []
        group_units: list[set] = []
        group_files: list[set] = []
        evidence = []
        for group in req["evidence_groups"]:
            hit_terms = [(t, index.lookup(t)) for t in group]
            hit_terms = [(t, h) for t, h in hit_terms if h]
            if not hit_terms:
                groups_found.append(False)
                specific_flags.append(False)
                missing.append(group)
                group_units.append(set())
                group_files.append(set())
                continue
            groups_found.append(True)
            specific = [(t, h) for t, h in hit_terms if normalize_term(t) not in GENERIC_TERMS]
            specific_flags.append(bool(specific))
            term, hits = (specific or hit_terms)[0]
            files = set()
            for _, h in hit_terms:
                files.update(h.keys())
            group_files.append(files)
            group_units.append({unit_of(f) for f in files})
            shown = 0
            for fname, entries in hits.items():
                for line_no, excerpt in entries[:1]:
                    evidence.append({"file": fname, "line": line_no, "term": term, "excerpt": excerpt})
                    shown += 1
                if shown >= 3:
                    break

        found_count = sum(groups_found)
        specific_count = sum(specific_flags)
        needed = 1 if total == 1 else max(2, (total + 1) // 2)
        unit_counts: dict[str, int] = {}
        for units in group_units:
            for u in units:
                unit_counts[u] = unit_counts.get(u, 0) + 1
        best_unit = max(unit_counts.values()) if unit_counts else 0
        distinct_files = len(set().union(*group_files)) if group_files else 0

        if found_count == total:
            if best_unit >= needed and (specific_count >= 1 or distinct_files >= 3):
                status = "EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED"
            else:
                status = "WEAK EVIDENCE — generic terms or scattered across modules"
        elif found_count:
            status = "PARTIAL EVIDENCE — MODULE GAP POSSIBLE"
        else:
            status = "NO IMPLEMENTATION EVIDENCE FOUND"

        findings.append({
            **req,
            "need_section": NEED_SECTIONS.get(req["id"].split("-")[0], "?"),
            "status": status,
            "evidence_groups_found": found_count,
            "evidence_groups_total": total,
            "specific_groups": specific_count,
            "best_module_cooccurrence": f"{best_unit}/{total}",
            "missing_evidence_groups": missing,
            "evidence_locations": evidence[:MAX_EVIDENCE_PER_REQUIREMENT],
            "static_risks": [],
            "tests": {"passed": 0, "failed": 0, "skipped": 0, "names_failed": [], "referenced_in": []},
            "functional_status": "NOT TESTED",
        })
    return findings


# ---------------------------- static risk rules ----------------------------

RISK_RULES = [
    {
        "id": "SHELL-01", "severity": "HIGH", "reqs": ["TOOL-05", "TOOL-03"],
        "title": "Possible arbitrary command/code execution path",
        "pattern": r"shell\s*=\s*True|\bos\.system\s*\(|\bos\.popen\s*\(|(?<![\w.])eval\s*\(|(?<![\w.])exec\s*\(|child_process|Runtime\.getRuntime\(\)\.exec",
        "fix": "Remove, or wrap behind an allowlisted executable/argument schema with approval and audit.",
    },
    {
        "id": "SECRET-01", "severity": "HIGH", "reqs": ["ADD-07", "CLOUD-01", "MKT-04"],
        "title": "Hard-coded credential-like value",
        "pattern": r"\bsk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|(?i:api[_-]?key|secret|token|password)\s*[:=]\s*[\"'][A-Za-z0-9_\-./+=]{16,}[\"']",
        "exclude": r"(?i)your|xxx|example|placeholder|changeme|<|\$\{|os\.environ|getenv",
        "fix": "Move to OS-backed secret storage (Windows Credential Manager/keyring); rotate the exposed value.",
    },
    {
        "id": "BIND-01", "severity": "HIGH", "reqs": ["ADD-09"],
        "title": "Server bound beyond loopback",
        "pattern": r"0\.0\.0\.0|host\s*[:=]\s*[\"']::[\"']",
        "fix": "Bind 127.0.0.1 by default; widen only via explicit opt-in with authentication and TLS/VPN.",
    },
    {
        "id": "TLS-01", "severity": "HIGH", "reqs": ["ADD-07", "ADD-09", "MKT-03"],
        "title": "TLS certificate verification disabled",
        "pattern": r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|CERT_NONE|check_hostname\s*=\s*False",
        "fix": "Keep verification on; pin or install the proper CA instead.",
    },
    {
        "id": "LOGSECRET-01", "severity": "MEDIUM", "reqs": ["ADD-07", "TOOL-04", "CLOUD-01"],
        "title": "Credential-like name passed to a logging/print call",
        "pattern": r"(?i)(print|logger\.\w+|logging\.\w+|console\.(log|error|warn)|\blog\.\w+)\s*\(.*(api[_-]?key|secret|token|password|authorization)",
        "exclude": r"(?i)redact|mask|\*\*\*|len\(",
        "fix": "Route through a central redaction filter; never log raw secrets.",
    },
    {
        "id": "PLAINSECRET-01", "severity": "MEDIUM", "reqs": ["ADD-07", "CLOUD-01", "MKT-04"],
        "title": "API key possibly stored in plaintext",
        "pattern": r"(?i)(localStorage|sessionStorage)\.setItem\([^)]*(api|key|token|secret)|(json\.dump|write_text|\.write)\s*\(.*(api[_-]?key|secret)",
        "file_lacks": r"(?i)keyring|keychain|dpapi|credential\s*manager|safeStorage|CryptProtect|Fernet",
        "fix": "Store secrets in the OS keystore or an encrypted store; show only masked values in the UI.",
    },
    {
        "id": "CLOUDOUT-01", "severity": "MEDIUM", "reqs": ["CLOUD-04", "CLOUD-05", "ROUTE-02"],
        "title": "Cloud AI endpoint referenced in a module with no consent/approval logic",
        "pattern": r"api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com|api\.groq\.com|openrouter\.ai|api\.mistral\.ai|api\.together\.xyz|api\.cohere",
        "file_lacks": r"(?i)approv|consent|confirm|opt[-_ ]?in",
        "fix": "Call cloud providers only through the router after a consent gate showing the exact payload.",
    },
    {
        "id": "PRICEFAB-01", "severity": "HIGH", "reqs": ["MKT-03", "PRINC-04"],
        "title": "Random generator in a module that handles prices/quotes",
        "pattern": r"random\.(uniform|randint|random|gauss|choice|normalvariate)|Math\.random\s*\(",
        "file_has": r"(?i)(?<![A-Za-z0-9])(price|ltp|nifty|sensex|quote)(?![A-Za-z0-9])",
        "fix": "No synthetic prices as live data. Fail closed on missing data; label any demo data conspicuously.",
    },
]


def scan_risks(sources):
    results = {}
    for rule in RISK_RULES:
        pat = re.compile(rule["pattern"])
        excl = re.compile(rule["exclude"]) if rule.get("exclude") else None
        has = re.compile(rule["file_has"]) if rule.get("file_has") else None
        lacks = re.compile(rule["file_lacks"]) if rule.get("file_lacks") else None
        hits = []
        for src in sources:
            if has and not has.search(src["text"]):
                continue
            if lacks and lacks.search(src["text"]):
                continue
            if not pat.search(src["text"]):
                continue
            for n, line in enumerate(src["lines"], 1):
                if src["comment"][n - 1]:
                    continue
                if pat.search(line) and not (excl and excl.search(line)):
                    hits.append({"file": src["relative"], "line": n, "excerpt": line.strip()[:200]})
                    if len(hits) >= 10:
                        break
            if len(hits) >= 10:
                break
        if hits:
            results[rule["id"]] = {
                "rule": rule["id"], "severity": rule["severity"], "title": rule["title"],
                "fix": rule["fix"], "reqs": rule["reqs"], "hits": hits,
            }
    return results


def attach_risks(findings, risks):
    by_id = {f["id"]: f for f in findings}
    for risk in risks.values():
        for rid in risk["reqs"]:
            if rid in by_id:
                by_id[rid]["static_risks"].append({
                    "rule": risk["rule"], "severity": risk["severity"],
                    "title": risk["title"], "fix": risk["fix"], "hits": risk["hits"][:3],
                })


# ------------------------------ test mapping ------------------------------

REQ_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])(BOOT|CHAT|DOC|MKT|NET|CLOUD|ROUTE|MEM|TOOL|PRINC|ADD)[-_ ]?(\d{2})(?!\d)",
    re.IGNORECASE,
)


def requirement_ids_in(text: str) -> set[str]:
    return {f"{m.group(1).upper()}-{m.group(2)}" for m in REQ_ID_RE.finditer(text)}


def parse_junit(xml_path: Path):
    """Return [{'name','classname','outcome'}] from a JUnit XML file."""
    cases = []
    root = ET.parse(str(xml_path)).getroot()
    for tc in root.iter("testcase"):
        outcome = "passed"
        if tc.find("failure") is not None or tc.find("error") is not None:
            outcome = "failed"
        elif tc.find("skipped") is not None:
            outcome = "skipped"
        cases.append({
            "name": tc.get("name", ""), "classname": tc.get("classname", ""),
            "outcome": outcome,
        })
    return cases


def apply_test_results(findings, cases):
    by_id = {f["id"]: f for f in findings}
    for case in cases:
        for rid in requirement_ids_in(case["classname"] + " " + case["name"]):
            f = by_id.get(rid)
            if not f:
                continue
            t = f["tests"]
            if case["outcome"] == "passed":
                t["passed"] += 1
            elif case["outcome"] == "failed":
                t["failed"] += 1
                t["names_failed"].append(case["name"])
            else:
                t["skipped"] += 1
    for f in findings:
        t = f["tests"]
        if t["failed"]:
            f["functional_status"] = "FAIL"
        elif t["passed"]:
            f["functional_status"] = "PASS"
        else:
            f["functional_status"] = "NOT TESTED"


def scan_test_references(root: Path):
    """Which test files mention which requirement IDs (static, no execution)."""
    refs: dict[str, list[str]] = {}
    for path in root.rglob("*"):
        try:
            if not path.is_file() or path.is_symlink() or path.suffix.lower() not in {".py", ".js", ".ts", ".tsx", ".jsx"}:
                continue
            rel = path.relative_to(root)
            if any(p.lower() in SKIP_DIRS for p in rel.parts):
                continue
            n = path.name.lower()
            is_test = (any(p.lower() in TEST_DIR_NAMES for p in rel.parts) or n.startswith("test_")
                       or n.endswith(("_test.py", ".test.js", ".test.ts", ".spec.ts", ".spec.js")))
            if not is_test or path.stat().st_size > MAX_FILE_BYTES:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            continue
        for rid in requirement_ids_in(text):
            refs.setdefault(rid, []).append(rel.as_posix())
    return refs


def discover_test_command(root: Path):
    """Prefer pytest when project configuration or tests indicate it is used."""
    if (root / "pytest.ini").exists() or (root / "pyproject.toml").exists() or \
       (root / "tests").is_dir() or (root / "test").is_dir():
        return [sys.executable, "-m", "pytest", "-q"]
    if (root / "package.json").exists() and shutil.which("npm"):
        return ["npm", "test", "--", "--runInBand"]
    return None


def run_project_tests(root: Path, command_text: str | None):
    command = shlex.split(command_text, posix=(os.name != "nt")) if command_text else discover_test_command(root)
    if not command:
        return {"status": "NOT RUN", "command": None, "return_code": None,
                "output": "No test command could be detected. Supply --test-command.", "junit": None}
    junit_path = None
    if any("pytest" in c for c in command) and not any(c.startswith("--junitxml") for c in command):
        fd, tmp = tempfile.mkstemp(suffix=".xml", prefix="agentsys_junit_")
        os.close(fd)
        junit_path = Path(tmp)
        command = command + [f"--junitxml={junit_path}"]
    try:
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True,
                                   timeout=1800, check=False, shell=False)
        output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
        return {"status": "PASS" if completed.returncode == 0 else "FAIL", "command": command,
                "return_code": completed.returncode, "output": output[-12000:],
                "junit": str(junit_path) if junit_path and junit_path.exists() and junit_path.stat().st_size > 0 else None}
    except subprocess.TimeoutExpired as exc:
        return {"status": "TIMEOUT", "command": command, "return_code": None, "output": str(exc), "junit": None}
    except OSError as exc:
        return {"status": "ERROR", "command": command, "return_code": None, "output": str(exc), "junit": None}


# ------------------------------ verdict + gaps ------------------------------

def compute_verdicts(findings):
    for f in findings:
        strong = f["status"].startswith("EVIDENCE FOUND")
        weak = f["status"].startswith("WEAK")
        partial = f["status"].startswith("PARTIAL")
        high_risk = any(r["severity"] == "HIGH" for r in f["static_risks"])
        if f["functional_status"] == "FAIL":
            v, prio = "FAIL — acceptance test failing", 0
        elif high_risk:
            v, prio = "RISK — high-severity static finding", 1
        elif f["status"].startswith("NO IMPLEMENTATION"):
            v, prio = "GAP — module not found; incorporate", 2
        elif partial:
            v, prio = "GAP? — partial evidence; module likely incomplete", 3
        elif weak:
            v, prio = "UNCERTAIN — weak evidence; confirm module exists", 4
        elif f["functional_status"] == "PASS":
            v, prio = ("PASS (tested) — review medium risks" if f["static_risks"] else "PASS (tested)"), 7
        elif f["static_risks"]:
            v, prio = "REVIEW — medium static finding", 5
        elif strong:
            v, prio = "UNVERIFIED — implementation seems present; test needed", 6
        else:
            v, prio = "UNVERIFIED", 6
        f["verdict"] = v
        f["priority"] = prio


def summarize(findings):
    st = lambda p: sum(x["status"].startswith(p) for x in findings)
    return {
        "requirements_total": len(findings),
        "evidence_found_unverified": st("EVIDENCE FOUND"),
        "weak_evidence": st("WEAK"),
        "partial_evidence": st("PARTIAL"),
        "no_evidence": st("NO IMPLEMENTATION"),
        "functional_pass": sum(x["functional_status"] == "PASS" for x in findings),
        "functional_fail": sum(x["functional_status"] == "FAIL" for x in findings),
        "functional_not_tested": sum(x["functional_status"] == "NOT TESTED" for x in findings),
        "static_risk_requirements": sum(bool(x["static_risks"]) for x in findings),
        "verdict_pass": sum(x["verdict"].startswith("PASS") for x in findings),
    }


def overall_result(findings):
    s = summarize(findings)
    clean = all(x["verdict"] == "PASS (tested)" for x in findings)
    if clean:
        return "CERTIFIED for this run — every requirement has passing mapped tests and no static risks"
    return (f"NOT CERTIFIED — {s['requirements_total'] - s['verdict_pass']} of "
            f"{s['requirements_total']} requirements lack passing acceptance tests or carry gaps/risks")


# ------------------------------ traceability ------------------------------

def parse_needs(text: str):
    sections, addendum = {}, []
    parts = re.split(r"(?m)^##\s+", text)
    for part in parts[1:]:
        head, _, body = part.partition("\n")
        m = re.match(r"(\d+)\.\s*(.*)", head.strip())
        if not m:
            continue
        num, title = m.group(1), m.group(2).strip()
        bullets = len(re.findall(r"(?m)^\s*-\s+\S", body))
        sections[num] = {"title": title, "bullets": bullets}
        if num == "11":
            addendum = [h.strip() for h in re.findall(r"(?m)^###\s+(.+)$", body)]
    return {"sections": sections, "addendum_headings": addendum}


def check_traceability(needs: dict):
    issues, covered = [], []
    mapped_sections = {}
    for r in REQUIREMENTS:
        mapped_sections.setdefault(NEED_SECTIONS[r["id"].split("-")[0]], []).append(r["id"])
    for num, info in sorted(needs["sections"].items(), key=lambda kv: int(kv[0])):
        ids = mapped_sections.get(num, [])
        covered.append({"section": num, "title": info["title"], "need_bullets": info["bullets"],
                        "requirements": len(ids)})
        if not ids:
            issues.append(f"Need section {num} ('{info['title']}') has NO requirement in the catalogue.")
    for h in needs["addendum_headings"]:
        key = next((k for k in ADDENDUM_MAP if k in h.lower()), None)
        if key is None:
            issues.append(f"Section-11 capability '{h}' is not mapped to any ADD-xx requirement; add one.")
    unknown = sorted(set(mapped_sections) - set(needs["sections"]))
    for num in unknown:
        issues.append(f"Catalogue references Need section {num}, which was not found in the needs file.")
    return {"sections": covered, "issues": issues,
            "addendum_headings": needs["addendum_headings"]}


# ------------------------------ environment probes ------------------------------

def probe_ollama(base_url: str, timeout: float = 4.0):
    """Read-only probe of Ollama /api/version and /api/tags."""
    base_url = base_url.rstrip("/")
    result = {"url": base_url, "reachable": False, "version": None, "models": [], "error": None}
    try:
        def get_json(endpoint):
            request = urllib.request.Request(base_url + endpoint, headers={"Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8", errors="replace"))

        version_data = get_json("/api/version")
        tag_data = get_json("/api/tags")
        result["version"] = version_data.get("version")
        result["models"] = [m.get("name", "<unnamed>") for m in tag_data.get("models", [])]
        result["reachable"] = True
        if not result["models"]:
            result["error"] = "Ollama is running, but no local models are listed."
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        result["error"] = str(exc)
    return result


def _run_quiet(args, timeout=6):
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False, shell=False)
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def hardware_probe(path: str = "."):
    """Reference measurements to compare with AgentSys's own diagnostics (BOOT-04)."""
    info = {"os": platform.platform(), "machine": platform.machine(),
            "cpu_name": platform.processor() or None, "cpu_logical_cores": os.cpu_count(),
            "ram_gb": None, "disk_free_gb": None, "gpu": None}
    try:
        info["disk_free_gb"] = round(shutil.disk_usage(path).free / 1e9, 1)
    except OSError:
        pass
    try:
        if sys.platform.startswith("win"):
            import ctypes

            class MEMSTAT(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMSTAT()
            m.dwLength = ctypes.sizeof(MEMSTAT)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            info["ram_gb"] = round(m.ullTotalPhys / 2**30, 1)
        elif sys.platform == "darwin":
            v = _run_quiet(["sysctl", "-n", "hw.memsize"])
            info["ram_gb"] = round(int(v) / 2**30, 1) if v.isdigit() else None
        else:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemTotal"):
                    info["ram_gb"] = round(int(line.split()[1]) / 2**20, 1)
                    break
    except (OSError, ValueError, AttributeError):
        pass
    gpu = _run_quiet(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"])
    if not gpu and sys.platform.startswith("win"):
        gpu = _run_quiet(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_VideoController).Name -join '; '"])
    if not gpu and sys.platform.startswith("linux"):
        gpu = "; ".join(l for l in _run_quiet(["lspci"]).splitlines() if "VGA" in l or "3D" in l)
    info["gpu"] = gpu or None
    return info


# ------------------------------ test stubs ------------------------------

def render_test_stubs() -> str:
    out = [
        '"""AgentSys acceptance-test skeleton generated by agentsys_compliance_v3.py.',
        "",
        "One test per requirement. Each test name contains its requirement ID, which is how the",
        "auditor maps pytest results to requirements. Replace pytest.skip(...) with a real check.",
        "Set AGENTSYS_ROOT to the repository root. Skipped tests count as NOT TESTED, never PASS.",
        '"""',
        "import os",
        "import pytest",
        "",
        'ROOT = os.environ.get("AGENTSYS_ROOT", ".")',
        "",
    ]
    for r in REQUIREMENTS:
        slug = re.sub(r"[^a-z0-9]+", "_", r["title"].lower()).strip("_")[:45]
        out += [
            "",
            f"def test_{r['id'].replace('-', '_')}_{slug}():",
            f'    """{r["id"]}: {r["title"]}',
            "",
            f"    Acceptance: {r['acceptance_check']}",
            '    """',
            f"    pytest.skip({('TODO: implement. Module plan: ' + r['module_plan'])!r})",
        ]
    return "\n".join(out) + "\n"


# ------------------------------ report ------------------------------

def build_report(root: Path, args):
    sources = load_sources(root, include_tests=args.include_test_sources)
    findings = audit_requirements(sources)
    attach_risks(findings, risks := scan_risks(sources))

    refs = scan_test_references(root)
    for f in findings:
        f["tests"]["referenced_in"] = refs.get(f["id"], [])

    test_run = run_project_tests(root, args.test_command) if args.run_tests else None
    cases, junit_note = [], None
    junit_file = args.junit
    if not junit_file and test_run and test_run.get("junit"):
        junit_file = Path(test_run["junit"])
    if junit_file:
        try:
            cases = parse_junit(Path(junit_file))
            junit_note = f"{len(cases)} test cases read from {junit_file}"
        except (OSError, ET.ParseError) as exc:
            junit_note = f"Could not read JUnit XML: {exc}"
    if test_run and not junit_file and any("pytest" in c for c in (test_run.get("command") or [])):
        junit_note = "pytest produced no JUnit results (is pytest installed? see test-suite output); functional status stays NOT TESTED."
    apply_test_results(findings, cases)
    compute_verdicts(findings)

    needs_file = args.needs
    if not needs_file:
        for cand in (root / "Need1_AgentSys.md", Path(__file__).resolve().parent / "Need1_AgentSys.md",
                     Path.cwd() / "Need1_AgentSys.md"):
            if cand.exists():
                needs_file = cand
                break
    trace = None
    if needs_file and Path(needs_file).exists():
        trace = check_traceability(parse_needs(Path(needs_file).read_text(encoding="utf-8", errors="replace")))
        trace["needs_file"] = str(needs_file)

    gaps = sorted((f for f in findings if f["priority"] <= 5),
                  key=lambda f: (f["priority"], f["id"]))
    return {
        "tool": "AgentSys Requirements Compliance Auditor",
        "tool_version": VERSION,
        "project_root": str(root.resolve()),
        "generated_at_utc": now_utc(),
        "source_files_scanned": len(sources),
        "requirements": summarize(findings),
        "overall_result": overall_result(findings),
        "traceability": trace,
        "ollama_runtime_probe": probe_ollama(args.ollama_url) if args.ollama_probe else None,
        "hardware_reference": hardware_probe(str(root)) if args.hardware_probe else None,
        "project_test_run": test_run,
        "test_mapping_note": junit_note,
        "static_risks": list(risks.values()),
        "gap_action_list": [{"id": f["id"], "title": f["title"], "verdict": f["verdict"],
                             "module_plan": f["module_plan"], "acceptance_check": f["acceptance_check"]}
                            for f in gaps],
        "findings": findings,
        "limitations": [
            "Keyword/source evidence is indicative only; a missing keyword may be a false negative (different naming, external service, docstring-only features).",
            "A requirement is PASS only when mapped tests (names containing its ID) pass; tests that are weak or unrelated can still produce a PASS, so review the tests too.",
            "Static risk rules are heuristics: expect false positives and misses. HIGH items need human review.",
            "Security, privacy, consent and market-data licensing need code review and adversarial tests.",
            "--run-tests executes code from the target repository. Run it only against a repository you trust.",
            "Ollama and hardware probes are read-only reference checks; they do not benchmark model quality or judge AgentSys's behaviour.",
        ],
    }


def markdown_report(report):
    s = report["requirements"]
    L = [
        "# AgentSys Requirements Compliance Audit", "",
        f"- **Auditor:** {report['tool_version']}",
        f"- **Project:** `{report['project_root']}`",
        f"- **Generated (UTC):** {report['generated_at_utc']}",
        f"- **Implementation files scanned:** {report['source_files_scanned']}",
        f"- **Requirements assessed:** {s['requirements_total']}", "",
        "## Executive result", "",
        f"**Overall:** {report['overall_result']}", "",
        f"- Strong evidence (still unverified unless tested): **{s['evidence_found_unverified']}**",
        f"- Weak evidence: **{s['weak_evidence']}**",
        f"- Partial evidence: **{s['partial_evidence']}**",
        f"- No implementation evidence: **{s['no_evidence']}**",
        f"- Functional PASS / FAIL / NOT TESTED: **{s['functional_pass']} / {s['functional_fail']} / {s['functional_not_tested']}**",
        f"- Requirements carrying static risk flags: **{s['static_risk_requirements']}**", "",
    ]
    if report.get("test_mapping_note"):
        L += [f"- Test mapping: {report['test_mapping_note']}", ""]
    tr = report.get("traceability")
    if tr:
        L += ["## Need-file traceability", "", f"Needs file: `{tr['needs_file']}`", "",
              "| Need section | Title | Need bullets | Requirements |", "|---|---|---|---|"]
        L += [f"| {x['section']} | {x['title']} | {x['need_bullets']} | {x['requirements']} |" for x in tr["sections"]]
        L.append("")
        L += [f"- ⚠ {i}" for i in tr["issues"]] or ["- All need sections and section-11 capabilities map to catalogue requirements."]
        L.append("")
    if report["gap_action_list"]:
        L += ["## Gap action list (modules to incorporate, highest priority first)", ""]
        for g in report["gap_action_list"]:
            L += [f"- **{g['id']}** — {g['title']}  ", f"  *{g['verdict']}*  ", f"  **How:** {g['module_plan']}"]
        L.append("")
    if report["static_risks"]:
        L += ["## Static risk findings", ""]
        for r in sorted(report["static_risks"], key=lambda r: SEV_ORDER[r["severity"]]):
            L += [f"### {r['rule']} [{r['severity']}] — {r['title']}", f"Affects: {', '.join(r['reqs'])}. **Fix:** {r['fix']}", ""]
            L += [f"- `{h['file']}:{h['line']}` — `{h['excerpt']}`" for h in r["hits"]]
            L.append("")
    if report.get("hardware_reference"):
        h = report["hardware_reference"]
        L += ["## Hardware reference (compare with AgentSys diagnostics, BOOT-04)", "",
              f"- OS: {h['os']}", f"- CPU: {h['cpu_name']} ({h['cpu_logical_cores']} logical cores)",
              f"- RAM: {h['ram_gb']} GB", f"- Free disk: {h['disk_free_gb']} GB", f"- GPU: {h['gpu'] or 'none detected'}", ""]
    if report.get("ollama_runtime_probe") is not None:
        p = report["ollama_runtime_probe"]
        L += ["## Ollama runtime probe", "", f"- URL: `{p['url']}`", f"- Reachable: **{p['reachable']}**",
              f"- Version: `{p['version']}`", f"- Models: {', '.join('`' + m + '`' for m in p['models']) or 'none'}"]
        if p["error"]:
            L.append(f"- Diagnostic: {p['error']}")
        L.append("")
    if report.get("project_test_run") is not None:
        t = report["project_test_run"]
        L += ["## Project test-suite execution", "", f"- Status: **{t['status']}**", f"- Command: `{t['command']}`",
              f"- Return code: `{t['return_code']}`", "", "```text", t["output"], "```", ""]
    L += ["## Requirement-by-requirement findings", ""]
    for it in report["findings"]:
        L += [f"### {it['id']} — {it['title']}", "",
              f"- **Verdict:** {it['verdict']}",
              f"- **Need section:** {it['need_section']}  |  **Area:** {it['area']}",
              f"- **Source evidence:** {it['status']}",
              f"- **Evidence groups:** {it['evidence_groups_found']}/{it['evidence_groups_total']} "
              f"(specific: {it['specific_groups']}; best single-module co-occurrence: {it['best_module_cooccurrence']})",
              f"- **Functional status:** {it['functional_status']} "
              f"(passed {it['tests']['passed']}, failed {it['tests']['failed']}, skipped {it['tests']['skipped']})"]
        if it["tests"]["referenced_in"]:
            L.append(f"- **Tests referencing this ID:** {', '.join('`' + x + '`' for x in it['tests']['referenced_in'][:5])}")
        if it["tests"]["names_failed"]:
            L.append(f"- **Failing tests:** {', '.join(it['tests']['names_failed'][:5])}")
        for hit in it["evidence_locations"]:
            L.append(f"  - `{hit['file']}:{hit['line']}` — `{hit['term']}` — {hit['excerpt']}")
        if it["missing_evidence_groups"]:
            L.append(f"- **Missing evidence groups:** `{json.dumps(it['missing_evidence_groups'], ensure_ascii=False)}`")
        for r in it["static_risks"]:
            L.append(f"- **Risk {r['rule']} [{r['severity']}]:** {r['title']} — {r['fix']}")
        L += [f"- **Acceptance test:** {it['acceptance_check']}",
              f"- **Module to incorporate / strengthen:** {it['module_plan']}", ""]
    L += ["## Audit limitations", ""] + [f"- {x}" for x in report["limitations"]] + [""]
    return "\n".join(L)


# ------------------------------ self-test ------------------------------

def self_test():
    assert len(REQUIREMENTS) >= 40
    assert len({r["id"] for r in REQUIREMENTS}) == len(REQUIREMENTS), "Duplicate requirement IDs"
    assert all(r["id"].split("-")[0] in NEED_SECTIONS for r in REQUIREMENTS)
    assert term_pattern("model storage").search("model_storage_dir")
    assert term_pattern("api/tags").search("GET /api/tags")
    assert not term_pattern("gpu").search("group")
    assert requirement_ids_in("test_boot_01_x tests/CLOUD-04") == {"BOOT-01", "CLOUD-04"}
    assert not requirement_ids_in("test_address_01")
    assert is_comment_line("# note", ".py") and not is_comment_line("#id{}", ".css")

    needs = parse_needs("## 1. A\n- x\n- y\n## 11. Additional\n### Coding workspace\n- a\n### Mystery thing\n- b\n")
    tr = check_traceability(needs)
    assert any("Mystery" in i for i in tr["issues"]) and not any("Coding" in i for i in tr["issues"])

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "providers").mkdir()
        (root / "providers" / "ollama.py").write_text(
            "import requests\n# api/tags in comment only\n"
            "def list_models():\n    return requests.get('http://127.0.0.1:11434/api/tags')\n"
            "def pull(model):\n    pass\n", encoding="utf-8")
        (root / "market.py").write_text(
            "import random\ndef nifty_price():\n    return random.uniform(20000, 25000)\n"
            "import subprocess\nsubprocess.run(cmd, shell=True)\nAPI_KEY = 'sk-abcdefghijklmnopqrstuvwx'\n"
            "app.run(host='0.0.0.0')\n", encoding="utf-8")
        srcs = load_sources(root)
        finds = audit_requirements(srcs)
        by = {f["id"]: f for f in finds}
        assert by["BOOT-01"]["status"].startswith("EVIDENCE FOUND"), by["BOOT-01"]["status"]
        assert by["ADD-12"]["status"].startswith("NO IMPLEMENTATION")
        attach_risks(finds, scan_risks(srcs))
        rules = {r["rule"] for f in finds for r in f["static_risks"]}
        assert {"SHELL-01", "SECRET-01", "BIND-01", "PRICEFAB-01"} <= rules, rules
        xml = root / "r.xml"
        xml.write_text('<testsuite><testcase classname="t" name="test_BOOT_01_a"/>'
                       '<testcase classname="t" name="test_BOOT_02_b"><failure/></testcase>'
                       '<testcase classname="t" name="test_NET_01_c"><skipped/></testcase></testsuite>', encoding="utf-8")
        apply_test_results(finds, parse_junit(xml))
        compute_verdicts(finds)
        by = {f["id"]: f for f in finds}
        assert by["BOOT-01"]["functional_status"] == "PASS"
        assert by["BOOT-02"]["functional_status"] == "FAIL" and by["BOOT-02"]["verdict"].startswith("FAIL")
        assert by["NET-01"]["functional_status"] == "NOT TESTED"
        assert by["MKT-03"]["verdict"].startswith("RISK")
    compile(render_test_stubs(), "stubs", "exec")
    print(f"SELF-TEST PASS — {len(REQUIREMENTS)} unique requirements; matching, risk, JUnit mapping, "
          "traceability and stub generation checks passed.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Audit AgentSys against Need1_AgentSys.md requirements.")
    parser.add_argument("project", nargs="?", type=Path, help="AgentSys repository root")
    parser.add_argument("--needs", type=Path, help="Path to Need1_AgentSys.md (auto-detected if omitted)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path, help="Report output path")
    parser.add_argument("--ollama-probe", action="store_true", help="Probe local Ollama API")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--hardware-probe", action="store_true", help="Record CPU/RAM/disk/GPU reference values")
    parser.add_argument("--run-tests", action="store_true", help="Run detected/specified project test suite")
    parser.add_argument("--test-command", help="Explicit test command; parsed into arguments, shell is not used")
    parser.add_argument("--junit", type=Path, help="Existing JUnit XML to map onto requirement IDs")
    parser.add_argument("--emit-test-stubs", type=Path, metavar="DIR",
                        help="Write test_agentsys_acceptance.py skeleton (one test per requirement) and exit")
    parser.add_argument("--include-test-sources", action="store_true",
                        help="Include test files in static evidence scan (off by default)")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless every requirement is PASS (tested)")
    parser.add_argument("--self-test", action="store_true", help="Test the auditor's own logic")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if args.emit_test_stubs:
        args.emit_test_stubs.mkdir(parents=True, exist_ok=True)
        target = args.emit_test_stubs / "test_agentsys_acceptance.py"
        if target.exists():
            parser.error(f"{target} already exists; refusing to overwrite")
        target.write_text(render_test_stubs(), encoding="utf-8")
        print(f"Wrote {len(REQUIREMENTS)} test stubs to {target.resolve()}")
        return 0
    if not args.project:
        parser.error("project path is required unless --self-test or --emit-test-stubs is used")

    root = args.project.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        parser.error(f"project path is not a directory: {root}")

    report = build_report(root, args)
    output = json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else markdown_report(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output.rstrip() + "\n", encoding="utf-8")
        print(f"Report written to: {args.output.resolve()}")
        print(report["overall_result"])
    else:
        print(output)
    if args.strict and not report["overall_result"].startswith("CERTIFIED"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

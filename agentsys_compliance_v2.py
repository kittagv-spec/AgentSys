#!/usr/bin/env python3
"""
AgentSys requirements compliance auditor.

Audits the AgentSys repository against the Need1_AgentSys.md capability set.
It performs source-evidence discovery, optional Ollama runtime checks, and
optional execution of the project's test suite.

IMPORTANT:
- Static evidence is NOT proof of functional compliance.
- A requirement is never marked PASS from keyword matches alone.
- Functional acceptance checks still require human review or dedicated tests.
- The report distinguishes missing evidence from verified failure.

Usage (PowerShell):
    py agentsys_compliance.py "D:\\AgentSys"
    py agentsys_compliance.py "D:\\AgentSys" --ollama-probe
    py agentsys_compliance.py "D:\\AgentSys" --run-tests
    py agentsys_compliance.py "D:\\AgentSys" --test-command "py -m pytest -q"
    py agentsys_compliance.py "D:\\AgentSys" --format json --output audit.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "2.0.0"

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

SOURCE_SUFFIXES = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".java", ".kt", ".go", ".rs", ".cs", ".cpp", ".c", ".h", ".hpp",
    ".swift", ".rb", ".php", ".vue", ".svelte", ".html", ".css",
    ".scss", ".sql", ".toml", ".yaml", ".yml", ".json", ".ini",
    ".cfg", ".xml", ".sh", ".ps1", ".bat", ".cmd",
}
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build",
    ".venv", "venv", "__pycache__", ".next", "coverage", "site-packages",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "target",
}
TEST_DIR_NAMES = {"tests", "test", "testing", "qa"}
MAX_FILE_BYTES = 3_000_000
MAX_EVIDENCE_PER_REQUIREMENT = 12


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def source_files(root: Path, include_tests: bool = False):
    """Yield implementation files while avoiding generated/dependency folders."""
    for path in root.rglob("*"):
        try:
            if not path.is_file() or path.is_symlink():
                continue
            rel = path.relative_to(root)
            if any(part.lower() in SKIP_DIRS for part in rel.parts):
                continue
            if not include_tests and any(part.lower() in TEST_DIR_NAMES for part in rel.parts):
                continue
            if path.suffix.lower() not in SOURCE_SUFFIXES and path.name.lower() not in {
                "dockerfile", "makefile"
            }:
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


def load_sources(root: Path, include_tests: bool = False):
    records = []
    for path in source_files(root, include_tests=include_tests):
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError):
            continue
        records.append({
            "path": path,
            "relative": path.relative_to(root).as_posix(),
            "text": content,
            "lines": content.splitlines(),
        })
    return records


def find_term(term: str, sources: list[dict[str, Any]]):
    pattern = term_pattern(term)
    matches = []
    for src in sources:
        for line_no, line in enumerate(src["lines"], 1):
            if pattern.search(line):
                matches.append({
                    "file": src["relative"],
                    "line": line_no,
                    "term": term,
                    "excerpt": line.strip()[:240],
                })
                if len(matches) >= MAX_EVIDENCE_PER_REQUIREMENT:
                    return matches
    return matches


def audit_requirements(sources: list[dict[str, Any]]):
    findings = []
    for req in REQUIREMENTS:
        groups_found = []
        evidence = []
        missing_groups = []
        for group in req["evidence_groups"]:
            group_matches = []
            matched_term = None
            for term in group:
                hits = find_term(term, sources)
                if hits:
                    matched_term = term
                    group_matches = hits
                    break
            groups_found.append(matched_term is not None)
            if matched_term is None:
                missing_groups.append(group)
            else:
                evidence.extend(group_matches[:3])

        if all(groups_found):
            status = "EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED"
        elif any(groups_found):
            status = "PARTIAL EVIDENCE — MODULE GAP POSSIBLE"
        else:
            status = "NO IMPLEMENTATION EVIDENCE FOUND"

        findings.append({
            **req,
            "status": status,
            "evidence_groups_found": sum(groups_found),
            "evidence_groups_total": len(groups_found),
            "missing_evidence_groups": missing_groups,
            "evidence_locations": evidence[:MAX_EVIDENCE_PER_REQUIREMENT],
            "functional_status": "NOT TESTED",
            "acceptance_check": req["acceptance_check"],
            "module_plan": req["module_plan"],
        })
    return findings


def probe_ollama(base_url: str, timeout: float = 4.0):
    """Read-only probe of Ollama /api/version and /api/tags."""
    base_url = base_url.rstrip("/")
    result = {
        "url": base_url, "reachable": False, "version": None,
        "models": [], "error": None,
    }
    try:
        def get_json(endpoint):
            request = urllib.request.Request(
                base_url + endpoint,
                headers={"Accept": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8", errors="replace"))

        version_data = get_json("/api/version")
        tag_data = get_json("/api/tags")
        result["version"] = version_data.get("version")
        result["models"] = [
            model.get("name", "<unnamed>")
            for model in tag_data.get("models", [])
        ]
        result["reachable"] = True
        if not result["models"]:
            result["error"] = "Ollama is running, but no local models are listed."
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        result["error"] = str(exc)
    return result


def discover_test_command(root: Path):
    """Prefer pytest when project configuration or tests indicate it is used."""
    if (root / "pytest.ini").exists() or (root / "pyproject.toml").exists() or \
       (root / "tests").is_dir() or (root / "test").is_dir():
        if shutil.which("pytest") or sys.executable:
            return [sys.executable, "-m", "pytest", "-q"]
    if (root / "package.json").exists() and shutil.which("npm"):
        return ["npm", "test", "--", "--runInBand"]
    return None


def run_project_tests(root: Path, command_text: str | None):
    command = shlex.split(command_text, posix=(os.name != "nt")) if command_text else discover_test_command(root)
    if not command:
        return {
            "status": "NOT RUN",
            "command": None,
            "return_code": None,
            "output": "No test command could be detected. Supply --test-command.",
        }
    try:
        completed = subprocess.run(
            command, cwd=root, capture_output=True, text=True,
            timeout=1800, check=False,
            shell=False,
        )
        output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
        return {
            "status": "PASS" if completed.returncode == 0 else "FAIL",
            "command": command,
            "return_code": completed.returncode,
            "output": output[-12000:],
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "TIMEOUT", "command": command, "return_code": None,
            "output": str(exc),
        }
    except OSError as exc:
        return {
            "status": "ERROR", "command": command, "return_code": None,
            "output": str(exc),
        }


def summarize(findings):
    evidence = sum(x["status"].startswith("EVIDENCE_FOUND") for x in findings)
    partial = sum(x["status"].startswith("PARTIAL") for x in findings)
    missing = sum(x["status"].startswith("NO IMPLEMENTATION") for x in findings)
    return {
        "requirements_total": len(findings),
        "evidence_found_unverified": evidence,
        "partial_evidence": partial,
        "no_evidence": missing,
        "functional_pass": sum(x["functional_status"] == "PASS" for x in findings),
        "functional_fail": sum(x["functional_status"] == "FAIL" for x in findings),
        "functional_not_tested": sum(x["functional_status"] == "NOT TESTED" for x in findings),
    }


def build_report(root: Path, args):
    sources = load_sources(root, include_tests=args.include_test_sources)
    findings = audit_requirements(sources)
    report = {
        "tool": "AgentSys Requirements Compliance Auditor",
        "tool_version": VERSION,
        "project_root": str(root.resolve()),
        "generated_at_utc": now_utc(),
        "source_files_scanned": len(sources),
        "requirements": summarize(findings),
        "overall_result": "NOT CERTIFIED — functional acceptance tests are required",
        "ollama_runtime_probe": probe_ollama(args.ollama_url) if args.ollama_probe else None,
        "project_test_run": run_project_tests(root, args.test_command) if args.run_tests else None,
        "findings": findings,
        "limitations": [
            "Keyword/source evidence is indicative only; it is not proof of implementation or runtime behavior.",
            "A missing keyword may be a false negative if a feature is implemented under a different name or in an external service.",
            "Functional status remains NOT TESTED unless a dedicated acceptance test is run and its result is recorded.",
            "Security, privacy, consent, market-data licensing and authorization require code review and adversarial tests.",
            "The optional project test command runs code from the target repository. Run it only against a repository you trust.",
            "Ollama probing is read-only and checks API reachability/model listing only; it does not benchmark model quality.",
        ],
    }
    return report


def markdown_report(report):
    s = report["requirements"]
    lines = [
        "# AgentSys Requirements Compliance Audit",
        "",
        f"- **Auditor:** {report['tool_version']}",
        f"- **Project:** `{report['project_root']}`",
        f"- **Generated (UTC):** {report['generated_at_utc']}",
        f"- **Implementation files scanned:** {report['source_files_scanned']}",
        f"- **Requirements assessed:** {s['requirements_total']}",
        "",
        "## Executive result",
        "",
        f"- Evidence found (unverified): **{s['evidence_found_unverified']}**",
        f"- Partial evidence: **{s['partial_evidence']}**",
        f"- No implementation evidence: **{s['no_evidence']}**",
        f"- Functional tests passed: **{s['functional_pass']}**",
        f"- Functional tests failed: **{s['functional_fail']}**",
        f"- Functional tests not run: **{s['functional_not_tested']}**",
        "",
        f"**Overall:** {report['overall_result']}",
        "",
        "> IMPORTANT: This audit does not certify compliance from keywords. Each requirement needs its acceptance test.",
        "",
    ]
    if report.get("ollama_runtime_probe") is not None:
        p = report["ollama_runtime_probe"]
        lines += [
            "## Ollama runtime probe", "",
            f"- URL: `{p['url']}`",
            f"- Reachable: **{p['reachable']}**",
            f"- Version: `{p['version']}`",
            f"- Models: {', '.join('`'+m+'`' for m in p['models']) or 'none'}",
        ]
        if p["error"]:
            lines.append(f"- Diagnostic: {p['error']}")
        lines.append("")
    if report.get("project_test_run") is not None:
        t = report["project_test_run"]
        lines += [
            "## Project test-suite execution", "",
            f"- Status: **{t['status']}**",
            f"- Command: `{t['command']}`",
            f"- Return code: `{t['return_code']}`",
            "",
            "```text", t["output"], "```", "",
        ]
    lines += ["## Requirement-by-requirement findings", ""]
    for item in report["findings"]:
        lines += [
            f"### {item['id']} — {item['title']}", "",
            f"- **Area:** {item['area']}",
            f"- **Source evidence:** {item['status']}",
            f"- **Evidence groups:** {item['evidence_groups_found']}/{item['evidence_groups_total']}",
            f"- **Functional status:** {item['functional_status']}",
        ]
        if item["evidence_locations"]:
            lines.append("- **Evidence locations:**")
            for hit in item["evidence_locations"]:
                lines.append(
                    f"  - `{hit['file']}:{hit['line']}` — `{hit['term']}` — {hit['excerpt']}"
                )
        if item["missing_evidence_groups"]:
            lines.append(f"- **Missing evidence groups:** `{json.dumps(item['missing_evidence_groups'], ensure_ascii=False)}`")
        lines += [
            f"- **Acceptance test:** {item['acceptance_check']}",
            f"- **Module to incorporate / strengthen:** {item['module_plan']}",
            "",
        ]
    lines += ["## Audit limitations", ""]
    lines += [f"- {x}" for x in report["limitations"]]
    lines.append("")
    return "\n".join(lines)


def self_test():
    """Small internal checks for matching and requirement data integrity."""
    assert len(REQUIREMENTS) >= 40, "Requirement catalogue unexpectedly incomplete"
    assert len({r["id"] for r in REQUIREMENTS}) == len(REQUIREMENTS), "Duplicate requirement IDs"
    assert term_pattern("model storage").search("model_storage_dir")
    assert term_pattern("api/tags").search("GET /api/tags")
    assert not term_pattern("gpu").search("group")
    print(f"SELF-TEST PASS — {len(REQUIREMENTS)} unique requirements; matching checks passed.")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Audit AgentSys against Need1_AgentSys.md requirements."
    )
    parser.add_argument("project", nargs="?", type=Path, help="AgentSys repository root")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path, help="Report output path")
    parser.add_argument("--ollama-probe", action="store_true", help="Probe local Ollama API")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--run-tests", action="store_true", help="Run detected/specified project test suite")
    parser.add_argument("--test-command", help="Explicit test command; parsed into arguments, shell is not used")
    parser.add_argument("--include-test-sources", action="store_true",
                        help="Include test files in static evidence scan (off by default)")
    parser.add_argument("--self-test", action="store_true", help="Test auditor's own matching/catalogue")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if not args.project:
        parser.error("project path is required unless --self-test is used")

    root = args.project.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        parser.error(f"project path is not a directory: {root}")

    report = build_report(root, args)
    output = json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else markdown_report(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output.rstrip() + "\n", encoding="utf-8")
        print(f"Report written to: {args.output.resolve()}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

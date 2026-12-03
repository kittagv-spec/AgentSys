# Need1 Coverage Matrix — Manually Verified

**Date:** 2026-11-16 · Corrects the inflated static audits (v1/v2/v3 reports in this folder).
Method: each requirement checked against actual code and the project's verified test/evidence history — NOT keyword evidence. The static audits' "strong evidence 56/56" is inflated by the auditor scripts' own keyword tables; this matrix is the ground truth.

Legend: ✅ implemented+tested · 🟡 partial (named gaps) · ❌ absent

## Section 1 — First launch (BOOT)
| ID | Status | Notes |
|---|---|---|
| BOOT-01 Detect Ollama + compatible models | ✅ | /api/health + /api/models; offline state verified live |
| BOOT-02 Guide install/configure when missing | 🟡 | First-run wizard explains local-first + Ollama dependency; does NOT orchestrate Ollama install/model download (by design, ADR-002) |
| BOOT-03 User-chosen model storage folder | ❌ | OLLAMA_MODELS not surfaced; ADR-002 treats Ollama as external |
| BOOT-04 Hardware diagnostics + model-size recommendation | 🟡 | /api/diagnostics has free RAM, CPU, loaded models + one-loaded-model rule; no GPU/disk, no model-size recommendation table |
| BOOT-05 No tiny 0.2B onboarding model; deterministic setup | ✅ | Setup is deterministic; no onboarding model |
| BOOT-06 Gate chat on configured provider | ✅ | Offline → user-presentable errors, "Ollama offline" UI |

## Section 2 — Chat (CHAT)
CHAT-01 ✅ (full chat UI, streaming, history) · CHAT-02 ✅ (provider + policy-gated tools, deny-by-default) · CHAT-03 ✅ (first-run wizard, defaults)

## Section 3 — Documents/RAG (DOC)
| ID | Status | Notes |
|---|---|---|
| DOC-01 Library folder select/persist | ✅ | Scope approval + KB source registration |
| DOC-02 Incremental background indexing | ✅ | Scanner hash change-diff; low-priority ingestion with pause |
| DOC-03 RAG answers | ✅ | retrieval.py → chat/agent; tested |
| DOC-04 PDF/Word/Excel/CSV/MD formats | 🟡 | TXT/MD/CSV/TSV/PDF/DOCX extractors; **XLSX/Excel absent** |
| DOC-05 Passage/section retrieval | ✅ | Chunk-level retrieval with heading metadata |
| DOC-06 Precise citations + open source | 🟡 | Path + heading metadata returned; no clickable open-in-file action |
| DOC-07 Pause/rescan/status/remove | ✅ | Ingestion pause + status totals + source removal |

## Section 4 — India markets (MKT): 🟡 **V1 partial (2026-11-16)**
Decisions locked: provider order Yahoo → Bharat → NSE; V1 = indices (NIFTY/SENSEX) + watchlist; refresh any time; live only 09:15–15:15 IST; Yahoo always labelled delayed. Implemented: `app/backend/market.py` + `/api/markets/*` + Settings Markets UI. Bharat/NSE fail closed until keys/official access. Deferred: sectors, FII/DII, portfolio, news/research, price alerts.

## Section 5 — Internet (NET)
NET-01 ✅ (Web switch default OFF, enforced at tool layer) · NET-02 ✅ (allowlist + connectivity test) · NET-03 ✅ (offline runtime verified in Sandbox)

## Section 6 — Cloud AI (CLOUD)
| ID | Status | Notes |
|---|---|---|
| CLOUD-01 Configure provider key/model | ✅ | Credential Manager storage; in-app key entry added 2026-11-16 |
| CLOUD-02 Cloud/local usage preference (~25/75) | 🟡→✅ | Router with configurable cloud target %, manual override wins (added 2026-11-16) |
| CLOUD-03 Usage/cost limits + provider per request | 🟡→✅ | Usage metering per request + monthly budget gate + cost estimates (estimates explicitly labeled) |
| CLOUD-04 Explicit approval + payload preview | ✅ | Existing one-time payload-bound approvals; router defers to them |
| CLOUD-05 Local default for ordinary work | ✅ | Router default = local; cloud only via policy+approval |

## Section 7 — Unified routing (ROUTE)
ROUTE-01 ✅ (router with policy/availability/override; route decision visible) · ROUTE-02 ✅ (privacy: cloud paths still require per-payload approval; budget gate in router)

## Section 8 — Memory (MEM)
MEM-01 ✅ (rolling summary + approved candidates persist) · MEM-02 ✅ (MemoryPanel approve/discard; delete = discard) · MEM-03 ✅ (persisted history; **search across conversations 🟡 — FTS over messages not built**)

## Section 9 — Tools (TOOL)
TOOL-01 ✅ (typed registry: web_search, fetch_page, calculate, echo, file read/list, retrieval, reminders, write) · TOOL-02 ✅ (diff preview + payload preview) · TOOL-03 ✅ (one-time approvals, expiry, rate limits) · TOOL-04 ✅ (audit_events, redaction) · TOOL-05 ✅ (no shell tool; tests assert absence)

## Section 10 — Principles (PRINC)
PRINC-01 ✅ · PRINC-02 ✅ (capability states surfaced) · PRINC-03 🟡 (library paths user-selected; model storage ❌ per BOOT-03) · PRINC-04 ✅ (sources/attribution, delayed-data labeling in market scaffold, cost estimates labeled) · PRINC-05 ✅ (structured errors, wizard, recovery)

## Section 11 — Additional (ADD)
| ID | Status | Notes |
|---|---|---|
| ADD-01 Coding workspace | ❌ | Future phase |
| ADD-02 Recurring jobs | 🟡 | Reminder scheduler (one-shot + due checks); no recurring-job scheduler UI |
| ADD-03 Email/calendar | ❌ | |
| ADD-04 OCR/image analysis | 🟡 | PDF text extraction yes; **OCR for scans/images absent** |
| ADD-05 Personal finance | ❌ | |
| ADD-06 Backup/restore | 🟡 | DB backup/restore + integrity verified; settings/memory/index coverage partial |
| ADD-07 Security centre | 🟡 | Controls exist (token auth, Credential Manager, audit, redaction) but no unified Security Centre UI |
| ADD-08 Notifications | 🟡 | plyer notifications for reminders; no market/approval notification classes |
| ADD-09 Multi-device secure access | ❌ | Backend loopback-only by design; no remote-access feature (threat-model decision required) |
| ADD-10 Plugin system | ❌ | |
| ADD-11 Reports/exports | 🟡 | Conversation export (Markdown); no PDF/XLSX/DOCX report generation |
| ADD-12 Voice | ❌ | |

## Counts
✅ 30 · 🟡 14 · ❌ 12 (of 56)

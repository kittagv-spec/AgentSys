# ADR-011: Resource guard diagnostics

- **Status:** Accepted
- **Source:** Architecture v1.3.2, Phase 0 exit audit §3 (T-09)

## Context

AgentSys runs local Ollama models on a single Windows machine (16 GB RAM typical). Loading multiple models concurrently, or running indexing/OCR without free-memory headroom, can exhaust RAM and destabilize the system. Phase 0 left the resource guard as a *proposed* feature with no implementation (Architecture v1.3.2).

## Decision

Accept the resource guard as a **Phase 1 diagnostic feature**:

1. Expose read-only resource diagnostics through `GET /api/diagnostics` (free RAM in MiB, CPU load %, installed Ollama models, loaded models with resident sizes).
2. Show the diagnostics in the app UI as a banner (always visible; warning styling when a load threshold is hit).
3. Evaluate the load warning against loaded model resident size + 3 GB margin.
4. Keep it read-only and non-interactive in V1: it reports, it does not pause or refuse. Pause/refuse decisions are a Phase 2 addition.

## Consequences

- **Positive:** Users get a clear, data-driven signal when the machine is under memory pressure; the T-09 mitigation is implemented and visible in the UI.
- **Negative:** The diagnostics endpoint adds a lightweight watchdog-style refresh on app startup; no policy enforcement by default.
- **Neutral:** The banner is informational only in V1, keeping the trust boundary intact (ADR-004) while informing the user.

## Validation / follow-up

- Backend `main.py` implements the diagnostics endpoint and refreshes on mount + model change.
- Frontend `App.tsx` renders the diagnostics banner with warning styling when `diagnostics.warning` is non-empty.
- Verify the banner renders live warnings after a model is loaded (load ≥ 2 GB resident).

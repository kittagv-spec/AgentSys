import type {
  AuditEvent,
  ConversationSummary,
  Health,
  MemoryContext,
  Message,
  ModelInfo,
  RunDetail,
  RunRecord,
  RuntimeApproval,
  RuntimeRecipe,
  RuntimeTool,
} from "./types";

/**
 * The UI is independent of the backend: it is served by its own static server
 * (port 8176) and talks to the backend API directly on port 8175. Override with
 * VITE_API_BASE for other deployments.
 */
export const API_BASE: string =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://127.0.0.1:8175";

/** Local API token: passed once in the UI URL by the desktop shell. */
export function getToken(): string {
  try {
    const fromUrl = new URLSearchParams(window.location.search).get("token");
    if (fromUrl) {
      sessionStorage.setItem("agentsys_token", fromUrl);
      return fromUrl;
    }
    return sessionStorage.getItem("agentsys_token") ?? "";
  } catch {
    return "";
  }
}

function apiFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("X-AgentSys-Token", token);
  return fetch(input, { ...init, headers });
}

async function jsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* keep statusText */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: (): Promise<Health> =>
    apiFetch(`${API_BASE}/api/health`).then((r) => jsonOrThrow<Health>(r)),

  models: (): Promise<{ models: ModelInfo[] }> =>
    apiFetch(`${API_BASE}/api/models`).then((r) => jsonOrThrow<{ models: ModelInfo[] }>(r)),

  listConversations: (): Promise<{ conversations: ConversationSummary[] }> =>
    apiFetch(`${API_BASE}/api/conversations`).then((r) =>
      jsonOrThrow<{ conversations: ConversationSummary[] }>(r)),

  createConversation: (model?: string): Promise<ConversationSummary> =>
    apiFetch(`${API_BASE}/api/conversations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model }),
    }).then((r) => jsonOrThrow<ConversationSummary>(r)),

  getConversation: (
    id: string,
  ): Promise<{ conversation: ConversationSummary; messages: Message[] }> =>
    apiFetch(`${API_BASE}/api/conversations/${id}`).then((r) =>
      jsonOrThrow<{ conversation: ConversationSummary; messages: Message[] }>(r)),

  deleteConversation: (id: string): Promise<{ ok: boolean }> =>
    apiFetch(`${API_BASE}/api/conversations/${id}`, { method: "DELETE" }).then((r) =>
      jsonOrThrow<{ ok: boolean }>(r)),
  getMemory: (id: string): Promise<MemoryContext> =>
    apiFetch(`${API_BASE}/api/conversations/${id}/memory`).then((r) => jsonOrThrow<MemoryContext>(r)),

  decideMemory: (id: string, candidateId: string, decision: "approved" | "discarded"): Promise<MemoryContext> =>
    apiFetch(`${API_BASE}/api/conversations/${id}/memory/${candidateId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision }),
    }).then((r) => jsonOrThrow<MemoryContext>(r)),

  renameConversation: (id: string, title: string): Promise<ConversationSummary> =>
    apiFetch(`${API_BASE}/api/conversations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    }).then((r) => jsonOrThrow<ConversationSummary>(r)),

  truncateConversationFrom: (id: string, messageId: string): Promise<{ ok: boolean }> =>
    apiFetch(`${API_BASE}/api/conversations/${id}/truncate-from`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message_id: messageId }),
    }).then((r) => jsonOrThrow<{ ok: boolean }>(r)),

  getScope: (): Promise<{ roots: string[]; write_mode?: "off" | "approve" | "auto" }> =>
    apiFetch(`${API_BASE}/api/scope`).then((r) => jsonOrThrow<{ roots: string[]; write_mode?: "off" | "approve" | "auto" }>(r)),

  addScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    apiFetch(`${API_BASE}/api/scope`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[]; write_mode?: "off" | "approve" | "auto" }>(r)),

  setScopeWriteMode: (mode: "off" | "approve" | "auto"): Promise<{ ok: boolean; write_mode: "off" | "approve" | "auto" }> =>
    apiFetch(`${API_BASE}/api/scope/write-mode`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode }),
    }).then((r) => jsonOrThrow<{ ok: boolean; write_mode: "off" | "approve" | "auto" }>(r)),

  removeScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    apiFetch(`${API_BASE}/api/scope`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[]; write_mode?: "off" | "approve" | "auto" }>(r)),

  listIngestSources: (): Promise<{ sources: Array<{
    id: string;
    root: string;
    display_name: string;
    created_at: number;
    updated_at: number;
  }> }> =>
    apiFetch(`${API_BASE}/api/ingest/sources`).then((r) => jsonOrThrow(r)),

  addIngestSource: (path: string): Promise<{ source: {
    id: string;
    root: string;
    display_name: string;
    created_at: number;
    updated_at: number;
  } }> =>
    apiFetch(`${API_BASE}/api/ingest/sources`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow(r)),

  scanIngestSource: (sourceId: string): Promise<{
    scanned: number;
    changed: number;
    removed: number;
    skipped_reparse: number;
    skipped_too_large: number;
    errors: string[];
  }> =>
    apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}/scan`, {
      method: "POST",
    }).then((r) => jsonOrThrow(r)),

  indexIngestSource: (sourceId: string): Promise<{ progress: {
    indexed: number;
    changed: number;
    removed: number;
    failed: number;
    vectors_indexed: number;
    cancelled: boolean;
  } }> =>
    apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}/index`, {
      method: "POST",
    }).then((r) => jsonOrThrow(r)),

  getIngestProgress: (sourceId: string): Promise<{ progress: {
    status: string; phase?: string; current_file?: string; scanned?: number;
    changed?: number; total_files?: number; indexed?: number;
    vectors_indexed?: number; cancelled?: boolean; cancel_requested?: boolean;
  } }> => apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}/progress`)
    .then((r) => jsonOrThrow(r)),

  cancelIngestSource: (sourceId: string): Promise<{ ok: boolean; status: string }> =>
    apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}/cancel`, { method: "POST" })
      .then((r) => jsonOrThrow(r)),

  getIngestStatus: (sourceId: string): Promise<{ stats: {
    documents: number;
    chunks: number;
    bytes: number;
  } }> =>
    apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}/status`).then((r) =>
      jsonOrThrow(r)),

  deleteIngestSource: (sourceId: string): Promise<{ ok: boolean }> =>
    apiFetch(`${API_BASE}/api/ingest/sources/${encodeURIComponent(sourceId)}`, {
      method: "DELETE",
    }).then((r) => jsonOrThrow(r)),

  getWeb: (): Promise<{ enabled: boolean; configured: boolean }> =>
    apiFetch(`${API_BASE}/api/web`).then((r) =>
      jsonOrThrow<{ enabled: boolean; configured: boolean }>(r)),

  cloudStatus: (): Promise<{ configured: boolean; adapter: string }> =>
    apiFetch(`${API_BASE}/api/cloud`).then((r) =>
      jsonOrThrow<{ configured: boolean; adapter: string }>(r)),

  cloudModels: (adapter: "openai" | "anthropic" | "gemini" = "openai"): Promise<{ configured: boolean; adapter: string; models: string[] }> =>
    apiFetch(`${API_BASE}/api/cloud/models?adapter=${encodeURIComponent(adapter)}`).then((r) =>
      jsonOrThrow<{ configured: boolean; adapter: string; models: string[] }>(r)),

  /** Cloud-approval audit history (no prompt or payload is exposed). */
  listCloudApprovals: (limit = 20): Promise<{ approvals: Array<{
    id: string;
    conversation_id: string;
    model: string;
    adapter: string;
    created_at: number;
    expires_at: number;
    used_at: number | null;
    status: "pending" | "used" | "expired";
  }> }> =>
    apiFetch(`${API_BASE}/api/cloud/approvals?limit=${limit}`).then((r) =>
      jsonOrThrow<{ approvals: Array<{
        id: string;
        conversation_id: string;
        model: string;
        adapter: string;
        created_at: number;
        expires_at: number;
        used_at: number | null;
        status: "pending" | "used" | "expired";
      }> }>(r)),

  approveCloud: (approval_id: string, conversation_id: string): Promise<{
    ok: boolean;
    response?: string;
    model?: string;
    message_id?: string;
    error?: string;
  }> =>
    apiFetch(`${API_BASE}/api/cloud/approved`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approval_id, conversation_id }),
    }).then((r) => jsonOrThrow(r)),

  cloudChat: (body: { conversation_id: string; model: string; messages: Array<{ role: string; content: string }>; adapter?: string }): Promise<{ ok: boolean; response?: string; error?: string }> =>
    apiFetch(`${API_BASE}/api/cloud/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => jsonOrThrow<{ ok: boolean; response?: string; error?: string }>(r)),

  /** Model doctor: last live-probe verdict per configured cloud model. */
  modelsHealth: (): Promise<{ health: Record<string, { state: string; detail: string }>; probing: boolean }> =>
    apiFetch(`${API_BASE}/api/models/health`).then((r) =>
      jsonOrThrow<{ health: Record<string, { state: string; detail: string }>; probing: boolean }>(r)),

  runModelDoctor: (): Promise<{ status: string; probed?: number; ok?: number; failed?: number; results?: Record<string, { ok: boolean; error?: string }> }> =>
    apiFetch(`${API_BASE}/api/models/doctor`, { method: "POST" }).then((r) => jsonOrThrow(r)),

  /** Model scout: catalog diff vs pinned models on configured adapters. */
  scoutLast: (): Promise<{ status?: string; scanned_at?: number; providers?: Record<string, { ok: boolean; count: number; error?: string }>; candidates?: Array<{ adapter: string; model: string; key: string; probe?: { ok: boolean | null; error?: string } }> }> =>
    apiFetch(`${API_BASE}/api/models/scout`).then((r) => jsonOrThrow(r)),

  runModelScout: (): Promise<{ status: string; scanned_at?: number; providers?: Record<string, { ok: boolean; count: number; error?: string }>; candidates?: Array<{ adapter: string; model: string; key: string; probe?: { ok: boolean | null; error?: string } }> }> =>
    apiFetch(`${API_BASE}/api/models/scout`, { method: "POST" }).then((r) => jsonOrThrow(r)),

  scoutAdd: (adapter: string, model: string): Promise<{ status: string; adapter: string; model: string }> =>
    apiFetch(`${API_BASE}/api/models/scout/add`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ adapter, model }),
    }).then((r) => jsonOrThrow<{ status: string; adapter: string; model: string }>(r)),

  /** Key facility (Phase 9): presence only, never secrets. */
  listKeys: (): Promise<{ targets: Array<{ adapter: string; credential_target: string; configured: boolean }> }> =>
    apiFetch(`${API_BASE}/api/keys`).then((r) => jsonOrThrow(r)),

  storeKey: (adapter: string, api_key: string): Promise<{ ok: boolean; adapter: string; configured: boolean }> =>
    apiFetch(`${API_BASE}/api/keys`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ adapter, api_key }),
    }).then((r) => jsonOrThrow(r)),

  deleteKey: (adapter: string): Promise<{ ok: boolean; adapter: string; configured: boolean }> =>
    apiFetch(`${API_BASE}/api/keys/${encodeURIComponent(adapter)}`, {
      method: "DELETE",
    }).then((r) => jsonOrThrow(r)),

  /** Unified router (Phase 9): policy + month-to-date metering. */
  routerStatus: (): Promise<{
    policy: { cloud_enabled: boolean; cloud_target_pct: number; monthly_budget_usd: number };
    usage: { requests: number; cloud_requests: number; cost_usd_estimate: number; cost_is_estimate: boolean };
    adapters: Array<{ name: string; configured: boolean }>;
    note: string;
  }> => apiFetch(`${API_BASE}/api/router`).then((r) => jsonOrThrow(r)),

  setRouterPolicy: (policy: { cloud_enabled?: boolean; cloud_target_pct?: number; cloud_monthly_budget_usd?: number }): Promise<unknown> =>
    apiFetch(`${API_BASE}/api/router/policy`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(policy),
    }).then((r) => jsonOrThrow(r)),

  /** India-market workspace (MKT V1: Yahoo → Bharat → NSE; indices + watchlist). */
  marketStatus: (): Promise<{
    configured: boolean;
    source_name: string | null;
    message: string;
    open_items: string[];
    note: string;
    refresh_interval_min: number;
    market_session_open: boolean;
    watchlist: string[];
    provider_order: string[];
    v1_features: string[];
    deferred_features: string[];
  }> => apiFetch(`${API_BASE}/api/markets/status`).then((r) => jsonOrThrow(r)),

  marketConfig: (body: { provider?: string; refresh_interval_min?: number }): Promise<unknown> =>
    apiFetch(`${API_BASE}/api/markets/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => jsonOrThrow(r)),

  marketTest: (): Promise<{ ok: boolean; provider: string; error?: string | null }> =>
    apiFetch(`${API_BASE}/api/markets/test`, { method: "POST" }).then((r) => jsonOrThrow(r)),

  marketIndices: (): Promise<{ data: Array<{
    symbol: string; index?: string; name: string; last: number | null;
    freshness: string; source: string; as_of: string; currency?: string;
  }>; source?: string }> =>
    apiFetch(`${API_BASE}/api/markets/indices`).then((r) => jsonOrThrow(r)),

  marketQuotes: (symbols?: string[]): Promise<{ data: Array<{
    symbol: string; name: string; last: number | null; freshness: string;
    source: string; as_of: string; error?: string;
  }> }> => {
    const q = symbols?.length ? `?symbols=${encodeURIComponent(symbols.join(","))}` : "";
    return apiFetch(`${API_BASE}/api/markets/quotes${q}`).then((r) => jsonOrThrow(r));
  },

  marketWatchlist: (): Promise<{ symbols: string[] }> =>
    apiFetch(`${API_BASE}/api/markets/watchlist`).then((r) => jsonOrThrow(r)),

  marketWatchlistAdd: (symbol: string): Promise<{ symbols: string[] }> =>
    apiFetch(`${API_BASE}/api/markets/watchlist`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    }).then((r) => jsonOrThrow(r)),

  marketWatchlistRemove: (symbol: string): Promise<{ symbols: string[] }> =>
    apiFetch(`${API_BASE}/api/markets/watchlist/${encodeURIComponent(symbol)}`, {
      method: "DELETE",
    }).then((r) => jsonOrThrow(r)),

  /** Reminders (ADR-008). */
  listReminders: (): Promise<{ reminders: Array<{
    id: string;
    title: string;
    due_at: number;
    active: number;
    created_at: number;
    notified_at: number | null;
  }> }> =>
    apiFetch(`${API_BASE}/api/reminders`).then((r) => jsonOrThrow<{ reminders: Array<{
      id: string;
      title: string;
      due_at: number;
      active: number;
      created_at: number;
      notified_at: number | null;
    }> }>(r)),

  createReminder: (body: { title: string; due_at: number }): Promise<{ ok: boolean; reminder?: {
    id: string;
    title: string;
    due_at: number;
    active: number;
    created_at: number;
    notified_at: number | null;
  }; error?: string }> =>
    apiFetch(`${API_BASE}/api/reminders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => jsonOrThrow<{ ok: boolean; reminder?: {
      id: string;
      title: string;
      due_at: number;
      active: number;
      created_at: number;
      notified_at: number | null;
    }; error?: string }>(r)),

  deleteReminder: (id: string): Promise<{ ok: boolean }> =>
    apiFetch(`${API_BASE}/api/reminders/${id}`, { method: "DELETE" }).then((r) =>
      jsonOrThrow<{ ok: boolean }>(r)),

  toggleReminder: (id: string): Promise<{ ok: boolean }> =>
    apiFetch(`${API_BASE}/api/reminders/${id}/toggle`, { method: "POST" }).then((r) =>
      jsonOrThrow<{ ok: boolean }>(r)),

  /** Settings / feature switches (Phase 1 secure skeleton). */
  getSettings: (): Promise<{ settings: Array<{ key: string; value: string; updated_at: number }> }> =>
    apiFetch(`${API_BASE}/api/settings`).then((r) =>
      jsonOrThrow<{ settings: Array<{ key: string; value: string; updated_at: number }> }>(r)),

  setSetting: (key: string, value: string): Promise<{ ok: boolean; key: string; value: string }> =>
    apiFetch(`${API_BASE}/api/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key, value }),
    }).then((r) => jsonOrThrow<{ ok: boolean; key: string; value: string }>(r)),

  getSwitches: (): Promise<{ switches: Array<{ key: string; enabled: number; updated_at: number }> }> =>
    apiFetch(`${API_BASE}/api/switches`).then((r) =>
      jsonOrThrow<{ switches: Array<{ key: string; enabled: number; updated_at: number }> }>(r)),

  setSwitch: (key: string, enabled: boolean): Promise<{ ok: boolean; key: string; enabled: boolean }> =>
    apiFetch(`${API_BASE}/api/switches`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key, enabled }),
    }).then((r) => jsonOrThrow<{ ok: boolean; key: string; enabled: boolean }>(r)),

  /** Resource-guard diagnostics (T-09): free RAM, Ollama models, CPU, warning. */
  diagnostics: (): Promise<{
    free_ram_mb: number;
    cpu_load_percent: number;
    ollama_models_installed: Array<{ name: string; size_mb: number }>;
    ollama_models_loaded: Array<{ name: string; size_mb: number }>;
    warning: string;
  }> =>
    apiFetch(`${API_BASE}/api/diagnostics`).then((r) =>
      jsonOrThrow<{
        free_ram_mb: number;
        cpu_load_percent: number;
        ollama_models_installed: Array<{ name: string; size_mb: number }>;
        ollama_models_loaded: Array<{ name: string; size_mb: number }>;
        warning: string;
      }>(r)),

  setWeb: (enabled: boolean): Promise<{ enabled: boolean; configured: boolean }> =>
    apiFetch(`${API_BASE}/api/web`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled }),
    }).then((r) =>
      jsonOrThrow<{ enabled: boolean; configured: boolean }>(r)),

  // -- Phase 3: bounded agent runtime -------------------------------------

  runtimeTools: (): Promise<{ tools: RuntimeTool[]; max_steps: number }> =>
    apiFetch(`${API_BASE}/api/runtime/tools`).then((r) =>
      jsonOrThrow<{ tools: RuntimeTool[]; max_steps: number }>(r)),

  runtimeRecipes: (): Promise<{ recipes: RuntimeRecipe[] }> =>
    apiFetch(`${API_BASE}/api/runtime/recipes`).then((r) =>
      jsonOrThrow<{ recipes: RuntimeRecipe[] }>(r)),

  createRun: (body: {
    conversation_id?: string;
    model?: string;
    goal: string;
    recipe?: string;
    slots?: Record<string, unknown>;
    steps?: Array<{ tool: string; args: Record<string, unknown> }>;
    max_steps?: number;
    deadline_s?: number;
  }): Promise<{ run_id: string; plan: unknown; recipe: string | null }> =>
    apiFetch(`${API_BASE}/api/runtime/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) =>
      jsonOrThrow<{ run_id: string; plan: unknown; recipe: string | null }>(r)),

  listRuns: (conversationId?: string): Promise<{ runs: RunRecord[] }> =>
    apiFetch(
      `${API_BASE}/api/runtime/runs${conversationId ? `?conversation_id=${encodeURIComponent(conversationId)}` : ""}`,
    ).then((r) => jsonOrThrow<{ runs: RunRecord[] }>(r)),

  getRun: (runId: string): Promise<RunDetail> =>
    apiFetch(`${API_BASE}/api/runtime/runs/${runId}`).then((r) =>
      jsonOrThrow<RunDetail>(r)),

  cancelRun: (runId: string): Promise<{ ok: boolean; state: string }> =>
    apiFetch(`${API_BASE}/api/runtime/runs/${runId}/cancel`, {
      method: "POST",
    }).then((r) => jsonOrThrow<{ ok: boolean; state: string }>(r)),

  listApprovals: (runId?: string): Promise<{ approvals: RuntimeApproval[] }> =>
    apiFetch(
      `${API_BASE}/api/runtime/approvals${runId ? `?run_id=${encodeURIComponent(runId)}` : ""}`,
    ).then((r) => jsonOrThrow<{ approvals: RuntimeApproval[] }>(r)),

  runtimeAudit: (runId?: string): Promise<{ events: AuditEvent[] }> =>
    apiFetch(
      `${API_BASE}/api/runtime/audit${runId ? `?run_id=${encodeURIComponent(runId)}` : ""}`,
    ).then((r) => jsonOrThrow<{ events: AuditEvent[] }>(r)),

  recoverRuns: (): Promise<{ recovered: Array<{ run_id: string; action: string; state: string }> }> =>
    apiFetch(`${API_BASE}/api/runtime/recover`, { method: "POST" }).then((r) =>
      jsonOrThrow<{ recovered: Array<{ run_id: string; action: string; state: string }> }>(r)),

  /** Open a native folder picker dialog (desktop app only). Returns chosen path or null. */
  selectFolder: (): Promise<string | null> =>
    (window as any).pywebview
      ?.select_folder()
      .then((p: string | null) => p ?? null)
      .catch(() => null),

  /** POST /agent (chat + bounded tool loop) with SSE streaming. */
  async agentStream(
    body: { conversation_id: string; model: string; content: string },
    handlers: {
      onStart?: (event: Record<string, unknown>) => void;
      onDelta: (text: string) => void;
      onToolStart: (name: string, args: Record<string, unknown>) => void;
      onToolEnd: (name: string, ok: boolean, summary: string, durationMs: number) => void;
      onDone?: (stats: Record<string, unknown>) => void;
      onError?: (detail: string) => void;
      onFileApproval?: (approval: {
        approval_id: string;
        operation: string;
        arguments: Record<string, unknown>;
        sha256: string;
        expires_at: number;
      }) => void;
      onApproval?: (approval: {
        approval_id: string;
        model: string;
        prompt: string;
        expires_at: number;
        adapter?: string;
      }) => void;
    },
    signal: AbortSignal,
  ): Promise<void> {
    const res = await apiFetch(`${API_BASE}/api/agent`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
    if (!res.ok || !res.body) {
      await jsonOrThrow(res); // throws with the backend's detail
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx: number;
      while ((idx = buffer.indexOf("\n\n")) !== -1) {
        const rawEvent = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        for (const line of rawEvent.split("\n")) {
          if (!line.startsWith("data:")) continue;
          const payload = line.slice(5).trim();
          if (!payload) continue;
          try {
            const event = JSON.parse(payload) as {
              type: string;
              content?: string;
              detail?: string;
              stats?: Record<string, unknown>;
              name?: string;
              args?: Record<string, unknown>;
              ok?: boolean;
              summary?: string;
              duration_ms?: number;
              approval_id?: string;
              model?: string;
              prompt?: string;
              expires_at?: number;
              adapter?: string;
              operation?: string;
              arguments?: Record<string, unknown>;
              sha256?: string;
              user_message_id?: string;
            };
            if (event.type === "start") handlers.onStart?.(event as Record<string, unknown>);
            else if (event.type === "delta" && event.content) handlers.onDelta(event.content);
            else if (event.type === "tool_start" && event.name)
              handlers.onToolStart(event.name, event.args ?? {});
            else if (event.type === "tool_end" && event.name)
              handlers.onToolEnd(event.name, !!event.ok, event.summary ?? "",
                                 event.duration_ms ?? 0);
            else if (event.type === "done") handlers.onDone?.(event.stats ?? {});
            else if (event.type === "error") handlers.onError?.(event.detail ?? "Unknown error");
            else if (event.type === "file_approval_required")
              handlers.onFileApproval?.({
                approval_id: String(event.approval_id ?? ""),
                operation: String(event.operation ?? ""),
                arguments: (event.arguments ?? {}) as Record<string, unknown>,
                sha256: String(event.sha256 ?? ""),
                expires_at: Number(event.expires_at ?? 0),
              });
            else if (event.type === "approval_required")
              handlers.onApproval?.({
                approval_id: String(event.approval_id ?? ""),
                model: String(event.model ?? ""),
                prompt: String(event.prompt ?? ""),
                expires_at: Number(event.expires_at ?? 0),
                adapter: event.adapter ? String(event.adapter) : undefined,
              });
          } catch {
            /* skip malformed event */
          }
        }
      }
    }
  },
};

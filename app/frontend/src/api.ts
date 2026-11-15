import type { ConversationSummary, Health, Message, ModelInfo } from "./types";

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

  getScope: (): Promise<{ roots: string[] }> =>
    apiFetch(`${API_BASE}/api/scope`).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

  addScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    apiFetch(`${API_BASE}/api/scope`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

  removeScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    apiFetch(`${API_BASE}/api/scope`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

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

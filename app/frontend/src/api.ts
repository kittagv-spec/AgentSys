import type { ConversationSummary, Health, Message, ModelInfo } from "./types";

/**
 * The UI is independent of the backend: it is served by its own static server
 * (port 8176) and talks to the backend API directly on port 8175. Override with
 * VITE_API_BASE for other deployments.
 */
const API_BASE: string =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://127.0.0.1:8175";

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
    fetch(`${API_BASE}/api/health`).then((r) => jsonOrThrow<Health>(r)),

  models: (): Promise<{ models: ModelInfo[] }> =>
    fetch(`${API_BASE}/api/models`).then((r) => jsonOrThrow<{ models: ModelInfo[] }>(r)),

  listConversations: (): Promise<{ conversations: ConversationSummary[] }> =>
    fetch(`${API_BASE}/api/conversations`).then((r) =>
      jsonOrThrow<{ conversations: ConversationSummary[] }>(r)),

  createConversation: (model?: string): Promise<ConversationSummary> =>
    fetch(`${API_BASE}/api/conversations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model }),
    }).then((r) => jsonOrThrow<ConversationSummary>(r)),

  getConversation: (
    id: string,
  ): Promise<{ conversation: ConversationSummary; messages: Message[] }> =>
    fetch(`${API_BASE}/api/conversations/${id}`).then((r) =>
      jsonOrThrow<{ conversation: ConversationSummary; messages: Message[] }>(r)),

  deleteConversation: (id: string): Promise<{ ok: boolean }> =>
    fetch(`${API_BASE}/api/conversations/${id}`, { method: "DELETE" }).then((r) =>
      jsonOrThrow<{ ok: boolean }>(r)),

  getScope: (): Promise<{ roots: string[] }> =>
    fetch(`${API_BASE}/api/scope`).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

  addScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    fetch(`${API_BASE}/api/scope`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

  removeScopeRoot: (path: string): Promise<{ roots: string[] }> =>
    fetch(`${API_BASE}/api/scope`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }).then((r) => jsonOrThrow<{ roots: string[] }>(r)),

  getWeb: (): Promise<{ enabled: boolean; configured: boolean }> =>
    fetch(`${API_BASE}/api/web`).then((r) =>
      jsonOrThrow<{ enabled: boolean; configured: boolean }>(r)),

  cloudStatus: (): Promise<{ configured: boolean; adapter: string }> =>
    fetch(`${API_BASE}/api/cloud`).then((r) =>
      jsonOrThrow<{ configured: boolean; adapter: string }>(r)),

  /** Resource-guard diagnostics (T-09): free RAM, Ollama models, CPU, warning. */
  diagnostics: (): Promise<{
    free_ram_mb: number;
    cpu_load_percent: number;
    ollama_models_installed: Array<{ name: string; size_mb: number }>;
    ollama_models_loaded: Array<{ name: string; size_mb: number }>;
    warning: string;
  }> =>
    fetch(`${API_BASE}/api/diagnostics`).then((r) =>
      jsonOrThrow<{
        free_ram_mb: number;
        cpu_load_percent: number;
        ollama_models_installed: Array<{ name: string; size_mb: number }>;
        ollama_models_loaded: Array<{ name: string; size_mb: number }>;
        warning: string;
      }>(r)),

  setWeb: (enabled: boolean): Promise<{ enabled: boolean; configured: boolean }> =>
    fetch(`${API_BASE}/api/web`, {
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
      onDelta: (text: string) => void;
      onToolStart: (name: string, args: Record<string, unknown>) => void;
      onToolEnd: (name: string, ok: boolean, summary: string, durationMs: number) => void;
      onDone: (stats: Record<string, unknown>) => void;
      onError: (detail: string) => void;
    },
    signal: AbortSignal,
  ): Promise<void> {
    const res = await fetch(`${API_BASE}/api/agent`, {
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
            };
            if (event.type === "delta" && event.content) handlers.onDelta(event.content);
            else if (event.type === "tool_start" && event.name)
              handlers.onToolStart(event.name, event.args ?? {});
            else if (event.type === "tool_end" && event.name)
              handlers.onToolEnd(event.name, !!event.ok, event.summary ?? "",
                                 event.duration_ms ?? 0);
            else if (event.type === "done") handlers.onDone(event.stats ?? {});
            else if (event.type === "error") handlers.onError(event.detail ?? "Unknown error");
          } catch {
            /* skip malformed event */
          }
        }
      }
    }
  },
};

import type { ConversationSummary, Health, Message, ModelInfo } from "./types";

const BASE = "/api";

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
    fetch(`${BASE}/health`).then((r) => jsonOrThrow<Health>(r)),

  models: (): Promise<{ models: ModelInfo[] }> =>
    fetch(`${BASE}/models`).then((r) => jsonOrThrow<{ models: ModelInfo[] }>(r)),

  listConversations: (): Promise<{ conversations: ConversationSummary[] }> =>
    fetch(`${BASE}/conversations`).then((r) =>
      jsonOrThrow<{ conversations: ConversationSummary[] }>(r)),

  createConversation: (model?: string): Promise<ConversationSummary> =>
    fetch(`${BASE}/conversations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model }),
    }).then((r) => jsonOrThrow<ConversationSummary>(r)),

  getConversation: (
    id: string,
  ): Promise<{ conversation: ConversationSummary; messages: Message[] }> =>
    fetch(`${BASE}/conversations/${id}`).then((r) =>
      jsonOrThrow<{ conversation: ConversationSummary; messages: Message[] }>(r)),

  deleteConversation: (id: string): Promise<{ ok: boolean }> =>
    fetch(`${BASE}/conversations/${id}`, { method: "DELETE" }).then((r) =>
      jsonOrThrow<{ ok: boolean }>(r)),

  /** POST /chat with SSE streaming. onEvent receives parsed stream events. */
  async chatStream(
    body: { conversation_id: string; model: string; content: string },
    handlers: {
      onDelta: (text: string) => void;
      onDone: (stats: Record<string, number>) => void;
      onError: (detail: string) => void;
    },
    signal: AbortSignal,
  ): Promise<void> {
    const res = await fetch(`${BASE}/chat`, {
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
              stats?: Record<string, number>;
            };
            if (event.type === "delta" && event.content) handlers.onDelta(event.content);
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

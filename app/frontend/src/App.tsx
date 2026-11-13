import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";
import type { ConversationSummary, Message, ModelInfo, ToolStep } from "./types";
import { Sidebar } from "./components/Sidebar";
import { Composer } from "./components/Composer";
import { MessageList } from "./components/MessageList";

/** Prefer the ADR-003 interim selection, else the first installed local model. */
function defaultModel(models: ModelInfo[]): ModelInfo | null {
  return (
    models.find((m) => m.name === "phi4-mini:4b" && !m.cloud) ??
    models.find((m) => !m.cloud) ??
    models[0] ??
    null
  );
}

export default function App() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [model, setModel] = useState<string>("");
  const [ollamaVersion, setOllamaVersion] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const stepsRef = useRef<ToolStep[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);
  const pinnedRef = useRef(true);

  const localModels = useMemo(() => models.filter((m) => !m.cloud), [models]);
  const cloudModels = useMemo(() => models.filter((m) => m.cloud), [models]);

  const refreshConversations = useCallback(() => {
    api
      .listConversations()
      .then((r) => setConversations(r.conversations))
      .catch(() => undefined);
  }, []);

  // Initial load: health + models + conversations.
  useEffect(() => {
    refreshConversations();
    api
      .health()
      .then((h) => setOllamaVersion(h.ollama ? h.ollama_version : null))
      .catch(() => setOllamaVersion(null));
    api
      .models()
      .then((r) => {
        setModels(r.models);
        setModel((prev) => prev || defaultModel(r.models)?.name || "");
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, [refreshConversations]);

  const openConversation = useCallback((id: string) => {
    if (streaming) onStopRef.current?.();
    setActiveId(id);
    setError(null);
    api
      .getConversation(id)
      .then((r) => setMessages(r.messages))
      .catch((e) => setError(String(e.message ?? e)));
  }, [streaming]);

  const newChat = useCallback(() => {
    if (streaming) onStopRef.current?.();
    setActiveId(null);
    setMessages([]);
    setError(null);
  }, [streaming]);

  const deleteConversation = useCallback(
    (id: string) => {
      if (id === activeId) newChat();
      api.deleteConversation(id).then(refreshConversations).catch(() => undefined);
    },
    [activeId, newChat, refreshConversations],
  );

  // Keep pinned-to-bottom scrolling during streams.
  useEffect(() => {
    const el = scrollRef.current;
    if (el && pinnedRef.current) el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  const send = useCallback(
    (content: string) => {
      if (!model || streaming) return;
      setError(null);
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      const ensureConversation = activeId
        ? Promise.resolve(activeId)
        : api.createConversation(model).then((c) => {
            setActiveId(c.id);
            return c.id;
          });

      let conversationId = "";
      stepsRef.current = [];

      const syncSteps = () =>
        setMessages((prev) => {
          const next = [...prev];
          const last = next[next.length - 1];
          if (last?.role === "assistant") {
            next[next.length - 1] = { ...last, steps: [...stepsRef.current] };
          }
          return next;
        });

      ensureConversation
        .then((id) => {
          conversationId = id;
          setMessages((prev) => [
            ...prev,
            {
              id: `local-user-${Date.now()}`,
              conversation_id: id,
              role: "user",
              content,
              created_at: Date.now() / 1000,
            },
            {
              id: "local-assistant-streaming",
              conversation_id: id,
              role: "assistant",
              content: "",
              model,
              steps: [],
              created_at: Date.now() / 1000,
            },
          ]);
          return api.agentStream(
            { conversation_id: id, model, content },
            {
              onDelta: (delta) =>
                setMessages((prev) => {
                  const next = [...prev];
                  const last = next[next.length - 1];
                  if (last?.role === "assistant") {
                    next[next.length - 1] = { ...last, content: last.content + delta };
                  }
                  return next;
                }),
              onToolStart: (name, args) => {
                stepsRef.current.push({ name, args, ok: false });
                syncSteps();
              },
              onToolEnd: (name, ok, summary, durationMs) => {
                for (let i = stepsRef.current.length - 1; i >= 0; i--) {
                  const s = stepsRef.current[i];
                  if (s.name === name && !s.ok) {
                    stepsRef.current[i] = { ...s, ok, summary, duration_ms: durationMs };
                    break;
                  }
                }
                syncSteps();
              },
              onDone: (stats) =>
                setMessages((prev) => {
                  const next = [...prev];
                  const last = next[next.length - 1];
                  if (last?.role === "assistant") {
                    const st = stats as Message["stats"];
                    next[next.length - 1] = {
                      ...last,
                      id: last.id === "local-assistant-streaming" ? `local-${Date.now()}` : last.id,
                      // completion time drives the bubble's date/time stamp
                      created_at: Date.now() / 1000,
                      stats: st,
                      steps: st?.steps ?? [...stepsRef.current],
                    };
                  }
                  return next;
                }),
              onError: (detail) => setError(detail),
            },
            controller.signal,
          );
        })
        .catch((e: unknown) => {
          if ((e as { name?: string })?.name !== "AbortError") {
            setError(String((e as Error)?.message ?? e));
          }
        })
        .finally(() => {
          setStreaming(false);
          abortRef.current = null;
          void conversationId;
          refreshConversations();
        });
    },
    [activeId, model, streaming, refreshConversations],
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
  }, []);
  const onStopRef = useRef(stop);
  onStopRef.current = stop;

  return (
    <div className="app">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        ollamaVersion={ollamaVersion}
        onSelect={openConversation}
        onNewChat={newChat}
        onDelete={deleteConversation}
      />
      <main className="main">
        <header className="topbar">
          <div className="model-picker">
            <select
              value={model}
              onChange={(e) => setModel(e.target.value)}
              disabled={localModels.length === 0 && cloudModels.length === 0}
              aria-label="Chat model"
            >
              {localModels.length > 0 && (
                <optgroup label="Local (Ollama)">
                  {localModels.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name}
                    </option>
                  ))}
                </optgroup>
              )}
              {cloudModels.length > 0 && (
                <optgroup label="Cloud (via Ollama)">
                  {cloudModels.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>
        </header>
        <div
          className="scroll"
          ref={scrollRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
          }}
        >
          <MessageList messages={messages} streaming={streaming} error={error} />
        </div>
        <Composer disabled={!model} streaming={streaming} onSend={send} onStop={stop} />
      </main>
    </div>
  );
}

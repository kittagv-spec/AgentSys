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
  const [diagnostics, setDiagnostics] = useState<{
    free_ram_mb: number;
    cpu_load_percent: number;
    ollama_models_loaded: Array<{ name: string; size_mb: number }>;
    warning: string;
  } | null>(null);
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
    // Resource guard diagnostics (T-09) — refresh on mount and when models change
    api.diagnostics()
      .then((d) => setDiagnostics(d))
      .catch(() => setDiagnostics(null));

    api
      .getWeb()
      .then((r) => {
        setWebEnabled(r.enabled);
        setWebConfigured(r.configured);
      })
      .catch(() => undefined);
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

  /** Export one conversation as a Markdown download (raw content + stamps). */
  const exportConversation = useCallback((id: string) => {
    api.getConversation(id).then(({ conversation, messages }) => {
      const fmt = (ts: number) =>
        new Date(ts * 1000).toLocaleString(undefined, {
          day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
        });
      const lines: string[] = [
        `# ${conversation.title}`,
        "",
        `_Exported from AgentSys — ${fmt(Date.now() / 1000)}_`,
        "",
      ];
      for (const m of messages) {
        const who = m.role === "user" ? "You" : "AgentSys";
        lines.push(`## ${who} — ${fmt(m.created_at)}`, "");
        lines.push(m.content || "_(no text)_", "");
        if (m.role === "assistant" && m.stats) {
          const bits: string[] = [];
          if (m.stats.tokens_per_s) bits.push(`${m.stats.tokens_per_s.toFixed(1)} tok/s`);
          if (m.stats.elapsed_s) bits.push(`${m.stats.elapsed_s.toFixed(1)} s`);
          if (m.stats.output_tokens) bits.push(`${m.stats.output_tokens} tokens`);
          if (m.stats.steps?.length) bits.push(`${m.stats.steps.length} tool step(s)`);
          if (bits.length) lines.push(`_${bits.join(" · ")}_`, "");
        }
      }
      const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${conversation.title.replace(/[\\/:*?"<>|]+/g, "_").slice(0, 60) || "conversation"}.md`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }).catch((e) => setError(String(e.message ?? e)));
  }, []);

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

  // -- folder scope modal ------------------------------------------------
  const [scopeOpen, setScopeOpen] = useState(false);
  const [scopeRoots, setScopeRoots] = useState<string[]>([]);
  const [scopePath, setScopePath] = useState("");
  const [scopeError, setScopeError] = useState<string | null>(null);

  // -- web switch modal --------------------------------------------------
  const [webOpen, setWebOpen] = useState(false);
  const [webEnabled, setWebEnabled] = useState(false);
  const [webConfigured, setWebConfigured] = useState(false);
  const [webError, setWebError] = useState<string | null>(null);

  const openScope = useCallback(() => {
    setScopeError(null);
    setScopePath("");
    api.getScope()
      .then((r) => setScopeRoots(r.roots))
      .catch((e) => setScopeError(String(e.message ?? e)));
    setScopeOpen(true);
  }, []);

  const addScope = useCallback(() => {
    const p = scopePath.trim();
    if (!p) return;
    api.addScopeRoot(p)
      .then((r) => { setScopeRoots(r.roots); setScopePath(""); setScopeError(null); })
      .catch((e) => setScopeError(String(e.message ?? e)));
  }, [scopePath]);

  const browseScope = useCallback(async () => {
    try {
      const picked = await api.selectFolder();
      if (picked) {
        setScopePath(picked);
        setScopeError(null);
      }
    } catch {
      setScopeError("Folder picker unavailable.");
    }
  }, []);

  const removeScope = useCallback((p: string) => {
    api.removeScopeRoot(p)
      .then((r) => setScopeRoots(r.roots))
      .catch((e) => setScopeError(String(e.message ?? e)));
  }, []);

  const openWeb = useCallback(() => {
    setWebError(null);
    setWebOpen(true);
  }, []);

  const toggleWeb = useCallback((enabled: boolean) => {
    setWebError(null);
    api.setWeb(enabled)
      .then((r) => {
        setWebEnabled(r.enabled);
        setWebConfigured(r.configured);
        setWebOpen(false);
      })
      .catch((e) => setWebError(String(e.message ?? e)));
  }, []);

  return (
    <div className="app">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        ollamaVersion={ollamaVersion}
        onSelect={openConversation}
        onNewChat={newChat}
        onDelete={deleteConversation}
        onExport={exportConversation}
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
          <button type="button" className="scope-btn" onClick={openScope} title="Manage folders the agent may read">
            ⚙ Folders
          </button>
          <button type="button" className={`web-btn ${webEnabled ? "on" : ""}`} onClick={openWeb} title={`Web search (${webConfigured ? "configured" : "not configured"})`}>
            {webEnabled ? "🌐 Web ON" : "🌐 Web OFF"}
          </button>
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
        {scopeOpen && (
          <div className="modal-overlay" onClick={() => setScopeOpen(false)}>
            <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Approved folders">
              <div className="modal-head">
                <h2>Approved folders</h2>
                <button type="button" className="modal-close" onClick={() => setScopeOpen(false)} aria-label="Close">×</button>
              </div>
              <p className="modal-sub">
                The agent can list and read files in these folders — read-only, never writes.
              </p>
              <ul className="scope-list">
                {scopeRoots.length === 0 && <li className="scope-empty">No folders approved — file tools are unavailable.</li>}
                {scopeRoots.map((r) => (
                  <li key={r}>
                    <span className="scope-path">{r}</span>
                    <button type="button" onClick={() => removeScope(r)} aria-label={`Revoke ${r}`}>✕</button>
                  </li>
                ))}
              </ul>
              <div className="scope-add">
                <input
                  value={scopePath}
                  onChange={(e) => setScopePath(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && addScope()}
                  placeholder="D:\Some\Folder"
                  spellCheck={false}
                />
                <button type="button" onClick={browseScope} title="Browse for a folder">📁</button>
                <button type="button" onClick={addScope} disabled={!scopePath.trim()}>Add</button>
              </div>
              {scopeError && <div className="modal-error">⚠ {scopeError}</div>}
            </div>
          </div>
        )}
        {webOpen && (
          <div className="modal-overlay" onClick={() => setWebOpen(false)}>
            <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Web switch">
              <div className="modal-head">
                <h2>Web search</h2>
                <button type="button" className="modal-close" onClick={() => setWebOpen(false)} aria-label="Close">×</button>
              </div>
              <p className="modal-sub">
                {webConfigured
                  ? "Tavily API key is configured. Web search and page fetch are available."
                  : "Tavily API key is not configured. Add it to %LOCALAPPDATA%\\AgentSys\\prototype\\.env, D:\\Keys\\.env, or D:\\AgentSys\\.env to enable web search."}
              </p>
              <div className="scope-add" style={{ marginTop: 16 }}>
                <label style={{ display: "flex", alignItems: "center", gap: 8, fontWeight: 600 }}>
                  <input
                    type="checkbox"
                    checked={webEnabled}
                    onChange={(e) => toggleWeb(e.target.checked)}
                    disabled={!webConfigured}
                  />
                  Enable web search (default OFF — data leaves the machine)
                </label>
                {!webConfigured && <span style={{ color: "#ef4444", fontSize: 12 }}>⚠ TAVILY_API_KEY not set</span>}
              </div>
              {webError && <div className="modal-error">⚠ {webError}</div>}
            </div>
          </div>
        )}
        {diagnostics && (
          <div className={`diagnostics-banner${diagnostics.warning ? " warn" : ""}`} role="status" aria-live="polite">
            <span className="diagnostics-label">RAM</span>
            <span className="diagnostics-value">{diagnostics.free_ram_mb} MiB free</span>
            <span className="diagnostics-label">Loaded</span>
            <span className="diagnostics-value">{diagnostics.ollama_models_loaded.length} model(s)</span>
            {diagnostics.warning && <span className="diagnostics-warning">{diagnostics.warning}</span>}
          </div>
        )}
      </main>
    </div>
  );
}

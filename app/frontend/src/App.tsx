import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, API_BASE, getToken } from "./api";
import type { ConversationSummary, MemoryContext, Message, ModelInfo, RunDetail, ToolStep } from "./types";
import { Sidebar } from "./components/Sidebar";
import { Composer } from "./components/Composer";
import { MessageList } from "./components/MessageList";
import { ActivityTimeline } from "./components/ActivityTimeline";
import { MemoryPanel } from "./components/MemoryPanel";
import { FileWriteApprovals } from './FileWriteApprovals';

async function writeClipboardText(text: string) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  textarea.remove();
  if (!copied) throw new Error("Clipboard access is unavailable in this window.");
}

/** Prefer the ADR-003 interim selection, else the first installed local model. */
function defaultModel(models: ModelInfo[]): ModelInfo | null {
  return (
    models.find((m) => m.name === "phi4-mini:4b" && !m.cloud) ??
    models.find((m) => !m.cloud) ??
    models[0] ??
    null
  );
}

/** True when two folder paths are equal or one contains the other. */
function pathsOverlap(a: string, b: string): boolean {
  const norm = (value: string) => value.trim().replace(/[\\/]+$/, "").replace(/\//g, "\\").toLowerCase();
  const x = norm(a);
  const y = norm(b);
  return x === y || x.startsWith(y + "\\") || y.startsWith(x + "\\");
}

export default function App() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [openaiModels, setOpenaiModels] = useState<string[]>([]);
  const [anthropicModels, setAnthropicModels] = useState<string[]>([]);
  const [geminiModels, setGeminiModels] = useState<string[]>([]);
  const [model, setModel] = useState<string>("");
  const [ollamaVersion, setOllamaVersion] = useState<string | null>(null);
  const [appVersion, setAppVersion] = useState<string>("0.1.13");
  const [fileQueueOpen, setFileQueueOpen] = useState(false);
  const [pendingFileApprovals, setPendingFileApprovals] = useState(0);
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
    api.getScope()
      .then((s) => {
        setScopeRoots(s.roots ?? []);
        if (s.write_mode) setFileWriteMode(s.write_mode);
      })
      .catch(() => undefined);
    api
      .health()
      .then((h) => { setOllamaVersion(h.ollama ? h.ollama_version : null); if (h.version) setAppVersion(h.version); })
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

    api
      .getSettings()
      .then((r) => {
        const done = r.settings.some((s) => s.key === "first_run_completed" && s.value);
        const ka = r.settings.find((s) => s.key === "ollama_keep_alive")?.value;
        const pp = r.settings.find((s) => s.key === "ollama_prompt_prefix")?.value;
        const th = r.settings.find((s) => s.key === "theme")?.value;
        if (th === "light" || th === "dark") {
          setTheme(th);
          localStorage.setItem("agentsys_theme", th);
        }
        if (ka) setKeepAlive(ka);
        if (typeof pp === "string") setPromptPrefix(pp);
        if (!done) setFirstRunOpen(true);
      })
      .catch(() => undefined);

    api
      .cloudModels("openai")
      .then((r) => { if (r.configured) setOpenaiModels(r.models); })
      .catch(() => undefined);
    api
      .cloudModels("anthropic")
      .then((r) => { if (r.configured) setAnthropicModels(r.models); })
      .catch(() => undefined);
    api
      .cloudModels("gemini")
      .then((r) => { if (r.configured) setGeminiModels(r.models); })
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

  const openMemory = useCallback(() => {
    if (!activeId) return;
    api.getMemory(activeId).then((context) => { setMemoryContext(context); setMemoryOpen(true); })
      .catch((e) => setError(String(e.message ?? e)));
  }, [activeId]);

  const decideMemory = useCallback((id: string, decision: "approved" | "discarded") => {
    if (!activeId) return;
    api.decideMemory(activeId, id, decision).then(setMemoryContext)
      .catch((e) => setError(String(e.message ?? e)));
  }, [activeId]);

  const deleteConversation = useCallback(
    (id: string) => {
      if (id === activeId) newChat();
      api.deleteConversation(id).then(refreshConversations).catch(() => undefined);
    },
    [activeId, newChat, refreshConversations],
  );

  const renameConversation = useCallback(
    (id: string, title: string) => {
      api.renameConversation(id, title).then(refreshConversations).catch((e) => setError(String(e.message ?? e)));
    },
    [refreshConversations],
  );

  // -- cloud approval chip ---------------------------------------------------

  const [approvalOpen, setApprovalOpen] = useState(false);
  const [approvalExpiresAt, setApprovalExpiresAt] = useState<number | null>(null);
  const [nowTick, setNowTick] = useState(Date.now());
  const [approvalPayload, setApprovalPayload] = useState<{
    model: string;
    messageCount: number;
    content: string;
    kind: "ollama-cloud" | "openai" | "agent-cloud";
    approvalId?: string;
    adapter?: string;
  } | null>(null);

  // -- reminders -----------------------------------------------------------

  const [reminders, setReminders] = useState<Array<{
    id: string;
    title: string;
    due_at: number;
    active: number;
    created_at: number;
    notified_at: number | null;
  }>>([]);
  const [reminderInput, setReminderInput] = useState({ title: "", due_at: "" });
  const [reminderError, setReminderError] = useState<string | null>(null);
  const [remindersOpen, setRemindersOpen] = useState(false);
  const [memoryOpen, setMemoryOpen] = useState(false);
  const [memoryContext, setMemoryContext] = useState<MemoryContext | null>(null);

  /** Build exact payload preview (model, message count) for the approval chip. */
  const openApproval = useCallback(
    (model: string, content: string, kind: "ollama-cloud" | "openai" | "agent-cloud",
     approvalId?: string, adapter?: string) => {
      setApprovalPayload({ model, messageCount: 1, content, kind, approvalId, adapter });
      setApprovalOpen(true);
    },
    [],
  );

  const dismissApproval = useCallback(() => {
    setApprovalOpen(false);
    setApprovalPayload(null);
    setApprovalExpiresAt(null);
  }, []);

  useEffect(() => {
    if (!approvalOpen || approvalExpiresAt === null) return;
    const iv = setInterval(() => setNowTick(Date.now()), 1000);
    return () => clearInterval(iv);
  }, [approvalOpen, approvalExpiresAt]);

  // -- reminders API ---------------------------------------------------------

  const loadReminders = useCallback(() => {
    api
      .listReminders()
      .then((r) => setReminders(r.reminders ?? []))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    loadReminders();
    const iv = setInterval(loadReminders, 30000);
    return () => clearInterval(iv);
  }, [loadReminders]);

  const saveReminder = useCallback(async () => {
    const due = reminderInput.due_at ? Date.parse(reminderInput.due_at) : NaN;
    if (!reminderInput.title.trim() || Number.isNaN(due)) {
      setReminderError("Title and a valid due date/time are required.");
      return;
    }
    setReminderError(null);
    try {
      const res = await api.createReminder({
        title: reminderInput.title.trim(),
        due_at: due / 1000, // Date.parse ms -> unix seconds for the backend
      });
      if (res.ok && res.reminder) {
        setReminders((prev) => [...prev, res.reminder!]);
        setReminderInput({ title: "", due_at: "" });
      } else {
        setReminderError(res.error ?? "Failed to create reminder.");
      }
    } catch (e) {
      setReminderError(String((e as Error)?.message ?? e));
    }
  }, [reminderInput]);

  const deleteReminder = useCallback(
    (id: string) => {
      api.deleteReminder(id).then(loadReminders).catch(() => undefined);
    },
    [loadReminders],
  );

  const toggleReminder = useCallback(
    (id: string) => {
      api.toggleReminder(id).then(loadReminders).catch(() => undefined);
    },
    [loadReminders],
  );

  const downloadIcs = useCallback(() => {
    const token = getToken();
    fetch(`${API_BASE}/api/reminders/ics`, {
      headers: token ? { "X-AgentSys-Token": token } : {},
    })
      .then((r) => {
        if (!r.ok) throw new Error(`ICS download failed (${r.status})`);
        return r.blob();
      })
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "agentsys-reminders.ics";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      })
      .catch((e) => setError(String((e as Error)?.message ?? e)));
  }, []);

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

  const copyConversation = useCallback((id: string) => {
    api.getConversation(id).then(({ conversation, messages }) => {
      const lines = [`# ${conversation.title}`, ""];
      for (const m of messages) {
        const who = m.role === "user" ? "You" : "AgentSys";
        lines.push(`## ${who}`, "", m.content || "_(no text)_", "");
      }
      return writeClipboardText(lines.join("\n"));
    }).catch((e) => setError(String(e.message ?? e)));
  }, []);

  // Keep pinned-to-bottom scrolling during streams.
  useEffect(() => {
    const el = scrollRef.current;
    if (el && pinnedRef.current) el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  const startStreaming = useCallback(
    (modelName: string, content: string) => {
      setError(null);
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      const ensureConversation = activeId
        ? Promise.resolve(activeId)
        : api.createConversation(modelName).then((c) => {
            setActiveId(c.id);
            return c.id;
          });

      let conversationId = "";
      stepsRef.current = [];
      let tempUserId = `local-user-${Date.now()}`;
      const tempAssistantId = `local-assistant-${Date.now()}`;

      const syncSteps = () =>
        setMessages((prev) => prev.map((m) =>
          m.id === tempAssistantId ? { ...m, steps: [...stepsRef.current] } : m));

      ensureConversation
        .then((id) => {
          conversationId = id;
          setMessages((prev) => [
            ...prev,
            { id: tempUserId, conversation_id: id, role: "user", content, created_at: Date.now() / 1000 },
            { id: tempAssistantId, conversation_id: id, role: "assistant", content: "", model: modelName, steps: [], created_at: Date.now() / 1000 },
          ]);
          return api.agentStream(
            { conversation_id: id, model: modelName, content },
            {
              onStart: (ev: any) => {
                if (ev?.user_message_id) {
                  const real = String(ev.user_message_id);
                  setMessages((prev) => prev.map((m) => (m.id === tempUserId ? { ...m, id: real } : m)));
                  tempUserId = real;
                }
              },
              onDelta: (delta) =>
                setMessages((prev) => prev.map((m) =>
                  m.id === tempAssistantId ? { ...m, content: m.content + delta } : m)),
              onToolStart: (name, args) => { stepsRef.current.push({ name, args, ok: false }); syncSteps(); },
              onToolEnd: (name, ok, summary, durationMs) => {
                for (let i = stepsRef.current.length - 1; i >= 0; i--) {
                  const s = stepsRef.current[i];
                  if (s.name === name && !s.ok) { stepsRef.current[i] = { ...s, ok, summary, duration_ms: durationMs }; break; }
                }
                syncSteps();
              },
              onDone: (stats) =>
                setMessages((prev) => prev.map((m) =>
                  m.id === tempAssistantId ? { ...m, created_at: Date.now() / 1000, stats: stats as Message["stats"], steps: (stats as any)?.steps ?? [...stepsRef.current] } : m)),
              onError: (detail) => setError(detail),
              onFileApproval: () => {
                setFileQueueOpen(true);
              },
              onApproval: (approval) => {
                setApprovalExpiresAt(approval.expires_at);
                openApproval(approval.model, approval.prompt, "agent-cloud", approval.approval_id, approval.adapter);
              },
            },
            controller.signal,
          );
        })
        .catch((e: unknown) => {
          if ((e as { name?: string })?.name !== "AbortError") setError(String((e as Error)?.message ?? e));
        })
        .finally(() => {
          setStreaming(false);
          abortRef.current = null;
          refreshConversations();
    api.getScope()
      .then((s) => {
        setScopeRoots(s.roots ?? []);
        if (s.write_mode) setFileWriteMode(s.write_mode);
      })
      .catch(() => undefined);
          if (conversationId) api.getConversation(conversationId).then((r) => setMessages(r.messages)).catch(() => undefined);
        });
    },
    [activeId, openApproval, refreshConversations],
  );

  const send = useCallback(
    (content: string) => {
      if (!model || streaming) return;
      // Adapter models: exact-payload approval before any traffic.
      if (openaiModels.includes(model)) {
        openApproval(model, content, "openai", undefined, "openai");
        return;
      }
      if (anthropicModels.includes(model)) {
        openApproval(model, content, "openai", undefined, "anthropic");
        return;
      }
      if (geminiModels.includes(model)) {
        openApproval(model, content, "openai", undefined, "gemini");
        return;
      }
      const selected = models.find((m) => m.name === model);
      // Ollama cloud models: approval, then stream via the local Ollama endpoint.
      if (selected?.cloud) {
        openApproval(model, content, "ollama-cloud");
        return;
      }
      startStreaming(model, content);
    },
    [model, streaming, models, openaiModels, anthropicModels, geminiModels,
     openApproval, startStreaming],
  );

  /** Approve the selected cloud model: exactly one request fires. */
  const approveCloudChat = useCallback(async () => {
    if (!approvalPayload) return;
    const { model: approvedModel, content: approvedContent, kind, approvalId,
      adapter } = approvalPayload;
    setApprovalOpen(false);
    setApprovalPayload(null);
    setApprovalExpiresAt(null);
    // Ollama cloud models run through the local Ollama endpoint (still a cloud
    // request, but NOT an OpenAI call). OpenAI models use the adapter endpoint.
    if (kind === "ollama-cloud") {
      startStreaming(approvedModel, approvedContent);
      return;
    }
    if (kind === "agent-cloud" && approvalId) {
      try {
        const res = await api.approveCloud(approvalId, activeId ?? "");
        if (res.ok && activeId) {
          const conv = await api.getConversation(activeId);
          setMessages(conv.messages);
          refreshConversations();
    api.getScope()
      .then((s) => {
        setScopeRoots(s.roots ?? []);
        if (s.write_mode) setFileWriteMode(s.write_mode);
      })
      .catch(() => undefined);
        } else {
          setError(res.error ?? "Cloud approval failed.");
        }
      } catch (e) {
        setError(String((e as Error)?.message ?? e));
      }
      return;
    }
    try {
      let cid = activeId;
      if (!cid) {
        const created = await api.createConversation(approvedModel);
        cid = created.id;
        setActiveId(cid);
      }
      const res = await api.cloudChat({
        conversation_id: cid,
        model: approvedModel,
        adapter: adapter ?? "openai",
        messages: [{ role: "user", content: approvedContent }],
      });
      if (res.ok) {
        const conv = await api.getConversation(cid);
        setMessages(conv.messages);
        refreshConversations();
    api.getScope()
      .then((s) => {
        setScopeRoots(s.roots ?? []);
        if (s.write_mode) setFileWriteMode(s.write_mode);
      })
      .catch(() => undefined);
      } else {
        setError(res.error ?? "Cloud chat rejected by backend.");
      }
    } catch (e) {
      setError(String((e as Error)?.message ?? e));
    }
  }, [activeId, approvalPayload, refreshConversations, startStreaming]);

  const stop = useCallback(() => { abortRef.current?.abort(); }, []);
  const onStopRef = useRef(stop);
  onStopRef.current = stop;

  const regenerate = useCallback((assistantMessageId: string) => {
    if (!activeId || streaming || !model) return;
    const idx = messages.findIndex((m) => m.id === assistantMessageId);
    if (idx <= 0) return;
    let userIdx = -1;
    for (let i = idx - 1; i >= 0; i--) { if (messages[i].role === "user") { userIdx = i; break; } }
    if (userIdx < 0) return;
    const prompt = messages[userIdx].content;
    api.truncateConversationFrom(activeId, messages[userIdx].id)
      .then(() => { setMessages((prev) => prev.slice(0, userIdx)); startStreaming(model, prompt); })
      .catch((e) => setError(String((e as Error)?.message ?? e)));
  }, [activeId, messages, model, startStreaming, streaming]);

  // -- folder scope modal ------------------------------------------------
  const [scopeOpen, setScopeOpen] = useState(false);
  const [scopeRoots, setScopeRoots] = useState<string[]>([]);
  const [scopePath, setScopePath] = useState("");
  const [scopeError, setScopeError] = useState<string | null>(null);

  // -- document knowledge base (Phase 4) ---------------------------------
  const [knowledgeOpen, setKnowledgeOpen] = useState(false);
  const [knowledgePath, setKnowledgePath] = useState("");
  const [knowledgeSources, setKnowledgeSources] = useState<Array<{
    id: string;
    root: string;
    display_name: string;
  }>>([]);
  const [knowledgeStats, setKnowledgeStats] = useState<Record<string, {
    documents: number;
    chunks: number;
    bytes: number;
  }>>({});
  const [knowledgeBusy, setKnowledgeBusy] = useState(false);
  const [knowledgeProgress, setKnowledgeProgress] = useState<{ sourceId: string; status: string; phase?: string; current_file?: string; total_files?: number; indexed?: number; vectors_indexed?: number; cancel_requested?: boolean } | null>(null);
  const [knowledgeError, setKnowledgeError] = useState<string | null>(null);
  const [knowledgeNotice, setKnowledgeNotice] = useState<string | null>(null);

  // -- web switch modal --------------------------------------------------
  const [webOpen, setWebOpen] = useState(false);
  const [webEnabled, setWebEnabled] = useState(false);
  const [webConfigured, setWebConfigured] = useState(false);
  const [webError, setWebError] = useState<string | null>(null);

  // -- first-run wizard ---------------------------------------------------
  const [firstRunOpen, setFirstRunOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">(() =>
    localStorage.getItem("agentsys_theme") === "light" ? "light" : "dark"
  );
  const [fileWriteMode, setFileWriteMode] = useState<"off" | "approve" | "auto">("approve");
  const [tokenCopied, setTokenCopied] = useState(false);
  const [keepAlive, setKeepAlive] = useState("30m");
  const [promptPrefix, setPromptPrefix] = useState("");
  const [settingsSaved, setSettingsSaved] = useState(false);
  const [approvals, setApprovals] = useState<Array<{
    id: string;
    model: string;
    adapter: string;
    created_at: number;
    status: string;
  }>>([]);
  const [approvalsError, setApprovalsError] = useState<string | null>(null);

  // -- runtime activity timeline (Phase 3) --------------------------------
  const [runtimeOpen, setRuntimeOpen] = useState(false);
  const [runtimeDetail, setRuntimeDetail] = useState<RunDetail | null>(null);
  const [runtimeBusy, setRuntimeBusy] = useState(false);
  const [runtimeError, setRuntimeError] = useState<string | null>(null);
  const [runtimeRuns, setRuntimeRuns] = useState<Array<{ id: string; goal: string; state: string; started_at: number }>>([]);

  const refreshRuns = useCallback(() => {
    api.listRuns().then((r) => setRuntimeRuns(r.runs)).catch(() => undefined);
  }, []);

  const openRuntime = useCallback(() => {
    setRuntimeError(null);
    refreshRuns();
    setRuntimeOpen(true);
  }, [refreshRuns]);

  const refreshRunDetail = useCallback((runId: string) => {
    setRuntimeBusy(true);
    api.getRun(runId)
      .then((d) => { setRuntimeDetail(d); setRuntimeError(null); })
      .catch((e) => setRuntimeError(String((e as Error)?.message ?? e)))
      .finally(() => setRuntimeBusy(false));
  }, []);

  const cancelRun = useCallback((runId: string) => {
    setRuntimeBusy(true);
    api.cancelRun(runId)
      .then(() => refreshRunDetail(runId))
      .catch((e) => setRuntimeError(String((e as Error)?.message ?? e)))
      .finally(() => setRuntimeBusy(false));
  }, [refreshRunDetail]);

  const recoverRuns = useCallback(() => {
    setRuntimeBusy(true);
    api.recoverRuns()
      .then(() => { refreshRuns(); if (runtimeDetail) refreshRunDetail(runtimeDetail.run.id); })
      .catch((e) => setRuntimeError(String((e as Error)?.message ?? e)))
      .finally(() => setRuntimeBusy(false));
  }, [refreshRuns, refreshRunDetail, runtimeDetail]);

  // -- Phase 9: cloud keys, router policy, market status -------------------
  const [keyTargets, setKeyTargets] = useState<Array<{
    adapter: string; credential_target: string; configured: boolean;
  }>>([]);
  const [keyDrafts, setKeyDrafts] = useState<Record<string, string>>({});
  const [keyBusy, setKeyBusy] = useState<string | null>(null);
  const [keysError, setKeysError] = useState<string | null>(null);
  const [keySavedNote, setKeySavedNote] = useState<string | null>(null);
  const [routerPolicy, setRouterPolicy] = useState<{
    cloud_enabled: boolean; cloud_target_pct: number; monthly_budget_usd: number;
  } | null>(null);
  const [routerUsage, setRouterUsage] = useState<{
    requests: number; cloud_requests: number; cost_usd_estimate: number;
  } | null>(null);
  const [routerError, setRouterError] = useState<string | null>(null);
  const [routerSaved, setRouterSaved] = useState(false);
  const [marketStatus, setMarketStatus] = useState<{
    configured: boolean;
    source_name: string | null;
    message: string;
    open_items: string[];
    note: string;
    refresh_interval_min: number;
    market_session_open: boolean;
    watchlist: string[];
    provider_order: string[];
  } | null>(null);
  const [marketProvider, setMarketProvider] = useState("yahoo");
  const [marketRefreshMin, setMarketRefreshMin] = useState(5);
  const [marketIndices, setMarketIndices] = useState<Array<{
    symbol: string; index?: string; name: string; last: number | null;
    freshness: string; source: string; as_of: string;
  }>>([]);
  const [marketQuotes, setMarketQuotes] = useState<Array<{
    symbol: string; name: string; last: number | null; freshness: string;
    source: string; as_of: string; error?: string;
  }>>([]);
  const [watchDraft, setWatchDraft] = useState("");
  const [marketBusy, setMarketBusy] = useState(false);
  const [marketError, setMarketError] = useState<string | null>(null);
  const [marketTestNote, setMarketTestNote] = useState<string | null>(null);

  // -- Model doctor & scout -------------------------------------------------
  const [modelHealth, setModelHealth] = useState<
    Record<string, { state: string; detail: string }> | null>(null);
  const [healthProbing, setHealthProbing] = useState(false);
  const [doctorBusy, setDoctorBusy] = useState(false);
  const [doctorNote, setDoctorNote] = useState<string | null>(null);
  const [scoutReport, setScoutReport] = useState<{
    scanned_at?: number;
    providers?: Record<string, { ok: boolean; count: number; error?: string }>;
    candidates?: Array<{
      adapter: string; model: string; key: string;
      probe?: { ok: boolean | null; error?: string };
    }>;
  } | null>(null);
  const [scoutBusy, setScoutBusy] = useState(false);
  const [scoutNote, setScoutNote] = useState<string | null>(null);
  const [scoutAdded, setScoutAdded] = useState<Record<string, boolean>>({});

  const refreshModelHealth = useCallback(() => {
    api.modelsHealth()
      .then((r) => { setModelHealth(r.health); setHealthProbing(r.probing); })
      .catch(() => setModelHealth(null));
  }, []);

  const refreshScout = useCallback(() => {
    api.scoutLast()
      .then((r) => { if (r.status === "done") setScoutReport(r); })
      .catch(() => {});
  }, []);

  const runDoctor = useCallback(() => {
    setDoctorBusy(true);
    setDoctorNote(null);
    api.runModelDoctor()
      .then((r) => {
        setDoctorNote(r.status === "done"
          ? `Doctor: ${r.ok}/${r.probed} cloud models alive`
          : "A doctor pass is already running.");
        refreshModelHealth();
      })
      .catch((e) => setDoctorNote(`Doctor failed: ${String((e as Error).message ?? e)}`))
      .finally(() => setDoctorBusy(false));
  }, [refreshModelHealth]);

  const runScout = useCallback(() => {
    setScoutBusy(true);
    setScoutNote(null);
    api.runModelScout()
      .then((r) => {
        if (r.status === "done") {
          setScoutReport(r);
          setScoutNote(`${(r.candidates || []).length} new models found`);
        } else {
          setScoutNote("A scan is already running.");
        }
      })
      .catch((e) => setScoutNote(`Scan failed: ${String((e as Error).message ?? e)}`))
      .finally(() => setScoutBusy(false));
  }, []);

  const addScoutModel = useCallback((adapter: string, model: string, key: string) => {
    api.scoutAdd(adapter, model)
      .then(() => {
        setScoutAdded((d) => ({ ...d, [key]: true }));
        setScoutNote(`Added ${adapter}/${model} to pinned models`);
        // Refresh the adapter's pinned list so the picker sees it.
        api.cloudModels(adapter as "openai" | "anthropic" | "gemini")
          .then((r) => {
            if (adapter === "openai") setOpenaiModels(r.models);
            else if (adapter === "anthropic") setAnthropicModels(r.models);
            else if (adapter === "gemini") setGeminiModels(r.models);
          })
          .catch(() => {});
      })
      .catch((e) => setScoutNote(`Add failed: ${String((e as Error).message ?? e)}`));
  }, []);

  const refreshMarkets = useCallback(() => {
    setMarketError(null);
    api.marketStatus()
      .then((m) => {
        setMarketStatus(m);
        setMarketProvider(m.source_name || "yahoo");
        setMarketRefreshMin(m.refresh_interval_min || 5);
      })
      .catch(() => setMarketStatus(null));
    api.marketIndices()
      .then((r) => setMarketIndices(r.data || []))
      .catch(() => setMarketIndices([]));
    api.marketQuotes()
      .then((r) => setMarketQuotes(r.data || []))
      .catch(() => setMarketQuotes([]));
  }, []);

  const saveMarketConfig = useCallback(() => {
    setMarketBusy(true);
    setMarketError(null);
    api.marketConfig({
      provider: marketProvider,
      refresh_interval_min: marketRefreshMin,
    })
      .then(() => { refreshMarkets(); setMarketTestNote("Settings saved."); })
      .catch((e) => setMarketError(String((e as Error).message ?? e)))
      .finally(() => setMarketBusy(false));
  }, [marketProvider, marketRefreshMin, refreshMarkets]);

  const testMarket = useCallback(() => {
    setMarketBusy(true);
    setMarketError(null);
    api.marketTest()
      .then((r) => {
        setMarketTestNote(r.ok
          ? `Connection OK (${r.provider}).`
          : `Connection failed (${r.provider}): ${r.error || "unknown"}`);
        refreshMarkets();
      })
      .catch((e) => setMarketError(String((e as Error).message ?? e)))
      .finally(() => setMarketBusy(false));
  }, [refreshMarkets]);

  const addWatchSymbol = useCallback(() => {
    const sym = watchDraft.trim().toUpperCase();
    if (!sym) return;
    setMarketBusy(true);
    setMarketError(null);
    api.marketWatchlistAdd(sym)
      .then(() => { setWatchDraft(""); refreshMarkets(); })
      .catch((e) => setMarketError(String((e as Error).message ?? e)))
      .finally(() => setMarketBusy(false));
  }, [watchDraft, refreshMarkets]);

  const removeWatchSymbol = useCallback((symbol: string) => {
    setMarketBusy(true);
    setMarketError(null);
    api.marketWatchlistRemove(symbol)
      .then(() => refreshMarkets())
      .catch((e) => setMarketError(String((e as Error).message ?? e)))
      .finally(() => setMarketBusy(false));
  }, [refreshMarkets]);

  useEffect(() => {
    if (!settingsOpen) return;
    api.listCloudApprovals(20)
      .then((r) => { setApprovals(r.approvals); setApprovalsError(null); })
      .catch((e) => setApprovalsError(String(e.message ?? e)));
    api.listKeys()
      .then((r) => { setKeyTargets(r.targets); setKeysError(null); })
      .catch((e) => setKeysError(String(e.message ?? e)));
    api.routerStatus()
      .then((r) => {
        setRouterPolicy(r.policy);
        setRouterUsage(r.usage);
        setRouterError(null);
      })
      .catch((e) => setRouterError(String(e.message ?? e)));
    refreshMarkets();
    refreshModelHealth();
    refreshScout();
  }, [settingsOpen, refreshMarkets, refreshModelHealth, refreshScout]);

  const saveKey = useCallback((adapter: string) => {
    const value = (keyDrafts[adapter] ?? "").trim();
    if (value.length < 8) return;
    setKeyBusy(adapter);
    setKeysError(null);
    api.storeKey(adapter, value)
      .then(() => {
        setKeyDrafts((d) => ({ ...d, [adapter]: "" }));
        setKeySavedNote(`${adapter} key stored in Windows Credential Manager`);
        setTimeout(() => setKeySavedNote(null), 2500);
        return api.listKeys().then((r) => setKeyTargets(r.targets));
      })
      .catch((e) => setKeysError(String(e.message ?? e)))
      .finally(() => setKeyBusy(null));
  }, [keyDrafts]);

  const removeKey = useCallback((adapter: string) => {
    setKeyBusy(adapter);
    setKeysError(null);
    api.deleteKey(adapter)
      .then(() => api.listKeys().then((r) => setKeyTargets(r.targets)))
      .catch((e) => setKeysError(String(e.message ?? e)))
      .finally(() => setKeyBusy(null));
  }, []);

  const saveRouterPolicy = useCallback(() => {
    if (!routerPolicy) return;
    setRouterError(null);
    api.setRouterPolicy({
      cloud_enabled: routerPolicy.cloud_enabled,
      cloud_target_pct: routerPolicy.cloud_target_pct,
      cloud_monthly_budget_usd: routerPolicy.monthly_budget_usd,
    })
      .then(() => { setRouterSaved(true); setTimeout(() => setRouterSaved(false), 1200); })
      .catch((e) => setRouterError(String(e.message ?? e)));
  }, [routerPolicy]);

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

  const refreshKnowledge = useCallback(() => {
    api.listIngestSources()
      .then(async ({ sources }) => {
        setKnowledgeSources(sources);
        const entries = await Promise.all(sources.map(async (source) => {
          const status = await api.getIngestStatus(source.id);
          return [source.id, status.stats] as const;
        }));
        setKnowledgeStats(Object.fromEntries(entries));
      })
      .catch((e) => setKnowledgeError(String((e as Error).message ?? e)));
  }, []);

  const openKnowledge = useCallback(() => {
    setKnowledgeError(null);
    setKnowledgeNotice(null);
    setKnowledgePath("");
    refreshKnowledge();
    setKnowledgeOpen(true);
  }, [refreshKnowledge]);

  const addKnowledgeSource = useCallback(async () => {
    const path = knowledgePath.trim();
    if (!path) return;
    const overlap = knowledgeSources.find((source) => pathsOverlap(source.root, path));
    if (overlap) {
      setKnowledgeError(
        `This folder overlaps an indexed folder: ${overlap.root}. Remove the overlapping folder first, or index only the parent folder.`,
      );
      setKnowledgeNotice(null);
      return;
    }
    setKnowledgeBusy(true);
    setKnowledgeError(null);
    try {
      await api.addScopeRoot(path);
      await api.addIngestSource(path);
      setKnowledgePath("");
      setKnowledgeNotice("Folder added. Select Index to build its local search index.");
      refreshKnowledge();
    } catch (e) {
      setKnowledgeError(String((e as Error).message ?? e));
    } finally {
      setKnowledgeBusy(false);
    }
  }, [knowledgePath, knowledgeSources, refreshKnowledge]);

  const browseKnowledge = useCallback(async () => {
    const picked = await api.selectFolder();
    if (picked) setKnowledgePath(picked);
  }, []);

  const scanKnowledgeSource = useCallback(async (sourceId: string) => {
    setKnowledgeBusy(true);
    setKnowledgeError(null);
    try {
      const result = await api.scanIngestSource(sourceId);
      setKnowledgeNotice(
        `Scan found ${result.scanned} documents; ${result.changed} changed, ${result.removed} removed.`,
      );
    } catch (e) {
      setKnowledgeError(String((e as Error).message ?? e));
    } finally {
      setKnowledgeBusy(false);
    }
  }, []);

  const indexKnowledgeSource = useCallback(async (sourceId: string) => {
    setKnowledgeBusy(true);
    setKnowledgeError(null);
    setKnowledgeProgress({ sourceId, status: "running", phase: "starting" });
    let finished = false;
    const pollProgress = async () => {
      while (!finished) {
        try {
          const snapshot = await api.getIngestProgress(sourceId);
          if (!finished) setKnowledgeProgress({ sourceId, ...snapshot.progress });
        } catch { /* index request will report terminal failure */ }
        await new Promise((resolve) => window.setTimeout(resolve, 1200));
      }
    };
    const poller = pollProgress();
    try {
      const result = await api.indexIngestSource(sourceId);
      setKnowledgeNotice(
        result.progress.cancelled
          ? `Indexing stopped safely after ${result.progress.indexed} files.`
          : `Index updated: ${result.progress.indexed} indexed, ${result.progress.changed} changed, ${result.progress.removed} removed.`,
      );
      refreshKnowledge();
    } catch (e) {
      setKnowledgeError(String((e as Error).message ?? e));
    } finally {
      finished = true;
      await poller;
      setKnowledgeProgress(null);
      setKnowledgeBusy(false);
    }
  }, [refreshKnowledge]);

  const cancelKnowledgeIndex = useCallback(async () => {
    if (!knowledgeProgress) return;
    try {
      await api.cancelIngestSource(knowledgeProgress.sourceId);
      setKnowledgeProgress((current) => current ? { ...current, cancel_requested: true } : current);
    } catch (e) {
      setKnowledgeError(String((e as Error).message ?? e));
    }
  }, [knowledgeProgress]);

  const removeKnowledgeSource = useCallback(async (sourceId: string) => {
    setKnowledgeBusy(true);
    setKnowledgeError(null);
    try {
      await api.deleteIngestSource(sourceId);
      setKnowledgeNotice("Folder removed from the knowledge base.");
      refreshKnowledge();
    } catch (e) {
      setKnowledgeError(String((e as Error).message ?? e));
    } finally {
      setKnowledgeBusy(false);
    }
  }, [refreshKnowledge]);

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

  const completeFirstRun = useCallback(() => {
    api.setSetting("first_run_completed", new Date().toISOString())
      .then(() => setFirstRunOpen(false))
      .catch((e) => setError(String((e as Error)?.message ?? e)));
  }, []);

  const saveChatSettings = useCallback(() => {
    Promise.all([
      api.setSetting("ollama_keep_alive", keepAlive || "30m"),
      api.setSetting("ollama_prompt_prefix", promptPrefix || ""),
    ]).then(() => { setSettingsSaved(true); setTimeout(() => setSettingsSaved(false), 1200); })
      .catch((e) => setError(String((e as Error)?.message ?? e)));
  }, [keepAlive, promptPrefix]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
  }, [theme]);

  const changeTheme = useCallback((next: "dark" | "light") => {
    setTheme(next);
    localStorage.setItem("agentsys_theme", next);
    api.setSetting("theme", next).catch((e) => setError(String((e as Error)?.message ?? e)));
  }, []);

  const changeFileWriteMode = useCallback((next: "off" | "approve" | "auto") => {
    setFileWriteMode(next);
    setScopeError(null);
    api.setScopeWriteMode(next)
      .then((r) => setFileWriteMode(r.write_mode))
      .catch((e) => setScopeError(String((e as Error)?.message ?? e)));
  }, []);


  const copyToken = useCallback(() => {
    const token = getToken();
    if (!token) return;
    navigator.clipboard?.writeText(token)
      .then(() => { setTokenCopied(true); setTimeout(() => setTokenCopied(false), 1200); })
      .catch(() => undefined);
  }, []);

  return (
    <div className="app">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        ollamaVersion={ollamaVersion}
        appVersion={appVersion}
        scopeCount={scopeRoots.length}
        knowledgeCount={knowledgeSources.length}
        reminderCount={reminders.filter((r) => r.active).length}
        onSelect={openConversation}
        onNewChat={newChat}
        onDelete={deleteConversation}
        onExport={exportConversation}
        onCopy={copyConversation}
        onRename={renameConversation}
        onOpenFolders={openScope}
        onOpenKnowledge={openKnowledge}
        onOpenReminders={() => setRemindersOpen(true)}
      />
      <main className="main">
        <header className="topbar">
          <div className="model-picker">
            <select value={model} onChange={(e) => setModel(e.target.value)}
              disabled={localModels.length === 0 && cloudModels.length === 0} aria-label="Chat model">
              {localModels.length > 0 && (<optgroup label="Local (Ollama)">{localModels.map((m) => (<option key={m.name} value={m.name}>{m.name}</option>))}</optgroup>)}
              {cloudModels.length > 0 && (<optgroup label="Cloud (approval required)">{cloudModels.map((m) => (<option key={m.name} value={m.name}>{m.name}</option>))}</optgroup>)}
              {openaiModels.length > 0 && (<optgroup label="OpenAI (approval required)">{openaiModels.map((m) => (<option key={m} value={m}>{m}</option>))}</optgroup>)}
              {anthropicModels.length > 0 && (<optgroup label="Anthropic (approval required)">{anthropicModels.map((m) => (<option key={m} value={m}>{m}</option>))}</optgroup>)}
              {geminiModels.length > 0 && (<optgroup label="Gemini (approval required)">{geminiModels.map((m) => (<option key={m} value={m}>{m}</option>))}</optgroup>)}
            </select>
          </div>
          <button type="button" className={`scope-btn ${pendingFileApprovals > 0 ? "web-btn on" : ""}`} onClick={() => setFileQueueOpen(true)}>
            File Approvals{pendingFileApprovals > 0 ? ` (${pendingFileApprovals})` : ""}
          </button>
          <button type="button" className={`web-btn ${webEnabled ? "on" : ""}`} onClick={openWeb}>
            {webEnabled ? "Web ON" : "Web OFF"}
          </button>
          <button type="button" className="scope-btn" onClick={openMemory} disabled={!activeId}>Memory</button>
          <button type="button" className="scope-btn" onClick={openRuntime}>Runtime</button>
          <button type="button" className="scope-btn" onClick={() => setSettingsOpen(true)}>{"⚙"} Settings</button>
        </header>
        <div
          className="scroll"
          ref={scrollRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
          }}
        >
          <MessageList messages={messages} streaming={streaming} error={error} onRegenerate={regenerate} />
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
                AgentSys can inspect folders you add here. Reads are available in chat; file changes follow the write permission selected in Settings.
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
                <button type="button" onClick={browseScope} title="Browse for a folder"></button>
                <button type="button" onClick={addScope} disabled={!scopePath.trim()}>Add</button>
              </div>
              {scopeError && <div className="modal-error">⚠ {scopeError}</div>}
            </div>
          </div>
        )}
        {knowledgeOpen && (
          <div className="modal-overlay" onClick={() => setKnowledgeOpen(false)}>
            <div className="modal knowledge-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Knowledge base">
              <div className="modal-head">
                <h2>Knowledge base</h2>
                <button type="button" className="modal-close" onClick={() => setKnowledgeOpen(false)} aria-label="Close">×</button>
              </div>
              <div className="modal-body">
                <div className="scope-add">
                  <input
                    value={knowledgePath}
                    onChange={(e) => setKnowledgePath(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && addKnowledgeSource()}
                    placeholder="Folder to index"
                    spellCheck={false}
                  />
                  <button type="button" onClick={browseKnowledge} title="Browse for a folder"></button>
                  <button type="button" onClick={addKnowledgeSource} disabled={!knowledgePath.trim() || knowledgeBusy}>Add</button>
                </div>
                {knowledgeError && <div className="modal-error">⚠ {knowledgeError}</div>}
                {knowledgeNotice && <div className="knowledge-notice">{knowledgeNotice}</div>}
                {knowledgeProgress && <div className="knowledge-progress" role="status">
                  <div className="knowledge-progress-head">
                    <span>{knowledgeProgress.cancel_requested ? "Stopping after current batch…" : `Indexing: ${knowledgeProgress.indexed ?? 0}/${knowledgeProgress.total_files ?? "…"} files · ${knowledgeProgress.vectors_indexed ?? 0} vectors`}</span>
                    {!knowledgeProgress.cancel_requested && <button type="button" onClick={cancelKnowledgeIndex}>Stop</button>}
                  </div>
                  <progress max={Math.max(knowledgeProgress.total_files ?? 0, 1)} value={knowledgeProgress.indexed ?? 0} />
                  {knowledgeProgress.current_file && <small>{knowledgeProgress.phase}: {knowledgeProgress.current_file}</small>}
                </div>}
                <ul className="knowledge-list">
                  {knowledgeSources.length === 0 && <li className="scope-empty">No indexed folders yet.</li>}
                  {knowledgeSources.map((source) => {
                    const stats = knowledgeStats[source.id];
                    const overlapsAnother = knowledgeSources.some(
                      (other) => other.id !== source.id && pathsOverlap(other.root, source.root),
                    );
                    return (
                      <li key={source.id}>
                        <div className="knowledge-source">
                          <span className="scope-path">{source.root}</span>
                          <span className="knowledge-stats">
                            {stats ? `${stats.documents} docs · ${stats.chunks} chunks` : "Loading status..."}
                          </span>
                          {overlapsAnother && (
                            <span className="knowledge-warning">
                              Overlaps another indexed folder. Remove one to avoid duplicate results.
                            </span>
                          )}
                        </div>
                        <div className="knowledge-actions">
                          <button type="button" onClick={() => scanKnowledgeSource(source.id)} disabled={knowledgeBusy}>Scan</button>
                          <button type="button" onClick={() => indexKnowledgeSource(source.id)} disabled={knowledgeBusy}>Index</button>
                          <button type="button" className="knowledge-remove" onClick={() => removeKnowledgeSource(source.id)} disabled={knowledgeBusy}>Remove</button>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </div>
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
        {approvalOpen && (
          <div className="modal-overlay" onClick={() => dismissApproval()}>
            <div className="modal approval-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Cloud chat approval">
              <div className="modal-head">
                <h2>Cloud model approval</h2>
                <button type="button" className="modal-close" onClick={() => dismissApproval()} aria-label="Close">×</button>
              </div>
              <div className="modal-body">
                <p className="modal-sub">
                  {approvalPayload?.kind === "ollama-cloud"
                    ? "You are about to use an Ollama cloud model. Approving sends this request to the Ollama cloud service — no OpenAI request is made."
                    : approvalPayload?.kind === "agent-cloud"
                      ? approvalPayload.adapter === "gemini"
                        ? "The agent requested a Gemini call. Approving sends exactly one request with the previewed prompt — no other traffic."
                        : "The agent requested a cloud call. Approving sends exactly one request with the previewed prompt."
                      : approvalPayload?.adapter === "anthropic"
                        ? "You are about to use an Anthropic model. Approving sends exactly one request to Anthropic — no other traffic."
                        : approvalPayload?.adapter === "gemini"
                          ? "You are about to use a Gemini model. Approving sends exactly one request to Google Gemini — no other traffic."
                          : "You are about to use an OpenAI model. Approving sends exactly one request to OpenAI — no other traffic."}
                </p>
                {approvalPayload?.kind === "agent-cloud" && approvalExpiresAt !== null && (
                  <p className="modal-note">
                    Expires in {Math.max(0, Math.floor((approvalExpiresAt - nowTick / 1000) / 60))}:
                    {String(Math.max(0, Math.floor((approvalExpiresAt - nowTick / 1000) % 60))).padStart(2, "0")}
                  </p>
                )}
                <div className="approval-preview">
                  <div className="approval-preview-item">
                    <span className="approval-preview-label">Model</span>
                    <span className="approval-preview-value">{approvalPayload?.model ?? "—"}</span>
                  </div>
                  <div className="approval-preview-item">
                    <span className="approval-preview-label">Messages</span>
                    <span className="approval-preview-value">{approvalPayload?.messageCount ?? 0}</span>
                  </div>
                  {approvalPayload?.content && (
                    <div className="approval-preview-item">
                      <span className="approval-preview-label">Content</span>
                      <span className="approval-preview-value">{approvalPayload.content}</span>
                    </div>
                  )}
                </div>
                <p className="modal-note">Denied = zero cloud traffic. No request is sent.</p>
              </div>
              <div className="modal-foot">
                <button type="button" className="btn ghost" onClick={() => dismissApproval()}>Cancel</button>
                <button type="button" className="btn primary" onClick={approveCloudChat}>Approve</button>
              </div>
            </div>
          </div>
        )}
        {memoryOpen && memoryContext && (
          <MemoryPanel context={memoryContext} onDecision={decideMemory} onClose={() => setMemoryOpen(false)} />
        )}
        {remindersOpen && (
          <div className="modal-overlay" onClick={() => setRemindersOpen(false)}>
            <div className="modal reminders-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Reminders">
              <div className="modal-head">
                <h2>Reminders</h2>
                <button type="button" className="modal-close" onClick={() => setRemindersOpen(false)} aria-label="Close">×</button>
              </div>
              <div className="modal-body">
                <p className="modal-sub">Due reminders show a Windows notification every 30 seconds while the app is running.</p>
                <div className="reminder-add">
                  <input
                    type="text"
                    value={reminderInput.title}
                    onChange={(e) => setReminderInput({ ...reminderInput, title: e.target.value })}
                    placeholder="What should I remind you about?"
                  />
                  <input
                    type="datetime-local"
                    value={reminderInput.due_at}
                    onChange={(e) => setReminderInput({ ...reminderInput, due_at: e.target.value })}
                  />
                  <button type="button" className="btn primary" onClick={saveReminder} disabled={!reminderInput.title.trim() || !reminderInput.due_at}>Add</button>
                </div>
                {reminderError && <div className="modal-error">⚠ {reminderError}</div>}
                <ul className="reminder-list">
                  {reminders.length === 0 && <li className="reminder-empty">No reminders yet.</li>}
                  {reminders.map((r) => (
                    <li key={r.id} className={r.active ? "" : "inactive"}>
                      <input
                        type="checkbox"
                        checked={!!r.active}
                        onChange={() => toggleReminder(r.id)}
                        title={r.active ? "Deactivate" : "Activate"}
                      />
                      <span className="reminder-title">{r.title}</span>
                      <span className="reminder-due">{new Date(r.due_at * 1000).toLocaleString()}{r.notified_at ? " âœ“ notified" : ""}</span>
                      <button type="button" onClick={() => deleteReminder(r.id)} aria-label={`Delete ${r.title}`}>×</button>
                    </li>
                  ))}
                </ul>
                <div className="reminder-foot">
                  <button type="button" className="btn ghost" onClick={downloadIcs}>Download .ics (calendar)</button>
                </div>
              </div>
            </div>
          </div>
        )}
        {runtimeOpen && !runtimeDetail && (
          <div className="modal-overlay" onClick={() => setRuntimeOpen(false)}>
            <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Runtime runs">
              <div className="modal-head">
                <h2>Agent runs</h2>
                <button type="button" className="modal-close" onClick={() => setRuntimeOpen(false)} aria-label="Close">×</button>
              </div>
              <div className="modal-body">
                <p className="modal-sub">Durable run journal (Architecture v1.3.2 Â§4). Every state change and tool call is recorded.</p>
                {runtimeError && <div className="modal-error">⚠ {runtimeError}</div>}
                <ul className="runtime-run-list">
                  {runtimeRuns.length === 0 && <li className="runtime-empty">No runs yet.</li>}
                  {runtimeRuns.map((r) => (
                    <li key={r.id}>
                      <button type="button" className="runtime-run-link" onClick={() => refreshRunDetail(r.id)}>
                        <span className={`tl-state ${r.state}`}>{r.state}</span>
                        <span className="runtime-run-goal">{r.goal.length > 80 ? `${r.goal.slice(0, 80)}…` : r.goal}</span>
                        <span className="runtime-run-time">{new Date(r.started_at * 1000).toLocaleTimeString()}</span>
                      </button>
                    </li>
                  ))}
                </ul>
                <div className="modal-actions">
                  <button type="button" className="btn ghost" onClick={recoverRuns} disabled={runtimeBusy}>Recover stuck runs</button>
                </div>
              </div>
            </div>
          </div>
        )}
        {runtimeOpen && runtimeDetail && (
          <ActivityTimeline
            detail={runtimeDetail}
            busy={runtimeBusy}
            onClose={() => { setRuntimeOpen(false); setRuntimeDetail(null); }}
            onCancel={cancelRun}
            onRecover={recoverRuns}
            onRefresh={refreshRunDetail}
          />
        )}
        <FileWriteApprovals
          open={fileQueueOpen}
          onClose={() => setFileQueueOpen(false)}
          onPendingChange={setPendingFileApprovals}
        />
        {settingsOpen && (
          <div className="modal-overlay" onClick={() => setSettingsOpen(false)}>
            <div className="modal settings-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Settings">
              <div className="modal-head">
                <h2>Settings</h2>
                <button type="button" className="modal-close" onClick={() => setSettingsOpen(false)} aria-label="Close">×</button>
              </div>
              <div className="modal-body">
                <p className="modal-sub">Appearance, file access permissions, local API, Ollama chat defaults, cloud keys, routing, and audit.</p>
                <div className="settings-section" style={{ marginTop: 0, borderTop: "none", paddingTop: 0 }}>
                  <h3>Appearance &amp; File Access</h3>
                  <div className="settings-row">
                    <span>Theme</span>
                    <div className="theme-switch-group">
                      <button
                        type="button"
                        className={`btn ${theme === "dark" ? "primary" : "ghost"}`}
                        onClick={() => changeTheme("dark")}
                      >
                        Dark
                      </button>
                      <button
                        type="button"
                        className={`btn ${theme === "light" ? "primary" : "ghost"}`}
                        onClick={() => changeTheme("light")}
                      >
                        Light
                      </button>
                    </div>
                  </div>
                  <label className="settings-field">
                    <span>Approved folders file access (read / write / update)</span>
                    <select
                      value={fileWriteMode}
                      onChange={(e) => changeFileWriteMode(e.target.value as "off" | "approve" | "auto")}
                    >
                      <option value="approve">Read, Write &amp; Update (prompt with diff preview)</option>
                      <option value="auto">Read, Write &amp; Update (auto-allow inside approved folders)</option>
                      <option value="off">Read-only (no file writes)</option>
                    </select>
                  </label>
                </div>
                <div className="settings-row"><span>API URL</span><code>{API_BASE}</code></div>
                <div className="settings-row"><span>API token</span><code>{getToken() ? "••••••••••••" : "not set"}</code></div>
                <div className="modal-actions">
                  <button type="button" className="btn ghost" onClick={copyToken}>{tokenCopied ? "Copied" : "Copy token"}</button>
                  <button type="button" className="btn primary" onClick={() => { const token = getToken(); if (token) window.open(`${window.location.origin}/?token=${encodeURIComponent(token)}`, "_blank"); }}>Open with token</button>
                </div>
                <div className="settings-section">
                  <h3>Local chat (Ollama)</h3>
                  <label className="settings-field"><span>Keep-alive</span>
                    <input value={keepAlive} onChange={(e) => setKeepAlive(e.target.value)} placeholder="30m" spellCheck={false} />
                  </label>
                  <label className="settings-field"><span>Stable prompt prefix (prepended to chat/system context)</span>
                    <textarea value={promptPrefix} onChange={(e) => setPromptPrefix(e.target.value)} rows={4} placeholder="Optional stable system/prefix text to improve prompt reuse..." />
                  </label>
                  <div className="modal-actions"><button type="button" className="btn primary" onClick={saveChatSettings}>{settingsSaved ? "Saved" : "Save chat settings"}</button></div>
                  <p className="modal-note">Applies to local Ollama streaming chat/agent turns. Keep-alive and a stable prefix can improve warm-model and prefix-reuse behavior (observe TTFT in message stats).</p>
                </div>
                <div className="settings-section">
                  <h3>Cloud keys</h3>
                  <p className="modal-note">Keys are stored in Windows Credential Manager and never shown, logged, or sent anywhere except the chosen provider on an approved request. Local-first: with routing below at 0%, cloud is never used automatically.</p>
                  {keysError && <div className="modal-error">⚠ {keysError}</div>}
                  {keySavedNote && <p className="modal-note">{keySavedNote}</p>}
                  {keyTargets.map((t) => (
                    <div className="settings-key-row" key={t.adapter}>
                      <span className={`key-badge ${t.configured ? "on" : "off"}`}>
                        {t.configured ? "configured" : "not set"}
                      </span>
                      <strong>{t.adapter}</strong>
                      <input
                        type="password"
                        value={keyDrafts[t.adapter] ?? ""}
                        onChange={(e) => setKeyDrafts((d) => ({ ...d, [t.adapter]: e.target.value }))}
                        placeholder={t.configured ? "replace key…" : `paste ${t.adapter} API key…`}
                        spellCheck={false}
                        autoComplete="off"
                      />
                      <button type="button" className="btn primary" disabled={keyBusy === t.adapter || (keyDrafts[t.adapter] ?? "").trim().length < 8}
                        onClick={() => saveKey(t.adapter)}>
                        {keyBusy === t.adapter ? "Saving…" : "Save"}
                      </button>
                      <button type="button" className="btn ghost" disabled={keyBusy === t.adapter || !t.configured}
                        onClick={() => removeKey(t.adapter)}>
                        Remove
                      </button>
                    </div>
                  ))}
                </div>
                <div className="settings-section">
                  <h3>Cloud routing</h3>
                  {routerError && <div className="modal-error">⚠ {routerError}</div>}
                  {routerPolicy && (
                    <>
                      <label className="settings-field settings-toggle">
                        <input type="checkbox" checked={routerPolicy.cloud_enabled}
                          onChange={(e) => setRouterPolicy((p) => p ? { ...p, cloud_enabled: e.target.checked } : p)} />
                        <span>Allow automatic cloud routing (OFF = local Ollama only)</span>
                      </label>
                      <label className="settings-field"><span>Cloud target share % (0–100; target, not guarantee)</span>
                        <input type="number" min={0} max={100} value={routerPolicy.cloud_target_pct}
                          onChange={(e) => setRouterPolicy((p) => p ? { ...p, cloud_target_pct: Math.max(0, Math.min(100, Number(e.target.value) || 0)) } : p)} />
                      </label>
                      <label className="settings-field"><span>Monthly budget (USD, 0 = no gate)</span>
                        <input type="number" min={0} step="0.5" value={routerPolicy.monthly_budget_usd}
                          onChange={(e) => setRouterPolicy((p) => p ? { ...p, monthly_budget_usd: Math.max(0, Number(e.target.value) || 0) } : p)} />
                      </label>
                      {routerUsage && (
                        <p className="modal-note">
                          This month: {routerUsage.requests} requests ({routerUsage.cloud_requests} cloud) —
                          estimated cost ${routerUsage.cost_usd_estimate.toFixed(4)} (estimate, not a bill).
                        </p>
                      )}
                      <div className="modal-actions">
                        <button type="button" className="btn primary" onClick={saveRouterPolicy}>{routerSaved ? "Saved" : "Save routing policy"}</button>
                      </div>
                    </>
                  )}
                </div>
                <div className="settings-section">
                  <h3>Markets</h3>
                  {marketStatus ? (
                    <>
                      <p className="modal-note">{marketStatus.message}</p>
                      <p className="modal-note">
                        Session: {marketStatus.market_session_open ? "open (09:15–15:15 IST)" : "closed / after hours"}
                        {" · "}Provider order: {(marketStatus.provider_order || []).join(" → ")}
                      </p>
                      <label className="modal-field">
                        Provider
                        <select
                          value={marketProvider}
                          onChange={(e) => setMarketProvider(e.target.value)}
                          disabled={marketBusy}
                        >
                          <option value="yahoo">Yahoo (default, delayed)</option>
                          <option value="bharat">Bharat API (key later)</option>
                          <option value="nse">NSE (official, pending)</option>
                        </select>
                      </label>
                      <label className="modal-field">
                        Refresh interval (minutes)
                        <input
                          type="number"
                          min={1}
                          max={120}
                          value={marketRefreshMin}
                          onChange={(e) => setMarketRefreshMin(Number(e.target.value) || 5)}
                          disabled={marketBusy}
                        />
                      </label>
                      <div className="modal-actions">
                        <button type="button" className="btn primary" onClick={saveMarketConfig} disabled={marketBusy}>
                          Save market settings
                        </button>
                        <button type="button" className="btn" onClick={testMarket} disabled={marketBusy}>
                          Test connection
                        </button>
                        <button type="button" className="btn" onClick={refreshMarkets} disabled={marketBusy}>
                          Refresh quotes
                        </button>
                      </div>
                      {marketTestNote && <p className="modal-note">{marketTestNote}</p>}
                      {marketError && <div className="modal-error">⚠ {marketError}</div>}
                      <h4>Indices (NIFTY / SENSEX)</h4>
                      {marketIndices.length === 0 ? (
                        <p className="modal-note">No index quotes yet (provider not ready or offline).</p>
                      ) : (
                        <ul className="modal-list">
                          {marketIndices.map((q) => (
                            <li key={q.symbol}>
                              <strong>{q.index || q.symbol}</strong>
                              {" "}{q.last == null ? "—" : q.last.toLocaleString()}
                              {" "}<span className="audit-status">{q.freshness}</span>
                              {" "}<span className="audit-time">{new Date(q.as_of).toLocaleString()}</span>
                              {" "}via {q.source}
                            </li>
                          ))}
                        </ul>
                      )}
                      <h4>Watchlist</h4>
                      <div className="modal-actions">
                        <input
                          type="text"
                          placeholder="Symbol e.g. RELIANCE.NS"
                          value={watchDraft}
                          onChange={(e) => setWatchDraft(e.target.value)}
                          disabled={marketBusy}
                        />
                        <button type="button" className="btn" onClick={addWatchSymbol} disabled={marketBusy || !watchDraft.trim()}>
                          Add
                        </button>
                      </div>
                      {(marketStatus.watchlist || []).length === 0 ? (
                        <p className="modal-note">Watchlist empty. Add NSE Yahoo symbols like TCS.NS.</p>
                      ) : (
                        <ul className="modal-list">
                          {(marketStatus.watchlist || []).map((sym) => {
                            const q = marketQuotes.find((row) => row.symbol.toUpperCase() === sym);
                            return (
                              <li key={sym}>
                                <strong>{sym}</strong>
                                {" "}{q?.last == null ? "—" : q.last.toLocaleString()}
                                {q ? <> {" "}<span className="audit-status">{q.freshness}</span></> : null}
                                {" "}
                                <button type="button" className="btn" onClick={() => removeWatchSymbol(sym)} disabled={marketBusy}>
                                  Remove
                                </button>
                              </li>
                            );
                          })}
                        </ul>
                      )}
                      <ul className="modal-list">
                        {marketStatus.open_items.map((item) => <li key={item}>{item}</li>)}
                      </ul>
                    </>
                  ) : (
                    <p className="modal-note">Market workspace status unavailable (backend offline?).</p>
                  )}
                </div>
                <div className="settings-section">
                  <h3>Model health &amp; discovery</h3>
                  <p className="modal-note">
                    The doctor live-probes every pinned cloud model with a one-token
                    request (runs at startup and every 6h). The scout lists each
                    configured provider&apos;s catalog — chat adapters plus
                    scout-only providers (Mistral, Groq, NVIDIA, Cohere, Tencent)
                    — and offers models you haven&apos;t pinned yet. Adding a chat
                    adapter model still goes through the normal cloud-approval
                    flow; scout-only providers are for discovery and health
                    tracking.
                  </p>
                  <div className="modal-actions">
                    <button type="button" className="btn" onClick={runDoctor} disabled={doctorBusy || healthProbing}>
                      {doctorBusy || healthProbing ? "Probing…" : "Probe cloud models"}
                    </button>
                    <button type="button" className="btn" onClick={runScout} disabled={scoutBusy}>
                      {scoutBusy ? "Scanning…" : "Scan for new models"}
                    </button>
                  </div>
                  {doctorNote && <p className="modal-note">{doctorNote}</p>}
                  {scoutNote && <p className="modal-note">{scoutNote}</p>}
                  {modelHealth && Object.keys(modelHealth).length > 0 && (
                    <>
                      <h4>Pinned cloud models</h4>
                      <ul className="modal-list">
                        {Object.entries(modelHealth).map(([key, h]) => (
                          <li key={key}>
                            <strong>{key}</strong>
                            {" "}<span className={`audit-status ${h.state === "ok" ? "used" : h.state === "failed" ? "expired" : ""}`}>
                              {h.state}{h.detail ? ` (${h.detail})` : ""}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                  {modelHealth !== null && Object.keys(modelHealth).length === 0 && (
                    <p className="modal-note">No cloud models probed yet — configure a cloud key, pin models, then run the doctor.</p>
                  )}
                  {scoutReport && (
                    <>
                      <h4>Scout results</h4>
                      {scoutReport.providers && (
                        <p className="modal-note">
                          {Object.entries(scoutReport.providers)
                            .map(([n, s]) => `${n}: ${s.ok ? `${s.count} models` : `unavailable${s.error ? ` (${s.error})` : ""}`}`)
                            .join(" · ")}
                        </p>
                      )}
                      {(scoutReport.candidates || []).length === 0 ? (
                        <p className="modal-note">No unpinned models found.</p>
                      ) : (
                        <ul className="modal-list">
                          {(scoutReport.candidates || []).map((c) => {
                            const probe = c.probe;
                            return (
                              <li key={c.key}>
                                <strong>{c.adapter}/{c.model}</strong>
                                {" "}<span className="audit-status">
                                  {probe?.ok === true ? "probe ok" : probe?.ok === false ? "probe failed" : "unprobed"}
                                </span>
                                {probe?.error ? <span className="modal-note"> {probe.error}</span> : null}
                                {" "}
                                <button
                                  type="button"
                                  className="btn"
                                  disabled={!!scoutAdded[c.key]}
                                  onClick={() => addScoutModel(c.adapter, c.model, c.key)}
                                >
                                  {scoutAdded[c.key] ? "Added" : "Add"}
                                </button>
                              </li>
                            );
                          })}
                        </ul>
                      )}
                    </>
                  )}
                </div>
                <div className="settings-section">
                  <h3>Cloud approvals</h3>
                  {approvalsError && <div className="modal-error">⚠ {approvalsError}</div>}
                  {approvals.length === 0 && <p className="modal-note">No cloud approvals yet.</p>}
                  <ul className="approval-audit">
                    {approvals.map((a) => (
                      <li key={a.id}>
                        <span className={`audit-status ${a.status}`}>{a.status}</span>
                        <span className="audit-model">{a.adapter}/{a.model}</span>
                        <span className="audit-time">{new Date(a.created_at * 1000).toLocaleString()}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
        {firstRunOpen && (
          <div className="modal-overlay">
            <div className="modal" role="dialog" aria-label="Welcome to AgentSys">
              <div className="modal-head">
                <h2>Welcome to AgentSys</h2>
              </div>
              <div className="modal-body">
                <p className="modal-sub">
                  A local-first Windows assistant. Chat stays on this PC via Ollama
                  unless you explicitly choose a cloud model or enable web search.
                </p>
                <ul className="modal-list">
                  <li>Ollama must be running; AgentSys never starts or bundles models.</li>
                  <li>File tools are read-only and limited to folders you approve.</li>
                  <li>Web search is OFF by default; nothing leaves the machine until you enable it.</li>
                  <li>Cloud models require per-request approval; API keys stay in Windows Credential Manager.</li>
                </ul>
                <div className="modal-actions">
                  <button type="button" className="btn ghost" onClick={() => { setFirstRunOpen(false); openScope(); }}>Folders</button>
                  <button type="button" className="btn ghost" onClick={() => { setFirstRunOpen(false); openWeb(); }}>Web privacy</button>
                  <button type="button" className="btn primary" onClick={completeFirstRun}>Get started</button>
                </div>
              </div>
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



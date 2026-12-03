function formatAgentHeaderTimestamp(ts?: number): string {
  const d = ts ? new Date(ts * 1000) : new Date();
  const p = (n: number) => String(n).padStart(2, "0");
  let h = d.getHours();
  const ap = h >= 12 ? "PM" : "AM";
  h = h % 12 || 12;
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(h)}:${p(d.getMinutes())}:${p(d.getSeconds())} ${ap}`;
}
import { useState } from "react";
import type { Message, ToolStep } from "../types";
import { Markdown } from "./Markdown";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const doCopy = () => {
    const mark = () => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1200);
    };
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(text).then(mark).catch(() => fallbackCopy(text, mark));
    } else {
      fallbackCopy(text, mark);
    }
  };
  return (
    <button type="button" className="msg-copy" onClick={doCopy} aria-label="Copy message">
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

function fallbackCopy(text: string, done: () => void) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand("copy");
    done();
  } catch {
    /* clipboard unavailable */
  }
  ta.remove();
}

function Stats({ message }: { message: Message }) {
  const s = message.stats;
  if (!s || message.role !== "assistant") return null;
  const bits: string[] = [];
  if (typeof s.first_token_s === "number") bits.push(`TTFT ${s.first_token_s.toFixed(2)}s`);
  if (s.tokens_per_s) bits.push(`${s.tokens_per_s.toFixed(1)} tok/s`);
  if (s.elapsed_s) bits.push(`${s.elapsed_s.toFixed(2)}s`);
  if (s.output_tokens) bits.push(`${s.output_tokens} out`);
  if (s.prompt_tokens) bits.push(`${s.prompt_tokens} prompt`);
  if (s.cloud) bits.push(`cloud${s.adapter ? `:${s.adapter}` : ""}`);
  if (!bits.length) return null;
  return (
    <div className="msg-stats">
      {bits.join(" · ")}
      {s.stopped ? " · stopped" : ""}
    </div>
  );
}

function formatStamp(epochSeconds: number): string {
  return new Date(epochSeconds * 1000).toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function ToolChips({ steps }: { steps?: ToolStep[] }) {
  if (!steps?.length) return null;
  return (
    <div className="tool-chips">
      {steps.map((s, i) => (
        <span
          key={i}
          className={`tool-chip ${s.ok === false ? "fail" : ""}`}
          title={`${s.name}(${JSON.stringify(s.args ?? {})})${s.summary ? `\n→ ${s.summary}` : ""}`}
        >
          🔧 {s.name}
          {s.ok === false ? " ✗" : s.duration_ms ? ` ✓ ${s.duration_ms}ms` : ""}
        </span>
      ))}
    </div>
  );
}

export function MessageList({
  messages,
  streaming,
  error,
  onRegenerate,
}: {
  messages: Message[];
  streaming: boolean;
  error: string | null;
  onRegenerate?: (assistantMessageId: string) => void;
}) {
  if (messages.length === 0 && !streaming) {
    return (
      <div className="empty-state">
        <h1>How can I help today?</h1>
        <p>Runs locally via Ollama by default — nothing leaves this machine unless you explicitly use a cloud/web feature.</p>
        <p className="empty-sub">Streaming chat, history, markdown/code copy, export, and approved read-only tools are available.</p>
      </div>
    );
  }
  const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant" && !m.id.startsWith("local-"));
  return (
    <div className="messages">
      {messages.map((m) => (
        <div key={m.id} className={`msg ${m.role}`}>
          {m.role === "assistant" && <ToolChips steps={m.steps} />}
          {m.role === "assistant" && (
            <div className="msg-head agent-response-head">
              <span className="agent-badge-label">AGENT</span>
              <span className="agent-badge-model">
                ({m.model || "local"} {m.stats?.cloud ? `(Cloud: ${m.stats?.adapter || "provider"})` : "(Ollama discovered)"})
              </span>
              <span className="agent-badge-time">{formatAgentHeaderTimestamp(m.created_at)}</span>
            </div>
          )}
              <div className="msg-body">
            {m.role === "assistant" ? <Markdown text={m.content} /> : m.content}
            {m.content && <CopyButton text={m.content} />}
            {m.role === "assistant" && onRegenerate && !streaming && lastAssistant?.id === m.id && (
              <button type="button" className="msg-copy msg-regenerate" onClick={() => onRegenerate(m.id)} aria-label="Regenerate response">
                Regenerate
              </button>
            )}
          </div>
          <Stats message={m} />
          <div className="msg-stamp" title={m.created_at_utc ? `UTC ${m.created_at_utc}` : undefined}>
            {formatStamp(m.created_at)}{m.created_at_utc ? ` · UTC ${m.created_at_utc.slice(11, 16)}` : ""}
          </div>
        </div>
      ))}
      {streaming && <div className="typing-cursor" aria-hidden="true" />}
      {error && <div className="stream-error">⚠ {error}</div>}
    </div>
  );
}

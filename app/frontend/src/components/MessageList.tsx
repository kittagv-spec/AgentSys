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
    // Clipboard API first; hidden-textarea fallback for restricted contexts.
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
  if (s.tokens_per_s) bits.push(`${s.tokens_per_s.toFixed(1)} tok/s`);
  if (s.elapsed_s) bits.push(`${s.elapsed_s.toFixed(1)}s`);
  if (s.output_tokens) bits.push(`${s.output_tokens} tokens`);
  if (!bits.length) return null;
  return (
    <div className="msg-stats">
      {bits.join(" · ")}
      {s.stopped ? " · stopped" : ""}
    </div>
  );
}

/** Local date + time, e.g. "13 Nov 2026, 09:41 PM". */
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
}: {
  messages: Message[];
  streaming: boolean;
  error: string | null;
}) {
  if (messages.length === 0 && !streaming) {
    return (
      <div className="empty-state">
        <h1>How can I help today?</h1>
        <p>Runs entirely on your machine via Ollama — nothing leaves it unless a cloud model is selected.</p>
        <p className="empty-sub">The agent can check the time and list or read files in approved folders (read-only).</p>
      </div>
    );
  }
  return (
    <div className="messages">
      {messages.map((m) => (
        <div key={m.id} className={`msg ${m.role}`}>
          {m.role === "assistant" && <ToolChips steps={m.steps} />}
          <div className="msg-body">
            {m.role === "assistant" ? <Markdown text={m.content} /> : m.content}
            {m.content && <CopyButton text={m.content} />}
          </div>
          <Stats message={m} />
          <div className="msg-stamp">{formatStamp(m.created_at)}</div>
        </div>
      ))}
      {streaming && <div className="typing-cursor" aria-hidden="true" />}
      {error && <div className="stream-error">⚠ {error}</div>}
    </div>
  );
}

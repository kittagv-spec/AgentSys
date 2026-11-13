import { useEffect, useRef, useState } from "react";

export function Composer({
  disabled,
  streaming,
  onSend,
  onStop,
}: {
  disabled: boolean;
  streaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled || streaming) return;
    onSend(trimmed);
    setText("");
  };

  return (
    <div className="composer">
      <div className="composer-box">
        <textarea
          ref={ref}
          rows={1}
          value={text}
          placeholder={disabled ? "Select a model to start…" : "Message AgentSys…"}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
        />
        {streaming ? (
          <button type="button" className="send stop" onClick={onStop} aria-label="Stop generating">
            <span className="stop-icon">■</span> Stop
          </button>
        ) : (
          <button
            type="button"
            className="send"
            onClick={submit}
            disabled={disabled || !text.trim()}
            aria-label="Send message"
          >
            ↑
          </button>
        )}
      </div>
      <div className="composer-hint">
        Enter to send · Shift+Enter for a new line · agent can read approved folders (read-only, max 6 tool steps)
      </div>
    </div>
  );
}

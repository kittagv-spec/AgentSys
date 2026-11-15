import type { ConversationSummary } from "../types";

function relativeTime(ts: number): string {
  const diff = (Date.now() - ts) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export function Sidebar({
  conversations,
  activeId,
  ollamaVersion,
  onSelect,
  onNewChat,
  onDelete,
  onExport,
  onRename,
}: {
  conversations: ConversationSummary[];
  activeId: string | null;
  ollamaVersion: string | null;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onDelete: (id: string) => void;
  onExport: (id: string) => void;
  onRename: (id: string, title: string) => void;
}) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span className="brand-mark">◆</span> AgentSys
      </div>
      <button type="button" className="new-chat" onClick={onNewChat}>
        <span className="plus">+</span> New chat
      </button>
      <nav className="conversation-list">
        {conversations.length === 0 && (
          <p className="empty-note">No conversations yet.</p>
        )}
        {conversations.map((c) => (
          <div
            key={c.id}
            className={`conversation ${c.id === activeId ? "active" : ""}`}
            onClick={() => onSelect(c.id)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === "Enter" && onSelect(c.id)}
          >
            <div className="conversation-title" title={c.title}>{c.title}</div>
            <div className="conversation-meta" title={c.updated_at_utc ? `UTC ${c.updated_at_utc}` : undefined}>
              {relativeTime(c.updated_at * 1000)}
            </div>
            <button
              type="button"
              className="conversation-export"
              aria-label="Rename conversation"
              title="Rename"
              onClick={(e) => {
                e.stopPropagation();
                const next = window.prompt("Rename conversation", c.title);
                if (next && next.trim() && next.trim() !== c.title) onRename(c.id, next.trim());
              }}
            >
              ✎
            </button>
            <button
              type="button"
              className="conversation-export"
              aria-label="Export conversation"
              title="Export as Markdown"
              onClick={(e) => {
                e.stopPropagation();
                onExport(c.id);
              }}
            >
              ⭳
            </button>
            <button
              type="button"
              className="conversation-delete"
              aria-label="Delete conversation"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(c.id);
              }}
            >
              ×
            </button>
          </div>
        ))}
      </nav>
      <div className="sidebar-status">
        <span
          className={`status-dot ${ollamaVersion ? "ok" : "down"}`}
          title={ollamaVersion ? `Ollama ${ollamaVersion}` : "Ollama unreachable"}
        />
        {ollamaVersion ? `Ollama ${ollamaVersion}` : "Ollama offline"}
      </div>
    </aside>
  );
}

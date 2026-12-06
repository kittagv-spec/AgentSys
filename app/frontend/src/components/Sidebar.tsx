import { useState } from "react";
import type { ConversationSummary } from "../types";

interface SidebarProps {
  conversations: ConversationSummary[];
  activeId: string | null;
  ollamaVersion: string | null;
  appVersion: string;
  scopeCount: number;
  knowledgeCount: number;
  reminderCount: number;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onDelete: (id: string) => void;
  onExport: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onOpenFolders: () => void;
  onOpenKnowledge: () => void;
  onOpenReminders: () => void;
}

function formatRelative(ts: number): string {
  const diff = Math.max(0, Math.floor(Date.now() / 1000 - ts));
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export function Sidebar({
  conversations, activeId, ollamaVersion, appVersion, scopeCount, knowledgeCount, reminderCount,
  onSelect, onNewChat, onDelete, onExport, onRename, onOpenFolders, onOpenKnowledge, onOpenReminders,
}: SidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const startRename = (c: ConversationSummary) => { setEditingId(c.id); setDraftTitle(c.title); };
  const commitRename = (id: string) => { const t = draftTitle.trim(); setEditingId(null); if (t) onRename(id, t); };

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span className="brand-mark">◆</span>
        <span className="brand-title">AgentSys</span>
        <span className="version-pill">v{appVersion}</span>
      </div>
      <div className="sidebar-nav-section" aria-label="Workspace tools">
        <button type="button" className="sidebar-nav-btn" onClick={onOpenFolders}>
          <span>Folders</span><span className="sidebar-nav-badge">{scopeCount}</span>
        </button>
        <button type="button" className="sidebar-nav-btn" onClick={onOpenKnowledge}>
          <span>Knowledge Base</span><span className="sidebar-nav-badge">{knowledgeCount}</span>
        </button>
        <button type="button" className="sidebar-nav-btn" onClick={onOpenReminders}>
          <span>Reminders</span><span className="sidebar-nav-badge">{reminderCount}</span>
        </button>
      </div>
      <button type="button" className="new-chat" onClick={onNewChat}>
        <span className="plus">+</span><span>New chat</span>
      </button>
      <div className="conversation-list" role="list">
        {conversations.length === 0 && <div className="empty-note">No conversations yet.</div>}
        {conversations.map((c) => (
          <div key={c.id} role="listitem" className={`conversation ${c.id === activeId ? "active" : ""}`} onClick={() => onSelect(c.id)}>
            {editingId === c.id ? (
              <input className="conversation-rename" value={draftTitle} autoFocus onClick={(e) => e.stopPropagation()}
                onChange={(e) => setDraftTitle(e.target.value)} onBlur={() => commitRename(c.id)}
                onKeyDown={(e) => { if (e.key === "Enter") commitRename(c.id); if (e.key === "Escape") setEditingId(null); }} />
            ) : (
              <div className="conversation-title" onDoubleClick={(e) => { e.stopPropagation(); startRename(c); }} title="Double-click to rename">{c.title}</div>
            )}
            <div className="conversation-meta">{formatRelative(c.updated_at)}</div>
            <div className="conversation-actions">
              <button type="button" className="conversation-export" onClick={(e) => { e.stopPropagation(); onExport(c.id); }} title="Copy conversation as Markdown (.md)">↓</button>
              <button type="button" className="conversation-delete" onClick={(e) => { e.stopPropagation(); onDelete(c.id); }} title="Delete conversation">×</button>
            </div>
          </div>
        ))}
      </div>
      <div className="sidebar-foot">
        <span className={`status-dot ${ollamaVersion ? "ok" : "err"}`} />
        <span>{ollamaVersion ? `Ollama ${ollamaVersion}` : "Ollama offline"}</span>
      </div>
    </aside>
  );
}
import { useEffect, useRef, useState } from "react";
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
  onCopy: (id: string) => void;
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
  onSelect, onNewChat, onDelete, onExport, onCopy, onRename, onOpenFolders, onOpenKnowledge, onOpenReminders,
}: SidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [menu, setMenu] = useState<{ id: string; x: number; y: number } | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const startRename = (c: ConversationSummary) => { setEditingId(c.id); setDraftTitle(c.title); };
  const commitRename = (id: string) => { const t = draftTitle.trim(); setEditingId(null); if (t) onRename(id, t); };

  // The row menu is position:fixed so the scrollable conversation list can
  // never clip it; close on outside click, Escape, scroll or resize.
  useEffect(() => {
    if (!menu) return;
    const close = () => setMenu(null);
    const onDown = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) close();
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
    };
  }, [menu]);

  const openMenu = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    setMenu((m) => (m && m.id === id ? null : { id, x: r.right, y: r.bottom + 4 }));
  };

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
            <button
              type="button"
              className="conversation-menu-btn"
              title="Conversation options"
              aria-label="Conversation options"
              aria-expanded={menu?.id === c.id}
              onClick={(e) => openMenu(e, c.id)}
            >⋯</button>
          </div>
        ))}
      </div>
      <div className="sidebar-foot">
        <span className={`status-dot ${ollamaVersion ? "ok" : "err"}`} />
        <span>{ollamaVersion ? `Ollama ${ollamaVersion}` : "Ollama offline"}</span>
      </div>
      {menu && (
        <div
          ref={menuRef}
          className="conv-menu"
          role="menu"
          style={{ left: menu.x, top: menu.y, transform: "translateX(-100%)" }}
          onClick={(e) => e.stopPropagation()}
        >
          <button
            type="button"
            role="menuitem"
            onClick={() => { onExport(menu.id); setMenu(null); }}
          >
            Download Chat as .md
          </button>
          <button
            type="button"
            role="menuitem"
            onClick={() => { onCopy(menu.id); setMenu(null); }}
          >
            Copy Chat to Clipboard
          </button>
          <button
            type="button"
            role="menuitem"
            className="conv-menu-danger"
            onClick={() => { onDelete(menu.id); setMenu(null); }}
          >
            Delete Chat
          </button>
        </div>
      )}
    </aside>
  );
}

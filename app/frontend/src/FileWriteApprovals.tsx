import { useCallback, useEffect, useState } from "react";
import { API_BASE, getToken } from "./api";

type Proposal = {
  approval_id: string; operation: string; arguments: Record<string, unknown>;
  sha256: string; created_at: number; expires_at: number;
  conversation_id?: string | null;
};

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("X-AgentSys-Token", token);
  const response = await fetch(url, { ...init, headers });
  if (!response.ok) {
    let detail = response.statusText;
    try { const body = await response.json(); if (body?.detail) detail = body.detail; } catch { /* ignore */ }
    throw new Error(detail || `HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

function proposalPath(p: Proposal): string {
  return String(p.arguments.path ?? p.arguments.file_path ?? "(path not provided)");
}
function proposalContent(p: Proposal): string {
  const value = p.arguments.content ?? p.arguments.text ?? p.arguments.data ?? p.arguments.new_text;
  return typeof value === "string" ? value : JSON.stringify(value ?? p.arguments, null, 2);
}

export function FileWriteApprovals({ open, onClose, onPendingChange }: {
  open: boolean;
  onClose: () => void;
  onPendingChange?: (count: number) => void;
}) {
  const [items, setItems] = useState<Proposal[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const data = await request<{ approvals: Proposal[] }>(`${API_BASE}/api/file-approvals`);
      setItems(data.approvals);
      onPendingChange?.(data.approvals.length);
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [onPendingChange]);

  // Poll continuously so the topbar badge stays accurate even while closed.
  useEffect(() => {
    void refresh();
    const iv = window.setInterval(() => void refresh(), 4000);
    return () => window.clearInterval(iv);
  }, [refresh]);

  const decide = async (p: Proposal, action: "approve" | "reject") => {
    setBusy(p.approval_id); setError(null); setNote(null);
    try {
      const result = await request<{ ok?: boolean; result?: string; rejected?: boolean }>(
        `${API_BASE}/api/file-approvals/${encodeURIComponent(p.approval_id)}/${action}`,
        action === "approve" ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reviewed_hash: p.sha256 }) } : { method: "POST" });
      setNote(action === "approve" ? `Approval executed: ${result.ok ? "success" : "operation reported failure"}${result.result ? ` — ${result.result}` : ""}` : "Proposal rejected.");
      await refresh();
    } catch (e) { setError((e as Error).message); await refresh(); }
    finally { setBusy(null); }
  };

  if (!open) return null;
  return (
    <div className="modal-overlay file-approval-overlay" onClick={onClose}>
      <div className="modal file-approval-modal" onClick={e => e.stopPropagation()} role="dialog" aria-label="File write approvals">
        <div className="modal-head"><h2>File Write Approvals</h2><button type="button" className="modal-close" onClick={onClose} aria-label="Close">×</button></div>
        <div className="file-approval-body">
          <p className="modal-sub">Review the exact proposal and SHA-256 fingerprint before approving. Approval executes the proposal once and reports the result back to the chat it came from.</p>
          {error && <div className="file-approval-error">{error}</div>}{note && <div className="file-approval-note">{note}</div>}
          {!items.length && !error && <p>No pending file-write proposals.</p>}
          {items.map(p => <article className="file-approval-card" key={p.approval_id}>
            <div className="file-approval-meta"><strong>{p.operation}</strong><span>Expires {new Date(p.expires_at * 1000).toLocaleTimeString()}</span></div>
            <div><label>Target path</label><code className="file-approval-path">{proposalPath(p)}</code></div>
            <div><label>SHA-256</label><code className="file-approval-hash">{p.sha256}</code></div>
            <div><label>Proposed content / arguments</label><pre className="file-approval-preview">{proposalContent(p)}</pre></div>
            <div className="file-approval-actions"><button type="button" className="btn primary" disabled={busy !== null} onClick={() => void decide(p, "approve")}>{busy === p.approval_id ? "Processing…" : "Approve & Execute"}</button><button type="button" className="btn ghost" disabled={busy !== null} onClick={() => void decide(p, "reject")}>Reject</button></div>
          </article>)}
          <button type="button" className="btn ghost" onClick={() => void refresh()}>Refresh</button>
        </div>
      </div>
    </div>
  );
}

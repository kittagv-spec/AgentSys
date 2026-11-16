import type { MemoryContext } from "../types";

export function MemoryPanel({
  context,
  onDecision,
  onClose,
}: {
  context: MemoryContext;
  onDecision: (id: string, decision: "approved" | "discarded") => void;
  onClose: () => void;
}) {
  const pending = context.candidates.filter((c) => c.status === "candidate");
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Memory review">
        <div className="modal-head">
          <div><h2>Memory review</h2><p className="modal-sub">Only approved items are reused as durable memory.</p></div>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">×</button>
        </div>
        <div className="modal-body">
          <h3>Rolling context</h3>
          <pre className="memory-summary">{context.summary || "No user context yet."}</pre>
          <h3>Pending decisions</h3>
          {pending.length === 0 && <p className="modal-note">No pending memory candidates.</p>}
          {pending.map((item) => (
            <div className="memory-candidate" key={item.id}>
              <div><strong>{item.sensitive ? "Sensitive item" : "User preference or fact"}</strong><p>{item.candidate}</p></div>
              <div className="modal-actions">
                <button type="button" className="btn primary" onClick={() => onDecision(item.id, "approved")}>Approve</button>
                <button type="button" className="btn ghost" onClick={() => onDecision(item.id, "discarded")}>Discard</button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

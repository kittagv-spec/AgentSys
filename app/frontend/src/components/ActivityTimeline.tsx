import type { RunDetail, RunStateName, RunStep } from "../types";

const STATE_LABEL: Record<RunStateName, string> = {
  received: "Received",
  planning: "Planning",
  awaiting_policy: "Awaiting policy",
  awaiting_approval: "Awaiting approval",
  executing: "Executing",
  observing: "Observing",
  replanning: "Replanning",
  answering: "Answering",
  validating: "Validating",
  complete: "Complete",
  failed: "Failed",
  cancelled: "Cancelled",
  denied: "Denied",
  budget_exhausted: "Budget exhausted",
};

const TERMINAL: RunStateName[] = [
  "complete",
  "failed",
  "cancelled",
  "denied",
  "budget_exhausted",
];

function fmt(epoch: number): string {
  return new Date(epoch * 1000).toLocaleTimeString(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function StepRow({ step }: { step: RunStep }) {
  const cls = step.ok ? "ok" : step.error_class ? "fail" : "wait";
  return (
    <li className={`tl-step ${cls}`}>
      <span className="tl-index">{step.step_index + 1}</span>
      <span className="tl-tool">{step.tool}</span>
      <span className="tl-decision">{step.decision}</span>
      {step.error_class && <span className="tl-error">{step.error_class}</span>}
      {step.duration_ms != null && <span className="tl-ms">{step.duration_ms}ms</span>}
      {step.approval_id && <span className="tl-approval">approval {step.approval_id.slice(0, 8)}</span>}
      {step.result && (
        <div className="tl-result" title={step.result}>
          {step.result.length > 160 ? `${step.result.slice(0, 160)}…` : step.result}
        </div>
      )}
    </li>
  );
}

export function ActivityTimeline({
  detail,
  onClose,
  onCancel,
  onRecover,
  onRefresh,
  busy,
}: {
  detail: RunDetail;
  onClose: () => void;
  onCancel: (runId: string) => void;
  onRecover: () => void;
  onRefresh: (runId: string) => void;
  busy: boolean;
}) {
  const { run, steps, approvals } = detail;
  const terminal = TERMINAL.includes(run.state);
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal timeline-modal"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-label="Run activity timeline"
      >
        <div className="modal-head">
          <h2>Run timeline</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>
        <div className="modal-body">
          <p className="modal-sub" title={run.goal}>
            <strong>{run.goal.length > 120 ? `${run.goal.slice(0, 120)}…` : run.goal}</strong>
          </p>
          <div className="tl-summary">
            <span className={`tl-state ${run.state}`}>{STATE_LABEL[run.state] ?? run.state}</span>
            {run.recipe && <span className="tl-recipe">recipe: {run.recipe}</span>}
            {run.reason && <span className="tl-reason">{run.reason}</span>}
            <span className="tl-time">{fmt(run.started_at)}</span>
          </div>

          <ol className="tl-list">
            {steps.length === 0 && <li className="tl-empty">No steps yet.</li>}
            {steps.map((s) => (
              <StepRow key={s.id} step={s} />
            ))}
          </ol>

          {approvals.length > 0 && (
            <div className="tl-approvals">
              <h3>Pending approvals</h3>
              <ul>
                {approvals.map((a) => (
                  <li key={a.id}>
                    <span className="tl-approval-tool">{a.tool}</span>
                    <span className="tl-approval-hash">{a.payload_hash.slice(0, 12)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
        <div className="modal-foot">
          <button type="button" className="btn ghost" onClick={() => onRefresh(run.id)} disabled={busy}>
            Refresh
          </button>
          {!terminal && (
            <button type="button" className="btn ghost" onClick={() => onCancel(run.id)} disabled={busy}>
              Cancel run
            </button>
          )}
          <button type="button" className="btn ghost" onClick={onRecover} disabled={busy}>
            Recover stuck runs
          </button>
          <button type="button" className="btn primary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
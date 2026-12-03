"""Run manager and step executor for the Phase 3 bounded agent runtime.

This is the controller. It advances the run state machine, asks the policy
engine before every step, executes one bounded step at a time under a timeout
and a cancellation token, journals the result, and reassesses within the retry,
repair and deadline budgets (Architecture v1.3.2 §4.1-§4.4).

Trust rule (ADR-004): the model is an untrusted proposer. The manager never
executes a step the policy engine did not allow, never starts a tool after
cancellation, and never lets a run exceed its budgets.

The manager is deterministic and synchronous per run so the rules are testable
without threads: the HTTP layer runs it in the background and streams journal
events. Cancellation is a :class:`CancellationToken` checked between steps, in
the tool wrapper and (by the caller) while streaming.
"""

from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import contracts
import policy
import tool_registry
from contracts import (TRANSIENT_ERRORS, ErrorClass, RiskTier, SideEffect,
                       ToolContract, validate_arguments)
from planner import Plan, PlanStep, default_recipes
from policy import Decision, PolicyDecision, PolicyInput
from run_state import (RESUMABLE_STATES, TERMINAL_STATES, RunState,
                       RunStateMachine, TransitionError)
from run_store import RunStore

#: Default budgets (Architecture §4.2, Product Plan §10.1) — [Locked].
DEFAULT_MAX_STEPS = 5
HARD_MAX_STEPS = 10          # backend ceiling, never configurable upward
DEFAULT_RUN_DEADLINE_S = 180.0
DEFAULT_PER_TOOL_TIMEOUT_S = 20.0
DEFAULT_REPAIR_LIMIT = 1     # one structured-output repair per model call
DEFAULT_RETRY_LIMIT = 1      # one retry per step for transient failures

#: Tool result preview kept on the message/step for the UI.
RESULT_PREVIEW = 400


class BudgetExhausted(Exception):
    """A run budget (steps / deadline / retries / repairs) was exhausted."""


class RunCancelled(Exception):
    """The run's cancellation token was tripped."""


@dataclass
class CancellationToken:
    """Checked by the model gateway, retrieval and every tool (Locked)."""

    _event: threading.Event = field(default_factory=threading.Event)
    reason: str = ""

    def cancel(self, reason: str = "cancelled") -> None:
        self.reason = reason
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        if self._event.is_set():
            raise RunCancelled(self.reason or "cancelled")

    def wait(self, timeout: float | None = None) -> bool:
        return self._event.wait(timeout)


@dataclass
class Budgets:
    max_steps: int = DEFAULT_MAX_STEPS
    deadline_s: float = DEFAULT_RUN_DEADLINE_S
    per_tool_timeout_s: float = DEFAULT_PER_TOOL_TIMEOUT_S
    repair_limit: int = DEFAULT_REPAIR_LIMIT
    retry_limit: int = DEFAULT_RETRY_LIMIT

    def clamp(self) -> "Budgets":
        """Backend ceiling: a caller can tighten but never widen the limits."""
        return Budgets(
            max_steps=max(1, min(int(self.max_steps), HARD_MAX_STEPS)),
            deadline_s=max(0.01, float(self.deadline_s)),
            per_tool_timeout_s=max(0.1, float(self.per_tool_timeout_s)),
            repair_limit=max(0, int(self.repair_limit)),
            retry_limit=max(0, int(self.retry_limit)),
        )


#: A pluggable step runner. The model path supplies one; tests use scripted ones.
StepRunner = Callable[[PlanStep, Budgets, CancellationToken], "StepOutcome"]


@dataclass
class StepOutcome:
    """The result of proposing + validating + executing one step."""

    tool: str
    args: dict[str, Any]
    result: str
    ok: bool
    decision: Decision
    error_class: ErrorClass | None = None
    approval_id: str | None = None
    duration_ms: int = 0
    attempt: int = 1
    blocked: bool = False


class RunManager:
    """Owns a run's lifecycle end to end and journals every transition."""

    def __init__(
        self,
        run_store: RunStore,
        *,
        approvals: Any = None,
        registry: Any = None,
        recipes: Any = None,
        budgets: Budgets | None = None,
        correlation_id: str = "",
        path_scope_ok: Callable[[ToolContract, dict[str, Any]], bool] | None = None,
        switch_on: Callable[[str | None], bool] | None = None,
    ) -> None:
        self.store = run_store
        self.approvals = approvals
        self.registry = registry or tool_registry
        self.recipes = recipes or default_recipes()
        self.budgets = (budgets or Budgets()).clamp()
        self.correlation_id = correlation_id
        self._path_scope_ok = path_scope_ok or (lambda _c, _a: True)
        self._switch_on = switch_on or (lambda _s: True)

    # -- lifecycle -----------------------------------------------------------

    def begin(self, *, run_id: str, plan: Plan,
              token: CancellationToken | None = None) -> RunState:
        """Persist the plan and move Received -> Planning -> first step."""
        sm = RunStateMachine(self.store, run_id)
        sm.transition(RunState.PLANNING, reason="run accepted")
        self.store.set_run_plan(run_id, plan.model_dump(), recipe=plan.recipe,
                                correlation_id=self.correlation_id)
        sm.transition(RunState.AWAITING_POLICY, reason="plan ready")
        return sm.state()

    def execute_plan(self, run_id: str, plan: Plan,
                     runner: StepRunner,
                     token: CancellationToken | None = None
                     ) -> tuple[RunState, list[StepOutcome]]:
        """Drive plan -> act -> observe -> replan under budgets.

        The plan's steps are executed in order. A step that needs approval
        pauses the run in ``awaiting_approval``; the caller resumes with
        :meth:`resume_with_approval`. Returns the terminal state and the step
        outcomes that ran.
        """
        token = token or CancellationToken()
        budgets = self.budgets
        deadline = time.monotonic() + budgets.deadline_s
        sm = RunStateMachine(self.store, run_id)
        outcomes: list[StepOutcome] = []
        repairs = 0
        step_ids: dict[int, str] = {}

        try:
            self.begin(run_id=run_id, plan=plan, token=token)
            for index, step in enumerate(plan.steps):
                token.raise_if_cancelled()
                self._raise_if_over_deadline(deadline, run_id, sm)

                if index >= budgets.max_steps:
                    self._fail_budget(run_id, sm, "step budget exhausted")
                    return sm.state(), outcomes

                decision = self._policy_for(step, index, run_id)
                if decision.decision is Decision.REQUIRE_APPROVAL:
                    step_row = self.store.begin_step(
                        run_id, step_index=index, tool=step.tool,
                        tool_version=(self.registry.get(step.tool).version
                                      if self.registry.get(step.tool) else ""),
                        args=step.args,
                        decision=Decision.REQUIRE_APPROVAL.value)
                    step_ids[index] = step_row["id"]
                    approval = self.approvals.create(
                        run_id=run_id, step_index=index, tool=step.tool,
                        args=step.args, correlation_id=self.correlation_id)
                    sm.transition(RunState.AWAITING_APPROVAL,
                                  reason="approval required")
                    outcome = StepOutcome(
                        tool=step.tool, args=step.args, result="",
                        ok=False, decision=Decision.REQUIRE_APPROVAL,
                        error_class=ErrorClass.APPROVAL_REQUIRED,
                        approval_id=approval["id"], blocked=True)
                    outcomes.append(outcome)
                    self.store.finish_step(
                        step_ids[index], result=None, ok=False,
                        error_class=ErrorClass.APPROVAL_REQUIRED,
                        approval_id=approval["id"])
                    return sm.state(), outcomes

                if decision.decision is Decision.DENY:
                    self._record_denied(run_id, sm, index, step, decision)
                    return sm.state(), outcomes

                # Replan -> Planning -> policy gate for the next step (a step
                # cannot execute unless the previous state was Awaiting policy).
                sm.transition(RunState.PLANNING, reason="next step")
                sm.transition(RunState.AWAITING_POLICY, reason="next step")
                sm.transition(RunState.EXECUTING, reason="step allowed")
                outcome = self._run_with_retries(
                    run_id, sm, index, step, runner, token, deadline,
                    decision, budgets, repairs_ref=[repairs], step_ids=step_ids)
                outcomes.append(outcome)
                if not outcome.ok and outcome.error_class in (
                        ErrorClass.TOOL_FAILED, ErrorClass.INVALID_ARGUMENTS):
                    # A hard failure stops the plan; the caller decides.
                    sm.transition(RunState.FAILED, reason="tool failed")
                    return sm.state(), outcomes
                sm.transition(RunState.OBSERVING, reason="result captured")
                self._raise_if_over_deadline(deadline, run_id, sm)
                if index + 1 >= budgets.max_steps:
                    self._fail_budget(run_id, sm, "step budget exhausted")
                    return sm.state(), outcomes
                sm.transition(RunState.REPLANNING, reason="step observed")

            sm.transition(RunState.ANSWERING, reason="plan complete")
            sm.transition(RunState.COMPLETE, reason="all steps complete")
            return sm.state(), outcomes
        except RunCancelled:
            if not sm.is_terminal():
                sm.transition(RunState.CANCELLED, reason=token.reason or "cancelled")
            return sm.state(), outcomes
        except BudgetExhausted:
            if not sm.is_terminal():
                self._fail_budget(run_id, sm, "run deadline exceeded")
            return sm.state(), outcomes

    # -- approval resume -----------------------------------------------------

    def resume_with_approval(self, run_id: str, approval_id: str,
                             runner: StepRunner,
                             token: CancellationToken | None = None
                             ) -> tuple[RunState, StepOutcome]:
        """Consume one approval and execute exactly the approved step."""
        token = token or CancellationToken()
        sm = RunStateMachine(self.store, run_id)
        approval = self.approvals.get(approval_id)
        if approval is None:
            sm.transition(RunState.DENIED, reason="approval not found")
            return sm.state(), StepOutcome(
                tool="", args={}, result="", ok=False,
                decision=Decision.DENY, error_class=ErrorClass.APPROVAL_DENIED,
                blocked=True)

        ok, message = self.approvals.consume(
            approval_id, args=approval["args"], tool=approval["tool"])
        if not ok:
            error = (ErrorClass.APPROVAL_EXPIRED if "expired" in message.lower()
                     else ErrorClass.APPROVAL_REPLAY)
            sm.transition(RunState.DENIED, reason=message)
            return sm.state(), StepOutcome(
                tool=approval["tool"], args=approval["args"], result=message,
                ok=False, decision=Decision.DENY, error_class=error,
                blocked=True)

        # AWAITING_APPROVAL -> EXECUTING -> OBSERVING -> terminal, mirroring the
        # edges execute_plan uses (AWAITING_POLICY -> COMPLETE is not legal).
        sm.transition(RunState.EXECUTING, reason="approved")
        step = PlanStep(tool=approval["tool"], args=approval["args"],
                        note="approved step")
        outcome = self._execute_step(run_id, sm, approval["step_index"], step,
                                     runner, token, approval_id=approval_id)
        sm.transition(RunState.OBSERVING, reason="result captured")
        if outcome.ok:
            sm.transition(RunState.COMPLETE, reason="approved step complete")
        else:
            sm.transition(RunState.FAILED, reason="approved step failed")
        return sm.state(), outcome

    def deny_approval(self, run_id: str, approval_id: str,
                      *, reason: str = "denied by user") -> RunState:
        """Record a user denial: no tool runs and the run is terminal."""
        sm = RunStateMachine(self.store, run_id)
        sm.transition(RunState.DENIED, reason=reason)
        self.store.audit(self.correlation_id, "approval.denied", run_id=run_id,
                         payload={"approval_id": approval_id})
        return sm.state()

    def resume_plan(self, run_id: str, plan: Plan, runner: StepRunner,
                    token: CancellationToken | None = None
                    ) -> tuple[RunState, list[StepOutcome]]:
        """Resume a run recovered from a crash (Architecture §4.4).

        Only runs left in Planning / Observing / Answering may resume; anything
        terminal or awaiting approval is refused so a resumed run can never skip
        a gate. Remaining plan steps are re-derived from the journal.
        """
        sm = RunStateMachine(self.store, run_id)
        state = sm.state()
        if state in TERMINAL_STATES or state is RunState.AWAITING_APPROVAL:
            raise TransitionError(
                f"Run {run_id} is {state.value}; only Planning/Observing/Answering "
                "runs may be resumed.")
        completed = len(self.store.list_steps(run_id))
        remaining = Plan(steps=list(plan.steps)[completed:], recipe=plan.recipe,
                         summary=plan.summary)
        return self.execute_plan(run_id, remaining, runner, token)

    # -- recovery ------------------------------------------------------------

    def recover_interrupted(self, *, now: float | None = None
                            ) -> list[dict[str, Any]]:
        """Apply the crash-recovery rules to every non-terminal run.

        * Awaiting approval -> expired (an approval cannot outlive a restart).
        * Planning / Observing / Answering -> resumable or discardable, left for
          the user to choose (reported with ``resumable: true``).
        * Interrupted during Executing for a write/elevated tool -> failed and
          never auto-resumed (reported with ``interrupted: true``).
        """
        now = time.time() if now is None else now
        report: list[dict[str, Any]] = []
        for run in self.store.runs_in_state(
                (RunState.RECEIVED, RunState.PLANNING, RunState.AWAITING_POLICY,
                 RunState.AWAITING_APPROVAL, RunState.EXECUTING,
                 RunState.OBSERVING, RunState.REPLANNING, RunState.ANSWERING,
                 RunState.VALIDATING)):
            run_id = run["id"]
            sm = RunStateMachine(self.store, run_id)
            state = sm.state()

            if state in (RunState.AWAITING_APPROVAL,):
                pending = self.store.pending_step(run_id)
                if pending:
                    self.store.finish_step(
                        pending["id"], result="Run restarted while awaiting approval.",
                        ok=False, error_class=ErrorClass.APPROVAL_EXPIRED)
                sm.transition(RunState.FAILED, reason="approval expired on restart")
                report.append({"run_id": run_id, "action": "expired",
                               "state": RunState.FAILED.value})

            elif state in (RunState.EXECUTING, RunState.AWAITING_POLICY,
                           RunState.RECEIVED, RunState.REPLANNING,
                           RunState.VALIDATING):
                pending = self.store.pending_step(run_id)
                contract = (self.registry.get(pending["tool"])
                              if pending else None)
                risky = bool(contract and contract.side_effect is SideEffect.WRITE)
                if risky:
                    if pending:
                        self.store.finish_step(
                            pending["id"], result="Interrupted during a write tool.",
                            ok=False, error_class=ErrorClass.CANCELLED)
                    sm.transition(RunState.FAILED,
                                  reason="interrupted during a write tool")
                    report.append({"run_id": run_id, "action": "interrupted",
                                   "state": RunState.FAILED.value})
                else:
                    # Received/Planning/Replanning/AwaitingPolicy cannot sit in
                    # Observing; route resumable mid-flight states through
                    # Planning so a resume re-runs the policy gate.
                    if state in (RunState.RECEIVED, RunState.REPLANNING,
                                 RunState.AWAITING_POLICY):
                        sm.transition(RunState.PLANNING,
                                      reason="interrupted; resumable")
                    elif state is RunState.VALIDATING:
                        # VALIDATING -> OBSERVING is not a legal edge; route
                        # back through ANSWERING so the run can re-validate.
                        sm.transition(RunState.ANSWERING,
                                      reason="interrupted; resumable")
                    else:
                        sm.transition(RunState.OBSERVING,
                                      reason="interrupted; resumable")
                    report.append({"run_id": run_id, "action": "resumable",
                                   "state": sm.state().value, "resumable": True})

            elif state in RESUMABLE_STATES:
                report.append({"run_id": run_id, "action": "resumable",
                               "state": state.value, "resumable": True})
        return report

    # -- internals -----------------------------------------------------------

    def _policy_for(self, step: PlanStep, index: int, run_id: str) -> PolicyDecision:
        contract = self.registry.get(step.tool)
        if contract is None:
            return policy.evaluate(PolicyInput(
                tool=step.tool, args=step.args, risk=RiskTier.SAFE,
                side_effect=SideEffect.NONE, scopes=(), switch=None,
                switch_on=True))
        clean, _err = validate_arguments(contract, step.args)
        path_ok = (self._path_scope_ok(contract, clean or {})
                   if "path" in contract.scopes else True)
        return policy.evaluate(PolicyInput(
            tool=step.tool, args=clean or step.args, risk=contract.risk,
            side_effect=contract.side_effect, scopes=contract.scopes,
            switch=contract.switch,
            switch_on=self._switch_on(contract.switch) if contract.switch else True,
            path_scope_ok=path_ok,
            approval_present=False, budget_exhausted=False,
        ))

    def _run_with_retries(self, run_id, sm, index, step, runner, token,
                          deadline, decision, budgets, repairs_ref,
                          step_ids) -> StepOutcome:
        attempt = 0
        last: StepOutcome | None = None
        while attempt <= budgets.retry_limit:
            token.raise_if_cancelled()
            last = self._execute_step(run_id, sm, index, step, runner, token,
                                      attempt=attempt + 1, step_ids=step_ids)
            if last.ok or last.error_class not in TRANSIENT_ERRORS:
                return last
            attempt += 1  # one retry for a classified transient failure
            if attempt <= budgets.retry_limit:
                self.store.bump_attempt(step_ids.get(index, ""))
        return last  # type: ignore[return-value]

    def _execute_step(self, run_id, sm, index, step, runner, token,
                      *, approval_id: str | None = None,
                      attempt: int = 1,
                      step_ids: dict[int, str] | None = None) -> StepOutcome:
        contract = self.registry.get(step.tool)
        if contract is None:
            return StepOutcome(tool=step.tool, args=step.args, result="Unknown tool.",
                               ok=False, decision=Decision.DENY,
                               error_class=ErrorClass.UNKNOWN_TOOL, blocked=True)

        if step_ids is not None and index in step_ids:
            step_id = step_ids[index]
        else:
            step_id = self.store.begin_step(
                run_id, step_index=index, tool=contract.name,
                tool_version=contract.version, args=step.args,
                decision=Decision.ALLOW.value)["id"]
            if step_ids is not None:
                step_ids[index] = step_id
        started = time.monotonic()
        try:
            token.raise_if_cancelled()
            outcome = runner(step, self.budgets, token)
        except RunCancelled:
            self.store.finish_step(step_id, result=None, ok=False,
                                   error_class=ErrorClass.CANCELLED)
            raise
        duration_ms = int((time.monotonic() - started) * 1000)
        result = outcome.result[:contract.output_cap] if outcome.ok else outcome.result
        self.store.finish_step(
            step_id, result=result, ok=outcome.ok,
            error_class=None if outcome.ok else (
                outcome.error_class.value if outcome.error_class else None),
            duration_ms=duration_ms, approval_id=approval_id)
        self.store.audit(self.correlation_id, "step.finished", run_id=run_id,
                         step_id=step_id,
                         payload={"tool": contract.name, "ok": outcome.ok,
                                  "duration_ms": duration_ms,
                                  "error_class": (outcome.error_class.value
                                                  if outcome.error_class else None)})
        outcome.duration_ms = duration_ms
        outcome.attempt = attempt
        return outcome

    def _record_denied(self, run_id, sm, index, step, decision) -> None:
        step_row = self.store.begin_step(
            run_id, step_index=index, tool=step.tool, tool_version="",
            args=step.args, decision=decision.decision.value)
        self.store.finish_step(step_row["id"], result=decision.reason, ok=False,
                               error_class=(decision.error_class.value
                                            if decision.error_class else None))
        sm.transition(RunState.DENIED, reason=decision.reason)

    def _fail_budget(self, run_id, sm, reason: str) -> None:
        self.store.set_reason(run_id, reason)
        sm.transition(RunState.BUDGET_EXHAUSTED, reason=reason)

    def _raise_if_over_deadline(self, deadline: float, run_id: str,
                                sm: RunStateMachine) -> None:
        if time.monotonic() > deadline:
            raise BudgetExhausted("run deadline exceeded")


# -- default executor -------------------------------------------------------------

def run_sync_tool(contract: ToolContract, args: dict[str, Any],
                  timeout_s: float, token: CancellationToken) -> StepOutcome:
    """Execute one registered tool in a worker thread under a timeout.

    This is the real executor. The tool runs in a thread so a slow or hung tool
    cannot block the event loop; ``timeout_s`` and the cancellation token bound
    it. A timeout returns a transient error (retryable) rather than crashing.
    """
    contract_check, error = validate_arguments(contract, args)
    if error:
        return StepOutcome(tool=contract.name, args=args, result=error, ok=False,
                           decision=Decision.ALLOW,
                           error_class=ErrorClass.INVALID_ARGUMENTS)

    result_box: dict[str, Any] = {}

    def _work() -> None:
        token.raise_if_cancelled()
        try:
            result_box["text"] = contract.run(contract_check or {})
        except contracts.ContractError as exc:  # pragma: no cover - defensive
            result_box["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - a tool must never crash the run
            result_box["error"] = f"{type(exc).__name__}: {exc}"

    thread = threading.Thread(target=_work, name=f"tool:{contract.name}",
                              daemon=True)
    thread.start()
    thread.join(timeout_s)
    if thread.is_alive():
        return StepOutcome(tool=contract.name, args=contract_check or {},
                           result=f"Tool '{contract.name}' timed out after {timeout_s}s.",
                           ok=False, decision=Decision.ALLOW,
                           error_class=ErrorClass.TIMEOUT)
    if token.cancelled:
        return StepOutcome(tool=contract.name, args=contract_check or {},
                           result="Cancelled before the tool finished.",
                           ok=False, decision=Decision.ALLOW,
                           error_class=ErrorClass.CANCELLED)
    if "error" in result_box:
        return StepOutcome(tool=contract.name, args=contract_check or {},
                           result=str(result_box["error"]), ok=False,
                           decision=Decision.ALLOW,
                           error_class=ErrorClass.TOOL_FAILED)
    return StepOutcome(tool=contract.name, args=contract_check or {},
                       result=str(result_box.get("text", "")), ok=True,
                       decision=Decision.ALLOW)


def default_runner(step: PlanStep, budgets: Budgets,
                   token: CancellationToken) -> StepOutcome:
    """The production step runner: validate, then run the registered tool."""
    contract = tool_registry.get(step.tool)
    if contract is None:
        return StepOutcome(tool=step.tool, args=step.args,
                           result=f"Unknown tool '{step.tool}'.", ok=False,
                           decision=Decision.DENY,
                           error_class=ErrorClass.UNKNOWN_TOOL)
    timeout = min(budgets.per_tool_timeout_s, contract.timeout_s)
    return run_sync_tool(contract, step.args, timeout, token)
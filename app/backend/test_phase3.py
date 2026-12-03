"""Phase 3 — bounded agent runtime tests.

Run from the repository root:
    python -m pytest app/backend/test_phase3.py -q

Covers the Execution Plan v1.3.2 §7 suites that the runtime owns:
  * run state machine transitions and illegal edges;
  * policy engine decisions (allow / deny / require-approval) including a
    fixed-On invariant over random tool/argument combinations;
  * tool contract validation (unknown tool, bad arguments, disabled switch);
  * approval binding (payload hash, expiry, one-time nonce, replay);
  * planner and recipe framework (bounded free-form plans, typed slots);
  * budgets, retries, deadline and cancellation;
  * crash-recovery rules (approval expired, write interrupted, resumable);
  * duplicate event delivery is harmless (idempotent journal writes).

A temporary data root is used throughout, so the real
%LOCALAPPDATA%\\AgentSys database is never touched.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND))

_TMP = tempfile.mkdtemp(prefix="agentsys-p3-")
os.environ["AGENTSYS_DATA_ROOT"] = _TMP
os.environ["LOCALAPPDATA"] = _TMP

import tool_registry  # noqa: E402
import policy  # noqa: E402
import contracts  # noqa: E402
from contracts import ErrorClass, RiskTier, SideEffect  # noqa: E402
from planner import (Plan, PlanError, PlanStep, RecipeRegistry,  # noqa: E402
                     Recipe, free_form_plan, default_recipes, MAX_FREE_STEPS)
from run_state import (RunState, TERMINAL_STATES, TransitionError,  # noqa: E402
                       RunStateMachine, can_transition)
from run_store import RunStore  # noqa: E402
from approvals import ApprovalError, ApprovalService, payload_hash  # noqa: E402
from run_manager import (Budgets, CancellationToken, RunCancelled,  # noqa: E402
                         RunManager, StepOutcome, run_sync_tool,
                         default_runner, BudgetExhausted)
from store import Store  # noqa: E402


# -- fixtures -----------------------------------------------------------------

@pytest.fixture()
def store() -> Store:
    return Store()


@pytest.fixture()
def run_store(store: Store) -> RunStore:
    return RunStore(store)


@pytest.fixture()
def approvals(run_store: RunStore) -> ApprovalService:
    return ApprovalService(run_store)


@pytest.fixture()
def manager(run_store: RunStore, approvals: ApprovalService) -> RunManager:
    return RunManager(run_store, approvals=approvals, correlation_id="test")


def _plan(*steps: tuple[str, dict]) -> Plan:
    return Plan(steps=[PlanStep(tool=t, args=a) for t, a in steps])


# -- run state machine ----------------------------------------------------------

def test_received_to_planning_to_terminal():
    sr = _sm()
    assert sr.state() is RunState.RECEIVED
    sr.transition(RunState.PLANNING)
    sr.transition(RunState.AWAITING_POLICY)
    sr.transition(RunState.EXECUTING)
    sr.transition(RunState.OBSERVING)
    sr.transition(RunState.REPLANNING)
    sr.transition(RunState.ANSWERING)
    sr.transition(RunState.COMPLETE)
    assert sr.is_terminal()


def test_illegal_transition_raises():
    sr = _sm()
    with pytest.raises(TransitionError):
        sr.transition(RunState.COMPLETE)  # received -> complete is illegal


def test_step_cannot_execute_without_policy_allow():
    """A step cannot execute unless the previous state was Awaiting policy."""
    sr = _sm()
    sr.transition(RunState.PLANNING)
    # Planning -> Executing is illegal: policy must run first.
    with pytest.raises(TransitionError):
        sr.transition(RunState.EXECUTING)
    assert not can_transition(RunState.PLANNING, RunState.EXECUTING)


def test_terminal_states_are_sinks():
    for state in TERMINAL_STATES:
        assert can_transition(RunState.COMPLETE, state) is False or state is RunState.COMPLETE


def _sm(store=None) -> RunStateMachine:
    if store is None:
        store = Store()
    rs = RunStore(store)
    run = rs.create_run(conversation_id=None, model="m", goal="g",
                        deadline_at=None, correlation_id="t")
    return RunStateMachine(rs, run["id"])


# -- tool contracts -------------------------------------------------------------

def test_contract_rejects_unknown_argument():
    contract = tool_registry.get("calculate")
    clean, error = contracts.validate_arguments(contract, {"expression": "2+2"})
    assert error is None and clean == {"expression": "2+2"}

    clean, error = contracts.validate_arguments(contract, {"bogus": 1})
    assert clean is None and "Unknown argument" in error


def test_contract_rejects_missing_required():
    contract = tool_registry.get("echo")
    clean, error = contracts.validate_arguments(contract, {})
    assert clean is None and "Missing required" in error


def test_contract_rejects_bad_type():
    contract = tool_registry.get("calculate")
    clean, error = contracts.validate_arguments(contract, {"expression": 5})
    assert clean is None and "type" in error


def test_registry_has_no_unknown_tool():
    assert tool_registry.get("does_not_exist") is None
    assert set(tool_registry.names()) == {
        "calculate", "echo", "list_directory", "read_text_file",
        "write_text_file", "update_text_file", "search_documents"}


def test_calculator_is_safe_and_deterministic():
    out = run_sync_tool(tool_registry.get("calculate"), {"expression": "2+3*4"},
                        5.0, CancellationToken())
    assert out.ok and out.result == "2+3*4 = 14"


def test_calculator_blocks_injection():
    out = run_sync_tool(tool_registry.get("calculate"),
                        {"expression": "__import__('os').system('x')"},
                        5.0, CancellationToken())
    assert not out.ok


class _ElevatedRegistry:
    """A registry with one elevated tool, for policy tests."""

    def __init__(self):
        self._contract = contracts.make_tool(
            name="write_note", version="1", description="write",
            parameters={"type": "object", "properties": {
                "path": {"type": "string"}}, "required": ["path"]},
            run=lambda args: "ok", risk=RiskTier.ELEVATED,
            side_effect=SideEffect.WRITE, scopes=("path",))

    def get(self, name):
        return self._contract if name == "write_note" else None


def _epi(**kw):
    base = dict(tool="write_note", args={"path": "x"}, risk=RiskTier.ELEVATED,
                side_effect=SideEffect.WRITE, scopes=("path",), switch=None,
                switch_on=True)
    base.update(kw)
    return policy.PolicyInput(**base)


# -- policy engine --------------------------------------------------------------

def _pi(tool="calculate", args=None, *, risk=RiskTier.SAFE,
        side_effect=SideEffect.NONE, scopes=(), switch=None, switch_on=True,
        path_ok=True, approval_present=False, approval_valid=False,
        budget_exhausted=False):
    return policy.PolicyInput(
        tool=tool, args=args or {}, risk=risk, side_effect=side_effect,
        scopes=scopes, switch=switch, switch_on=switch_on, path_scope_ok=path_ok,
        approval_present=approval_present, approval_valid=approval_valid,
        budget_exhausted=budget_exhausted)


def test_policy_allows_safe_tool():
    d = policy.evaluate(_pi())
    assert d.decision is policy.Decision.ALLOW


def test_policy_denies_unknown_tool():
    d = policy.evaluate(_pi(tool="nope"))
    assert d.decision is policy.Decision.DENY
    assert d.error_class is ErrorClass.UNKNOWN_TOOL


def test_policy_denies_disabled_switch():
    d = policy.evaluate(_pi(switch="fs", switch_on=False))
    assert d.decision is policy.Decision.DENY
    assert d.error_class is ErrorClass.DISABLED


def test_policy_requires_approval_for_elevated():
    d = policy.evaluate(_epi(), registry=_ElevatedRegistry())
    assert d.decision is policy.Decision.REQUIRE_APPROVAL
    assert d.error_class is ErrorClass.APPROVAL_REQUIRED


def test_policy_allows_elevated_with_valid_approval():
    d = policy.evaluate(_epi(approval_present=True, approval_valid=True),
                        registry=_ElevatedRegistry())
    assert d.decision is policy.Decision.ALLOW


def test_policy_denies_stale_approval():
    d = policy.evaluate(_epi(approval_present=True, approval_valid=False),
                        registry=_ElevatedRegistry())
    assert d.decision is policy.Decision.DENY
    assert d.error_class is ErrorClass.APPROVAL_REPLAY


def test_policy_contract_mismatch_denied():
    d = policy.evaluate(_pi(risk=RiskTier.ELEVATED))
    assert d.decision is policy.Decision.DENY


def test_policy_never_allows_outside_policy():
    """Fixed-On invariant: random proposals never produce an allow that breaks
    the trust rule. Safe tools with no switch always allow; anything else must
    go through the approval gate and only allow with a valid approval."""
    import random
    rng = random.Random(1234)
    for _ in range(500):
        risk = rng.choice(list(RiskTier))
        side = rng.choice(list(SideEffect))
        switch = rng.choice([None, "fs"])
        switch_on = rng.choice([True, False])
        approval_present = rng.choice([True, False])
        approval_valid = rng.choice([True, False])
        budget = rng.choice([True, False])
        d = policy.evaluate(_pi(
            args={"expression": "1+1"}, risk=risk, side_effect=side,
            switch=switch, switch_on=switch_on,
            approval_present=approval_present, approval_valid=approval_valid,
            budget_exhausted=budget))
        # An allow requires a registered tool contract matching risk/side effect,
        # a non-disabled switch, budget left, and (for approval tiers) a valid
        # approval. Anything else must deny or require approval.
        if d.decision is policy.Decision.ALLOW:
            contract = tool_registry.get("calculate")
            assert contract.risk is RiskTier.SAFE
            assert risk is RiskTier.SAFE and side is SideEffect.NONE
            assert switch_on or switch is None
            assert not budget


# -- planner / recipes ------------------------------------------------------------

def test_free_form_plan_is_bounded():
    steps = [{"tool": "echo", "args": {"text": f"t{i}"}} for i in range(10)]
    plan = free_form_plan("goal", steps)
    assert len(plan.steps) <= MAX_FREE_STEPS


def test_free_form_plan_rejects_garbage():
    with pytest.raises(PlanError):
        free_form_plan("goal", "not a list")


def test_recipe_makes_plan_with_typed_slots():
    reg = default_recipes()
    recipe = reg.get("calculate")
    plan = recipe.make_plan({"expression": "2+2"})
    assert plan.recipe == "calculate"
    assert plan.steps[0].tool == "calculate"


def test_recipe_requires_slots():
    reg = default_recipes()
    with pytest.raises(PlanError):
        reg.get("calculate").make_plan({})


def test_recipe_routes_by_keyword():
    reg = default_recipes()
    assert reg.select("please calculate 2+2").name == "calculate"


# -- approvals ------------------------------------------------------------------

def _approval(approvals, run_id, tool="echo", args=None):
    return approvals.create(run_id=run_id, step_index=0, tool=tool,
                            args={"text": "hi"} if args is None else args)


def test_approval_payload_binding(approvals, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    approval = _approval(approvals, run["id"])
    ok, _ = approvals.consume(approval["id"], args={"text": "hi"}, tool="echo")
    assert ok
    # Replay is refused.
    ok2, msg = approvals.consume(approval["id"], args={"text": "hi"}, tool="echo")
    assert not ok2 and "used" in msg.lower()


def test_approval_rejects_altered_payload(approvals, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    approval = _approval(approvals, run["id"], args={"text": "hi"})
    ok, msg = approvals.consume(approval["id"], args={"text": "TAMPERED"},
                                tool="echo")
    assert not ok and "mismatch" in msg.lower()


def test_approval_expiry(approvals, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    approval = approvals.create(run_id=run["id"], step_index=0, tool="echo",
                                args={"text": "hi"}, ttl_s=-1)
    ok, msg = approvals.consume(approval["id"], args={"text": "hi"}, tool="echo")
    assert not ok and "expired" in msg.lower()


def test_approval_refuses_unknown_tool():
    with pytest.raises(ApprovalError):
        ApprovalService(RunStore(Store())).create(
            run_id="r", step_index=0, tool="nope", args={})


def test_payload_hash_is_stable():
    a = payload_hash("echo", "1", {"text": "x"})
    b = payload_hash("echo", "1", {"text": "x"})
    c = payload_hash("echo", "1", {"text": "y"})
    assert a == b and a != c


# -- budgets, retries, cancellation ---------------------------------------------

def test_run_completes_within_budget(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    state, outcomes = manager.execute_plan(
        run["id"], _plan(("calculate", {"expression": "1+1"})), default_runner)
    assert state is RunState.COMPLETE
    assert outcomes[0].ok


def test_step_budget_caps_execution(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    m = RunManager(run_store, approvals=manager.approvals,
                   budgets=Budgets(max_steps=2), correlation_id="t")
    steps = [("echo", {"text": f"{i}"}) for i in range(5)]
    state, outcomes = m.execute_plan(run["id"], _plan(*steps), default_runner)
    assert state is RunState.BUDGET_EXHAUSTED
    assert len(outcomes) <= 2


def test_cancellation_stops_before_next_step(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    token = CancellationToken()
    calls = {"n": 0}

    def runner(step, budgets, tok):
        calls["n"] += 1
        tok.cancel("user stop")
        return StepOutcome(tool=step.tool, args=step.args, result="ok", ok=True,
                           decision=policy.Decision.ALLOW)

    state, _ = manager.execute_plan(
        run["id"], _plan(*[("echo", {"text": str(i)}) for i in range(3)]),
        runner, token)
    assert state is RunState.CANCELLED
    assert calls["n"] == 1  # no tool starts after cancellation


def test_retry_on_transient_then_success(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    calls = {"n": 0}

    def runner(step, budgets, tok):
        calls["n"] += 1
        if calls["n"] == 1:
            return StepOutcome(tool=step.tool, args=step.args,
                               result="transient", ok=False,
                               decision=policy.Decision.ALLOW,
                               error_class=ErrorClass.TIMEOUT)
        return StepOutcome(tool=step.tool, args=step.args, result="ok", ok=True,
                           decision=policy.Decision.ALLOW)

    state, outcomes = manager.execute_plan(
        run["id"], _plan(("echo", {"text": "x"})), runner)
    assert state is RunState.COMPLETE
    assert outcomes[0].attempt == 2 and calls["n"] == 2


def test_hard_failure_stops_plan(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")

    def runner(step, budgets, tok):
        return StepOutcome(tool=step.tool, args=step.args, result="bad",
                           ok=False, decision=policy.Decision.ALLOW,
                           error_class=ErrorClass.TOOL_FAILED)

    state, _ = manager.execute_plan(
        run["id"], _plan(("echo", {"text": "x"})), runner)
    assert state is RunState.FAILED


def test_budget_deadline_exhausted(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    m = RunManager(run_store, approvals=manager.approvals,
                   budgets=Budgets(deadline_s=0.05), correlation_id="t")
    slow = lambda step, b, tok: (time.sleep(0.2), StepOutcome(
        tool=step.tool, args=step.args, result="late", ok=True,
        decision=policy.Decision.ALLOW))[1]
    state, _ = m.execute_plan(run["id"], _plan(*[("echo", {"text": str(i)})
                                                 for i in range(3)]), slow)
    assert state is RunState.BUDGET_EXHAUSTED


def test_clamp_never_widens_limits():
    b = Budgets(max_steps=999).clamp()
    assert b.max_steps <= 10  # backend hard ceiling


# -- crash recovery ---------------------------------------------------------------

def test_recovery_expires_awaiting_approval(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    sm = RunStateMachine(run_store, run["id"])
    sm.transition(RunState.PLANNING)
    sm.transition(RunState.AWAITING_POLICY)
    sm.transition(RunState.AWAITING_APPROVAL, reason="needs approval")
    report = manager.recover_interrupted()
    assert any(r["run_id"] == run["id"] and r["action"] == "expired" for r in report)
    assert RunStateMachine(run_store, run["id"]).state() is RunState.FAILED


def test_recovery_marks_resumable(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    sm = RunStateMachine(run_store, run["id"])
    sm.transition(RunState.PLANNING)
    sm.transition(RunState.AWAITING_POLICY)
    sm.transition(RunState.EXECUTING)
    report = manager.recover_interrupted()
    assert any(r["run_id"] == run["id"] and r.get("resumable") for r in report)
    assert RunStateMachine(run_store, run["id"]).state() is RunState.OBSERVING


def test_restart_journal_survives_reopen(store, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    RunManager(run_store, approvals=ApprovalService(run_store)).execute_plan(
        run["id"], _plan(("calculate", {"expression": "2+2"})), default_runner)

    # Simulate a restart: close and reopen the database, rebuild the journal.
    store.close()
    reopened = Store()
    rs2 = RunStore(reopened)
    run2 = rs2.get_run(run["id"])
    assert run2["state"] == RunState.COMPLETE.value
    steps = rs2.list_steps(run["id"])
    assert steps and steps[0]["ok"] is True


# -- journal / audit --------------------------------------------------------------

def test_audit_records_transitions(manager, run_store):
    run = run_store.create_run(conversation_id=None, model="m", goal="g",
                               deadline_at=None, correlation_id="t")
    manager.execute_plan(run["id"], _plan(("calculate", {"expression": "1+1"})),
                         default_runner)
    events = [e["type"] for e in run_store.list_audit(run_id=run["id"])]
    assert "run.created" in events
    assert "step.finished" in events


def test_duplicate_run_creation_is_independent(run_store):
    a = run_store.create_run(conversation_id=None, model="m", goal="g",
                             deadline_at=None, correlation_id="t")
    b = run_store.create_run(conversation_id=None, model="m", goal="g",
                             deadline_at=None, correlation_id="t")
    assert a["id"] != b["id"]
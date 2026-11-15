"""Run state machine for the Phase 3 bounded agent runtime.

Architecture v1.3.2 §4.1: the states, the allowed transitions and the journal
hook. Transitions are code, not prompts: a step cannot execute unless the
previous state was Awaiting policy with an allow decision (and an approval where
required). Every transition is journalled in SQLite before the next action
(§4.4 crash recovery).

The machine itself holds no I/O: ``RunStateMachine`` is a pure object over a
:class:`~run_store.RunStore`, so the same transition rules are exercised by the
run manager at runtime and by tests.
"""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from run_store import RunStore


class RunState(str, Enum):
    RECEIVED = "received"
    PLANNING = "planning"
    AWAITING_POLICY = "awaiting_policy"
    AWAITING_APPROVAL = "awaiting_approval"
    EXECUTING = "executing"
    OBSERVING = "observing"
    REPLANNING = "replanning"
    ANSWERING = "answering"
    VALIDATING = "validating"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DENIED = "denied"
    BUDGET_EXHAUSTED = "budget_exhausted"


TERMINAL_STATES = frozenset({
    RunState.COMPLETE,
    RunState.FAILED,
    RunState.CANCELLED,
    RunState.DENIED,
    RunState.BUDGET_EXHAUSTED,
})

#: States a run may sit in with no worker attached (Architecture §4.4).
RESUMABLE_STATES = frozenset({
    RunState.PLANNING,
    RunState.OBSERVING,
    RunState.ANSWERING,
})

_ALLOWED: dict[RunState, frozenset[RunState]] = {
    RunState.RECEIVED: frozenset({RunState.PLANNING, RunState.CANCELLED, RunState.FAILED}),
    RunState.PLANNING: frozenset({
        RunState.AWAITING_POLICY, RunState.ANSWERING, RunState.COMPLETE,
        RunState.FAILED, RunState.CANCELLED, RunState.DENIED,
        RunState.BUDGET_EXHAUSTED,
    }),
    RunState.AWAITING_POLICY: frozenset({
        RunState.AWAITING_APPROVAL, RunState.EXECUTING, RunState.DENIED,
        RunState.PLANNING, RunState.CANCELLED, RunState.FAILED,
    }),
    RunState.AWAITING_APPROVAL: frozenset({
        RunState.EXECUTING, RunState.AWAITING_POLICY, RunState.DENIED,
        RunState.CANCELLED, RunState.FAILED,
    }),
    RunState.EXECUTING: frozenset({
        RunState.OBSERVING, RunState.FAILED, RunState.CANCELLED,
    }),
    RunState.OBSERVING: frozenset({
        RunState.REPLANNING, RunState.COMPLETE, RunState.FAILED,
        RunState.CANCELLED, RunState.BUDGET_EXHAUSTED,
    }),
    RunState.REPLANNING: frozenset({
        RunState.PLANNING, RunState.ANSWERING, RunState.COMPLETE,
        RunState.FAILED, RunState.CANCELLED, RunState.DENIED,
        RunState.BUDGET_EXHAUSTED,
    }),
    RunState.ANSWERING: frozenset({
        RunState.VALIDATING, RunState.COMPLETE, RunState.FAILED,
        RunState.CANCELLED,
    }),
    RunState.VALIDATING: frozenset({
        RunState.COMPLETE, RunState.ANSWERING, RunState.FAILED,
        RunState.CANCELLED,
    }),
    RunState.COMPLETE: frozenset(),
    RunState.FAILED: frozenset(),
    RunState.CANCELLED: frozenset(),
    RunState.DENIED: frozenset(),
    RunState.BUDGET_EXHAUSTED: frozenset(),
}


class TransitionError(Exception):
    """An illegal state transition was requested."""


def can_transition(current: RunState, target: RunState) -> bool:
    return target in _ALLOWED.get(current, frozenset())


class RunStateMachine:
    """Guardian of the run lifecycle for one run ID."""

    def __init__(self, store: "RunStore", run_id: str) -> None:
        self.store = store
        self.run_id = run_id

    # -- reads ---------------------------------------------------------------

    def state(self) -> RunState:
        return RunState(self.store.get_run_state(self.run_id))

    def is_terminal(self) -> bool:
        return self.state() in TERMINAL_STATES

    # -- writes --------------------------------------------------------------

    def transition(self, target: RunState, *, reason: str = "",
                   detail: dict | None = None) -> RunState:
        """Move to ``target`` and journal the change before returning.

        Raises TransitionError on an illegal edge so a bug in the controller
        fails loudly rather than silently skipping a gate.
        """
        current = self.state()
        if target == current:
            return current
        if not can_transition(current, target):
            raise TransitionError(
                f"Illegal run transition {current.value} -> {target.value} "
                f"for run {self.run_id}.")
        self.store.set_run_state(self.run_id, target, reason=reason, detail=detail)
        return target
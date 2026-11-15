"""Runtime service: the bridge between HTTP, the run manager and the journal.

The HTTP layer stays thin (parse, authenticate, call, stream). This module owns
the decisions that must be identical at runtime and in tests:

* which tools are *offered* (switch + tier filtered, so only enabled, safe or
  approved-eligible contracts are ever proposed);
* how a planner proposal becomes a :class:`~planner.Plan`;
* how a run is executed, journaled and streamed as events.

It is deliberately free of FastAPI imports so it can be unit-tested directly.
"""

from __future__ import annotations

import time
from typing import Any, Callable

import tool_registry
from approvals import ApprovalService
from contracts import RiskTier, ToolContract
from planner import Plan, free_form_plan
from run_manager import (Budgets, CancellationToken, RunManager, StepOutcome,
                         default_runner)
from run_state import RunState, RunStateMachine
from run_store import RunStore


class RuntimeService:
    """One shared instance per process, backed by the durable run store."""

    def __init__(self, run_store: RunStore, *, correlation_id: str = "api",
                 path_scope_ok: Callable[[ToolContract, dict[str, Any]], bool]
                 | None = None,
                 switch_on: Callable[[str | None], bool] | None = None,
                 budgets: Budgets | None = None) -> None:
        self.store = run_store
        self.correlation_id = correlation_id
        self.approvals = ApprovalService(run_store, correlation_id=correlation_id)
        self._path_scope_ok = path_scope_ok or (lambda _c, _a: True)
        self._switch_on = switch_on or (lambda _s: True)
        self._budgets = budgets or Budgets()

    # -- discovery -----------------------------------------------------------

    def offered_tools(self) -> list[dict[str, Any]]:
        """Tools the model may be offered: enabled, and tier-appropriate.

        Safe tools are always offered. Elevated / controlled-write tools are
        only *offered* when their feature switch is on, and even then every
        call still needs a one-time approval. A disabled tool is never shown,
        so a proposal cannot even name it.
        """
        out = []
        for contract in tool_registry.all_contracts():
            if contract.switch is not None and not self._switch_on(contract.switch):
                continue
            out.append({
                "name": contract.name,
                "version": contract.version,
                "description": contract.description,
                "risk": contract.risk.value,
                "side_effect": contract.side_effect.value,
                "requires_approval": contract.risk is not RiskTier.SAFE,
                "owner": contract.owner,
            })
        return out

    def tool_specs_for_model(self) -> list[dict[str, Any]]:
        """Ollama tool definitions for the currently offered contracts."""
        allowed = {t["name"] for t in self.offered_tools()}
        return [c.ollama_spec() for c in tool_registry.all_contracts()
                if c.name in allowed]

    # -- planning ------------------------------------------------------------

    def plan_from_recipe(self, recipe_name: str, slots: dict[str, Any]
                         ) -> tuple[Plan, str]:
        reg: RecipeRegistry = self._recipes()
        recipe = reg.get(recipe_name)
        if recipe is None:
            raise PlanError(f"Unknown recipe '{recipe_name}'.")
        return recipe.make_plan(slots), recipe.name

    def plan_from_goal(self, goal: str,
                       model_steps: list[dict[str, Any]] | None = None
                       ) -> tuple[Plan, str]:
        """Recipe first, then bounded free-form (Architecture §4.3).

        ``model_steps`` is untrusted model output; it is validated and capped by
        :func:`free_form_plan`. When no recipe matches and no usable model steps
        exist, the caller may fall back to a direct answer (empty plan).

        Returns (plan, recipe_name). ``recipe_name`` is empty for a free-form
        plan; a recipe that matches but needs typed slots is reported by
        :meth:`matched_recipe` so the caller can ask for them.
        """
        recipe = self._recipes().select(goal)
        if recipe is not None:
            return Plan(steps=[], recipe=recipe.name,
                        summary=goal.strip()[:600]), recipe.name
        if model_steps:
            return free_form_plan(goal, model_steps), ""
        return Plan(steps=[], summary=goal.strip()[:600]), ""

    def matched_recipe(self, goal: str) -> str | None:
        """The recipe a goal routes to, if any (caller then fills typed slots)."""
        recipe = self._recipes().select(goal)
        return recipe.name if recipe else None

    def _recipes(self):
        from planner import default_recipes
        return default_recipes()

    # -- model planner (Phase 3.5) -------------------------------------------

    async def plan_from_goal_model(self, goal: str, *,
                                   provider: Any = None,
                                   model: str | None = None,
                                   repair: bool = True) -> Plan:
        """Ask the local model to turn a goal into a bounded plan.

        The model is an untrusted proposer (ADR-004): its output is parsed as
        JSON, validated against :class:`Plan` and capped at
        :data:`MAX_FREE_STEPS`. Invalid output gets one repair attempt, then a
        :class:`PlanError` — the run then asks the user or fails cleanly
        (Architecture §4.3). This never executes a tool; it only proposes.
        """
        from model_planner import propose_plan
        return await propose_plan(goal, provider=provider, model=model,
                                  repair=repair)

    # -- execution -----------------------------------------------------------

    def start_run(self, *, conversation_id: str | None, model: str | None,
                  goal: str, plan: Plan,
                  budgets: Budgets | None = None
                  ) -> tuple[str, CancellationToken]:
        """Create a run, journal it and return (run_id, token)."""
        run = self.store.create_run(
            conversation_id=conversation_id, model=model, goal=goal,
            deadline_at=time.time() + (budgets or self._budgets).deadline_s,
            correlation_id=self.correlation_id)
        return run["id"], CancellationToken()

    def manager(self) -> RunManager:
        return RunManager(
            self.store, approvals=self.approvals, budgets=self._budgets,
            correlation_id=self.correlation_id,
            path_scope_ok=self._path_scope_ok, switch_on=self._switch_on)

    def execute(self, run_id: str, plan: Plan,
                token: CancellationToken | None = None,
                runner: Callable | None = None
                ) -> tuple[RunState, list[StepOutcome]]:
        manager = self.manager()
        return manager.execute_plan(run_id, plan, runner or default_runner, token)

    def approve_and_resume(self, run_id: str, approval_id: str,
                           token: CancellationToken | None = None,
                           runner: Callable | None = None
                           ) -> tuple[RunState, StepOutcome]:
        manager = self.manager()
        return manager.resume_with_approval(run_id, approval_id,
                                            runner or default_runner, token)

    def deny(self, run_id: str, approval_id: str, *, reason: str = "denied by user"
             ) -> RunState:
        return self.manager().deny_approval(run_id, approval_id, reason=reason)

    def cancel(self, run_id: str, token: CancellationToken,
               reason: str = "cancelled by user") -> RunState:
        token.cancel(reason)
        sm = RunStateMachine(self.store, run_id)
        if sm.is_terminal():
            return sm.state()
        sm.transition(RunState.CANCELLED, reason=reason)
        return sm.state()

    # -- inspection ----------------------------------------------------------

    def run_detail(self, run_id: str) -> dict[str, Any] | None:
        run = self.store.get_run(run_id)
        if run is None:
            return None
        return {
            "run": run,
            "steps": self.store.list_steps(run_id),
            "approvals": self.approvals.list_pending(run_id),
            "audit": self.store.list_audit(run_id=run_id),
        }

    def recover(self) -> list[dict[str, Any]]:
        return self.manager().recover_interrupted()
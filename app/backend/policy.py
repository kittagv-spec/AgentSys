"""Deterministic policy engine for the Phase 3 agent runtime.

Architecture v1.3.2 §1 and Product Plan v1.3.2 §12: a model response is an
untrusted proposal, and only deterministic backend code authorizes tools,
approves actions and advances the state machine. The policy engine is the fixed
(non-switchable) layer that decides allow / deny / require-approval for a
validated proposal, against the tool's contract, the feature switches, the path
scope and the run budgets.

Nothing here calls a model, touches the network or reads the clock in a way
that can change a decision: given the same inputs the decision is always the
same. That property is what the Hypothesis tests in ``test_phase3.py`` assert.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

from contracts import ErrorClass, RiskTier, SideEffect, ToolContract
import tool_registry


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


#: A tool of this risk tier never auto-executes, whatever the switch says.
APPROVAL_REQUIRED_TIERS = frozenset({RiskTier.ELEVATED, RiskTier.CONTROLLED_WRITE})

#: Tier -> the default feature-switch state (Product Plan §11).
TIER_DEFAULT_ON = {
    RiskTier.SAFE: True,
    RiskTier.ELEVATED: False,
    RiskTier.CONTROLLED_WRITE: False,
}


@dataclass(frozen=True)
class PolicyInput:
    """Everything the decision may depend on."""

    tool: str
    args: dict[str, Any]
    risk: RiskTier
    side_effect: SideEffect
    scopes: tuple[str, ...]
    switch: str | None
    switch_on: bool
    path_scope_ok: bool = True
    approval_present: bool = False
    approval_valid: bool = False
    budget_exhausted: bool = False


@dataclass(frozen=True)
class PolicyDecision:
    decision: Decision
    reason: str
    error_class: ErrorClass | None = None
    risk: RiskTier = RiskTier.SAFE
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def allowed(self) -> bool:
        return self.decision is Decision.ALLOW

    @property
    def needs_approval(self) -> bool:
        return self.decision is Decision.REQUIRE_APPROVAL


def _deny(reason: str, error_class: ErrorClass, risk: RiskTier,
          **detail: Any) -> PolicyDecision:
    return PolicyDecision(Decision.DENY, reason, error_class, risk, detail)


def evaluate(proposal: PolicyInput, *, registry: Any = None) -> PolicyDecision:
    """Decide what may happen to one validated tool proposal.

    Order matters and is fixed:
      1. the tool must exist, be enabled, and match its contract version;
      2. the run must still have budget;
      3. a path-scoped tool must resolve inside the approved folders;
      4. an elevated / controlled-write tool needs a valid, one-time approval.
    Only then is the call allowed.
    """
    reg = registry or tool_registry
    contract: ToolContract | None = reg.get(proposal.tool)
    if contract is None:
        return _deny(f"Unknown tool '{proposal.tool}'.", ErrorClass.UNKNOWN_TOOL,
                     proposal.risk)

    # The caller must pass the contract's own risk tier; a mismatch means the
    # proposal was built against a stale or forged contract.
    if proposal.risk != contract.risk or proposal.side_effect != contract.side_effect:
        return _deny("Tool proposal does not match its registered contract.",
                     ErrorClass.POLICY_DENIED, contract.risk)

    if proposal.switch is not None and not proposal.switch_on:
        return _deny(f"Tool '{proposal.tool}' is disabled by its feature switch.",
                     ErrorClass.DISABLED, contract.risk,
                     switch=proposal.switch)

    if proposal.budget_exhausted:
        return _deny("Run budget is exhausted.",
                     ErrorClass.POLICY_DENIED, contract.risk)

    if "path" in contract.scopes and not proposal.path_scope_ok:
        return _deny(
            f"'{proposal.args.get('path', '')}' is outside the approved folders.",
            ErrorClass.POLICY_DENIED, contract.risk)

    if contract.risk in APPROVAL_REQUIRED_TIERS:
        if not proposal.approval_present:
            return PolicyDecision(Decision.REQUIRE_APPROVAL,
                                  f"Tool '{proposal.tool}' requires one-time user approval.",
                                  ErrorClass.APPROVAL_REQUIRED, contract.risk)
        if not proposal.approval_valid:
            return _deny("Approval is missing, expired, used or does not match the payload.",
                         ErrorClass.APPROVAL_REPLAY, contract.risk)
        return PolicyDecision(Decision.ALLOW, "Approved one-time payload matches.",
                              None, contract.risk, {"approval": True})

    # Safe tier: schema-validated, logged, no per-call approval.
    return PolicyDecision(Decision.ALLOW, "Safe-tier tool within policy.",
                          None, contract.risk)


def default_switch_state(contract: ToolContract) -> bool:
    """Whether a tool's feature switch defaults to on (Product Plan §11)."""
    return TIER_DEFAULT_ON.get(contract.risk, False)
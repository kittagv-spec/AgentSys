"""Typed tool contracts for the AgentSys agent runtime (Phase 3).

Implements the Architecture v1.3.2 §8.1 contract: every tool declares a name
and version, a typed input and output schema, a risk tier, a side-effect class,
its scopes, a timeout and output cap, a feature switch, an idempotency note and
an owner module.

The model is an untrusted proposer (ADR-004): it may only name a tool and
suggest arguments. Validation, authorization and execution are deterministic
backend code. The executor refuses anything that is unregistered, disabled,
version-mismatched or schema-invalid.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class RiskTier(str, Enum):
    """Product Plan v1.3.2 §11 risk tiers."""

    SAFE = "safe"                  # On by default, schema-validated and logged
    ELEVATED = "elevated"          # Off by default, per-action approval
    CONTROLLED_WRITE = "controlled_write"  # Off, diff + exact-payload approval


class SideEffect(str, Enum):
    NONE = "none"
    READ = "read"
    WRITE = "write"


class ErrorClass(str, Enum):
    """Audited error classes (Architecture v1.3.2 §4.1 / §8.2)."""

    UNKNOWN_TOOL = "unknown_tool"
    DISABLED = "disabled"
    VERSION_MISMATCH = "version_mismatch"
    INVALID_ARGUMENTS = "invalid_arguments"
    POLICY_DENIED = "policy_denied"
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_DENIED = "approval_denied"
    APPROVAL_EXPIRED = "approval_expired"
    APPROVAL_REPLAY = "approval_replay"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    TRANSIENT = "transient"
    TOOL_FAILED = "tool_failed"


#: Default per-tool timeout (seconds) and result cap (characters).
DEFAULT_TIMEOUT_S = 20.0
DEFAULT_OUTPUT_CAP = 8_000

#: Errors the executor may retry once per step (Architecture §4.2).
TRANSIENT_ERRORS = frozenset(
    {ErrorClass.TIMEOUT, ErrorClass.TRANSIENT, ErrorClass.TOOL_FAILED})


@dataclass(frozen=True)
class ToolContract:
    """Immutable, versioned declaration of one registered tool."""

    name: str
    version: str
    description: str
    parameters: dict[str, Any]
    risk: RiskTier = RiskTier.SAFE
    side_effect: SideEffect = SideEffect.NONE
    scopes: tuple[str, ...] = ()          # e.g. ("path",) or ("domain",)
    switch: str | None = None             # feature-switch key; None = always on
    timeout_s: float = DEFAULT_TIMEOUT_S
    output_cap: int = DEFAULT_OUTPUT_CAP
    idempotent: bool = True
    owner: str = "agentsys.tools"
    run: Callable[[dict[str, Any]], str] | None = field(default=None, repr=False)

    def ollama_spec(self) -> dict[str, Any]:
        """The Ollama /api/chat `tools` entry for this contract."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ContractError(Exception):
    """A contract is malformed at registration time."""


def _check_json_schema(schema: Any, path: str = "parameters") -> None:
    if not isinstance(schema, dict):
        raise ContractError(f"{path} must be an object schema.")
    if schema.get("type") != "object":
        raise ContractError(f"{path} must declare type 'object'.")
    props = schema.get("properties", {})
    if not isinstance(props, dict):
        raise ContractError(f"{path}.properties must be an object.")
    for key, sub in props.items():
        if not isinstance(key, str) or not key:
            raise ContractError(f"{path}.properties has an empty name.")
        if not isinstance(sub, dict) or "type" not in sub:
            raise ContractError(f"{path}.properties.{key} needs a 'type'.")
    required = schema.get("required", [])
    if not isinstance(required, list) or not all(isinstance(r, str) for r in required):
        raise ContractError(f"{path}.required must be a list of names.")
    for name in required:
        if name not in props:
            raise ContractError(f"{path}.required names unknown property {name!r}.")


def make_tool(
    *,
    name: str,
    version: str,
    description: str,
    parameters: dict[str, Any],
    run: Callable[[dict[str, Any]], str],
    risk: RiskTier = RiskTier.SAFE,
    side_effect: SideEffect = SideEffect.NONE,
    scopes: tuple[str, ...] = (),
    switch: str | None = None,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    output_cap: int = DEFAULT_OUTPUT_CAP,
    idempotent: bool = True,
    owner: str = "agentsys.tools",
) -> ToolContract:
    """Build and validate one tool contract."""
    if not name or not isinstance(name, str):
        raise ContractError("Tool name is required.")
    if not version:
        raise ContractError(f"Tool {name!r} needs a version.")
    if not callable(run):
        raise ContractError(f"Tool {name!r} needs a callable run().")
    if timeout_s <= 0:
        raise ContractError(f"Tool {name!r} timeout must be positive.")
    if output_cap <= 0:
        raise ContractError(f"Tool {name!r} output cap must be positive.")
    _check_json_schema(parameters)
    return ToolContract(
        name=name, version=version, description=description,
        parameters=parameters, run=run, risk=risk, side_effect=side_effect,
        scopes=tuple(scopes), switch=switch, timeout_s=float(timeout_s),
        output_cap=int(output_cap), idempotent=idempotent, owner=owner)


def validate_arguments(
    contract: ToolContract, args: Any
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate and coerce model-supplied arguments against the contract.

    Returns (arguments, None) on success or (None, message) on failure. Only
    declared properties are kept; unknown keys are rejected so a proposal
    cannot smuggle extra data past the schema. Kept deliberately small rather
    than pulling in a JSON-Schema dependency for the V1 type set.
    """
    if args is None or args == "":
        args = {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return None, "Tool arguments were not valid JSON."
    if not isinstance(args, dict):
        return None, "Tool arguments must be a JSON object."

    schema = contract.parameters
    props: dict[str, Any] = schema.get("properties", {})
    required: list[str] = schema.get("required", [])

    unknown = sorted(set(args) - set(props))
    if unknown:
        return None, f"Unknown argument(s): {', '.join(unknown)}."

    missing = [k for k in required if k not in args or args[k] is None]
    if missing:
        return None, f"Missing required argument(s): {', '.join(missing)}."

    clean: dict[str, Any] = {}
    for key, spec in props.items():
        if key not in args or args[key] is None:
            continue
        value = args[key]
        expected = spec.get("type")
        if not _matches_type(value, expected):
            return None, f"Argument {key!r} must be of type {expected}."
        if expected == "string":
            value = str(value)
            enum = spec.get("enum")
            if isinstance(enum, list) and value not in enum:
                return None, f"Argument {key!r} must be one of: {', '.join(map(str, enum))}."
        elif expected == "integer":
            value = int(value)
            minimum, maximum = spec.get("minimum"), spec.get("maximum")
            if minimum is not None and value < minimum:
                return None, f"Argument {key!r} must be >= {minimum}."
            if maximum is not None and value > maximum:
                return None, f"Argument {key!r} must be <= {maximum}."
        elif expected == "number":
            value = float(value)
        clean[key] = value
    return clean, None


def _matches_type(value: Any, expected: Any) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return True
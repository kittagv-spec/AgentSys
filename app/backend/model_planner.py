"""Model-driven planner for the Phase 3.5 agent runtime.

Connects the local :class:`ModelProvider` (Ollama) to ``planner.py`` so a
natural-language goal becomes a validated, bounded :class:`~planner.Plan`.

Trust rule (ADR-004): the model is an untrusted proposer. The reply is treated
as untrusted text — it must parse as JSON, validate against the plan schema and
fit the step budget. Invalid output gets exactly one repair attempt, then the
planner fails cleanly (Architecture §4.3). No tool is executed here; this only
produces a proposal the run manager still has to authorize step by step.

The system prompt and the offered-tool list are a stable prefix so Ollama can
reuse its prompt cache (Architecture §5.2). Nothing volatile (timestamps, run
IDs) appears before the goal text.
"""

from __future__ import annotations

import json
from typing import Any

import tool_registry
from contracts import RiskTier
from planner import MAX_FREE_STEPS, Plan, PlanError, free_form_plan

DEFAULT_PLANNER_MODEL = "phi4-mini:4b"

_SYSTEM = (
    "You are the AgentSys planner. Convert the user's goal into a short JSON "
    "plan of tool calls. Reply with ONLY a JSON object of the form "
    '{"steps": [{"tool": "<name>", "args": {...}}]} and nothing else. '
    "Use at most __MAX_STEPS__ steps. Only use tools from the list. "
    "If the goal is a greeting, small talk, or needs no tool, reply with "
    '{"steps": []}.'
)


def _tool_lines(offered: list[dict[str, Any]]) -> str:
    lines = ["Available tools:"]
    for tool in offered:
        lines.append(f'- {tool["name"]}: {tool["description"]} '
                     f'args schema: {json.dumps(tool.get("parameters", {}))}')
    return "\n".join(lines)


def _extract_json(text: str) -> str:
    """Pull the first complete JSON object out of model text."""
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`").strip()
        if s.lower().startswith("json"):
            s = s[4:].strip()
    start = s.find("{")
    if start == -1:
        return ""
    depth = 0
    in_str = False
    escaped = False
    for i in range(start, len(s)):
        ch = s[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[start:i + 1]
    return ""


def _parse_plan(text: str, goal: str) -> Plan:
    raw = _extract_json(text)
    if not raw:
        raise PlanError("Planner did not return a JSON object.")
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise PlanError(f"Planner returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict) or "steps" not in data:
        raise PlanError("Planner JSON must have a 'steps' array.")
    steps = data["steps"]
    if not isinstance(steps, list):
        raise PlanError("Planner 'steps' must be an array.")
    if len(steps) > MAX_FREE_STEPS:
        raise PlanError(f"Plan exceeds the {MAX_FREE_STEPS}-step budget.")
    known = {c.name for c in tool_registry.all_contracts()}
    for s in steps:
        if not isinstance(s, dict) or s.get("tool") not in known:
            name = s.get("tool") if isinstance(s, dict) else s
            raise PlanError(f"Unknown tool in plan: {name!r}.")
    return free_form_plan(goal, steps)


async def _call_model(provider: Any, model: str, system: str, user: str) -> str:
    """Run one non-streaming chat call and return the concatenated text."""
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": user}]
    parts: list[str] = []
    async for chunk in provider.stream_chat(model=model, messages=messages):
        if chunk.get("done"):
            break
        delta = (chunk.get("message") or {}).get("content") or ""
        if delta:
            parts.append(delta)
    return "".join(parts)


async def propose_plan(goal: str, *, provider: Any = None, model: str | None = None,
                       repair: bool = True) -> Plan:
    """Propose a bounded plan for ``goal`` using the local model.

    Raises :class:`PlanError` if the model cannot produce a valid plan even
    after one repair. Never raises for a legitimately empty plan.
    """
    if provider is None:
        raise PlanError("No model provider configured for planning.")
    goal = (goal or "").strip()
    if not goal:
        raise PlanError("A goal is required to plan.")
    model = model or DEFAULT_PLANNER_MODEL

    offered = [c for c in tool_registry.all_contracts()
               if c.risk is RiskTier.SAFE or c.switch is None]
    system = _SYSTEM.replace("__MAX_STEPS__", str(MAX_FREE_STEPS)) + "\n\n" + _tool_lines(
        [{"name": c.name, "description": c.description,
          "parameters": c.parameters} for c in offered])

    text = await _call_model(provider, model, system, goal)
    try:
        return _parse_plan(text, goal)
    except PlanError:
        if not repair:
            raise
        # One repair: re-ask, returning the error so the model can correct.
        repair_user = (
            f"Your previous reply was not a valid plan. Reply with ONLY a JSON "
            f'object {{"steps": [...]}} using at most {MAX_FREE_STEPS} steps. '
            f"Goal: {goal}")
        text = await _call_model(provider, model, system, repair_user)
        return _parse_plan(text, goal)
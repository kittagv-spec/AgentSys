"""Phase 3.5 tests: model planner + file-tool contracts.

No network. The planner is exercised with a deterministic stub provider so the
trust rule (model output is untrusted, must parse + validate + fit the budget)
is tested without a live Ollama.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import pytest

import model_planner
import tool_registry
from contracts import RiskTier
from model_planner import propose_plan
from planner import MAX_FREE_STEPS, PlanError


class StubProvider:
    """Deterministic provider that replays scripted replies in order."""

    def __init__(self, replies: list[str]):
        self._replies = list(replies)
        self.calls: list[str] = []

    async def stream_chat(self, *, model: str, messages: list[dict[str, Any]],
                          tools=None, options=None) -> AsyncIterator[dict[str, Any]]:
        content = self._replies.pop(0)
        self.calls.append(content)
        yield {"message": {"role": "assistant", "content": content}}
        yield {"done": True}


# -- file tools are typed, scoped, SAFE contracts ---------------------------

def test_file_tools_registered():
    for name in ("list_directory", "read_text_file"):
        c = tool_registry.get(name)
        assert c is not None
        assert c.risk is RiskTier.SAFE
        assert "path" in c.scopes


def test_calculator_still_registered():
    assert tool_registry.get("calculate") is not None


# -- planner happy path -----------------------------------------------------

def test_plan_from_valid_json():
    reply = json.dumps({"steps": [
        {"tool": "list_directory", "args": {"path": "D:/x"}},
        {"tool": "read_text_file", "args": {"path": "D:/x/a.txt"}},
    ]})
    plan = __import__("asyncio").run(propose_plan("show me D:/x", provider=StubProvider([reply])))
    assert [s.tool for s in plan.steps] == ["list_directory", "read_text_file"]


def test_plan_empty_for_greeting():
    plan = __import__("asyncio").run(
        propose_plan("hi", provider=StubProvider(['{"steps": []}'])))
    assert plan.steps == []


def test_plan_strips_code_fence():
    reply = "```json\n" + json.dumps(
        {"steps": [{"tool": "calculate", "args": {"expression": "1+1"}}]}) + "\n```"
    plan = __import__("asyncio").run(propose_plan("calc", provider=StubProvider([reply])))
    assert plan.steps[0].tool == "calculate"


# -- untrusted-output handling ----------------------------------------------

def test_plan_repair_on_bad_json():
    prov = StubProvider(["not json", json.dumps(
        {"steps": [{"tool": "echo", "args": {"text": "x"}}]})])
    plan = __import__("asyncio").run(propose_plan("echo x", provider=prov, repair=True))
    assert len(prov.calls) == 2  # one repair
    assert plan.steps[0].tool == "echo"


def test_plan_fails_after_one_repair():
    prov = StubProvider(["nope", "still nope"])
    with pytest.raises(PlanError):
        __import__("asyncio").run(propose_plan("x", provider=prov, repair=True))
    assert len(prov.calls) == 2


def test_plan_no_repair_raises_immediately():
    prov = StubProvider(["nope"])
    with pytest.raises(PlanError):
        __import__("asyncio").run(propose_plan("x", provider=prov, repair=False))
    assert len(prov.calls) == 1


def test_plan_caps_step_count():
    steps = [{"tool": "echo", "args": {"text": str(i)}} for i in range(MAX_FREE_STEPS + 5)]
    reply = json.dumps({"steps": steps})
    # First call: too many steps -> PlanError; repair also too many -> PlanError.
    with pytest.raises(PlanError):
        __import__("asyncio").run(
            propose_plan("many", provider=StubProvider([reply, reply])))


def test_plan_rejects_unknown_tool():
    reply = json.dumps({"steps": [{"tool": "rm_rf", "args": {}}]})
    with pytest.raises(PlanError):
        __import__("asyncio").run(
            propose_plan("bad", provider=StubProvider([reply, reply])))


def test_document_recipes_use_search_documents():
    from planner import default_recipes

    registry = default_recipes()
    comparison = registry.get("compare_documents").make_plan({"topic": "budget"})
    found = registry.get("find_across_files").make_plan({"query": "roadmap"})

    assert [step.tool for step in comparison.steps] == ["search_documents", "search_documents"]
    assert [step.tool for step in found.steps] == ["search_documents"]
"""Planner and recipe framework for the Phase 3 agent runtime.

Architecture v1.3.2 §4.3 (Proposed, ADR-004 note): on a CPU-only 4B-class model
free-form planning is the least reliable and slowest part. Recipes fix the step
order in code and the model only fills typed slots. Free-form planning is
limited to three steps and only when no recipe matches.

The planner produces a Pydantic-validated :class:`Plan`. A recipe is a pure
function from typed slots to a plan, so a recipe can be unit-tested without a
model or a network. ``RecipeRegistry.select`` is a deterministic first-match
router over the goal text; it is intentionally conservative — when in doubt it
returns no recipe and the caller may fall back to the bounded free-form plan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel, Field, ValidationError, field_validator

#: Free-form plans are capped at three steps (Architecture §4.3).
MAX_FREE_STEPS = 3
#: Recipes are bounded by the same hard ceiling as any plan.
MAX_PLAN_STEPS = 5


class PlanStep(BaseModel):
    """One planned step: a tool name plus typed arguments."""

    tool: str = Field(min_length=1, max_length=100)
    args: dict[str, Any] = Field(default_factory=dict)
    note: str = Field(default="", max_length=400)

    @field_validator("tool")
    @classmethod
    def _no_empty_tool(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("tool must not be empty")
        return value


class Plan(BaseModel):
    """A bounded, inspectable plan (Architecture §4.1 'Planning')."""

    steps: list[PlanStep] = Field(default_factory=list)
    recipe: str | None = None
    summary: str = Field(default="", max_length=600)

    @field_validator("steps")
    @classmethod
    def _bounded(cls, value: list[PlanStep]) -> list[PlanStep]:
        if len(value) > MAX_PLAN_STEPS:
            raise ValueError(f"a plan may not exceed {MAX_PLAN_STEPS} steps")
        return value


class PlanError(Exception):
    """The planner could not produce a valid plan."""


def free_form_plan(goal: str, steps: list[dict[str, Any]]) -> Plan:
    """Build a bounded free-form plan from model-proposed steps.

    ``steps`` is untrusted model output. It is coerced into :class:`PlanStep`
    objects and truncated to :data:`MAX_FREE_STEPS`; anything that does not
    validate is reported so the caller can ask for one repair.
    """
    if not goal or not goal.strip():
        raise PlanError("A goal is required to plan.")
    if not isinstance(steps, list):
        raise PlanError("Planner output must be a list of steps.")
    if len(steps) > MAX_FREE_STEPS:
        steps = steps[:MAX_FREE_STEPS]
    try:
        return Plan(steps=[PlanStep(**s) for s in steps], recipe=None,
                    summary=goal.strip()[:600])
    except (ValidationError, TypeError) as exc:
        raise PlanError(f"Planner produced invalid steps: {exc}") from exc


# -- recipe framework -----------------------------------------------------------

@dataclass(frozen=True)
class Recipe:
    """A fixed step order with typed slots (Architecture §4.3).

    ``build`` turns validated slot values into a :class:`Plan`. It is pure and
    deterministic, which is what makes recipes testable without a model.
    """

    name: str
    description: str
    slots: dict[str, str]
    build: Callable[[dict[str, Any]], Plan]
    optional_slots: frozenset[str] = frozenset()

    def make_plan(self, slots: dict[str, Any]) -> Plan:
        unknown = sorted(set(slots) - set(self.slots))
        if unknown:
            raise PlanError(f"Recipe {self.name!r} got unknown slot(s): "
                            f"{', '.join(unknown)}.")
        missing = [k for k, v in self.slots.items()
                   if k not in self.optional_slots
                   and (k not in slots or slots[k] in (None, ""))]
        if missing:
            raise PlanError(f"Recipe {self.name!r} is missing slot(s): "
                            f"{', '.join(missing)}.")
        plan = self.build(slots)
        if plan.recipe is None:
            plan = plan.model_copy(update={"recipe": self.name})
        return plan


class RecipeRegistry:
    """Ordered recipe list with a deterministic first-match text router."""

    def __init__(self) -> None:
        self._recipes: list[Recipe] = []

    def add(self, recipe: Recipe) -> None:
        if any(r.name == recipe.name for r in self._recipes):
            raise PlanError(f"Recipe {recipe.name!r} is already registered.")
        self._recipes.append(recipe)

    def get(self, name: str) -> Recipe | None:
        return next((r for r in self._recipes if r.name == name), None)

    def all(self) -> list[Recipe]:
        return list(self._recipes)

    def select(self, goal: str, *, matcher: Callable[[Recipe, str], bool] | None = None
               ) -> Recipe | None:
        """Return the first recipe whose matcher accepts the goal, else None.

        The default matcher is keyword based and conservative; a caller may
        inject a model-driven matcher but must keep the no-match -> free-form
        fallback behaviour.
        """
        text = (goal or "").lower()
        for recipe in self._recipes:
            if matcher is not None:
                if matcher(recipe, text):
                    return recipe
            elif _default_match(recipe, text):
                return recipe
        return None


def _default_match(recipe: Recipe, text: str) -> bool:
    keywords = _RECIPE_KEYWORDS.get(recipe.name, ())
    return any(word in text for word in keywords)


#: Conservative keyword hints per recipe (tune deliberately over time).
_RECIPE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "document_question": ("what does", "according to", "in the document",
                          "summarise", "summarize"),
    "compare_documents": ("compare", "difference between", "versus", " vs "),
    "find_across_files": ("find", "search for", "where is", "which file",
                          "look up"),
    "calculate": ("calculate", "compute", "how much is", "solve"),
}


# -- built-in recipes ------------------------------------------------------------

def _build_calculate(slots: dict[str, Any]) -> Plan:
    return Plan(steps=[PlanStep(tool="calculate",
                                args={"expression": slots["expression"]},
                                note="Evaluate the arithmetic expression.")],
                summary=f"Calculate {slots['expression']}")


def _build_echo(slots: dict[str, Any]) -> Plan:
    return Plan(steps=[PlanStep(tool="echo", args={"text": slots["text"]},
                                note="Echo the provided text.")],
                summary="Echo text through the runtime.")


def _build_doc_search(slots: dict[str, Any]) -> Plan:
    query = slots["query"]
    return Plan(
        steps=[PlanStep(tool="search_documents",
                        args={"query": query, "mode": "smart"},
                        note="Search the indexed knowledge base.")],
        summary=f"Search documents for: {query}")


def _build_doc_compare(slots: dict[str, Any]) -> Plan:
    return Plan(
        steps=[PlanStep(tool="search_documents",
                        args={"query": slots["topic"], "mode": "smart",
                              "limit": 8},
                        note="Retrieve passages to compare."),
               PlanStep(tool="search_documents",
                        args={"query": slots.get("topic2", slots["topic"]),
                              "mode": "smart", "limit": 8},
                        note="Retrieve a second set of passages.")],
        summary=f"Compare documents on: {slots['topic']}")


def _build_find_across_files(slots: dict[str, Any]) -> Plan:
    query = slots["query"]
    return Plan(
        steps=[PlanStep(tool="search_documents",
                        args={"query": query, "mode": "smart", "limit": 8},
                        note="Find matching passages across indexed files.")],
        summary=f"Find across files: {query}")


def default_recipes() -> RecipeRegistry:
    """The Phase 3/4 recipe set.

    Document recipes (document question, compare, find across files) now route
    to the real ``search_documents`` retrieval tool, which searches the Phase 4
    knowledge base (FTS5 + optional dense, RRF-fused). The calculator recipe is
    unchanged. Recipes fix the step order in code; the model only fills typed
    slots, so they remain deterministic and testable without a model.
    """
    reg = RecipeRegistry()
    reg.add(Recipe(
        name="calculate",
        description="Evaluate an arithmetic expression with the calculator tool.",
        slots={"expression": "Arithmetic expression to evaluate."},
        build=_build_calculate))
    reg.add(Recipe(
        name="echo",
        description="Return text unchanged (diagnostic).",
        slots={"text": "Text to echo."},
        build=_build_echo))
    reg.add(Recipe(
        name="document_question",
        description="Answer a question grounded in the indexed documents.",
        slots={"query": "Question to answer from the documents."},
        build=_build_doc_search))
    reg.add(Recipe(
        name="compare_documents",
        description="Compare two topics across the indexed documents.",
        slots={"topic": "First topic or aspect to compare.",
               "topic2": "Second topic or aspect (optional)."},
        build=_build_doc_compare,
        optional_slots=frozenset({"topic2"})))
    reg.add(Recipe(
        name="find_across_files",
        description="Find passages matching a query across indexed documents.",
        slots={"query": "Text or topic to find."},
        build=_build_find_across_files))
    return reg
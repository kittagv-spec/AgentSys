"""Versioned, typed tool registry for the Phase 3 agent runtime.

The registry is the only place tools are declared (Architecture v1.3.2 §8.1).
Tools are added here without touching the controller: the run manager, policy
engine and executor read contracts from this registry.

Phase 3 ships read-only tools: the AST calculator (safe, no side effect) and a
read-only echo tool used by tests and diagnostics. Existing file/web tools are
wrapped as contracts so the executor sees one uniform surface; their behaviour
still lives in ``tools.py`` / ``web_tools.py``.

The model is an untrusted proposer: registration validates the contract, and
``get()`` refuses unknown names, so a proposal can never execute code that was
not declared here.
"""

from __future__ import annotations

import ast
import operator
from typing import Any, Callable

from contracts import (ContractError, ErrorClass, RiskTier, SideEffect,
                       ToolContract, make_tool, validate_arguments)

# -- AST calculator (Product Plan §11: calculator (AST) is a Safe tier tool) ----

_BIN_OPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type, Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

#: Hard limits so a proposal cannot spin the CPU or exhaust memory.
MAX_EXPRESSION_CHARS = 500
MAX_POW_EXPONENT = 64
MAX_NESTING_DEPTH = 32


class CalcError(Exception):
    """User-presentable calculator failure (bad or unsafe expression)."""


def _eval_node(node: ast.AST, depth: int = 0) -> float:
    if depth > MAX_NESTING_DEPTH:
        raise CalcError("Expression is nested too deeply.")
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, depth + 1)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalcError("Only numeric literals are allowed.")
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand, depth + 1))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left, depth + 1)
        right = _eval_node(node.right, depth + 1)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_POW_EXPONENT:
            raise CalcError(f"Exponent too large (max {MAX_POW_EXPONENT}).")
        try:
            return _BIN_OPS[type(node.op)](left, right)
        except ZeroDivisionError as exc:
            raise CalcError("Division by zero.") from exc
        except (OverflowError, ValueError) as exc:
            raise CalcError(f"Expression failed: {exc}") from exc
    raise CalcError("Only + - * / // % ** and parentheses are allowed.")


def _run_calculate(args: dict[str, Any]) -> str:
    expression = str(args.get("expression", "")).strip()
    if not expression:
        raise CalcError("An 'expression' is required.")
    if len(expression) > MAX_EXPRESSION_CHARS:
        raise CalcError(f"Expression is too long (max {MAX_EXPRESSION_CHARS} chars).")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise CalcError(f"Invalid expression: {exc.msg}") from exc
    value = _eval_node(tree)
    if value != value or value in (float("inf"), float("-inf")):
        raise CalcError("Expression did not produce a finite number.")
    if float(value).is_integer():
        shown = str(int(value))
    else:
        shown = repr(round(float(value), 12))
    return f"{expression} = {shown}"


def _run_echo(args: dict[str, Any]) -> str:
    text = str(args.get("text", ""))
    return text


# -- registry -------------------------------------------------------------------

_REGISTRY: dict[str, ToolContract] = {}


def register(contract: ToolContract) -> None:
    """Register one contract; raises ContractError on a duplicate name."""
    if contract.name in _REGISTRY:
        raise ContractError(f"Tool {contract.name!r} is already registered.")
    _REGISTRY[contract.name] = contract


def get(name: str) -> ToolContract | None:
    return _REGISTRY.get(name)


def all_contracts() -> list[ToolContract]:
    return list(_REGISTRY.values())


def names() -> list[str]:
    return list(_REGISTRY)


def ollama_tool_specs(names_filter: Callable[[ToolContract], bool] | None = None
                      ) -> list[dict[str, Any]]:
    """Ollama /api/chat tool definitions for the selected contracts."""
    out = []
    for contract in _REGISTRY.values():
        if names_filter is not None and not names_filter(contract):
            continue
        out.append(contract.ollama_spec())
    return out


def clear_registry() -> None:
    """Test helper: drop all registered tools."""
    _REGISTRY.clear()


# -- builtin Phase 3 tool set ----------------------------------------------------

def _register_builtins() -> None:
    register(make_tool(
        name="calculate",
        version="1",
        description=(
            "Evaluate an arithmetic expression using only numbers, + - * / // % ** "
            "and parentheses. Use for exact arithmetic instead of doing it in your head."
        ),
        parameters={
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Arithmetic expression, e.g. '(12 + 8) * 3'.",
                },
            },
            "required": ["expression"],
        },
        run=_run_calculate,
        risk=RiskTier.SAFE,
        side_effect=SideEffect.NONE,
        idempotent=True,
        owner="agentsys.tools.calc",
    ))
    register(make_tool(
        name="echo",
        version="1",
        description=(
            "Return the given text unchanged. A read-only diagnostic tool used to "
            "verify the runtime end to end without side effects."
        ),
        parameters={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to return."},
            },
            "required": ["text"],
        },
        run=_run_echo,
        risk=RiskTier.SAFE,
        side_effect=SideEffect.NONE,
        idempotent=True,
        owner="agentsys.tools.echo",
    ))


def _register_file_tools() -> None:
    """Register the read-only file tools as typed, path-scoped contracts.

    The behaviour lives in ``tools.py`` (ADR-004 scope enforcement); the
    contract adds the path scope so the policy engine can refuse a path outside
    the approved folders before the tool ever runs.
    """
    try:
        import tools as _file_tools
    except Exception:  # pragma: no cover - tools.py always ships with the app
        return

    register(make_tool(
        name="list_directory",
        version="1",
        description=(
            "List a directory's subdirectories and files inside the approved "
            "read scope. Use for questions like 'what files are in ...'."
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string",
                         "description": "Directory path (relative to an approved folder or absolute inside one)."},
            },
            "required": ["path"],
        },
        run=_file_tools._run_list_directory,
        risk=RiskTier.SAFE,
        side_effect=SideEffect.READ,
        scopes=("path",),
        idempotent=True,
        owner="agentsys.tools.files",
    ))
    register(make_tool(
        name="read_text_file",
        version="1",
        description=(
            "Read a text file (first 32 KB) from inside the approved read scope."
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path."},
            },
            "required": ["path"],
        },
        run=_file_tools._run_read_text_file,
        risk=RiskTier.SAFE,
        side_effect=SideEffect.READ,
        scopes=("path",),
        idempotent=True,
        owner="agentsys.tools.files",
    ))
    try:
        import file_actions
        register(make_tool(
            name="write_text_file",
            version="1",
            description="Write UTF-8 text inside the approved scope; exact one-time approval required.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path."},
                    "content": {"type": "string", "description": "Complete new UTF-8 content."},
                },
                "required": ["path", "content"],
            },
            run=file_actions.run_write_text_file,
            risk=RiskTier.ELEVATED,
            side_effect=SideEffect.WRITE,
            scopes=("path",),
            idempotent=False,
            owner="agentsys.tools.files.write",
        ))
        register(make_tool(
            name="update_text_file",
            version="1",
            description="Update UTF-8 text inside the approved scope (replace snippet or append); approval required.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path."},
                    "old_text": {"type": "string", "description": "Exact existing snippet to replace."},
                    "new_text": {"type": "string", "description": "Replacement or appended text."},
                    "mode": {"type": "string", "enum": ["replace", "append"]},
                },
                "required": ["path", "new_text"],
            },
            run=file_actions.run_update_text_file,
            risk=RiskTier.ELEVATED,
            side_effect=SideEffect.WRITE,
            scopes=("path",),
            idempotent=False,
            owner="agentsys.tools.files.write",
        ))
    except Exception:  # pragma: no cover
        pass


def _register_retrieval_tool() -> None:
    """Register the document search tool as a SAFE, read-only contract."""
    try:
        import doc_tools
    except Exception:  # pragma: no cover
        return
    register(make_tool(
        name="search_documents",
        version="1",
        description=(
            "Search the indexed local knowledge base and return grounded "
            "citations with a top snippet. Use for 'what do my documents say "
            "about ...' questions. Returns an abstention message if nothing "
            "matches."
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."},
                "mode": {"type": "string", "enum": ["off", "smart", "always"],
                         "description": "Retrieval mode (default smart)."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 25},
            },
            "required": ["query"],
        },
        run=doc_tools.run_search,
        risk=RiskTier.SAFE,
        side_effect=SideEffect.READ,
        idempotent=True,
        owner="agentsys.tools.retrieval",
    ))


_register_file_tools()
_register_retrieval_tool()


_register_builtins()
"""Deterministic tool registry for the AgentSys agent loop.

Implements the ADR-004 trust rule: tools are defined, validated, and executed
by backend code — the model is an untrusted proposer that can only select a
tool and suggest arguments. V1 tools are read-only (list_directory, read_text_file); all other tool calls
require exact-payload one-time user approval.

Approved read scope comes from AGENTSYS_TOOL_ROOTS (os.pathsep-separated list);
the default is the repository folder. Nothing outside the scope is readable,
and no tool can create, modify, or delete anything.
"""

from __future__ import annotations

# Tools that auto-execute within the approved scope (ADR-004 amendment).
# Everything else requires exact-payload one-time user approval.
READ_ONLY_TOOLS = {"list_directory", "read_text_file"}

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

MAX_LIST_ENTRIES = 200
MAX_READ_BYTES = 32 * 1024
MAX_TOOL_RESULT_CHARS = 8_000  # cap what is fed back into the model context

DEFAULT_ROOT = Path(r"D:\AgentSys")


class ToolError(Exception):
    """User-presentable tool failure (e.g. path outside approved scope)."""


def _scope_file() -> Path:
    """Approved-folder list, persisted under the ADR-001 data root."""
    base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    p = Path(base) / "AgentSys" / "prototype" / "tool_scope.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_saved_roots() -> list[Path]:
    import json
    try:
        data = json.loads(_scope_file().read_text(encoding="utf-8"))
        return [Path(p) for p in data.get("roots", []) if isinstance(p, str) and p.strip()]
    except (OSError, ValueError):
        return []


def _save_roots(roots: list[Path]) -> None:
    import json
    _scope_file().write_text(
        json.dumps({"roots": [str(r) for r in roots]}, indent=2), encoding="utf-8")


def _current_saved() -> list[Path]:
    """Saved roots, seeding the file's implicit default on first edit."""
    if _scope_file().exists():
        return _load_saved_roots()
    resolved = DEFAULT_ROOT.resolve()
    return [resolved] if resolved.is_dir() else []


def add_root(path_str: str) -> list[Path]:
    """Approve a folder for the file tools (user action, persisted)."""
    if os.environ.get("AGENTSYS_TOOL_ROOTS"):
        raise ToolError("The tool scope is fixed by AGENTSYS_TOOL_ROOTS; "
                        "unset that variable to manage folders in the UI.")
    p = Path(path_str.strip()).resolve()
    if not path_str.strip():
        raise ToolError("A folder path is required.")
    if not p.is_dir():
        raise ToolError(f"'{p}' does not exist or is not a folder.")
    saved = _current_saved()
    if p not in saved:
        saved.append(p)
        _save_roots(saved)
    return [r for r in saved if r.is_dir()]


def remove_root(path_str: str) -> list[Path]:
    """Revoke a folder's approval (user action, persisted)."""
    if os.environ.get("AGENTSYS_TOOL_ROOTS"):
        raise ToolError("The tool scope is fixed by AGENTSYS_TOOL_ROOTS; "
                        "unset that variable to manage folders in the UI.")
    p = Path(path_str.strip()).resolve()
    saved = [r for r in _current_saved() if r != p]
    _save_roots(saved)
    return [r for r in saved if r.is_dir()]


def allowed_roots() -> list[Path]:
    """Effective read scope: env override > saved list > default."""
    raw = os.environ.get("AGENTSYS_TOOL_ROOTS")
    if raw:
        candidates = [Path(part.strip()) for part in raw.split(os.pathsep) if part.strip()]
    elif _scope_file().exists():
        candidates = _load_saved_roots()
    else:
        candidates = [DEFAULT_ROOT]
    roots = []
    for c in candidates:
        try:
            resolved = c.expanduser().resolve()
            if resolved.is_dir():
                roots.append(resolved)
        except OSError:
            continue
    return roots


def _resolve_in_scope(path_str: str) -> Path:
    roots = allowed_roots()
    if not roots:
        raise ToolError("No approved folders are configured for the file tools.")
    if not path_str or not path_str.strip():
        raise ToolError("A file path is required.")
    p = Path(path_str.strip())
    if not p.is_absolute():
        p = roots[0] / p  # relative paths resolve inside the first approved root
    try:
        p = p.resolve()
    except OSError as exc:
        raise ToolError(f"Cannot resolve path '{path_str}': {exc}") from exc
    if not any(p == root or p.is_relative_to(root) for root in roots):
        shown = ", ".join(str(r) for r in roots)
        raise ToolError(f"'{path_str}' is outside the approved folders ({shown}).")
    return p


def _truncate(text: str) -> str:
    if len(text) <= MAX_TOOL_RESULT_CHARS:
        return text
    return text[:MAX_TOOL_RESULT_CHARS] + f"\n... [truncated, {len(text)} chars total]"


# -- tool implementations (pure functions of validated args) -------------------

def _run_get_datetime(args: dict[str, Any]) -> str:
    now = datetime.now()
    return _truncate(
        now.strftime("Current local date and time: %A, %d %B %Y, %I:%M %p (%Y-%m-%d %H:%M)")
    )


def _run_list_directory(args: dict[str, Any]) -> str:
    path = _resolve_in_scope(str(args.get("path", ".")))
    if not path.is_dir():
        raise ToolError(f"'{path}' is not a directory.")
    try:
        entries = list(path.iterdir())
    except OSError as exc:
        raise ToolError(f"Cannot list '{path}': {exc}") from exc
    dirs = sorted((e for e in entries if e.is_dir()), key=lambda e: e.name.lower())
    files = sorted((e for e in entries if not e.is_dir()), key=lambda e: e.name.lower())
    lines = [f"Directory: {path}", f"{len(dirs)} subdirectories, {len(files)} files"]
    shown = 0
    for e in dirs + files:
        if shown >= MAX_LIST_ENTRIES:
            lines.append(f"... [{len(dirs) + len(files) - shown} more entries not shown]")
            break
        tag = "[dir] " if e.is_dir() else "      "
        size = ""
        if not e.is_dir():
            try:
                size = f"  {e.stat().st_size} bytes"
            except OSError:
                pass
        lines.append(f"{tag}{e.name}{size}")
        shown += 1
    return _truncate("\n".join(lines))


def _run_read_text_file(args: dict[str, Any]) -> str:
    raw = args.get("path")
    if not isinstance(raw, str):
        raise ToolError("The 'path' argument must be a string.")
    path = _resolve_in_scope(raw)
    if not path.is_file():
        raise ToolError(f"'{path}' is not a file.")
    size = path.stat().st_size
    with path.open("rb") as fh:
        data = fh.read(MAX_READ_BYTES)
    text = data.decode("utf-8", errors="replace")
    note = "" if size <= MAX_READ_BYTES else (
        f"\n... [file is {size} bytes; showing first {MAX_READ_BYTES}]")
    header = f"File: {path} ({size} bytes)\n" + "-" * 40 + "\n"
    return _truncate(header + text + note)


# -- registry -------------------------------------------------------------------

TOOLS: dict[str, dict[str, Any]] = {
    "get_datetime": {
        "description": "Get the current local date and time.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "run": _run_get_datetime,
    },
    "list_directory": {
        "description": (
            "List a directory's subdirectories and files inside the approved "
            "read scope. Use for questions like 'what files are in ...'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path."},
            },
            "required": ["path"],
        },
        "run": _run_list_directory,
    },
    "read_text_file": {
        "description": (
            "Read a text file (first 32 KB) from inside the approved read scope."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path."},
            },
            "required": ["path"],
        },
        "run": _run_read_text_file,
    },
}

_EXECUTE_SIGN: dict[str, Callable[[dict[str, Any]], str]] = {
    name: spec["run"] for name, spec in TOOLS.items()
}


def ollama_tool_specs() -> list[dict[str, Any]]:
    """Tool definitions passed to Ollama's /api/chat 'tools' field."""
    return [
        {"type": "function",
         "function": {"name": name, "description": spec["description"],
                      "parameters": spec["parameters"]}}
        for name, spec in TOOLS.items()
    ]


def requires_approval(name: str) -> bool:
    """Whether a tool proposal needs exact-payload one-time user approval.

    ADR-004 amendment: READ_ONLY_TOOLS auto-execute in scope; web tools are
    consented via the persisted Web switch; everything else (write ops, cloud
    calls, future tools) requires approval — and until the approval-chip UI
    exists, the agent loop must DENY such proposals without executing them.
    """
    return name not in READ_ONLY_TOOLS


def execute(name: str, args: Any) -> tuple[str, bool]:
    """Run a tool with backend-side validation. Returns (result, ok).

    Deterministic authorization per ADR-004: unknown tools and malformed
    arguments are rejected here, regardless of what the model proposed.
    """
    spec = TOOLS.get(name)
    if spec is None:
        return f"Unknown tool '{name}'. Available tools: {', '.join(TOOLS)}.", False
    if args is None or isinstance(args, str):
        try:
            import json
            args = json.loads(args) if args else {}
        except ValueError:
            return "Tool arguments were not valid JSON.", False
    if not isinstance(args, dict):
        return "Tool arguments must be a JSON object.", False
    try:
        return spec["run"](args), True
    except ToolError as exc:
        return str(exc), False
    except Exception as exc:  # noqa: BLE001 — never leak tool crashes to the model loop
        return f"Tool '{name}' failed: {exc}", False

"""Approved, scoped file-edit helpers for Phase 7."""
from __future__ import annotations

import difflib
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from tools import _resolve_in_scope, ToolError

MAX_WRITE_BYTES = 256 * 1024


def resolve(path: str) -> Path:
    p = _resolve_in_scope(path)
    if p.exists() and p.is_dir():
        raise ToolError("The target path is a directory.")
    return p


def unified_diff(path: str, new_text: str) -> dict[str, Any]:
    target = resolve(path)
    if len(new_text.encode("utf-8")) > MAX_WRITE_BYTES:
        raise ToolError(f"File content exceeds {MAX_WRITE_BYTES} bytes.")
    try:
        old = target.read_text(encoding="utf-8") if target.exists() else ""
    except UnicodeDecodeError as exc:
        raise ToolError("Only UTF-8 text files can be edited.") from exc
    diff = "".join(difflib.unified_diff(
        old.splitlines(keepends=True), new_text.splitlines(keepends=True),
        fromfile=str(target), tofile=str(target), n=3))
    return {"path": str(target), "exists": target.exists(), "changed": old != new_text,
            "diff": diff, "old_bytes": len(old.encode("utf-8")),
            "new_bytes": len(new_text.encode("utf-8"))}


def atomic_replace(path: str, new_text: str) -> str:
    target = resolve(path)
    preview = unified_diff(path, new_text)
    if not preview["changed"]:
        return str(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        backup = target.with_name(target.name + ".agentsys-backup")
        shutil.copy2(target, backup)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent), text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(new_text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
    return str(target)


def run_write_text_file(args: dict[str, Any]) -> str:
    path = args.get("path")
    content = args.get("content")
    if not isinstance(path, str) or not isinstance(content, str):
        raise ToolError("'path' and 'content' are required strings.")
    target = atomic_replace(path, content)
    return f"Updated {target} atomically with backup support."

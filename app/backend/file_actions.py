from __future__ import annotations
import difflib, os, shutil, tempfile
from pathlib import Path
from typing import Any
from tools import _resolve_in_scope, ToolError

MAX_WRITE_BYTES = 256 * 1024

def resolve(path: str, *, for_write: bool = True) -> Path:
    p = _resolve_in_scope(path, for_write=for_write)
    if p.exists() and p.is_dir():
        raise ToolError("The target path is a directory.")
    return p

def unified_diff(path: str, new_text: str) -> dict[str, Any]:
    target = resolve(path, for_write=True)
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
            "diff": diff, "old_bytes": len(old.encode("utf-8")), "new_bytes": len(new_text.encode("utf-8"))}

def atomic_replace(path: str, new_text: str, *, must_not_exist: bool = False) -> str:
    target = resolve(path, for_write=True)
    if must_not_exist and target.exists():
        raise ToolError(f"File '{target}' already exists; use write_text_file or update_text_file to modify it.")
    preview = unified_diff(path, new_text)
    if target.exists() and not preview["changed"]:
        return str(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.copy2(target, target.with_name(target.name + ".agentsys-backup"))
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

def compute_updated_text(path: str, *, old_text: str | None = None, new_text: str = "", mode: str = "replace") -> str:
    target = resolve(path, for_write=True)
    if mode == "append":
        existing = target.read_text(encoding="utf-8") if target.exists() else ""
        if existing and not existing.endswith(("\n", "\r")) and new_text and not new_text.startswith(("\n", "\r")):
            return existing + "\n" + new_text
        return existing + new_text
    if mode != "replace":
        raise ToolError("Argument 'mode' must be 'replace' or 'append'.")
    if not target.is_file():
        raise ToolError(f"Cannot update '{target}': file does not exist.")
    if not isinstance(old_text, str) or not old_text:
        raise ToolError("Argument 'old_text' is required when mode is 'replace'.")
    existing = target.read_text(encoding="utf-8")
    matches = existing.count(old_text)
    if matches == 0:
        raise ToolError("The specified 'old_text' snippet was not found in the file.")
    if matches > 1:
        raise ToolError(f"'old_text' matched {matches} locations; provide more surrounding lines.")
    return existing.replace(old_text, new_text, 1)

def preview_update_text_file(args: dict[str, Any]) -> dict[str, Any]:
    path, new_text = args.get("path"), args.get("new_text")
    if not isinstance(path, str) or not isinstance(new_text, str):
        raise ToolError("'path' and 'new_text' are required strings.")
    updated = compute_updated_text(path, old_text=args.get("old_text"), new_text=new_text, mode=str(args.get("mode") or "replace"))
    return unified_diff(path, updated)

def run_create_file(args: dict[str, Any]) -> str:
    path, content = args.get("path"), args.get("content", "")
    if not isinstance(path, str) or not isinstance(content, str):
        raise ToolError("'path' and 'content' are required strings.")
    target = atomic_replace(path, content, must_not_exist=not bool(args.get("overwrite", False)))
    return f"Created {target} atomically."

def run_write_text_file(args: dict[str, Any]) -> str:
    path, content = args.get("path"), args.get("content")
    if not isinstance(path, str) or not isinstance(content, str):
        raise ToolError("'path' and 'content' are required strings.")
    target = atomic_replace(path, content, must_not_exist=False)
    return f"Wrote {target} atomically (backup saved if file existed)."

def run_update_text_file(args: dict[str, Any]) -> str:
    path, new_text = args.get("path"), args.get("new_text")
    if not isinstance(path, str) or not isinstance(new_text, str):
        raise ToolError("'path' and 'new_text' are required strings.")
    updated = compute_updated_text(path, old_text=args.get("old_text"), new_text=new_text, mode=str(args.get("mode") or "replace"))
    target = atomic_replace(path, updated, must_not_exist=False)
    return f"Updated {target} atomically (backup saved as {Path(target).name}.agentsys-backup)."
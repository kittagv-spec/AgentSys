from __future__ import annotations
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

READ_ONLY_TOOLS = {"get_datetime", "list_directory", "read_text_file", "search_documents", "search_autorag"}
FILE_WRITE_TOOLS = {"create_file", "write_text_file", "update_text_file"}
MAX_LIST_ENTRIES = 200
MAX_READ_BYTES = 64 * 1024
MAX_TOOL_RESULT_CHARS = 8_000
DEFAULT_ROOT = Path(r"D:\AgentSys")

class ToolError(Exception):
    pass

def _scope_file() -> Path:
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
    _scope_file().write_text(json.dumps({"roots": [str(r) for r in roots]}, indent=2), encoding="utf-8")

def _current_saved() -> list[Path]:
    if _scope_file().exists():
        return _load_saved_roots()
    resolved = DEFAULT_ROOT.resolve()
    return [resolved] if resolved.is_dir() else []

def add_root(path_str: str) -> list[Path]:
    if os.environ.get("AGENTSYS_TOOL_ROOTS"):
        raise ToolError("The tool scope is fixed by AGENTSYS_TOOL_ROOTS.")
    if not path_str.strip():
        raise ToolError("A folder path is required.")
    p = Path(path_str.strip()).resolve()
    if not p.is_dir():
        raise ToolError(f"'{p}' does not exist or is not a folder.")
    saved = _current_saved()
    if p not in saved:
        saved.append(p)
        _save_roots(saved)
    return [r for r in saved if r.is_dir()]

def remove_root(path_str: str) -> list[Path]:
    if os.environ.get("AGENTSYS_TOOL_ROOTS"):
        raise ToolError("The tool scope is fixed by AGENTSYS_TOOL_ROOTS.")
    p = Path(path_str.strip()).resolve()
    saved = [r for r in _current_saved() if r != p]
    _save_roots(saved)
    return [r for r in saved if r.is_dir()]

def allowed_roots() -> list[Path]:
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

def _resolve_in_scope(path_str: str, *, for_write: bool = False) -> Path:
    roots = allowed_roots()
    if not roots:
        raise ToolError("No approved folders are configured for the file tools.")
    if not path_str or not path_str.strip():
        raise ToolError("A file or folder path is required.")
    p = Path(path_str.strip())
    if p.is_absolute():
        resolved = p.resolve()
        if not any(resolved == r or resolved.is_relative_to(r) for r in roots):
            raise ToolError(f"'{path_str}' is outside the approved folders ({', '.join(str(r) for r in roots)}).")
        return resolved
    parts = p.parts
    norm_first = parts[0].lower().replace(" ", "_")
    for r in roots:
        if parts[0].lower() == r.name.lower() or norm_first == r.name.lower().replace(" ", "_"):
            cand = r.joinpath(*parts[1:]).resolve() if len(parts) > 1 else r
            if cand == r or cand.is_relative_to(r):
                return cand
    for r in roots:
        cand = (r / p).resolve()
        if (cand == r or cand.is_relative_to(r)) and cand.exists():
            return cand
    if len(parts) == 1:
        tl = parts[0].lower()
        for r in roots:
            for e in r.iterdir():
                if e.name.lower() == tl:
                    return e.resolve()
    default_res = DEFAULT_ROOT.resolve() if DEFAULT_ROOT.exists() else None
    pref = [r for r in roots if r != default_res] or roots
    base = pref[-1] if for_write else roots[0]
    cand = (base / p).resolve()
    if not any(cand == r or cand.is_relative_to(r) for r in roots):
        raise ToolError(f"'{path_str}' is outside the approved folders.")
    return cand

def _truncate(text: str) -> str:
    return text if len(text) <= MAX_TOOL_RESULT_CHARS else text[:MAX_TOOL_RESULT_CHARS] + f"\n... [truncated, {len(text)} chars total]"

def _extract_document_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".csv", ".tsv", ".log", ".ini", ".cfg", ".yaml", ".yml", ".toml", ".bat", ".ps1", ".sh", ".sql", ".html", ".htm", ".xml", ".css"}:
        return path.read_bytes()[:MAX_READ_BYTES].decode("utf-8", errors="replace")
    try:
        import liteparse  # type: ignore
        if hasattr(liteparse, "parse"):
            res = liteparse.parse(str(path))
            txt = res if isinstance(res, str) else getattr(res, "text", None) or (res.get("text") if isinstance(res, dict) else None)
            if txt and str(txt).strip():
                return str(txt)
        if hasattr(liteparse, "LiteParse"):
            res = liteparse.LiteParse().parse(str(path))
            txt = res if isinstance(res, str) else getattr(res, "text", None)
            if txt and str(txt).strip():
                return str(txt)
    except Exception:
        pass
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return "\n".join(f"--- Page {i} ---\n{pg.extract_text() or ''}" for i, pg in enumerate(reader.pages[:30], 1))
    if suffix == ".docx":
        import docx
        doc = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs if p.text)
    return path.read_bytes()[:MAX_READ_BYTES].decode("utf-8", errors="replace")

def _run_search_documents(args: dict[str, Any]) -> str:
    import doc_tools
    return _truncate(doc_tools.run_search(args))

def _run_search_autorag(args: dict[str, Any]) -> str:
    import autorag_tool
    try:
        return _truncate(autorag_tool.run_search(args))
    except autorag_tool.AutoRagError as exc:
        raise ToolError(str(exc)) from exc


def _run_get_datetime(args: dict[str, Any]) -> str:
    return _truncate(datetime.now().strftime("Current local date and time: %A, %d %B %Y, %I:%M %p (%Y-%m-%d %H:%M)"))

def _run_list_directory(args: dict[str, Any]) -> str:
    raw = str(args.get("path", "")).strip()
    if not raw or raw == ".":
        roots = allowed_roots()
        if not roots:
            raise ToolError("No approved folders are configured.")
        if len(roots) > 1:
            out = []
            for r in roots:
                entries = list(r.iterdir())
                dirs = sorted((e for e in entries if e.is_dir()), key=lambda e: e.name.lower())
                files = sorted((e for e in entries if not e.is_dir()), key=lambda e: e.name.lower())
                lines = [f"Directory: {r} ({len(dirs)} subdirs, {len(files)} files)"]
                for e in (dirs + files)[:60]:
                    lines.append(f"{'[dir] ' if e.is_dir() else '      '}{e.name}{f'  {e.stat().st_size} bytes' if not e.is_dir() else ''}")
                out.append("\n".join(lines))
            return _truncate("\n\n".join(out))
        path = roots[0]
    else:
        path = _resolve_in_scope(raw, for_write=False)
    if not path.is_dir():
        raise ToolError(f"'{path}' is not a directory.")
    entries = list(path.iterdir())
    dirs = sorted((e for e in entries if e.is_dir()), key=lambda e: e.name.lower())
    files = sorted((e for e in entries if not e.is_dir()), key=lambda e: e.name.lower())
    lines = [f"Directory: {path}", f"{len(dirs)} subdirectories, {len(files)} files"]
    for idx, e in enumerate(dirs + files):
        if idx >= MAX_LIST_ENTRIES:
            lines.append(f"... [{len(dirs) + len(files) - idx} more entries not shown]")
            break
        lines.append(f"{'[dir] ' if e.is_dir() else '      '}{e.name}{f'  {e.stat().st_size} bytes' if not e.is_dir() else ''}")
    return _truncate("\n".join(lines))

def _run_read_text_file(args: dict[str, Any]) -> str:
    raw = args.get("path")
    if not isinstance(raw, str) or not raw.strip():
        raise ToolError("The 'path' argument must be a non-empty string.")
    path = _resolve_in_scope(raw, for_write=False)
    if not path.is_file():
        raise ToolError(f"'{path}' does not exist or is not a file.")
    size = path.stat().st_size
    text = _extract_document_text(path)
    max_lines = args.get("max_lines")
    if isinstance(max_lines, int) and max_lines > 0:
        all_lines = text.splitlines()
        text = "\n".join(all_lines[:max_lines])
        note = f"\n... [showing top {min(max_lines, len(all_lines))} of {len(all_lines)} lines]"
    else:
        note = "" if size <= MAX_READ_BYTES else f"\n... [file is {size} bytes]"
    return _truncate(f"File: {path} ({size} bytes)\n" + "-" * 40 + "\n" + text + note)

def _run_create_file(args: dict[str, Any]) -> str:
    import file_actions
    return _truncate(file_actions.run_create_file(args))

def _run_write_text_file(args: dict[str, Any]) -> str:
    import file_actions
    return _truncate(file_actions.run_write_text_file(args))

def _run_update_text_file(args: dict[str, Any]) -> str:
    import file_actions
    return _truncate(file_actions.run_update_text_file(args))

TOOLS: dict[str, dict[str, Any]] = {
    "get_datetime": {"description": "Get the current local date and time.", "parameters": {"type": "object", "properties": {}, "required": []}, "run": _run_get_datetime},
    "list_directory": {"description": "List subdirectories and files in an approved folder (pass '.' for all).", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}, "run": _run_list_directory},
    "read_text_file": {"description": "Read a file (TXT, MD, CSV, JSON, PY, PDF, DOCX via liteparse) from any approved folder.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "max_lines": {"type": "integer"}}, "required": ["path"]}, "run": _run_read_text_file},
    "search_documents": {"description": "Search the indexed Knowledge Base documents for relevant passages with citations. Use this for questions about indexed documents.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "mode": {"type": "string", "enum": ["smart", "always", "off"]}, "limit": {"type": "integer"}, "doc_kinds": {"type": "array", "items": {"type": "string"}}}, "required": ["query"]}, "run": _run_search_documents},
    "search_autorag": {"description": "Search the local AutoRAG index (all parsed files, BM25 keyword search, read-only, no embeddings). Use when the user mentions AutoRAG or asks to search the full parsed document library.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "top_k": {"type": "integer", "minimum": 1, "maximum": 6}}, "required": ["query"]}, "run": _run_search_autorag},
    "create_file": {"description": "Create a new UTF-8 file inside an approved folder.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}, "overwrite": {"type": "boolean"}}, "required": ["path", "content"]}, "run": _run_create_file},
    "write_text_file": {"description": "Write full UTF-8 content to a file inside an approved folder (saves backup if overwriting).", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}, "run": _run_write_text_file},
    "update_text_file": {"description": "Update an existing UTF-8 file inside an approved folder (mode='replace' with old_text, or mode='append').", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "old_text": {"type": "string"}, "new_text": {"type": "string"}, "mode": {"type": "string", "enum": ["replace", "append"]}}, "required": ["path", "new_text"]}, "run": _run_update_text_file},
}

_EXECUTE_SIGN: dict[str, Callable[[dict[str, Any]], str]] = {name: spec["run"] for name, spec in TOOLS.items()}

def ollama_tool_specs(include_writes: bool = True) -> list[dict[str, Any]]:
    return [{"type": "function", "function": {"name": name, "description": spec["description"], "parameters": spec["parameters"]}} for name, spec in TOOLS.items() if include_writes or name not in FILE_WRITE_TOOLS]

def requires_approval(name: str) -> bool:
    return name not in READ_ONLY_TOOLS

def execute(name: str, args: Any) -> tuple[str, bool]:
    spec = TOOLS.get(name)
    if spec is None:
        return f"Unknown tool '{name}'.", False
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
    except Exception as exc:
        return f"Tool '{name}' failed: {exc}", False
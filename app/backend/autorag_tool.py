"""Read-only search over the local AutoRAG BM25 index.

This module calls only ``autorag lite retrieve`` from the AutoRAG CLI. It never
calls the AutoRAG decision model (``autorag search``), and it never refreshes,
rebuilds, or writes anything in the AutoRAG config folder or workspace.

The config path defaults to ``D:\\AutoRag\\config.json``. You can change it
with the ``AGENTSYS_AUTORAG_CONFIG`` environment variable or the
``autorag_config`` setting in AgentSys.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

DEFAULT_AUTORAG_CONFIG = Path(r"D:\AutoRag\config.json")
DEFAULT_TIMEOUT_S = 15.0
DEFAULT_TOP_K = 5
MAX_TOP_K = 6
MAX_QUERY_CHARS = 1000
MAX_SNIPPET_CHARS = 900

_CREATE_NO_WINDOW = 0x08000000


class AutoRagError(Exception):
    """A user-presentable AutoRAG failure (missing config/CLI, timeout, bad JSON)."""


def resolve_config_path(configured: str | None = None) -> Path:
    """Return the AutoRAG config path from env, settings, argument, or default."""
    raw = (os.environ.get("AGENTSYS_AUTORAG_CONFIG") or "").strip()
    if not raw:
        try:
            import main  # local import: avoids a cycle at module load
            raw = str(main.store.get_setting("autorag_config", "") or "").strip()
        except Exception:  # noqa: BLE001 - settings are optional
            raw = ""
    if not raw and configured:
        raw = str(configured).strip()
    return Path(raw) if raw else DEFAULT_AUTORAG_CONFIG


def cli_command() -> list[str] | None:
    """Return the base command for the AutoRAG CLI, or None if it is missing.

    Order:
    1. ``AGENTSYS_AUTORAG_CLI`` (path to the CLI ``index.js`` or an executable).
    2. The npm global install: ``%APPDATA%\\npm\\...\\@autorag\\librarian\\dist\\cli\\index.js``
       run with the ``node`` on PATH.
    3. An ``autorag`` command on PATH.
    """
    override = (os.environ.get("AGENTSYS_AUTORAG_CLI")
                or os.environ.get("AGENTSYS_AUTORAG_BIN") or "").strip()
    if override:
        path = Path(override)
        if not path.is_file():
            return None
        if path.suffix.lower() in {".js", ".mjs", ".cjs"}:
            node = shutil.which("node")
            return [node, str(path)] if node else None
        return [str(path)]

    node = shutil.which("node")
    appdata = os.environ.get("APPDATA") or ""
    if node and appdata:
        npm_cli = (Path(appdata) / "npm" / "node_modules" / "@autorag"
                   / "librarian" / "dist" / "cli" / "index.js")
        if npm_cli.is_file():
            return [node, str(npm_cli)]

    exe = shutil.which("autorag")
    if exe:
        return [exe]
    return None


def available(configured: str | None = None) -> bool:
    """True when the AutoRAG config file and CLI are both present."""
    try:
        return resolve_config_path(configured).is_file() and cli_command() is not None
    except Exception:  # noqa: BLE001 - availability check must not raise
        return False


def _parse_payload(stdout: str, stderr: str, returncode: int) -> dict[str, Any]:
    text = (stdout or "").strip()
    start = text.find("{")
    if start >= 0:
        try:
            data = json.loads(text[start:])
            if isinstance(data, dict):
                if data.get("ok") is False and returncode != 0:
                    raise AutoRagError(
                        f"AutoRAG failed: {data.get('error') or 'unknown error'}")
                return data
        except json.JSONDecodeError:
            pass
    if returncode != 0:
        detail = ""
        err_text = (stderr or "").strip()
        err_start = err_text.find("{")
        if err_start >= 0:
            try:
                err_data = json.loads(err_text[err_start:])
                detail = str(err_data.get("error") or "")
            except (ValueError, AttributeError):
                detail = ""
        raise AutoRagError(
            f"AutoRAG failed (exit {returncode}){': ' + detail if detail else ''}.")
    raise AutoRagError("AutoRAG returned output that was not valid JSON.")


def _format_results(data: dict[str, Any], top_k: int) -> str:
    results = data.get("results") or []
    if not isinstance(results, list) or not results:
        return ("(no AutoRAG match: the AutoRAG index returned no results "
                "for this query)")
    shown = results[:min(top_k, MAX_TOP_K)]
    stale = bool(data.get("stale"))
    header = (f"AutoRAG results ({len(results)} hits, top {len(shown)} passages"
              + ("; index may be stale, run `autorag lite refresh` to update it"
                 if stale else "") + "):")
    blocks: list[str] = []
    for i, hit in enumerate(shown):
        if not isinstance(hit, dict):
            continue
        source = str(hit.get("source") or hit.get("path") or "unknown source")
        meta = hit.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}
        extras: list[str] = []
        section = meta.get("section")
        if section:
            extras.append(str(section))
        line_start = meta.get("lineNumber")
        line_end = meta.get("lineEnd")
        if line_start:
            if line_end and line_end != line_start:
                extras.append(f"lines {line_start}-{line_end}")
            else:
                extras.append(f"line {line_start}")
        cite = source + (f" ({', '.join(extras)})" if extras else "")
        content = str(hit.get("content") or "").strip()
        first_nl = content.find("\n")
        if (content.startswith("files/") and first_nl > 0
                and " > " in content[:first_nl]):
            content = content[first_nl + 1:].strip()
        if len(content) > MAX_SNIPPET_CHARS:
            content = content[:MAX_SNIPPET_CHARS].rstrip() + " ..."
        blocks.append(f"[{i + 1}] {cite}\n{content}")
    if not blocks:
        return "(no AutoRAG match: the AutoRAG index returned no readable hits)"
    return header + "\n\n" + "\n\n".join(blocks)


def run_search(args: dict[str, Any], *, timeout: float = DEFAULT_TIMEOUT_S,
               configured: str | None = None) -> str:
    """Run ``autorag lite retrieve`` and return a capped citation list.

    Read-only: only the ``lite retrieve`` subcommand runs, with ``--json``.
    Raises :class:`AutoRagError` for a missing query, config, CLI, a timeout,
    or a bad CLI response.
    """
    if not isinstance(args, dict):
        raise AutoRagError("search_autorag arguments must be a JSON object.")
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise AutoRagError("The 'query' argument must be a non-empty string.")
    query = query.strip()[:MAX_QUERY_CHARS]
    raw_k = args.get("top_k", args.get("k", DEFAULT_TOP_K))
    try:
        top_k = int(raw_k)
    except (TypeError, ValueError):
        top_k = DEFAULT_TOP_K
    top_k = max(1, min(top_k, MAX_TOP_K))

    config = resolve_config_path(configured)
    if not config.is_file():
        raise AutoRagError(
            f"AutoRAG config not found: {config}. Set AGENTSYS_AUTORAG_CONFIG or "
            "the 'autorag_config' setting to the AutoRag config.json path.")
    prefix = cli_command()
    if not prefix:
        raise AutoRagError(
            "AutoRAG CLI not found. Install @autorag/librarian or set "
            "AGENTSYS_AUTORAG_CLI to the AutoRAG CLI index.js path.")

    cmd = [*prefix, "lite", "retrieve", query,
           "--config", str(config), "--top-k", str(top_k), "--json"]
    kwargs: dict[str, Any] = {}
    if os.name == "nt":
        kwargs["creationflags"] = _CREATE_NO_WINDOW
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, stdin=subprocess.DEVNULL,
            cwd=str(config.parent), **kwargs)
    except FileNotFoundError as exc:
        raise AutoRagError(
            "AutoRAG CLI not found. Install @autorag/librarian or set "
            "AGENTSYS_AUTORAG_CLI to the AutoRAG CLI index.js path.") from exc
    except subprocess.TimeoutExpired as exc:
        raise AutoRagError(
            f"AutoRAG search timed out after {timeout:g} seconds.") from exc
    except OSError as exc:
        raise AutoRagError(f"AutoRAG search could not start: {exc}") from exc

    data = _parse_payload(proc.stdout or "", proc.stderr or "",
                          int(proc.returncode or 0))
    return _format_results(data, top_k)

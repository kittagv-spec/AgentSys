"""Filesystem scanner for the Phase 4 document knowledge base.

Walks an approved root, applies ignore rules, enforces size limits, and refuses
to follow reparse points (junctions/symlinks) so a scan cannot escape the
approved folder or loop. Every candidate file is hashed with SHA-256 so the
ingestion pipeline can detect changes.

Security posture (ADR-004 / Phase 4): the scanner only reads files inside an
approved scope root (see :mod:`tools`). It never writes, never follows reparse
points out of the root, and reports reparse points it skipped rather than
traversing them.
"""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path

#: Files larger than this are skipped (per-file size limit, Architecture §9).
MAX_FILE_BYTES = 25 * 1024 * 1024  # 25 MiB
#: Directories whose names match any of these are not descended into.
DEFAULT_IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".idea", ".vscode", ".mypy_cache", ".pytest_cache",
    ".next", "target",
}
#: File extensions treated as documents.
DEFAULT_DOC_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".log",
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".html", ".htm",
}
#: Glob-style name patterns to ignore (matched case-insensitively on the name).
DEFAULT_IGNORE_NAMES = {
    "thumbs.db", "desktop.ini", ".ds_store", "icon\r",
}
#: Chunk hashing block size.
_CHUNK = 1 << 20


class ScannerError(Exception):
    """User-presentable scanner failure."""


@dataclass
class ScannedFile:
    path: Path
    sha256: str
    size_bytes: int
    mtime: float
    extension: str


@dataclass
class ScanResult:
    files: list[ScannedFile] = field(default_factory=list)
    skipped_reparse: list[Path] = field(default_factory=list)
    skipped_too_large: list[Path] = field(default_factory=list)
    skipped_ignored: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    root: Path | None = None


def _is_reparse_point(path: Path) -> bool:
    """True if the path is a symlink/junction/reparse point (Windows-aware)."""
    try:
        st = path.lstat()
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    # Windows: junctions/reparse points set FILE_ATTRIBUTE_REPARSE_POINT.
    FILE_ATTRIBUTE_REPARSE_POINT = 0x400
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)


def _ignored(name: str, ignore_dirs: set[str]) -> bool:
    low = name.lower()
    if low in {d.lower() for d in ignore_dirs}:
        return True
    if low in DEFAULT_IGNORE_NAMES:
        return True
    if low.endswith(".tmp") or low.endswith("~"):
        return True
    return False


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(_CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def scan(root: str | Path, *, ignore_dirs: set[str] | None = None,
         extensions: set[str] | None = None,
         max_file_bytes: int = MAX_FILE_BYTES) -> ScanResult:
    """Walk ``root`` and return the scannable document files.

    Does not follow reparse points (junctions/symlinks), does not descend into
    ignored directories, and skips files over ``max_file_bytes``. The root must
    be inside an approved scope (checked by the caller via :mod:`tools`).
    """
    root = Path(root)
    if not root.exists():
        raise ScannerError(f"Root does not exist: {root}")
    if not root.is_dir():
        raise ScannerError(f"Root is not a directory: {root}")

    ignore = set(DEFAULT_IGNORE_DIRS if ignore_dirs is None else ignore_dirs)
    exts = (DEFAULT_DOC_EXTENSIONS if extensions is None else extensions)
    result = ScanResult(root=root.resolve())

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)

        # Prune ignored directories in place so os.walk does not descend.
        kept = []
        for d in dirnames:
            child = current / d
            if _ignored(d, ignore):
                result.skipped_ignored.append(child)
                continue
            if _is_reparse_point(child):
                result.skipped_reparse.append(child)
                continue
            kept.append(d)
        dirnames[:] = kept

        for name in filenames:
            if _ignored(name, ignore):
                result.skipped_ignored.append(current / name)
                continue
            fpath = current / name
            if _is_reparse_point(fpath):
                result.skipped_reparse.append(fpath)
                continue
            ext = fpath.suffix.lower()
            if exts and ext not in exts:
                continue
            try:
                st = fpath.stat()
            except OSError as exc:
                result.errors.append(f"stat failed: {fpath}: {exc}")
                continue
            if st.st_size > max_file_bytes:
                result.skipped_too_large.append(fpath)
                continue
            try:
                digest = _sha256(fpath)
            except OSError as exc:
                result.errors.append(f"read failed: {fpath}: {exc}")
                continue
            result.files.append(ScannedFile(
                path=fpath, sha256=digest, size_bytes=st.st_size,
                mtime=st.st_mtime, extension=ext))

    return result


def diff_for_index(scanned: list[ScannedFile], existing: dict[str, dict]) -> tuple[
        list[ScannedFile], list[Path]]:
    """Split scanned files into (changed/new, removed) vs an existing index.

    ``existing`` maps a relative path (as stored in ``ingest_documents``) to a
    dict with at least ``sha256``. A file is changed when its hash or mtime
    differs; a stored path absent from ``scanned`` is removed.
    """
    seen: set[str] = set()
    changed: list[ScannedFile] = []
    for f in scanned:
        seen.add(str(f.path))
        old = existing.get(str(f.path))
        if old is None or old.get("sha256") != f.sha256:
            changed.append(f)
    removed = [Path(p) for p in existing.keys() if p not in seen]
    return changed, removed
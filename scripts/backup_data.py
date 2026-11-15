r"""Back up the AgentSys SQLite database without stopping the app.

Uses SQLite's online backup API, so it is safe while the backend is running.
The archive contains agentsys.db and a manifest (schema version, created_at,
source, sha256). Secrets are NOT included: API keys live in Windows Credential
Manager and the local API token stays in api_token.txt.

Usage:
    python scripts/backup_data.py
    python scripts/backup_data.py --out D:\Backups\agentsys-2026-11-14.zip
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import sqlite3
import tempfile
import zipfile
from pathlib import Path


def default_data_dir() -> Path:
    root = os.environ.get("AGENTSYS_DATA_ROOT")
    if root:
        return Path(root) / "prototype"
    base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    return Path(base) / "AgentSys" / "prototype"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    data_dir = args.data_dir or default_data_dir()
    db = data_dir / "agentsys.db"
    if not db.is_file():
        print(f"error: database not found: {db}")
        return 1

    out = args.out
    if out is None:
        stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        out = data_dir.parent / "backups" / f"agentsys-{stamp}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="agentsys-backup-") as tmp:
        staged = Path(tmp) / "agentsys.db"
        src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            version = int(src.execute(
                "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
            ).fetchone()[0])
            dst = sqlite3.connect(staged)
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()

        manifest = {
            "created_at": _dt.datetime.now().isoformat(timespec="seconds"),
            "source": str(db),
            "schema_version": version,
            "database_sha256": sha256(staged),
            "note": "API keys and the local API token are not included.",
        }
        if out.exists():
            out.unlink()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(staged, "agentsys.db")
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))

    print(f"backup: {out}")
    print(f"schema_version: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
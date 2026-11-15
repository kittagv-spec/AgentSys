r"""Restore the AgentSys SQLite database from a backup made by backup_data.py.

Stops nothing itself: close AgentSys first. The current database is kept as
agentsys.db.pre-restore-<timestamp> unless --no-safety-copy is given.
The archive is verified (integrity_check, schema version) before replacement.

Usage:
    python scripts/restore_data.py D:\Backups\agentsys-2026-11-14.zip
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--no-safety-copy", action="store_true")
    args = ap.parse_args()

    data_dir = args.data_dir or default_data_dir()
    db = data_dir / "agentsys.db"
    data_dir.mkdir(parents=True, exist_ok=True)

    if not args.archive.is_file():
        print(f"error: archive not found: {args.archive}")
        return 1

    with tempfile.TemporaryDirectory(prefix="agentsys-restore-") as tmp:
        with zipfile.ZipFile(args.archive) as zf:
            names = zf.namelist()
            if "agentsys.db" not in names:
                print("error: archive has no agentsys.db")
                return 1
            zf.extract("agentsys.db", tmp)
            manifest = {}
            if "manifest.json" in names:
                try:
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                except ValueError:
                    manifest = {}

        staged = Path(tmp) / "agentsys.db"
        con = sqlite3.connect(staged)
        try:
            check = con.execute("PRAGMA integrity_check").fetchone()[0]
            if check != "ok":
                print(f"error: integrity_check failed: {check}")
                return 1
            try:
                version = int(con.execute(
                    "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
                ).fetchone()[0])
            except sqlite3.Error:
                print("error: no schema_version table")
                return 1
        finally:
            con.close()

        if db.exists() and not args.no_safety_copy:
            stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            safety = db.with_name(f"agentsys.db.pre-restore-{stamp}")
            shutil.copy2(db, safety)
            print(f"safety copy: {safety}")

        for suffix in ("-wal", "-shm"):
            side = db.with_name(db.name + suffix)
            if side.exists():
                side.unlink()
        shutil.copy2(staged, db)

    print(f"restored: {db}")
    print(f"schema_version: {version} (backup created {manifest.get('created_at', 'unknown')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
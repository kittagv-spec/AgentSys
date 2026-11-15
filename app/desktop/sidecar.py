"""AgentSys backend sidecar.

Runs only the FastAPI backend. The desktop shell launches this as a child
process and supervises it with a Windows Job Object; the UI static server and
WebView stay in the shell process.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import uvicorn  # noqa: E402

from main import app  # noqa: E402


def main() -> None:
    port = int(os.environ.get("PORT", "8175"))
    uvicorn.run(app, host="127.0.0.1", port=port,
                log_level="warning", access_log=False)


if __name__ == "__main__":
    main()
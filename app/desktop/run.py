"""AgentSys desktop app entry point.

Runs everything in ONE process with no terminal windows:
  - the backend API (FastAPI) on 127.0.0.1:8175, in a daemon thread
  - the UI file server on 127.0.0.1:8176, in a daemon thread
  - a native WebView2 window showing the UI

Launching via pythonw.exe (see AgentSysStart.bat) shows no console at all;
closing the window exits the app and all internal servers with it.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
import traceback
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API_PORT = 8175
UI_PORT = 8176

DESKTOP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = DESKTOP_DIR.parent / "backend"
UI_DIST = DESKTOP_DIR.parent / "frontend" / "dist"
LOG_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AgentSys" / "prototype" / "app.log"

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# Log to a file: pythonw has no stdout/stderr.
logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_port(port: int, timeout_s: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if port_in_use(port):
            return True
        time.sleep(0.2)
    return False


def start_api() -> None:
    if port_in_use(API_PORT):
        logging.info("API port %d already in use — reusing existing backend.", API_PORT)
        return
    try:
        sys.path.insert(0, str(BACKEND_DIR))
        import uvicorn
        from main import app

        uvicorn.run(app, host="127.0.0.1", port=API_PORT,
                    log_level="warning", access_log=False)
    except Exception:
        logging.error("API thread failed:\n%s", traceback.format_exc())


def start_ui() -> None:
    if port_in_use(UI_PORT):
        logging.info("UI port %d already in use — reusing existing UI server.", UI_PORT)
        return
    try:
        handler = partial(SimpleHTTPRequestHandler, directory=str(UI_DIST))
        handler.log_message = lambda *a, **k: None  # silence per-request logging
        httpd = ThreadingHTTPServer(("127.0.0.1", UI_PORT), handler)
        httpd.serve_forever()
    except Exception:
        logging.error("UI thread failed:\n%s", traceback.format_exc())


def select_folder() -> str | None:
    """Open a native folder picker dialog and return the chosen path, or None."""
    import webview

    try:
        result = webview.windows[0].create_file_dialog(
            webview.FOLDER_DIALOG,
            directory=str(Path.home()),
        )
        if isinstance(result, tuple) and len(result) > 0:
            return result[0]
        if isinstance(result, str):
            return result
        return None
    except Exception as exc:  # noqa: BLE001 — dialog failure is non-fatal
        logging.error("Folder picker dialog failed:\n%s", traceback.format_exc())
        return None


def main() -> None:
    logging.info("AgentSys desktop app starting.")
    if not UI_DIST.is_dir():
        logging.error("UI build missing at %s — run `npm run build` in app/frontend.", UI_DIST)

    threading.Thread(target=start_api, name="agentsys-api", daemon=True).start()
    threading.Thread(target=start_ui, name="agentsys-ui", daemon=True).start()

    # The window opens once the UI is being served; the UI itself reports
    # backend/Ollama status, so a slow API start is visible to the user.
    ui_ready = wait_port(UI_PORT, 15)
    if not ui_ready:
        logging.error("UI server did not come up; opening window anyway.")

    import webview

    try:
        window = webview.create_window(
            "AgentSys",
            f"http://127.0.0.1:{UI_PORT}/",
            width=1180,
            height=780,
            min_size=(880, 560),
            background_color="#0e1116",
        )
        window.expose(select_folder)
        webview.start(gui="edgechromium")
    except Exception:
        logging.error("WebView2 window failed:\n%s", traceback.format_exc())
        raise


if __name__ == "__main__":
    main()

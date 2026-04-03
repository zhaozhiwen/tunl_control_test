#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import subprocess
import sys

STATUS_DIR = Path(__file__).resolve().parent
ROOT_DIR = STATUS_DIR.parent
STATUS_FILE = STATUS_DIR / "flux_status.json"
HOST = "127.0.0.1"
PORT = 8765
VALID_STATUSES = {"pending", "running", "success", "warning", "blocked"}


def load_status() -> dict:
    return json.loads(STATUS_FILE.read_text())


def save_status(data: dict) -> None:
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    STATUS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def add_log(data: dict, message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    data.setdefault("log", []).append(f"[{timestamp}] {message}")
    data["log"] = data["log"][-200:]


def set_step_status(data: dict, step_id: int, status: str, message: str | None = None) -> bool:
    for step in data.get("steps", []):
        if step.get("id") == step_id:
            step["status"] = status
            if message is not None:
                step["message"] = message
            data["current_step"] = step_id
            if status == "running":
                data["run_state"] = "running"
            elif status == "blocked":
                data["run_state"] = "blocked"
            elif all(s.get("status") == "success" for s in data.get("steps", [])):
                data["run_state"] = "complete"
            return True
    return False


def reset_status(data: dict) -> None:
    data["run_state"] = "idle"
    data["current_step"] = 0
    data.setdefault("auto_run_all", False)
    for i, step in enumerate(data.get("steps", [])):
        step["status"] = "pending"
        step["message"] = "Waiting to start." if i == 0 else "Not started."
    data["log"] = [f"[{datetime.now().strftime('%H:%M:%S')}] Status reset."]


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            self._json(200, load_status())
            return
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else ""

        if self.headers.get("Content-Type", "").startswith("application/json") and raw:
            payload = json.loads(raw)
        else:
            payload = {k: v[0] for k, v in parse_qs(raw).items()}

        data = load_status()

        if parsed.path == "/api/reset":
            reset_status(data)
            save_status(data)
            self._json(200, {"ok": True, "status": data})
            return

        if parsed.path == "/api/update-step":
            try:
                step_id = int(payload.get("step_id"))
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "step_id must be an integer"})
                return

            status = str(payload.get("status", "")).strip().lower()
            message = payload.get("message")
            if status not in VALID_STATUSES:
                self._json(400, {"ok": False, "error": f"invalid status: {status}"})
                return
            if not set_step_status(data, step_id, status, message):
                self._json(404, {"ok": False, "error": f"step {step_id} not found"})
                return

            add_log(data, f"Step {step_id} updated to {status}.")
            save_status(data)
            self._json(200, {"ok": True, "status": data})
            return

        if parsed.path == "/api/set-mode":
            data["auto_run_all"] = bool(payload.get("auto_run_all"))
            add_log(data, f"Run mode set to {'auto-run-all' if data['auto_run_all'] else 'step-by-step'}.")
            save_status(data)
            self._json(200, {"ok": True, "status": data})
            return

        if parsed.path == "/api/log":
            message = str(payload.get("message", "")).strip()
            if not message:
                self._json(400, {"ok": False, "error": "message is required"})
                return
            add_log(data, message)
            save_status(data)
            self._json(200, {"ok": True, "status": data})
            return

        if parsed.path == "/api/run-next":
            subprocess.Popen(
                [sys.executable, str(ROOT_DIR / "flux_driver.py")],
                cwd=ROOT_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._json(200, {"ok": True, "status": load_status()})
            return

        self._json(404, {"ok": False, "error": "not found"})


def main() -> None:
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Serving flux status frontend at http://{HOST}:{PORT}")
    httpd.serve_forever()


if __name__ == "__main__":
    main()

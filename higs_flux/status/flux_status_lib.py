#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

STATUS_DIR = Path(__file__).resolve().parent
STATUS_FILE = STATUS_DIR / "flux_status.json"


def _load() -> dict:
    return json.loads(STATUS_FILE.read_text())


def _save(data: dict) -> None:
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    STATUS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def _append_log(data: dict, message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    data.setdefault("log", []).append(f"[{timestamp}] {message}")
    data["log"] = data["log"][-200:]


def reset_status() -> None:
    data = _load()
    data["run_state"] = "idle"
    data["current_step"] = 0
    data.setdefault("auto_run_all", False)
    for i, step in enumerate(data.get("steps", [])):
        step["status"] = "pending"
        step["message"] = "Waiting to start." if i == 0 else "Not started."
    data["log"] = [f"[{datetime.now().strftime('%H:%M:%S')}] Status reset."]
    _save(data)


def update_step(step_id: int, status: str, message: Optional[str] = None) -> None:
    data = _load()
    found = False
    for step in data.get("steps", []):
        if step.get("id") == step_id:
            found = True
            step["status"] = status
            if message is not None:
                step["message"] = message
            break
    if not found:
        raise ValueError(f"Step {step_id} not found in status file.")

    data["current_step"] = step_id
    if status == "running":
        data["run_state"] = "running"
    elif status == "blocked":
        data["run_state"] = "blocked"
    elif all(step.get("status") == "success" for step in data.get("steps", [])):
        data["run_state"] = "complete"

    _append_log(data, f"Step {step_id} -> {status}: {message or ''}".strip())
    _save(data)


def log_message(message: str) -> None:
    data = _load()
    _append_log(data, message)
    _save(data)


def set_auto_run_all(enabled: bool) -> None:
    data = _load()
    data["auto_run_all"] = bool(enabled)
    _append_log(data, f"Run mode set to {'auto-run-all' if data['auto_run_all'] else 'step-by-step'}.")
    _save(data)

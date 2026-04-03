#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

from status.flux_status_lib import log_message, reset_status, update_step

BASE_DIR = Path(__file__).resolve().parent
STATUS_FILE = BASE_DIR / "status" / "flux_status.json"
SUMMARY_CSV = BASE_DIR / "fit_outputs" / "fit_summary.csv"
LOG_MD = BASE_DIR / "flux_log.md"


def load_status() -> dict:
    return json.loads(STATUS_FILE.read_text())


def save_status(data: dict) -> None:
    STATUS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def auto_mode() -> bool:
    return bool(load_status().get("auto_run_all", False))


def mark_waiting(next_step: int) -> None:
    data = load_status()
    data["run_state"] = "waiting"
    data["current_step"] = next_step
    save_status(data)
    log_message(f"Paused before step {next_step}. Waiting for manual continue.")


def run_cmd(command: list[str], description: str) -> str:
    log_message(f"Running: {description}")
    result = subprocess.run(command, cwd=BASE_DIR, capture_output=True, text=True)
    output = (result.stdout or "").strip()
    err = (result.stderr or "").strip()
    if result.returncode != 0:
        if err:
            log_message(err)
        raise RuntimeError(f"{description} failed with code {result.returncode}")
    if output:
        log_message(output.splitlines()[-1])
    return output


def check_one_output(step_id: int, script_name: str, ok_message: str, fail_label: str) -> bool:
    update_step(step_id, "running", f"Running {script_name}.")
    output = run_cmd([sys.executable, script_name], script_name).strip()
    if output == "1":
        update_step(step_id, "success", ok_message)
        return True
    update_step(step_id, "blocked", f"{fail_label} returned {output!r}.")
    return False


def run_flux() -> bool:
    update_step(4, "running", "Flux run started. Counting events to 1000.")
    result = subprocess.run([sys.executable, "flux_run.py"], cwd=BASE_DIR, capture_output=True, text=True)
    if result.returncode != 0:
        update_step(4, "blocked", f"flux_run.py failed with code {result.returncode}.")
        return False
    last_line = (result.stdout or "").strip().splitlines()[-1] if (result.stdout or "").strip() else ""
    update_step(4, "success", f"Flux run finished at {last_line or 'unknown'} events.")
    return True


def run_fit() -> bool:
    update_step(5, "running", "Quadratic fit analysis started.")
    result = subprocess.run(
        ["uv", "run", "--with", "matplotlib", "--with", "pandas", "--with", "numpy", "python", "fit_pbglass_vs_4pad.py"],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        update_step(5, "blocked", f"fit_pbglass_vs_4pad.py failed with code {result.returncode}.")
        if result.stderr:
            log_message(result.stderr.strip())
        return False
    update_step(5, "success", "Processed fit analysis successfully.")
    return True


def review_outliers() -> bool:
    update_step(6, "running", "Reviewing fit summary for outliers.")
    rows = list(csv.DictReader(SUMMARY_CSV.open()))
    if not rows:
        update_step(6, "blocked", "fit_summary.csv is empty.")
        return False

    if "b" in rows[0]:
        metric = "b"
        metric_err = "b_err"
        reverse = False
    elif "gradient" in rows[0]:
        metric = "gradient"
        metric_err = "gradient_err"
        reverse = True
    else:
        update_step(6, "blocked", "No supported comparison column found in fit_summary.csv.")
        return False

    sorted_rows = sorted(rows, key=lambda r: float(r[metric]), reverse=reverse)
    top = sorted_rows[0]
    bottom = sorted_rows[-1]
    update_step(
        6,
        "success",
        f"Outlier review done. Most different files: {top['file']} ({metric}={float(top[metric]):.6g} ± {float(top[metric_err]):.3g}) and {bottom['file']} ({metric}={float(bottom[metric]):.6g} ± {float(bottom[metric_err]):.3g}).",
    )
    return True


def update_log_table() -> bool:
    update_step(7, "running", "Updating flux_log.md.")
    rows = list(csv.DictReader(SUMMARY_CSV.open()))
    if not rows:
        update_step(7, "blocked", "Cannot update log because fit_summary.csv is empty.")
        return False

    if "a" in rows[0] and "a_err" in rows[0] and "b" in rows[0] and "b_err" in rows[0]:
        lines = [
            "| File | a | a Error | b | b Error |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for row in rows:
            lines.append(
                f"| {row['file']} | {float(row['a']):.6g} | {float(row['a_err']):.6g} | {float(row['b']):.6g} | {float(row['b_err']):.6g} |"
            )
    elif "gradient" in rows[0] and "gradient_err" in rows[0]:
        lines = [
            "| File | Gradient | Gradient Error |",
            "| --- | ---: | ---: |",
        ]
        for row in rows:
            lines.append(f"| {row['file']} | {float(row['gradient']):.6g} | {float(row['gradient_err']):.6g} |")
    else:
        update_step(7, "blocked", "No supported columns found for writing flux_log.md.")
        return False

    LOG_MD.write_text("\n".join(lines) + "\n")
    update_step(7, "success", f"Updated {LOG_MD.name} with {len(rows)} rows.")
    return True


def finish_prompt() -> bool:
    update_step(8, "success", "Measurement run complete. Ready to stop or restart.")
    return True


def run_from_next_step() -> None:
    status = load_status()
    current_step = int(status.get("current_step", 0))
    start_step = current_step + 1 if status.get("steps", [{}])[current_step].get("status") == "success" else current_step
    if start_step <= 0:
        update_step(0, "success", "User confirmed readiness.")
        start_step = 1

    steps = [
        (1, lambda: check_one_output(1, "beam_check.py", "Beam check returned 1.", "Beam check")),
        (2, lambda: check_one_output(2, "attenuator_upstream.py", "Upstream attenuator returned 1.", "Upstream attenuator")),
        (3, lambda: check_one_output(3, "attenuator_downstream.py", "Downstream attenuator returned 1.", "Downstream attenuator")),
        (4, run_flux),
        (5, run_fit),
        (6, review_outliers),
        (7, update_log_table),
        (8, finish_prompt),
    ]

    for step_id, func in steps:
        if step_id < start_step:
            continue
        ok = func()
        if not ok:
            return
        if not auto_mode() and step_id < 8:
            mark_waiting(step_id + 1)
            return

    data = load_status()
    data["run_state"] = "complete"
    save_status(data)
    log_message("All steps completed.")


def main() -> None:
    if "--reset" in sys.argv:
        reset_status()

    status = load_status()
    if not auto_mode() and status.get("run_state") == "complete":
        reset_status()
        update_step(0, "success", "User confirmed readiness.")
        mark_waiting(1)
        return

    run_from_next_step()


if __name__ == "__main__":
    main()

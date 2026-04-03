# HIGS Flux Measurement Folder

This folder contains the data files, measurement scripts, fit analysis tools, and the local status webpage for the HIGS flux workflow.

## Main data files

- `PbGlass_20240719.txt` ... `PbGlass_20240828.txt`
  - Raw measurement text files used for fitting and comparison.
  - The current fit script reads all `.txt` files in this folder.

## Measurement workflow scripts

- `beam_check.py`
  - Step 1 of the measurement flow.
  - Performs the beam check and prints `1` on normal result.
  - Also updates the live status JSON.

- `attenuator_upstream.py`
  - Step 2 of the measurement flow.
  - Checks/handles the upstream attenuator and prints `1` on normal result.
  - Also updates the live status JSON.

- `attenuator_downstream.py`
  - Step 3 of the measurement flow.
  - Checks/handles the downstream attenuator and prints `1` on normal result.
  - Also updates the live status JSON.

- `flux_run.py`
  - Step 4 of the measurement flow.
  - Simulates or performs the event counter run from 1 to 1000.
  - Also updates the live status JSON while running.

- `flux_driver.py`
  - Main workflow driver for the full measurement sequence.
  - Runs the steps in order.
  - Obeys the UI mode in `flux_status.json`:
    - auto mode: continue through all steps
    - step-by-step mode: pause after each step

## Fit and analysis scripts

- `fit_pbglass_vs_4pad.py`
  - Step 5 of the measurement flow.
  - Reads all `.txt` files in this folder.
  - Fits `PbGlass_narrow` vs `4pad` using the current quadratic model:
    - `y = a*x*x + b*x`
  - Produces per-file plots, summary CSV, comparison plots, and the combined plot.
  - Also updates the live status JSON during processing.

- `flux_log.md`
  - Step 7 output log.
  - Overwritten each run.
  - Contains a markdown table summarizing one row per file with the current fit values/errors used by the workflow.

- `higs_flux.md`
  - Human-readable measurement instructions for this folder.
  - Defines the intended step order and operator interaction style.

## Live status / webpage files

These are now grouped under:

- `status/`

Files in that folder:

- `status/flux_status.json`
  - Central live status state file used by the workflow and webpage.
  - Stores current step, run state, per-step status, log entries, and mode selection.

- `status/flux_status_lib.py`
  - Shared helper functions for reading/writing `status/flux_status.json`.
  - Used by the scripts to report progress.

- `status/flux_status_server.py`
  - Small local Python server for the status webpage.
  - Serves the HTML page, API endpoints, and result files.

- `status/flux_status_frontend.html`
  - Local webpage UI for monitoring the measurement flow.
  - Shows step status, run log, run mode, and the latest combined fit plot.
  - Can update mode and trigger the next run step through the local server.

- `status/flux_status_server.log`
  - Log output from the local status server.

## Generated output folder

All generated fit products are stored in:

- `fit_outputs/`

Important files inside it include:

- `fit_summary.csv`
  - Table of fit results for all processed `.txt` files.
  - For the current quadratic workflow, this includes values such as `a`, `a_err`, `b`, `b_err`, `r_squared`, and number of points.

- `all_quadratic_fits_combined.png`
  - Combined plot showing raw data points and quadratic fit curves for all `.txt` files.
  - This is the main plot now embedded directly in the webpage.

- `quadratic_a_comparison.png`
  - Comparison plot of fitted `a` values with error bars.

- `quadratic_b_comparison.png`
  - Comparison plot of fitted `b` values with error bars.

- `PbGlass_*_fit.png`
  - Individual fit plot for each raw `.txt` file.

## Notes

- The current workflow uses quadratic fits.
- The main fit parameters in the current analysis are `a` and `b`.
- Older linear-fit output files have been removed so this folder now reflects the current workflow more cleanly.

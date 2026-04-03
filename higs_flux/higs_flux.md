# higs_flux

This file contains instructions for you as an agent to run the flux measurement at the HIGS facility.

## Flux measurement steps

Your working directory is `tunl_control_test/higs_flux` under your workspace.

Follow the steps below in order.

- If a step returns a normal or positive result, proceed to the next step.
- If a step returns an abnormal or negative result, stop and wait for your user's instruction to abort or continue.
- Give your user feedback after every step.

0. Ask your user to confirm that everything needed is ready.
1. Read the beam status by running `beam_check.py`.
2. Set the upstream attenuator using `attenuator_upstream.py` and return its status.
3. Set the downstream attenuator using `attenuator_downstream.py` and return its status.
4. Run data taking using `flux_run.py` to take 1000 events.
5. Analyze all run output `.txt` files using `fit_pbglass_vs_4pad.py` and show the user the resulting quadratic fit plot.
6. Check whether any fit result is very different from the others, using the current quadratic fit parameters, and show the user the relevant fit plot and more details.
7. Update the run log file `flux_log.md` by overwriting it with a markdown table containing one row per file with the current quadratic fit values and errors.
8. Ask your user whether to end the measurement or restart it from the beginning.

## Note

If you are a subagent called by another agent to do the measurement, report your feedback back for every step promptly.

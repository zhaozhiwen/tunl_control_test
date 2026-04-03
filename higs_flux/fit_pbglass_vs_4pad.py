#!/usr/bin/env python3
from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from status.flux_status_lib import log_message, update_step

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "fit_outputs"
SUMMARY_CSV = OUTPUT_DIR / "fit_summary.csv"
SUMMARY_PLOT = OUTPUT_DIR / "quadratic_b_comparison.png"
A_PLOT = OUTPUT_DIR / "quadratic_a_comparison.png"
COMBINED_FITS_PLOT = OUTPUT_DIR / "all_quadratic_fits_combined.png"


def load_data(path: Path) -> pd.DataFrame:
    rows = []
    with path.open() as f:
        next(f, None)
        for line_number, line in enumerate(f, start=2):
            parts = line.strip().split()
            if not parts:
                continue

            if len(parts) >= 15:
                fourpad = parts[2]
                pbglass_narrow = parts[13]
            elif len(parts) == 14:
                fourpad = parts[2]
                pbglass_narrow = parts[12]
            else:
                raise ValueError(
                    f"Expected at least 14 fields in {path.name} line {line_number}, found {len(parts)}: {parts}"
                )

            rows.append(
                {
                    "4pad": pd.to_numeric(fourpad, errors="coerce"),
                    "PbGlass_narrow": pd.to_numeric(pbglass_narrow, errors="coerce"),
                }
            )

    df = pd.DataFrame(rows).dropna()
    if len(df) < 2:
        raise ValueError(f"Not enough valid rows in {path.name} after cleaning.")
    return df


def fit_quadratic_no_constant(df: pd.DataFrame) -> dict:
    x = df["4pad"].to_numpy(dtype=float)
    y = df["PbGlass_narrow"].to_numpy(dtype=float)

    design = np.column_stack((x**2, x))
    coeffs, residuals, rank, singular_values = np.linalg.lstsq(design, y, rcond=None)
    a, b = coeffs

    y_fit = a * x**2 + b * x
    n = len(x)
    p = 2
    dof = n - p

    if dof > 0:
        ss_res = np.sum((y - y_fit) ** 2)
        sigma2 = ss_res / dof
        cov = sigma2 * np.linalg.inv(design.T @ design)
        a_err = math.sqrt(cov[0, 0])
        b_err = math.sqrt(cov[1, 1])
    else:
        a_err = float("nan")
        b_err = float("nan")

    ss_res = np.sum((y - y_fit) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r_squared = 1 - ss_res / ss_tot if ss_tot != 0 else float("nan")

    return {
        "x": x,
        "y": y,
        "y_fit": y_fit,
        "a": a,
        "a_err": a_err,
        "b": b,
        "b_err": b_err,
        "r_squared": r_squared,
        "n_points": len(x),
    }


def make_single_plot(name: str, fit: dict) -> None:
    x_line = np.linspace(np.min(fit["x"]), np.max(fit["x"]), 400)
    y_line = fit["a"] * x_line**2 + fit["b"] * x_line

    plt.figure(figsize=(8, 6))
    plt.scatter(fit["x"], fit["y"], label="Data", color="tab:blue")
    plt.plot(x_line, y_line, label="Quadratic fit", color="tab:red")
    plt.xlabel("4pad")
    plt.ylabel("PbGlass_narrow")
    plt.title(f"{name}: PbGlass_narrow vs 4pad")
    plt.grid(True, alpha=0.3)
    plt.legend()

    text = (
        f"a = {fit['a']:.6g} ± {fit['a_err']:.2g}\n"
        f"b = {fit['b']:.6g} ± {fit['b_err']:.2g}\n"
        f"R² = {fit['r_squared']:.6f}\n"
        f"N = {fit['n_points']}"
    )
    plt.gca().text(
        0.05,
        0.95,
        text,
        transform=plt.gca().transAxes,
        va="top",
        bbox=dict(boxstyle="round", facecolor="white", alpha=0.85),
    )

    out_path = OUTPUT_DIR / f"{Path(name).stem}_fit.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


def make_b_plot(summary: pd.DataFrame) -> None:
    labels = summary["file"].tolist()
    x = np.arange(len(labels))

    plt.figure(figsize=(max(10, len(labels) * 1.2), 6))
    plt.errorbar(
        x,
        summary["b"],
        yerr=summary["b_err"],
        fmt="o",
        capsize=5,
        color="tab:green",
    )
    plt.xticks(x, labels, rotation=45, ha="right")
    plt.xlabel("File")
    plt.ylabel("b coefficient")
    plt.title("Comparison of fitted b coefficients")
    plt.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(SUMMARY_PLOT, dpi=200)
    plt.close()


def make_a_plot(summary: pd.DataFrame) -> None:
    labels = summary["file"].tolist()
    x = np.arange(len(labels))

    plt.figure(figsize=(max(10, len(labels) * 1.2), 6))
    plt.errorbar(
        x,
        summary["a"],
        yerr=summary["a_err"],
        fmt="o",
        capsize=5,
        color="tab:purple",
    )
    plt.xticks(x, labels, rotation=45, ha="right")
    plt.xlabel("File")
    plt.ylabel("a coefficient")
    plt.title("Comparison of fitted a coefficients")
    plt.grid(True, axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(A_PLOT, dpi=200)
    plt.close()


def make_combined_fits_plot(fits: list[dict]) -> None:
    plt.figure(figsize=(10, 7))

    for item in fits:
        fit = item["fit"]
        label = Path(item["file"]).stem
        x_line = np.linspace(np.min(fit["x"]), np.max(fit["x"]), 400)
        y_line = fit["a"] * x_line**2 + fit["b"] * x_line

        plt.scatter(fit["x"], fit["y"], s=24, alpha=0.6, label=f"{label} data")
        plt.plot(x_line, y_line, linewidth=2, alpha=0.9, label=f"{label} fit")

    plt.xlabel("4pad")
    plt.ylabel("PbGlass_narrow")
    plt.title("All PbGlass_narrow vs 4pad data and quadratic fits")
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=8, ncol=2)
    plt.tight_layout()
    plt.savefig(COMBINED_FITS_PLOT, dpi=200)
    plt.close()


def main() -> None:
    update_step(5, 'running', 'Quadratic fit analysis started.')
    OUTPUT_DIR.mkdir(exist_ok=True)
    txt_files = sorted(BASE_DIR.glob("*.txt"))
    if not txt_files:
        update_step(5, 'blocked', 'No .txt files found for fitting.')
        raise FileNotFoundError(f"No .txt files found in {BASE_DIR}")

    rows = []
    all_fits = []
    for path in txt_files:
        log_message(f'Processing {path.name}')
        df = load_data(path)
        fit = fit_quadratic_no_constant(df)
        make_single_plot(path.name, fit)
        all_fits.append({"file": path.name, "fit": fit})
        rows.append(
            {
                "file": path.name,
                "a": fit["a"],
                "a_err": fit["a_err"],
                "b": fit["b"],
                "b_err": fit["b_err"],
                "r_squared": fit["r_squared"],
                "n_points": fit["n_points"],
            }
        )

    summary = pd.DataFrame(rows)
    summary.to_csv(SUMMARY_CSV, index=False)
    make_b_plot(summary)
    make_a_plot(summary)
    make_combined_fits_plot(all_fits)
    update_step(5, 'success', f'Processed {len(summary)} files and saved quadratic plots.')

    print(f"Processed {len(summary)} files.")
    print(f"Summary saved to: {SUMMARY_CSV}")
    print(f"b comparison plot saved to: {SUMMARY_PLOT}")
    print(f"a comparison plot saved to: {A_PLOT}")
    print(f"Combined fits plot saved to: {COMBINED_FITS_PLOT}")


if __name__ == "__main__":
    main()

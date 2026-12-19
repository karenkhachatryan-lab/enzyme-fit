"""Report generation: kinetics plot, Lineweaver-Burk comparison, residuals,
and JSON export."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from enzyme_fit import __version__
from enzyme_fit.data import EnzymeKineticsData
from enzyme_fit.models import FitResult, classify_kinetics, lineweaver_burk_fit

_MODEL_COLORS = {"MichaelisMenten": "#1b9e77", "Haldane": "#8c2d8c"}
_REPORT_SUFFIXES = {".pdf", ".png", ".svg", ".jpg", ".jpeg", ".json"}


def _with_extension(output: Path, ext: str) -> Path:
    if output.suffix.lower() in _REPORT_SUFFIXES:
        return output.with_suffix(ext)
    return output.with_name(output.name + ext)


def build_figure(data: EnzymeKineticsData, results: list[FitResult], best: FitResult) -> plt.Figure:
    fig, (ax_main, ax_lb, ax_res) = plt.subplots(
        3, 1, figsize=(8, 11), gridspec_kw={"height_ratios": [2.5, 1.3, 1]}
    )

    s_smooth = np.linspace(data.substrate.min(), data.substrate.max(), 300)
    for r in results:
        style = "-" if r.model_name == best.model_name else "--"
        lw = 2.5 if r.model_name == best.model_name else 1.3
        label = f"{r.model_name} (R²={r.r2:.4f})" + (" — best" if r.model_name == best.model_name else "")
        ax_main.plot(
            s_smooth, r.predict(s_smooth), style, lw=lw,
            color=_MODEL_COLORS.get(r.model_name, "gray"), label=label,
        )

    if data.velocity_std is not None:
        ax_main.errorbar(
            data.substrate, data.velocity, yerr=data.velocity_std, fmt="o",
            color="black", ecolor="gray", capsize=3, label="Experimental data", zorder=5,
        )
    else:
        ax_main.scatter(data.substrate, data.velocity, color="black", zorder=5, label="Experimental data")

    ax_main.set_xlabel("Substrate concentration, [S]")
    ax_main.set_ylabel("Initial velocity, v")
    ax_main.set_title("Enzyme kinetics — model comparison")
    ax_main.legend(loc="lower right", fontsize=8)
    ax_main.grid(alpha=0.3)

    behavior = classify_kinetics(best, data)
    ax_main.text(
        0.02, 0.98, behavior, transform=ax_main.transAxes, ha="left", va="top",
        fontsize=8, style="italic", color="dimgray", wrap=True,
        bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.8, "edgecolor": "lightgray"},
    )

    # Lineweaver-Burk diagnostic comparison (double-reciprocal plot).
    lb_mask = (
        np.isfinite(data.substrate)
        & (data.substrate > 0)
        & np.isfinite(data.velocity)
        & (data.velocity > 0)
    )
    if np.any(lb_mask):
        inv_s = 1.0 / data.substrate[lb_mask]
        inv_v = 1.0 / data.velocity[lb_mask]
        ax_lb.scatter(inv_s, inv_v, color="black", zorder=5, label="1/v vs 1/[S]")
        try:
            lb = lineweaver_burk_fit(data)
            inv_s_smooth = np.linspace(0, inv_s.max() * 1.1, 50)
            ax_lb.plot(
                inv_s_smooth, lb["slope"] * inv_s_smooth + lb["intercept"], "--", color="firebrick",
                label=f"LB linear fit (Km={lb['Km']:.4g}, Vmax={lb['Vmax']:.4g})",
            )
        except ValueError as exc:
            ax_lb.text(
                0.5, 0.5, str(exc), transform=ax_lb.transAxes, ha="center", va="center",
                fontsize=8, color="firebrick",
            )
    else:
        ax_lb.text(
            0.5, 0.5, "Lineweaver-Burk unavailable (no positive velocities).",
            transform=ax_lb.transAxes, ha="center", va="center", fontsize=8, color="firebrick",
        )
    ax_lb.axhline(1.0 / best.params["Vmax"], color=_MODEL_COLORS.get(best.model_name, "gray"), lw=1, alpha=0.6)
    ax_lb.set_xlabel("1 / [S]")
    ax_lb.set_ylabel("1 / v")
    ax_lb.set_title(
        f"Lineweaver-Burk diagnostic — nonlinear fit: Km={best.params['Km']:.4g}, "
        f"Vmax={best.params['Vmax']:.4g} ({best.model_name})"
    )
    ax_lb.legend(loc="upper left", fontsize=8)
    ax_lb.grid(alpha=0.3)

    residuals = data.velocity - best.predict(data.substrate)
    ax_res.axhline(0, color="black", lw=1)
    ax_res.scatter(data.substrate, residuals, color=_MODEL_COLORS.get(best.model_name, "gray"))
    ax_res.set_xlabel("Substrate concentration, [S]")
    ax_res.set_ylabel("Residual (v)")
    ax_res.set_title(f"Residuals — best model ({best.model_name})")
    ax_res.grid(alpha=0.3)

    fig.suptitle(f"enzyme-fit v{__version__}", fontsize=9, x=0.99, y=0.998, ha="right", color="gray")
    fig.tight_layout()
    return fig


def save_report(
    data: EnzymeKineticsData,
    results: list[FitResult],
    best: FitResult,
    output: str | Path,
    formats: tuple[str, ...] = ("pdf", "png"),
) -> list[Path]:
    """Render and save the report figure in the requested formats."""
    output = Path(output)
    fig = build_figure(data, results, best)
    saved = []
    for fmt in formats:
        path = _with_extension(output, f".{fmt}")
        fig.savefig(path, dpi=200, bbox_inches="tight")
        saved.append(path)
    plt.close(fig)
    return saved


def export_json(
    data: EnzymeKineticsData,
    results: list[FitResult],
    best: FitResult,
    output: str | Path,
) -> Path:
    """Write fitted parameters, metrics, and the Lineweaver-Burk comparison to
    a JSON file for downstream use."""
    output = _with_extension(Path(output), ".json")
    try:
        lb = lineweaver_burk_fit(data)
    except ValueError:
        lb = {"Km": float("nan"), "Vmax": float("nan")}
    payload = {
        "enzyme_fit_version": __version__,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_file": str(data.source),
        "n_data_points": len(data),
        "best_model": best.model_name,
        "kinetics_classification": classify_kinetics(best, data),
        "models": [
            {
                "name": r.model_name,
                "params": r.params,
                "param_errors": r.param_errors,
                "r2": r.r2,
                "rmse": r.rmse,
                "aic": r.aic,
                "n_points_used": r.n_points,
            }
            for r in results
        ],
        "lineweaver_burk_diagnostic": {
            "Km": lb["Km"],
            "Vmax": lb["Vmax"],
            "note": (
                "Ordinary least squares on 1/v vs 1/[S], provided only for comparison. "
                "It weights low-velocity points disproportionately and typically differs "
                "from the nonlinear (best_model) estimate above."
            ),
        },
    }
    output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output

"""Enzyme kinetics models, curve fitting, and goodness-of-fit metrics."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import warnings

import numpy as np
from scipy.optimize import curve_fit

from enzyme_fit.data import EnzymeKineticsData


def michaelis_menten(s: np.ndarray, vmax: float, km: float) -> np.ndarray:
    """Michaelis-Menten model: v = Vmax * S / (Km + S)."""
    return vmax * s / (km + s)


def haldane(s: np.ndarray, vmax: float, km: float, ki: float) -> np.ndarray:
    """Haldane substrate-inhibition model: v = Vmax * S / (Km + S + S^2/Ki)."""
    return vmax * s / (km + s + np.square(s) / ki)


@dataclass
class ModelSpec:
    name: str
    func: callable
    param_names: tuple[str, ...]
    p0: callable
    bounds: callable


def _mm_p0(data: EnzymeKineticsData) -> list[float]:
    vmax0 = float(data.velocity.max()) * 1.2
    half = vmax0 / 2.0
    idx = int(np.argmin(np.abs(data.velocity - half)))
    km0 = max(float(data.substrate[idx]), 1e-6)
    return [max(vmax0, 1e-6), km0]


def _mm_bounds(data: EnzymeKineticsData):
    return ([1e-9, 1e-9], [np.inf, np.inf])


def _haldane_p0(data: EnzymeKineticsData) -> list[float]:
    vmax0, km0 = _mm_p0(data)
    ki0 = float(data.substrate.max()) * 10.0
    return [vmax0, km0, max(ki0, 1e-6)]


def _haldane_bounds(data: EnzymeKineticsData):
    return ([1e-9, 1e-9, 1e-9], [np.inf, np.inf, np.inf])


MODEL_REGISTRY: dict[str, ModelSpec] = {
    "MichaelisMenten": ModelSpec(
        "MichaelisMenten", michaelis_menten, ("Vmax", "Km"), _mm_p0, _mm_bounds
    ),
    "Haldane": ModelSpec("Haldane", haldane, ("Vmax", "Km", "Ki"), _haldane_p0, _haldane_bounds),
}


@dataclass
class FitResult:
    model_name: str
    params: dict[str, float]
    param_errors: dict[str, float]
    r2: float
    rmse: float
    aic: float
    n_points: int
    predict: callable = field(repr=False, default=None)


def _compute_metrics(y: np.ndarray, y_pred: np.ndarray, n_params: int) -> tuple[float, float, float]:
    residuals = y - y_pred
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    n = y.size
    rmse = float(np.sqrt(ss_res / n))
    aic = float("-inf") if ss_res == 0.0 else float(n * np.log(ss_res / n) + 2 * n_params)
    return r2, rmse, aic


def fit_model(data: EnzymeKineticsData, model_name: str) -> FitResult:
    """Fit a single named model (MichaelisMenten or Haldane)."""
    if model_name not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model '{model_name}'. Available: {list(MODEL_REGISTRY)}")
    spec = MODEL_REGISTRY[model_name]

    fit_kwargs: dict = {}
    if data.velocity_std is not None:
        if not np.all(np.isfinite(data.velocity_std)) or np.any(data.velocity_std <= 0):
            raise ValueError("velocity_std values must be finite and strictly positive")
        fit_kwargs["sigma"] = data.velocity_std
        fit_kwargs["absolute_sigma"] = True

    p0 = spec.p0(data)
    bounds = spec.bounds(data)
    popt, pcov = curve_fit(
        spec.func, data.substrate, data.velocity, p0=p0, bounds=bounds, maxfev=20000, **fit_kwargs
    )
    perr = np.sqrt(np.diag(pcov))

    y_pred = spec.func(data.substrate, *popt)
    r2, rmse, aic = _compute_metrics(data.velocity, y_pred, len(popt))

    params = dict(zip(spec.param_names, (float(v) for v in popt)))
    param_errors = dict(zip(spec.param_names, (float(v) for v in perr)))

    return FitResult(
        model_name=model_name,
        params=params,
        param_errors=param_errors,
        r2=r2,
        rmse=rmse,
        aic=aic,
        n_points=data.substrate.size,
        predict=lambda s, _f=spec.func, _p=popt: _f(s, *_p),
    )


def fit_all(
    data: EnzymeKineticsData, model_names: tuple[str, ...] = ("MichaelisMenten", "Haldane")
) -> list[FitResult]:
    """Fit all requested models, skipping (with a warning) any that fail to converge."""
    results = []
    for name in model_names:
        try:
            results.append(fit_model(data, name))
        except RuntimeError as exc:
            warnings.warn(f"Model '{name}' failed to converge: {exc}")
    if not results:
        raise RuntimeError("No model converged on the given data")
    return results


def select_best_model(results: list[FitResult]) -> FitResult:
    """Select the model with the lowest AIC, breaking exact ties by fewest
    parameters. Both models here are fit on the same full dataset, so AIC
    values are always directly comparable."""
    return min(results, key=lambda r: (r.aic, len(r.params)))


def lineweaver_burk_fit(data: EnzymeKineticsData) -> dict[str, float]:
    """Classic double-reciprocal linearization (1/v vs 1/S), fit by ordinary
    linear least squares. Provided only as a diagnostic comparison to the
    nonlinear fit: because it minimizes squared error in 1/v space, it
    disproportionately weights low-velocity (high 1/v) points and is known to
    give systematically different Km/Vmax estimates than direct nonlinear
    regression on the same data."""
    valid = (
        np.isfinite(data.substrate)
        & (data.substrate > 0)
        & np.isfinite(data.velocity)
        & (data.velocity > 0)
    )
    if not np.all(valid):
        warnings.warn("Excluding non-positive or non-finite points from Lineweaver-Burk fit.")
    substrate = data.substrate[valid]
    velocity = data.velocity[valid]
    if substrate.size < 2 or np.unique(substrate).size < 2:
        raise ValueError(
            "Lineweaver-Burk fit requires at least 2 distinct substrate concentrations with positive velocity."
        )
    inv_s = 1.0 / substrate
    inv_v = 1.0 / velocity
    slope, intercept = np.polyfit(inv_s, inv_v, 1)
    vmax_lb = 1.0 / intercept if intercept != 0 else float("nan")
    km_lb = slope * vmax_lb
    return {"Vmax": float(vmax_lb), "Km": float(km_lb), "slope": float(slope), "intercept": float(intercept)}


def classify_kinetics(best: FitResult, data: EnzymeKineticsData) -> str:
    """Human-readable classification: plain Michaelis-Menten behavior, or
    substrate inhibition (Haldane) with the optimal substrate concentration."""
    vmax = best.params["Vmax"]
    km = best.params["Km"]
    efficiency = vmax / km if km > 0 else float("nan")

    if best.model_name == "MichaelisMenten":
        return (
            f"Classic Michaelis-Menten behavior, no substrate inhibition detected "
            f"(Vmax/Km efficiency ratio = {efficiency:.4g})."
        )

    ki = best.params.get("Ki")
    ki_err = best.param_errors.get("Ki", float("inf"))
    max_s = float(data.substrate.max())
    if (
        ki is None
        or not math.isfinite(ki)
        or not math.isfinite(ki_err)
        or ki_err >= ki
        or ki > 100 * max_s
    ):
        ki_label = "None" if ki is None else f"{ki:.4g}"
        return (
            f"Haldane fit selected by AIC, but Ki is poorly constrained by this data "
            f"(Ki={ki_label}); effectively indistinguishable from plain Michaelis-Menten "
            f"(Vmax/Km efficiency ratio = {efficiency:.4g})."
        )

    s_opt = float(np.sqrt(km * ki))
    return (
        f"Substrate inhibition detected (Ki = {ki:.4g}): velocity peaks near "
        f"[S] = sqrt(Km*Ki) = {s_opt:.4g}, then declines at higher substrate "
        f"concentrations. Efficiency ratio Vmax/Km = {efficiency:.4g}."
    )

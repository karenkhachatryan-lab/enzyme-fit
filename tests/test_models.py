"""Unit tests with synthetic data of known ground-truth parameters."""

from pathlib import Path

import numpy as np
import pytest

from enzyme_fit.data import EnzymeKineticsData, load_kinetics_csv
from enzyme_fit.models import (
    fit_all,
    fit_model,
    haldane,
    michaelis_menten,
    select_best_model,
)

GT_VMAX = 100.0
GT_KM = 5.0

GT_H_VMAX = 120.0
GT_H_KM = 4.0
GT_H_KI = 50.0


def _synthetic(substrate: np.ndarray, velocity: np.ndarray) -> EnzymeKineticsData:
    return EnzymeKineticsData(substrate=substrate, velocity=velocity, velocity_std=None, source=Path("synthetic.csv"))


def test_michaelis_menten_recovers_ground_truth():
    s = np.array([0.5, 1, 2, 3, 5, 8, 12, 20, 30, 50])
    v = michaelis_menten(s, GT_VMAX, GT_KM)
    data = _synthetic(s, v)

    result = fit_model(data, "MichaelisMenten")

    assert result.r2 > 0.9999
    assert result.params["Vmax"] == pytest.approx(GT_VMAX, rel=1e-3)
    assert result.params["Km"] == pytest.approx(GT_KM, rel=1e-3)


def test_haldane_recovers_ground_truth():
    s = np.array([0.5, 1, 2, 4, 8, 15, 25, 40, 60, 90, 130])
    v = haldane(s, GT_H_VMAX, GT_H_KM, GT_H_KI)
    data = _synthetic(s, v)

    result = fit_model(data, "Haldane")

    assert result.r2 > 0.9999
    assert result.params["Vmax"] == pytest.approx(GT_H_VMAX, rel=1e-2)
    assert result.params["Km"] == pytest.approx(GT_H_KM, rel=1e-2)
    assert result.params["Ki"] == pytest.approx(GT_H_KI, rel=1e-2)


def test_aic_selects_haldane_when_inhibition_present():
    s = np.array([0.5, 1, 2, 4, 8, 15, 25, 40, 60, 90, 130])
    v = haldane(s, GT_H_VMAX, GT_H_KM, GT_H_KI)
    data = _synthetic(s, v)

    results = fit_all(data, ("MichaelisMenten", "Haldane"))
    best = select_best_model(results)

    assert best.model_name == "Haldane"


def test_aic_selects_michaelis_menten_when_no_inhibition():
    s = np.array([0.5, 1, 2, 3, 5, 8, 12, 20, 30, 50])
    v = michaelis_menten(s, GT_VMAX, GT_KM)
    data = _synthetic(s, v)

    results = fit_all(data, ("MichaelisMenten", "Haldane"))
    best = select_best_model(results)

    assert best.model_name == "MichaelisMenten"


def test_load_kinetics_csv_rejects_missing_columns(tmp_path):
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("foo,bar\n1,2\n3,4\n5,6\n7,8\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required column"):
        load_kinetics_csv(bad_csv)


def test_load_kinetics_csv_rejects_too_few_points(tmp_path):
    small_csv = tmp_path / "small.csv"
    small_csv.write_text("substrate,velocity\n1,2\n2,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="At least 4"):
        load_kinetics_csv(small_csv)


def test_load_kinetics_csv_rejects_nonpositive_substrate(tmp_path):
    csv_path = tmp_path / "neg.csv"
    csv_path.write_text("substrate,velocity\n0,1\n1,2\n2,3\n3,4\n", encoding="utf-8")
    with pytest.raises(ValueError, match="strictly positive"):
        load_kinetics_csv(csv_path)

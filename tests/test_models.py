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


def test_load_kinetics_csv_rejects_nonfinite_and_bad_std(tmp_path):
    inf_s = tmp_path / "inf_s.csv"
    inf_s.write_text("substrate,velocity\ninf,1\n1,2\n2,3\n3,4\n", encoding="utf-8")
    with pytest.raises(ValueError, match="finite"):
        load_kinetics_csv(inf_s)

    inf_v = tmp_path / "inf_v.csv"
    inf_v.write_text("substrate,velocity\n1,inf\n2,2\n3,3\n4,4\n", encoding="utf-8")
    with pytest.raises(ValueError, match="finite"):
        load_kinetics_csv(inf_v)

    zero_std = tmp_path / "zero_std.csv"
    zero_std.write_text("substrate,velocity,velocity_std\n1,1,0.1\n2,2,0\n3,3,0.1\n4,4,0.1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="velocity_std"):
        load_kinetics_csv(zero_std)

    nan_std = tmp_path / "nan_std.csv"
    nan_std.write_text("substrate,velocity,velocity_std\n1,1,0.1\n2,2,nan\n3,3,0.1\n4,4,0.1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="velocity_std"):
        load_kinetics_csv(nan_std)


def test_fit_model_uses_velocity_std_weights():
    s = np.array([1.0, 2.0, 5.0, 10.0, 20.0, 50.0])
    v = michaelis_menten(s, GT_VMAX, GT_KM)
    v_noisy = v.copy()
    v_noisy[-1] += 40.0
    std = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 50.0])
    data = EnzymeKineticsData(substrate=s, velocity=v_noisy, velocity_std=std, source=Path("w.csv"))

    result = fit_model(data, "MichaelisMenten")

    assert result.params["Vmax"] == pytest.approx(GT_VMAX, rel=1e-2)
    assert result.params["Km"] == pytest.approx(GT_KM, rel=1e-2)


def test_fit_model_rejects_invalid_velocity_std():
    s = np.array([1.0, 2.0, 5.0, 10.0])
    v = michaelis_menten(s, GT_VMAX, GT_KM)
    bad = EnzymeKineticsData(
        substrate=s, velocity=v, velocity_std=np.array([0.1, -1.0, 0.1, 0.1]), source=Path("b.csv")
    )
    with pytest.raises(ValueError, match="velocity_std"):
        fit_model(bad, "MichaelisMenten")


def test_lineweaver_burk_excludes_zero_velocity_and_rejects_single_substrate():
    from enzyme_fit.models import lineweaver_burk_fit

    s = np.array([1.0, 2.0, 5.0, 10.0])
    v = np.array([0.0, 10.0, 20.0, 25.0])
    with pytest.warns(UserWarning, match="Excluding"):
        lb = lineweaver_burk_fit(_synthetic(s, v))
    assert np.isfinite(lb["Vmax"]) and np.isfinite(lb["Km"])

    s_dup = np.array([5.0, 5.0, 5.0, 5.0])
    v_dup = np.array([10.0, 11.0, 9.0, 10.5])
    with pytest.raises(ValueError, match="2 distinct"):
        lineweaver_burk_fit(_synthetic(s_dup, v_dup))

    s_zero = np.array([1.0, 2.0, 3.0, 4.0])
    v_zero = np.array([0.0, 0.0, 0.0, 10.0])
    with pytest.warns(UserWarning, match="Excluding"):
        with pytest.raises(ValueError, match="2 distinct"):
            lineweaver_burk_fit(_synthetic(s_zero, v_zero))


def test_classify_kinetics_rejects_nonfinite_ki_err():
    from enzyme_fit.models import FitResult, classify_kinetics

    data = _synthetic(np.array([1.0, 2.0, 5.0, 10.0]), np.array([5.0, 10.0, 15.0, 12.0]))
    best = FitResult(
        model_name="Haldane",
        params={"Vmax": 50.0, "Km": 5.0, "Ki": 50.0},
        param_errors={"Vmax": 1.0, "Km": 0.5, "Ki": float("nan")},
        r2=0.99,
        rmse=0.1,
        aic=-10.0,
        n_points=4,
    )
    msg = classify_kinetics(best, data)
    assert "poorly constrained" in msg


def test_zero_ssr_aic_and_parsimonious_tie_break():
    from enzyme_fit.models import FitResult, _compute_metrics

    y = np.array([5.0, 5.0, 5.0, 5.0])
    r2, rmse, aic = _compute_metrics(y, y, 2)
    assert np.isnan(r2)
    assert rmse == 0.0
    assert aic == float("-inf")

    haldane_res = FitResult("Haldane", {"Vmax": 5.0, "Km": 1.0, "Ki": 10.0}, {}, r2, rmse, aic, 4)
    mm_res = FitResult("MichaelisMenten", {"Vmax": 5.0, "Km": 1.0}, {}, r2, rmse, aic, 4)
    assert select_best_model([haldane_res, mm_res]).model_name == "MichaelisMenten"


def test_report_paths_preserve_dots(tmp_path):
    from enzyme_fit.report import export_json, save_report

    s = np.array([1.0, 2.0, 5.0, 10.0, 20.0])
    v = michaelis_menten(s, GT_VMAX, GT_KM)
    data = _synthetic(s, v)
    results = fit_all(data, ("MichaelisMenten", "Haldane"))
    best = select_best_model(results)

    stem = tmp_path / "run.v1.2"
    json_path = export_json(data, results, best, stem)
    assert json_path.name == "run.v1.2.json"
    assert json_path.exists()

    saved = save_report(data, results, best, stem, formats=("pdf", "png"))
    assert [p.name for p in saved] == ["run.v1.2.pdf", "run.v1.2.png"]
    assert all(p.exists() for p in saved)

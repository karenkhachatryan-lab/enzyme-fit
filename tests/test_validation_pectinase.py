"""Validation against a literature-referenced enzyme kinetics case (see
examples/README.md).

These points were computed from the Michaelis-Menten parameters reported for
pectinase from Aspergillus niger LFP-1 hydrolyzing citrus pectin, by Jalil &
Ibrahim (2021), Trop. Life Sci. Res. 32(1):1-22
(doi: 10.21315/tlsr2021.32.1.1): Km=3.89 mg/mL, Vmax=1701 U/mg.
"""

from pathlib import Path

import pytest

from enzyme_fit.data import load_kinetics_csv
from enzyme_fit.models import fit_model

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"

PUBLISHED_KM = 3.89
PUBLISHED_VMAX = 1701.0


def test_michaelis_menten_recovers_published_pectinase_parameters():
    data = load_kinetics_csv(EXAMPLES_DIR / "pectinase_jalil_ibrahim2021.csv")
    result = fit_model(data, "MichaelisMenten")

    assert result.r2 > 0.9999
    assert result.params["Km"] == pytest.approx(PUBLISHED_KM, abs=0.01)
    assert result.params["Vmax"] == pytest.approx(PUBLISHED_VMAX, abs=1.0)

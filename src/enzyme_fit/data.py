"""Loading and validation of enzyme kinetics (substrate concentration / initial
velocity) data."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("substrate", "velocity")
STD_COLUMN = "velocity_std"


@dataclass
class EnzymeKineticsData:
    """Experimental substrate concentration / initial velocity pairs."""

    substrate: np.ndarray
    velocity: np.ndarray
    velocity_std: np.ndarray | None
    source: Path

    def __post_init__(self) -> None:
        if self.substrate.shape != self.velocity.shape:
            raise ValueError("substrate and velocity arrays must have the same shape")
        if self.velocity_std is not None and self.velocity_std.shape != self.substrate.shape:
            raise ValueError("velocity_std must have the same shape as substrate")

    def __len__(self) -> int:
        return self.substrate.size


def load_kinetics_csv(path: str | Path) -> EnzymeKineticsData:
    """Load a CSV file with columns `substrate` (e.g. mM or mg/mL), `velocity`
    (initial reaction rate, any consistent unit), and optional `velocity_std`.

    Parameters
    ----------
    path : str | Path
        Path to a CSV file. `substrate` must be > 0; `velocity` must be >= 0.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSV is missing required column(s): {missing}. "
            f"Expected at least: {REQUIRED_COLUMNS}"
        )

    df = df.dropna(subset=list(REQUIRED_COLUMNS))
    if len(df) < 4:
        raise ValueError(
            f"At least 4 valid (substrate, velocity) data points are required "
            f"for fitting a 3-parameter model; got {len(df)}"
        )

    substrate = df["substrate"].to_numpy(dtype=float)
    velocity = df["velocity"].to_numpy(dtype=float)

    if not np.all(np.isfinite(substrate)) or np.any(substrate <= 0):
        raise ValueError("substrate values must be finite and strictly positive")
    if not np.all(np.isfinite(velocity)) or np.any(velocity < 0):
        raise ValueError("velocity values must be finite and non-negative")

    velocity_std = None
    if STD_COLUMN in df.columns:
        velocity_std = df[STD_COLUMN].to_numpy(dtype=float)
        if not np.all(np.isfinite(velocity_std)) or np.any(velocity_std <= 0):
            raise ValueError("velocity_std values must be finite and strictly positive")

    return EnzymeKineticsData(
        substrate=substrate,
        velocity=velocity,
        velocity_std=velocity_std,
        source=path,
    )

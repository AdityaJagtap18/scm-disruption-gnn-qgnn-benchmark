"""Real, read-only adapter for the Supply Chain SME workspace's "Control
Tower" regional risk view. Reads the real, already-computed
`data/processed/region_risk_calibration.csv` -- the exact file
`generator/topology.py` loads via `real_data.calibrator.load_region_risk_table()`
during real dataset generation, calibrated from real World Governance
Indicators + INFORM Risk Index country-level data (`real_data/calibrator.py`).
Nothing is recomputed or estimated here; this only reads the file.

No supplier-level or shipment-level real-time inference exists anywhere
in this platform (confirmed: no `predict_snapshot()`-equivalent function
exists in `src/scm_dataset`) -- this adapter intentionally does not
pretend otherwise.
"""

from __future__ import annotations

import os

import pandas as pd

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REGION_RISK_TABLE_PATH = os.path.join(REPO_ROOT, "data", "processed", "region_risk_calibration.csv")


class SmeAdapterError(ValueError):
    pass


def get_regional_risk_table() -> list[dict]:
    if not os.path.isfile(REGION_RISK_TABLE_PATH):
        raise SmeAdapterError(f"Region risk table not found on disk: {REGION_RISK_TABLE_PATH}")
    df = pd.read_csv(REGION_RISK_TABLE_PATH)
    return df.to_dict(orient="records")

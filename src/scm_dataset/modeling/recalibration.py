"""Post-hoc probability recalibration: temperature scaling and Platt
scaling (plan: prompts/phases/03_CALIBRATION_RECALIBRATION.md).

Builds on top of `calibration.py`'s MEASUREMENT functions (Brier, ECE,
reliability curve) -- that module's own docstring says a correction step
never existed in the first-run baseline. This module adds exactly that
correction, never retraining the underlying model: it only ever
post-processes already-produced probabilities. Every fitting function here
must be called with validation-split arrays only -- that is the caller's
responsibility (enforced by what the orchestrating script passes in, not
by this module itself), mirroring how `metrics.select_threshold` is
documented to work.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.calibration import _SigmoidCalibration

# Deliberately far smaller than a typical "safe-looking" epsilon like
# 1e-6: this project's trained classifiers legitimately produce
# probabilities as extreme as ~1e-39 on the severity/OOD test split (a
# genuinely overconfident-but-real model output, not a bug) -- clipping at
# 1e-6 collapsed many distinct extreme predictions onto the same clipped
# value, creating artificial ties that changed ROC-AUC after a supposedly
# rank-preserving transform (caught by this module's own invariance test
# on real data, not assumed safe from first principles).
_EPS = 1e-300


def _clip(p) -> np.ndarray:
    return np.clip(np.asarray(p, dtype=float), _EPS, 1 - _EPS)


def logit(p) -> np.ndarray:
    """log(p / (1-p)). Clipping `p` away from {0, 1} by `_EPS` is not
    enough on its own near p=1: float64 only resolves differences from 1.0
    down to about 2.22e-16, so `1 - p` still underflows to exactly 0.0 (and
    `log(inf)` to `inf`) for any `p` closer to 1 than that -- a real
    float64 precision floor, not something a smaller `_EPS` can fix. The
    output is additionally clipped to [-700, 700] (`exp(700)` is near
    float64's overflow boundary), which only ever affects that extreme
    tail and leaves every value seen in this project's real predictions
    (down to ~1e-39, giving a logit of about -88.5) untouched."""
    p = _clip(p)
    with np.errstate(divide="ignore"):
        z = np.log(p / (1 - p))
    return np.clip(z, -700.0, 700.0)


def sigmoid(z) -> np.ndarray:
    """1/(1+exp(-z)). A very negative z legitimately overflows `exp` to
    `inf`, saturating the result to exactly 0.0 -- the mathematically
    correct limit, not an error, so that specific overflow is suppressed
    rather than left to print a spurious warning on every such call."""
    z = np.asarray(z, dtype=float)
    with np.errstate(over="ignore"):
        return 1.0 / (1.0 + np.exp(-z))


def fit_temperature_scaling(val_probs, val_labels) -> float:
    """Single scalar T minimizing cross-entropy NLL of
    `sigmoid(logit(val_probs) / T)` against `val_labels`. T=1 is exactly a
    no-op (recovers the original probabilities); T>1 softens (less
    confident), T<1 sharpens. Bounded search in [0.05, 20] -- wide enough
    to cover any realistic miscalibration without letting a degenerate fit
    (e.g. all-identical validation probabilities) diverge."""
    z = logit(val_probs)
    y = np.asarray(val_labels, dtype=float)

    def nll(temperature: float) -> float:
        p = _clip(sigmoid(z / temperature))
        return -float(np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

    result = minimize_scalar(nll, bounds=(0.05, 20.0), method="bounded")
    return float(result.x)


def apply_temperature_scaling(probs, temperature: float) -> np.ndarray:
    return sigmoid(logit(probs) / temperature)


def fit_platt_scaling(val_probs, val_labels) -> tuple[float, float]:
    """Platt scaling (Platt 1999; Lin, Lin & Weng 2007's label-smoothed
    MLE): fits `sigmoid(a*z + b)` on `z = logit(val_probs)` against
    `val_labels`, reusing sklearn's own `_SigmoidCalibration` -- the exact
    class already backing `CalibratedClassifierCV(method="sigmoid")`,
    which this repo already depends on
    (`scripts/run_phase4_stage1_diagnostics.py`) -- rather than
    reimplementing the fit. Returns `(a, b)` such that
    `apply_platt_scaling(probs, a, b) == sigmoid(a*logit(probs) + b)`
    matches `model.predict(...)` exactly.

    sklearn's own `_SigmoidCalibration.predict` returns
    `sigmoid(-(a_*T + b_))` -- a sign convention inherited from Platt's
    original SVM decision-function formulation, confirmed by reading
    `sklearn.calibration._SigmoidCalibration.predict`'s source, not
    assumed. `a_`/`b_` are negated here so the `(a, b)` this function
    returns can be plugged directly into the `sigmoid(a*z + b)` form
    `apply_platt_scaling` and this module's docstrings use throughout,
    without every caller needing to know sklearn's internal sign flip."""
    z = logit(val_probs)
    y = np.asarray(val_labels, dtype=float)
    model = _SigmoidCalibration().fit(z, y)
    return float(-model.a_), float(-model.b_)


def apply_platt_scaling(probs, a: float, b: float) -> np.ndarray:
    return sigmoid(a * logit(probs) + b)

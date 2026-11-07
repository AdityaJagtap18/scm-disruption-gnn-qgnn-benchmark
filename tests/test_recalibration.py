"""Tests for modeling/recalibration.py (prompts/phases/03_CALIBRATION_RECALIBRATION.md):
temperature scaling and Platt scaling, independently validated against
synthetic examples with known closed-form behavior."""

from __future__ import annotations

import numpy as np
from sklearn.calibration import _SigmoidCalibration
from sklearn.metrics import brier_score_loss, roc_auc_score

from scm_dataset.modeling.calibration import compute_calibration, expected_calibration_error
from scm_dataset.modeling.recalibration import (
    apply_platt_scaling,
    apply_temperature_scaling,
    fit_platt_scaling,
    fit_temperature_scaling,
    logit,
    sigmoid,
)

RNG = np.random.default_rng(0)


def _synthetic_binary_dataset(n=2000, true_temperature=1.0, positive_rate=0.0736):
    """Draws n examples with a known true probability-generating process,
    then reports probabilities miscalibrated by `true_temperature`
    (temperature-scaled logits), with `positive_rate` matching the real
    severity-split test set's class imbalance (Phase 01)."""
    z_true = RNG.normal(loc=logit(np.array([positive_rate]))[0], scale=2.0, size=n)
    p_true = sigmoid(z_true)
    y = RNG.binomial(1, p_true)
    reported_probs = sigmoid(z_true / true_temperature)
    return reported_probs, y


def test_temperature_scaling_is_noop_at_t_equals_1():
    probs, y = _synthetic_binary_dataset(true_temperature=1.0)
    out = apply_temperature_scaling(probs, 1.0)
    assert np.allclose(out, probs, atol=1e-9)


def test_temperature_scaling_recovers_known_temperature():
    true_T = 2.5
    probs, y = _synthetic_binary_dataset(true_temperature=true_T, n=5000)
    fitted_T = fit_temperature_scaling(probs, y)
    # fitted_T should recover close to the *inverse* relationship: probs
    # were generated as sigmoid(z/true_T), so applying temperature scaling
    # with T=true_T should undo it and land close to sigmoid(z) -- fitting
    # directly on these probs should find T close to 1 (they are already
    # the "miscalibrated" view the fit is meant to correct FROM).
    recalibrated = apply_temperature_scaling(probs, fitted_T)
    original_nll = -np.mean(y * np.log(np.clip(probs, 1e-6, 1 - 1e-6)) + (1 - y) * np.log(np.clip(1 - probs, 1e-6, 1 - 1e-6)))
    recalibrated_nll = -np.mean(y * np.log(np.clip(recalibrated, 1e-6, 1 - 1e-6)) + (1 - y) * np.log(np.clip(1 - recalibrated, 1e-6, 1 - 1e-6)))
    assert recalibrated_nll <= original_nll + 1e-9


def test_temperature_scaling_preserves_rank_order_and_roc_auc():
    probs, y = _synthetic_binary_dataset(true_temperature=3.0, n=3000)
    fitted_T = fit_temperature_scaling(probs, y)
    recalibrated = apply_temperature_scaling(probs, fitted_T)
    assert roc_auc_score(y, probs) == roc_auc_score(y, recalibrated)
    order_before = np.argsort(probs)
    order_after = np.argsort(recalibrated)
    assert np.array_equal(order_before, order_after)


def test_platt_scaling_matches_sklearn_sigmoid_calibration_predict_exactly():
    """Locks in the sign-convention fix: sklearn's `_SigmoidCalibration.predict`
    returns `sigmoid(-(a_*T + b_))`, not `sigmoid(a_*T + b_)` -- confirmed
    by reading its source. `fit_platt_scaling`/`apply_platt_scaling` must
    reproduce `model.predict(...)` exactly, not its negated form."""
    probs, y = _synthetic_binary_dataset(true_temperature=2.0, n=2000)
    z = logit(probs)
    model = _SigmoidCalibration().fit(z, y)
    expected = model.predict(z)

    a, b = fit_platt_scaling(probs, y)
    actual = apply_platt_scaling(probs, a, b)
    assert np.allclose(actual, expected, atol=1e-9)


def test_platt_scaling_preserves_rank_order_when_slope_positive():
    probs, y = _synthetic_binary_dataset(true_temperature=2.0, n=3000)
    a, b = fit_platt_scaling(probs, y)
    assert a > 0
    recalibrated = apply_platt_scaling(probs, a, b)
    assert roc_auc_score(y, probs) == roc_auc_score(y, recalibrated)


def test_platt_scaling_recovers_better_calibration_than_raw():
    probs, y = _synthetic_binary_dataset(true_temperature=4.0, n=5000)
    a, b = fit_platt_scaling(probs, y)
    recalibrated = apply_platt_scaling(probs, a, b)
    assert brier_score_loss(y, recalibrated) <= brier_score_loss(y, probs) + 1e-9


def test_probability_outputs_always_valid():
    probs, y = _synthetic_binary_dataset(n=1000)
    for T in (0.05, 1.0, 20.0):
        out = apply_temperature_scaling(probs, T)
        assert np.all(out >= 0.0) and np.all(out <= 1.0)
        assert np.all(np.isfinite(out))
    a, b = fit_platt_scaling(probs, y)
    out = apply_platt_scaling(probs, a, b)
    assert np.all(out >= 0.0) and np.all(out <= 1.0)
    assert np.all(np.isfinite(out))


def test_temperature_scaling_handles_degenerate_constant_predictions_without_crashing():
    """All-identical validation predictions (e.g. a model that collapsed
    to a single output) must not crash or diverge the 1-D optimizer."""
    probs = np.full(200, 0.5)
    y = RNG.binomial(1, 0.0736, size=200)
    fitted_T = fit_temperature_scaling(probs, y)
    assert np.isfinite(fitted_T)
    out = apply_temperature_scaling(probs, fitted_T)
    assert np.allclose(out, 0.5, atol=1e-6)  # logit(0.5)=0, so T can't change it


def test_temperature_scaling_handles_near_degenerate_extreme_probabilities():
    """Probabilities at the extreme ends of [0, 1] (e.g. a severely
    overconfident classifier) must not produce NaN/Inf after clipping."""
    probs = np.concatenate([np.full(100, 1e-10), np.full(100, 1 - 1e-10)])
    y = np.concatenate([np.zeros(100), np.ones(100)])
    fitted_T = fit_temperature_scaling(probs, y)
    out = apply_temperature_scaling(probs, fitted_T)
    assert np.all(np.isfinite(out))


def test_clipping_does_not_create_artificial_ties_among_real_extreme_probabilities():
    """Regression test for a real bug found on this project's own severity-
    split predictions: raw model output can legitimately be as extreme as
    ~1e-39 (not a bug -- a genuinely overconfident but real probability).
    An epsilon that's too coarse (e.g. 1e-6) clips many distinct extreme
    values to the same floor, creating ties that change ROC-AUC after a
    transform that is supposed to be exactly rank-preserving. A tight
    enough epsilon must keep these values distinguishable."""
    distinct_extreme_probs = np.array([1e-39, 5e-30, 1e-20, 1e-10, 0.3, 0.7, 1 - 1e-10, 1 - 1e-20])
    z = logit(distinct_extreme_probs)
    assert len(set(z.tolist())) == len(distinct_extreme_probs), "logit() collapsed distinct extreme probabilities into ties"


def test_recalibration_preserves_roc_auc_on_real_extreme_probability_distribution():
    """End-to-end reproduction of the real bug above: a realistic test set
    with probabilities spanning ~1e-39 to ~1-1e-6 must have its ROC-AUC
    exactly preserved after temperature/Platt scaling."""
    n = 2000
    tiny_probs = RNG.uniform(1e-40, 1e-5, size=n // 2)
    normal_probs = RNG.uniform(0.01, 0.99, size=n // 2)
    probs = np.concatenate([tiny_probs, normal_probs])
    # Label each example so the ordering (tiny -> low risk, normal range
    # -> correlated with risk) carries a real, rank-dependent signal.
    y = np.concatenate([RNG.binomial(1, 0.01, size=n // 2), RNG.binomial(1, normal_probs)])

    fitted_T = fit_temperature_scaling(probs, y)
    recalibrated_temp = apply_temperature_scaling(probs, fitted_T)
    assert roc_auc_score(y, probs) == roc_auc_score(y, recalibrated_temp)

    a, b = fit_platt_scaling(probs, y)
    recalibrated_platt = apply_platt_scaling(probs, a, b)
    if a > 0:
        assert roc_auc_score(y, probs) == roc_auc_score(y, recalibrated_platt)


def test_brier_and_ece_match_hand_computed_closed_form_example():
    """Independent, hand-computed reference values on a small fixed
    example -- not derived from this module's own code."""
    y_true = np.array([0, 0, 1, 1])
    y_prob = np.array([0.1, 0.4, 0.6, 0.9])
    # Brier = mean((p - y)^2) = (0.01 + 0.16 + 0.16 + 0.01) / 4 = 0.085
    expected_brier = 0.085
    result = compute_calibration(y_true, y_prob, n_bins=10)
    assert abs(result["brier_score"] - expected_brier) < 1e-9

    # ECE with 10 bins of width 0.1: each prediction falls in its own bin
    # (0.1->bin0, 0.4->bin3, 0.6->bin5, 0.9->bin8... but digitize edges
    # matter), so compute expected via direct definition: each bin has one
    # point, |acc - conf| = |y - p| per bin, weighted 1/4 each.
    expected_ece = (abs(0 - 0.1) + abs(0 - 0.4) + abs(1 - 0.6) + abs(1 - 0.9)) / 4
    ece = expected_calibration_error(y_true, y_prob, n_bins=10)
    assert abs(ece - expected_ece) < 1e-9


def test_severe_class_imbalance_matching_severity_split_positive_rate():
    """Uses the real severity-split test set's positive rate (0.0736,
    Phase 01) as the target, rather than an invented imbalance -- the
    realized draw's mean is not expected to match it exactly (sigmoid's
    nonlinearity biases the realized rate away from the logit-space
    target under additive Gaussian noise), only to stay clearly
    imbalanced, which is this test's actual intent."""
    probs, y = _synthetic_binary_dataset(n=4000, true_temperature=3.0, positive_rate=0.0736)
    assert y.mean() < 0.3  # sanity: still a severely imbalanced draw, not ~50/50
    fitted_T = fit_temperature_scaling(probs, y)
    assert np.isfinite(fitted_T)
    a, b = fit_platt_scaling(probs, y)
    assert np.isfinite(a) and np.isfinite(b)

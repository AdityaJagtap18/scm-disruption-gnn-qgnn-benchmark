"""Tests for qgnn_research_validation/nonlinear_control.py (Stage 2 of
the QGNN Research Validation master prompt): parameter counts verified
programmatically (not hand-estimated), forward/backward correctness."""

from __future__ import annotations

import torch

from scm_dataset.modeling.qgnn_research_validation.nonlinear_control import (
    CANDIDATE_CONFIGS,
    NonlinearClassicalControl,
)


def test_candidate_configs_parameter_counts_match_hand_derivation():
    expected = {"nonlinear3_h1": 791, "nonlinear3_h2": 801, "nonlinear6_h2": 813}
    for name, cfg in CANDIDATE_CONFIGS.items():
        model = NonlinearClassicalControl(128, cfg["hidden_dim"], cfg["output_dim"])
        total = sum(p.numel() for p in model.parameters())
        assert total == expected[name], f"{name}: expected {expected[name]}, got {total}"


def test_candidate_configs_are_as_close_as_possible_to_their_targets():
    """Confirms no untried integer hidden_dim in a small neighborhood
    would have matched more closely -- i.e. these are genuinely the
    best achievable configurations, not merely plausible ones."""
    for name, cfg in CANDIDATE_CONFIGS.items():
        target = cfg["target_params"]
        chosen_gap = None
        best_gap = None
        for h in range(1, 6):
            model = NonlinearClassicalControl(128, h, cfg["output_dim"])
            total = sum(p.numel() for p in model.parameters())
            gap = abs(total - target)
            if h == cfg["hidden_dim"]:
                chosen_gap = gap
            if best_gap is None or gap < best_gap:
                best_gap = gap
        assert chosen_gap == best_gap, f"{name}: a closer hidden_dim exists in range(1,6) than the chosen one"


def test_nonlinear_control_forward_and_backward_run_on_cpu():
    for cfg in CANDIDATE_CONFIGS.values():
        model = NonlinearClassicalControl(128, cfg["hidden_dim"], cfg["output_dim"])
        x = torch.randn(4, 128)
        out = model(x)
        assert out.shape == (4,)
        assert torch.isfinite(out).all()
        out.sum().backward()
        assert model.reduce.weight.grad is not None  # unlike basis encoding, this control IS fully differentiable

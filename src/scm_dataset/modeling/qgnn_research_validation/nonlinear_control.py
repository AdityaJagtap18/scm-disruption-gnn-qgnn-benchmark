"""Stage 2 (QGNN Research Validation master prompt, Section 5.2):
parameter-matched nonlinear classical control. Tests whether amplitude/
angle encoding's advantage over `MatchedCapacityClassicalHead` (a plain
`Linear -> ReLU -> Linear`, Stage 1) survives once the classical control
is given a comparable NONLINEAR transformation with a comparable
trainable-parameter budget -- not just "any bottleneck," but
specifically "a nonlinear bottleneck with about as many parameters as
the quantum circuit it is being compared against."

Architecture (per the master prompt's own suggestion):

    Linear(128, 6) -> Linear(6, hidden_dim) -> GELU -> Linear(hidden_dim, output_dim) -> Linear(output_dim, 1)

`output_dim` matches the quantum arm being compared against (3 for
amplitude encoding's qubit count, 6 for angle encoding's), and
`hidden_dim` is chosen to make the TOTAL trainable parameter count as
close as technically possible to that same quantum arm's own total
(`quantum.heads.HybridQuantumHead`/`quantum_encoding.heads.
QuantumEncodingHead`'s `trainable_quantum_parameters` + the shared
`reduce`/`out` layers) -- exact matching is not always possible (integer
hidden-layer widths only), so this module exposes a small set of
candidate configurations rather than picking one silently; the Stage 2
report states each configuration's exact parameter count and signed
discrepancy from its target.

This is purely additive: does not modify `quantum/heads.py` or
`quantum_encoding/heads.py`, and does not change `MatchedCapacityClassicalHead`
(Stage 1's own, already-used control, kept exactly as-is for comparison)."""

from __future__ import annotations

import torch
import torch.nn as nn

N_REDUCED_FEATURES = 6  # same as quantum_encoding.encodings.N_REDUCED_FEATURES


class NonlinearClassicalControl(nn.Module):
    """`in_dim -> Linear(N_REDUCED_FEATURES) -> Linear(hidden_dim) -> GELU
    -> Linear(output_dim) -> Linear(1)` raw-logit head. `output_dim` and
    `hidden_dim` are the two knobs that determine this model's total
    trainable-parameter count (see module docstring)."""

    def __init__(self, in_dim: int, hidden_dim: int, output_dim: int):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.output_dim = output_dim
        self.reduce = nn.Linear(in_dim, N_REDUCED_FEATURES)
        self.nonlinear = nn.Sequential(
            nn.Linear(N_REDUCED_FEATURES, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, output_dim),
        )
        self.out = nn.Linear(output_dim, 1)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        z = self.reduce(h)
        transformed = self.nonlinear(z)
        return self.out(transformed).squeeze(-1)

    def parameter_count_summary(self) -> dict:
        return {
            "hidden_dim": self.hidden_dim,
            "output_dim": self.output_dim,
            "total_trainable_parameters": sum(p.numel() for p in self.parameters()),
            "reduce_parameters": sum(p.numel() for p in self.reduce.parameters()),
            "nonlinear_parameters": sum(p.numel() for p in self.nonlinear.parameters()),
            "out_parameters": sum(p.numel() for p in self.out.parameters()),
        }


# Candidate configurations and their verified (not estimated) parameter
# counts/targets -- computed once here so the training script and the
# report cite the exact same numbers, never independently recomputed and
# risking drift.
CANDIDATE_CONFIGS = {
    "nonlinear3_h1": {"hidden_dim": 1, "output_dim": 3, "compares_to": "amplitude_quantum", "target_params": 796},
    "nonlinear3_h2": {"hidden_dim": 2, "output_dim": 3, "compares_to": "amplitude_quantum", "target_params": 796},
    "nonlinear6_h2": {"hidden_dim": 2, "output_dim": 6, "compares_to": "angle_quantum", "target_params": 817},
}

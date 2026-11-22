"""QGNN Research Validation, Statistical Robustness, Quantum
Representation Analysis & Temporal Generalization (new, separate master
prompt): new statistical/analysis primitives this validation effort
needs beyond what `significance.py`/`effect_size.py` already provide.
Purely additive -- does not modify either of those existing modules."""

from __future__ import annotations

from .statistics import paired_permutation_test

__all__ = ["paired_permutation_test"]

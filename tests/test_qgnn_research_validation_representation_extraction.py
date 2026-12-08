"""Tests for qgnn_research_validation/representation_extraction.py
(Stage 3): confirms extraction exactly reproduces each head's own
forward pass (not merely a plausible-looking approximation)."""

from __future__ import annotations

import math

import torch

from scm_dataset.modeling.qgnn_research_validation.representation_extraction import extract_representations
from scm_dataset.modeling.quantum.heads import HybridQuantumHead
from scm_dataset.modeling.quantum_encoding.heads import QuantumEncodingHead


class _FakeV4Prepared:
    """Minimal stand-in for `V2PreparedData` -- only what `_flatten`
    actually reads (`.examples`, `.reduced`)."""

    def __init__(self, n: int, in_dim: int):
        import pandas as pd

        self.examples = pd.DataFrame({
            "supplier_id": [f"s{i}" for i in range(n)], "time": list(range(n)),
            "target": [float(i % 2) for i in range(n)], "split": ["test"] * n,
        })
        reduced_cols = {f"reduced_{j}": torch.randn(n).numpy() for j in range(in_dim)}
        self.reduced = pd.DataFrame(reduced_cols, index=pd.MultiIndex.from_arrays(
            [self.examples["supplier_id"], self.examples["time"]], names=["supplier_id", "time"]))


def test_extraction_matches_angle_head_forward_exactly():
    torch.manual_seed(0)
    model = HybridQuantumHead(in_dim=16, n_qubits=6, n_layers=2, ansatz="strongly_entangling")
    data = _FakeV4Prepared(n=10, in_dim=16)
    rep = extract_representations(model, data, "test")

    x = torch.tensor(data.reduced.values, dtype=torch.float32)
    model.eval()
    with torch.no_grad():
        expected_logit = model(x).numpy()
    import numpy as np
    assert np.allclose(1 / (1 + np.exp(-expected_logit)), rep["prediction_probability"], atol=1e-6)


def test_extraction_matches_amplitude_head_forward_exactly():
    torch.manual_seed(0)
    model = QuantumEncodingHead(in_dim=16, encoding_type="amplitude")
    data = _FakeV4Prepared(n=10, in_dim=16)
    rep = extract_representations(model, data, "test")

    x = torch.tensor(data.reduced.values, dtype=torch.float32)
    model.eval()
    with torch.no_grad():
        expected_logit = model(x).numpy()
    import numpy as np
    assert np.allclose(1 / (1 + np.exp(-expected_logit)), rep["prediction_probability"], atol=1e-6)


def test_extraction_returns_correctly_shaped_arrays():
    torch.manual_seed(0)
    model = QuantumEncodingHead(in_dim=16, encoding_type="amplitude")
    data = _FakeV4Prepared(n=10, in_dim=16)
    rep = extract_representations(model, data, "test")
    assert rep["reduced_embedding"].shape == (10, 6)
    assert rep["quantum_expectation_values"].shape == (10, 3)  # amplitude encoding's qubit count
    assert rep["encoded_quantum_input"].shape[0] == 10
    assert len(rep["supplier_id"]) == 10

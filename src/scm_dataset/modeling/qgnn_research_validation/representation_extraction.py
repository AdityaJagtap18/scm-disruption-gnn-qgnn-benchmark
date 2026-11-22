"""Stage 3 (QGNN Research Validation master prompt, Section 6):
extracts intermediate representations (reduced embedding, encoded
quantum input, quantum expectation values, final prediction) from an
ALREADY-TRAINED head (Stage 1/2's own saved `model.pt` checkpoints --
no new training happens here). Reads each head's own PUBLIC submodules
(`.reduce`, `.quantum`, `.out`, and `.encode` where it exists) to
replicate its forward pass step by step -- does not modify
`quantum.heads.HybridQuantumHead` or `quantum_encoding.heads.
QuantumEncodingHead` in any way.

Measurement mode, stated explicitly per the master prompt's instruction
not to mix modes: every quantum expectation value extracted here is the
EXACT, deterministic statevector expectation (`qml.expval(qml.PauliZ
(...))` on PennyLane's `default.qubit`, the same analytic backprop path
used throughout this project, confirmed by Phases 13-15 of the main
roadmap) -- never a finite-shot sampled estimate. No shot-based
simulation is used anywhere in this project, so there is no mixing to
guard against in practice, but this is stated explicitly rather than
left implicit."""

from __future__ import annotations

import math

import numpy as np
import torch

from ..qgnn_v2 import V2PreparedData, _flatten


def extract_representations(model, v4prepared: V2PreparedData, split: str) -> dict:
    """Returns a dict of numpy arrays, all aligned to the same row
    order: `supplier_id`, `time`, `label`, `reduced_embedding` (shape
    [n, 6]), `encoded_quantum_input` (shape [n, n_qubits] -- the ANGLES
    for angle/basis encoding, the NORMALIZED amplitude vector for
    amplitude encoding), `quantum_expectation_values` (shape [n,
    n_qubits], PauliZ expectations), `prediction_logit`, `prediction_
    probability`."""
    x, y, joined = _flatten(v4prepared, split)

    model.eval()
    with torch.no_grad():
        reduced = model.reduce(x)
        if hasattr(model, "encode"):
            # quantum_encoding.heads.QuantumEncodingHead (amplitude/basis)
            encoded = model.encode(x)
        else:
            # quantum.heads.HybridQuantumHead (angle) -- same `pi*tanh`
            # mapping its own forward() applies, read here without
            # modifying that class.
            encoded = math.pi * torch.tanh(reduced)
        q_out = model.quantum(encoded).to(torch.float32)
        logit = model.out(q_out).squeeze(-1)
        probability = torch.sigmoid(logit)

    return {
        "supplier_id": joined["supplier_id"].values,
        "time": joined["time"].values,
        "label": y.numpy(),
        "reduced_embedding": reduced.numpy(),
        "encoded_quantum_input": encoded.numpy(),
        "quantum_expectation_values": q_out.numpy(),
        "prediction_logit": logit.numpy(),
        "prediction_probability": probability.numpy(),
    }

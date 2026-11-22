"""Quantum data-encoding strategies (FDE prompt "Quantum Encoding,
Circuit Costing & Transpilation", Phase 1): amplitude encoding and basis
encoding, as NEW, separately-identifiable alternatives to this project's
existing angle encoding (`quantum.circuit.build_quantum_layer`'s
`qml.AngleEmbedding`, reused unmodified -- never silently replaced, per
the prompt's own instruction).

This module is purely additive and lives in its own package
(`quantum_encoding/`), isolated from the existing `quantum/` package
(`circuit.py`, `heads.py`, `model.py`) -- nothing here is imported by, or
changes the behavior of, any existing QGNN-v4/v3/v2 pipeline.

Both new encodings reuse this project's EXISTING feature-reduction step
unchanged: the frozen GraphSAGE embedding is still reduced to a small,
fixed-width vector by a trainable `Linear(in_dim, N_REDUCED_FEATURES)`
inside the head (see `heads.py`), exactly as `quantum.heads.HybridQuantumHead`
already does for angle encoding -- these two functions only decide what
quantum circuit that reduced vector feeds into, not how it got reduced.
"""

from __future__ import annotations

import math

import numpy as np
import pennylane as qml
import torch

# The existing qgnn_v4 pipeline reduces to 6 features before angle
# encoding (`configs/qgnn_v4.yaml`'s `n_qubits: 6`) -- kept IDENTICAL here
# for amplitude/basis encoding too, per the approved plan's "preserve the
# existing feature reduction pipeline" requirement. Only the circuit each
# encoding feeds into differs.
N_REDUCED_FEATURES = 6

# ceil(log2(N_REDUCED_FEATURES)) -- amplitude encoding needs this many
# qubits to hold 2**n_qubits >= N_REDUCED_FEATURES amplitude slots
# (padding the remainder with 0, see `amplitude_encoding_qubits` below).
AMPLITUDE_ENCODING_N_QUBITS = math.ceil(math.log2(N_REDUCED_FEATURES))

# Basis encoding uses one qubit per reduced feature (no further
# reduction) -- same qubit count as the existing angle encoding, so the
# ONLY structural difference between angle and basis encoding, at the
# circuit level, is the state-preparation step itself.
BASIS_ENCODING_N_QUBITS = N_REDUCED_FEATURES

ZERO_VECTOR_EPSILON = 1e-12


def amplitude_encoding_qubits(n_features: int = N_REDUCED_FEATURES) -> int:
    """`number_of_qubits = ceil(log2(n))`, per the prompt's own formula.
    Documented as its own function (rather than inlined) since it is
    referenced by costing/transpilation code that must agree with this
    module on qubit count without recomputing the formula differently."""
    if n_features < 1:
        raise ValueError(f"n_features must be >= 1, got {n_features}")
    return max(1, math.ceil(math.log2(n_features)))


def l2_normalize_for_amplitude_encoding(x: torch.Tensor) -> torch.Tensor:
    """Validates and L2-normalizes a batch of real-valued feature
    vectors for amplitude encoding (`x_normalized = x / ||x||`).

    Documented handling of the three failure modes the prompt explicitly
    calls out:
    - **Zero vectors**: `||x|| == 0` makes `x / ||x||` undefined (0/0).
      Rather than letting this propagate as NaN into the circuit, any row
      whose norm falls below `ZERO_VECTOR_EPSILON` is instead mapped to
      the uniform-amplitude vector `[1/sqrt(n), ..., 1/sqrt(n)]` -- a
      well-defined, valid quantum state (unit norm) that encodes "no
      information" rather than crashing or silently producing NaN
      gradients. This IS a real, documented information-loss choice (a
      true zero embedding is indistinguishable from any other near-zero
      embedding under this rule), not a hidden workaround.
    - **Negative-valued features**: handled naturally -- L2 normalization
      and `qml.AmplitudeEmbedding` both support signed real amplitudes;
      no special-casing is needed or applied.
    - **Numerical precision**: normalization is computed in float64
      (`x.double()`) regardless of the input tensor's dtype, then cast
      back to the input's original dtype, to avoid float32 rounding
      error accumulating in the norm computation for larger feature
      counts (immaterial at `N_REDUCED_FEATURES=6`, but kept general
      since this function is also used by the costing module at other
      feature counts)."""
    original_dtype = x.dtype
    x64 = x.double()
    norms = x64.norm(p=2, dim=-1, keepdim=True)
    n_features = x.shape[-1]
    uniform = torch.full_like(x64, 1.0 / math.sqrt(n_features))
    zero_mask = (norms < ZERO_VECTOR_EPSILON).expand_as(x64)
    safe_norms = norms.clamp_min(ZERO_VECTOR_EPSILON)
    normalized = torch.where(zero_mask, uniform, x64 / safe_norms)
    return normalized.to(original_dtype)


def validate_amplitude_state(amplitudes: np.ndarray, atol: float = 1e-6) -> dict:
    """Verifies `amplitudes` is a valid quantum-state amplitude vector:
    real-valued (this encoding never produces complex amplitudes),
    unit L2 norm, and length a power of two. Returns a dict of booleans
    plus the measured norm, rather than raising, so callers (including
    unit tests) can inspect exactly which check failed."""
    amplitudes = np.asarray(amplitudes)
    n = len(amplitudes)
    norm = float(np.linalg.norm(amplitudes))
    is_power_of_two = n > 0 and (n & (n - 1)) == 0
    return {
        "length": n,
        "is_power_of_two_length": is_power_of_two,
        "norm": norm,
        "unit_norm": abs(norm - 1.0) < atol,
        "is_real": np.isrealobj(amplitudes),
    }


def amplitude_embedding(features: torch.Tensor, wires: list[int]) -> None:
    """Applies `qml.AmplitudeEmbedding` to an ALREADY-NORMALIZED feature
    batch (callers must call `l2_normalize_for_amplitude_encoding` first
    -- this function does not re-normalize, so the normalization step
    stays independently testable). Padding to `2**len(wires)` amplitudes
    (when `features.shape[-1] < 2**len(wires)`) is delegated to PennyLane's
    own, already-tested `pad_with=0.0` mechanism -- not reimplemented
    here, consistent with reusing existing, validated building blocks
    wherever one already exists for exactly this purpose."""
    qml.AmplitudeEmbedding(features, wires=wires, pad_with=0.0, normalize=False)


def quantize_to_bits_for_basis_encoding(x: torch.Tensor) -> torch.Tensor:
    """Basis-encoding quantization scheme, documented explicitly per the
    prompt's requirement ("clearly document the binary conversion,
    quantization and information loss"): a SIGN THRESHOLD, one bit per
    reduced feature -- `bit_i = 1 if x_i > 0 else 0`. This is a genuinely
    lossy, 1-bit-per-dimension quantization: any two reduced embeddings
    that agree in sign on all `N_REDUCED_FEATURES` dimensions map to the
    IDENTICAL basis state regardless of how different their magnitudes
    are -- basis encoding is a discrete, information-destroying encoding
    by construction, not an approximation of amplitude or angle encoding.
    No other quantization scheme (binning, learned thresholds, etc.) is
    implemented; this is the one documented choice this module makes.

    **Consequence confirmed directly, not merely theoretical**: `x > 0`
    has zero gradient almost everywhere (a hard threshold), so
    backpropagating through a basis-encoding head's loss produces
    `None`/zero gradient for whatever produced `x` -- in `heads.
    QuantumEncodingHead`, this means the `reduce` (`Linear(in_dim,
    N_REDUCED_FEATURES)`) bottleneck NEVER TRAINS for basis encoding: it
    stays at its random initial weights throughout training, and only
    the quantum circuit's own variational parameters and the final
    `Linear(n_qubits, 1)` output layer receive gradient and learn.
    Confirmed empirically (`head.reduce.weight.grad is None` after
    `.backward()`) before this was documented here -- see
    `tests/test_quantum_encoding_basis.py`. This is reported as an
    inherent, structural property of hard-threshold basis encoding in
    this setup, not fixed with a gradient-approximation trick (e.g. a
    straight-through estimator) -- introducing one would be an
    undocumented architecture change beyond this phase's approved
    scope, and the prompt's own Phase 1 only asks this quantization
    scheme's information loss to be documented, not corrected."""
    return (x > 0).to(torch.int64)


def basis_embedding(bits: torch.Tensor, wires: list[int]) -> None:
    """Prepares the computational basis state encoded by `bits` (0/1 per
    wire) -- measurement-equivalent to `qml.BasisEmbedding`, but
    implemented as `RX(pi * bit)` per wire instead of calling
    `qml.BasisEmbedding` directly.

    **Why not `qml.BasisEmbedding` itself**: confirmed directly (not
    assumed) that it does not support PennyLane's batched/broadcasted
    execution -- a 2D (batch, n_qubits) input raises `ValueError: State
    must be one-dimensional`. Looping over the batch one sample at a
    time inside the `TorchLayer` would reproduce exactly the no-native-
    batching performance problem Phase 13 already found and rejected for
    `lightning.gpu`/`lightning.qubit` (whose per-sample-loop fallback
    made them 1.6x-340x slower than `default.qubit`'s native
    broadcasting at this project's circuit scale) -- so this module
    avoids it entirely rather than reintroducing the same bottleneck
    under a different name.

    **Why `RX(pi * bit)` is equivalent, not an approximation**: for
    `bit in {0, 1}`, `RX(pi*bit)|0> = |0>` (bit=0) or `-i|1>` (bit=1) --
    the global phase `-i` has no effect on any `PauliZ` (or other
    Hermitian-observable) expectation value this project's heads measure,
    so the two preparations are measurement-equivalent. Verified directly
    against `qml.BasisEmbedding` on random bitstrings (max output
    difference 0.0, exact agreement, not merely "close") before adopting
    this as the module's implementation -- see
    `tests/test_quantum_encoding_basis.py`. Like `qml.BasisEmbedding`,
    this has no trainable parameters of its own (the angles are `pi *
    bit`, a fixed function of the already-quantized input, not a learned
    weight); only the variational ansatz that follows is trained."""
    for wire, bit in zip(wires, bits.unbind(dim=-1)):
        qml.RX(math.pi * bit, wires=wire)

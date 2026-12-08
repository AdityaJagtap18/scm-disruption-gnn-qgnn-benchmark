# Quantum Encoding, Circuit Costing & Transpilation -- Test Report

## New unit tests (51 total, all passing)

**`tests/test_quantum_encoding_amplitude.py`** (8 tests): qubit-count
formula (`ceil(log2(n))`, including edge cases n=1, exact powers of
two), L2 normalization (ordinary vectors reach exact unit norm,
sign-preserving for negative features, batched rows normalized
independently), zero-vector safety (finite output, uniform-amplitude
fallback, no NaN), and `validate_amplitude_state`'s flagging of
valid/invalid states (power-of-two length, unit norm, realness).

**`tests/test_quantum_encoding_basis.py`** (5 tests): sign-threshold
quantization is deterministic and matches hand-computed expected bits;
the `RX(pi*bit)`-based `basis_embedding` matches `qml.BasisEmbedding`
**exactly** (not approximately) on every 3-bit pattern tested; confirms
`basis_embedding` supports batched execution while `qml.BasisEmbedding`
itself does not (a test that will fail loudly, not silently, if a future
PennyLane version changes this).

**`tests/test_quantum_encoding_circuit_and_heads.py`** (9 tests):
qubit counts per encoding; invalid encoding/ansatz names raise;
forward+backward runs without error on CPU for every encoding; angle
encoding's new path produces IDENTICAL output to the existing,
unmodified `HybridQuantumHead` when given the same weights (not just
"similar" -- `torch.allclose` at `atol=1e-6`); resource-summary fields
present; and an executable confirmation that basis encoding's `reduce`
layer gets no gradient while the quantum circuit and output layer do.

**`tests/test_quantum_encoding_costing_and_transpilation.py`** (25
tests, most parametrized over the 3 encodings and/or 4 optimization
levels): measured/estimated keys both present and gate counts sum
correctly for every encoding; amplitude encoding's state-prep
decomposition is confirmed unavailable at the PennyLane level while
angle/basis's is available; variational depth is non-negative; Qiskit
circuits have the expected qubit count; transpilation runs at every
optimization level 0-3 and only ever uses gates from the declared basis
set; transpilation is deterministic given a fixed seed; the
encoding-only transpilation correctly decomposes amplitude encoding's
`state_preparation` op into real gates; the backend configuration is
explicitly documented as representative, not a real hardware target.

**`tests/test_quantum_encoding_execution_matrix.py`** (4 tests): reports
match actual `torch.cuda.is_available()`; Qiskit-Aer GPU is correctly
reported unavailable (not just assumed from backend construction
succeeding); the 2x2 matrix has exactly 4 cells with internally
consistent `enabled` flags; no cell is ever marked `enabled=True` when
its device isn't actually available.

## Full regression suite

```
cd /home/aditya/Desktop/MtechProjectWork && source .venv/bin/activate && python -m pytest tests/ -q
...
487 passed, 2 skipped, 9 warnings in 57.42s
```

436 pre-existing tests (Phase 15's close, extended roadmap) + 51 new =
487. 2 skipped: pre-existing, `cudaq`-dependent tests from Phases 14-15,
unrelated to this work (`cudaq` is not installed in this project's
environment, by design, same as `qiskit`/`qiskit-aer` are additive-only
here). 0 failures.

Re-run both before and after adding the GAT/GCN interface flags to
`scripts/run_quantum_encoding_experiment.py` (Phase 7 prep) -- confirmed
0 change in pass/fail count, and a smoke re-run of the existing
amplitude-encoding GraphSAGE path reproduced byte-identical PR-AUC
(0.9207398229475809, 2-epoch smoke config) before and after that change.
Re-run again after GAT/GCN were actually executed (Phase 7, second
approval) -- still 487 passed, 2 skipped, 0 failed; no new unit tests
were needed since Phase 7 reuses `QuantumEncodingHead` unmodified.

## Real-data / empirical validation checks (not pytest, but evidence
gathered per this project's "independently validated" standard)

1. **`qml.BasisEmbedding` batching limitation, confirmed directly**:
   raises `ValueError: State must be one-dimensional; got shape (4, 6)`
   on a batched input -- the specific finding that justified this
   module's `RX(pi*bit)` implementation instead.
2. **Basis encoding's zero-gradient reduce layer, confirmed directly**:
   `head.reduce.weight.grad is None` after `.backward()` for basis
   encoding, while the SAME check for angle/amplitude encoding shows a
   real gradient -- not inferred from the quantization function's
   mathematical form alone.
3. **Amplitude encoding's opaque state-prep at the PennyLane level,
   confirmed directly**: `qml.specs(level="device")` reports
   `{'AmplitudeEmbedding': 1, ...}` (not decomposed into elementary
   gates) for amplitude encoding, vs. fully decomposed `RY`/`RX` counts
   for angle/basis encoding.
4. **Qiskit fills that gap, confirmed directly**: transpiling the
   amplitude-encoding-only circuit decomposes `state_preparation` into
   22 elementary gates (7 two-qubit, 15 single-qubit) -- a real,
   measured number PennyLane's own backend could not produce.
5. **Qiskit-Aer GPU unavailability, confirmed by actual execution, not
   backend construction**: `AerSimulator(device="GPU")` constructs
   without error; `.run(...)` on it raises `RuntimeError: Simulation
   device "GPU" is not supported on this system`.
6. **Angle encoding reproduces the existing `HybridQuantumHead`
   exactly**: given identical weights, `torch.allclose(existing_out,
   new_out, atol=1e-6)` holds -- confirming the new, isolated module's
   angle-encoding path is not a silently-different reimplementation.
7. **GAT/GCN interface addition does not change GraphSAGE behavior**:
   re-running the amplitude-encoding smoke test after adding the
   `--encoder` flag (Phase 7 prep) reproduced byte-identical PR-AUC.
8. **A real bug caught mid-run, not after the fact**: GAT's amplitude
   run's multiseed summary initially overwrote GraphSAGE's own summary
   file (missing encoder tag in the filename) -- caught by the file's
   contents not matching GraphSAGE's known PR-AUC, fixed in the script,
   and the lost file regenerated byte-for-byte from still-intact
   per-seed data (verified identical, mean 0.852180032450504, to the
   pre-overwrite original).
9. **`lightning.gpu` device-matrix spot check, confirmed by actual
   execution**: angle/basis encoding did not complete training within
   300s on `lightning.gpu` (terminated, consistent with Phase 13's
   benchmark); amplitude encoding failed outright with `ValueError:
   state_vector has to be of norm 1.0, got norm(s) nan` -- a new,
   diagnosed (not merely observed) finding traced to ~1e-8 float32 norm
   deviations that `lightning.gpu`'s state-prep validator evidently
   does not tolerate as well as `default.qubit`'s.
10. **Classical-GNN-device=GPU confirmed infeasible by actual attempt**:
    moving `QuantumEncodingHead` to `cuda` while the shared, unmodified
    `qgnn_v2.train_v2_head` harness keeps its data on CPU raises
    `RuntimeError: Expected all tensors to be on the same device...`
    immediately -- confirmed directly, not assumed from the harness
    never having device-placement code.

## Tests failed

None.

## Files created this phase

See `docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md` Section 1
for the full file list. No existing file was modified except
`pyproject.toml` (new, additive `quantum_encoding` optional-dependency
group only).

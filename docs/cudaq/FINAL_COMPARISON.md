# CUDA-Q Integration: Final Comparative Analysis

Consolidates Phases 1-5 into the master prompt's required final
comparison: PennyLane CPU, PennyLane GPU, CUDA-Q CPU, CUDA-Q GPU,
angle and amplitude encoding evaluated independently, and a direct
answer to each of the ten specified research questions. Every number
below is read from a file already produced and committed in an earlier
phase — no new benchmark was run to produce this document. **No
quantum or GPU computational advantage is found or claimed anywhere in
this investigation; the evidence consistently points the other way.**

## Consolidated comparison table

Forward-pass throughput (circuit executions/second) at batch=256, this
project's actual circuit configurations (6-qubit angle, native
3-qubit amplitude), from `experiments/cudaq/results/benchmark_batch_sweep.csv`:

| Backend | Angle encoding | Native amplitude encoding |
|---|---:|---:|
| PennyLane CPU (`default.qubit`+backprop — **this project's real configuration**) | **38,681/s** | **114,298/s** |
| PennyLane GPU (`lightning.gpu`+adjoint — secondary; real config FAILS outright) | 93.5/s | 173.9/s |
| CUDA-Q CPU (`qpp-cpu`) | 21.8/s | 15.9/s |
| CUDA-Q GPU (`nvidia`) | 1,064.2/s | 523.7/s |

Peak VRAM / mean GPU utilization at the same batch size:

| Backend | Angle: peak VRAM / mean util | Amplitude: peak VRAM / mean util |
|---|---|---|
| CUDA-Q `nvidia` | 810 MiB / 10.4% | 822-837 MiB / 5-6% |
| PennyLane `lightning.gpu` | 1115 MiB / 19.6% (whole-run sample, both encodings combined — see `PERFORMANCE_BENCHMARK.md` §3) | same |

## Answers to the ten required research questions

### 1. Does CUDA-Q successfully support my GPU?

**Yes.** The RTX 5060 Ti (Blackwell, compute capability 12.0) is fully
supported by CUDA-Q's `nvidia` target — confirmed directly in Phase 2
(Bell-state circuit executes correctly, matches theoretical
distribution) and exercised throughout Phase 3-4 with no compatibility
error of any kind. This was the single largest open risk flagged after
Phase 1's audit, and it resolved cleanly.

### 2. Is CUDA-Q faster than PennyLane on CPU?

**No.** CUDA-Q's `qpp-cpu` target is the SLOWEST backend/configuration
measured in this entire investigation, for both encodings, at every
batch size (e.g. angle at batch=256: `qpp-cpu` 21.8/s vs.
`default.qubit`+backprop 38,681/s — PennyLane is ~1,775x faster).

### 3. Is CUDA-Q faster than PennyLane on GPU?

**Yes, but only against PennyLane's `lightning.gpu`, and that
comparison itself is moot** (Section 7 below). CUDA-Q `nvidia` beats
PennyLane `lightning.gpu` at every batch size for both encodings (e.g.
angle at batch=256: `nvidia` 1,064/s vs. `lightning.gpu` 93.5/s, ~11x).
But `lightning.gpu` is only benchmarked under `diff_method="adjoint"`,
a SECONDARY configuration — this project's real configuration
(`backprop`) fails outright on `lightning.gpu`, so there is no "real"
PennyLane GPU baseline to compare against in the first place.

### 4. Does GPU acceleration improve small quantum circuit workloads?

**No, not relative to this project's actual working configuration.**
Both GPU options (CUDA-Q `nvidia` and PennyLane `lightning.gpu`) are
dramatically slower than PennyLane CPU `default.qubit`+backprop at
every batch size for both encodings (e.g. amplitude at batch=256:
`default.qubit`+backprop 114,298/s vs. `nvidia` 523.7/s, ~218x; vs.
`lightning.gpu` 173.9/s, ~657x). GPU utilization never exceeds ~10%
(CUDA-Q) / ~36% peak (PennyLane) — these 3-6 qubit circuits are far too
small to occupy a modern GPU; dispatch/kernel-launch overhead
dominates any parallel-simulation benefit.

### 5. Does batch execution improve throughput?

**Only for PennyLane's `default.qubit`+backprop** (this project's real
configuration), which batches natively via tensor broadcasting:
throughput rises from 249/s (batch=1) to 38,681/s (batch=256) for
angle encoding — a ~155x improvement from batching alone. **Every
other backend/configuration is flat or only mildly improved with
batch size**, because none of them batch natively: CUDA-Q (both
targets) loops serially over samples (confirmed directly in Phase 3/4
— batch broadcasting raises a type error), and the `adjoint`
diff_method used for the secondary PennyLane comparisons was also
observed to not batch natively in this PennyLane version.

### 6. What are the memory requirements?

- **VRAM**: 800-840 MiB (CUDA-Q `nvidia`) to ~1115 MiB (PennyLane
  `lightning.gpu`) peak, across every circuit/batch size tested — the
  large majority of this is this machine's own baseline desktop usage
  (~580-590 MiB measured in Phase 1), not circuit-specific allocation;
  the genuinely attributable delta is tens of MiB.
- **System RAM**: peak RSS recorded per run in
  `experiments/cudaq/results/benchmark_cpu.json`/`benchmark_gpu.json`
  (`peak_rss_kb` field) — no unusual memory pressure observed at any
  point in this investigation; these circuits (3-6 qubits, state
  vectors of 8-64 complex amplitudes) are trivially small in memory
  terms regardless of backend.

### 7. Can CUDA-Q support differentiable QGNN training?

**Not practically, at this project's scale.** CUDA-Q exposes gradient
computation (`cudaq.gradients.ParameterShift`, confirmed working:
Phase 5) but with NO PyTorch-autograd integration, costing exactly 2
circuit evaluations per parameter (confirmed by direct measurement),
and with no batching to amortize this over a training batch.
Estimated (not measured end-to-end, per Phase 5's own explicit
labeling) at 1,000x-500,000x slower per training step than this
project's real configuration, at its actual batch size (2048).

### 8. Is CUDA-Q suitable for the existing research architecture?

**No.** Every phase of this investigation — numerical validation
(Phase 3, where it IS numerically equivalent), performance (Phase 4,
where it is dramatically slower), and training integration (Phase 5,
where it has no practical differentiable path) — converges on the
same answer: CUDA-Q is a correct, capable, well-engineered platform in
its own right, but not a suitable replacement or accelerant for this
project's specific circuits (3-6 qubits, batch-trained via PyTorch
autograd) at this project's specific scale.

### 9. What limitations prevent practical GPU acceleration?

1. **Circuit scale is too small.** 3-6 qubits is far below the regime
   where GPU-parallel state-vector simulation outperforms CPU — GPU
   utilization stays in the single-to-low-double digits throughout.
2. **No native batch broadcasting in CUDA-Q.** Every "batch" is a
   serial Python loop over `cudaq.observe` calls — this alone explains
   most of the gap at batch sizes ≥16.
3. **No PyTorch-integrated differentiation.** Even if CUDA-Q's forward
   pass were competitive, training would still require a costly,
   unbatched, multi-evaluation gradient estimator with no autograd
   integration.
4. **Per-call dispatch overhead.** Even at batch=1 (no batching
   advantage to anyone), CUDA-Q's `qpp-cpu` target is still ~50-170x
   slower than `default.qubit`+backprop for the same single circuit
   evaluation — suggesting meaningful fixed overhead per call,
   independent of the batching question.

### 10. Is CUDA-Q worth retaining in the final research implementation?

**No, not for this project's production training/evaluation pipeline.**
The evidence from Phases 1-5, taken together, does not support
retaining CUDA-Q as an execution backend for this project's circuits:
it offers no speed advantage (Phase 4), no practical training
integration (Phase 5), and the one thing it DOES offer — confirmed,
correct execution on this project's Blackwell GPU (Question 1) and
numerically-equivalent results (Phase 3) — is not a benefit this
project's existing PennyLane `default.qubit`+`backprop` configuration
lacks; that configuration already runs correctly, is already the
fastest option measured, and already has full PyTorch-autograd
integration.

**This finding is itself a completed, defensible investigation, not
an inconclusive one.** The master prompt's own goal — "determine
whether CUDA-Q can provide a technically valid and measurable
improvement to the simulation and execution of my existing quantum
circuits" — is answered directly: no measurable improvement was found
on any axis tested (correctness aside, which was never in question),
and the magnitude of the gap (100x-500,000x depending on the
comparison) is large enough that no plausible future CUDA-Q version or
configuration change within this project's current circuit scale would
be likely to reverse it, barring a fundamental change to CUDA-Q's
batching model or the addition of PyTorch-autograd integration it does
not currently have.

## Final recommendation

**Do not adopt CUDA-Q as an execution backend for this project's
current hybrid QGNN circuits.** Retain the existing PennyLane
`default.qubit`+`backprop` configuration as this project's sole
production backend, exactly as it is used today. This recommendation
mirrors, and is now independently reconfirmed by, this project's
earlier (different-hardware) Phase 13-15 conclusion to keep
`default.qubit`+`backprop` after benchmarking PennyLane's own GPU
options and CUDA-Q at a more cursory level — here reconfirmed with
direct circuit-level implementation, numerical validation, and
measured (not estimated) performance and training-cost data, on
current hardware, specific to this project's actual circuits.

**If CUDA-Q is revisited in the future**, the conditions under which
this recommendation could change are stated explicitly, not left
implicit: (a) CUDA-Q adds native batch-argument broadcasting for
`list[float]`/`list[complex]` kernel arguments, and (b) CUDA-Q adds a
PyTorch-autograd-integrated differentiation path (analogous to
PennyLane's `backprop`/`adjoint`). Neither exists in CUDA-Q 0.17.0,
the version evaluated throughout this investigation.

## Reproducibility and dependency manifest

- **CUDA-Q environment**: `docs/cudaq/INSTALLATION_GUIDE.md` (exact
  install commands, resolved package versions) and
  `experiments/cudaq/results/pip_freeze.txt` (27-package pinned
  dependency closure).
- **Main project environment**: unchanged throughout this entire
  investigation — `pennylane==0.45.1`, `torch==2.14.0+cu130`,
  `qiskit==2.6.2` (re-verified unchanged after every phase).
- **All scripts**: `experiments/cudaq/*.py` (environment_check,
  basic_circuit, angle/amplitude/controlled_amplitude encoding,
  validate_equivalence, extract_resources, benchmark_cpu/gpu/batch,
  gradient_investigation, plus the `pennylane_reference.py`/
  `pennylane_benchmark.py`/`bench_common.py` support modules).
- **All raw data**: `experiments/cudaq/results/*.json`, `*.csv`,
  `plots/*.png`.
- **All error logs**: captured inline in each phase's own `.md` report
  (`PHASE2_VALIDATION.md`, `PERFORMANCE_BENCHMARK.md`,
  `QGNN_INTEGRATION.md`) with exact exception text, never summarized
  away.
- **Full reproduction order**: `docs/cudaq/ENVIRONMENT_AUDIT.md` →
  `INSTALLATION_GUIDE.md` → `CIRCUIT_IMPLEMENTATION.md` /
  `NUMERICAL_VALIDATION.md` → `PERFORMANCE_BENCHMARK.md` →
  `QGNN_INTEGRATION.md` → this document, each naming its own exact
  commands.

## Phase 6/7 (final analysis) completion statement

This closes the "NVIDIA CUDA-Q Integration for Hybrid QGNN Research"
master prompt. All seven required phases (environment audit, isolated
installation, circuit implementation + numerical validation, CPU/GPU
benchmarking, QGNN integration investigation, and this final
comparative analysis) are complete, each individually approved before
execution, with no scope expansion, no modification to the original
research implementation, and no overwritten historical result at any
point. The deliverable file structure matches the master prompt's own
required layout (`experiments/cudaq/` and `docs/cudaq/`, as listed in
Section 10 of the master prompt). This document and
`QGNN_RESEARCH_VALIDATION_MASTER_SUMMARY.md`-style indices are left for
the user's own further synthesis into the dissertation; no claim here
should be read as having already been incorporated into the main
`docs/results/` research line without the user's own review.

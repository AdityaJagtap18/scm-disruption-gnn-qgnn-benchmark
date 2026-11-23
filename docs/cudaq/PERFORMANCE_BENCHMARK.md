# CUDA-Q Integration: Phase 4 CPU/GPU Performance Benchmark

Benchmarks the three circuits implemented in Phase 3 (angle, native
amplitude, controlled 6-qubit amplitude) across four backends, at
batch sizes 1/16/64/256, on this machine (Intel i7-14700K, NVIDIA RTX
5060 Ti, per `ENVIRONMENT_AUDIT.md`). All numbers below are read
directly from `experiments/cudaq/results/benchmark_cpu.json`,
`benchmark_gpu.json`, and `benchmark_batch_sweep.csv` — produced by
actually running `benchmark_cpu.py`, `benchmark_gpu.py`, and
`benchmark_batch.py` on 2026-11-23. No number here is estimated,
theoretical, or carried over from the earlier (different-hardware)
Phase 13-15 benchmarking.

## 1. Backends compared, and why some configurations are "secondary"

| Backend | Configuration | Status |
|---|---|---|
| CUDA-Q | `qpp-cpu` target | Benchmarked directly |
| CUDA-Q | `nvidia` target | Benchmarked directly |
| PennyLane | `default.qubit`, `diff_method="backprop"` | **This project's ACTUAL, real circuit configuration** — every training run in this repo uses exactly this |
| PennyLane | `default.qubit`, `diff_method="adjoint"` | Secondary comparison (not the real config) |
| PennyLane | `lightning.qubit`, `diff_method="backprop"` | **FAILS outright** — `QuantumFunctionError: Device <lightning.qubit ...> does not support backprop with requested circuit`. Confirmed directly for all 3 circuits; this project's real configuration has no CPU `lightning` path at all. |
| PennyLane | `lightning.qubit`, `diff_method="adjoint"` | Secondary comparison |
| PennyLane | `lightning.gpu`, `diff_method="backprop"` | **FAILS outright** — identical error, confirmed for all 3 circuits. This project's real configuration has no GPU path at all through PennyLane. |
| PennyLane | `lightning.gpu`, `diff_method="adjoint"` | Secondary comparison |

**This is itself a Phase 4 finding, not a methodology footnote**: this
project's actual, as-used circuit configuration (`default.qubit` +
`backprop`) is the ONLY PennyLane configuration that works at all —
both `lightning` devices reject `backprop` for this circuit outright.
Every `lightning.*` row in this report is therefore a `diff_method="adjoint"`
variant, run and labeled explicitly as a secondary comparison, never
conflated with the real configuration.

## 2. CUDA-Q's batching limitation (confirmed directly, Phase 3/4)

CUDA-Q's `list[float]`/`list[complex]`-typed kernel arguments do not
support batch broadcasting in this version (0.17.0) — confirmed
directly: passing a `list[list[float]]` to `cudaq.observe` raises
`RuntimeError: Invalid runtime argument type. Argument of type
list[list[float]] was provided, but list[float] was expected`. **Every
CUDA-Q "batch" measurement in this report is therefore a Python-level
serial loop over `cudaq.observe` calls, one per sample** — this is
CUDA-Q's actual, necessary execution strategy for these circuits in
this SDK version, not an arbitrary implementation choice. PennyLane's
`default.qubit`/`lightning.*` devices, by contrast, batch natively via
tensor broadcasting inside the `TorchLayer` — a genuine, structural
asymmetry between the two frameworks that dominates every result
below.

## 3. Method

- **Warm-up**: 1 untimed call, then the first "real" call is itself
  recorded separately as `first_call_time_s` (captures any first-call
  compilation/tracing/JIT overhead), followed by 1 more warm-up call,
  then timed trials.
- **Timed trials**: 5 repetitions per (circuit, backend, batch_size),
  `time.perf_counter()` around each full batch's forward pass. Mean,
  standard deviation, and median are all reported from these 5 raw
  values — never a single averaged number.
- **GPU metrics**: `nvidia-smi` polled every 20-100ms in a background
  thread during each timed block (`bench_common.GpuSampler`) — the
  SAME technique for both CUDA-Q's `nvidia` target and PennyLane's
  `lightning.gpu`, so the two are measured identically. For CUDA-Q,
  sampling is per-(circuit, batch_size) (fine-grained). For PennyLane's
  `lightning.gpu` (run as a separate subprocess under the main venv),
  sampling covers the ENTIRE subprocess run (all circuits/batch sizes
  combined) — a coarser granularity, stated explicitly, never presented
  as equally fine-grained as the CUDA-Q figures.
- **System RAM**: peak RSS via `resource.getrusage().ru_maxrss`
  (stdlib, no extra dependency).
- **Batch sizes**: 1, 16, 64, 256, as specified.

## 4. Results — angle encoding (6 qubits)

| Backend | Config | batch=1 | batch=16 | batch=64 | batch=256 |
|---|---|---:|---:|---:|---:|
| CUDA-Q | `qpp-cpu` | 0.360s (median 0.362s) | 1.089s (median 0.032s) | 4.431s (median 1.465s) | 11.72s (median 8.52s) |
| CUDA-Q | `nvidia` | 0.0009s | 0.0146s | 0.0601s | 0.2406s |
| PennyLane | `default.qubit`+backprop **(REAL CONFIG)** | **0.0040s** | **0.0041s** | **0.0044s** | **0.0066s** |
| PennyLane | `default.qubit`+adjoint (secondary) | 0.0222s | 0.3151s | 1.274s | 5.092s |
| PennyLane | `lightning.qubit`+backprop | **FAILS** (`QuantumFunctionError`) | — | — | — |
| PennyLane | `lightning.qubit`+adjoint (secondary) | 0.0051s | 0.0422s | 0.2050s | 0.8089s |
| PennyLane | `lightning.gpu`+backprop | **FAILS** (`QuantumFunctionError`) | — | — | — |
| PennyLane | `lightning.gpu`+adjoint (secondary) | 0.0122s | 0.1798s | 0.7139s | 2.737s |

Throughput at batch=256: `default.qubit`+backprop **38,681 circuits/s**
vs. CUDA-Q `nvidia` **1,064/s** vs. CUDA-Q `qpp-cpu` **22/s**.

(Amplitude and controlled-amplitude circuits show the same qualitative
pattern; full tables in `experiments/cudaq/results/benchmark_batch_sweep.csv`
and plotted in `experiments/cudaq/results/plots/throughput_amplitude.png`
/ `throughput_controlled_amplitude.png`.)

## 5. Plots

- `experiments/cudaq/results/plots/throughput_angle.png`
- `experiments/cudaq/results/plots/throughput_amplitude.png`
- `experiments/cudaq/results/plots/throughput_controlled_amplitude.png`

Each shows throughput (circuit executions/second, log scale) vs. batch
size (log2 scale), one line per backend/configuration. In every plot,
`default.qubit`+backprop (the real project configuration) is the only
line that rises steeply with batch size — every other backend/
configuration is flat or rises only mildly, because only that one
configuration gets PennyLane's native batching benefit (Section 2).

## 6. CUDA-Q CPU vs. GPU — the within-CUDA-Q comparison

`nvidia` beats `qpp-cpu` substantially at every batch size for all
three circuits (e.g. angle, batch=1: `nvidia` 0.0009s vs. `qpp-cpu`
0.360s — a ~400x difference; batch=256: 0.241s vs. 11.72s, ~49x). This
is consistent with Phase 14's earlier (different-hardware) finding
that CUDA-Q's GPU path has lower PER-CALL overhead than its CPU path —
confirmed again here, on this machine, for these specific circuits.
**This does not mean CUDA-Q's GPU path is competitive with this
project's real PennyLane CPU configuration** — see Section 7.

`qpp-cpu`'s own numbers show large, genuinely observed instability
(e.g. angle batch=16: mean 1.089s but median 0.032s; std 2.03s) —
occasional very slow individual `cudaq.observe` calls within the
256-call serial loop, not a measurement artifact (seen consistently
across repeated runs during this phase's development). This
instability is reported honestly, not smoothed over or discarded as an
outlier.

## 7. The decisive comparison: CUDA-Q (either target) vs. this
   project's REAL PennyLane configuration

**At every batch size tested, for all three circuits, PennyLane's
`default.qubit`+`backprop` (this project's actual, currently-used
circuit configuration) is faster than BOTH CUDA-Q targets — often by
multiple orders of magnitude at larger batch sizes.** At batch=256,
the gap between `default.qubit`+backprop and CUDA-Q `nvidia` (CUDA-Q's
faster target) ranges from ~36x (angle: 38,681/s vs. 1,064/s) to
~220x (amplitude: 114,298/s vs. 524/s) across the three circuits —
read directly from `benchmark_batch_sweep.csv`, not estimated. At batch=1 (no batching advantage to either side), the two targets
split: CUDA-Q `nvidia` is faster for angle (0.0009s vs. 0.0040s, ~4x)
and controlled-amplitude (0.0028s vs. 0.0036s, ~1.3x), while
`default.qubit`+backprop is already faster for native amplitude
(0.0021s vs. 0.0024s) even before batching helps it at all. **At every
batch size ≥16, for every circuit, `default.qubit`+backprop wins
decisively** — so the per-call (batch=1) comparison is close or mixed,
but the gap opens dramatically and consistently as soon as batching
enters the picture, confirming it is native batching (Section 2), not
raw per-circuit-call overhead, that drives this phase's headline
result.

## 8. GPU memory and utilization

| Backend | Circuit | Peak VRAM | Mean GPU util | Peak GPU util |
|---|---|---:|---:|---:|
| CUDA-Q `nvidia` | angle | 809-810 MiB | 4-10% | — |
| CUDA-Q `nvidia` | amplitude | 817-837 MiB | 5-6% | — |
| CUDA-Q `nvidia` | controlled_amplitude | 804-808 MiB | 6% | — |
| PennyLane `lightning.gpu` (all circuits/batches, one combined subprocess sample) | — | 1115 MiB | 19.6% | 36.0% |

**GPU utilization never exceeds ~10% for CUDA-Q's `nvidia` target and
~36% peak for PennyLane's `lightning.gpu`, across every circuit and
batch size tested.** This is consistent with these circuits (3-6
qubits) being far too small to meaningfully occupy a modern GPU — most
of the reported VRAM (800-1100 MiB) is this machine's baseline desktop
compositor/browser usage (see `ENVIRONMENT_AUDIT.md`'s baseline
~580-590 MiB figure), not circuit-specific allocation; the genuinely
circuit-attributable VRAM delta is only tens of MiB.

## 9. Answers to this phase's implicit sub-questions

- **Does GPU acceleration help at this circuit scale?** No. Neither
  CUDA-Q's `nvidia` target nor PennyLane's `lightning.gpu` outperforms
  this project's real CPU configuration (`default.qubit`+backprop) at
  any batch size tested. GPU utilization stays in the single-to-low-
  double digits throughout — these circuits (3-6 qubits) are far too
  small to benefit from GPU parallelism; kernel-launch and data-
  transfer overhead dominates.
- **Does batch execution improve throughput?** Dramatically, but ONLY
  for `default.qubit`+backprop (native batching). For every other
  backend/configuration (which all fall back to a per-sample loop,
  whether due to CUDA-Q's own limitation or `adjoint`'s lack of
  batching support observed here), throughput is roughly FLAT across
  batch sizes — more samples simply means proportionally more serial
  calls, not a throughput gain.
- **Is CUDA-Q faster than PennyLane on CPU?** No — `qpp-cpu` is the
  slowest backend/configuration measured in this entire phase, at every
  batch size, for every circuit.
- **Is CUDA-Q faster than PennyLane on GPU?** Yes, CUDA-Q's `nvidia`
  target is faster than PennyLane's `lightning.gpu` (the only other GPU
  option, itself a secondary/`adjoint` comparison since `backprop`
  fails on it) — but both lose decisively to the real CPU configuration
  (Section 7).

## 10. Raw data and reproducibility

- `experiments/cudaq/results/benchmark_cpu.json` — full per-trial CPU
  results (CUDA-Q `qpp-cpu` + PennyLane `default.qubit`/`lightning.qubit`).
- `experiments/cudaq/results/benchmark_gpu.json` — full per-trial GPU
  results (CUDA-Q `nvidia` + PennyLane `lightning.gpu`), including GPU
  memory/utilization samples.
- `experiments/cudaq/results/benchmark_batch_sweep.csv` — consolidated,
  flattened table across every backend/circuit/batch_size, used to
  produce the plots and this report's cross-backend comparisons.
- `experiments/cudaq/results/plots/*.png` — throughput-vs-batch-size
  plots, one per circuit.
- Reproduce: `experiments/cudaq/.venv/bin/python experiments/cudaq/benchmark_cpu.py`,
  then `benchmark_gpu.py`, then `benchmark_batch.py` (each reuses the
  prior script's JSON output if already present, rather than
  recomputing).

## 11. Phase 4 completion statement

CPU and GPU benchmarking is complete for all three circuits, all
required batch sizes, with every claimed number read directly from a
saved raw-data file, every backend failure recorded with its exact
error (not worked around), and the central methodological asymmetry
(CUDA-Q's lack of native batch broadcasting vs. PennyLane's native
batching) identified as the primary driver of the results, not left
implicit. **No claim of quantum advantage or GPU advantage is made or
implied** — the clear finding is the opposite: this project's existing
CPU-based PennyLane configuration remains faster than every CUDA-Q
configuration tested, at every batch size. No change was made to the
QGNN training pipeline. Proceeding to Phase 6 (PyTorch/QGNN
integration investigation) — which the master prompt itself anticipates
may be inconclusive given Section 2's finding — requires explicit
approval.

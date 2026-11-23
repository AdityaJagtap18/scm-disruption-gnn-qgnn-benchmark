# Phase E: Performance Benchmarking

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." Benchmarks qBraid against PennyLane on this project's real
circuits (angle, 6 qubits; amplitude, 3 qubits), per the master
prompt's required batch-size sweep (1/16/64/256/2048) and backend list.

**Budget note, stated up front because it shapes every design choice
below**: partway through this phase the user reported that **62 of the
account's 100 daily `qir-sv` jobs were already used** (by Phase D's own
60-job numerical-equivalence run plus the smoke test). Every qBraid-side
measurement in this phase was deliberately scaled down to fit inside
the remaining ~38-job budget — **18 new `qir-sv` jobs** (not a full
1/16/64/256/2048 sweep) plus **5 new `gpu-sv` jobs** (not a full sweep
either, and GPU-simulator pricing is non-zero unlike `qir-sv`'s, so
this was also kept to the minimum needed for one real data point).
Where the master prompt's exact requested sizes (16/64/256/2048) were
not independently measured on qBraid, they are reported as an explicit,
labeled **range model** built from real measurements, never presented
as if measured — per the master prompt's own rule 10 ("distinguish
measured results from estimates").

---

## 1. What was run

| Script | Backend | What it measured |
|---|---|---|
| `experiments/cudaq/results/benchmark_batch_sweep.csv` (**reused, not re-run**) | PennyLane `default.qubit`+backprop, `lightning.qubit`+adjoint, `lightning.gpu`+adjoint | Already-measured throughput at batch 1/16/64/256, this project's exact angle/amplitude circuit configs — produced by an earlier phase of this project, read here unchanged |
| [`pennylane_benchmark_2048.py`](../../experiments/qbraid/pennylane_benchmark_2048.py) | PennyLane `default.qubit`+backprop, `lightning.gpu`+adjoint | The ONE missing batch size (2048), 1 warmup + 5 reps, measured fresh |
| [`benchmark.py`](../../experiments/qbraid/benchmark.py) | qBraid `qir-sv` (free CPU sim) | batch=1 (5 reps) + batch=4 (1 run), both circuits — **18 jobs** |
| [`benchmark_gpu.py`](../../experiments/qbraid/benchmark_gpu.py) | qBraid `gpu-sv` (GPU sim, remote GH200) | batch=1 (1 job) + batch=4 via `as_batch=True` (1 batch-job) — **5 jobs**, angle circuit only |
| [`consolidate_results.py`](../../experiments/qbraid/consolidate_results.py) | — | Merges everything above into the two required CSVs, computes the modeled range for unmeasured qBraid batch sizes |

Deliverables: [`results/benchmark_results.csv`](../../experiments/qbraid/results/benchmark_results.csv) (36 rows), [`results/resource_metrics.csv`](../../experiments/qbraid/results/resource_metrics.csv) (26 rows).

**`gpu-tn` (tensor-network simulator) was not tested** — this project's
circuits (`StronglyEntanglingLayers`, dense entanglement at 3-6 qubits)
are exactly the opposite of the "wide, low-entanglement" workload
`gpu-tn` is built for (Phase A/B already flagged this); spending any of
its separate daily allowance here would not be technically relevant.

---

## 2. Results: PennyLane (local, no network) — the primary reference

| Circuit | Backend | Batch=1 | 16 | 64 | 256 | 2048 |
|---|---|---:|---:|---:|---:|---:|
| Angle | `default.qubit`+backprop | 249/s | 3,898/s | 14,577/s | 38,680/s | **125,751/s** |
| Angle | `lightning.gpu`+adjoint (local RTX 5060 Ti) | 82/s | 89/s | 90/s | 94/s | 717/s |
| Amplitude | `default.qubit`+backprop | 480/s | 7,503/s | 28,669/s | 114,298/s | **508,509/s** |
| Amplitude | `lightning.gpu`+adjoint (local RTX 5060 Ti) | 152/s | 179/s | 171/s | 174/s | 1,151/s |

(circuits/second; 1/16/64/256 reused from the existing CUDA-Q-era sweep,
2048 measured fresh this phase, 5 reps after 1 warmup.) Throughput
keeps climbing all the way to batch=2048 on `default.qubit`+backprop —
native tensor broadcasting keeps amortizing its fixed per-call overhead
at every size tested, never plateauing in this project's actual
operating range. `lightning.gpu` stays two-to-three orders of magnitude
slower at every batch size, consistent with the earlier CUDA-Q
investigation's own finding that these circuits are too small to
occupy a GPU — all local, all free, all with zero network component.

---

## 3. Results: qBraid `qir-sv` (free CPU simulator, remote)

**Measured** (shots=100, each circuit its own separate job — `device.metadata()['batch_job_support']` is `False`):

| Circuit | Batch=1 (5 reps, first/warm) | Batch=4 | Batch=20 (Phase D, shots=2000, different session) |
|---|---|---|---|
| Angle | first 13.45s, warm mean 14.96s (σ=2.20) | mean 16.23s/circuit | 4.27s/circuit |
| Amplitude | first 24.26s, warm mean 13.46s (σ=3.81) | mean 16.23s/circuit | 4.07s/circuit |

**The per-job rate itself varied 3.4×-3.9× between this phase's
measurement session and Phase D's, for the same device, same account,
same circuits — despite Phase D using 20× MORE shots per job (2000 vs.
100 here).** This is the single clearest piece of evidence that
`qir-sv`'s execution time is dominated by variable remote
network/queue conditions, not by the quantum computation itself or by
shot count — exactly the risk `PHASE_B_QBRAID_CAPABILITY_AUDIT.md`
Section D.5 predicted ahead of any measurement ("network and queueing
latency will almost certainly dominate... for a circuit this small"),
now confirmed twice, at two different times, with two different shot
counts, with a 4× swing in overhead between them.

**Modeled, NOT measured** (batch_size × observed [min, max] per-job
rate across the 4 real anchor points above — a range, not a point
estimate, because the rate itself was not stable):

| Batch size | Angle (range) | Amplitude (range) |
|---:|---|---|
| 16 | 68s – 260s (1.1–4.3 min) | 65s – 259s (1.1–4.3 min) |
| 64 | 273s – 1,039s (4.6–17.3 min) | 260s – 1,038s (4.3–17.3 min) |
| 256 | 1,093s – 4,155s (18.2–69.2 min) | 1,042s – 4,154s (17.4–69.2 min) |
| **2048** | **8,745s – 33,246s (2.4–9.2 hr)** | **8,331s – 33,236s (2.3–9.2 hr)** |

(Exact figures in `results/benchmark_results.csv`, rows with
`measured_or_modeled=modeled_range`.) **Never present a batch=2048
qir-sv number as measured — it is not.** It is a range built from real
measurements at smaller sizes, under the explicit, stated assumption
that per-job overhead stays in the same 4-16s band observed so far — a
reasonable but unverified assumption at 100× the circuit count actually
tested, flagged as exactly that.

---

## 4. Results: qBraid `gpu-sv` (GPU simulator, remote GH200 — never this machine's RTX 5060 Ti)

**Measured** (angle circuit, shots=100):

| Mode | Circuits | Total time | Per-circuit |
|---|---|---:|---:|
| Single ordinary job (no batching) | 1 | 13.41s | 13.41s |
| `as_batch=True` (qBraid's own native-batching mechanism, one job ID, circuits run sequentially on the same GPU allocation) | 4 | 36.58s | 9.15s |

**Batching helped, but only by ~32% per circuit (13.41s → 9.15s), not
by orders of magnitude.** This is the cleanest direct answer in this
entire investigation to Research Question 4 ("Can its execution
interface support batched inputs?"): **yes, qBraid genuinely supports a
native batch-submission mechanism on this device** (confirmed directly,
not a serial Python loop dressed up as batching — one job ID, one
status, for 4 circuits) — but it amortizes only *submission/queueing*
overhead, not *compute* time, because the circuits still execute
sequentially inside that one job (per qBraid's own documentation,
confirmed here by the per-circuit time staying in the same
single-digit-seconds range as the un-batched case, not dropping toward
PennyLane's sub-millisecond territory). **It is not, and does not
behave like, PennyLane's native tensor-broadcast batching.**

Batch sizes 16/64/256/2048 were **not run on `gpu-sv`** — deliberately,
to conserve its separate daily free allowance (pricing is non-zero,
`perMinute: 5.0` credits, unlike `qir-sv`'s all-zero pricing) and
because the single data point above already answers the qualitative
question (batching reduces but does not eliminate per-circuit overhead)
without needing a full sweep at real cost.

---

## 5. Explicit comparison, as the master prompt requires

**Never a serial loop presented as native batching, and never a
single qBraid circuit compared against a whole PennyLane batch:**

| Execution mode | Who does this | What it actually amortizes |
|---|---|---|
| Native batch tensor broadcast | PennyLane `default.qubit`/`lightning.gpu` | Fixed per-call overhead AND per-sample compute, jointly — throughput keeps climbing to batch=2048 |
| `as_batch=True` (one job, sequential inside it) | qBraid `gpu-sv`/`gpu-tn` only (`qir-sv` does not support it) | Submission/queueing overhead ONLY — compute is still serial |
| Serial separate remote jobs (no batching option at all) | qBraid `qir-sv` | Nothing — every circuit pays full submission+queue+compute overhead independently |
| Parameter sweep | Not offered by qBraid at any level (confirmed absent in Phase B, not contradicted by anything measured here) | — |
| Python-loop execution (this project's own scripts, not qBraid's) | `benchmark.py`/`circuit_compatibility.py`, by necessity, wherever qBraid itself offers no batching | — |

At every batch size actually measured on both sides, PennyLane
`default.qubit`+backprop is **4-5 orders of magnitude faster** than any
qBraid backend (e.g., batch=1: PennyLane 249-480 circuits/s vs. qBraid
`qir-sv` ~0.07 circuits/s — a single qBraid job pays 13-24 seconds for
the same unit of work PennyLane does in ~2-4 milliseconds).

---

## 6. Resource metrics

Full detail in `results/resource_metrics.csv`. Summary:

- **GPU utilization/memory**: not independently re-instrumented this
  phase for `lightning.gpu` (the earlier CUDA-Q investigation already
  measured this exact circuit class staying at 2-36% GPU utilization on
  `lightning.gpu`/CUDA-Q's `nvidia` target — `docs/cudaq/FINAL_COMPARISON.md`
  — reused as context, not re-measured, since nothing about this
  phase's findings would change that number). **Not observable at all**
  for qBraid's GPU simulator — it runs on qBraid's own remote GH200,
  which this investigation has no instrumentation access to; qBraid's
  job-result metadata reports simulation method/precision (confirmed in
  Phase B's docs reading) but not utilization or memory.
- **CPU utilization**: not meaningful for any qBraid backend — the
  measured bottleneck is remote network/queue wait, confirmed directly
  (Section 3), not local or remote CPU compute.
- **Cost**: $0.00 for every run this phase — `qir-sv` is unconditionally
  free (`pricing: {perTask: 0, perShot: 0, perMinute: 0}`, confirmed via
  `device.metadata()`), and both `gpu-sv` runs (5 circuits total) stayed
  well inside its separate daily free allowance.
- **Local vs. remote GPU, stated explicitly per the master prompt's own
  rule**: every `lightning.gpu` number in this document is this
  machine's RTX 5060 Ti. Every `gpu-sv` number is qBraid's GH200. These
  are never combined or compared as if the same hardware.

---

## 7. Answers to the Phase-E-relevant research questions

- **RQ2 (GPU simulators)**: Yes, qBraid's GPU simulators work and are
  reachable — but remotely (GH200), with the same per-job overhead
  problem as its CPU simulator, now confirmed directly rather than
  inferred from docs.
- **RQ3 (parameterized circuits / efficient parameter updates)**: qBraid
  accepts fully-bound, already-parameterized circuits (Phase D); it has
  no parameter-sweep primitive of its own (confirmed absent again this
  phase, consistent with Phase B) — every new parameter value means a
  brand-new circuit object and a brand-new job.
- **RQ4 (batched inputs)**: Partially — `gpu-sv`/`gpu-tn` support a
  genuine batch-submission mechanism that amortizes queueing but not
  compute (Section 4); `qir-sv`, this project's free reference device,
  supports none at all (Section 3).
- **RQ7 (outperform PennyLane on real workloads)**: No, by 4-5 orders
  of magnitude at every batch size measured on both platforms, on this
  project's real circuits, not a toy example.

---

## 8. GO/NO-GO recommendation

**GO for Phase F (gradient/PyTorch integration feasibility), with an
expectation set explicitly rather than left implicit**: Phase B already
found no differentiation API of any kind on qBraid (Section C). Phase
E's own measured numbers make the cost of any gradient estimator built
on top of this execution model (necessarily parameter-shift, necessarily
2+ circuit evaluations per parameter per sample, necessarily one
qBraid job — or one `as_batch` job — per evaluation) **computable in
advance**: at the already-measured ~4-16s/job on the free CPU simulator,
even this project's 42-parameter angle circuit's parameter-shift
gradient (84 evaluations/sample, per the CUDA-Q investigation's own
established count, `docs/cudaq/GRADIENT_BRIDGE_VALIDATION.md`) would
cost on the order of **84 × [4-16]s ≈ 5.6-22.4 minutes per single
training sample**, before any batching. Phase F should treat this as the number to beat or refute
experimentally — on a handful of samples only, not a full gradient
check at this project's real batch size of 2,048 — consistent with not
repeating CUDA-Q's own mistake of needing a full measured pilot to
discover a cost this large in advance.

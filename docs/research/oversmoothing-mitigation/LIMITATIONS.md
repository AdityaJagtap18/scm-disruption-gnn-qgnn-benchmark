# Limitations

- **Single seed (42).** No multi-seed evidence yet. The task's own
  methodology requires ≥5 seeds for an initial comparative study and up
  to 30 for a final controlled study — neither has been run. Everything
  in `EXPERIMENT_RESULTS.md` is a pilot result, explicitly not a validated
  conclusion.
- **Reduced training budget** (15 epochs / patience 5, vs. production's
  100 / 10) and **reduced hidden_dim** (32, vs. production's 128) — for
  turnaround time in this environment. 6 of 8 pilot configs used their
  full epoch budget without triggering early stopping, meaning the
  reported numbers likely understate each architecture's actual
  achievable performance at this depth, not just the gap between them.
- **Only GraphSAGE evaluated.** GAT and GCN residual variants are not
  implemented; Phase 2 found they already degrade more gradually, so
  there is less urgency, but the task asks for them as "useful controls"
  once GraphSAGE results are promising enough to justify the compute —
  this pilot's results argue that they now are.
- **Only Technique A (Residual) implemented.** PairNorm, GraphNorm/
  BatchNorm, Jumping Knowledge, and DropEdge are not yet started.
- **No statistical testing performed** (see `STATISTICAL_ANALYSIS.md`) —
  not possible with n=1 seed.
- **No checkpoint persistence in the pilot script** — the pilot computes
  diagnostics/metrics but does not save model checkpoints to disk (to
  keep the pilot fast and avoid committing 8× model files for what might
  be a throwaway single-seed run). Checkpoint saving (with full
  configuration/provenance metadata, per the task's requirements) should
  be added before the multi-seed study, not before.
- **Quantum-pipeline compatibility checked at the interface level only**
  (same `encode()` contract, same state_dict shape conventions) — not yet
  verified by actually running `graph_embedding_reduction.py`'s frozen-
  encoder extraction against a `hetero_graphsage_residual` checkpoint.
  That's a cheap, concrete next check before claiming full compatibility.
- **One dataset, one benchmark.** `scm_v1_black_swan_seed43` only; not yet
  cross-checked against `scm_v1_black_swan_seed44` or the other benchmark
  datasets on disk.
- **Possible training instability at L=4 for baseline** (the only
  early-stopping trigger, and its worst result) is noted but not
  explained — could be a real architectural effect or single-seed noise.

# Phase 3 Conclusions (so far)

## Completed

- Baseline reproduction at L=2/3/4/6 against the real benchmark (Phase 3A).
- Technique A (inter-layer Residual connections) implemented as a new,
  additive GraphSAGE variant, fully backward-compatible with the original
  architecture and its checkpoints (Phase 3B, partial).
- A single-seed pilot comparing baseline vs. residual at all 4 depths,
  covering representation metrics, predictive metrics, and training
  stability.
- A real bug in the Phase 2 diagnostics module, found by this pilot and
  fixed with a regression test (see `PHASE3_METHODOLOGY.md`).

## Preliminary (not yet confirmed at multi-seed)

The residual connection:
1. **Substantially reduces representation collapse** at every depth
   tested (2.4×–4.0× higher trained effective rank than baseline).
2. **Improves predictive performance (PR-AUC, ROC-AUC) at every depth**,
   with the improvement *growing* with depth (+40% test PR-AUC at L=4
   and L=6).
3. Does so with **zero additional parameters**.
4. Appears architecturally compatible with the existing frozen-embedding/
   quantum pipeline (same interface; not yet run end-to-end against it).

If this holds at multi-seed, it would mean GraphSAGE can profitably use
more than 2 layers on this task — which it currently cannot, given
Phase 2's finding that the unmodified baseline collapses between L=2 and
L=4.

## Not yet attempted

PairNorm, GraphNorm/BatchNorm, Jumping Knowledge, DropEdge; GAT/GCN
residual variants; multi-seed statistical validation; checkpoint
persistence with full provenance; end-to-end quantum-pipeline
compatibility test. See `LIMITATIONS.md` for the complete list.

## Explicitly not claimed

- That this result generalizes beyond one seed, one dataset, or this
  reduced training budget.
- That residual "solves" oversmoothing in general — only that it
  measurably helps in this specific, limited comparison.
- Anything about oversquashing (Phase 3 is about oversmoothing; the
  oversquashing Jacobian-sensitivity diagnostic from Phase 2 was not
  re-run in this phase and should be, once a mitigation is further along,
  per the task's instruction to keep the two phenomena separate).

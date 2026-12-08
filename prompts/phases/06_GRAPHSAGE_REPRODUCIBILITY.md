# Phase 06 — GraphSAGE Historical Reproducibility

**Depends on:** Phase 00 only. Independent of Phases 01-05 — may run in
parallel with them if the user chooses.
**Blocks:** Phase 07 (needs a confirmed, determinism-fix-era GraphSAGE
reference for the three-way comparison).
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly.

## Purpose

Re-establish the historical GraphSAGE reference under the corrected
deterministic experimental setup (`train.py::set_seed`, now calling
`torch.use_deterministic_algorithms(True)` plus `CUBLAS_WORKSPACE_CONFIG`,
per the audit §7). The audit found this fix was applied and verified for
bit-identical reruns, but **the historical GraphSAGE reference was never
regenerated under it** — this phase closes that gap.

## Historical reference numbers — do not hardcode any of these; verify first

The audit (§8) found that the figures originally quoted for this project
(GraphSAGE-Hybrid-Control PR-AUC 0.7352 / ROC-AUC 0.9808; Hybrid-QGNN
depth=3 PR-AUC 0.7216 / ROC-AUC 0.9647) **do not match any figure found in
the repository**. The closest real artifacts disagree with each other too:

- `docs/results/QGNN_V2_DEPTH_BENCHMARK.md`: 0.8674±0.0172/0.9272±0.0224 on
  one dataset, 0.7520±0.0278/0.9775±0.0118 on another.
- `GAT_GCN_EXTENSION_PLAN.md` (sourced from `QGNN_V4_CLASSICAL_BASELINE.md`):
  0.807±0.066 primary-split PR-AUC.

Step A of this phase must re-derive, from the actual source
`metrics.json`/`config.yaml` files (not from any markdown summary, including
this one or the audit), exactly which historical run and which metric
definition the "reference" is supposed to mean, before attempting to
reproduce it. If multiple candidate historical references exist (as the
audit found), present them to the user and ask which one is the intended
target before proceeding — do not silently pick one.

## Scope

1. Inspect the historical GraphSAGE implementation and locate the original
   experiment configuration used to produce whichever reference value the
   user confirms (previous step).
2. Verify the original dataset and split definitions match what's currently
   in `src/scm_dataset/benchmark/splits.py` — if splits have changed since
   that historical run, the comparison is not apples-to-apples; document
   this rather than silently treating old and new splits as equivalent.
3. Verify the determinism fix is active for this run (check `train.py`'s
   current `set_seed` behavior; confirm `CUBLAS_WORKSPACE_CONFIG` is set in
   the actual execution environment, not just assumed).
4. Execute five seeds using the exact same protocol (same config, same
   split, same metric computation) as the historical run, now under the
   determinism fix.
5. Preserve all five individual runs' raw artifacts.
6. Compare against the historical reference **only where its metric
   definition has been verified to match** (same split, same positive-class
   definition, same threshold policy if any metric depends on threshold).
   Where it cannot be verified to match, say so explicitly instead of
   comparing anyway.
7. Do not force results to reproduce the historical value. If the new mean
   differs meaningfully from the historical one, that is itself the
   finding — explain candidate causes (determinism fix changing effective
   training dynamics, split definition drift, library version drift) without
   asserting which one is responsible unless you've isolated it.

## Non-negotiables

- Do not retune GraphSAGE's hyperparameters to make the new result match
  the old one.
- Do not cherry-pick which of the five seeds to report — report all five,
  always.
- Do not silently substitute a different historical reference number than
  the one the user confirmed in Step A.

## Testing requirements

- Verify all five seeds are genuinely distinct (not accidentally reusing one
  seed value).
- Verify configuration consistency: diff the config used here against the
  historical config file; any difference must be explained.
- Verify split consistency: confirm the split file(s) used here are
  byte-identical to, or explicitly explained as different from, the
  historical ones.
- Verify reproducibility: rerun one of the five seeds and confirm
  bit-identical or statistically indistinguishable output.
- Validate metric calculations against an independently computed reference
  for at least one seed.
- Check for any change in preprocessing or architecture between the
  historical run and now (diff the relevant source files' git history if
  the historical commit can be identified; if the historical run predates
  this repo's commit history or can't be pinned to a commit, say so).

## Deliverables

- Five-seed raw results (predictions, metrics, calibration per seed).
- Mean and standard deviation across the five seeds.
- Historical comparison table, with the verification status of the metric
  definition match stated per row (verified-comparable / not comparable,
  with reason).
- Reproducibility report explaining any discrepancy found, in plain
  language proportional to the evidence.

## Exit criteria

A documented, reproducible GraphSAGE reference under the current
deterministic setup is available for the three-architecture comparison in
Phase 07, with its relationship to the original historical figure(s)
explicitly characterized (matches / differs and by how much / not
comparable). Experiment report + phase sign-off produced. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval.

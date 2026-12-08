# Phase 00 — Repository Audit

**Status at time of writing: COMPLETE (audit-only; see Exit Criteria).**
**This document is the audit's output, not a prompt to re-run the audit.**
Treat it as the dependency map and risk register for Phases 01-07. If a
future phase disagrees with something stated here, re-verify against the
cited file/function before trusting either source — code and data on disk
are always the final authority, not this document.

## Purpose

Understand the existing implementation before touching anything. This phase
produced no code changes. Everything below was established by reading the
repository, not by running experiments.

## 1. Repository architecture summary

- `src/scm_dataset/`
  - `generator/`, `events/`, `operations/`, `simulation/` — synthetic
    supply-chain dataset generation.
  - `schema/` — node/edge/event type definitions. 6 node types; 9 forward
    relation types × reverse = 18 relation types; every relation is
    **bipartite** (confirmed in `schema/edges.py::EDGE_ENDPOINTS`). This
    bipartite-only property is the reason GCN needed a custom conv (see §2).
  - `benchmark/splits.py` — the three split strategies (§3).
  - `modeling/` — encoders (`graphsage.py`, `gat.py`, `gcn.py`,
    `model_registry.py`), `config.py`, `train.py`, `metrics.py`,
    `calibration.py`, `graph_embedding_reduction.py`, and
    `quantum/{circuit,heads,model,train}.py` plus `qgnn.py` /
    `qgnn_v2*.py` / `qgnn_v3*.py` for the hybrid quantum heads.
- `configs/*.yaml` — one config per experiment family, built as
  `base.yaml` + overrides. `gat.yaml`/`gcn.yaml`/`graphsage.yaml` and their
  `*_severity.yaml` counterparts are **exact mirrors except the `model:`
  block**.
- `scripts/` — one runner per experiment family
  (`run_graphsage_experiment.py`, `run_qgnn_v4_experiment.py`, etc.) plus
  analysis scripts. `_analysis_common.py` holds shared helpers — the first
  place to look before writing a new helper.
- `experiments/classical_gnn/`, `experiments/qgnn_v4/` — timestamped run
  directories (`<timestamp>_<run_name>/`), each with `config.yaml`,
  `metrics.json`, `calibration.json`, `predictions.csv`, plots, checkpoint.
  **Never overwrite one of these; new runs get new timestamped directories.**
- `docs/phases/` — forward-looking plans, including
  `GAT_GCN_EXTENSION_PLAN.md`, the authoritative current plan for this
  extension.
- `docs/results/` — completed-phase reports (30+ files, mostly
  QGNN_V2/V4-focused).
- `tests/` — 30 files; 349 tests reported passing as of the (uncommitted)
  GAT/GCN addition (this count was not independently re-verified by the
  audit — Phase 01 must re-run the suite itself, not trust this number).

## 2. Model implementations

All three encoders share one contract in `model_registry.py::build_model(name, **kwargs)`:
dispatches on `"hetero_graphsage" | "gat" | "gcn"`, each builder taking
`build_model(in_dims, edge_types, hidden_dim=128, num_layers=2, dropout=0.20, **kwargs)`
and returning a module with `.encode(x_dict, edge_index_dict) -> dict[node_type, Tensor]`
and `.forward(...) -> raw logits` (no sigmoid — `BCEWithLogitsLoss` is applied
downstream). Every builder absorbs irrelevant kwargs via `**_ignored`, so one
call site works for all three architectures.

- **GraphSAGE** (`src/scm_dataset/modeling/graphsage.py`): `SAGEConv` per
  relation inside `HeteroConv`, `aggregation` config knob
  (GraphSAGE-only). No attention or gating — the "clean classical baseline."
- **GAT** (`src/scm_dataset/modeling/gat.py`): `GATConv` per relation,
  `add_self_loops=False` and `concat=False` (required by the bipartite-only
  relation structure), `residual=True`. The residual term was added after an
  initial run underperformed GraphSAGE — without it a node has no path to
  retain its own prior-layer identity (GraphSAGE's `SAGEConv` has this via
  `root_weight=True` by default; GAT doesn't, by default).
- **GCN** (`src/scm_dataset/modeling/gcn.py`): stock `GCNConv` cannot be used
  — it raises on bipartite tuple input. A custom `BipartiteGCNConv(MessagePassing)`
  reimplements symmetric normalization (`D^-1/2(A+I)D^-1/2`) for bipartite
  edges, plus a `lin_root` term (the GCN analog of GAT's `residual=True`,
  added for the same reason).
- `ModelConfig` (`src/scm_dataset/modeling/config.py:53-60`):
  `name, hidden_dim, num_layers, dropout, aggregation (GraphSAGE-only), num_heads (GAT-only, default 4)`.

No quantum/QGNN code lives in `gat.py` or `gcn.py` — those stay pure
classical encoders. Quantum heads in `src/scm_dataset/modeling/quantum/` and
`qgnn*.py` are generic over the frozen embedding's `in_dim` (duck-typed, not
`isinstance`-checked against a specific encoder), so GAT/GCN embeddings
already plug into the existing QGNN-v4 pipeline unmodified via
`scripts/run_qgnn_v4_experiment.py --encoder {hetero_graphsage,gat,gcn}`.

## 3. Dataset generation, preprocessing, and splits

`src/scm_dataset/benchmark/splits.py` defines three independent strategies,
each partitioning by **time period**, never by individual row:

- `temporal_split`: a pure `[0, train_end) / [train_end, val_end) / [val_end, horizon)` partition.
- `scenario_split`: a period is test iff an event of a held-out
  `event_type` is active during it.
- `severity_split`: a period is test iff
  `max_active_severity > train_max_severity` (default 3); baseline periods
  with no active event go to train.

**Severity split is not a disguised temporal split.** It is driven entirely
by event-severity windows, independent of a period's position in the
horizon. This has already been spot-checked once:
`docs/results/QGNN_V4_PHASE2B_EXTENDED_METRICS.md` reports a "zero-mismatch"
check of `severity_split` reconstruction against the on-disk
`severity_split.csv`. Any phase that touches severity/OOD evaluation must
re-verify this independently per dataset (see Phase 01), using
`_analysis_common.py::load_period_severity()` to reconstruct severity
windows directly from raw `events.csv`.

`build_feature_audit()` (same file) documents which columns are leakage-safe
at which time — e.g. `procurement.expected_delivery_time` is flagged
**disallowed** (a future timestamp), and the `events`/`event_impact` tables
are flagged **disallowed** (they encode the ground truth about the
disruption being predicted).

## 4. Metrics, calibration, and statistics inventory

| Capability | Status | Location |
|---|---|---|
| Classification metrics (PR-AUC, ROC-AUC, precision/recall/F1, balanced accuracy, Brier, confusion matrix) | **Implemented** | `src/scm_dataset/modeling/metrics.py::compute_classification_metrics` |
| Threshold selection (`fixed`/`f1_optimal`/`recall_constrained`/`precision_constrained`) | **Implemented**, but caller-enforced only — nothing in the function itself stops it being called on test data | `metrics.py::select_threshold` |
| Calibration *measurement* (Brier, ECE, reliability curve) | **Implemented and already saved per run** as `calibration.json` | `src/scm_dataset/modeling/calibration.py::compute_calibration`, `expected_calibration_error`, `calibration_curve_data`; MCE added by `scripts/_analysis_common.py::max_calibration_error` |
| Post-hoc recalibration (temperature scaling, Platt scaling) | **Does not exist anywhere in the repo** | — |
| Statistical significance testing (paired/unpaired t-test, Wilcoxon, bootstrap) | **No reusable module exists** (confirmed by grep for `wilcoxon|ttest_rel|ttest_ind|bootstrap|holm|bonferroni|cohen` across `scripts/` and `src/`: zero hits) | — |
| Multiple-comparisons correction (Holm-Bonferroni, Bonferroni) | **Does not exist** | — |
| Effect sizes (Cohen's d) / confidence intervals | **Does not exist** | — |
| Linear-probe RQ3 harness | **Implemented for GraphSAGE, not yet run for GAT/GCN** | `scripts/run_phase4_stage1_diagnostics.py` |

**Important traceability gap:** `docs/phases/GAT_GCN_EXTENSION_PLAN.md`
already reports a paired t-test (p=0.0005) and Wilcoxon test (p=0.0004) for
an n=30 GAT classical-vs-quantum comparison, and the plan document itself
states that no committed statistical-significance utility exists. This
means that specific p-value was computed by an ad hoc, non-committed script
and **cannot currently be reproduced from the repository as it stands**.
Phase 04 must either locate and commit that script, or recompute the
comparison from raw per-seed artifacts using a new, committed, reusable
statistics module — not take the quoted p-value on faith.

## 5. Reusable functions — use these before writing anything new

| Need | Function |
|---|---|
| Classification metrics | `metrics.py::compute_classification_metrics` |
| Threshold selection | `metrics.py::select_threshold` (always call with validation arrays only) |
| Calibration measurement | `calibration.py::compute_calibration`, `expected_calibration_error`, `calibration_curve_data` |
| Max calibration error | `_analysis_common.py::max_calibration_error` |
| Locate a trained checkpoint | `_analysis_common.py::find_latest_encoder_checkpoint(base_dir, seed, model_tag, split_suffix)` — generic over GraphSAGE/GAT/GCN and primary/severity |
| Extract frozen embeddings | `graph_embedding_reduction.py::load_frozen_encoder(checkpoint_path, prepared, model_name=None)` and `extract_supplier_embeddings` — both generic over any encoder exposing `.encode()` |
| Linear probes | `scripts/run_phase4_stage1_diagnostics.py` Track A1 (4 sklearn classifiers: `LogisticRegression`, `CalibratedClassifierCV(LinearSVC)`, `MLPClassifier`, `RandomForestClassifier`; train-fit, validation+test-eval, reads `v4prepared.reduced` generically — not GraphSAGE-specific) |
| Experiment run-directory conventions | `scripts/run_graphsage_experiment.py::_save_graphsage_run` (run-dir tag = `config.model.name` + strategy suffix); `scripts/run_qgnn_v4_experiment.py` (`--encoder`, `--tag`, `--seeds` CLI pattern) |
| Split construction | `src/scm_dataset/benchmark/splits.py::temporal_split / scenario_split / severity_split` |
| Severity verification | `_analysis_common.py::load_period_severity` |
| Model dispatch | `model_registry.py::build_model(name, **kwargs)` |

## 6. Existing experiment inventory and completed vs. incomplete tasks

| Task (→ future phase) | Status |
|---|---|
| Severity/OOD eval, GAT/GCN (→ 01) | **Not run.** `configs/{gat,gcn}_severity.yaml` exist; zero matching run directories under `experiments/classical_gnn/` or `experiments/qgnn_v4/` — only primary-split `*_gat_seed<N>` / `*_gcn_seed<N>` runs exist so far. |
| Linear-probe RQ3, GAT/GCN (→ 02) | **Not built for GAT/GCN.** `run_phase4_stage1_diagnostics.py` is reusable in principle but is currently hardcoded to resolve a GraphSAGE-Full checkpoint only — needs an `--encoder` argument before it can run against GAT/GCN. |
| Calibration/recalibration (→ 03) | Raw calibration (Brier/ECE/curve) already computed and saved per run. Post-hoc correction: not implemented. |
| Multiple-comparisons correction (→ 04) | No code exists; no underlying significance-test module exists either, so this phase must build both. |
| Effect sizes / CIs (→ 05) | No code exists. |
| GraphSAGE historical reproducibility (→ 06) | Not re-run under the determinism fix (see §7); explicitly flagged as an open caveat in `GAT_GCN_EXTENSION_PLAN.md`. |
| Results consolidation (→ 07) | `GAT_GCN_EXTENSION_PLAN.md` is itself already a living results/decision log through the n=30 GAT extension — a head start for Phase 07 — but it predates and excludes severity/OOD, linear-probe, calibration-correction, and stats-correction results, because none of those exist yet. |

## 7. Determinism fix and current repository state — uncommitted work

`git diff` / `git status` at the time of this audit show the **entire**
GAT/GCN extension's supporting changes are uncommitted: modified
`scripts/_analysis_common.py`, `scripts/evaluate_graphsage.py`,
`scripts/run_graphsage_experiment.py`, `scripts/run_qgnn_v4_experiment.py`,
`src/scm_dataset/modeling/{config,graph_embedding_reduction,graphsage,train}.py`;
untracked `gat.py`, `gcn.py`, `model_registry.py`,
`configs/{gat,gat_severity,gcn,gcn_severity}.yaml`,
`tests/test_{gat,gcn}.py`, `docs/phases/GAT_GCN_EXTENSION_PLAN.md`. The last
20 commits predate this extension entirely (QGNN-v2/v4 documentation work).
**No commit yet exists for any part of this extension.**

The determinism fix (`train.py::set_seed`, now calling
`torch.use_deterministic_algorithms(True)` plus `CUBLAS_WORKSPACE_CONFIG`)
is documented as applied and verified (bit-identical reruns) in
`GAT_GCN_EXTENSION_PLAN.md:246-280`, but — per that document's own caveat —
**the historical GraphSAGE reference was never regenerated under this fix**.
No confirmed three-way GraphSAGE-vs-GAT-vs-GCN comparison exists yet; this is
exactly the gap Phase 06 exists to close.

## 8. Historical reference numbers — discrepancy, must be re-verified from source

This prompt library's originating request quoted:
GraphSAGE-Hybrid-Control (classical): PR-AUC 0.7352, ROC-AUC 0.9808;
Hybrid-QGNN (depth=3): PR-AUC 0.7216, ROC-AUC 0.9647.

**These exact figures were not found anywhere in the repository.** Grepping
for `0.735`, `0.980`, `0.721`, `0.964` across `docs/` and
`data/processed/*.csv` found no exact match. The closest real artifacts are:

- `docs/results/QGNN_V2_DEPTH_BENCHMARK.md`: GraphSAGE-Hybrid-Control at
  **0.8674±0.0172 / 0.9272±0.0224** on one dataset, **0.7520±0.0278 /
  0.9775±0.0118** on another; Hybrid-QGNN depth=3 at **0.6499±0.1022 /
  0.8996±0.0235** or **0.6032±0.1132 / 0.9369±0.0205** depending on dataset.
- `GAT_GCN_EXTENSION_PLAN.md` (sourced from `QGNN_V4_CLASSICAL_BASELINE.md`):
  a third figure, GraphSAGE primary-split PR-AUC **0.807±0.066**.

**None of these three sources agree with each other or with the figures
quoted in the originating task.** Treat all of 0.7352/0.9808/0.7216/0.9647 as
unverified. Every future phase and every paper-facing claim must cite a
specific artifact file (`metrics.json`, a specific `docs/results/*.md`
table) for any number it reports — never restate a number from memory or
from this audit's summary tables above without re-reading the source file at
the time of use.

## 9. Potential experimental risks

1. The entire GAT/GCN extension (code, determinism fix, 349-test-pass claim)
   is uncommitted — no safety net if the working tree is reset. **Phase 01
   should begin by committing this baseline state** (or confirming with the
   user why not) before adding new experimental code on top of it.
2. The quoted historical reference numbers do not match any figure found in
   the repository (§8) — do not hardcode them into any new report.
3. The existing n=30 GAT significance test (t-test p=0.0005, Wilcoxon
   p=0.0004) has no corresponding committed script — not independently
   rerunnable. Phase 04 must resolve this.
4. GraphSAGE's 0.807±0.066 reference predates the determinism fix and is
   explicitly unconfirmed under it. Do not treat it as current ground truth
   until Phase 06 completes.
5. No multiple-comparisons correction exists anywhere, and
   `GAT_GCN_EXTENSION_PLAN.md` already warns against reading isolated
   p-values as established claims — Phase 04 is not optional polish, it is
   closing a real validity gap.
6. `select_threshold` and other functions are only leakage-safe by caller
   convention, not by enforcement — every phase's test suite must include an
   explicit check that test data was never passed to a selection/fitting
   function.

## 10. Recommended execution commands (Phase 01 reference)

Verbatim from `GAT_GCN_EXTENSION_PLAN.md:396-401`, with CLI flags confirmed
present in the scripts' actual `argparse` definitions:

```bash
python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_severity.yaml --all-seeds
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gat --tag gat_severity --seeds 42,43,44,45,46
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gcn --tag gcn_severity --seeds 42,43,44,45,46
```

These are starting points for Phase 01's own Step B plan, not pre-approved
instructions to run immediately.

## 11. Dependency map between phases

```
00 (this audit)
 └─▶ 01 (severity/OOD eval)         — needs only existing configs + scripts
      └─▶ 02 (linear-probe RQ3)     — needs 01's GAT/GCN checkpoints (frozen
      │                                embeddings come from the same trained
      │                                encoders)
      └─▶ 03 (calibration/recal.)   — needs 01's test-split predictions
           └─▶ 04 (multiple comparisons) — needs raw p-values from 01/02/03's
           │                                statistical comparisons (none exist
           │                                yet; 04 must build the testing
           │                                module itself, see §4)
           └─▶ 05 (effect sizes/CIs)     — same per-seed raw metrics as 04;
                                            can run in parallel with 04 once
                                            01-03's artifacts exist
 06 (GraphSAGE reproducibility)      — independent of 01-05, can start any
                                        time after 00, but 07 needs it
 07 (results consolidation)          — needs ALL of 01-06's artifacts
```

Do not start 02 before 01's GAT/GCN checkpoints exist. Do not start 04 before
at least one phase among 01-03 has produced raw metrics to test. 06 may run
in parallel with 01-05 if the user chooses, since it has no dependency on
them — but 07 blocks on all of them.

## Exit Criteria

This audit is sufficiently detailed for Phase 01 to begin: architecture,
splits, reusable functions, missing implementations, risks, and recommended
commands are all documented above with file-level citations. Phase 01 must
not begin coding without reading this document first, and must re-verify any
cited fact that it depends on against the live repository rather than trust
this document indefinitely as the repository evolves.

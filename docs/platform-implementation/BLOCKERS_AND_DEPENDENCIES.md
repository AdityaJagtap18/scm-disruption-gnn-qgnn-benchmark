# Blockers and Dependencies (Platform Implementation Phase)

This supplements, not replaces, `docs/platform-audit/BLOCKERS_AND_DEPENDENCIES.md`
(the full platform-wide list). This file covers only what changed or was
newly discovered while actually building and running the frontend.

## Resolved this phase (cumulative)

- ~~No Angular project exists~~ — now exists, 9 Data Engineer pages deep
  plus 3 Data Scientist pages.
- ~~CORS not configured~~ — fixed (`BACKEND_INTEGRATION.md`).
- ~~No way to run the backend live without Docker/Postgres~~ — a local H2
  dev profile now exists for this purpose (explicitly not a substitute
  for real Postgres verification).
- ~~No way to run Celery live without Redis/Docker~~ — an eager-mode
  toggle now exists for this purpose (explicitly dev-only).
- ~~No model-promotion API~~ — `ModelPromotionService` now exists and is
  end-to-end-verified.
- ~~No way to inspect a generated dataset's real contents~~ —
  `DatasetArtifactService` now exposes real file listing + CSV preview,
  unlocking Dataset Explorer, Feature Engineering and Graph Studio.
- ~~`ng build --configuration production` never run~~ — now runs clean.
- ~~Dataset generation output ≠ GNN training input format
  (`scripts/build_benchmark.py` unwrapped)~~ — fixed this phase. New
  `benchmark_adapter.py` (python-runtime) + `DatasetBenchmarkPromotionService`
  (backend) bridge a real Data Engineer dataset into a real, trainable
  benchmark on demand, via Dataset Selection's "Promote to training
  benchmark" button. Verified live end-to-end (promote → train →
  completed). Pipeline Builder's step 1→2 handoff is still NOT wired
  (see below) — the bridge exists, but that specific page doesn't call it.
- ~~No embedding-publishing adapter~~ — fixed this phase. New
  `embedding_adapter.py` + `EmbeddingPublicationService` run the real
  frozen encoder over a real benchmark and write a real embeddings CSV.
  Verified live (300 suppliers × 89 timesteps × 16-dim, confirmed on
  disk). Quantum Engineer discoverability is still blocked (see below) —
  the artifact is real, but there is no consumer page.
- ~~No dynamic benchmark list~~ — fixed in Phase 2. `GET /api/v1/benchmarks`
  replaces every hardcoded 4-id array (Architecture Studio, Pipeline
  Builder, Experiment Manager, Hyperparameter Configuration all now use it).
- ~~No circuit-costing/transpilation adapter (Quantum Engineer)~~ —
  fixed this phase. `quantum_adapter.py` wraps the real, unmodified
  `circuit_metrics()`/`transpile_and_compare()` functions the audit
  flagged as "most ready to wrap." Backs Circuit Designer, Circuit
  Optimization, Metrics Dashboard, Resource Estimator.
- ~~Quantum Engineer discoverability of published embeddings~~ — fixed
  this phase. Embedding Studio is the real consumer page Phase 2's
  publishing action was missing; real `sklearn.PCA` projection,
  scoped to each user's own publications (see "Still blocking" below
  for the real limit on that scoping).

## Still blocking (unchanged)

- No inference adapter — blocks Supply Chain SME entirely.
- No noise-modeling/error-mitigation capability anywhere in the
  research package — Quantum Engineer's Noise Analysis page is
  genuinely, permanently "not available," not just an integration gap.
- No live quantum-hardware or cloud-execution path — CUDA-Q and qBraid
  were both evaluated and explicitly rejected (not installed; see
  `docs/qbraid/FINAL_QBRAID_EVALUATION.md` and
  `docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`). Quantum
  Engineer's Execution Manager shows real historical runs instead of a
  live job queue as a result.
- No cross-user/team sharing in the `Project` data model (single owner
  only) — Quantum Engineer's embedding discovery is scoped to each
  user's own `createdBy` models; a genuinely different Data Scientist's
  publications aren't discoverable by a different Quantum Engineer user
  without a data-model change.
- No Neo4j integration — Graph Studio is a real but non-Neo4j artifact
  inspector as a result; any future graph-visualization feature on other
  personas has the same ceiling.
- No significance-testing/confidence-interval backend endpoint —
  `significance.py`/`effect_size.py` have real implementations, but
  nothing wraps them for the platform yet. Statistical Analysis shows
  only real descriptive statistics as a result; this is a real, bounded
  follow-up task, not a large one.
- No SHAP/feature-importance capability anywhere in the research
  package — Explainability is genuinely, permanently "not available"
  until that research capability exists, not just an integration gap.
- No HPO/sweep engine (no Optuna/Hyperopt/grid search) — Hyperparameter
  Configuration submits one real run at a time by design, never claims
  to search.
- No feature-store or transformation-execution engine — Feature
  Engineering's selection is session-only; transformation config isn't
  implemented.
- No generic pipeline-execution engine — Pipeline Builder is scoped to
  exactly 2 real operations, and its step 1 output still isn't fed into
  step 2 (that specific page doesn't call the new benchmark-promotion
  bridge — a small, real follow-up, not a new capability).
- No job-listing backend endpoint (`GET /jobs/{id}` exists; a `GET /jobs`
  list does not) — blocks any true cross-session pipeline/job history.

## New, smaller blockers found while building

- No `GET /api/v1/projects/{id}` is called by any page yet, so it's
  untested in the frontend context (exists and is unit tested
  backend-side).
- The auth guard has never actually redirected anyone in practice (no
  protected-route-while-logged-out click-through was performed).
- No Angular environment-config mechanism beyond a single hardcoded
  `environment.ts` with `apiBaseUrl` — fine for one developer's local
  stack, will need `environment.prod.ts` + Angular's file-replacement
  config before any real build/deploy.
- A real logic bug was found and fixed in Phase 1: Angular `computed()`
  signals that read plain (non-signal) component properties silently
  never recompute — see `TESTING_REPORT.md` "A real bug these tests
  caught." Audited every other `computed()` usage afterward (clean).
- A real bug found and fixed in Phase 2: `benchmark_adapter.py`'s
  `_build_splits` originally copied `scripts/build_benchmark.py`'s own
  `if events:` guard, which skips writing `scenario_split.csv`/
  `severity_split.csv` for a zero-event dataset — but `modeling/data.py`
  unconditionally requires all three split files, so training against
  such a promoted benchmark failed. Fixed by always writing all three
  (both functions are well-defined for an empty events list). Found via
  live end-to-end browser verification, not by reading code — a reminder
  that `scripts/build_benchmark.py` itself likely has this same latent
  gap for any zero-event dataset, worth flagging separately if that
  script is ever run directly.

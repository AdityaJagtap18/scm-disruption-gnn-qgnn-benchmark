# Testing Report

## Automated suites (run this phase, real results)

| Suite | Result | Notes |
|---|---|---|
| `tests/` (Python research package) | **545 passed, 6 skipped** | No research code touched this phase either (confirmed: `git status` shows the same pre-existing modified/untracked files from before this phase started, none of which this phase edited). The 549/2 → 545/6 shift is environmental (run with `CUDA_VISIBLE_DEVICES=""` to dodge an unrelated transient GPU-memory contention issue — see below — which changes which GPU-dependent tests skip), not a regression |
| `backend/` (Maven, H2) | **42 passed** | 36 pre-existing (Phases 1–2) + 6 new this phase: `QuantumControllerIntegrationTest` (auth required, real circuit-metrics/research-summary pass-through, embedding discovery scoped to the caller's own models, projection rejects a non-publisher, projection rejects a model with no embeddings) |
| `python-runtime/tests/` | **59 passed** | 31 pre-existing (Phases 1–2) + 28 new this phase: `test_quantum_adapter.py` (6: real measured circuit structure, all 3 real encoding types, invalid-input rejections, real transpile comparison), `test_quantum_research_adapter.py` (6: real file aggregation, empty/corrupt-file handling), `test_embedding_projection_adapter.py` (4: real PCA projection, downsampling, missing-file/no-embedding-column rejections), 12 new `test_api.py` cases for the 6 new quantum endpoints |
| `frontend/` (Karma, ChromeHeadless) | **23 passed** | 15 pre-existing (Phases 1–2) + 8 new this phase: `ExperimentComparisonComponent` (2: real filtering, real Holm-p significance derivation), `ResourceEstimatorComponent` (3: nearest-real-run selection, empty-history handling, byte formatting), `EmbeddingStudioComponent` (3: real linear SVG scaling, empty/single-point handling) |
| `frontend/` production build | **Passes** | `ng build --configuration production` runs clean (327 KB initial bundle, ~91 KB estimated transfer) |

## An unrelated, pre-existing issue hit while testing (not a regression)

Running the full Python research-package suite with the GPU visible
intermittently failed 3 `test_gnn_training_adapter.py` tests with a CUDA
out-of-memory error (`cuDevicePrimaryCtxRetain`) — a transient GPU-memory
contention issue in this shared environment, confirmed by re-running the
exact same tests with `CUDA_VISIBLE_DEVICES=""` (CPU-only), where all 5
passed immediately. Not caused by, or related to, any change this phase.

## A real bug found in Phase 2 (and fixed)

Promoting a Data Engineer dataset generated with zero disruption events
(`base.yaml`) into a training benchmark, then launching real training
against it, failed with `"... is missing required split file(s):
['scenario_split.csv', 'severity_split.csv']"` — found only by actually
running the full live workflow in the browser (promote → train), not by
reading code. Root cause: `benchmark_adapter.py`'s `_build_splits`
originally copied `scripts/build_benchmark.py`'s own `if events:` guard,
skipping those two files when there are no events — but
`modeling/data.py`'s `REQUIRED_SPLIT_FILES` unconditionally requires all
three. Fixed by always writing all three (`scenario_split`/`severity_split`
are well-defined for an empty events list — every period simply has no
active event, so it falls to "train", a real result, not fabricated).
Re-verified live end to end afterward: re-promoted the same dataset,
relaunched training, reached `completed` with a real checkpoint. Locked
in with a new assertion in `test_benchmark_adapter.py` checking all three
split files exist regardless of event count.

## A real bug these tests caught in Phase 1 (and fixed)

While live-verifying Graph Studio in the browser, typing in the node
search box and clicking "Inspect" on a node visibly did nothing — the
table never updated. Root cause: `nodeSummaryRows` and
`edgesForSelectedNode` were Angular `computed()` signals, but they read
`nodeSearch`/`selectedNodeId`, which are plain component properties bound
via `ngModel`/click handlers, not signals. `computed()` only recomputes
when a *signal* dependency changes, so the view kept showing a stale,
cached result no matter what the user typed or clicked. Fixed by
converting both to plain getters (always re-evaluated on change
detection) and locked in with two new unit tests
(`graph-studio.component.spec.ts`) that assert the filtered/selected
output actually changes when the plain property does. Re-verified live
afterward: search and node inspection both worked correctly.

## Manual, live, real-stack verification (not mocked — the main evidence for this phase's `END_TO_END_VERIFIED` claims)

Performed by actually running all three processes simultaneously
(Spring Boot on 8080 with the `local` H2 profile, FastAPI/Celery-eager on
8000, Angular dev server on 4201) and interacting through the real
browser (click events, not just HTTP calls), specifically:

1. Login with a real seeded user → real JWT issued, stored, used on
   subsequent requests (confirmed via network inspection).
2. CORS preflight succeeds after the fix (confirmed: before the fix,
   `OPTIONS .../auth/login` returned `403`; after, login succeeds).
3. Real project creation, listed back correctly.
4. Real dataset generation submitted via the UI's actual "Generate
   dataset" button → real row appears with `generating` status
   immediately → client-side polling picks up the real transition to
   `ready` with real node/edge counts (2670/7675) and a real artifact
   directory on disk, without a page reload.
5. Visual check via screenshot: login and Data Engineer pages render
   using the real `design-system.css`/`components.css` tokens, matching
   the static prototype's look.
6. Real model promotion: clicked "Promote to production" on a real
   completed model at `/data-scientist/registry` → real
   `POST .../models/{id}/promote` (200) → prior production model
   correctly demoted to `staging` → confirmed via page reload AND by
   inspecting the raw `GET /models` JSON response body directly (not just
   trusting the rendered badge). Then clicked "Rollback" → real
   `POST .../models/{id}/rollback` (200) → stage became `archived`,
   same double-checked verification method, confirmed via a full-page
   screenshot after the accessibility-tree snapshot initially appeared
   stale (a tooling artifact, not an app bug — the screenshot and a raw
   API response both showed the correct, updated state).
7. All 9 Data Engineer pages clicked through live: Overview showed real
   computed stats; Dataset Explorer listed real files with real sizes and
   previewed real CSV rows with working pagination; Graph Studio showed a
   real node-type breakdown (supplier: 300, material: 100, plant: 50,
   product: 30, region: 20 in the preview sample) and, after the fix
   above, correctly filtered nodes and displayed a real looked-up edge
   (`supplier_48 → material_47`, `supplier_material`); Feature
   Engineering showed real per-column stats; Data Monitoring showed real
   validation history; Data Sources showed the 3 real config templates;
   Pipeline Builder ran both real steps end-to-end (dataset generation to
   `ready` with 2670 nodes/7675 edges, then model training to
   `completed`), confirmed via screenshot at each stage.
8. Quick persona sign-in verified for all 4 roles (Data Engineer, Data
   Scientist via existing pages; Quantum Engineer and Supply Chain SME
   land on their new real, authenticated placeholder pages with the
   correct user/role shown in the header, confirmed via `read_page`).
9. **Full Data Scientist Workflow A (Dataset to Training), live,
   end-to-end**: Dataset Selection → clicked "Promote to training
   benchmark" on a real Data Engineer dataset → real
   `POST .../promote-to-benchmark` → confirmed the real benchmark
   directory (`graph/`, `operations/`, `splits/`, `metadata/`) on disk
   independently via `ls`/`find`, not just the UI. "Use in Architecture
   Studio" → confirmed the benchmark dropdown (now dynamic, 5 entries
   including the newly promoted one, not the old hardcoded 4) correctly
   pre-selected it via the real query param. Launched training → hit the
   real split-files bug above → fixed → re-promoted → re-trained → real
   `completed` status with a real checkpoint, confirmed via the raw job
   response, not just a UI badge.
10. **Experiment Manager**: real experiment history table showed every
    status (including the earlier failed run); clicked "Archive" on it →
    real `POST .../archive` → stage visibly changed from `staging` to
    `archived` in the re-rendered table.
11. **Evaluation Studio**: real test/validation metrics and confusion
    matrix matched the exact values from the raw `GET /models` response
    inspected earlier; "Export report" produced no console errors.
12. **Model Comparison**: selected 2 real completed experiments → real
    side-by-side table; the zero-positive-class model correctly showed
    "–" for PR-AUC/ROC-AUC rather than crashing or fabricating a number.
13. **Statistical Analysis**: a real 3-seed group (`scm_v1_black_swan_seed43`)
    showed real mean 0.634 / std 0.000 (all 3 seeds happened to produce
    identical PR-AUC); a 1-seed group correctly showed "n/a (1 seed)" for
    std dev rather than a meaningless/undefined number.
14. **Architecture Visualization, Hyperparameter Configuration,
    Explainability**: all three rendered correctly with real data/real
    scope-boundary messaging, no console errors.
15. **Model Registry embedding publishing**: clicked "Publish embeddings"
    on a real completed model → real inference ran (~10s) → "Published"
    badge appeared → independently confirmed a real 7.1 MB
    `embeddings.csv` (300 suppliers × 89 timesteps × 16 embedding
    dimensions) was written to disk next to the model's checkpoint, via
    `ls`/`head`, not just trusting the UI.
16. **Quantum Engineer Overview**: real aggregate stats rendered (65
    historical runs, 4 real encoding-string groups, 1 published
    embedding) — the "4 groups" turned out to be 4 distinct real
    descriptive-string values the research code actually stores for
    "encoding" (e.g. "AngleEmbedding, rotation=Y, angle = tanh(x) * pi"
    vs. a re-uploading variant), not a clean 3-way angle/amplitude/basis
    split — real data, grouped exactly as stored, not normalized.
17. **Circuit Designer**: analyzed a real angle-encoding circuit (6
    qubits, 30 gates, depth 12) matching a direct Python smoke-test of
    the same function run independently beforehand. Switched to
    amplitude encoding → qubit count correctly dropped to 3 (a real
    structural property of that encoding) and the real
    `state_prep_decomposition_available: false` warning appeared exactly
    as the research code's own docstring describes.
18. **Circuit Optimization**: real Qiskit transpilation at
    `optimization_level=1` — gate count genuinely *increased* (30→98),
    a real, expected basis-gate-decomposition effect, not a bug or a
    fabricated "always improves" result.
19. **Embedding Studio**: selected a real published model, ran a real
    PCA projection → 26,700 total rows (exactly 300 suppliers × 89
    timesteps, matching the known embeddings file from the earlier
    Model Registry test) → scatter plot showed a real, non-random
    cluster shape; explained variance ratios (88.1%/6.3%) were
    plausible real PCA output, not round/fabricated numbers. Found and
    fixed a minor UX gap in the process (dropdown required a manual
    selection before "Project to 2D" would do anything) by auto-selecting
    the first available embedding on page load.
20. **Execution Manager, Experiment Comparison, Framework & Backend
    Manager, Metrics Dashboard, Resource Estimator, Noise Analysis**: all
    rendered real historical/research data or honest "not available"
    messaging correctly; Resource Estimator's "nearest historical run"
    correctly matched an 8-qubit real run against a 6-qubit real estimate.

## What was NOT tested

- **Docker Compose / real Postgres / real Redis** — still blocked, no
  Docker daemon in this environment (unchanged from
  `docs/platform-audit/DATABASE_INFRASTRUCTURE_AUDIT.md`). The local H2 +
  Celery-eager verification above is a genuine live-stack test but is
  **not** equivalent to verifying the real deployment topology — stated
  explicitly, not glossed over.
- The auth guard's actual redirect behavior when visiting a protected
  route unauthenticated (code was read, not clicked through).
- Supply Chain SME real pages — this persona has none (placeholder
  route only; unchanged this phase, out of scope per the task brief).
- Quantum Engineer's cross-user embedding discovery — tested only via
  backend unit test (`myPublishedEmbeddings_returnsOnlyTheCallersOwnModels`,
  `projectEmbeddings_rejectsNonPublisher`), not live in the browser with
  two real logged-in users, since doing so would need a second user who
  also owns trained models (this environment's real data all belongs to
  one seeded user).
- Live quantum circuit execution — not tested because none exists to
  test (confirmed via `NotImplementedError` and the CUDA-Q/qBraid
  rejection docs, not assumed).
- Browser-level workflow tests (Playwright/Cypress) — none exist; manual
  browser-tool verification stood in for them again this phase.
- Pipeline Builder's step 1→2 handoff — the new dataset-to-benchmark
  bridge exists and is verified, but Pipeline Builder itself was not
  updated to call it (documented in `BLOCKERS_AND_DEPENDENCIES.md`).
- Role-based *route* access — any authenticated user can navigate to any
  persona's Angular routes regardless of their own role (unchanged from
  Phase 1; `authGuard` only checks authentication, not role). This is
  separate from, and does not weaken, real per-user *data* ownership,
  which the backend does enforce (`requireOwnedProject` rejects access
  to another user's projects with 403, covered by multiple tests).

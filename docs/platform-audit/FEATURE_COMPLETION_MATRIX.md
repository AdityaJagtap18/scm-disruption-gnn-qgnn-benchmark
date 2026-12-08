# Feature Completion Matrix

## Methodology (read before the numbers)

"Features" here are the **workflow-level rows** from the four persona
audit tables (`DATA_ENGINEER_AUDIT.md`, `DATA_SCIENTIST_AUDIT.md`,
`QUANTUM_ENGINEER_AUDIT.md`, `SUPPLY_CHAIN_SME_AUDIT.md`) — e.g. "Dataset
generation" is one feature, not one-per-button on that page. This is a
coarser unit than individual UI widgets (there are ~176+ of those across
44 pages) and a finer unit than "persona" (4). Each feature's status below
is the status listed in its originating table; where a row listed two
statuses (e.g. "real research code, NOT_STARTED platform integration"),
**the platform-integration status is used**, since that is what this audit
is measuring — a working research function the platform never calls is
not a working platform feature.

**Total features counted: 55** (Data Engineer: 12, Data Scientist: 14,
Quantum Engineer: 15, Supply Chain SME: 14).

## Consolidated status counts

| Status | Count | % of 55 |
|---|---|---|
| NOT_STARTED | 36 | 65% |
| PARTIALLY_IMPLEMENTED | 6 | 11% |
| IMPLEMENTED | 3 | 5% |
| TESTED_IN_ISOLATION | 4 | 7% |
| END_TO_END_VERIFIED (Python-pipeline level only — never through the full platform stack) | 4 | 7% |
| UNKNOWN_OR_NOT_VERIFIABLE | 2 | 4% |
| INTEGRATION_TESTED (real network between 2+ services) | 0 | 0% |
| END_TO_END_VERIFIED (full platform stack, frontend included) | 0 | 0% |

Percentages are `count / 55`, rounded to the nearest whole percent; they
do not sum to exactly 100 due to rounding. **No feature anywhere in this
platform has been verified end-to-end through the full stack including
the frontend** — the two features marked `END_TO_END_VERIFIED` (GraphSAGE/
GAT/GCN training, model evaluation) are verified only at the Python
research-pipeline level (real `scm_dataset` code, real data, real
assertions) — not through Spring Boot, not through a real Celery/Redis
hop, and never reaching a UI.

## Per-persona breakdown

| Persona | NOT_STARTED | PARTIALLY_IMPLEMENTED | IMPLEMENTED | TESTED_IN_ISOLATION | END_TO_END_VERIFIED (pipeline) | UNKNOWN |
|---|---|---|---|---|---|---|
| Data Engineer (12) | 4 | 4 | 1 | 2 | 1 | 0 |
| Data Scientist (14) | 5 | 2 | 2 | 2 | 3 | 0 |
| Quantum Engineer (15) | 13 | 0 | 0 | 0 | 0 | 2 |
| Supply Chain SME (14) | 14 | 0 | 0 | 0 | 0 | 0 |

## Critical integration blockers (features that block 2+ other features)

1. **No benchmark-build adapter** (`scripts/build_benchmark.py` unwrapped)
   — blocks the entire Data Engineer → Data Scientist handoff.
2. **No embedding-publishing adapter** — blocks Data Scientist →
   Quantum Engineer handoff AND is a prerequisite for inference.
3. **No inference/`predict_snapshot()` adapter** — blocks essentially all
   14 Supply Chain SME features.
4. **No Neo4j integration** — blocks the graph-visualization/risk-
   propagation subset of SME features independently of #3.
5. **Zero frontend API calls** — blocks every single one of the 55
   features from ever being experienced as "working" by an actual user,
   regardless of backend readiness.
6. **Docker Compose never run** — makes every `TESTED_IN_ISOLATION` and
   `END_TO_END_VERIFIED (pipeline)` status provisional on an unverified
   assumption (that the real network hops behave as the mocks assume).

## What "65% not started" does and doesn't mean

It does **not** mean the platform is 35% "done" in any deployable sense —
zero features reach a real user through a UI, and the features counted as
further along are concentrated in exactly two workflows (dataset
generation, GNN training) that happen to have received focused engineering
attention in recent sessions. It also does not capture that **the
underlying research codebase** (`src/scm_dataset/`, outside this
feature-matrix's "platform integration" lens) is extensive, real, and
well-tested (549 passed, 2 skipped) — this matrix deliberately does not
credit that as "platform completion," per this audit's own instruction not
to count a real research function as a working feature until something
wraps it.

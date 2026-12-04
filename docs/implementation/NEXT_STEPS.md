# Next Steps

In dependency order:

1. **Verify the infra stack for real.** On a machine with Docker:
   `cd infra && cp .env.example .env && docker compose up --build`. Confirm
   all health checks pass and Flyway applied cleanly. This is the single
   biggest unverified assumption in the current work (see
   `KNOWN_LIMITATIONS.md`).

2. ~~**Bridge backend `jobs` ↔ Python runtime Celery tasks.**~~ **Done this
   increment** — `DatasetGenerationService`, `DatasetGenerationJobPoller`,
   `DatasetController` (`POST`/`GET /api/v1/projects/{id}/datasets[/generate]`).
   10/10 backend tests pass. Remaining: verify against a real running
   python-runtime + Celery + Redis once Docker is available (see
   `KNOWN_LIMITATIONS.md`) — the logic is tested, the transport isn't.

3. ~~**P0-5: GNN training adapter.**~~ **Done this increment** —
   `gnn_training_adapter.py` (real, run end-to-end against all 3
   architectures) + backend `ModelTrainingService`/`ModelTrainingJobPoller`/
   `ModelController`. 17/17 python-runtime + 12/12 backend tests pass.
   **New follow-up this surfaced**: write an adapter around
   `scripts/build_benchmark.py` so a P0-4-generated dataset can actually
   become something P0-5 can train on — right now training only works
   against the 4 benchmark datasets already on disk. This is the single
   most important remaining gap in the "generate → train" story.

4. **P0-6: Embedding artifact contract.** Needs a concrete decision on
   serialization format (Parquet vs. a `.pt` tensor file) and the exact
   metadata fields listed in the task brief (node IDs, node types, dataset
   version, source model, dim, feature schema version, checksum) before
   `embeddings` table rows can be populated meaningfully. Note:
   `graph_embedding_reduction.py` and `reduction.py` already exist in
   `modeling/` (not yet inspected closely) and likely contain the real
   dimensionality-reduction logic this adapter should wrap, same pattern as
   P0-4/P0-5 — read them before designing the contract, don't guess it.

5. **P0-7: `predict_snapshot()`.** Depends on P0-5 (a real trained/registered
   model to load) — don't start this before P0-5 has at least one working
   architecture end to end. (P0-5 is now done; this is unblocked.)

6. Only after 1, 4, 5: Angular workspace (`P0-8`) and persona-by-persona
   integration (Phase 3), per the task's own stated priority.

Each of the above should get the same treatment this increment did:
implement a small piece, run it for real (not just read the code), fix
what the real run finds, then move to the next dependency.

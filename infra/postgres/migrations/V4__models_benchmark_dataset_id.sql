-- The GNN training adapter (python-runtime/app/adapters/gnn_training_adapter.py)
-- trains against a benchmark already built on disk under data/benchmark/<id>/
-- (scripts/build_benchmark.py's output), which is a different, richer
-- artifact than what dataset_adapter.generate_dataset currently produces —
-- there is no adapter wrapping build_benchmark.py yet (see
-- docs/implementation/KNOWN_LIMITATIONS.md), so a models row cannot
-- honestly reference one of our own dataset_versions rows yet. Rather than
-- fake that FK relationship, dataset_version_id becomes nullable and a
-- plain benchmark_dataset_id column records the on-disk id actually used.
-- Revisit once build_benchmark.py is wrapped and dataset_versions rows can
-- really correspond to a trainable benchmark.
ALTER TABLE models ALTER COLUMN dataset_version_id DROP NOT NULL;
ALTER TABLE models ADD COLUMN benchmark_dataset_id VARCHAR(255);

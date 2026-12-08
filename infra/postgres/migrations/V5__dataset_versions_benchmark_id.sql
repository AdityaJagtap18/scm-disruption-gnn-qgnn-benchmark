-- Records that a dataset_versions row has been promoted into a real,
-- trainable benchmark under data/benchmark/<benchmark_id>/ via the new
-- benchmark_adapter.py integration adapter (python-runtime). NULL means
-- "not promoted yet" -- most generated datasets never need to be.
ALTER TABLE dataset_versions ADD COLUMN benchmark_id VARCHAR(255);

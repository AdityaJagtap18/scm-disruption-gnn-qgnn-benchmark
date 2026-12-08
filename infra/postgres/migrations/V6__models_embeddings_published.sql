-- Records "Publish embeddings to Quantum Engineer" (Model Registry)
-- publication status, via the new embedding_adapter.py integration
-- adapter. NULL embeddings_path means not published yet.
ALTER TABLE models ADD COLUMN embeddings_path VARCHAR(500);
ALTER TABLE models ADD COLUMN embeddings_published_at TIMESTAMPTZ;

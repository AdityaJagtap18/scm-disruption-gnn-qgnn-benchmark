-- Links a models row back to the training job that produced it, so the
-- job poller (backend/.../model/ModelTrainingJobPoller.java) can find and
-- update the right models row when a Celery training task completes.
-- See GnnModel.job (@JoinColumn(name = "job_id")), added without a
-- matching migration.
ALTER TABLE models ADD COLUMN job_id UUID REFERENCES jobs(id);
CREATE INDEX idx_models_job ON models(job_id);

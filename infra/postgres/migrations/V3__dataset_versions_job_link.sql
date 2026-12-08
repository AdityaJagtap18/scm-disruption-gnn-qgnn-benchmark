-- Links a dataset_versions row back to the job that generated it, so the
-- job poller (backend/.../job/JobPoller.java) can find and update the
-- right dataset_versions row when a Celery task completes.
ALTER TABLE dataset_versions ADD COLUMN job_id UUID REFERENCES jobs(id);
CREATE INDEX idx_dataset_versions_job ON dataset_versions(job_id);

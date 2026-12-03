-- Core P0 schema: users, projects, dataset versions, models, embeddings, jobs, predictions.
-- Deliberately minimal — experiments, quantum circuits, scenarios and audit
-- trails are added in later migrations once the workflows that need them
-- are implemented, per docs/implementation/IMPLEMENTATION_STATUS.md.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    display_name    VARCHAR(255) NOT NULL,
    role            VARCHAR(32) NOT NULL CHECK (role IN ('DATA_ENGINEER', 'DATA_SCIENTIST', 'QUANTUM_ENGINEER', 'SUPPLY_CHAIN_SME')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    owner_id        UUID NOT NULL REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE project_members (
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role            VARCHAR(32) NOT NULL,
    PRIMARY KEY (project_id, user_id)
);

-- One row per generator invocation (config + seed), regardless of which
-- generator config template (base/normal/black_swan) was used.
CREATE TABLE dataset_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    version_label       VARCHAR(64) NOT NULL,
    generator_config    JSONB NOT NULL,
    seed                BIGINT NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'queued'
                            CHECK (status IN ('queued', 'generating', 'validating', 'ready', 'failed')),
    node_count          INTEGER,
    edge_count          INTEGER,
    storage_path        VARCHAR(512),
    validation_report    JSONB,
    created_by          UUID NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_id, version_label)
);

CREATE TABLE models (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    dataset_version_id  UUID NOT NULL REFERENCES dataset_versions(id),
    architecture        VARCHAR(32) NOT NULL CHECK (architecture IN ('graphsage', 'gat', 'gcn', 'qgnn')),
    hyperparameters     JSONB NOT NULL,
    seed                BIGINT NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'queued'
                            CHECK (status IN ('queued', 'training', 'evaluating', 'completed', 'failed', 'cancelled')),
    metrics             JSONB,
    checkpoint_path      VARCHAR(512),
    stage               VARCHAR(32) NOT NULL DEFAULT 'staging'
                            CHECK (stage IN ('staging', 'production', 'archived')),
    created_by          UUID NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE embeddings (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id                UUID NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    dataset_version_id      UUID NOT NULL REFERENCES dataset_versions(id),
    dim                     INTEGER NOT NULL,
    feature_schema_version  VARCHAR(32) NOT NULL,
    storage_path            VARCHAR(512) NOT NULL,
    checksum                VARCHAR(128) NOT NULL,
    stage                   VARCHAR(32) NOT NULL DEFAULT 'staging'
                                CHECK (stage IN ('staging', 'production', 'archived')),
    published_by            UUID NOT NULL REFERENCES users(id),
    published_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Generic async-job tracking for every long-running Python workload
-- (dataset generation, training, embedding export, quantum execution,
-- inference). job_type + payload carry the specifics; backend/workers
-- update status/progress/result as the job runs.
CREATE TABLE jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    job_type        VARCHAR(64) NOT NULL,
    status          VARCHAR(32) NOT NULL DEFAULT 'queued'
                        CHECK (status IN ('queued', 'running', 'completed', 'failed', 'cancelled')),
    progress_pct    SMALLINT NOT NULL DEFAULT 0,
    payload         JSONB NOT NULL,
    result          JSONB,
    error_message   TEXT,
    celery_task_id  VARCHAR(128),
    created_by      UUID NOT NULL REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at      TIMESTAMPTZ,
    finished_at     TIMESTAMPTZ
);

CREATE TABLE predictions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id            UUID NOT NULL REFERENCES models(id),
    dataset_version_id  UUID NOT NULL REFERENCES dataset_versions(id),
    snapshot_ref        VARCHAR(255) NOT NULL,
    results             JSONB NOT NULL, -- [{nodeId, riskProbability, rank}, ...]
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_dataset_versions_project ON dataset_versions(project_id);
CREATE INDEX idx_models_project ON models(project_id);
CREATE INDEX idx_models_dataset_version ON models(dataset_version_id);
CREATE INDEX idx_embeddings_model ON embeddings(model_id);
CREATE INDEX idx_jobs_project_status ON jobs(project_id, status);
CREATE INDEX idx_predictions_model ON predictions(model_id);

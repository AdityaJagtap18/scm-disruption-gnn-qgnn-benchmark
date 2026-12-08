# Database and Infrastructure Audit

## Status: BLOCKED (cannot verify in this environment — no Docker daemon available)

This is the single most important caveat in the entire platform audit:
**nothing in this document has been run together as a real stack.** Every
backend/Python-runtime test elsewhere in this audit uses H2 (not
Postgres) and/or mocks the network boundary between services.

## PostgreSQL schema — IMPLEMENTED, UNTESTED against real Postgres

Migrations (`infra/postgres/migrations/`): `V1__core_schema.sql` (users,
projects, project_members, dataset_versions, models, embeddings, jobs,
predictions), `V2__dev_seed_users.sql` (4 dev users via pgcrypto
`crypt()`/`gen_salt('bf')` — **this specifically requires real Postgres**
with the `pgcrypto` extension; H2 cannot run it, so it has never been
executed, even in CI-style testing), `V3__dataset_versions_job_link.sql`
(adds `dataset_versions.job_id`), `V4__models_benchmark_dataset_id.sql`
(makes `models.dataset_version_id` nullable, adds
`benchmark_dataset_id` — see `BLOCKERS_AND_DEPENDENCIES.md` for why).
All four are reviewed, internally consistent, and written in standard
Postgres-compatible SQL, but **never applied to a real Postgres instance
in this environment.**

## Neo4j — PROVISIONED, NOT_STARTED (zero integration code)

`infra/docker-compose.yml` defines a `neo4j:5-community` service with
health checks. **No code anywhere in the repository (Java or Python)
connects to it, reads from it, or writes to it.** The graph-sync step
(P0-4's "Synchronize the graph to Neo4j") was never attempted.

## Redis + Celery — IMPLEMENTED, UNTESTED against a real broker

`infra/docker-compose.yml` defines `redis:7-alpine` plus two Celery
worker services (`celery-worker-cpu`, `celery-worker-gpu`, routed via
`celery_app.py`'s `task_routes`). The GPU worker's actual GPU access is
explicitly commented out pending NVIDIA Container Toolkit setup (it would
currently run CPU-only even if started). **No test in this repository has
connected to a real Redis instance** — `python-runtime/tests/` mock the
Celery task object itself rather than exercising the broker.

## Docker Compose — WRITTEN, NEVER RUN

`infra/docker-compose.yml`: 7 services (postgres, neo4j, redis, backend,
python-runtime, celery-worker-cpu, celery-worker-gpu), health checks on
every service, named volumes for all 4 stateful services
(`postgres_data`, `neo4j_data`, `redis_data`, `artifact_storage`).
`backend/Dockerfile` (multi-stage Maven build) and
`python-runtime/Dockerfile` (installs the real `scm_dataset` package via
`pip install -e ".[modeling,quantum]"`, then runtime-only deps) are both
written and internally consistent with the compose file's build-context
conventions, but **neither image has ever been built**, because this
environment has no `docker` binary at all (`which docker` → exit 1,
confirmed in this audit).

## Secrets / environment configuration — IMPLEMENTED (dev-only conventions)

`infra/.env.example` documents all required variables with placeholder
values; `docker-compose.yml` reads them via `${VAR:-default}` syntax with
non-production defaults (e.g. `dev-only-change-me` for `JWT_SECRET`).
No secrets manager or production secret-handling exists — not expected at
this stage, but worth flagging before any real deployment.

## Health checks — WRITTEN, UNVERIFIED

Every service in `docker-compose.yml` has a `healthcheck` block
(`pg_isready`, `wget` against Neo4j's HTTP port, `redis-cli ping`, `wget`
against the backend's `/actuator/health`, a Python urllib check against
python-runtime's `/health`). All are standard, plausible checks for their
respective services, but none has actually fired, since the stack has
never started.

## Logging / observability — MINIMAL

Backend: Spring Boot's default logging + `/actuator/health`,`/actuator/info`
exposed (`application.yml`). Python runtime: no structured logging beyond
FastAPI/Uvicorn defaults. **No centralized log aggregation, metrics
export, or tracing exists anywhere** — not attempted, not claimed.

## What has actually been executed together (the honest list)

- Spring Boot backend alone, against H2, with the Python runtime entirely
  mocked out: **yes**, repeatedly, in this audit and prior sessions.
- Python runtime alone (FastAPI + the real `scm_dataset` adapters), with
  Celery itself mocked or run in a way that doesn't require a broker:
  **yes**.
- Spring Boot backend + a real running Python runtime: **no, never**.
- Any two of {Postgres, Neo4j, Redis} running together with anything else:
  **no, never**.
- The full 7-service Docker Compose stack: **no, never** — this is the
  top priority in `RECOMMENDED_IMPLEMENTATION_ROADMAP.md` for exactly
  this reason.

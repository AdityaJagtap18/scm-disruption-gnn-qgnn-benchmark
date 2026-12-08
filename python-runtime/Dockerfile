# Build context is the repository root (see infra/docker-compose.yml), so
# this can install the existing `scm_dataset` package (pyproject.toml + src/)
# as a real editable dependency instead of duplicating its code.
FROM python:3.11-slim
WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY src /app/src
# CPU-only torch wheel: plain `pip install torch` pulls the default CUDA
# build and its several-GB nvidia-* dependencies, which are dead weight
# (and a multi-GB image bloat) on a host with no GPU. --extra-index-url
# keeps every other dependency resolving from PyPI as normal.
# Deliberately NOT the `quantum_encoding` extra (qiskit + qiskit-aer):
# those are only used for transpilation-costing metrics, never to train
# anything (PennyLane, in `quantum` below, is the only library that
# trains a model here) — see quantum_adapter.py's fallback for what a
# deployment without them does instead of crashing.
RUN pip install --no-cache-dir -e "/app[modeling,quantum]" \
    --index-url https://download.pytorch.org/whl/cpu \
    --extra-index-url https://pypi.org/simple

COPY python-runtime/requirements.txt /app/runtime-requirements.txt
RUN pip install --no-cache-dir -r /app/runtime-requirements.txt

COPY python-runtime/app /app/app
COPY configs /app/configs
ENV SCM_CONFIGS_DIR=/app/configs

# feature_audit.csv is the one tracked file under the otherwise-gitignored
# data/benchmark/ (see .gitignore) -- a static reference table every
# training run needs at the benchmark root. Written at this exact absolute
# path (matching SCM_BENCHMARK_ROOT=/data/benchmark in docker-compose) so
# Docker's own "seed a fresh named volume from the image" behavior puts it
# there automatically; no init script needed.
COPY data/benchmark/feature_audit.csv /data/benchmark/feature_audit.csv

# Real historical quantum-research results the Quantum Engineer workspace
# reads (quantum_research_adapter.py) -- the only files tracked under the
# otherwise-gitignored experiments/ (see .gitignore), plus docs/results/
# (already fully tracked). SCM_REPO_ROOT tells that adapter where these
# landed in this image, since COPY python-runtime/app -> /app/app above
# drops the "python-runtime" directory level its local "../../.." repo-root
# math depends on.
COPY docs/results/qgnn_research_validation /app/docs/results/qgnn_research_validation
COPY experiments/qgnn_v2 /app/experiments/qgnn_v2
COPY experiments/qgnn_research_validation /app/experiments/qgnn_research_validation
ENV SCM_REPO_ROOT=/app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

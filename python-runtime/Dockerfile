# Build context is the repository root (see infra/docker-compose.yml), so
# this can install the existing `scm_dataset` package (pyproject.toml + src/)
# as a real editable dependency instead of duplicating its code.
FROM python:3.11-slim
WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY src /app/src
RUN pip install --no-cache-dir -e "/app[modeling,quantum]"

COPY python-runtime/requirements.txt /app/runtime-requirements.txt
RUN pip install --no-cache-dir -r /app/runtime-requirements.txt

COPY python-runtime/app /app/app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

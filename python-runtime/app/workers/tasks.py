import os

from app.workers.celery_app import celery_app
from app.adapters.dataset_adapter import generate_dataset
from app.adapters.gnn_training_adapter import train_gnn

ARTIFACT_STORAGE_DIR = os.environ.get("ARTIFACT_STORAGE_DIR", "/tmp/scm-artifacts")


@celery_app.task(bind=True, name="app.workers.tasks.generate_dataset_task")
def generate_dataset_task(self, config_name: str, seed: int | None, version_label: str):
    """Real task: wraps app.adapters.dataset_adapter.generate_dataset, which
    in turn calls the existing scm_dataset generator/simulation/labels/export
    pipeline. Progress is reported via Celery's own task state so a client
    polling AsyncResult (or the backend, once it polls this task's status)
    sees real progress, not a fabricated number.
    """
    output_dir = os.path.join(ARTIFACT_STORAGE_DIR, "datasets", version_label)

    def on_progress(pct: int, message: str) -> None:
        self.update_state(state="PROGRESS", meta={"progress_pct": pct, "message": message})

    return generate_dataset(config_name=config_name, seed=seed, output_dir=output_dir, on_progress=on_progress)


@celery_app.task(bind=True, name="app.workers.tasks.train_gnn_task")
def train_gnn_task(self, dataset_id: str, architecture: str, seed: int, model_label: str, hyperparameters: dict | None = None):
    """Real task: wraps app.adapters.gnn_training_adapter.train_gnn, which
    wraps the existing scm_dataset.modeling prepare/train/evaluate pipeline.
    NOTE (see gnn_training_adapter.py's module docstring): `dataset_id` must
    name a benchmark already built under data/benchmark/ — training against
    a dataset freshly generated via generate_dataset_task is not yet wired
    (no adapter around scripts/build_benchmark.py exists yet).
    """
    output_dir = os.path.join(ARTIFACT_STORAGE_DIR, "models", model_label)

    def on_progress(pct: int, message: str) -> None:
        self.update_state(state="PROGRESS", meta={"progress_pct": pct, "message": message})

    return train_gnn(
        dataset_id=dataset_id, architecture=architecture, seed=seed,
        output_dir=output_dir, hyperparameters=hyperparameters, on_progress=on_progress,
    )


@celery_app.task(name="app.workers.tasks.run_quantum_experiment_task")
def run_quantum_experiment_task(*args, backend: str = "pennylane_default", **kwargs):
    """NOT YET IMPLEMENTED in this increment. See
    docs/implementation/IMPLEMENTATION_STATUS.md (P0-5/P1 quantum execution
    adapter) — needs the embedding-artifact contract (P0-6) in place first.

    `backend` is selector scaffolding only: it is validated against the
    same real, importlib-checked registry the capabilities endpoint
    exposes (GET .../quantum/capabilities -> execution_backend_targets),
    so a caller can already name "qiskit_aer", "cudaq" or "qbraid" and
    get a specific, honest error instead of a generic one -- it does
    not make any of them actually execute anything.
    """
    from scm_dataset.modeling.quantum_encoding.capabilities import execution_backend_targets

    targets = {t["key"]: t for t in execution_backend_targets()}
    if backend not in targets:
        raise ValueError(f"Unknown backend '{backend}'. Allowed: {sorted(targets)}")
    target = targets[backend]
    if not target["installed"]:
        raise NotImplementedError(
            f"Backend '{backend}' ({target['label']}) is not installed in this environment "
            f"(package: {target['package']}) — {target['note']}"
        )
    raise NotImplementedError(
        f"Quantum execution adapter not yet implemented for backend '{backend}' ({target['label']}) "
        "— see IMPLEMENTATION_STATUS.md"
    )

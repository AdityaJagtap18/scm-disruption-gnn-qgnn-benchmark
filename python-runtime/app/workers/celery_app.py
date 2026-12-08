import os

from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# Local development / environments without a Redis broker (e.g. this
# platform-implementation session's manual verification, which has no
# Docker/Redis available): CELERY_TASK_ALWAYS_EAGER=true runs tasks
# synchronously in-process via Celery's own documented eager mode,
# instead of dispatching to a broker. Never set in a real deployment --
# it defeats the point of async workers. Off by default.
EAGER = os.environ.get("CELERY_TASK_ALWAYS_EAGER", "false").lower() == "true"
# Eager mode needs no external broker/backend at all -- "memory://" and
# "cache+memory://" are Celery/Kombu's own in-process transports, not a
# new dependency.
broker_url = "memory://" if EAGER else REDIS_URL
result_backend = "cache+memory://" if EAGER else REDIS_URL

celery_app = Celery("scm_platform", broker=broker_url, backend=result_backend)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_routes={
        "app.workers.tasks.generate_dataset_task": {"queue": "cpu"},
        "app.workers.tasks.train_gnn_task": {"queue": "gpu"},
        "app.workers.tasks.run_quantum_experiment_task": {"queue": "gpu"},
    },
    task_track_started=True,
    task_always_eager=EAGER,
    task_eager_propagates=False,
    task_store_eager_result=True,
)

# Import tasks so Celery registers them when the worker boots.
from app.workers import tasks  # noqa: E402,F401

import pytest

from app.workers.tasks import run_quantum_experiment_task


def test_rejects_unknown_backend_key():
    with pytest.raises(ValueError, match="Unknown backend"):
        run_quantum_experiment_task.run(backend="not-a-real-backend")


def test_installed_backend_still_raises_not_implemented_naming_it():
    with pytest.raises(NotImplementedError, match="pennylane_default"):
        run_quantum_experiment_task.run(backend="pennylane_default")


def test_not_installed_backend_raises_specific_not_implemented_message():
    with pytest.raises(NotImplementedError, match="qbraid"):
        run_quantum_experiment_task.run(backend="qbraid")

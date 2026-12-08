from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

import app.main as m

client = TestClient(m.app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_generate_dataset_requires_api_key():
    r = client.post("/api/internal/v1/datasets/generate", json={"config_name": "base.yaml", "version_label": "v1"})
    assert r.status_code == 401


def test_generate_dataset_rejects_wrong_api_key():
    r = client.post(
        "/api/internal/v1/datasets/generate",
        headers={"X-Internal-Api-Key": "wrong"},
        json={"config_name": "base.yaml", "version_label": "v1"},
    )
    assert r.status_code == 401


def test_generate_dataset_rejects_unknown_config():
    r = client.post(
        "/api/internal/v1/datasets/generate",
        headers={"X-Internal-Api-Key": "dev-internal-key"},
        json={"config_name": "../../etc/passwd", "version_label": "v1"},
    )
    assert r.status_code == 400


def test_train_gnn_requires_api_key():
    r = client.post(
        "/api/internal/v1/models/train",
        json={"dataset_id": "scm_v1_black_swan_seed43", "architecture": "gcn", "seed": 1, "model_label": "m1"},
    )
    assert r.status_code == 401


def test_train_gnn_rejects_unknown_architecture():
    r = client.post(
        "/api/internal/v1/models/train",
        headers={"X-Internal-Api-Key": "dev-internal-key"},
        json={"dataset_id": "scm_v1_black_swan_seed43", "architecture": "transformer", "seed": 1, "model_label": "m1"},
    )
    assert r.status_code == 400


def test_train_gnn_rejects_unknown_dataset_id():
    r = client.post(
        "/api/internal/v1/models/train",
        headers={"X-Internal-Api-Key": "dev-internal-key"},
        json={"dataset_id": "not-a-real-dataset", "architecture": "gcn", "seed": 1, "model_label": "m1"},
    )
    assert r.status_code == 400


def test_train_gnn_submits_task_with_correct_args():
    fake_result = MagicMock()
    fake_result.id = "fake-train-task-456"
    with patch("app.main.train_gnn_task") as mocked_task:
        mocked_task.delay.return_value = fake_result
        r = client.post(
            "/api/internal/v1/models/train",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"dataset_id": "scm_v1_black_swan_seed43", "architecture": "gcn", "seed": 7, "model_label": "m1"},
        )
        assert r.status_code == 200
        assert r.json() == {"task_id": "fake-train-task-456"}
        mocked_task.delay.assert_called_once_with("scm_v1_black_swan_seed43", "gcn", 7, "m1", None)


def test_generate_dataset_submits_task_with_correct_args():
    fake_result = MagicMock()
    fake_result.id = "fake-task-id-123"
    with patch("app.main.generate_dataset_task") as mocked_task:
        mocked_task.delay.return_value = fake_result
        r = client.post(
            "/api/internal/v1/datasets/generate",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"config_name": "base.yaml", "seed": 7, "version_label": "v1"},
        )
        assert r.status_code == 200
        assert r.json() == {"task_id": "fake-task-id-123"}
        mocked_task.delay.assert_called_once_with("base.yaml", 7, "v1")


def test_list_benchmarks_requires_api_key():
    r = client.get("/api/internal/v1/benchmarks")
    assert r.status_code == 401


def test_list_benchmarks_returns_real_available_ids():
    with patch("app.main._available_dataset_ids", return_value=["scm_v1_normal_seed42"]):
        r = client.get("/api/internal/v1/benchmarks", headers={"X-Internal-Api-Key": "dev-internal-key"})
        assert r.status_code == 200
        assert r.json() == {"benchmark_ids": ["scm_v1_normal_seed42"]}


def test_promote_benchmark_requires_api_key():
    r = client.post("/api/internal/v1/benchmarks/promote", json={"dataset_dir": "/x", "benchmark_id": "y"})
    assert r.status_code == 401


def test_promote_benchmark_rejects_invalid_input():
    with patch("app.main.promote_dataset_to_benchmark", side_effect=m.BenchmarkPromotionError("bad")):
        r = client.post(
            "/api/internal/v1/benchmarks/promote",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"dataset_dir": "/not/real", "benchmark_id": "../evil"},
        )
        assert r.status_code == 400


def test_promote_benchmark_returns_real_adapter_result():
    fake_result = {"benchmark_id": "promoted-1", "benchmark_path": "/x/promoted-1", "num_nodes": 10, "num_edges": 20, "num_events": 1, "horizon_periods": 12}
    with patch("app.main.promote_dataset_to_benchmark", return_value=fake_result) as mocked:
        r = client.post(
            "/api/internal/v1/benchmarks/promote",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"dataset_dir": "/x/ds1", "benchmark_id": "promoted-1"},
        )
        assert r.status_code == 200
        assert r.json() == fake_result
        mocked.assert_called_once_with("/x/ds1", "promoted-1")


def test_publish_embeddings_requires_api_key():
    r = client.post(
        "/api/internal/v1/models/publish-embeddings",
        json={"dataset_id": "x", "architecture": "hetero_graphsage", "seed": 1, "checkpoint_path": "/x", "output_path": "/y"},
    )
    assert r.status_code == 401


def test_publish_embeddings_rejects_missing_checkpoint():
    with patch("app.main.extract_and_save_embeddings", side_effect=m.EmbeddingPublicationError("no checkpoint")):
        r = client.post(
            "/api/internal/v1/models/publish-embeddings",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"dataset_id": "x", "architecture": "hetero_graphsage", "seed": 1, "checkpoint_path": "/not/real", "output_path": "/y"},
        )
        assert r.status_code == 400


def test_publish_embeddings_returns_real_adapter_result():
    fake_result = {"embeddings_path": "/y/embeddings.csv", "num_suppliers": 300, "num_timesteps": 89, "embedding_dim": 16, "num_rows": 26700}
    with patch("app.main.extract_and_save_embeddings", return_value=fake_result) as mocked:
        r = client.post(
            "/api/internal/v1/models/publish-embeddings",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={
                "dataset_id": "scm_v1_black_swan_seed43", "architecture": "hetero_graphsage", "seed": 42,
                "hyperparameters": {"hidden_dim": 16, "num_layers": 2},
                "checkpoint_path": "/x/model_state_dict.pt", "output_path": "/x/embeddings.csv",
            },
        )
        assert r.status_code == 200
        assert r.json() == fake_result
        mocked.assert_called_once_with(
            "scm_v1_black_swan_seed43", "hetero_graphsage", 42, {"hidden_dim": 16, "num_layers": 2},
            "/x/model_state_dict.pt", "/x/embeddings.csv",
        )


def test_circuit_metrics_requires_api_key():
    r = client.post("/api/internal/v1/quantum/circuit-metrics", json={"encoding_type": "angle"})
    assert r.status_code == 401


def test_circuit_metrics_rejects_invalid_encoding():
    with patch("app.main.get_circuit_metrics", side_effect=m.QuantumAdapterError("bad")):
        r = client.post(
            "/api/internal/v1/quantum/circuit-metrics",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"encoding_type": "not-real"},
        )
        assert r.status_code == 400


def test_circuit_metrics_returns_real_adapter_result():
    fake_result = {"encoding_type": "angle", "measured": {"n_qubits": 6}}
    with patch("app.main.get_circuit_metrics", return_value=fake_result) as mocked:
        r = client.post(
            "/api/internal/v1/quantum/circuit-metrics",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"encoding_type": "angle", "n_layers": 2, "ansatz": "strongly_entangling"},
        )
        assert r.status_code == 200
        assert r.json() == fake_result
        mocked.assert_called_once_with("angle", 2, "strongly_entangling", "default.qubit")


def test_circuit_gates_requires_api_key():
    r = client.post("/api/internal/v1/quantum/circuit-gates", json={"encoding_type": "angle"})
    assert r.status_code == 401


def test_circuit_gates_returns_real_adapter_result():
    fake_gates = [{"name": "RY", "wires": [0], "n_params": 1}]
    with patch("app.main.get_circuit_gates", return_value=fake_gates) as mocked:
        r = client.post(
            "/api/internal/v1/quantum/circuit-gates",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"encoding_type": "angle", "n_layers": 1, "ansatz": "strongly_entangling", "device_name": "lightning.qubit"},
        )
        assert r.status_code == 200
        assert r.json() == {"gates": fake_gates}
        mocked.assert_called_once_with("angle", 1, "strongly_entangling", "lightning.qubit")


def test_circuit_gates_rejects_invalid_encoding():
    with patch("app.main.get_circuit_gates", side_effect=m.QuantumAdapterError("bad")):
        r = client.post(
            "/api/internal/v1/quantum/circuit-gates",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"encoding_type": "not-real"},
        )
        assert r.status_code == 400


def test_capabilities_requires_api_key():
    r = client.get("/api/internal/v1/quantum/capabilities")
    assert r.status_code == 401


def test_capabilities_returns_real_adapter_result():
    fake_caps = {"encodings": [], "live_hardware_execution_exists": False}
    with patch("app.main.get_capabilities", return_value=fake_caps):
        r = client.get(
            "/api/internal/v1/quantum/capabilities",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
        )
        assert r.status_code == 200
        assert r.json() == fake_caps


def test_transpile_requires_api_key():
    r = client.post("/api/internal/v1/quantum/transpile", json={"encoding_type": "angle"})
    assert r.status_code == 401


def test_research_summary_requires_api_key():
    r = client.get("/api/internal/v1/quantum/research-summary")
    assert r.status_code == 401


def test_research_summary_returns_real_adapter_result():
    fake_result = {"total_runs_found": 680, "groups": []}
    with patch("app.main.get_research_summary", return_value=fake_result):
        r = client.get("/api/internal/v1/quantum/research-summary", headers={"X-Internal-Api-Key": "dev-internal-key"})
        assert r.status_code == 200
        assert r.json() == fake_result


def test_classical_vs_quantum_report_requires_api_key():
    r = client.get("/api/internal/v1/quantum/classical-vs-quantum-report")
    assert r.status_code == 401


def test_seed_comparison_requires_api_key():
    r = client.get("/api/internal/v1/quantum/seed-comparison")
    assert r.status_code == 401


def test_project_embeddings_requires_api_key():
    r = client.post("/api/internal/v1/quantum/embeddings/project", json={"embeddings_path": "/x"})
    assert r.status_code == 401


def test_project_embeddings_rejects_missing_file():
    with patch("app.main.project_embeddings_to_2d", side_effect=m.EmbeddingProjectionError("no file")):
        r = client.post(
            "/api/internal/v1/quantum/embeddings/project",
            headers={"X-Internal-Api-Key": "dev-internal-key"},
            json={"embeddings_path": "/not/real.csv"},
        )
        assert r.status_code == 400


def test_regional_risk_requires_api_key():
    r = client.get("/api/internal/v1/sme/regional-risk")
    assert r.status_code == 401


def test_regional_risk_returns_real_adapter_result():
    fake_rows = [{"country": "Testland", "iso3": "TST", "geopolitical_risk": 0.5}]
    with patch("app.main.get_regional_risk_table", return_value=fake_rows):
        r = client.get("/api/internal/v1/sme/regional-risk", headers={"X-Internal-Api-Key": "dev-internal-key"})
        assert r.status_code == 200
        assert r.json() == {"regions": fake_rows}


def test_regional_risk_rejects_missing_file():
    with patch("app.main.get_regional_risk_table", side_effect=m.SmeAdapterError("no file")):
        r = client.get("/api/internal/v1/sme/regional-risk", headers={"X-Internal-Api-Key": "dev-internal-key"})
        assert r.status_code == 400

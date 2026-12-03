import json
import os
import tempfile
from unittest.mock import patch

from app.adapters import quantum_research_adapter as qra


def test_get_research_summary_aggregates_real_files_on_disk():
    result = qra.get_research_summary()
    assert result["total_runs_found"] >= 0
    for group in result["groups"]:
        assert group["run_count"] > 0
        assert "encoding" in group


def test_list_historical_runs_returns_real_per_run_records():
    runs = qra.list_historical_runs(limit=5)
    assert len(runs) <= 5
    if runs:
        assert "run_id" in runs[0]


def test_get_classical_vs_quantum_report_reads_the_real_csv():
    result = qra.get_classical_vs_quantum_report()
    assert "rows" in result
    if result["rows"]:
        assert "encoder" in result["rows"][0]
        assert "effect_size_value" in result["rows"][0]


def test_get_research_summary_handles_no_files_found_honestly():
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(qra, "RESOURCE_SUMMARY_GLOB", os.path.join(tmp, "*", "nope.json")):
            result = qra.get_research_summary()
            assert result["total_runs_found"] == 0
            assert result["groups"] == []


def test_load_resource_summaries_skips_unreadable_files_without_crashing():
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = os.path.join(tmp, "run1")
        os.makedirs(run_dir)
        with open(os.path.join(run_dir, "quantum_resource_summary.json"), "w") as f:
            f.write("not valid json{{{")
        with patch.object(qra, "RESOURCE_SUMMARY_GLOB", os.path.join(tmp, "*", "quantum_resource_summary.json")):
            result = qra.get_research_summary()
            assert result["total_runs_found"] == 0


def test_load_resource_summaries_reads_a_real_shaped_file():
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = os.path.join(tmp, "20260101T000000Z_test_seed1")
        os.makedirs(run_dir)
        with open(os.path.join(run_dir, "quantum_resource_summary.json"), "w") as f:
            json.dump({"qubits": 6, "total_trainable_parameters": 89, "encoding": "angle", "backend": "default.qubit"}, f)
        with patch.object(qra, "RESOURCE_SUMMARY_GLOB", os.path.join(tmp, "*", "quantum_resource_summary.json")):
            result = qra.get_research_summary()
            assert result["total_runs_found"] == 1
            assert result["groups"][0]["encoding"] == "angle"
            assert result["groups"][0]["qubits_min"] == 6

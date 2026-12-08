import os
import tempfile

import pytest

import app.adapters.benchmark_adapter as benchmark_adapter_module
from app.adapters.benchmark_adapter import BenchmarkPromotionError, promote_dataset_to_benchmark
from app.adapters.dataset_adapter import generate_dataset


def _generate_real_dataset(tmp_dir: str) -> str:
    """Uses the real, unmodified dataset-generation pipeline (same one the
    platform's own "Synthetic Generator" page uses) to produce a genuine
    dataset directory to promote in these tests."""
    output_dir = os.path.join(tmp_dir, "generated-ds")
    generate_dataset(config_name="base.yaml", seed=7, output_dir=output_dir, on_progress=lambda *_: None)
    return output_dir


def test_promote_dataset_to_benchmark_produces_real_splits_and_metadata():
    with tempfile.TemporaryDirectory() as tmp:
        dataset_dir = _generate_real_dataset(tmp)
        benchmark_root = os.path.join(tmp, "benchmark-root")
        original_root = benchmark_adapter_module.BENCHMARK_ROOT
        benchmark_adapter_module.BENCHMARK_ROOT = benchmark_root
        try:
            result = benchmark_adapter_module.promote_dataset_to_benchmark(dataset_dir, "promoted-test-1")

            assert result["benchmark_id"] == "promoted-test-1"
            assert result["num_nodes"] > 0
            assert result["num_edges"] > 0

            dst = os.path.join(benchmark_root, "promoted-test-1")
            assert os.path.isdir(os.path.join(dst, "graph"))
            # All three are REQUIRED by modeling/data.py's REQUIRED_SPLIT_FILES
            # regardless of whether this dataset has any events -- a real bug
            # (found via live browser verification: training against a
            # promoted zero-event dataset failed with "missing required split
            # file(s)") that scripts/build_benchmark.py's own `if events:`
            # guard would also hit, were it used the same way.
            assert os.path.isfile(os.path.join(dst, "splits", "temporal_split.csv"))
            assert os.path.isfile(os.path.join(dst, "splits", "scenario_split.csv"))
            assert os.path.isfile(os.path.join(dst, "splits", "severity_split.csv"))
            assert os.path.isfile(os.path.join(dst, "metadata", "dataset_info.json"))
        finally:
            benchmark_adapter_module.BENCHMARK_ROOT = original_root


def test_promote_dataset_to_benchmark_rejects_unsafe_benchmark_id():
    with tempfile.TemporaryDirectory() as tmp:
        dataset_dir = _generate_real_dataset(tmp)
        with pytest.raises(BenchmarkPromotionError):
            promote_dataset_to_benchmark(dataset_dir, "../../etc/evil")


def test_promote_dataset_to_benchmark_rejects_missing_dataset_dir():
    with pytest.raises(BenchmarkPromotionError):
        promote_dataset_to_benchmark("/not/a/real/path", "whatever")


def test_promote_dataset_to_benchmark_rejects_dir_without_graph_artifact():
    with tempfile.TemporaryDirectory() as tmp:
        empty_dir = os.path.join(tmp, "not-a-dataset")
        os.makedirs(empty_dir)
        with pytest.raises(BenchmarkPromotionError):
            promote_dataset_to_benchmark(empty_dir, "whatever")

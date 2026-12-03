import os
import tempfile

import pytest

from app.adapters.dataset_adapter import generate_dataset, resolve_config_path


def test_resolve_config_path_rejects_unknown_name():
    with pytest.raises(ValueError):
        resolve_config_path("../../etc/passwd")


def test_resolve_config_path_resolves_allowed_name():
    path = resolve_config_path("base.yaml")
    assert path.endswith("base.yaml")
    assert os.path.isfile(path)


def test_generate_dataset_end_to_end_against_real_pipeline():
    """Exercises the real scm_dataset generator/simulation/labels/export
    pipeline (not mocked) with a small, fast seed — this is the adapter's
    main value: proving the existing research code is genuinely callable
    as a function, not just importable.
    """
    progress_calls = []

    with tempfile.TemporaryDirectory() as tmp:
        result = generate_dataset(
            config_name="base.yaml",
            seed=123,
            output_dir=tmp,
            on_progress=lambda pct, msg: progress_calls.append((pct, msg)),
        )

        assert result["seed"] == 123
        assert result["node_count"] > 0
        assert result["edge_count"] > 0
        assert "validation_report" in result
        assert set(result["validation_report"].keys()) >= {
            "severity_monotonicity", "geographic_isolation", "single_source_concentration",
        }

        for sub in ("graph", "operations", "events", "labels"):
            assert os.path.isdir(os.path.join(tmp, sub)), f"missing {sub}/ artifact directory"

    assert progress_calls[0][0] == 5
    assert progress_calls[-1][0] == 100

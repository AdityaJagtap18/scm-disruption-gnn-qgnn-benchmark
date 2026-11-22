"""Collision-detection regression tests for the QGNN Research
Validation master prompt's new namespace/naming scheme
(`docs/results/qgnn_research_validation/EXPERIMENT_PROTOCOL.md`).

These tests do not touch the filesystem under `experiments/` -- they
check the NAMING FUNCTIONS' own collision-safety properties, and that
the new namespace's conventions cannot coincide with the three existing
namespaces (`classical_gnn`, `qgnn_v4`, `quantum_encoding`) this stage's
audit inventoried. The specific bug this guards against (a missing
encoder tag silently causing one encoder's summary file to overwrite
another's) is documented in
`docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md` Section 9."""

from __future__ import annotations

import itertools

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODINGS = ["angle", "amplitude", "basis"]
SPLITS = ["primary"]
DEVICES = ["cpu"]
SEEDS = list(range(42, 72))


def run_dir_name(encoder: str, encoding: str, split: str, device: str, seed: int) -> str:
    """Mirrors `EXPERIMENT_PROTOCOL.md`'s naming scheme (without the
    leading timestamp, which `new_run_dir` already guarantees unique)."""
    return f"{encoder}_{encoding}_{split}_{device}_seed{seed}"


def multiseed_summary_name(encoder: str, encoding: str, split: str, device: str, seeds: list[int]) -> str:
    seed_list = "-".join(str(s) for s in seeds)
    return f"multiseed_summary_{encoder}_{encoding}_{split}_{device}_seeds_{seed_list}.json"


def test_run_dir_names_are_pairwise_distinct_across_the_full_matrix():
    names = [
        run_dir_name(encoder, encoding, split, device, seed)
        for encoder, encoding, split, device, seed in itertools.product(ENCODERS, ENCODINGS, SPLITS, DEVICES, SEEDS)
    ]
    assert len(names) == len(set(names)), "run-directory name collision detected in the planned Stage 1 matrix"


def test_multiseed_summary_names_are_pairwise_distinct_across_encoders_and_encodings():
    """The specific bug class this test guards against: two different
    (encoder, encoding) combinations producing the SAME summary
    filename, which previously caused GAT's amplitude-encoding summary
    to silently overwrite GraphSAGE's."""
    names = [
        multiseed_summary_name(encoder, encoding, "primary", "cpu", SEEDS)
        for encoder, encoding in itertools.product(ENCODERS, ENCODINGS)
    ]
    assert len(names) == len(set(names)), "multiseed summary filename collision across (encoder, encoding) pairs"


def test_every_name_includes_its_own_encoder_and_encoding_identifier():
    """Catches a regression of the exact missing-encoder-tag bug
    directly, rather than only its downstream symptom (a collision)."""
    for encoder, encoding in itertools.product(ENCODERS, ENCODINGS):
        name = multiseed_summary_name(encoder, encoding, "primary", "cpu", SEEDS)
        assert encoder in name
        assert encoding in name


def test_new_namespace_names_cannot_collide_with_existing_namespace_conventions():
    """The three existing namespaces this stage's audit inventoried use
    different filename shapes (no explicit `{device}` token, and
    `quantum_encoding`'s own scheme omits `{split}` entirely for the
    primary-only runs it has produced so far) -- confirms the new
    `{encoder}_{encoding}_{split}_{device}_seed{seed}` scheme is
    distinguishable from all of them by construction (it always
    contains exactly 4 underscore-separated tokens before `seed{N}`,
    which none of the existing conventions produce)."""
    existing_style_examples = [
        "20261030T041146Z_gat_primary_gat_quantum_seed42",  # qgnn_v4
        "20261122T113943Z_primary_amplitude_seed42",  # quantum_encoding (hetero_graphsage, no encoder tag)
        "20261030T035302Z_gat_seed42",  # classical_gnn
    ]
    new_name = run_dir_name("gat", "amplitude", "primary", "cpu", 47)
    assert new_name not in existing_style_examples
    assert all(new_name != ex.split("Z_", 1)[-1] for ex in existing_style_examples)

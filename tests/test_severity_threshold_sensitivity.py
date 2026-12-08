"""Phase 11 Workstream B: confirms (and guards against future silent
change in) the finding that `scm_v1_black_swan_seed43`'s severity-split
period assignment is identical across train_max_severity in {2, 3, 4} --
a consequence of a real gap in this dataset's actual event severities
(clustered at {1, 2} and {5}; nothing at 3 or 4). Read-only: does not
regenerate any on-disk split file or touch any label."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scm_dataset.benchmark.splits import severity_split
from scm_dataset.schema.events import Event, EventType

REPO_ROOT = Path(__file__).resolve().parents[1]
DATASET_ID = "scm_v1_black_swan_seed43"
BENCHMARK_DIR = REPO_ROOT / "data" / "benchmark" / DATASET_ID
HORIZON_PERIODS = 104

requires_dataset = pytest.mark.skipif(
    not BENCHMARK_DIR.exists(), reason=f"data/benchmark/{DATASET_ID} not present on disk"
)


def _load_events() -> list[Event]:
    df = pd.read_csv(BENCHMARK_DIR / "events" / "events.csv")
    return [
        Event(
            event_id=r["event_id"], event_type=EventType(r["event_type"]), start_time=int(r["start_time"]),
            duration=int(r["duration"]), severity=int(r["severity"]),
            probability_regime=r.get("probability_regime", 1.0),
            affected_regions=[], affected_suppliers=[], affected_plants=[],
            capacity_reduction_fraction=0.0, lead_time_increase_fraction=0.0,
            recovery_delay=int(r["recovery_delay"]), recovery_periods=int(r["recovery_periods"]),
            cascade_mechanism=r.get("cascade_mechanism", ""),
        )
        for _, r in df.iterrows()
    ]


@requires_dataset
def test_severity_split_t3_matches_on_disk_file_exactly():
    """Validates the reconstruction methodology itself before trusting
    T=2/T=4's results below."""
    on_disk = pd.read_csv(BENCHMARK_DIR / "splits" / "severity_split.csv")
    reconstructed = severity_split(HORIZON_PERIODS, _load_events(), train_max_severity=3)
    merged = on_disk.merge(reconstructed, on="time", suffixes=("_disk", "_reconstructed"))
    assert (merged["split_disk"] == merged["split_reconstructed"]).all()


@requires_dataset
def test_severity_thresholds_2_3_4_produce_identical_period_split():
    """This dataset's events have severities {1, 1, 2, 2, 2, 5} -- a real
    gap at 3 and 4 means no event's own severity sits in (2, 4], so no
    period's train/test assignment can change across this threshold
    range. If this ever fails, the dataset's events.csv changed and
    Phase 11's Workstream B finding needs re-deriving, not silently
    assuming it still holds."""
    events = _load_events()
    event_severities = sorted(e.severity for e in events)
    assert 3 not in event_severities and 4 not in event_severities, (
        "an event now has severity 3 or 4 -- the threshold-insensitivity finding no longer applies unchanged"
    )

    result_t2 = severity_split(HORIZON_PERIODS, events, train_max_severity=2)
    result_t3 = severity_split(HORIZON_PERIODS, events, train_max_severity=3)
    result_t4 = severity_split(HORIZON_PERIODS, events, train_max_severity=4)

    assert (result_t2["split"] == result_t3["split"]).all()
    assert (result_t3["split"] == result_t4["split"]).all()


@requires_dataset
def test_per_event_train_test_coverage_identical_across_thresholds():
    events = _load_events()

    def coverage_table(train_max_severity: int) -> dict:
        result = severity_split(HORIZON_PERIODS, events, train_max_severity=train_max_severity)
        test_periods = set(result.loc[result["split"] == "test", "time"])
        table = {}
        for e in events:
            start = e.start_time
            end = e.start_time + e.duration + e.recovery_delay + e.recovery_periods
            active = set(range(max(0, start), min(end, HORIZON_PERIODS)))
            table[e.event_id] = len(active & test_periods)
        return table

    t2, t3, t4 = coverage_table(2), coverage_table(3), coverage_table(4)
    assert t2 == t3 == t4
    # exactly 4 of the 6 events have at least one period overlapping test,
    # at every threshold tested
    assert sum(1 for v in t3.values() if v > 0) == 4

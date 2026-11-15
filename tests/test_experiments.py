import os

import pytest

from obri.experiments import Backlog, ExperimentRegistry, Scorecard
from obri.experiments.backlog import _DEFAULT as _BACKLOG_PATH
from obri.experiments.scorecard import SCORECARD_CATEGORIES


def test_registry_run_lifecycle(tmp_path):
    reg = ExperimentRegistry(root=str(tmp_path))
    with reg.run("V-001", title="smoke", seed=3, params={"n": 10}) as run:
        reg.log_metric(run, "accuracy", 0.9)
        p = reg.add_artifact(run, "trace.txt")
        with open(p, "w") as fh:
            fh.write("hello")
    loaded = reg.load(run.run_id)
    assert loaded.status == "completed"
    assert loaded.metrics["accuracy"] == 0.9
    assert loaded.wall_seconds is not None
    assert "trace.txt" in loaded.artifacts
    assert loaded.hardware  # telemetry captured


def test_registry_records_failures_as_first_class(tmp_path):
    reg = ExperimentRegistry(root=str(tmp_path))
    with pytest.raises(ValueError):
        with reg.run("V-010", title="boom") as run:
            raise ValueError("intentional")
    loaded = reg.load(run.run_id)
    assert loaded.status == "failed"
    assert "intentional" in loaded.error


def test_registry_list_runs_filters(tmp_path):
    reg = ExperimentRegistry(root=str(tmp_path))
    with reg.run("V-001"):
        pass
    with reg.run("V-002"):
        pass
    assert len(reg.list_runs()) == 2
    assert len(reg.list_runs("V-001")) == 1


def test_scorecard_coverage_and_render():
    card = Scorecard()
    card.record("engineering", "graph_load_time_s", 0.12)
    card.record("embodiment", "task_completion", 0.8, note="toy")
    cov = card.coverage()
    assert cov["engineering"] == "1/6"
    md = card.to_markdown()
    assert "graph_load_time_s" in md
    assert "_not measured_" in md  # unmeasured metrics surfaced


def test_scorecard_rejects_unknown_category():
    with pytest.raises(KeyError):
        Scorecard().record("telepathy", "vibes", 1.0)


def test_scorecard_rejects_unknown_validation_target():
    with pytest.raises(ValueError):
        Scorecard().record("scientific", "replication_accuracy", 0.9,
                           validated_against="wishful_thinking")


def test_scorecard_flags_absence_of_biological_validation():
    card = Scorecard()
    card.record("scientific", "replication_accuracy", 0.979,
                validated_against="reference_simulation")
    assert card.biological_agreement_measured() is False
    md = card.to_markdown()
    assert "NO metric" in md and "reference" in md
    assert "vs reference_simulation" in md  # tag rendered on the metric


def test_scorecard_recognizes_biological_validation():
    card = Scorecard()
    card.record("scientific", "neural_response_agreement", 0.4,
                validated_against="biological_recording")
    assert card.biological_agreement_measured() is True
    assert "at least one metric is validated against a living organism" \
        in card.to_markdown()


@pytest.mark.skipif(
    not os.path.exists(os.path.abspath(_BACKLOG_PATH)),
    reason="internal planning backlog.yaml not shipped in the public release",
)
def test_backlog_items():
    bl = Backlog.load()
    assert len(bl) >= 20
    assert bl.get("V-015").priority == "P1"
    assert bl.get("V-021").gate == "G-N1"   # Track B organelles item
    p0 = {it.id for it in bl.by_priority("P0")}
    assert {"V-001", "V-002", "V-010", "V-011", "V-018"} <= p0


def test_all_scorecard_categories_nonempty_spec():
    for cat, metrics in SCORECARD_CATEGORIES.items():
        assert metrics, f"category {cat} has no metrics"

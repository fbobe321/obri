"""The runtime guards: leakage guard (passes clean / refuses leaky), exactly-once held
scoring, observation-checksum binding, and the paired-bootstrap CI machinery."""
import numpy as np
import pytest

from harness import (ExactlyOnceError, FixedObservations, HeldScorer, IntegrityError,
                     LeakageError, ValidationHarness, paired_bootstrap_ci, paired_delta)
import fixtures


def _silent(*a, **k):
    pass


def test_leakage_guard_passes_on_compliant_builder():
    m, obs, arms, _n = fixtures.build_experiment(seed=0, signal=True, k=3)
    h = ValidationHarness(m, obs, log=_silent)
    g = h.run_leakage_guard(fixtures._gain_from_train)
    assert g["train_objective_bit_identical_under_held_corruption"]


def test_leakage_guard_refuses_leaky_builder():
    m, obs, arms, _n = fixtures.build_experiment(seed=0, signal=True, k=3)
    h = ValidationHarness(m, obs, log=_silent)
    with pytest.raises(LeakageError):
        h.run_leakage_guard(fixtures.leaky_make_targets)   # reads held -> caught


def test_exactly_once_refuses_second_differing_held_score():
    s = HeldScorer()
    s.score("M", {"g": 1.0}, {"x": 0.9, "y": 0.8})
    # identical re-score is idempotent (crash/resume)
    s.score("M", {"g": 1.0}, {"x": 0.9, "y": 0.8})
    with pytest.raises(ExactlyOnceError):
        s.score("M", {"g": 1.0}, {"x": 0.95, "y": 0.8})    # tuning on held -> refused


def test_observations_checksum_must_match_manifest():
    m, obs, _a, _n = fixtures.build_experiment(seed=0, signal=True, k=3)
    tampered = FixedObservations({**obs.subset(obs.ids()), "s000": [0.0] * fixtures.R},
                                 name=obs.name)
    with pytest.raises(IntegrityError):
        ValidationHarness(m, tampered, log=_silent)        # checksum != manifest's


def test_paired_bootstrap_ci_excludes_zero_for_clear_signal():
    model = {f"s{i}": 0.9 for i in range(10)}
    base = {f"s{i}": 0.4 for i in range(10)}
    out = paired_bootstrap_ci(model, base, nboot=500)
    assert out["delta"] > 0 and out["excl0"]
    assert abs(paired_delta(model, base) - 0.5) < 1e-9


def test_paired_bootstrap_ci_includes_zero_for_no_difference():
    rng = np.random.default_rng(0)
    model = {f"s{i}": float(rng.normal()) for i in range(30)}
    base = dict(model)                                    # identical -> delta 0
    out = paired_bootstrap_ci(model, base, nboot=500)
    assert not out["excl0"]

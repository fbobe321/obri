"""End-to-end: the harness DETECTS a planted signal (GO + review hook fires) and correctly
returns NO-GO on a no-signal world (a null is a valid outcome). Proves the whole pipeline —
leakage guard + train-only fit + exactly-once held score + matched null + decision + review —
works, while every record is loudly flagged SYNTHETIC (not biological evidence)."""
import schema  # noqa: F401
from harness import ValidationHarness
import fixtures


def _silent(*a, **k):
    pass


def test_planted_signal_fires_go_and_review_hook():
    m, obs, arms, nulls = fixtures.build_experiment(seed=0, signal=True, k=40)
    fired = []
    h = ValidationHarness(m, obs, review_hook=lambda rec: fired.append(rec), log=_silent)
    rec = h.run(arms, nulls)

    assert rec.synthetic is True                       # NOT biology
    assert rec.ci_excludes_0 is True
    assert rec.benchmark.primary.delta_mean > 0.2      # model_true_sign >> baseline_wrong_sign
    assert rec.p_decisive_null is not None and rec.p_decisive_null <= 0.05
    assert rec.decision.startswith("GO")
    # a consequential positive must route to independent review and NOT self-promote
    assert rec.requires_independent_review is True
    assert "INDEPENDENT ADVERSARIAL REVIEW" in rec.review_reason
    assert len(fired) == 1 and fired[0] is rec
    assert rec.manifest_verified is True


def test_no_signal_returns_no_go():
    m, obs, arms, nulls = fixtures.build_experiment(seed=0, signal=False, k=40)
    fired = []
    h = ValidationHarness(m, obs, review_hook=lambda rec: fired.append(rec), log=_silent)
    rec = h.run(arms, nulls)
    assert rec.decision == "NO-GO"
    assert rec.requires_independent_review is False
    assert len(fired) == 0                              # no review hook on a null


def test_record_serializes_through_wp_c_schema():
    m, obs, arms, nulls = fixtures.build_experiment(seed=0, signal=True, k=10)
    rec = ValidationHarness(m, obs, log=_silent).run(arms, nulls)
    d = rec.to_dict()
    # WP-C honesty block serializes `not_` -> `not`
    assert "not" in d["benchmark"]["honesty"]
    assert d["benchmark"]["nulls"][0]["name"] == "flip_matched"
    assert d["compute"]["arm_free_params"]["model_true_sign"] == 1
    assert d["manifest_checksum"] == m.checksum

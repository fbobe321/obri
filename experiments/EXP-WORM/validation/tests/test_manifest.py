"""Manifest = the design contract. These prove the three failure modes are HARD TO COMMIT:
train/held bleed, matched-control absence, and model-selection (endpoint-on-train), plus
immutability + tamper detection + capacity-confound refusal."""
import dataclasses

import pytest

from manifest import (ComputeBudget, DecisionRule, Endpoint, ExperimentManifest, ManifestError,
                      ModelArm, NullSpec)
import fixtures


def _ok_kwargs():
    m, obs, _a, _n = fixtures.build_experiment(seed=1, signal=True, k=5)
    # reuse a known-good manifest's components to mutate one thing at a time
    return dict(
        experiment_id="T", protocol_version="t/1", synthetic=True,
        arms=(ModelArm("B", "baseline", free_param_names=("g",)),
              ModelArm("M", "model", free_param_names=("g",))),
        observations_name="o", observations_checksum=obs.checksum,
        train_ids=("a", "b", "c"), held_ids=("x", "y"),
        nulls=(NullSpec("fm", "flip_matched", 5),),
        endpoint=Endpoint("metric", "participation_classification"),
        decision_rule=DecisionRule("M", "B", "fm"),
        compute_budget=ComputeBudget(max_free_params_per_arm=1))


def test_valid_manifest_seals_and_verifies():
    m = ExperimentManifest.build(**_ok_kwargs())
    assert m.checksum and m.verify()
    assert m.synthetic is True


def test_sealed_manifest_is_immutable():
    m = ExperimentManifest.build(**_ok_kwargs())
    with pytest.raises(dataclasses.FrozenInstanceError):
        m.experiment_id = "hacked"           # frozen dataclass blocks ordinary writes


def test_tamper_is_caught_by_verify():
    m = ExperimentManifest.build(**_ok_kwargs())
    object.__setattr__(m, "train_ids", ("a", "b"))   # determined bypass of frozen
    assert not m.verify()                             # recomputed checksum != stored


def test_train_held_overlap_refused():
    kw = _ok_kwargs()
    kw["train_ids"] = ("a", "b", "x")                # 'x' is also held -> leakage
    with pytest.raises(ManifestError):
        ExperimentManifest.build(**kw)


def test_missing_matched_null_refused():
    kw = _ok_kwargs()
    kw["nulls"] = (NullSpec("plain0", "plain", 5),)  # only an UNMATCHED null
    kw["decision_rule"] = DecisionRule("M", "B", "plain0")
    with pytest.raises(ManifestError):
        ExperimentManifest.build(**kw)


def test_decisive_null_must_be_matched():
    kw = _ok_kwargs()
    kw["nulls"] = (NullSpec("fm", "flip_matched", 5), NullSpec("pl", "plain", 5))
    kw["decision_rule"] = DecisionRule("M", "B", "pl")   # decisive null is UNMATCHED
    with pytest.raises(ManifestError):
        ExperimentManifest.build(**kw)


def test_endpoint_scored_on_train_refused():
    kw = _ok_kwargs()
    kw["endpoint"] = Endpoint("metric", "participation_classification", scored_on="train")
    with pytest.raises(ManifestError):
        ExperimentManifest.build(**kw)


def test_capacity_confound_refused():
    kw = _ok_kwargs()
    kw["arms"] = (ModelArm("B", "baseline", free_param_names=("g",)),
                  ModelArm("M", "model", free_param_names=("g", "extra")))  # unequal DOF
    kw["compute_budget"] = ComputeBudget(max_free_params_per_arm=2)
    with pytest.raises(ManifestError):
        ExperimentManifest.build(**kw)

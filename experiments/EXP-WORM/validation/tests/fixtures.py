"""SYNTHETIC fixtures for the WP-F harness self-tests.

!!! THESE ARE NOT BIOLOGICAL EVIDENCE !!!  Every manifest built here is flagged synthetic=True.
The world is a toy "sign-agreement" task that lets us PLANT a known signal / a known leak and
check the harness detects (or refuses) it. It intentionally mirrors C1's shape (a signed-subset
endpoint, a matched flip-null, a baseline arm that is the status-quo assumption) WITHOUT using
any real data.

Toy world
---------
R responders carry a fixed true sign pattern S_true in {+1,-1}. Each SOURCE i emits a measured
signed vector y_i = a_i * S_true + noise (a_i > 0). The endpoint, per held source, is sign
AGREEMENT between a model's predicted sign pattern and sign(y_i):
  * model arm      uses S_true           -> agreement ~ 1.0
  * baseline arm   uses S_base (wrong)   -> agreement ~ 0.5 (status-quo null-ish)
  * matched nulls  use a marginal-preserving permutation of S_true -> agreement ~ 0.5
A planted-signal world therefore yields a large positive held delta that beats the matched null
(GO). A no-signal world (y independent of S_true) yields delta ~ 0 (NO-GO). The "gain" g is a
train-only fitted scalar, present so the leakage guard + complexity accounting have something to
chew on (both arms declare the SAME single free param g -> no capacity confound).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))

from manifest import (ComputeBudget, DecisionRule, Endpoint, ExperimentManifest, ModelArm,
                      NullSpec)
from harness import ArmPlan, FixedObservations, NullPlan

R = 40                     # responders
N_SRC = 30                 # sources
N_HELD = 8


def _world(seed: int, signal: bool = True):
    rng = np.random.default_rng(seed)
    S_true = rng.choice([-1.0, 1.0], size=R)
    S_base = S_true.copy()
    S_base[: R // 2] *= -1          # baseline = half-wrong fixed pattern (status-quo-ish)
    ids = [f"s{i:03d}" for i in range(N_SRC)]
    values = {}
    for i in ids:
        a_i = float(rng.uniform(0.5, 1.5))
        noise = 0.05 * rng.standard_normal(R)
        if signal:
            y = a_i * S_true + noise
        else:
            y = a_i * rng.choice([-1.0, 1.0], size=R) + noise   # no shared sign structure
        values[i] = [float(v) for v in y]
    held = ids[-N_HELD:]
    train = ids[:-N_HELD]
    return dict(S_true=S_true, S_base=S_base, ids=ids, train=tuple(train),
                held=tuple(held), values=values)


def _gain_from_train(obs: FixedObservations, train_ids):
    """Train-ONLY gain estimate (the recommended safe accessor hides held rows)."""
    tv = obs.train_view(train_ids)
    mags = [float(np.mean(np.abs(tv.get(i)))) for i in train_ids]
    return {"g": float(np.mean(mags))}


def _agreement_metric(S_arm):
    def held_metric(params, held_obs):
        out = {}
        for sid, y in held_obs.items():
            y = np.asarray(y, float)
            pred_sign = np.sign(params["g"] * S_arm)
            agree = np.mean(np.sign(y) == pred_sign)
            out[sid] = float(agree)
        return out
    return held_metric


def _null_metric(S_true, seed_offset=1000):
    def null_held_metric(seed, held_obs):
        rng = np.random.default_rng(seed + seed_offset)
        S_null = rng.permutation(S_true.copy())    # marginal-preserving (matched flip-null)
        out = {}
        for sid, y in held_obs.items():
            y = np.asarray(y, float)
            out[sid] = float(np.mean(np.sign(y) == np.sign(S_null)))
        return out
    return null_held_metric


def build_experiment(seed: int = 0, signal: bool = True, k: int = 40):
    """Return (manifest, observations, arms, nulls) for a planted-signal (or no-signal) world."""
    w = _world(seed, signal=signal)
    obs = FixedObservations(w["values"], name="SYNTHETIC-sign-world")

    arms = {
        "baseline_wrong_sign": ArmPlan(
            name="baseline_wrong_sign", make_targets=_gain_from_train,
            fit=lambda t: t, held_metric=_agreement_metric(w["S_base"]),
            free_params=("g",)),
        "model_true_sign": ArmPlan(
            name="model_true_sign", make_targets=_gain_from_train,
            fit=lambda t: t, held_metric=_agreement_metric(w["S_true"]),
            free_params=("g",)),
    }
    nulls = [NullPlan(name="flip_matched", k=k,
                      null_held_metric=_null_metric(w["S_true"]))]

    manifest = ExperimentManifest.build(
        experiment_id=f"SYN-{'signal' if signal else 'null'}-{seed}",
        protocol_version="wp-f-selftest/1", synthetic=True,
        arms=(ModelArm(name="baseline_wrong_sign", role="baseline",
                       modules_on=("chemical",), free_param_names=("g",),
                       provenance="[SYNTHETIC] status-quo wrong-sign baseline"),
              ModelArm(name="model_true_sign", role="model",
                       modules_on=("chemical", "receptor_sign"), free_param_names=("g",),
                       provenance="[SYNTHETIC] planted true sign")),
        observations_name=obs.name, observations_checksum=obs.checksum,
        train_ids=w["train"], held_ids=w["held"],
        nulls=(NullSpec(name="flip_matched", kind="flip_matched", k=k,
                        description="marginal-preserving permutation of the sign pattern"),),
        endpoint=Endpoint(metric="sign_agreement", endpoint_type="participation_classification",
                          direction="greater", scored_on="held", chance_level=0.5),
        decision_rule=DecisionRule(model_arm="model_true_sign",
                                   baseline_arm="baseline_wrong_sign",
                                   decisive_null="flip_matched"),
        compute_budget=ComputeBudget(fit_method="train-only gain (CPU)",
                                     max_free_params_per_arm=1, device="cpu"),
        frozen_input_checksums=(("SYNTHETIC-sign-world", obs.checksum),),
    )
    return manifest, obs, arms, nulls


# -------- a deliberately LEAKY target-builder (reads held rows) for the refusal test -------- #
def leaky_make_targets(obs: FixedObservations, train_ids):
    """VIOLATES the contract: folds held rows into the train objective. The leakage guard must
    catch this (targets change when held rows are corrupted)."""
    all_mags = [float(np.mean(np.abs(obs.get(i)))) for i in obs.ids()]  # uses HELD too
    return {"g": float(np.mean(all_mags))}

"""EXP-BM-STAHL-GRADIENT -- runner for the OBRI-RC reproduce-the-negative task
`OBRI-RC-STAHL-GRADIENT` (PRD v2.2 Track E / §9.2 Challenge 5).

This runner is the INTEGRITY BRIDGE for a MODEL-FAILURE challenge. It:

  1. recomputes the FROZEN OBRI unified-rule appetitive gradient LIVE (reusing the EXP-BV01 scorer
     READ-ONLY), asserts `assert_frozen()` passes, and asserts the live slope == +0.03471 and the
     live gradient == the committed BV01 numbers -- so the frozen baseline is reproduced EXACTLY
     and is demonstrably the same broken rule (IMMUTABLE, PRD §11.2);
  2. cross-checks the task module's carried constants against the committed
     experiments/EXP-BV01/results_bv01.json and stahl_summary_target.json (BV01's outcome is
     unchanged; the Stahl target is faithful);
  3. recomputes the PL14 decoupled-sign (alpha=+0.25) gradient LIVE (reusing EXP-PL14 READ-ONLY) and
     asserts it matches the task module's carried PL14 constant -- the capacity-not-biological-support
     contrast;
  4. evaluates the shipped reference candidates (null / frozen-FAIL / PL14-capacity) through the
     StahlGradientTask and writes the machine-readable SCORECARD JSON + a VERSION MANIFEST.

Headline: the frozen OBRI rule FAILS Stahl's gamma1->gamma5 gradient (slope +0.0347) -- the
reproducible NEGATIVE, NOT a pass. No frozen-rule / BV01 / PL14 file is edited (all reused
READ-ONLY). `torch.set_num_threads(1)`.

Run: .venv/bin/python experiments/EXP-BM-STAHL-GRADIENT/run_stahl_gradient.py
"""
from __future__ import annotations

import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from functools import partial

import numpy as np
import torch

torch.set_num_threads(1)

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-BV01"),
          os.path.join(ROOT, "experiments", "EXP-PL14")):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl07 as P          # noqa: E402  READ-ONLY: build_subcompartment, _annotations, COMPARTMENTS
import run_bv01 as B          # noqa: E402  READ-ONLY: assert_frozen, gradient, AXIS, _slope, _sign
import run_pl14 as PL         # noqa: E402  READ-ONLY: score_mapping (decoupled-sign)
import mappings as M          # noqa: E402  READ-ONLY: map_decoupled_sign
from projectv.circuits.mushroom_body import (  # noqa: E402  READ-ONLY
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import PlasticityParams, baseline_gain_weights  # noqa: E402

from obri_rc import VERSION  # noqa: E402
from obri_rc import tasks_stahl_gradient as T  # noqa: E402

SCORECARD = os.path.join(_HERE, "scorecard_stahl_gradient.json")
MANIFEST = os.path.join(_HERE, "version_manifest.json")


def _live_frozen_gradient():
    """Recompute the FROZEN OBRI appetitive gradient LIVE (BV01 convention, READ-ONLY reuse)."""
    B.assert_frozen()
    circ = extract_circuit()
    ann = P._annotations()
    subs = {n: P.build_subcompartment(circ, ann, n) for n in B.AXIS}
    helper = MBModel(circ, MBParams(seed=0))
    kc_full = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))
    params = PlasticityParams(seed=0)
    pooled = np.concatenate([baseline_gain_weights(s["W_km"])[1].ravel() for s in subs.values()])
    pooled = pooled[pooled > 0]
    ref = params.ca_gain * params.tau_ca * params.ca_ref_activity * pooled
    gtheta = params.theta_mult * float(np.median(ref))
    gwidth = max(1e-9, params.sign_width_mult *
                 float(np.quantile(ref, 0.75) - np.quantile(ref, 0.25)))
    theta = (gtheta, gwidth)
    grad = B.gradient(subs, kc_full, params, theta, "unified", +1.0)
    slope = B._slope([1, 2, 3, 4, 5], grad)
    # bootstrap over odor draws -> P(slope<0) (the BV01 Q3 uncertainty)
    boot = []
    for s in range(1, 13):
        kc_s = helper.kc_code(make_odor(circ.n_pn, 40, seed=s))
        boot.append(B._slope([1, 2, 3, 4, 5], B.gradient(subs, kc_s, params, theta, "unified", +1.0)))
    boot = np.array(boot)
    return (grad, float(slope), float(np.mean(boot < 0)),
            [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))], subs, kc_full, params)


def _live_decoupled_gradient():
    """Recompute the PL14 decoupled-sign (alpha=+0.25) gradient LIVE (READ-ONLY reuse of EXP-PL14).
    Rebuilds the compartments with the KC-cell-type + axis_pos fields that PL14.score_mapping needs."""
    circ = extract_circuit()
    ann = P._annotations()
    subs2 = {}
    for n in B.AXIS:
        sub = P.build_subcompartment(circ, ann, n)
        kc_ids = circ.kc_ids[sub["kc_sel"]]
        sub["kc_types"] = ann.reindex(kc_ids)["cell_type"].astype(str).to_numpy()
        sub["axis_pos"] = P.COMPARTMENTS[n]["axis_pos"]
        subs2[n] = sub
    helper = MBModel(circ, MBParams(seed=0))
    kc2 = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))
    r = PL.score_mapping(subs2, kc2, PlasticityParams(seed=0),
                         partial(M.map_decoupled_sign, alpha=T.PL14_DECOUPLED_ALPHA))
    return r["gradient"], r["slope"], r["monotone_decreasing"]


def main():
    t0 = time.time()
    print("EXP-BM-STAHL-GRADIENT -- reproduce the confirmed BV01 negative as an OBRI-RC task\n")

    # 1. LIVE frozen reproduction (the integrity bridge) -------------------------------------
    grad, slope, p_neg, ci95, subs, kc_full, params = _live_frozen_gradient()
    print(f"[frozen-live] gradient={[round(x, 5) for x in grad]}  slope={slope:+.5f}  "
          f"P(slope<0)={p_neg:.2f}")
    assert np.allclose(grad, T.FROZEN_OBRI_GRADIENT, atol=2e-4), (
        f"FROZEN DRIFT: live gradient {grad} != committed {T.FROZEN_OBRI_GRADIENT}")
    assert abs(slope - T.FROZEN_OBRI_SLOPE) < 2e-4, (
        f"FROZEN DRIFT: live slope {slope:+.5f} != committed +{T.FROZEN_OBRI_SLOPE}")
    assert p_neg == 0.0, f"bootstrap P(slope<0) changed: {p_neg} (BV01 committed 0.00)"
    assert T.FROZEN_OBRI_SLOPE > 0 and T._sign(T.FROZEN_OBRI_SLOPE) != T.STAHL_TARGET["appetitive"]["slope_sign"], \
        "the frozen baseline must FAIL (positive slope vs required negative) -- this is a model-failure challenge"
    print("[frozen-live] OK -- reproduces BV01 EXACTLY (slope +0.03471); the FAILURE is the target.")

    # 2. cross-check carried constants vs committed BV01 JSON + Stahl summary target ---------
    with open(T.BV01_RESULTS) as f:
        bv01 = json.load(f)
    q3 = bv01["zero_shot_questions"]["q3_gradient"]
    assert abs(q3["model_slope"] - T.FROZEN_OBRI_SLOPE) < 1e-9, "task constant != committed BV01 slope"
    assert q3["model_slope_negative_fraction"] == T.FROZEN_OBRI_P_SLOPE_NEG, "P(slope<0) mismatch vs BV01"
    assert bv01["zero_shot_questions"]["q2_magnitude"]["model_mean_dg"] == T.FROZEN_OBRI_GRADIENT, \
        "task constant gradient != committed BV01 Q2"
    with open(T.BV01_SUMMARY_TARGET) as f:
        stahl = json.load(f)
    assert stahl["appetitive"]["slope_sign"] == T.STAHL_TARGET["appetitive"]["slope_sign"], "target slope_sign drift"
    assert stahl["appetitive"]["release_change_norm"] == T.STAHL_TARGET["appetitive"]["release_change_norm"], \
        "target norm drift vs committed stahl_summary_target.json"
    print("[cross-check] OK -- task constants match committed BV01 results + Stahl summary target.")

    # 3. LIVE PL14 decoupled-sign reproduction (capacity contrast) ---------------------------
    d_grad, d_slope, d_mono = _live_decoupled_gradient()
    print(f"[pl14-live]   decoupled alpha=+{T.PL14_DECOUPLED_ALPHA} gradient={d_grad}  "
          f"slope={d_slope:+.5f}  mono_dec={d_mono}")
    assert np.allclose(d_grad, T.PL14_DECOUPLED_GRADIENT, atol=2e-4), (
        f"PL14 drift: live decoupled gradient {d_grad} != committed {T.PL14_DECOUPLED_GRADIENT}")
    assert d_slope < 0 and d_mono, "PL14 decoupled must represent the negative monotone gradient (capacity)"
    print("[pl14-live]   OK -- decoupled map CAN represent the negative gradient (CAPACITY, not bio-support).")

    # 4. evaluate the shipped reference candidates through the task + write scorecard --------
    task = T.StahlGradientTask()
    cards = {}
    for cand in (T.NullGradientReconstructor(), T.FrozenOBRIReconstructor(),
                 T.PL14DecoupledReconstructor()):
        cards[cand.name] = task.evaluate(cand)

    frozen_card = cards[T.FrozenOBRIReconstructor().name]
    frozen_e1 = frozen_card["E1_output"]["candidate"]
    assert frozen_e1["reproduces_stahl_negative_gradient"] is False, "frozen candidate must FAIL (model-failure challenge)"
    assert abs(frozen_e1["slope"] - T.FROZEN_OBRI_SLOPE) < 2e-4
    ok_leak, leak_detail = task.leakage_check()
    assert ok_leak, leak_detail

    scorecard = {
        "experiment": "EXP-BM-STAHL-GRADIENT",
        "task_id": task.task_id,
        "title": task.title,
        "challenge_type": "reproduce-the-negative (MODEL FAILURE) -- the frozen baseline FAILS and stays broken",
        "live_reproduction": {
            "frozen_gradient": [round(x, 5) for x in grad], "frozen_slope": round(slope, 5),
            "frozen_p_slope_negative": p_neg, "frozen_slope_ci95": [round(x, 5) for x in ci95],
            "reproduces_bv01_exactly": True,
            "pl14_decoupled_gradient": d_grad, "pl14_decoupled_slope": round(d_slope, 5),
            "pl14_decoupled_monotone_decreasing": d_mono,
        },
        "frozen_baseline_immutable": "PRD §11.2 -- reused READ-ONLY; BV01 outcome unchanged",
        "scorecards": cards,
        "headline": (
            "MODEL-FAILURE challenge: the FROZEN OBRI rule FAILS Stahl's appetitive gamma1->gamma5 "
            "gradient (slope +0.0347, positive/non-monotone; P(slope<0)=0.00), reproducing the "
            "independently-confirmed BV01 negative EXACTLY. The PL14 decoupled-sign map CAN represent "
            "the gradient but only as CAPACITY (added axial DOF, NOT fit) -- NOT biological "
            "validation. The reproducible NEGATIVE is the target; this is NOT a pass."),
        "runtime_s": round(time.time() - t0, 2),
    }
    with open(SCORECARD, "w") as f:
        json.dump(scorecard, f, indent=2)

    manifest = {
        "benchmark_version": VERSION,
        "task_id": task.task_id,
        "task_version": T.TASK_VERSION,
        "dataset_version": T.DATASET_VERSION,
        "frozen_baseline": {
            "immutable": "PRD §11.2",
            "committed_gradient": T.FROZEN_OBRI_GRADIENT,
            "committed_slope": T.FROZEN_OBRI_SLOPE,
            "p_slope_negative": T.FROZEN_OBRI_P_SLOPE_NEG,
            "live_reproduces_committed": True,
            "source": "experiments/EXP-BV01/results_bv01.json (reused READ-ONLY)",
        },
        "pl14_contrast": {
            "decoupled_gradient": T.PL14_DECOUPLED_GRADIENT,
            "decoupled_slope": T.PL14_DECOUPLED_SLOPE, "alpha": T.PL14_DECOUPLED_ALPHA,
            "capacity_not_biological_support": True, "credited_as_validation": False,
            "source": "experiments/EXP-PL14 (reused READ-ONLY)",
        },
        "reused_read_only": [
            "experiments/EXP-BV01/{run_bv01,stahl_target,stahl_summary_target,results_bv01}",
            "experiments/EXP-PL14/{run_pl14,mappings}",
            "experiments/EXP-PL07/run_pl07", "experiments/EXP-PL09/unified_rule",
            "projectv/circuits/{mushroom_body,plastic_synapse}",
        ],
        "leakage_check": {"passed": ok_leak, "detail": leak_detail},
        "generated": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
    }
    with open(MANIFEST, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n[verdict] frozen candidate reproduces_stahl_negative_gradient = "
          f"{frozen_e1['reproduces_stahl_negative_gradient']} (MODEL FAILURE -- the target)")
    print(f"[ok] wrote {os.path.relpath(SCORECARD, ROOT)} + {os.path.relpath(MANIFEST, ROOT)} "
          f"in {scorecard['runtime_s']}s")
    return scorecard


if __name__ == "__main__":
    main()

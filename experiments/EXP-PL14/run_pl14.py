"""EXP-PL14 — do ALTERNATIVE structural->functional mappings reduce the Stahl gradient mismatch?

OBRI PRD v2.2 Program E (P0) · EXP-PL14. Investigates the modeling assumption that EM contact-count
sets BOTH functional synaptic efficacy (w0) AND plasticity-sign (via the Ca proxy) -- the root
cause BV01/PL13 localized for the Stahl gradient failure. Each alternative is a SIGN-SOURCE mapping
(see mappings.py) scored SEPARATELY with the FROZEN rule against the Stahl summary gradient, using
the BV01 scorer READ-ONLY. The FROZEN contact-count baseline is the IMMUTABLE reference and is
reported UNCHANGED (asserted to reproduce the committed BV01 gradient byte-close).

PREREGISTERED comparison (see docs/research/PL14_STRUCTURAL_FUNCTIONAL.md), decided BEFORE running:
  H0 (null)  : NO alternative sign-source removes the mismatch zero-shot (every contact-derived
               sign-source inherits the non-monotone [4,2,4,8,4] anatomy, so the gradient stays
               non-monotone / non-negative). Decoupling alone (uniform) only FLATTENS (slope ~0),
               which still does NOT match a NEGATIVE gradient.
  H1 (capacity): ONLY a mapping that DECOUPLES the sign from contacts AND supplies an INDEPENDENT
               monotone AXIAL structure can REPRESENT Stahl's negative monotone gradient -- at the
               cost of an added axial-DOF/assumption, which is NOT biological validation.

Scoring (per candidate, zero-shot, no fit to Stahl):
  * gradient = mean_dg along AXIS under UNIFORM appetitive conditioning (+1) -- the non-circular
    geometry (sign does not vary per compartment, so the gradient comes from the sign-source only).
  * slope (polyfit on axis_pos 1..5), slope_sign, monotone_decreasing, spearman vs Stahl norm.
  * reduces_mismatch := slope_sign matches Stahl (-1) AND monotone_decreasing. (removing the
    mismatch is NOT biological support -- stated in the JSON and the doc.)
  * representability := is the per-compartment sign DRIVER monotone-increasing prox->distal? Only
    then can ANY threshold model express a monotone-decreasing Delta_g gradient.

STRICT: frozen rule/baseline reused READ-ONLY (never edited); each candidate separate; theta/width
derived from each mapping's OWN pooled sign-source by the SAME frozen formula (NOT fit to Stahl);
no fitting Stahl = validation; removing-mismatch != biologically-supported. torch.set_num_threads(1).

Run: .venv/bin/python experiments/EXP-PL14/run_pl14.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from functools import partial

import numpy as np
import torch

torch.set_num_threads(1)

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-BV01"), _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl07 as P                      # noqa: E402  READ-ONLY: build_subcompartment, _annotations
import run_bv01 as B                      # noqa: E402  READ-ONLY: the BV01 scorer (assert_frozen, AXIS, N_PAIR, _slope, _sign)
from unified_rule import make_unified      # noqa: E402  the FROZEN unified rule
from projectv.circuits.mushroom_body import (  # noqa: E402  READ-ONLY
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402  READ-ONLY
from stahl_target import load_stahl_target, target_banner        # noqa: E402  READ-ONLY (BV01 interface)
import mappings as M                       # noqa: E402  the NEW alternative mappings (this experiment)

RESULTS = os.path.join(_HERE, "results_pl14.json")
AXIS = B.AXIS                              # ["gamma1pedc","gamma2","gamma3","gamma4","gamma5"]
N_PAIR = B.N_PAIR                          # 8 (same protocol as BV01)
TOL = 1e-6


# ---------------------------------------------------------------------------------------------
def derive_theta(pooled_sign, params):
    """Global crossover (theta,width) from a POOLED sign-source distribution, by the SAME formula
    the frozen MagnitudeDependentSynapse uses (median / IQR of the reference steady-state Ca). This
    is the frozen rule's own principled derivation applied to each mapping's scale -- NOT a fit to
    Stahl."""
    nz = np.asarray(pooled_sign, float)
    nz = nz[nz > 0]
    if nz.size == 0:
        return 0.0, 1e-9
    ref = params.ca_gain * params.tau_ca * params.ca_ref_activity * nz
    theta = params.theta_mult * float(np.median(ref))
    width = max(1e-9, params.sign_width_mult *
               float(np.quantile(ref, 0.75) - np.quantile(ref, 0.25)))
    return theta, width


def run_rule_mapping(sub, kc_full, params, theta, w0, bouton, sign):
    """One compartment run of the FROZEN unified rule under a chosen (w0, sign-source=bouton) map
    and a forced uniform valence ``sign``. Mirrors BV01.run_rule EXACTLY (same touch mask, da=ones,
    N_PAIR, override theta) but takes the mapping's (w0, bouton) instead of baseline_gain_weights."""
    rule = make_unified(w0, bouton, params)
    if theta is not None and hasattr(rule, "theta"):
        rule.theta, rule.sign_width = theta
    rule.set_receptor_mod(np.arange(rule.n_post), float(sign))
    kc_pre = kc_full[sub["kc_sel"]]
    da_vec = np.ones(rule.n_post)
    active_kc = kc_pre > 0
    touch = np.zeros_like(w0, dtype=bool)
    touch[active_kc, :] = True
    touch &= (w0 > 0)
    rule.reset()
    g0 = rule.gain().copy()
    post = kc_pre @ rule.weights()
    for _ in range(N_PAIR):
        rule.step(kc_pre, post, da_vec, dt=1.0)
        post = kc_pre @ rule.weights()
    dg = (rule.gain() - g0)[touch]
    return float(dg.mean()) if dg.size else 0.0


def driver_medians(subs, map_fn, params):
    """Per-compartment representative Ca DRIVER = ca_gain*tau_ca*ca_ref*median(sign-source over
    support). If this is monotone-INCREASING prox->distal, a monotone-DECREASING Delta_g gradient is
    representable by a threshold model; otherwise it is NOT (for ANY theta)."""
    out = []
    for n in AXIS:
        _, bouton = map_fn(subs[n]["W_km"], subs[n]["kc_types"], subs[n]["axis_pos"])
        nz = np.asarray(bouton, float)[np.asarray(subs[n]["W_km"], float) > 0]
        med = float(np.median(nz)) if nz.size else 0.0
        out.append(params.ca_gain * params.tau_ca * params.ca_ref_activity * med)
    return out


def score_mapping(subs, kc_full, params, map_fn):
    """Score ONE sign-source mapping: derive its global theta from its own pooled sign-source, run
    the uniform-appetitive gradient, and compute slope / monotonicity / representability."""
    per_w0_bouton = {n: map_fn(subs[n]["W_km"], subs[n]["kc_types"], subs[n]["axis_pos"])
                     for n in AXIS}
    pooled = np.concatenate([b.ravel()[b.ravel() > 0] for (_, b) in per_w0_bouton.values()]) \
        if any((b > 0).any() for (_, b) in per_w0_bouton.values()) else np.array([1.0])
    theta = derive_theta(pooled, params)
    grad = [run_rule_mapping(subs[n], kc_full, params, theta, *per_w0_bouton[n], +1.0)
            for n in AXIS]
    axis_pos = [subs[n]["axis_pos"] for n in AXIS]
    slope = B._slope(axis_pos, grad)
    mono_dec = all(grad[i] >= grad[i + 1] - 1e-9 for i in range(len(grad) - 1))
    drivers = driver_medians(subs, map_fn, params)
    driver_mono_inc = all(drivers[i] <= drivers[i + 1] + 1e-12 for i in range(len(drivers) - 1))
    # A monotone-DECREASING (negative) Delta_g gradient needs the Ca driver to be monotone-
    # increasing AND STRICTLY rising prox->distal. A flat/uniform driver (binary, alpha=0) is
    # vacuously "monotone" but can only produce a FLAT gradient, never a negative one.
    driver_strictly_inc = bool(driver_mono_inc and drivers[-1] > drivers[0] + 1e-9)
    return dict(
        gradient=[round(x, 5) for x in grad], slope=round(slope, 5),
        slope_sign=B._sign(slope), monotone_decreasing=bool(mono_dec),
        theta=round(theta[0], 5), width=round(theta[1], 5),
        driver_ca_by_axis=[round(x, 4) for x in drivers],
        driver_monotone_increasing=bool(driver_mono_inc),
        driver_strictly_increasing=driver_strictly_inc,
        monotone_negative_representable=driver_strictly_inc,
    )


# ---------------------------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("EXP-PL14 — alternative structural->functional mappings vs Stahl gradient (zero-shot)\n")

    frozen = B.assert_frozen()
    print("[frozen] unified-rule params asserted UNCHANGED (baseline IMMUTABLE §11.2).")

    target = load_stahl_target(prefer="auto")
    print("[target]", target_banner(target))
    tgt_slope_sign = int(target["appetitive"].get("slope_sign", -1))
    tgt_norm = list(target["appetitive"].get("release_change_norm",
                                             target["appetitive"]["release_change_sign"]))

    # ---- build compartments (READ-ONLY reuse of PL07) + attach KC cell types + axis_pos ----
    circ = extract_circuit()
    ann = P._annotations()
    subs = {}
    for n in AXIS:
        s = P.build_subcompartment(circ, ann, n)
        kc_ids = circ.kc_ids[s["kc_sel"]]
        s["kc_types"] = ann.reindex(kc_ids)["cell_type"].astype(str).to_numpy()
        s["axis_pos"] = P.COMPARTMENTS[n]["axis_pos"]
        subs[n] = s
    helper = MBModel(circ, MBParams(seed=0))
    kc_full = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))
    params = PlasticityParams(seed=0)
    bouton_med = [subs[n]["prov"]["bouton_stats"]["median_nonzero"] for n in AXIS]
    print(f"[anat] bouton medians by axis (NON-MONOTONE): {bouton_med}\n")

    # global anatomical reference for the per-compartment mapping (common cross-compartment scale)
    global_ref = max(subs[n]["prov"]["bouton_stats"]["median_nonzero"] for n in AXIS) or 1.0

    # =========================================================================================
    # (a) FROZEN REFERENCE — must reproduce the committed BV01 gradient (baseline unchanged).
    # =========================================================================================
    ref = score_mapping(subs, kc_full, params, M.map_contact_count)
    BV01_GRAD = [0.45413, 0.32079, 0.39119, 0.53112, 0.52251]   # committed results_bv01.json (Q2/Q3)
    reproduces = bool(np.allclose(ref["gradient"], BV01_GRAD, atol=2e-4)
                      and abs(ref["slope"] - 0.03471) < 2e-4)
    print(f"(a) contact_count  slope={ref['slope']:+.5f} grad={ref['gradient']} "
          f"-> reproduces committed BV01: {reproduces}")
    assert reproduces, ("FROZEN baseline drift: PL14 harness does not reproduce the committed BV01 "
                        f"gradient {BV01_GRAD} / slope +0.03471 (got {ref['gradient']} / "
                        f"{ref['slope']}). The frozen baseline must be reported UNCHANGED (§11.2).")

    # =========================================================================================
    # (b)-(d), (f): the OTHER contact-/connectivity-derived sign-sources (each SEPARATE).
    # =========================================================================================
    results = {"a_contact_count": ref}
    results["b_cell_type"] = score_mapping(subs, kc_full, params, M.map_cell_type)
    results["c_compartment"] = score_mapping(
        subs, kc_full, params, partial(M.map_compartment, global_ref=global_ref))
    results["d_normalized_anat"] = {
        mode: score_mapping(subs, kc_full, params, partial(M.map_normalized_anat, mode=mode))
        for mode in ("log1p", "sqrt", "per_target")}
    results["f_fewer_dof_binary"] = score_mapping(subs, kc_full, params, M.map_fewer_dof_binary)

    for key in ("b_cell_type", "c_compartment", "f_fewer_dof_binary"):
        r = results[key]
        print(f"({key[0]}) {key[2:]:16s} slope={r['slope']:+.5f} mono_dec={r['monotone_decreasing']} "
              f"driver_mono_inc={r['driver_monotone_increasing']} "
              f"reduces_mismatch={bool(r['slope_sign'] == tgt_slope_sign and r['monotone_decreasing'])}")
    for mode, r in results["d_normalized_anat"].items():
        print(f"(d) normalized[{mode:10s}] slope={r['slope']:+.5f} mono_dec={r['monotone_decreasing']} "
              f"driver_mono_inc={r['driver_monotone_increasing']}")

    # =========================================================================================
    # (e) DECOUPLED-SIGN — the KEY alternative. Sweep the INDEPENDENT axial-slope alpha (NOT fit).
    # Report slope(alpha): the gradient is now a FREE function of an added axial DOF.
    # =========================================================================================
    alphas = [-0.5, -0.25, 0.0, 0.25, 0.5]
    e_sweep = {}
    for a in alphas:
        r = score_mapping(subs, kc_full, params, partial(M.map_decoupled_sign, alpha=a))
        e_sweep[f"alpha={a:+.2f}"] = r
    e_can_represent = any(r["slope_sign"] == tgt_slope_sign and r["monotone_decreasing"]
                          for r in e_sweep.values())
    results["e_decoupled_sign"] = dict(
        axial_ramp_sweep=e_sweep,
        monotone_negative_representable=bool(e_can_represent),
        note=("With the sign-source DECOUPLED from contacts and given an INDEPENDENT axial ramp, "
              "the gradient slope is a free function of alpha: alpha>0 (higher Ca distally) yields "
              "a NEGATIVE, monotone-decreasing gradient (Stahl's shape); alpha=0 (uniform) is FLAT; "
              "alpha<0 is positive. alpha is an ADDED DOF and is NOT fit to Stahl. Representing the "
              "gradient this way is a HYPOTHESIS, not biological support (§7.1)."))
    print("\n(e) decoupled_sign (INDEPENDENT axial ramp; alpha NOT fit to Stahl):")
    for k, r in e_sweep.items():
        print(f"    {k}  slope={r['slope']:+.5f}  mono_dec={r['monotone_decreasing']}  "
              f"driver_mono_inc={r['driver_monotone_increasing']}")
    print(f"    -> negative monotone gradient REPRESENTABLE by decoupled+axial: {e_can_represent}")

    # =========================================================================================
    # Comparison table (which can represent Stahl's negative gradient, at what assumption cost).
    # =========================================================================================
    def reduces(r):
        return bool(r.get("slope_sign") == tgt_slope_sign and r.get("monotone_decreasing"))
    comparison = {}
    for key in ("a_contact_count", "b_cell_type", "c_compartment", "f_fewer_dof_binary"):
        r = results[key]
        comparison[key] = dict(
            slope=r["slope"], monotone_decreasing=r["monotone_decreasing"],
            reduces_mismatch_zero_shot=reduces(r),
            monotone_negative_representable=r["monotone_negative_representable"],
            **M.MAPPING_META[key])
    d_best = min(results["d_normalized_anat"].values(), key=lambda r: r["slope"])
    comparison["d_normalized_anat"] = dict(
        slope_by_mode={m: r["slope"] for m, r in results["d_normalized_anat"].items()},
        any_mode_reduces_mismatch=any(reduces(r) for r in results["d_normalized_anat"].values()),
        monotone_negative_representable=any(
            r["monotone_negative_representable"] for r in results["d_normalized_anat"].values()),
        **M.MAPPING_META["d_normalized_anat"])
    comparison["e_decoupled_sign"] = dict(
        reduces_mismatch_zero_shot=False,   # alpha is NOT fit; "zero-shot" has no privileged alpha
        monotone_negative_representable=bool(e_can_represent),
        **M.MAPPING_META["e_decoupled_sign"])

    any_contact_derived_reduces = any(
        comparison[k].get("reduces_mismatch_zero_shot") for k in
        ("a_contact_count", "b_cell_type", "c_compartment", "f_fewer_dof_binary")) or \
        comparison["d_normalized_anat"]["any_mode_reduces_mismatch"]

    out = dict(
        experiment="EXP-PL14",
        title="Alternative structural->functional (sign-source) mappings vs the Stahl 2022 "
              "appetitive gradient — does decoupling contacts->Ca from contacts->w0 help?",
        prd="v2.2 Program E (P0)", evidence_level="synthetic_validation",
        claim_level="retrospective-summary-comparison at best; e3_biological = not_evaluable; "
                    "no human->fly transfer",
        frozen_baseline=dict(
            status="IMMUTABLE (§11.2) — reused READ-ONLY, reported UNCHANGED",
            params=frozen, bv01_committed_gradient=BV01_GRAD, bv01_committed_slope=0.03471,
            pl14_reproduces_committed_baseline=reproduces,
            note="PL14 does NOT edit plastic_synapse.py / unified_rule.py / baseline.py / any "
                 "BV01/PL07 file; candidate (a) == the frozen baseline and reproduces its committed "
                 "gradient, confirming the baseline outcome is unchanged."),
        target=dict(source=target.get("source"), fidelity=target.get("fidelity"),
                    appetitive_slope_sign=tgt_slope_sign, appetitive_norm=tgt_norm,
                    banner=target_banner(target)),
        what_is_varied=("the SIGN-SOURCE (contacts->Ca half of the conflation). w0 stays anatomical "
                        "(col_normalise(contacts)) in every candidate; the unified rule's Delta_g is "
                        "DA-instructed/post-independent and w0 only gates reachability, so the "
                        "cross-compartment gradient is governed by the sign-source. Pure readout- "
                        "weight (w0) reweightings were covered in PL13 Probe B."),
        preregistration=dict(
            H0_null="no contact-derived sign-source removes the mismatch zero-shot; decoupling-only "
                    "(uniform) merely flattens (slope~0), still not negative",
            H1_capacity="only decoupled sign + an INDEPENDENT monotone axial structure can "
                        "REPRESENT the negative monotone gradient, at an added-DOF/assumption cost "
                        "that is NOT biological validation",
            scoring="gradient=mean_dg along axis under uniform appetitive (+1); "
                    "reduces_mismatch := slope_sign==-1 AND monotone_decreasing; "
                    "representability := per-compartment Ca driver monotone-increasing prox->distal",
            no_fit_to_stahl=True),
        per_mapping=results,
        comparison=comparison,
        headline_findings=dict(
            any_contact_or_connectivity_derived_sign_source_reduces_mismatch_zero_shot=bool(
                any_contact_derived_reduces),
            decoupled_plus_axial_can_represent_negative_gradient=bool(e_can_represent),
            representing_the_gradient_is_NOT_biological_support=True,
            adjudicating_measurement=(
                "Davidson-style PAIRED, same-compartment per-BOUTON measurement of (i) the "
                "presynaptic release/Ca magnitude that sets the LTD/LTP SIGN and (ii) the KC->MBON "
                "efficacy/readout weight — to test whether weight and sign-magnitude are the SAME "
                "quantity (frozen conflation) or DECOUPLED with real axial structure (candidate e). "
                "This is the single datum that adjudicates (a)-(f); it is worth requesting."),
        ),
        honesty=dict(
            removing_mismatch_is_not_validation=(
                "Reducing or removing the Stahl mismatch by altering/adding DOF to the "
                "structural->functional map is NOT biological validation. It shows a mapping CAN "
                "represent the gradient; it does not show the mapping is biologically correct. Each "
                "candidate remains a hypothesis requiring the per-bouton Davidson datum."),
            which_can_represent_negative=(
                "(i) CAN represent a monotone-negative gradient: only mappings whose per-compartment "
                "Ca driver is monotone-increasing prox->distal — i.e. the DECOUPLED axial model (e) "
                "with alpha>0 (and the 1-DOF scalar form). Contact-derived sign-sources (a,b,c,d) "
                "inherit the NON-MONOTONE [4,2,4,8,4] anatomy, so NO theta makes them monotone; the "
                "binary/uniform models (f, and alpha=0) are FLAT (slope~0), not negative."),
            fewer_assumptions=(
                "(ii) FEWER assumptions: the fewest-DOF models (f binary; e at alpha=0 uniform) are "
                "exactly the ones that CANNOT represent the negative gradient — stripping assumptions "
                "does not buy Stahl's shape. The negative gradient costs an ADDED independent axial "
                "assumption (e). There is no free lunch: representability requires the extra DOF."),
            biological_measurement_per_candidate=(
                "(iii) a=b=c=d: refuted/confirmed by whether the real per-compartment release-sign "
                "scale tracks EM contacts (Davidson per-bouton Ca-vs-contact). e: confirmed/refuted "
                "by whether an INDEPENDENT axial Ca_V2.1 / DA-receptor gradient exists that is NOT "
                "the contact count (paired per-bouton release-sign vs efficacy). f: refuted by any "
                "contact-magnitude dependence of the release-sign scale."),
            calibration_not_validation=("the alpha sweep in (e) is a CAPACITY demonstration; no alpha "
                                        "is selected or fit to Stahl. Selecting alpha to match Stahl "
                                        "would be CALIBRATION, explicitly NOT validation."),
            null_aware="H0 (no zero-shot contact-derived fix) is the expected and reported outcome; "
                       "the negative is preserved.",
        ),
        runtime_s=round(time.time() - t0, 2),
    )
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    print("\n[summary] contact/connectivity-derived sign-source removes mismatch zero-shot: "
          f"{any_contact_derived_reduces}  |  decoupled+axial CAN represent negative: {e_can_represent}")
    print("[honesty] removing the mismatch by adding DOF is NOT biological support; "
          "Davidson per-bouton datum adjudicates.")
    print(f"[frozen] baseline UNCHANGED (reproduces committed BV01 gradient): {reproduces}")
    print(f"\n[ok] wrote {os.path.relpath(RESULTS, ROOT)} in {out['runtime_s']}s")
    return out


if __name__ == "__main__":
    main()

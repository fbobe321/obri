"""EXP-BV01 — REUSABLE biological-validation pipeline: does the FROZEN unified plasticity rule
PREDICT Stahl et al. 2022's compartment-graded ACh-release plasticity, ZERO-SHOT, no refit?

OBRI PRD v2.1 (P0) §2+§3+§8. Evidence level: ``synthetic_validation``; any biological claim is
``held_out_biological_prediction (SUMMARY-LEVEL)`` AT BEST (Stahl Dryad deposit NON-PUBLIC —
doi:10.5061/dryad.dfn2z353h, 0 versions/401/404; data-manifests/stahl2022_dryad.yaml). The target
is auto-ingested from ``projectv/living/stahl_loader.py`` IF the data agent has produced one, else
an explicitly-labelled encoded SUMMARY (``stahl_summary_target.json``). SAME scoring on either.
e3_biological = not_evaluable. No human->fly transfer. ``torch.set_num_threads(1)``.

WHAT IS ENCODED vs PREDICTED (anti-circularity — read before crediting anything).
  * ENCODED biological INPUT (NOT credited): the appetitive<->aversive SIGN per compartment
    (receptor hook, Handler DopR1/DopR2). The net SIGN of plasticity follows directly from it.
  * The GENUINE zero-shot test: the cross-compartment GEOMETRY (the proximal->distal gradient
    WITHIN one valence, and the localized aversive gamma2-gamma3 reversal) — it must emerge from
    each compartment's REAL bouton heterogeneity, NOT from the encoded sign. This is exactly what
    PL07 found the frozen rule does NOT reproduce; BV01 turns that into a full validation with the
    seven §3 questions, baselines, the two-pathway alternative, uncertainty, and the readout angle.

THE SEVEN §3 QUESTIONS (scored zero-shot, frozen rule):
  (1) DIRECTION of plasticity per compartment?  (2) MAGNITUDE?  (3) compartment-SPECIFIC
  differences / the spatial GRADIENT?  (4) a measurement NOT used in PL01-PL12 (HELD-OUT)?
  (5) beats SIMPLER models (fixed / Hebbian / unidirectional three-factor)?  (6) distinguishes
  from the TWO-PATHWAY alternative?  (7) numerically STABLE under appetitive AND aversive (PL12)?

STRICT (§8/§13): zero-shot reported FIRST on the FROZEN model (params asserted unchanged — no
refit for the headline); a "what a calibrated fit would need" note is kept SEPARATE and is NOT
presented as validation; summary-qualifier on every biological claim; negatives PRESERVED.

FILE OWNERSHIP: this runner + results JSON + stahl_summary_target.json + stahl_target.py only.
Reused READ-ONLY: experiments/EXP-PL07/run_pl07.py (compartment extraction), experiments/
EXP-PL09/unified_rule.py (the FROZEN unified rule), projectv/circuits/{mushroom_body,
plastic_synapse}.py. None of those is edited.

Run: .venv/bin/python experiments/EXP-BV01/run_bv01.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL09"), _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl07 as P  # noqa: E402  (READ-ONLY reuse: COMPARTMENTS, build_subcompartment, _annotations)
from unified_rule import TimingParams, make_unified  # noqa: E402  (the FROZEN unified rule)
from projectv.circuits.mushroom_body import (  # noqa: E402  (READ-ONLY)
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY)
    PlasticityParams, baseline_gain_weights, make_rule,
)
from stahl_target import load_stahl_target, target_banner  # noqa: E402

RESULTS = os.path.join(_HERE, "results_bv01.json")
TOL = 1e-6
N_PAIR = 8
# PL07 compartment KEYS ordered proximal->distal (gamma1pedc is Stahl's gamma1). The Stahl target
# lists compartments as gamma1..gamma5 in the SAME axis order, so model<->target align POSITIONALLY.
AXIS = ["gamma1pedc", "gamma2", "gamma3", "gamma4", "gamma5"]

# ----------------------------------------------------------------------------------------
# FROZEN-RULE PROVENANCE — the headline must use the rule EXACTLY as committed (no refit).
# These are the committed defaults of PlasticityParams (plastic_synapse.py) and TimingParams
# (unified_rule.py). assert_frozen() fails loudly if any of them drifts — that is the integrity
# guard that proves the §3 scores are ZERO-SHOT, not fitted.
# ----------------------------------------------------------------------------------------
FROZEN_PLASTICITY = dict(eta=0.20, g_min=0.0, g_max=2.0, tau_elig=8.0, tau_ca=6.0,
                         ca_gain=1.0, ca_ref_activity=1.0, theta_mult=1.0, sign_width_mult=0.8)
FROZEN_TIMING = dict(A_plus=0.60, A_minus=0.20, tau_pre=6.0, tau_da=6.0)


def assert_frozen():
    """Assert the unified rule's parameters are the committed values (NO refit). Returns a
    provenance dict; raises AssertionError on any drift."""
    pp, tp = PlasticityParams(), TimingParams()
    for k, v in FROZEN_PLASTICITY.items():
        got = getattr(pp, k)
        assert abs(float(got) - v) < 1e-12, f"PlasticityParams.{k}={got} != frozen {v} (REFIT?)"
    for k, v in FROZEN_TIMING.items():
        got = getattr(tp, k)
        assert abs(float(got) - v) < 1e-12, f"TimingParams.{k}={got} != frozen {v} (REFIT?)"
    return dict(plasticity=dict(FROZEN_PLASTICITY), timing=dict(FROZEN_TIMING),
                asserted_unchanged=True)


# ----------------------------------------------------------------------------------------
# One compartment run of a chosen rule under MATCHED coincident odor+DA pairing.
# Mirrors EXP-PL07.net_plasticity exactly (same touch mask, same da_vec=ones, same N_PAIR) so
# the frozen result is continuous with PL07; adds the full gain array + clip stats for the
# stability question (Q7). ``sign`` is the ENCODED receptor sign (+1 appetitive / -1 aversive)
# OR a forced uniform valence for the non-circular geometry tests.
# ----------------------------------------------------------------------------------------
def run_rule(sub, kc_full, params, theta, rule_name, sign, n_pairings=N_PAIR, seed=0):
    w0, bouton = baseline_gain_weights(sub["W_km"])
    if rule_name == "unified":
        rule = make_unified(w0, bouton, params)
    else:
        rule = make_rule(rule_name, w0, bouton, params)
    if theta is not None and hasattr(rule, "theta"):
        rule.theta, rule.sign_width = theta
    rule.set_receptor_mod(np.arange(rule.n_post), float(sign))
    kc_pre = kc_full[sub["kc_sel"]]
    da_vec = np.ones(rule.n_post)  # compartment DA-bathed (its DAN fires) — matched across all
    active_kc = kc_pre > 0
    touch = np.zeros_like(w0, dtype=bool)
    touch[active_kc, :] = True
    touch &= (w0 > 0)
    rule.reset()
    g0 = rule.gain().copy()
    post = kc_pre @ rule.weights()
    for _ in range(n_pairings):
        rule.step(kc_pre, post, da_vec, dt=1.0)
        post = kc_pre @ rule.weights()
    g1 = rule.gain()
    dg = g1 - g0
    v = dg[touch]
    clip_hi = float(np.mean(g1[touch] >= params.g_max - 1e-9)) if v.size else 0.0
    clip_lo = float(np.mean(g1[touch] <= params.g_min + 1e-9)) if v.size else 0.0
    return dict(
        mean_dg=float(v.mean()) if v.size else 0.0,
        net_sign=("potentiation" if v.size and v.mean() > TOL
                  else "depression" if v.size and v.mean() < -TOL else "flat"),
        n_up=int((v > TOL).sum()), n_down=int((v < -TOL).sum()), n_reachable=int(v.size),
        finite=bool(np.isfinite(dg).all()),
        max_abs_g=float(np.abs(g1[touch]).max()) if v.size else 0.0,
        clip_frac_hi=round(clip_hi, 4), clip_frac_lo=round(clip_lo, 4),
    )


def gradient(subs, kc_full, params, theta, rule_name, sign):
    """mean_dg along the proximal->distal axis for a fixed rule + fixed uniform valence sign.
    The cross-compartment geometry here comes ONLY from each compartment's REAL boutons (the
    sign does not vary), so it is the non-circular geometry the frozen rule genuinely predicts."""
    return [run_rule(subs[n], kc_full, params, theta, rule_name, sign)["mean_dg"] for n in AXIS]


def _slope(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if len(xs) < 2 or np.allclose(ys, ys[0]):
        return 0.0
    return float(np.polyfit(xs, ys, 1)[0])


def _spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.allclose(a, a[0]) or np.allclose(b, b[0]):
        return 0.0
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    d = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / d) if d > 0 else 0.0


def _sign(x, tol=TOL):
    return 1 if x > tol else (-1 if x < -tol else 0)


# ----------------------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("EXP-BV01 — biological validation: frozen unified rule vs Stahl 2022 (ZERO-SHOT)\n")

    frozen = assert_frozen()
    print("[frozen] unified-rule params asserted UNCHANGED (no refit for the headline).")

    target = load_stahl_target(prefer="auto")
    print("[target]", target_banner(target))
    tgt_app_sign = list(target["appetitive"]["release_change_sign"])
    tgt_app_norm = list(target["appetitive"].get("release_change_norm", tgt_app_sign))
    tgt_app_slope_sign = int(target["appetitive"].get("slope_sign",
                                                       _sign(_slope(target["axis_pos"], tgt_app_norm))))
    tgt_aversive = target.get("aversive", {})
    tgt_avr_sign = list(tgt_aversive.get("release_change_sign", [])) or None
    tgt_reversal_region = tgt_aversive.get("reversal_region", [])

    # ---- build compartments + matched odor (READ-ONLY reuse of PL07) ----
    circ = extract_circuit()
    ann = P._annotations()
    subs = {n: P.build_subcompartment(circ, ann, n) for n in AXIS}
    helper = MBModel(circ, MBParams(seed=0))
    kc_full = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))

    # global crossover θ from POOLED boutons (identical for every compartment — PL07 convention)
    params = PlasticityParams(seed=0)
    pooled = np.concatenate([baseline_gain_weights(s["W_km"])[1].ravel() for s in subs.values()])
    pooled = pooled[pooled > 0]
    ref = params.ca_gain * params.tau_ca * params.ca_ref_activity * pooled
    gtheta = params.theta_mult * float(np.median(ref))
    gwidth = max(1e-9, params.sign_width_mult *
                 float(np.quantile(ref, 0.75) - np.quantile(ref, 0.25)))
    theta = (gtheta, gwidth)
    bouton_med = [subs[n]["prov"]["bouton_stats"]["median_nonzero"] for n in AXIS]

    # =====================================================================================
    # ZERO-SHOT, FROZEN unified rule. Reported FIRST (§8). The appetitive<->aversive SIGN is
    # ENCODED; the geometry below is the genuine prediction.
    # =====================================================================================
    # Non-circular gradients: force ONE valence on all compartments so the sign does not vary.
    grad_app = gradient(subs, kc_full, params, theta, "unified", +1.0)   # uniform appetitive
    grad_avr = gradient(subs, kc_full, params, theta, "unified", -1.0)   # uniform aversive
    model_app_slope = _slope(target["axis_pos"], grad_app)
    model_app_sign = [_sign(x) for x in grad_app]
    print("\n[zero-shot] FROZEN unified rule, UNIFORM appetitive conditioning (geometry test):")
    for n, m, b in zip(AXIS, grad_app, bouton_med):
        print(f"    {n:7s} boutonMed={b:.0f}  mean_dg={m:+.5f}")
    print(f"    model slope(prox->distal)={model_app_slope:+.5f}  "
          f"Stahl slope_sign={tgt_app_slope_sign:+d}")

    # ---- bootstrap uncertainty on the MODEL slope (over odor draws). Target is summary-level
    # (no retrievable per-fly distribution), so uncertainty is MODEL-side only — stated as such.
    boot_slopes = []
    for s in range(1, 13):
        kc_s = helper.kc_code(make_odor(circ.n_pn, 40, seed=s))
        boot_slopes.append(_slope(target["axis_pos"], gradient(subs, kc_s, params, theta,
                                                               "unified", +1.0)))
    boot_slopes = np.array(boot_slopes)
    slope_ci = [round(float(np.quantile(boot_slopes, 0.025)), 5),
                round(float(np.quantile(boot_slopes, 0.975)), 5)]
    slope_neg_frac = float(np.mean(boot_slopes < 0))

    # ----- Q1 DIRECTION ---------------------------------------------------------------
    dir_matches = [int(_sign(grad_app[i]) == tgt_app_sign[i]) for i in range(len(AXIS))]
    q1 = dict(
        question="predicts DIRECTION of plasticity per compartment (uniform appetitive)?",
        model_sign=model_app_sign, target_sign=tgt_app_sign,
        match_fraction=round(sum(dir_matches) / len(AXIS), 3),
        per_compartment={AXIS[i]: bool(dir_matches[i]) for i in range(len(AXIS))},
        verdict=("PASS" if sum(dir_matches) == len(AXIS)
                 else "PARTIAL" if sum(dir_matches) >= 3 else "FAIL"),
        note=("Under uniform appetitive conditioning the frozen rule potentiates in EVERY "
              "compartment; it matches Stahl's sign only in the proximal compartments where "
              "Stahl is also potentiating, and MISSES the distal sign reversal. The valence sign "
              "itself is ENCODED, so this tests only the cross-compartment geometry of the sign."),
    )

    # ----- Q2 MAGNITUDE ---------------------------------------------------------------
    pear = float(np.corrcoef(grad_app, tgt_app_norm)[0, 1]) if np.std(grad_app) > 0 else 0.0
    q2 = dict(
        question="predicts the MAGNITUDE pattern across compartments?",
        model_mean_dg=[round(x, 5) for x in grad_app], target_norm=tgt_app_norm,
        pearson_r=round(pear, 3), spearman_r=round(_spearman(grad_app, tgt_app_norm), 3),
        verdict=("PASS" if pear > 0.5 else "PARTIAL" if pear > 0.0 else "FAIL"),
        note=("Model magnitudes are potentiation everywhere and NON-MONOTONE along the axon "
              "(driven by the non-monotone Shiu-630 bouton medians %s), anticorrelated with "
              "Stahl's linear proximal->distal decline. SUMMARY-LEVEL target: magnitudes carry "
              "wide uncertainty; the sign/geometry is the load-bearing content." % bouton_med),
    )

    # ----- Q3 GRADIENT (the decisive non-circular geometry test) ----------------------
    mono_dec = all(grad_app[i] >= grad_app[i + 1] - 1e-9 for i in range(len(grad_app) - 1))
    slope_sign_match = (_sign(model_app_slope) == tgt_app_slope_sign)
    q3 = dict(
        question="reproduces the compartment-SPECIFIC spatial GRADIENT (Stahl proximal "
                 "potentiation -> distal depression)?",
        model_slope=round(model_app_slope, 5), target_slope_sign=tgt_app_slope_sign,
        slope_sign_matches=bool(slope_sign_match),
        model_monotone_decreasing=bool(mono_dec),
        target_monotone_decreasing=bool(target["appetitive"].get(
            "monotone_decreasing_prox_to_distal", True)),
        spearman_vs_target=round(_spearman(grad_app, tgt_app_norm), 3),
        model_slope_bootstrap_ci95=slope_ci,
        model_slope_negative_fraction=round(slope_neg_frac, 3),
        verdict="PASS" if (slope_sign_match and mono_dec) else "FAIL",
        note=("DECISIVE NEGATIVE (preserved): the frozen rule's slope is POSITIVE / non-monotone "
              "where Stahl requires a NEGATIVE, monotone-decreasing gradient. Root cause (PL07): "
              "the Shiu-630 KC->MBON bouton distribution is non-monotone along the gamma axis "
              "(median %s) and column-normalisation flattens cross-compartment magnitude "
              "differences, so the spatial gradient does NOT emerge zero-shot. Bootstrap over odor "
              "draws: slope stays non-negative (95%% CI %s; P(slope<0)=%.2f)." %
              (bouton_med, slope_ci, slope_neg_frac)),
    )

    # ----- Q4 HELD-OUT measurement (NOT used in PL01-PL12): aversive gamma2-gamma3 reversal --
    # PL01-PL12 (incl. PL07) only scored the APPETITIVE uniform gradient. Stahl's AVERSIVE
    # cross-compartment geometry — a LOCALIZED sign reversal at gamma2-gamma3 — was never scored.
    # Model under uniform aversive just globally flips the appetitive geometry (no localized
    # reversal), so it does not reproduce the held-out feature. Honest held-out negative.
    model_avr_sign = [_sign(x) for x in grad_avr]
    # localized reversal = aversive differs from appetitive ONLY in the reversal region
    rev_idx = [AXIS.index(c) for c in tgt_reversal_region if c in AXIS]
    model_localized_reversal = bool(rev_idx) and all(
        (model_avr_sign[i] != model_app_sign[i]) == (i in rev_idx) for i in range(len(AXIS)))
    q4 = dict(
        question="predicts a measurement NOT used in PL01-PL12 — the aversive gamma2-gamma3 "
                 "LOCALIZED sign reversal (held-out geometry)?",
        held_out_feature="aversive conditioning reverses sign in %s (localized, not global)"
                         % (tgt_reversal_region or "gamma2-gamma3"),
        model_appetitive_sign=model_app_sign, model_aversive_sign=model_avr_sign,
        target_aversive_sign=tgt_avr_sign,
        model_produces_localized_reversal=model_localized_reversal,
        verdict="PASS" if model_localized_reversal else "FAIL",
        note=("HELD-OUT NEGATIVE (preserved): under uniform aversive conditioning the frozen rule "
              "GLOBALLY flips the sign in every compartment (the encoded rec=-1 sign), it does NOT "
              "produce a mid-axis LOCALIZED reversal at gamma2-gamma3. The held-out aversive "
              "geometry is not reproduced — same root cause as Q3 (bouton geometry sets the "
              "cross-compartment shape, and the sign is a global encoded scalar). Aversive sign is "
              "ENCODED; the LOCATION of the reversal is the genuine held-out test, and it misses."),
    )

    # ----- Q5 vs SIMPLER models -------------------------------------------------------
    simpler = {}
    for rn in ("fixed", "hebbian", "three_factor"):
        g = gradient(subs, kc_full, params, theta, rn, +1.0)
        simpler[rn] = dict(
            gradient=[round(x, 5) for x in g], slope=round(_slope(target["axis_pos"], g), 5),
            slope_sign_matches=bool(_sign(_slope(target["axis_pos"], g)) == tgt_app_slope_sign),
            monotone_decreasing=bool(all(g[i] >= g[i + 1] - 1e-9 for i in range(len(g) - 1))),
            bidirectional=bool(any(_sign(x) > 0 for x in g) and any(_sign(x) < 0 for x in g)),
        )
    unified_bidir = bool(any(_sign(x) > 0 for x in grad_app) and
                         any(_sign(x) < 0 for x in grad_app))
    frozen_matches_gradient = bool(slope_sign_match and mono_dec)
    any_simpler_matches = any(v["slope_sign_matches"] and v["monotone_decreasing"]
                              for v in simpler.values())
    q5 = dict(
        question="beats SIMPLER models (fixed / Hebbian / unidirectional three-factor) on Stahl?",
        frozen_unified=dict(slope=round(model_app_slope, 5),
                            slope_sign_matches=bool(slope_sign_match),
                            monotone_decreasing=bool(mono_dec), bidirectional=unified_bidir),
        simpler=simpler,
        frozen_reproduces_gradient=frozen_matches_gradient,
        any_simpler_reproduces_gradient=any_simpler_matches,
        verdict=("PASS" if (frozen_matches_gradient and not any_simpler_matches)
                 else "TIE_ALL_FAIL" if not frozen_matches_gradient and not any_simpler_matches
                 else "FAIL"),
        note=("On the Stahl spatial GRADIENT, NO model (frozen unified OR any simpler baseline) "
              "reproduces the negative MONOTONE slope — so the frozen rule does NOT 'beat' the "
              "baselines on THIS measurement (all miss). Honest nuance: Hebbian (potentiation-only) "
              "and three_factor (depression-only) happen to get the slope SIGN by coincidence of "
              "the bouton geometry, but neither is monotone and both are unidirectional (no "
              "within-compartment split). The frozen rule's genuine, distinct "
              "advantage is on a DIFFERENT measurement: the WITHIN-compartment bidirectional "
              "strong-depress/weak-potentiate split (Davidson; PL02/PL05) that fixed/Hebbian/"
              "unidirectional-3factor structurally CANNOT produce. Reported honestly, not inflated."),
    )

    # ----- Q6 vs TWO-PATHWAY alternative ----------------------------------------------
    # Two-pathway (PL08 construction): two unidirectional three_factor arms with DIFFERENT
    # eligibility time constants — a DopR1-depression arm (rec=+1) and a DopR2-potentiation arm
    # (rec=-1) — summed. Built here read-only from make_rule; no module edited.
    def two_pathway_gradient():
        out = []
        for n in AXIS:
            w0, bouton = baseline_gain_weights(subs[n]["W_km"])
            kc_pre = kc_full[subs[n]["kc_sel"]]
            da_vec = np.ones(w0.shape[1])
            active = kc_pre > 0
            touch = np.zeros_like(w0, dtype=bool); touch[active, :] = True; touch &= (w0 > 0)
            # DopR1 depression arm (fast eligibility), DopR2 potentiation arm (slow eligibility)
            dps = []
            for tau_e, rec in ((4.0, +1.0), (12.0, -1.0)):
                pr = PlasticityParams(seed=0, tau_elig=tau_e)
                r = make_rule("three_factor", w0, bouton, pr)
                r.set_receptor_mod(np.arange(r.n_post), rec)
                r.reset(); g0 = r.gain().copy()
                for _ in range(N_PAIR):
                    r.step(kc_pre, kc_pre @ r.weights(), da_vec, dt=1.0)
                dps.append((r.gain() - g0))
            dg = dps[0] + dps[1]
            v = dg[touch]
            out.append(float(v.mean()) if v.size else 0.0)
        return out
    grad_tp = two_pathway_gradient()
    tp_slope = _slope(target["axis_pos"], grad_tp)
    tp_matches = bool(_sign(tp_slope) == tgt_app_slope_sign and
                      all(grad_tp[i] >= grad_tp[i + 1] - 1e-9 for i in range(len(grad_tp) - 1)))
    # can the Stahl summary DISTINGUISH the two accounts? only if exactly one matches the gradient
    distinguishable = (frozen_matches_gradient != tp_matches)
    q6 = dict(
        question="distinguishes the frozen rule from the TWO-PATHWAY alternative on Stahl?",
        frozen_unified_gradient=[round(x, 5) for x in grad_app],
        two_pathway_gradient=[round(x, 5) for x in grad_tp],
        frozen_reproduces_gradient=frozen_matches_gradient,
        two_pathway_reproduces_gradient=tp_matches,
        summary_can_distinguish=bool(distinguishable),
        verdict=("DISTINGUISHES" if distinguishable else "CANNOT_DISTINGUISH_AT_SUMMARY"),
        note=("At SUMMARY level the Stahl gradient does NOT separate the two accounts: neither the "
              "frozen unified rule nor the two-pathway alternative reproduces the negative "
              "proximal->distal slope (both are driven by the same real bouton geometry). The "
              "measurement that WOULD distinguish them — per-compartment, timing-resolved release "
              "ratios (forward vs reverse odor/DA), or the Ca_V2.1 dependence of potentiation — is "
              "not in the summary. Missing-measurement documented (§4)."),
    )

    # ----- Q7 numerical STABILITY under appetitive AND aversive (PL12 fix) -------------
    stab = {}
    for valence, sign in (("appetitive", +1.0), ("aversive", -1.0)):
        rows = {n: run_rule(subs[n], kc_full, params, theta, "unified", sign) for n in AXIS}
        stab[valence] = dict(
            all_finite=bool(all(r["finite"] for r in rows.values())),
            max_abs_g=round(max(r["max_abs_g"] for r in rows.values()), 4),
            max_clip_frac=round(max(max(r["clip_frac_hi"], r["clip_frac_lo"])
                                    for r in rows.values()), 4),
            per_compartment={n: dict(net_sign=rows[n]["net_sign"],
                                     clip_hi=rows[n]["clip_frac_hi"],
                                     clip_lo=rows[n]["clip_frac_lo"]) for n in AXIS},
        )
    graceful = all(s["all_finite"] and s["max_abs_g"] <= params.g_max + 1e-9 and
                   s["max_clip_frac"] < 0.5 for s in stab.values())
    q7 = dict(
        question="numerically STABLE (no hard-pin / blow-up) under appetitive AND aversive (PL12)?",
        appetitive=stab["appetitive"], aversive=stab["aversive"],
        graceful_both_valences=bool(graceful),
        verdict="PASS" if graceful else "FAIL",
        note=("The PL12 valence-aware soft bound holds: both valences stay finite and bounded in "
              "[g_min,g_max] with low clip fraction; aversive (rec=-1) no longer hard-pins at the "
              "clip (the soft bound, not the clip, is binding). This is the one unambiguous PASS."),
    )

    questions = dict(q1_direction=q1, q2_magnitude=q2, q3_gradient=q3, q4_held_out=q4,
                     q5_vs_simpler=q5, q6_vs_two_pathway=q6, q7_stability=q7)

    # =====================================================================================
    # SEPARATE: what a CALIBRATED FIT would need (NOT validation — §8). Reported AFTER zero-shot,
    # sharply labelled. We do NOT run it as a headline and do NOT tweak signs/receptor/compartment
    # rules to manufacture agreement (§3).
    # =====================================================================================
    fitted_note = dict(
        status="NOT VALIDATION — diagnostic only; reported AFTER the zero-shot result (§8).",
        what_a_fit_would_need=[
            "Per-compartment recalibration of contacts->Ca (bouton) INDEPENDENT of contacts->w0 "
            "so the magnitude-sign variable is decoupled from the non-monotone bouton medians "
            "(PL01 caveat; PL13 root cause) — this is a RULE/baseline change owned by other "
            "agents, out of BV01 scope.",
            "A compartment-graded DA/receptor drive (a negative proximal->distal ramp) that the "
            "frozen rule does NOT contain — adding it would ENCODE Stahl's gradient, not predict "
            "it, so it is explicitly disallowed as validation.",
        ],
        explicitly_not_done=["no sign/receptor/compartment-rule tweaking to fit (§3)",
                             "no per-compartment theta refit for the headline (robustness already "
                             "shown in PL07: per-compartment theta leaves the negative intact)"],
    )

    # =====================================================================================
    # §4 / PL11 READOUT ANGLE — what does Stahl (summary) constrain about the readout?
    # =====================================================================================
    readout = dict(
        stahl_measures="presynaptic GRAB-ACh RELEASE (CS+:CS- ratio) — a PRESYNAPTIC variable.",
        model_plastic_variable="postsynaptic KC->MBON efficacy gain g (w = g*w0).",
        key_constraint=(
            "Stahl's observable is presynaptic ACh RELEASE, NOT the model's postsynaptic efficacy "
            "g, NOT the structural contact-count, and NOT the MBON response. In the frozen model "
            "the release proxy (ObservationModel.ach_release = f(pre*bouton)) does NOT depend on g, "
            "so the learned plasticity (a g-change) maps to a release change ONLY under an assumed "
            "release-locus coupling. Davidson 2023 explicitly found Ca != ACh (release dissociates "
            "from the presynaptic Ca that sets the sign) — so this coupling is exactly the "
            "unresolved readout assumption."),
        can_summary_resolve_readout=False,
        resolves_among=dict(
            contact_count="NO — Stahl is functional release, not structure",
            efficacy_g="NO — Stahl is presynaptic release, not postsynaptic efficacy; coupling assumed",
            plasticity_direction="PARTIAL — Stahl constrains that plasticity is EXPRESSED as a "
                                 "graded presynaptic RELEASE change (favours a presynaptic-release "
                                 "readout over a pure postsynaptic-efficacy one)",
            mbon_response="NO — Stahl does not measure MBON output"),
        missing_measurement=(
            "Paired, SAME-conditioning, SAME-compartment measurement of (i) presynaptic ACh "
            "release AND (ii) KC->MBON efficacy / MBON output, to establish whether Stahl's graded "
            "release plasticity is the SAME variable as the postsynaptic efficacy the model learns "
            "(PL13's single most decisive datum). Plus the raw per-compartment CS+:CS- release "
            "ratios (the non-public Dryad deposit) to upgrade this test from summary to raw."),
    )

    verdicts = {k: v["verdict"] for k, v in questions.items()}
    out = dict(
        experiment="EXP-BV01",
        title="Biological validation: frozen unified plasticity rule vs Stahl 2022 "
              "compartment-graded ACh-release plasticity (zero-shot, no refit)",
        evidence_level="synthetic_validation",
        biological_claim_level=("held_out_biological_prediction (SUMMARY-LEVEL) at best — "
                                "Stahl raw data NON-PUBLIC; e3_biological = not_evaluable"),
        summary_qualifier=(
            "Stahl 2022 Dryad deposit (doi:10.5061/dryad.dfn2z353h) verified NON-PUBLIC "
            "(0 versions, download 401, landing 404; data-manifests/stahl2022_dryad.yaml). Target "
            "is an ENCODED SUMMARY unless stahl_loader.py supplies real data. Every biological "
            "claim is summary-level, NOT raw-trace-validated. No human->fly transfer."),
        frozen_rule=frozen,
        target=dict(source=target.get("source"), fidelity=target.get("fidelity"),
                    banner=target_banner(target),
                    auto_ingests_real_data=("YES — load_stahl_target() uses projectv/living/"
                                            "stahl_loader.py if present; else the encoded summary"),
                    provenance=target.get("provenance")),
        encoded_vs_predicted=dict(
            encoded_biological_input=["appetitive<->aversive SIGN per compartment (receptor hook; "
                                      "Handler DopR1/DopR2) — net sign follows directly; NOT credited"],
            genuinely_predicted=["cross-compartment GEOMETRY within one valence (the gradient); the "
                                 "aversive gamma2-gamma3 reversal LOCATION; numerical stability; the "
                                 "within-compartment bidirectional split"],
        ),
        protocol=dict(n_pairings=N_PAIR, odor_active_pn=40, matched_across_compartments=True,
                      global_theta=round(gtheta, 6), global_width=round(gwidth, 6),
                      axis=AXIS, bouton_median_by_axis=bouton_med,
                      headline_rule="unified (EXP-PL09, FROZEN)"),
        zero_shot_questions=questions,
        zero_shot_verdicts=verdicts,
        fitted_separation=fitted_note,
        readout_constraint_pl11=readout,
        headline=(
            "ZERO-SHOT, SUMMARY-LEVEL: the frozen unified rule does NOT predict Stahl's spatial "
            "gradient (Q3 FAIL: slope %+.4f vs required negative; non-monotone; bootstrap P(slope"
            "<0)=%.2f) nor the held-out aversive gamma2-gamma3 localized reversal (Q4 FAIL). It is "
            "numerically stable under both valences (Q7 PASS). Direction/magnitude are PARTIAL and "
            "driven by the ENCODED sign + non-monotone real bouton geometry. It does NOT beat "
            "simpler baselines on the gradient (all miss); its real edge is a different measurement "
            "(within-compartment bidirectional split). This confirms & quantifies PL07's negative. "
            "A failed prediction that localizes a wrong assumption (contacts->Ca == contacts->w0) is "
            "a VALID validation outcome (§8)." % (model_app_slope, slope_neg_frac)),
        runtime_s=round(time.time() - t0, 2),
    )
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    print("\n[verdicts] " + "  ".join(f"{k.split('_')[0]}={v}" for k, v in verdicts.items()))
    print("[readout] Stahl summary cannot resolve efficacy-vs-release readout (PL11); "
          "missing = paired release+efficacy same-conditioning.")
    print(f"\n[ok] wrote {os.path.relpath(RESULTS, ROOT)} in {out['runtime_s']}s")
    return out


if __name__ == "__main__":
    main()

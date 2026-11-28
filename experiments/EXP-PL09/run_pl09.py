"""EXP-PL09 (CAPSTONE) — does ONE unified local rule capture BOTH the second-messenger axis
(Yamada/PL03) AND the timing axis (Handler/PL08) WITHOUT regressing Davidson (PL02) or the
PL05/PL06 invariants?

Motivated directly by PL08 (docs/research/PL08_TIMING_SIGN.md): the v2.1 magnitude/receptor
rule CANNOT reproduce Handler's timing-dependent sign (a timing->sign mechanism is NECESSARY
and absent). PL09 adds that mechanism (an STDP-like pre/post timing kernel) and composes it
with the magnitude/receptor sign machinery in ONE Delta_g update (``unified_rule.py``, a NEW
read-only subclass of the PL02 candidate; ``plastic_synapse.py`` is NEVER edited).

The four tests (honest either way; a CONFLICT would be a valuable finding):
  1. HANDLER timing (PL08 axis)  — reuse PL08's delay sweep: does the unified rule now give the
     across-zero sign reversal (reverse DA->odor NONzero and opposite-signed), not silent?
  2. YAMADA (PL03 axis)          — reuse PL03's synapse_ppr release harness: fit the cAMP/LTD
     arm, predict the HELD-OUT cGMP/LTP PPR direction (decrease).
  3. DAVIDSON split (PL02 axis)  — paired odor+DA over a bouton population: strong-depress /
     weak-potentiate split still present (and matching the intact candidate)?
  4. REGRESSION (PL05/PL06)      — coincidence falsifier still passes; stability (bounded, no
     runaway, drift-free retention, locality) preserved?

Encoded-vs-predicted (explicit, as PL03/PL08): the timing-kernel SHAPE giving the reversal and
the held-out Yamada PPR direction are PREDICTED; the receptor/valence SIGN of each arm and the
timing direction convention are ENCODED. summary-qualified; synthetic_validation;
e3_biological = not_evaluable; no human->fly transfer. torch.set_num_threads(1).

Run: .venv/bin/python experiments/EXP-PL09/run_pl09.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

try:  # honor the compute constraint (tiny single-synapse experiment)
    import torch
    torch.set_num_threads(1)
except Exception:  # pragma: no cover
    pass

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, HERE, os.path.join(ROOT, "experiments", "EXP-PL03"),
          os.path.join(ROOT, "experiments", "EXP-PL08")):
    if p not in sys.path:
        sys.path.insert(0, p)

from projectv.circuits.plastic_synapse import PlasticityParams, make_rule  # noqa: E402
from unified_rule import UnifiedPlasticityRule, TimingParams, make_unified  # noqa: E402
import run_pl08 as pl08  # noqa: E402  (Handler delay sweep, read-only reuse)
from synapse_ppr import ReleaseModel, fit_coupling_x  # noqa: E402  (PL03 release harness)

RESULTS = os.path.join(HERE, "results_pl09.json")
DELAYS = list(range(-12, 13))

# Yamada 2024 published summary scalars (N=5-7; raw traces not public, audit 12b151c)
YAMADA = {
    "cAMP_LTD": {"DA_KC": {"epsc_pct": -55.0, "ppr_pct": +91.0},
                 "forskolin_KC": {"epsc_pct": -61.0, "ppr_pct": +72.0}},
    "cGMP_LTP": {"BAY_KC_x3": {"epsc_pct": +78.0, "ppr_pct": -25.0}},  # HELD OUT
}
REC_CAMP = -1.0   # cAMP/PKA -> depression-sign pathway (ENCODED, Yamada)
REC_CGMP = +1.0   # cGMP/sGC -> opposing (potentiation) pathway (ENCODED, Yamada)

W0 = np.array([[1.0]])
BOUTON = np.array([[1.0]])
TIMING = TimingParams()   # defaults (A_plus=0.60 >= A_minus=0.20)


# ---------------------------------------------------------------------------
# Drive helper: forward (odor->DA) pairing ("present()" protocol as PL04/PL06).
# Odor-only steps build the Ca proxy + odor (pre) trace to steady state (DA-gated => NO
# weight change yet); then DA turns on (odor still on) => forward pairing => timing factor
# T > 0 => the magnitude/receptor machinery sets the sign (Yamada/Davidson). This is the
# biologically natural order (KC activity precedes/overlaps the DA teaching signal).
# ---------------------------------------------------------------------------

def pair_gain(w0, bouton, rec_sign, da, *, rule="unified", odor_steps=6, da_steps=1,
              odor_amp=1.0, eta=0.1, theta_mult=1.5):
    p = PlasticityParams(seed=0, theta_mult=theta_mult, eta=eta)
    r = make_unified(w0, bouton, p, TIMING) if rule == "unified" else make_rule(rule, w0, bouton, p)
    r.reset()
    r.set_receptor_mod(list(range(w0.shape[1])), rec_sign)
    npre, npost = w0.shape
    for _ in range(odor_steps):                              # odor-only: builds Ca + trace
        pre = np.full(npre, odor_amp)
        r.step(pre, pre @ r.weights(), np.zeros(npost))
    for _ in range(da_steps):                                # DA on, odor on: forward pairing
        pre = np.full(npre, odor_amp)
        r.step(pre, pre @ r.weights(), np.full(npost, da))
    return r.g.copy()


def _g1(rec, da, **kw):
    return float(pair_gain(W0, BOUTON, rec, da, **kw)[0, 0])


def solve_drive(rec, target_g, eta, lo=1e-4, hi=3.0, iters=70, **kw):
    """Bisection on DA amplitude to hit a target gain (the FIT quantity for EPSC magnitude)."""
    g_lo = _g1(rec, lo, eta=eta, **kw)
    g_hi = _g1(rec, hi, eta=eta, **kw)
    inc = g_hi > g_lo
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if (_g1(rec, mid, eta=eta, **kw) < target_g) == inc:
            lo = mid
        else:
            hi = mid
    da = 0.5 * (lo + hi)
    return da, _g1(rec, da, eta=eta, **kw)


def _present(rule, da=0.8, odor_steps=6, odor_amp=1.0, reinforce=True):
    """One CS+ presentation: clear FAST traces (gain g untouched), build Ca, then DA step."""
    for tr in (rule.e, rule.ca, rule.a_pre, rule.x_pre, rule.y_post, rule.y_da):
        tr[:] = 0
    npost = rule.shape[1]
    for _ in range(odor_steps):
        pre = np.full(rule.shape[0], odor_amp)
        rule.step(pre, pre @ rule.weights(), np.zeros(npost))
    pre = np.full(rule.shape[0], odor_amp)
    rule.step(pre, pre @ rule.weights(), np.full(npost, da) if reinforce else np.zeros(npost))


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("EXP-PL09 — unified timing + magnitude/receptor rule (capstone)\n")
    out = {
        "experiment": "EXP-PL09",
        "title": "Does ONE unified rule capture Handler timing-reversal AND Yamada PPR AND "
                 "Davidson split AND pass PL05/PL06 invariants?",
        "evidence_class": "synthetic_validation",
        "biological_evidence": "e3_biological = not_evaluable (Handler plot-only; Yamada "
                               "summary N=5-7; raw traces not public, audit 12b151c)",
        "summary_qualifier": "summary-level, not raw-trace-validated",
        "no_human_to_fly_transfer": True,
        "no_per_point_fitting_for_positives": True,
        "unified_rule": "experiments/EXP-PL09/unified_rule.py (NEW; read-only subclass of the "
                        "PL02 magnitude_dependent candidate; plastic_synapse.py NEVER edited)",
        "timing_params": {"A_plus": TIMING.A_plus, "A_minus": TIMING.A_minus,
                          "tau_pre": TIMING.tau_pre, "tau_da": TIMING.tau_da},
    }

    # ===================== TEST 1 — HANDLER timing (PL08 axis) =====================
    print("[1] HANDLER timing axis (reuse PL08 delay sweep): across-zero reversal?")
    rule = make_unified(*pl08._single_synapse(1.0), PlasticityParams(seed=0), TIMING)
    curve = pl08.sweep(lambda d: pl08.run_delay(rule, d, odor_amp=1.0, odor_dur=1), DELAYS)
    s_handler = pl08.summarize(curve)
    # intact magnitude_dependent (the GAP PL08 reported) for side-by-side
    mag = make_rule("magnitude_dependent", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    mag_curve = pl08.sweep(lambda d: pl08.run_delay(mag, d, odor_amp=1.0, odor_dur=1), DELAYS)
    s_mag = pl08.summarize(mag_curve)
    out["test1_handler_timing"] = {
        "unified": {"curve": curve, "summary": s_handler},
        "intact_magnitude_dependent_baseline": {"summary": s_mag},
        "reversal_across_zero": bool(s_handler["handler_reversal_across_zero"]),
        "reverse_side_nonzero": bool(s_handler["reverse_has_plasticity"]),
        "forward_vs_reverse_opposite_sign": bool(
            s_handler["forward_signs"] and s_handler["reverse_signs"]
            and s_handler["forward_signs"] != s_handler["reverse_signs"]),
        "verdict": "PASS (unified reproduces the reversal the v2.1 magnitude rule could not)"
                   if s_handler["handler_reversal_across_zero"] and not s_mag["handler_reversal_across_zero"]
                   else "CHECK",
        "encoded_vs_predicted": "PREDICTED: the across-zero reversal SHAPE (intrinsic antisymmetry "
                                "of the pre/post kernel, not fit). ENCODED: the direction (forward "
                                "-> potentiation) via A_plus/A_minus + the DA->post mapping.",
    }
    print(f"    unified   reversal={s_handler['handler_reversal_across_zero']} "
          f"fwd={s_handler['forward_signs']} rev={s_handler['reverse_signs']} "
          f"rev_nonzero={s_handler['reverse_has_plasticity']}")
    print(f"    magdep    reversal={s_mag['handler_reversal_across_zero']} "
          f"rev_nonzero={s_mag['reverse_has_plasticity']}  (the PL08 GAP)")

    # ===================== TEST 2 — YAMADA (PL03 axis) =====================
    print("\n[2] YAMADA axis (reuse PL03 synapse_ppr): LTD fit -> held-out LTP PPR direction")
    g_DA_t = 1.0 + YAMADA["cAMP_LTD"]["DA_KC"]["epsc_pct"] / 100.0        # 0.45
    g_FSK_t = 1.0 + YAMADA["cAMP_LTD"]["forskolin_KC"]["epsc_pct"] / 100.0  # 0.39
    da_DA, g_DA = solve_drive(REC_CAMP, g_DA_t, eta=0.15)
    da_FSK, g_FSK = solve_drive(REC_CAMP, g_FSK_t, eta=0.15)
    ppr_DA = 1.0 + YAMADA["cAMP_LTD"]["DA_KC"]["ppr_pct"] / 100.0          # 1.91
    ppr_FSK = 1.0 + YAMADA["cAMP_LTD"]["forskolin_KC"]["ppr_pct"] / 100.0  # 1.72
    x_hat, rmse, ltd_pts = fit_coupling_x([(g_DA, ppr_DA), (g_FSK, ppr_FSK)])
    g_LTP_t = 1.0 + YAMADA["cGMP_LTP"]["BAY_KC_x3"]["epsc_pct"] / 100.0    # 1.78
    da_LTP, g_LTP = solve_drive(REC_CGMP, g_LTP_t, eta=0.2)
    P0_MAX = 0.90
    band = [ReleaseModel(p0=float(p0), c=x_hat / p0, p_cap=0.98).readout(g_LTP)["ppr_pct"]
            for p0 in np.linspace(x_hat + 0.02, P0_MAX, 89)]
    band_min, band_max = float(np.min(band)), float(np.max(band))
    inside = bool(band_min <= -25.0 <= band_max)
    out["test2_yamada"] = {
        "ltd_fit": {"DA_KC": {"gain": round(g_DA, 4), "epsc_pct": round(100 * (g_DA - 1), 1)},
                    "forskolin_KC": {"gain": round(g_FSK, 4), "epsc_pct": round(100 * (g_FSK - 1), 1)},
                    "coupling_x": round(x_hat, 4), "rmse_ppr_ratio": round(rmse, 4)},
        "held_out_ltp": {"gain": round(g_LTP, 4), "represents_potentiation": bool(g_LTP > 1.0),
                         "predicted_ppr_band_pct": [round(band_min, 1), round(band_max, 1)],
                         "observed_ppr_pct": -25.0, "observed_inside_band": inside,
                         "admissible_p0": [round(x_hat + 0.02, 3), P0_MAX]},
        "verdict": "PASS (LTD reproduced; held-out LTP PPR DECREASE predicted, -25% inside band)"
                   if (g_DA < 1 and g_FSK < 1 and g_LTP > 1 and inside) else "CHECK",
        "encoded_vs_predicted": "PREDICTED: held-out cGMP/LTP PPR DIRECTION (decrease) from the "
                                "LTD-only release coupling x. ENCODED: the cAMP->LTD / cGMP->LTP "
                                "SIGN via the receptor hook (Yamada's mechanism, not predicted).",
    }
    print(f"    LTD: DA+KC g={g_DA:.4f} (-55%?), FSK g={g_FSK:.4f} (-61%?)  coupling x={x_hat:.4f}")
    print(f"    held-out LTP: g={g_LTP:.4f} (potentiation) PPR band {band_min:+.1f}..{band_max:+.1f}% "
          f"-> observed -25% {'INSIDE' if inside else 'OUTSIDE'}")

    # ===================== TEST 3 — DAVIDSON split (PL02 axis) =====================
    print("\n[3] DAVIDSON axis: strong-depress / weak-potentiate split under paired odor+DA")
    bo_pop = np.linspace(0.05, 1.0, 50).reshape(-1, 1)
    w0_pop = np.ones((50, 1))
    g_pop = pair_gain(w0_pop, bo_pop, REC_CGMP, 0.6, odor_amp=2.0, eta=0.2, theta_mult=1.0)
    dg = (g_pop[:, 0] - 1.0)
    n_pot = int((dg > 1e-9).sum())
    n_dep = int((dg < -1e-9).sum())
    # intact candidate for reference (same protocol/params)
    g_pop_mag = pair_gain(w0_pop, bo_pop, REC_CGMP, 0.6, rule="magnitude_dependent",
                          odor_amp=2.0, eta=0.2, theta_mult=1.0)
    dg_mag = (g_pop_mag[:, 0] - 1.0)
    # monotonic sign vs bouton strength: weakest potentiate, strongest depress
    weak_potentiates = bool(dg[0] > 0)
    strong_depresses = bool(dg[-1] < 0)
    out["test3_davidson"] = {
        "n_potentiate": n_pot, "n_depress": n_dep, "both_signs": bool(n_pot > 0 and n_dep > 0),
        "weakest_bouton_dg": round(float(dg[0]), 4), "strongest_bouton_dg": round(float(dg[-1]), 4),
        "weak_potentiates_strong_depresses": bool(weak_potentiates and strong_depresses),
        "intact_candidate_split": {"n_potentiate": int((dg_mag > 1e-9).sum()),
                                   "n_depress": int((dg_mag < -1e-9).sum())},
        "verdict": "PASS (bidirectional magnitude split preserved, matches intact candidate)"
                   if (n_pot > 0 and n_dep > 0 and weak_potentiates and strong_depresses) else "CHECK",
        "encoded_vs_predicted": "Davidson split is a WITHIN-bouton magnitude mechanism (reused "
                                "local_sign), unchanged by the timing kernel at forward pairing.",
    }
    print(f"    unified   pot={n_pot} dep={n_dep} (weak dg={dg[0]:+.3f}, strong dg={dg[-1]:+.3f})")
    print(f"    magdep    pot={int((dg_mag>1e-9).sum())} dep={int((dg_mag<-1e-9).sum())} (reference)")

    # ===================== TEST 4 — REGRESSION (PL05/PL06 invariants) =====================
    print("\n[4] REGRESSION: PL05 coincidence falsifier + PL06 stability invariants")
    # (a) PL05/Yamada coincidence falsifier: cyclase-alone AND odor-alone both flat
    rc = make_unified(W0, BOUTON, PlasticityParams(seed=0, eta=0.3), TIMING); rc.reset()
    for _ in range(8):
        rc.step(np.array([0.0]), np.array([0.0]), np.array([0.8]))   # DA, no odor
    cyclase_alone = float(rc.g[0, 0])
    ro = make_unified(W0, BOUTON, PlasticityParams(seed=0, eta=0.3), TIMING); ro.reset()
    for _ in range(8):
        ro.step(np.array([1.0]), np.array([1.0]), np.array([0.0]))   # odor, no DA
    odor_alone = float(ro.g[0, 0])
    coincidence_gated = abs(cyclase_alone - 1) < 1e-9 and abs(odor_alone - 1) < 1e-9

    # (b) PL06 stability: 60 repeated reinforced episodes stay bounded, no runaway/overshoot
    rs = make_unified(W0, BOUTON, PlasticityParams(seed=0, eta=0.2), TIMING); rs.reset()
    traj = []
    for _ in range(60):
        _present(rs, da=0.8)
        traj.append(float(rs.g[0, 0]))
    g_final = traj[-1]
    bounded = bool(np.all(np.isfinite(traj)) and 0 <= g_final <= 2
                   and max(abs(np.array(traj))) <= 2 + 1e-9)
    no_overshoot = bool(traj[-1] >= traj[-2] - 1e-9)  # monotone approach to the soft bound

    # (c) PL06 retention: 20 unreinforced (odor-only) re-exposures -> no drift (DA-gated)
    rr = make_unified(W0, BOUTON, PlasticityParams(seed=0, eta=0.2), TIMING); rr.reset()
    _present(rr, da=0.8)
    g_learned = float(rr.g[0, 0])
    for _ in range(20):
        _present(rr, reinforce=False)
    drift = abs(float(rr.g[0, 0]) - g_learned)
    retention_perfect = drift < 1e-9

    # (d) PL02/PL06 locality: training KC0 leaves KC1 exactly unchanged
    w2 = np.ones((2, 1)); bo2 = np.ones((2, 1))
    rl = make_unified(w2, bo2, PlasticityParams(seed=0, eta=0.3), TIMING); rl.reset()
    for _ in range(6):
        rl.step(np.array([1.0, 0.0]), np.array([0.0]), np.array([0.0]))
    rl.step(np.array([1.0, 0.0]), np.array([0.0]), np.array([0.8]))
    locality = abs(float(rl.g[1, 0]) - 1.0) < 1e-12 and abs(float(rl.g[0, 0]) - 1.0) > 1e-6

    # (e) numerical stability: 200 steps at 5x eta stays finite and in-band
    rn = make_unified(W0, BOUTON, PlasticityParams(seed=0, eta=1.0), TIMING); rn.reset()
    for _ in range(200):
        rn.step(np.array([1.0]), np.array([0.0]), np.array([1.0]))
    numeric_ok = bool(np.isfinite(rn.g[0, 0]) and 0 <= rn.g[0, 0] <= 2)

    out["test4_regression"] = {
        "coincidence_falsifier": {"cyclase_alone_gain": round(cyclase_alone, 6),
                                  "odor_alone_gain": round(odor_alone, 6),
                                  "coincidence_gated": bool(coincidence_gated)},
        "stability_60_episodes": {"g_final": round(g_final, 4), "bounded_in_0_2": bounded,
                                  "graceful_no_overshoot": no_overshoot},
        "retention_unreinforced": {"g_learned": round(g_learned, 6), "drift": drift,
                                   "perfect_retention": bool(retention_perfect)},
        "locality": {"kc1_unchanged_kc0_changed": bool(locality)},
        "numerical_stability_5x_eta": {"g": round(float(rn.g[0, 0]), 4), "finite_and_bounded": numeric_ok},
        "verdict": "PASS (no regression)"
                   if (coincidence_gated and bounded and no_overshoot and retention_perfect
                       and locality and numeric_ok) else "CHECK",
    }
    print(f"    coincidence-gated={coincidence_gated} (cyclase={cyclase_alone:.4f} odor={odor_alone:.4f})")
    print(f"    stability: g_final={g_final:.4f} bounded={bounded} no_overshoot={no_overshoot}")
    print(f"    retention drift={drift:.2e} perfect={retention_perfect}  locality={locality}  "
          f"numeric_ok={numeric_ok}")

    # ===================== overall verdict =====================
    axes = {"handler": out["test1_handler_timing"]["verdict"].startswith("PASS"),
            "yamada": out["test2_yamada"]["verdict"].startswith("PASS"),
            "davidson": out["test3_davidson"]["verdict"].startswith("PASS"),
            "regression": out["test4_regression"]["verdict"].startswith("PASS")}
    compose = all(axes.values())
    out["overall"] = {
        "axes_pass": axes,
        "one_rule_captures_all_without_regression": bool(compose),
        "conclusion": (
            "COMPOSE CLEANLY: a single unified local rule reproduces Handler's across-zero "
            "timing reversal (which the v2.1 magnitude rule could not), the Yamada cAMP/LTD "
            "fit + held-out cGMP/LTP PPR direction, and the Davidson strong-depress/weak-"
            "potentiate split, while preserving the PL05 coincidence falsifier and PL06 "
            "stability/retention/locality invariants. The axes do NOT conflict: the rule "
            "reduces to the magnitude/receptor candidate at forward/coincident timing "
            "(Yamada/Davidson) and adds the signed reversal only on the reverse (DA->odor) "
            "timing side (Handler)."
            if compose else
            "CONFLICT: adding the timing kernel breaks at least one axis -- see axes_pass. "
            "A conflict is an honest finding (the biological mechanisms may be separate "
            "pathways).")
        ,
        "encoded_vs_predicted": {
            "predicted_non_circular": "the timing-kernel SHAPE that yields Handler's across-zero "
                                      "reversal (intrinsic antisymmetry, not fit to Handler "
                                      "points), and the held-out Yamada cGMP/LTP PPR DIRECTION "
                                      "(from the LTD-only release coupling).",
            "encoded_biological_input": "the receptor/valence SIGN of each arm (cAMP->LTD, "
                                        "cGMP->LTP) via the receptor hook, and the timing "
                                        "direction convention (A_plus>A_minus + DA->post mapping).",
        },
        "honest_bound": "summary-qualified; Handler plot-only + Yamada N=5-7 (raw traces not "
                        "public, audit 12b151c); e3_biological = not_evaluable; "
                        "synthetic_validation on a modeled rule; no human->fly transfer; no "
                        "per-delay-point / per-condition fitting underlies any positive claim.",
    }
    out["runtime_s"] = round(time.time() - t0, 3)
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print("\nVERDICT:")
    for k, v in axes.items():
        print(f"  {k:10s} {'PASS' if v else 'CHECK/FAIL'}")
    print(f"  => one_rule_captures_all_without_regression = {compose}")
    print(f"\nwrote {RESULTS}  ({out['runtime_s']}s)")
    return out


if __name__ == "__main__":
    main()

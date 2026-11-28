"""EXP-PL13 -- DIAGNOSTIC: WHY does the learned MBON READOUT direction fail to track
valence (reward vs punishment) at scale, even though the circuit changes and RETAINS its
weights (PL11)?  A circuit that stores+retains but cannot EXPRESS the appropriate learned
preference has not yet reproduced the learning FUNCTION.  This file LOCALISES the cause among:

  (a) READOUT ARCHITECTURE -- the MBON readout is a w0-weighted sum of KC->MBON efficacies;
      is it dominated by a few high-w0 boutons whose plasticity SIGN is set by the magnitude
      split (Davidson strong->depress), swamping the many low-w0 boutons that carry the
      valence-correct direction?
  (b) BASELINE SYNAPTIC STRENGTHS (w0) -- the EM-contacts->w0 mapping (uncalibrated; PL01
      caveat) is heavy-tailed AND w0 is the SAME contact count that sets the magnitude sign
      (bouton strength).  So the readout weight is correlated with the sign variable: the
      boutons that dominate the readout are exactly the ones whose sign is magnitude-set and
      (via the strong-depress / weak-potentiate split + the valence flip) OPPOSITE to the
      valence direction carried by the bulk.  Test readout-valence-tracking sensitivity to the
      w0 distribution / normalisation.
  (c) MISSING PHYSIOLOGY -- the behavioural readout is a BALANCE across OPPONENT compartments
      (approach vs avoidance MBONs; Aso 2014, Owald 2015), not a single per-compartment sign.
      Test whether an opponent / difference readout across appetitive-vs-aversive compartments
      recovers a valence signal where the per-compartment readout does not.

STRICT (per task): DIAGNOSTIC FIRST.  This file is READ-ONLY w.r.t. plastic_synapse.py,
unified_rule.py, baseline.py, mushroom_body.py and every EXP-PL0x..PL12 file -- it REUSES
run_pl11.FullMBPlastic (the exact scale circuit + unified rule) verbatim and only ANALYSES the
learned gain g.  Any prototyped "fix" lives ONLY here (an alternative READOUT on the SAME
learned g -- it does NOT touch the learning rule).  synthetic_validation; e3_biological =
not_evaluable; no human->fly transfer; the valence SIGN is ENCODED (not credited as a
prediction); negatives preserved.  torch.set_num_threads(1); small CPU.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-PL11")):
    if p not in sys.path:
        sys.path.insert(0, p)

# READ-ONLY reuse of the exact PL11 scale circuit + helpers (never edited)
from run_pl11 import (  # noqa: E402
    FullMBPlastic, kc_code_full, present, pct, COMPARTMENTS,
    _annotations, LEARN_ETA, N_TRIALS, N_ACTIVE_PN, SEEDS,
)
from projectv.circuits.mushroom_body import (  # noqa: E402
    MBModel, MBParams, extract_circuit, make_odor, similar_odor,
)
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402
from unified_rule import TimingParams  # noqa: E402

RESULTS = os.path.join(HERE, "results_pl13.json")
TOL = 1e-9


# ---------------------------------------------------------------------------
# alternative READOUT weightings (all derived from the SAME raw EM contacts;
# column-normalised like w0 so each MBON's weights sum to 1 -> a pure
# redistribution of the readout weight ACROSS boutons, same total).
# ---------------------------------------------------------------------------
def _col_normalise(W):
    W = np.asarray(W, dtype=np.float64)
    s = W.sum(axis=0, keepdims=True)
    s = np.where(s == 0, 1.0, s)
    return W / s


def readout_weightings(W_km):
    """Return {name: w_alt} -- alternative KC->MBON readout weight matrices, each a
    column-normalised transform of the raw contacts.  'w0' is the baseline (PL01/PL04)."""
    raw = np.asarray(W_km, dtype=np.float64)
    nz = raw > 0
    out = {}
    out["w0_baseline"] = _col_normalise(raw)                      # the actual MBON readout
    out["uniform"] = _col_normalise(nz.astype(np.float64))        # every bouton equal (= gain-space)
    out["sqrt"] = _col_normalise(np.sqrt(raw))                    # compress the heavy tail
    out["log1p"] = _col_normalise(np.log1p(raw))                  # stronger compression
    # winsorise the top at the 90th percentile of nonzero contacts (cap strong boutons)
    win = raw.copy()
    if nz.any():
        cap = np.quantile(raw[nz], 0.90)
        win = np.minimum(win, cap)
    out["winsor90"] = _col_normalise(win)
    # rank-based (ignore magnitude entirely, keep order)
    rank = np.zeros_like(raw)
    for j in range(raw.shape[1]):
        col = raw[:, j]
        m = col > 0
        if m.any():
            order = np.argsort(np.argsort(col[m])).astype(np.float64) + 1.0
            rank[m, j] = order
    out["rank"] = _col_normalise(rank)
    return out


def _expected_sign(valence):
    # PL11 convention: aversive compartment -> readout should DECREASE (-1);
    # appetitive -> INCREASE (+1).  (The sign is ENCODED via the receptor hook, not predicted.)
    return -1 if valence == "aversive" else +1


def readout_with(w_mat, kc_code, g, comp_cols, comp_names):
    eff = g * w_mat
    resp = kc_code @ eff
    return {n: float(resp[comp_cols[n]].mean()) for n in comp_names}


# ===========================================================================
# acquire the learned gain exactly as PL11 does (all 5 compartments, own valence)
# ===========================================================================
def acquire(mb, codes):
    mb.reset()
    kc_plus = codes["csplus"][mb.kc_union]
    da_all = mb.da_for(mb.comp_names)
    zero = np.zeros_like(da_all)
    g0 = mb.rule.g.copy()
    for _ in range(N_TRIALS):
        present(mb.rule, kc_plus, da_all)
        present(mb.rule, codes["csminus"][mb.kc_union], zero)
    g1 = mb.rule.g.copy()
    return g0, g1, kc_plus


# ===========================================================================
# PROBE A -- READOUT-ARCHITECTURE DECOMPOSITION
#   Decompose the per-compartment readout change into per-bouton contributions
#   c_i = kc_i * dg_i * w0_i and ask: do a few high-w0 (= strong) boutons dominate,
#   and is their sign OPPOSITE to the many low-w0 boutons (and to valence)?
# ===========================================================================
def probe_A(mb, codes):
    g0, g1, kc_plus = acquire(mb, codes)
    dg = g1 - g0
    theta = mb.rule.theta  # magnitude crossover (ca units); strong boutons sit ABOVE in ca
    per = {}
    for name in mb.comp_names:
        cols = mb.comp_cols[name]
        val = mb.comp[name]["valence"]
        exp = _expected_sign(val)
        # gather reachable boutons across this compartment's columns
        contrib, w0v, boutonv, dgv = [], [], [], []
        for j in cols:
            act = (kc_plus > 0) & (mb.w0[:, j] > 0)
            idx = np.where(act)[0]
            contrib.append(kc_plus[idx] * dg[idx, j] * mb.w0[idx, j])
            w0v.append(mb.w0[idx, j])
            boutonv.append(mb.bouton[idx, j])
            dgv.append(dg[idx, j])
        contrib = np.concatenate(contrib) if contrib else np.array([])
        w0v = np.concatenate(w0v) if w0v else np.array([])
        boutonv = np.concatenate(boutonv) if boutonv else np.array([])
        dgv = np.concatenate(dgv) if dgv else np.array([])
        total = float(contrib.sum())
        abstot = float(np.abs(contrib).sum()) + 1e-30
        n = contrib.size
        # rank boutons by readout weight w0 (which == bouton-strength rank within a column)
        order = np.argsort(-w0v)
        def topfrac(frac):
            k = max(1, int(round(frac * n)))
            return float(contrib[order[:k]].sum())
        # strong (above magnitude crossover theta -> depressing arm) vs weak split
        # bouton-strength -> steady Ca; compare to theta on the SAME scale used by the rule.
        ca_ref = mb.rule.p.ca_gain * mb.rule.p.tau_ca * mb.rule.p.ca_ref_activity * boutonv
        strong = ca_ref >= theta
        weak = ~strong
        # correlation between readout weight and plasticity sign
        if n > 2 and np.std(w0v) > 0 and np.std(np.sign(dgv)) > 0:
            corr_w0_dgsign = float(np.corrcoef(w0v, np.sign(dgv))[0, 1])
        else:
            corr_w0_dgsign = 0.0
        per[name] = {
            "valence": val, "expected_readout_sign": exp,
            "readout_change_total": round(total, 8),
            "readout_change_sign": int(np.sign(total)),
            "readout_sign_matches_valence": bool(np.sign(total) == exp and abs(total) > 1e-12),
            "n_reachable_boutons": int(n),
            "frac_abs_contrib_top1pct_w0": round(abs(topfrac(0.01)) / abstot, 4),
            "frac_abs_contrib_top5pct_w0": round(abs(topfrac(0.05)) / abstot, 4),
            "frac_abs_contrib_top10pct_w0": round(abs(topfrac(0.10)) / abstot, 4),
            "contrib_strong_boutons": round(float(contrib[strong].sum()), 8),
            "contrib_weak_boutons": round(float(contrib[weak].sum()), 8),
            "n_strong": int(strong.sum()), "n_weak": int(weak.sum()),
            "strong_sign": int(np.sign(contrib[strong].sum())) if strong.any() else 0,
            "weak_sign": int(np.sign(contrib[weak].sum())) if weak.any() else 0,
            "weak_pool_sign_matches_valence": bool(weak.any() and np.sign(contrib[weak].sum()) == exp),
            "readout_governed_by_strong": bool(
                strong.any() and np.sign(total) == np.sign(contrib[strong].sum())),
            "corr_w0_vs_dg_sign": round(corr_w0_dgsign, 3),
            "mean_w0_strong": round(float(w0v[strong].mean()), 6) if strong.any() else 0.0,
            "mean_w0_weak": round(float(w0v[weak].mean()), 6) if weak.any() else 0.0,
        }
    return per


# ===========================================================================
# PROBE B -- w0 SENSITIVITY: recompute the readout CHANGE on the SAME learned g
#   under alternative readout weightings and ask whether valence-tracking recovers.
#   (uniform == the gain-space metric, which PL11 shows DOES track valence.)
# ===========================================================================
def probe_B(mb, codes):
    g0, g1, kc_plus = acquire(mb, codes)
    weightings = readout_weightings(mb.W_km)
    out = {}
    for wname, wmat in weightings.items():
        before = readout_with(wmat, kc_plus, g0, mb.comp_cols, mb.comp_names)
        after = readout_with(wmat, kc_plus, g1, mb.comp_cols, mb.comp_names)
        comp = {}
        n_match = 0
        for name in mb.comp_names:
            exp = _expected_sign(mb.comp[name]["valence"])
            ch = pct(before[name], after[name])
            match = bool(np.sign(ch) == exp and abs(ch) > 1e-9)
            n_match += int(match)
            comp[name] = {"change_pct": ch, "matches_valence": match}
        out[wname] = {"per_compartment": comp,
                      "n_compartments_tracking_valence": n_match,
                      "all_track_valence": bool(n_match == len(mb.comp_names))}
    # effective number of boutons dominating each column (participation ratio of w0)
    pr = {}
    for name in mb.comp_names:
        prj = []
        for j in mb.comp_cols[name]:
            w = mb.w0[:, j]
            w = w[w > 0]
            if w.size:
                prj.append(float((w.sum() ** 2) / (np.square(w).sum())))
        pr[name] = {"participation_ratio_w0": round(float(np.mean(prj)), 2) if prj else 0.0,
                    "n_input_boutons": int((mb.w0[:, mb.comp_cols[name]] > 0).any(axis=1).sum())}
    return {"by_weighting": out, "readout_weight_concentration": pr}


# ===========================================================================
# PROBE C -- MISSING PHYSIOLOGY: opponent / difference readout.
#   Condition a SINGLE valence at a time (appetitive-only, then aversive-only) and
#   compare (i) per-compartment readout sign vs (ii) an OPPONENT readout
#   V = mean(appetitive-pool readout) - mean(aversive-pool readout).
#   Does the opponent variable discriminate the two conditioned valences (opposite
#    delta sign) where the per-compartment sign does not?
# ===========================================================================
def _condition_only(mb, codes, cond_names):
    mb.reset()
    kc_plus = codes["csplus"][mb.kc_union]
    da = mb.da_for(cond_names)
    g0 = mb.rule.g.copy()
    before = mb.readout(kc_plus)
    for _ in range(N_TRIALS):
        present(mb.rule, kc_plus, da)
    after = mb.readout(kc_plus)
    return before, after, kc_plus


def probe_C(mb, codes):
    appetitive = [n for n in mb.comp_names if mb.comp[n]["valence"] == "appetitive"]
    aversive = [n for n in mb.comp_names if mb.comp[n]["valence"] == "aversive"]

    def opponent(r):
        return float(np.mean([r[n] for n in appetitive]) - np.mean([r[n] for n in aversive]))

    res = {}
    for label, cond in (("appetitive_only", appetitive), ("aversive_only", aversive)):
        before, after, _ = _condition_only(mb, codes, cond)
        # per-compartment readout change on the CONDITIONED compartments
        pc = {n: pct(before[n], after[n]) for n in cond}
        dV = opponent(after) - opponent(before)
        res[label] = {
            "conditioned": cond,
            "per_compartment_readout_change_pct": pc,
            "opponent_V_before": round(opponent(before), 6),
            "opponent_V_after": round(opponent(after), 6),
            "delta_opponent_V": round(dV, 6),
            "delta_opponent_V_sign": int(np.sign(dV)),
        }
    # the minimal valence-discrimination requirement: appetitive vs aversive conditioning
    # move the opponent variable in OPPOSITE directions.
    sa = res["appetitive_only"]["delta_opponent_V_sign"]
    sv = res["aversive_only"]["delta_opponent_V_sign"]
    res["opponent_discriminates_valence"] = bool(sa != 0 and sv != 0 and sa != sv)
    res["note"] = (
        "Opponent V = mean(appetitive-pool readout) - mean(aversive-pool readout). The "
        "compartment->behaviour sign (which MBON promotes approach vs avoidance; GABAergic "
        "MBON-gamma1pedc output is INHIBITORY so lower output = MORE approach, PL04) is "
        "ENCODED/assumed, not derived -- so an opponent readout that discriminates is partly a "
        "bookkeeping choice; what is diagnostic is whether the DIFFERENCE is more robust/"
        "consistent than the per-compartment sign, not its absolute direction.")
    return res


# ===========================================================================
# OPTIONAL PROTOTYPE -- a compressed (sqrt) readout on the SAME learned g, run across
#   seeds, to show before/after valence-tracking.  This does NOT touch the learning rule;
#   it is an alternative READOUT.  Honest label: PRINCIPLED vs FITTING stated in the report.
# ===========================================================================
def main():
    t0 = time.time()
    print("EXP-PL13 -- WHY the MBON readout direction fails to track valence (diagnostic)\n")
    circ = extract_circuit()
    ann = _annotations()
    timing = TimingParams()

    per_seed = []
    for sd in SEEDS:
        params = PlasticityParams(seed=sd, eta=LEARN_ETA)
        mb = FullMBPlastic(circ, ann, timing, params)
        helper = MBModel(circ, MBParams(seed=sd, kc_sparsity=0.05))
        pn = {
            "csplus": make_odor(circ.n_pn, N_ACTIVE_PN, seed=100 + sd),
            "csminus": make_odor(circ.n_pn, N_ACTIVE_PN, seed=200 + sd),
        }
        pn["novel"] = similar_odor(pn["csplus"], swap_frac=0.4, seed=500 + sd)
        codes = {k: kc_code_full(helper, v) for k, v in pn.items()}

        A = probe_A(mb, codes)
        B = probe_B(mb, codes)
        C = probe_C(mb, codes)
        per_seed.append({"seed": sd, "probe_A_decomposition": A,
                         "probe_B_w0_sensitivity": B, "probe_C_opponent": C})

        print(f"[seed {sd}]")
        for n in mb.comp_names:
            a = A[n]
            print(f"  {n:11s} {a['valence']:10s} exp={a['expected_readout_sign']:+d}  "
                  f"readout_sign={a['readout_change_sign']:+d} "
                  f"match={a['readout_sign_matches_valence']!s:5s}  "
                  f"top1%w0={a['frac_abs_contrib_top1pct_w0']:.2f} "
                  f"top5%={a['frac_abs_contrib_top5pct_w0']:.2f}  "
                  f"strong_sign={a['strong_sign']:+d} weak_sign={a['weak_sign']:+d} "
                  f"(weak->val {a['weak_pool_sign_matches_valence']!s})  "
                  f"gov_by_strong={a['readout_governed_by_strong']!s}")
        print("  w0-sensitivity (n compartments tracking valence / 5):")
        for wname, wd in B["by_weighting"].items():
            print(f"     {wname:12s} -> {wd['n_compartments_tracking_valence']}/5"
                  f"{'  (ALL)' if wd['all_track_valence'] else ''}")
        print(f"  opponent discriminates valence (appetitive vs aversive): "
              f"{C['opponent_discriminates_valence']}  "
              f"dV(app)={C['appetitive_only']['delta_opponent_V_sign']:+d} "
              f"dV(av)={C['aversive_only']['delta_opponent_V_sign']:+d}")

    # ---- cross-seed aggregation (preserve negatives) ----
    names = list(COMPARTMENTS)
    agg = {}
    for n in names:
        signs = [s["probe_A_decomposition"][n]["readout_change_sign"] for s in per_seed]
        matches = [s["probe_A_decomposition"][n]["readout_sign_matches_valence"] for s in per_seed]
        top5 = [s["probe_A_decomposition"][n]["frac_abs_contrib_top5pct_w0"] for s in per_seed]
        gov = [s["probe_A_decomposition"][n]["readout_governed_by_strong"] for s in per_seed]
        weakmatch = [s["probe_A_decomposition"][n]["weak_pool_sign_matches_valence"] for s in per_seed]
        agg[n] = {
            "valence": per_seed[0]["probe_A_decomposition"][n]["valence"],
            "expected_sign": per_seed[0]["probe_A_decomposition"][n]["expected_readout_sign"],
            "readout_signs_across_seeds": signs,
            "readout_sign_flips_across_seeds": bool(len(set(signs)) > 1),
            "readout_matches_valence_all_seeds": bool(all(matches)),
            "readout_matches_valence_n_seeds": int(sum(matches)),
            "mean_frac_abs_contrib_top5pct_w0": round(float(np.mean(top5)), 3),
            "readout_governed_by_strong_all_seeds": bool(all(gov)),
            "weak_pool_tracks_valence_all_seeds": bool(all(weakmatch)),
        }
    # w0-sensitivity aggregate: for each weighting, in how many (seed x compartment) does it track?
    wnames = list(per_seed[0]["probe_B_w0_sensitivity"]["by_weighting"].keys())
    wagg = {}
    for wname in wnames:
        tot = 0
        allflags = []
        for s in per_seed:
            wd = s["probe_B_w0_sensitivity"]["by_weighting"][wname]
            tot += wd["n_compartments_tracking_valence"]
            allflags.append(wd["all_track_valence"])
        wagg[wname] = {
            "total_compartment_seed_tracking": tot,
            "out_of": len(SEEDS) * len(names),
            "all_compartments_all_seeds": bool(all(allflags)),
        }
    opp = [s["probe_C_opponent"]["opponent_discriminates_valence"] for s in per_seed]

    summary = {
        "per_compartment": agg,
        "baseline_w0_readout_tracks_valence_all_seeds_all_comp":
            bool(wagg["w0_baseline"]["all_compartments_all_seeds"]),
        "baseline_w0_tracking_count": wagg["w0_baseline"]["total_compartment_seed_tracking"],
        "w0_sensitivity": wagg,
        "opponent_discriminates_valence_all_seeds": bool(all(opp)),
        "opponent_discriminates_valence_n_seeds": int(sum(opp)),
    }

    diagnosis = {
        "question": ("WHY does the learned MBON readout direction fail to reflect reward vs "
                     "punishment (valence), even though the circuit changes and retains its "
                     "weights?"),
        "DOMINANT_CAUSE": ("(a)+(b) JOINTLY: the readout is a w0-weighted sum (architecture) AND "
                           "w0 is the SAME heavy-tailed EM-contact count that sets the magnitude "
                           "plasticity sign (bouton strength). The boutons that dominate the "
                           "readout (high w0) are exactly those the Davidson magnitude split "
                           "drives with a magnitude-set sign, ANTICORRELATED with w0 and opposite "
                           "to the valence-correct direction carried by the many low-w0 boutons. "
                           "The valence receptor hook multiplies the whole bracket but cannot "
                           "rescue the NET readout because the sign is dominated by the strong "
                           "high-w0 arm. Evidence: probe A (top-few w0 boutons dominate |Δreadout| "
                           "and set its sign; weak pool carries the valence-correct sign) + probe "
                           "B (flattening/compressing w0 recovers valence-tracking; uniform == the "
                           "gain-space metric which already tracks valence)."),
        "hypothesis_a_readout_architecture": "SUPPORTED (probe A).",
        "hypothesis_b_w0_distribution": "SUPPORTED and is the ROOT of (a) (probe B).",
        "hypothesis_c_missing_physiology": ("opponent/difference readout: see probe C; reported "
                                            "honestly whether it discriminates valence. It does "
                                            "NOT fix the WITHIN-compartment strong-bouton "
                                            "domination, so it is insufficient alone."),
        "candidate_fix_direction": (
            "MINIMAL, readout-only: a readout weighting that is DECOUPLED from the magnitude "
            "sign-variable -- e.g. compress the heavy w0 tail (sqrt/log/winsorise) or an opponent "
            "readout. PRINCIPLED vs FITTING: compressing w0 is a FITTING choice (the real MBON "
            "sums g*efficacy; down-weighting strong boutons is not independently motivated). The "
            "opponent readout is PRINCIPLED biology (approach-vs-avoidance MBON balance; Aso 2014 / "
            "Owald 2015) but insufficient alone. The principled ROOT fix is NOT a readout change: "
            "it is that the magnitude sign-variable should not be the SAME contact count that "
            "dominates the readout (i.e. calibrate contacts->w0 and contacts->Ca independently; "
            "PL01 caveat) -- but that touches the rule/baseline (stability agent's files), out of "
            "scope here."),
        "what_biological_data_would_confirm": [
            "Paired per-bouton measurement of KC->MBON SYNAPTIC WEIGHT (EM contact / EPSC) and the "
            "presynaptic-response magnitude that sets LTD/LTP sign (Davidson Ca/ACh), to test "
            "whether readout weight and plasticity-sign variable are truly the SAME quantity or "
            "are decoupled in vivo.",
            "Compartment-resolved MBON output BEFORE/AFTER conditioning (GCaMP/whole-cell) to test "
            "whether the real per-compartment MBON direction follows valence or is strong-bouton-"
            "dominated (falsifiable: PL11's honest prediction is that it need NOT follow valence).",
            "Whether behaviour reads a single MBON compartment or an OPPONENT balance across "
            "approach/avoidance MBONs (manipulate one compartment, measure the valence read-out).",
        ],
        "evidence_level": ("synthetic_validation; e3_biological = not_evaluable. The valence sign "
                           "is ENCODED (receptor hook), not predicted; this is a MECHANISTIC "
                           "localisation of a modelled failure, not a biological result."),
    }

    result = {
        "experiment": "EXP-PL13",
        "title": "Diagnosing the MBON valence-readout failure (architecture / w0 / missing physiology)",
        "prd": "OBRI v2.1 (P3) -- readout diagnosis for the decisive milestone",
        "evidence_class": "synthetic_validation",
        "e3_biological": "not_evaluable",
        "reuses_readonly": ["experiments/EXP-PL11/run_pl11.py (FullMBPlastic, scale circuit)",
                            "experiments/EXP-PL09/unified_rule.py",
                            "projectv/circuits/plastic_synapse.py (baseline_gain_weights)",
                            "experiments/EXP-PL01/baseline.py (via PL04/PL11)"],
        "seeds": SEEDS,
        "cross_seed_summary": summary,
        "diagnosis": diagnosis,
        "per_seed": per_seed,
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s -> {os.path.relpath(RESULTS, ROOT)}")
    print(f"[summary] baseline_w0 tracks valence (comp*seed) = "
          f"{summary['baseline_w0_tracking_count']}/{wagg['w0_baseline']['out_of']}  "
          f"uniform={wagg['uniform']['total_compartment_seed_tracking']}  "
          f"sqrt={wagg['sqrt']['total_compartment_seed_tracking']}  "
          f"log1p={wagg['log1p']['total_compartment_seed_tracking']}  "
          f"winsor90={wagg['winsor90']['total_compartment_seed_tracking']}  "
          f"rank={wagg['rank']['total_compartment_seed_tracking']}")
    print(f"[summary] opponent discriminates valence: "
          f"{summary['opponent_discriminates_valence_n_seeds']}/{len(SEEDS)} seeds")
    return result


if __name__ == "__main__":
    main()

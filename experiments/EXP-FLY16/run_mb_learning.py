"""EXP-FLY16 — Associative learning in the fly mushroom body (real connectome structure).

Demonstrates dopamine-gated KC->MBON associative depression in the MB sub-circuit extracted
from the FlyWire/Shiu 630 connectome (PRD v2.0 Workstream E, M5). Shows ACQUISITION (CS+ vs
CS- discrimination), RETENTION/forgetting, and SPECIFICITY (generalisation to a similar odor),
using a targeted MBON-readout probe (TC06 lesson).

HONEST SCOPE: connectome STRUCTURE is real/measured; learning DYNAMICS are a biologically-
motivated MODEL. Evidence = `synthetic_validation` with real connectome structure, NOT
biological-learning validation. We do not claim to reconstruct a real fly's memory.

Run: .venv/bin/python experiments/EXP-FLY16/run_mb_learning.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from projectv.circuits.mushroom_body import (  # noqa: E402
    MBModel, MBParams, extract_circuit, make_odor, similar_odor,
)

RESULTS = os.path.join(os.path.dirname(__file__), "results_mb_learning.json")


def readout_scalar(model, kc, mbon_idx):
    """Learned-pathway probe: mean MBON response over the DAN-targeted compartment."""
    r = model.mbon_readout(kc)
    return float(r[mbon_idx].mean()) if len(mbon_idx) else float(r.mean())


def main():
    t0 = time.time()
    print("EXP-FLY16 — MB associative learning (FlyWire/Shiu 630 connectome structure)\n")
    circ = extract_circuit()
    counts = circ.counts()
    print("[1] MB circuit identified in the connectome (real structure):")
    for k, v in counts.items():
        print(f"      {k:16s}: {v:,}")

    p = MBParams(kc_sparsity=0.05, eta=0.20, tau_recover=60.0, seed=0)
    model = MBModel(circ, p)

    # --- define odors (PN activation patterns); derive sparse KC codes from real PN->KC ---
    n_active = 40
    pn_csplus = make_odor(circ.n_pn, n_active, seed=1)              # CS+ (reinforced)
    pn_csminus = make_odor(circ.n_pn, n_active, seed=2)            # CS- (unpaired control)
    pn_similar = similar_odor(pn_csplus, swap_frac=0.4, seed=3)    # similar to CS+ (specificity)
    kc_plus = model.kc_code(pn_csplus)
    kc_minus = model.kc_code(pn_csminus)
    kc_sim = model.kc_code(pn_similar)

    def overlap(a, b):
        sa, sb = set(np.where(a > 0)[0]), set(np.where(b > 0)[0])
        return len(sa & sb) / max(1, len(sa | sb))
    kc_stats = {
        "n_kc_active_csplus": int((kc_plus > 0).sum()),
        "jaccard_csplus_csminus": round(overlap(kc_plus, kc_minus), 3),
        "jaccard_csplus_similar": round(overlap(kc_plus, kc_sim), 3),
    }
    print(f"\n[2] Odor KC codes (sparse, from real PN->KC wiring): {kc_stats}")

    # --- reinforcement: activate a SPECIFIC DAN channel (one compartment's worth of DANs);
    #     which MBON compartment the memory is written to is set by the real DAN->MBON wiring ---
    n_dan_on = max(1, int(0.10 * circ.n_dan))
    dan_pattern = np.zeros(circ.n_dan)
    dan_pattern[:n_dan_on] = 1.0
    mbon_idx = model.dan_targeted_mbons(dan_pattern, frac=0.10)       # targeted compartment
    untargeted_idx = np.array([i for i in range(circ.n_mbon) if i not in set(mbon_idx)])
    print(f"      reinforcement DAN channel: {n_dan_on}/{circ.n_dan} DANs active -> "
          f"targeted MBON compartment {len(mbon_idx)}/{circ.n_mbon} "
          f"(untargeted {len(untargeted_idx)})")

    # --- BEFORE training: targeted MBON readout for each odor ---
    before = {
        "csplus": readout_scalar(model, kc_plus, mbon_idx),
        "csminus": readout_scalar(model, kc_minus, mbon_idx),
        "similar": readout_scalar(model, kc_sim, mbon_idx),
    }

    # --- TRAIN: pair CS+ with DAN; CS- presented WITHOUT DAN (no plasticity) ---
    n_trials = 20
    acq_curve = []
    for i in range(n_trials):
        model.train_trial(kc_plus, dan_pattern)                   # CS+ paired with reinforcement
        # CS- unpaired: a presentation with zero DAN produces no depression (shown explicitly)
        model.train_trial(kc_minus, np.zeros(circ.n_dan))
        acq_curve.append({
            "trial": i + 1,
            "csplus": readout_scalar(model, kc_plus, mbon_idx),
            "csminus": readout_scalar(model, kc_minus, mbon_idx),
        })
    after = {
        "csplus": readout_scalar(model, kc_plus, mbon_idx),
        "csminus": readout_scalar(model, kc_minus, mbon_idx),
        "similar": readout_scalar(model, kc_sim, mbon_idx),
    }

    def pct_change(a, b):
        return round(100.0 * (b - a) / a, 2) if a else 0.0
    acquisition = {
        "csplus_change_pct": pct_change(before["csplus"], after["csplus"]),
        "csminus_change_pct": pct_change(before["csminus"], after["csminus"]),
        "similar_change_pct": pct_change(before["similar"], after["similar"]),
    }
    print("\n[3] ACQUISITION (targeted MBON readout, % change after training):")
    print(f"      CS+ (paired)     : {acquisition['csplus_change_pct']:+.1f}%  "
          f"({before['csplus']:.4f} -> {after['csplus']:.4f})")
    print(f"      CS- (unpaired)   : {acquisition['csminus_change_pct']:+.1f}%  "
          f"({before['csminus']:.4f} -> {after['csminus']:.4f})")
    print(f"      similar odor     : {acquisition['similar_change_pct']:+.1f}%  (specificity)")

    # --- INTERNAL trace: KC->MBON weight change = the memory ---
    dg = 1.0 - model.g                                            # depression magnitude
    # depression concentrated on CS+-active KCs onto targeted MBONs?
    active_kc = kc_plus > 0
    dep_on_targeted = dg[:, mbon_idx] if len(mbon_idx) else dg
    internal = {
        "n_synapses_depressed": int((dg > 1e-3).sum()),
        "mean_depression_csplus_kc": round(float(dep_on_targeted[active_kc].mean()), 4),
        "mean_depression_other_kc": round(float(dep_on_targeted[~active_kc].mean()), 4),
        "total_memory_trace_L1": round(float(dg.sum()), 2),
    }
    # other-KC depression is exactly 0 (those KCs never co-active with DAN) -> perfectly
    # CS+-specific; report "inf" rather than a spurious 1e9 from the epsilon.
    internal["depression_specificity_ratio"] = (
        "inf (other-KC depression exactly 0)" if internal["mean_depression_other_kc"] == 0.0
        else round(internal["mean_depression_csplus_kc"] / internal["mean_depression_other_kc"], 1))
    # compartment specificity: CS+ readout change in TARGETED vs UNTARGETED MBONs
    r_before_t = float(model.mbon_readout(kc_plus)[mbon_idx].mean()) if len(mbon_idx) else 0.0
    # (model.g is trained; recompute 'before' readout from a naive copy of g)
    g_now = model.g.copy()
    model.reset()
    naive_t = float(model.mbon_readout(kc_plus)[mbon_idx].mean()) if len(mbon_idx) else 0.0
    naive_u = float(model.mbon_readout(kc_plus)[untargeted_idx].mean()) if len(untargeted_idx) else 0.0
    model.g = g_now
    internal["csplus_readout_targeted_naive_vs_trained"] = [round(naive_t, 4), round(r_before_t, 4)]
    internal["csplus_readout_untargeted_naive_vs_trained"] = [
        round(naive_u, 4),
        round(float(model.mbon_readout(kc_plus)[untargeted_idx].mean()), 4) if len(untargeted_idx) else 0.0]
    print("\n[4] INTERNAL memory trace (KC->MBON weight change):")
    print(f"      depressed synapses: {internal['n_synapses_depressed']:,}; "
          f"CS+-KC depression {internal['mean_depression_csplus_kc']} vs "
          f"other-KC {internal['mean_depression_other_kc']} "
          f"(ratio {internal['depression_specificity_ratio']}x)")
    print(f"      compartment-specific: CS+ readout in TARGETED MBONs "
          f"{naive_t:.4f}->{r_before_t:.4f}; in UNTARGETED MBONs "
          f"{internal['csplus_readout_untargeted_naive_vs_trained'][0]:.4f}->"
          f"{internal['csplus_readout_untargeted_naive_vs_trained'][1]:.4f} (memory is localized)")

    # --- RETENTION / forgetting: recover over rest, probe CS+ readout at delays ---
    delays = [0, 15, 30, 60, 120, 240]
    retention = []
    g_trained = model.g.copy()
    for d in delays:
        model.g = g_trained.copy()
        if d > 0:
            model.rest(d)
        val = readout_scalar(model, kc_plus, mbon_idx)
        retention.append({"delay": d,
                          "csplus_readout": round(val, 4),
                          "memory_retained_frac": round(
                              (val - after["csplus"]) and
                              (before["csplus"] - val) / (before["csplus"] - after["csplus"])
                              if before["csplus"] != after["csplus"] else 0.0, 3)})
    model.g = g_trained
    print("\n[5] RETENTION / forgetting (CS+ readout recovers toward naive):")
    for r in retention:
        print(f"      delay {r['delay']:4d}: readout {r['csplus_readout']:.4f}  "
              f"retained {r['memory_retained_frac']*100:4.0f}%")

    # --- SPECIFICITY summary: discrimination index ---
    discrimination = {
        "csplus_vs_csminus_change_ratio": round(
            abs(acquisition["csplus_change_pct"]) /
            (abs(acquisition["csminus_change_pct"]) + 1e-9), 1),
        "generalisation_to_similar_frac": round(
            acquisition["similar_change_pct"] / acquisition["csplus_change_pct"], 3)
        if acquisition["csplus_change_pct"] else 0.0,
    }
    print("\n[6] SPECIFICITY: CS+ changes "
          f"{discrimination['csplus_vs_csminus_change_ratio']}x more than CS-; "
          f"similar odor generalises {discrimination['generalisation_to_similar_frac']*100:.0f}% "
          "of CS+ (partial, overlap-driven).")

    result = {
        "experiment": "EXP-FLY16",
        "evidence_class": "synthetic_validation",
        "scope": ("real connectome STRUCTURE (FlyWire/Shiu 630) + biologically-motivated MODEL "
                  "learning dynamics; NOT biological-learning validation; no real fly memory "
                  "reconstructed"),
        "e3_biological": "not_evaluable (no biological fly-learning recording to validate against)",
        "circuit_counts": counts,
        "kc_code_stats": kc_stats,
        "n_dan_targeted_mbons": int(len(mbon_idx)),
        "params": {"kc_sparsity": p.kc_sparsity, "eta": p.eta, "tau_recover": p.tau_recover,
                   "n_train_trials": n_trials, "n_pn_active_per_odor": n_active},
        "plasticity_rule": ("dopamine-gated associative depression: "
                            "dg_ij = -eta * r_KC_i * d_j * g_ij (d_j = compartmental DAN from "
                            "real DAN->MBON wiring); recovery dg_ij = (1-g_ij)/tau_recover"),
        "three_level": {
            "output": {"before": before, "after": after, "acquisition_pct": acquisition},
            "functional": {"discrimination": discrimination,
                           "acquisition_curve": acq_curve,
                           "retention": retention},
            "internal": internal,
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s  ->  {RESULTS}")
    return result


if __name__ == "__main__":
    main()

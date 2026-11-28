"""EXP-PL02 — Local three-factor plasticity on the real MB circuit (OBRI PRD v2.1 §6).

Runs the PL02 protocol battery (odor-alone / DA-alone / paired / odor->DA / DA->odor /
activity levels / DA compartments) for the FIVE interchangeable LOCAL rules in
``projectv/circuits/plastic_synapse.py`` on the MB sub-circuit extracted from the
FlyWire/Shiu 630 connectome (reused read-only via ``extract_circuit``).

For each rule x protocol it records which KC->MBON synapses STRENGTHEN / WEAKEN /
stay UNCHANGED, and it verifies the KEY v2.1 advance: the magnitude-dependent rule
produces BOTH signs (strong boutons depress, weak boutons potentiate) where the
unidirectional three-factor and the Hebbian rule cannot. Plus local-update, numerical-
stability and reproducibility checks, and the sign-split as a function of presynaptic
response magnitude.

HONEST SCOPE (§6): COMPUTATIONAL learning with biologically-motivated local rules on
real connectome STRUCTURE. NOT fit to any biological data; NOT biological-mechanism
reconstruction (that is PL03). Evidence class = synthetic_validation.

Run: .venv/bin/python experiments/EXP-PL02/run_pl02.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from projectv.circuits.mushroom_body import (  # noqa: E402  (read-only reuse)
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402
    ObservationModel, PlasticityParams, RULES, baseline_gain_weights, make_rule,
)

RESULTS = os.path.join(os.path.dirname(__file__), "results_pl02.json")
TOL = 1e-6  # gain-change threshold for strengthen/weaken/unchanged classification


# ---------------------------------------------------------------------------
# protocol harness — present a schedule of (pre, da) phases as LOCAL steps
# ---------------------------------------------------------------------------

def _post(rule, kc):
    """Local postsynaptic (MBON) activity under current efficacy — used by Hebb/STDP."""
    return kc @ rule.weights()


def run_protocol(rule, kc, d, schedule, dt=1.0):
    """Apply a schedule of phases to ``rule`` (resets first). Returns gain change dg.

    schedule: list of (phase, n_steps) with phase in {"odor","da","paired","blank"}.
    Each step uses ONLY local vectors (pre=kc or 0, post=MBON activity, da=d or 0)."""
    rule.reset()
    g0 = rule.gain().copy()
    zero_pre = np.zeros_like(kc)
    zero_da = np.zeros_like(d)
    for phase, n in schedule:
        for _ in range(n):
            if phase == "odor":
                pre, da = kc, zero_da
            elif phase == "da":
                pre, da = zero_pre, d
            elif phase == "paired":
                pre, da = kc, d
            else:  # blank
                pre, da = zero_pre, zero_da
            rule.step(pre, _post(rule, pre), da, dt=dt)
    return rule.gain() - g0


def classify(dg, mask=None):
    """Count synapses that strengthen / weaken / stay unchanged (within TOL)."""
    v = dg[mask] if mask is not None else dg.ravel()
    return {
        "n_strengthen": int((v > TOL).sum()),
        "n_weaken": int((v < -TOL).sum()),
        "n_unchanged": int((np.abs(v) <= TOL).sum()),
        "mean_dg_up": round(float(v[v > TOL].mean()), 6) if (v > TOL).any() else 0.0,
        "mean_dg_down": round(float(v[v < -TOL].mean()), 6) if (v < -TOL).any() else 0.0,
        "bidirectional": bool((v > TOL).any() and (v < -TOL).any()),
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def build_inputs(seed=0):
    """Extract the real circuit and build a CS+ KC code + a DA compartment pattern."""
    circ = extract_circuit()
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    helper = MBModel(circ, MBParams(seed=seed))       # read-only: kc_code + DA compartments
    kc = helper.kc_code(make_odor(circ.n_pn, 40, seed=1 + seed))
    # reinforcement: one DAN channel -> compartmental DA from the REAL DAN->MBON wiring
    dan = np.zeros(circ.n_dan)
    dan[: max(1, int(0.10 * circ.n_dan))] = 1.0
    d = dan @ helper.dan_mbon
    if d.max() > 0:
        d = d / d.max()
    targeted = helper.dan_targeted_mbons(dan, frac=0.10)
    # a SECOND, different DA compartment (different DAN channel)
    dan2 = np.zeros(circ.n_dan)
    dan2[-max(1, int(0.10 * circ.n_dan)):] = 1.0
    d2 = dan2 @ helper.dan_mbon
    if d2.max() > 0:
        d2 = d2 / d2.max()
    targeted2 = helper.dan_targeted_mbons(dan2, frac=0.10)
    return circ, w0, bouton, kc, d, targeted, d2, targeted2


def main():
    t0 = time.time()
    print("EXP-PL02 — local three-factor plasticity on the real MB circuit\n")
    circ, w0, bouton, kc, d, targeted, d2, targeted2 = build_inputs(seed=0)
    counts = circ.counts()
    print("[1] MB circuit (real FlyWire/Shiu 630 structure):", counts)
    plastic_mask = w0 > 0
    active_kc = kc > 0
    # the synapses a paired CS+/DA trial can touch: active KC x DA-targeted compartment
    touch = np.zeros_like(w0, dtype=bool)
    touch[np.ix_(active_kc, targeted)] = True
    touch &= plastic_mask
    print(f"    plastic KC->MBON synapses: {int(plastic_mask.sum()):,}; "
          f"CS+/DA-reachable: {int(touch.sum()):,} "
          f"(active KC {int(active_kc.sum())}, targeted MBON {len(targeted)})")

    params = PlasticityParams(seed=0)
    protocols = {
        "odor_alone":  [("odor", 6)],
        "da_alone":    [("da", 6)],
        "paired":      [("paired", 6)],
        "odor_then_da": [("odor", 4), ("da", 4)],
        "da_then_odor": [("da", 4), ("odor", 4)],
    }

    # ---- battery over the five rules x protocols ----
    battery = {}
    for rname in ["fixed", "hebbian", "stdp", "three_factor", "magnitude_dependent"]:
        rule = make_rule(rname, w0, bouton, params)
        battery[rname] = {"da_gated": rule.da_gated, "bidirectional_capable": rule.bidirectional}
        for pname, sched in protocols.items():
            dg = run_protocol(rule, kc, d, sched)
            # classify over the reachable synapses (and overall for sanity)
            battery[rname][pname] = {
                "reachable": classify(dg, touch),
                "all_plastic": classify(dg, plastic_mask),
                "max_abs_dg": round(float(np.abs(dg).max()), 6),
            }
    print("\n[2] Protocol battery (reachable-synapse sign counts):")
    for rname, rres in battery.items():
        print(f"  {rname:20s} (DA-gated={rres['da_gated']}):")
        for pname in protocols:
            c = rres[pname]["reachable"]
            print(f"      {pname:12s}  +{c['n_strengthen']:5d} / -{c['n_weaken']:5d} / "
                  f"={c['n_unchanged']:5d}   bidir={c['bidirectional']}")

    # ---- KEY test: paired-trial sign-split, magnitude-dependent vs the rest ----
    print("\n[3] KEY — paired odor+DA, which rules produce BOTH signs?")
    sign_split = {}
    for rname in RULES:
        rule = make_rule(rname, w0, bouton, params)
        dg = run_protocol(rule, kc, d, protocols["paired"])
        c = classify(dg, touch)
        sign_split[rname] = c
        print(f"      {rname:20s} up={c['n_strengthen']:5d} down={c['n_weaken']:5d} "
              f"-> BIDIRECTIONAL={c['bidirectional']}")

    # ---- sign-split as a function of presynaptic response magnitude (the Davidson claim) ----
    rule = make_rule("magnitude_dependent", w0, bouton, params)
    dg = run_protocol(rule, kc, d, protocols["paired"])
    ca = rule.ca                                   # local presynaptic Ca proxy (plasticity-side)
    idx = np.where(touch)
    ca_t, dg_t = ca[idx], dg[idx]
    order = np.argsort(ca_t)
    ca_s, dg_s = ca_t[order], dg_t[order]
    nb = 8
    edges = np.quantile(ca_s, np.linspace(0, 1, nb + 1))
    mag_curve = []
    for b in range(nb):
        lo, hi = edges[b], edges[b + 1]
        m = (ca_s >= lo) & (ca_s <= hi if b == nb - 1 else ca_s < hi)
        if m.any():
            mag_curve.append({
                "ca_lo": round(float(lo), 5), "ca_hi": round(float(hi), 5),
                "n": int(m.sum()),
                "mean_dg": round(float(dg_s[m].mean()), 6),
                "frac_potentiate": round(float((dg_s[m] > TOL).mean()), 3),
                "frac_depress": round(float((dg_s[m] < -TOL).mean()), 3),
            })
    print("\n[4] magnitude-dependent sign-split vs presynaptic Ca proxy "
          f"(theta={rule.theta:.4f}, width={rule.sign_width:.4f}):")
    for row in mag_curve:
        bar = "POT" if row["mean_dg"] > 0 else "DEP"
        print(f"      Ca[{row['ca_lo']:.4f},{row['ca_hi']:.4f}] n={row['n']:4d} "
              f"mean_dg={row['mean_dg']:+.5f} {bar} "
              f"(pot {row['frac_potentiate']*100:.0f}% / dep {row['frac_depress']*100:.0f}%)")

    # ---- different activity levels: does the split shift with drive? ----
    activity = {}
    for lvl in [0.3, 1.0, 2.0]:
        rule = make_rule("magnitude_dependent", w0, bouton, params)
        dg = run_protocol(rule, kc * lvl, d, protocols["paired"])
        c = classify(dg, touch)
        activity[f"x{lvl}"] = {"n_strengthen": c["n_strengthen"], "n_weaken": c["n_weaken"],
                               "frac_depress_of_changed": round(
                                   c["n_weaken"] / max(1, c["n_strengthen"] + c["n_weaken"]), 3)}
    print("\n[5] activity levels (magnitude-dependent; higher drive -> more boutons 'strong'->depress):")
    for k, v in activity.items():
        print(f"      {k:5s} up={v['n_strengthen']:5d} down={v['n_weaken']:5d} "
              f"depress-frac={v['frac_depress_of_changed']}")

    # ---- different DA compartments: memory localizes to the reinforced compartment ----
    compartments = {}
    touch2 = np.zeros_like(w0, dtype=bool)
    touch2[np.ix_(active_kc, targeted2)] = True
    touch2 &= plastic_mask
    for label, dd, tmask, tset in [("compartment_A", d, touch, targeted),
                                   ("compartment_B", d2, touch2, targeted2)]:
        rule = make_rule("magnitude_dependent", w0, bouton, params)
        dg = run_protocol(rule, kc, dd, protocols["paired"])
        # change inside the targeted compartment vs outside
        in_c = classify(dg, tmask)
        out_mask = plastic_mask & ~tmask
        n_out_changed = int((np.abs(dg[out_mask]) > TOL).sum())
        compartments[label] = {"targeted_mbons": int(len(tset)),
                               "changed_in_compartment": in_c["n_strengthen"] + in_c["n_weaken"],
                               "changed_outside": n_out_changed,
                               "bidirectional": in_c["bidirectional"]}
    print("\n[6] DA compartments (memory written only to the reinforced compartment):")
    for k, v in compartments.items():
        print(f"      {k}: changed in-compartment={v['changed_in_compartment']:5d}, "
              f"outside={v['changed_outside']:5d}, bidir={v['bidirectional']}")

    # ---- verification: locality, stability, reproducibility, bounds, Ca!=weight ----
    verify = run_verification(w0, bouton, kc, d, touch, protocols)
    print("\n[7] verification:")
    for k, v in verify.items():
        print(f"      {k}: {v}")

    result = {
        "experiment": "EXP-PL02",
        "evidence_class": "synthetic_validation",
        "scope": ("real connectome STRUCTURE (FlyWire/Shiu 630) + biologically-MOTIVATED local "
                  "plasticity rules; COMPUTATIONAL learning only; NOT fit to biological data; NOT "
                  "biological-mechanism reconstruction (that is PL03). dopamine != positive "
                  "reward; reward does NOT strengthen every synapse; Ca/ACh/efficacy kept "
                  "separate; efficacy change != new structural synapse."),
        "e3_biological": "not_evaluable (no biological plasticity recording fit/validated here)",
        "circuit_counts": counts,
        "rules": {k: {"da_gated": v.da_gated, "bidirectional_capable": v.bidirectional,
                      "doc": v.__doc__.split('.')[0]}
                  for k, v in [(n, RULES[n]) for n in RULES]},
        "generic_form": "Delta_g_ij = eta * e_ij(t) * M_ij(t)",
        "params": {k: getattr(params, k) for k in vars(params)},
        "battery": battery,
        "paired_sign_split": sign_split,
        "magnitude_sign_curve": {"theta": round(float(rule.theta), 5),
                                 "width": round(float(rule.sign_width), 5),
                                 "bins": mag_curve},
        "activity_levels": activity,
        "da_compartments": compartments,
        "verification": verify,
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


def run_verification(w0, bouton, kc, d, touch, protocols):
    """Local-update, stability, reproducibility, bounds, and Ca!=weight checks."""
    params = PlasticityParams(seed=0)
    out = {}

    # (i) LOCALITY in the presynaptic index: silence one active KC for the whole trial
    #     -> that KC's entire row of gain changes stays exactly 0 (no network backprop).
    active_kcs = np.where(kc > 0)[0]
    silence = active_kcs[0]
    kc_sil = kc.copy(); kc_sil[silence] = 0.0
    locality_pre_ok = True
    for rname in RULES:
        rule = make_rule(rname, w0, bouton, params)
        dg = run_protocol(rule, kc_sil, d, protocols["paired"])
        if np.abs(dg[silence]).max() > 0:
            locality_pre_ok = False
    out["locality_presynaptic"] = ("PASS: silenced KC's whole synapse row has 0 change "
                                   "for all rules" if locality_pre_ok else "FAIL")

    # (ii) LOCALITY in the modulator: a compartment with da=0 cannot change under a
    #      DA-gated rule (change requires the local dopamine third factor).
    locality_da_ok = True
    for rname in ["three_factor", "magnitude_dependent"]:
        rule = make_rule(rname, w0, bouton, params)
        dg = run_protocol(rule, kc, d, protocols["paired"])
        zero_da_cols = np.where(d <= 0)[0]
        if len(zero_da_cols) and np.abs(dg[:, zero_da_cols]).max() > TOL:
            locality_da_ok = False
    out["locality_modulator"] = ("PASS: DA-gated rules change only dopamine-bathed "
                                 "compartments" if locality_da_ok else "FAIL")

    # (iii) DA-gating: odor alone (no DA) -> no weight change for DA-gated rules.
    da_gate_ok = True
    for rname in ["three_factor", "magnitude_dependent"]:
        rule = make_rule(rname, w0, bouton, params)
        dg = run_protocol(rule, kc, d, protocols["odor_alone"])
        if np.abs(dg).max() > TOL:
            da_gate_ok = False
    out["da_gating_odor_alone"] = ("PASS: odor-alone leaves DA-gated weights unchanged"
                                   if da_gate_ok else "FAIL")

    # (iv) STABILITY: 200 paired steps at 5x learning rate -> bounded, no NaN/inf.
    hot = PlasticityParams(seed=0, eta=1.0)
    stable_ok = True
    for rname in RULES:
        rule = make_rule(rname, w0, bouton, hot)
        rule.reset()
        for _ in range(200):
            rule.step(kc, _post(rule, kc), d, dt=1.0)
        g = rule.gain()
        if not np.isfinite(g).all() or g.min() < hot.g_min - 1e-9 or g.max() > hot.g_max + 1e-9:
            stable_ok = False
    out["numerical_stability"] = ("PASS: 200 steps @ eta=1.0 stay finite & in [g_min,g_max] "
                                  "for all rules" if stable_ok else "FAIL")

    # (v) REPRODUCIBILITY across 2 seeds: inputs are deterministic -> identical outcome;
    #     and same rule twice is bit-identical.
    repro_ok = True
    for rname in RULES:
        a = run_protocol(make_rule(rname, w0, bouton, PlasticityParams(seed=0)), kc, d, protocols["paired"])
        b = run_protocol(make_rule(rname, w0, bouton, PlasticityParams(seed=1)), kc, d, protocols["paired"])
        if not np.array_equal(a, b):
            repro_ok = False
    out["reproducibility_2_seeds"] = ("PASS: deterministic, seed-independent weight changes"
                                      if repro_ok else "FAIL")

    # (vi) Ca != weight (observation separate from plasticity, §4.4): under odor-alone the
    #      observed Ca fluorescence RISES while the (DA-gated) efficacy does NOT change.
    obs = ObservationModel()
    rule = make_rule("magnitude_dependent", w0, bouton, params)
    dg = run_protocol(rule, kc, d, protocols["odor_alone"])
    f = obs.ca_fluorescence(rule)
    ca_rose = float(f[touch].mean()) > 0
    weight_unchanged = np.abs(dg).max() <= TOL
    out["ca_not_weight"] = ("PASS: odor-alone raises observed Ca (mean dF/F "
                            f"{float(f[touch].mean()):.4f}) with ZERO efficacy change"
                            if (ca_rose and weight_unchanged) else "FAIL")
    return out


if __name__ == "__main__":
    main()

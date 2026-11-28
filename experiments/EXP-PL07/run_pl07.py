"""EXP-PL07 — Compartment/receptor GENERALIZATION of the v2.1 plasticity rule.

OBRI PRD v2.1 (P0) · Milestone: circuit-generalization · Evidence level:
``synthetic_validation``; the geometry/sign match to the literature is **summary-qualified**
(Stahl 2022, Handler 2019, Davidson 2023 are PLOT-ONLY / on-request per data audit 12b151c;
Davidson γ5 plot-only). Carry the qualifier everywhere. e3_biological = not_evaluable.
NO human→fly transfer.

THE QUESTION (the biggest current limitation of PL01-PL06)
    All PL01-PL06 results live at ONE aversive compartment (γ1pedc, PPL1) with the Yamada
    receptor hook. PL05 found the compartment/receptor sign hook NECESSARY but exercised it
    only there. Does the SAME machinery GENERALIZE — reproduce the APPETITIVE↔AVERSIVE sign/
    geometry reversal the literature emphasises (Davidson γ5 PAM; Stahl γ1→γ5 gradient;
    Handler DopR1→depression / DopR2→potentiation) — WITHOUT per-compartment refitting? Or
    does it fail (equally informative)?

WHAT IS REAL vs ENCODED vs PREDICTED (anti-circularity — read before crediting anything)
  * REAL (connectome): which MBON = which γ compartment (Aso-2014 MBON## nomenclature), the
    KC→MBON / DAN→MBON wiring and per-pair EM contact counts, and — decisively — the DAN
    IDENTITY per compartment (PAM = appetitive cluster vs PPL1 = aversive), read from the
    FlyWire/Shiu-630 ``cell_type`` field (PAM01-15 vs PPL101-107/PPL201-204). Read-only via
    ``extract_circuit``.
  * ENCODED (biological INPUT — NOT credited as a prediction): the receptor/compartment SIGN
    per valence (appetitive→+1, aversive→−1), supplied via the rule's ``set_receptor_mod``
    hook exactly as PL03 supplied the Yamada cAMP/cGMP sign. The receptor sign multiplies
    straight into Δg, so the NET SIGN of plasticity in a compartment is largely encoded. We do
    NOT claim the appetitive↔aversive reversal as a prediction — it is an encoded input, stated
    as such (Handler DopR1/DopR2 assignment, summary-qualified).
  * PREDICTED (the genuinely testable, non-circular content):
      (a) does ONE global parameter set (η, τ, g-bounds, crossover θ/width) + the sign hook
          suffice across ALL compartments, or must each compartment be RE-TUNED? If re-tuned
          → the machinery does NOT generalise (negative).
      (b) does the compartment-graded GEOMETRY (relative pattern across γ1→γ5) match the
          published qualitative summary (Stahl: appetitive potentiation proximal → depression
          distal; linear) WITHOUT per-compartment refitting — emerging from each compartment's
          REAL bouton-strength heterogeneity — or not?

FILE OWNERSHIP: this runner + results JSON only. ``plastic_synapse.py``, ``baseline.py``,
``mushroom_body.py`` are reused READ-ONLY (never edited). We import ``extract_circuit`` and the
rule, and build per-compartment subcircuits here (``baseline.build_compartment`` only knows
γ1pedc; we replicate its selection logic for the other compartments, documenting provenance).

Run: .venv/bin/python experiments/EXP-PL07/run_pl07.py
"""
from __future__ import annotations

import collections
import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.circuits.mushroom_body import (  # noqa: E402  (read-only reuse)
    MBModel, MBParams, extract_circuit, make_odor, ANNOT_TSV, COMP_CSV,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (read-only reuse)
    PlasticityParams, baseline_gain_weights, make_rule,
)

RESULTS = os.path.join(os.path.dirname(__file__), "results_pl07.json")
TOL = 1e-6

# ----------------------------------------------------------------------------------------
# Compartment specs — MBON cell_type (Aso-2014 MBON## nomenclature) + lobe position + the
# literature-anchored VALENCE. The valence is CONFIRMED against the real connectome DAN
# identity below (PAM vs PPL1); it is NOT assumed. ``axis_pos`` orders the γ lobe
# proximal(pedunculus)=1 → distal(tip)=5 for the Stahl gradient test.
# ----------------------------------------------------------------------------------------
COMPARTMENTS = {
    "gamma1pedc": dict(mbon="MBON11", hemibrain="MBON-γ1pedc>α/β", axis_pos=1,
                       lit_valence="aversive",
                       note="PL01-PL06 baseline; Hige 2015; Yamada 2024 KC→MBON-γ1pedc LTD"),
    "gamma2":     dict(mbon="MBON12", hemibrain="MBON-γ2α'1", axis_pos=2,
                       lit_valence="aversive", note="PPL1-γ2α'1; Aso 2014"),
    "gamma3":     dict(mbon="MBON09", hemibrain="MBON-γ3 / γ3β'1", axis_pos=3,
                       lit_valence="appetitive", note="PAM-γ3; transition compartment"),
    "gamma4":     dict(mbon="MBON05", hemibrain="MBON-γ4>γ1γ2", axis_pos=4,
                       lit_valence="appetitive", note="PAM-γ4; Aso 2014"),
    "gamma5":     dict(mbon="MBON01", hemibrain="MBON-γ5β'2a", axis_pos=5,
                       lit_valence="appetitive",
                       note="Davidson 2023 γ5 (PAM-innervated); glutamatergic approach-MBON"),
}


def _annotations():
    """FlyWire annotations restricted to the Shiu-630 set (read-only provenance lookup)."""
    import pandas as pd
    comp = pd.read_csv(COMP_CSV)
    shiu = set(comp[comp.columns[0]].astype("int64"))
    cols = ["root_id", "cell_type"]
    ann = pd.read_csv(ANNOT_TSV, sep="\t", usecols=cols, low_memory=False)
    ann["root_id"] = pd.to_numeric(ann["root_id"], errors="coerce")
    ann = ann.dropna(subset=["root_id"]).copy()
    ann["root_id"] = ann["root_id"].astype("int64")
    return ann[ann["root_id"].isin(shiu)].drop_duplicates("root_id").set_index("root_id")


def build_subcompartment(circ, ann, name, dan_floor=5):
    """Replicate baseline.build_compartment's selection logic for ANY compartment (read-only).

    MBONs selected by cell_type; KCs = KCs presynaptic to them; DAN identity read from the
    REAL connectome cell_type (PAM vs PPL1). Returns the compartment sub-matrix + provenance,
    including the empirically-DETERMINED valence (PAM-dominant ⇒ appetitive)."""
    spec = COMPARTMENTS[name]
    mt = np.array([str(x) for x in circ.mbon_type])
    mbon_sel = np.where(mt == spec["mbon"])[0]
    if len(mbon_sel) == 0:
        raise RuntimeError(f"no MBONs of type {spec['mbon']}")
    kc_sel = np.where((circ.W_KC_MBON[:, mbon_sel] > 0).any(axis=1))[0]
    W_km = circ.W_KC_MBON[np.ix_(kc_sel, mbon_sel)]

    dsum = circ.W_DAN_MBON[:, mbon_sel].sum(axis=1)
    dan_sel = np.where(dsum >= dan_floor)[0]
    dct = ann.reindex(circ.dan_ids)["cell_type"].astype(str).to_numpy()
    pam = int(sum(dsum[di] for di in dan_sel if dct[di].startswith("PAM")))
    ppl = int(sum(dsum[di] for di in dan_sel if dct[di].startswith("PPL")))
    top = collections.Counter()
    for di in dan_sel:
        top[dct[di]] += int(dsum[di])
    determined = "appetitive" if pam > ppl else ("aversive" if ppl > pam else "ambiguous")

    nz = W_km[W_km > 0]
    prov = dict(
        compartment=name, mbon_cell_type=spec["mbon"], hemibrain_name=spec["hemibrain"],
        axis_pos=spec["axis_pos"], literature_valence=spec["lit_valence"],
        connectome_dan_identity=dict(
            PAM_contacts=pam, PPL_contacts=ppl, n_dan_above_floor=int(len(dan_sel)),
            dan_floor=dan_floor, top_dans=dict(top.most_common(5)),
            determined_valence=determined,
            agrees_with_literature=bool(determined == spec["lit_valence"])),
        counts=dict(KC=int(len(kc_sel)), MBON=int(len(mbon_sel)),
                    edges_KC_MBON=int((W_km > 0).sum())),
        bouton_stats=dict(median_nonzero=float(np.median(nz)) if nz.size else 0.0,
                          mean_nonzero=round(float(nz.mean()), 2) if nz.size else 0.0,
                          max=int(nz.max()) if nz.size else 0),
        note=spec["note"],
    )
    return dict(name=name, mbon_sel=mbon_sel, kc_sel=kc_sel, W_km=W_km,
                valence=determined, prov=prov)


def net_plasticity(rule, kc_pre, da_vec, n_pairings, touch):
    """Apply a MATCHED odor+DA pairing schedule and return per-compartment net-plasticity
    summaries over the reachable (active-KC × DA-compartment) synapses."""
    rule.reset()
    g0 = rule.gain().copy()
    post = kc_pre @ rule.weights()
    for _ in range(n_pairings):
        rule.step(kc_pre, post, da_vec, dt=1.0)
        post = kc_pre @ rule.weights()
    dg = rule.gain() - g0
    v = dg[touch]
    up = int((v > TOL).sum())
    dn = int((v < -TOL).sum())
    return dict(
        mean_dg=round(float(v.mean()), 6) if v.size else 0.0,
        net_sign=("potentiation" if v.size and v.mean() > TOL
                  else "depression" if v.size and v.mean() < -TOL else "flat"),
        n_up=up, n_down=dn, n_reachable=int(v.size),
        frac_potentiate=round(up / v.size, 3) if v.size else 0.0,
        frac_depress=round(dn / v.size, 3) if v.size else 0.0,
        bidirectional=bool(up > 0 and dn > 0),
        mean_dg_up=round(float(v[v > TOL].mean()), 6) if up else 0.0,
        mean_dg_down=round(float(v[v < -TOL].mean()), 6) if dn else 0.0,
    )


def run_compartment(sub, kc_full, params, theta_override, eta_override, n_pairings, seed=0,
                    sign_override=None):
    """Build the magnitude-dependent rule on a compartment and run MATCHED odor+DA pairing.

    * same global ``params`` for every compartment (η, τ, bounds) — no per-compartment refit.
    * ``theta_override``: if not None, FORCE the same global crossover θ/width on every
      compartment (the strict no-refit condition). If None, the rule derives θ from the
      compartment's OWN bouton distribution (a weak form of per-compartment adaptation —
      the discriminator for part (a)).
    * receptor sign hook ENCODES the valence (appetitive→+1, aversive→−1) — biological input.
      ``sign_override`` forces ONE valence on every compartment (used for the non-circular
      Stahl within-appetitive gradient test, where the per-compartment sign must NOT vary).
    """
    w0, bouton = baseline_gain_weights(sub["W_km"])
    if eta_override is not None:
        params = PlasticityParams(**{**params.__dict__, "eta": eta_override})
    rule = make_rule("magnitude_dependent", w0, bouton, params)
    if theta_override is not None:
        rule.theta, rule.sign_width = theta_override
    # ENCODED biological sign (Handler DopR1→depression / DopR2→potentiation; summary-qualified)
    sign = sign_override if sign_override is not None else \
        (+1.0 if sub["valence"] == "appetitive" else -1.0)
    rule.set_receptor_mod(np.arange(rule.n_post), sign)

    kc_pre = kc_full[sub["kc_sel"]]
    da_vec = np.ones(rule.n_post)  # compartment is DA-bathed (its DAN fires) — matched across all
    active_kc = kc_pre > 0
    touch = np.zeros_like(w0, dtype=bool)
    touch[active_kc, :] = True
    touch &= (w0 > 0)
    res = net_plasticity(rule, kc_pre, da_vec, n_pairings, touch)
    res["encoded_receptor_sign"] = sign
    res["theta"] = round(float(rule.theta), 6)
    res["sign_width"] = round(float(rule.sign_width), 6)
    res["eta"] = params.eta
    res["n_active_kc"] = int(active_kc.sum())
    return res


def main():
    t0 = time.time()
    print("EXP-PL07 — compartment/receptor generalization (appetitive↔aversive)\n")
    circ = extract_circuit()
    ann = _annotations()

    # ---- [1] resolve compartments + DAN identity from the REAL connectome ----
    subs = {}
    print("[1] Compartment resolution (FlyWire/Shiu-630; DAN identity = REAL connectome):")
    for name in COMPARTMENTS:
        sub = build_subcompartment(circ, ann, name)
        subs[name] = sub
        d = sub["prov"]["connectome_dan_identity"]
        print(f"  {name:11s} {sub['prov']['hemibrain_name']:16s} "
              f"KC={sub['prov']['counts']['KC']:4d} boutons med={sub['prov']['bouton_stats']['median_nonzero']:.0f} "
              f"| PAM={d['PAM_contacts']:5d} PPL={d['PPL_contacts']:4d} "
              f"-> {d['determined_valence']:10s} (lit={sub['prov']['literature_valence']}, "
              f"agree={d['agrees_with_literature']})")

    # matched odor: ONE KC code on the full KC set, restricted per compartment (same odor)
    helper = MBModel(circ, MBParams(seed=0))
    kc_full = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))

    # global crossover θ from the POOLED bouton distribution across all compartments
    params = PlasticityParams(seed=0)
    pooled = np.concatenate([baseline_gain_weights(s["W_km"])[1].ravel() for s in subs.values()])
    pooled = pooled[pooled > 0]
    ref = params.ca_gain * params.tau_ca * params.ca_ref_activity * pooled
    global_theta = params.theta_mult * float(np.median(ref))
    global_width = max(1e-9, params.sign_width_mult *
                       float(np.quantile(ref, 0.75) - np.quantile(ref, 0.25)))
    N_PAIR = 8
    print(f"\n    global crossover θ={global_theta:.4f} width={global_width:.4f} "
          f"(from pooled boutons; identical for all compartments) · N_pairings={N_PAIR}")

    # ---- [2] SINGLE global rule + sign hook, NO per-compartment refit (strict condition) ----
    print("\n[2] Matched odor+DA pairing — ONE global rule (same η, same θ) + encoded sign:")
    global_run = {}
    for name, sub in subs.items():
        r = run_compartment(sub, kc_full, params, (global_theta, global_width),
                            eta_override=None, n_pairings=N_PAIR)
        global_run[name] = r
        print(f"  {name:11s} ({sub['valence']:10s} rec={r['encoded_receptor_sign']:+.0f}) "
              f"mean_dg={r['mean_dg']:+.5f} [{r['net_sign']:12s}] "
              f"up={r['n_up']:4d} down={r['n_down']:4d} bidir={r['bidirectional']}")

    # ---- [3] discriminator (a): does per-compartment θ change the picture? ----
    print("\n[3] Discriminator (a) — per-compartment θ (rule derives θ from each compartment's "
          "own boutons):")
    percomp_run = {}
    for name, sub in subs.items():
        r = run_compartment(sub, kc_full, params, None, eta_override=None, n_pairings=N_PAIR)
        percomp_run[name] = r
        print(f"  {name:11s} θ={r['theta']:.4f} mean_dg={r['mean_dg']:+.5f} "
              f"[{r['net_sign']:12s}] up={r['n_up']:4d} down={r['n_down']:4d}")

    # ---- [4] appetitive↔aversive REVERSAL (ENCODED sign — reported, not credited) ----
    app = [n for n, s in subs.items() if s["valence"] == "appetitive"]
    avr = [n for n, s in subs.items() if s["valence"] == "aversive"]
    app_mean = float(np.mean([global_run[n]["mean_dg"] for n in app]))
    avr_mean = float(np.mean([global_run[n]["mean_dg"] for n in avr]))
    reversal = bool(np.sign(app_mean) != np.sign(avr_mean) and app_mean != 0 and avr_mean != 0)
    print(f"\n[4] Appetitive↔aversive net plasticity (ENCODED via receptor sign — NOT a "
          f"prediction):\n    appetitive mean_dg={app_mean:+.5f}  aversive mean_dg={avr_mean:+.5f}"
          f"  opposite_sign={reversal}")

    # ---- [5] Valence-step "gradient" across γ1→γ5 (CONFOUNDED by encoded sign) ----
    # NB: this mixes aversive(γ1,γ2) and appetitive(γ3-γ5) compartments, so the step from
    # depression to potentiation is driven by the ENCODED valence sign, NOT a magnitude
    # gradient. Reported for completeness; it is NOT a test of Stahl's within-condition shape.
    axis = sorted(subs, key=lambda n: COMPARTMENTS[n]["axis_pos"])
    grad = [(COMPARTMENTS[n]["axis_pos"], n, global_run[n]["mean_dg"]) for n in axis]
    print("\n[5] Net mean_dg proximal γ1 → distal γ5 (GLOBAL rule; CONFOUNDED by encoded "
          "valence sign — not a Stahl test):")
    for pos, n, m in grad:
        print(f"    γ{pos} {n:11s} ({subs[n]['valence']:10s}) mean_dg={m:+.5f}")

    # ---- [5b] NON-CIRCULAR Stahl gradient: UNIFORM appetitive conditioning on all γ ----
    # Force ONE valence (+1, appetitive) on every γ compartment, so the per-compartment sign
    # does NOT vary. Any proximal→distal gradient now comes ONLY from the magnitude machinery
    # interacting with each compartment's REAL bouton-strength distribution — the genuinely
    # predicted, non-encoded content. Stahl (summary-qualified): appetitive conditioning →
    # potentiation proximal (γ1-γ3) grading to DEPRESSION distal (γ5), ~linear.
    print("\n[5b] NON-CIRCULAR Stahl test — UNIFORM appetitive conditioning (+1) on ALL γ "
          "(gradient must come from bouton magnitude, not encoded sign):")
    uniform_run = {}
    for pos, n, _ in grad:
        r = run_compartment(subs[n], kc_full, params, (global_theta, global_width),
                            eta_override=None, n_pairings=N_PAIR, sign_override=+1.0)
        uniform_run[n] = r
        print(f"    γ{pos} {n:11s} boutonMed={subs[n]['prov']['bouton_stats']['median_nonzero']:.0f} "
              f"mean_dg={r['mean_dg']:+.5f} [{r['net_sign']:12s}] "
              f"up={r['n_up']:4d} down={r['n_down']:4d}")
    uxs = np.array([g[0] for g in grad], float)
    uys = np.array([uniform_run[g[1]]["mean_dg"] for g in grad], float)
    u_slope = float(np.polyfit(uxs, uys, 1)[0]) if len(uxs) > 1 else 0.0
    u_mono = all(uys[i] >= uys[i + 1] - 1e-9 for i in range(len(uys) - 1))  # prox>=distal (Stahl)
    print(f"    linear slope(prox->distal)={u_slope:+.6f}  monotone_decreasing(Stahl shape)="
          f"{u_mono}  -> {'MATCHES' if u_mono and u_slope < 0 else 'DOES NOT MATCH'} Stahl")

    out = dict(
        experiment="EXP-PL07",
        evidence_level="synthetic_validation",
        summary_qualifier=("Stahl 2022 / Handler 2019 / Davidson 2023 are PLOT-ONLY / "
                           "on-request (audit 12b151c); geometry/sign match is summary-level, "
                           "NOT raw-trace-validated; e3_biological = not_evaluable"),
        encoded_vs_predicted=dict(
            real_connectome=["which MBON=which compartment", "KC->MBON & DAN->MBON wiring",
                             "DAN identity PAM(appetitive) vs PPL1(aversive) from cell_type"],
            encoded_biological_input=["receptor/compartment SIGN per valence "
                                      "(appetitive +1 / aversive -1); Handler DopR1/DopR2; "
                                      "NOT credited — net sign follows directly from it"],
            predicted_testable=["one global param set + sign hook across ALL compartments "
                                "(no per-compartment refit)?",
                                "compartment-graded geometry matches Stahl qualitatively "
                                "without refit?"],
        ),
        compartments={n: s["prov"] for n, s in subs.items()},
        protocol=dict(n_pairings=N_PAIR, odor_active_pn=40, matched_across_compartments=True,
                      global_theta=round(global_theta, 6), global_width=round(global_width, 6)),
        global_rule_run=global_run,
        per_compartment_theta_run=percomp_run,
        reversal=dict(appetitive_mean_dg=round(app_mean, 6), aversive_mean_dg=round(avr_mean, 6),
                      opposite_sign=reversal, status="ENCODED (receptor sign) — not a prediction"),
        gradient_valence_confounded=dict(
            axis_order=axis,
            net_dg_by_axis=[round(float(global_run[n]["mean_dg"]), 6) for n in axis],
            note="mixes aversive(γ1,γ2)+appetitive(γ3-γ5); step is the ENCODED sign, NOT a "
                 "magnitude gradient — not a Stahl test"),
        gradient_stahl_noncircular=dict(
            conditioning="uniform appetitive (+1) on all γ; sign does not vary per compartment",
            axis_order=axis,
            bouton_median_by_axis=[subs[n]["prov"]["bouton_stats"]["median_nonzero"] for n in axis],
            net_dg_by_axis=[round(float(uniform_run[n]["mean_dg"]), 6) for n in axis],
            per_compartment=uniform_run,
            linear_slope=round(u_slope, 6), monotone_decreasing_prox_to_distal=u_mono,
            matches_stahl=bool(u_mono and u_slope < 0),
            stahl_expectation="appetitive: potentiation proximal(γ1-γ3) -> depression distal(γ5), "
                              "~linear; summary-qualified (plot-only, audit 12b151c)"),
        runtime_s=round(time.time() - t0, 2),
    )
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\n[ok] wrote {os.path.relpath(RESULTS, ROOT)} in {out['runtime_s']}s")
    return out


if __name__ == "__main__":
    main()

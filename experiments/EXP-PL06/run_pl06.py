"""EXP-PL06 -- Stability & continual learning in the gamma1pedc MB compartment
(OBRI PRD v2.1 §10, the last rung of the PL ladder).

QUESTION (PRD v2.1 §10 PL06): can the connectome-constrained circuit learn MULTIPLE
experiences through its OWN local plasticity rule WITHOUT becoming unstable or needlessly
losing prior associations? Concretely:
  * repeated reinforcement of the same CS+ -- does the gain SATURATE gracefully (bounded)
    or BLOW UP? (track the weight distribution over episodes)
  * competing associations (CS_A then CS_B at the SAME compartment) -- does B catastrophically
    overwrite A, or is there graceful coexistence PROPORTIONAL to KC-code overlap?
  * interference -- quantify how much a second association degrades the first as a function
    of KC-code overlap (Jaccard).
  * homeostasis -- WITH vs WITHOUT a stabilization mechanism, does the firing-rate / weight
    distribution stay stable?
  * saturation -- fraction of synapses pinned at the g bounds over repeated episodes.
  * retention across periods WITHOUT reinforcement (ties to PL04: no intrinsic forgetting).

STRICT (§10/§13): we do NOT assume Hebb/STDP stay stable without regulation -- we TEST it and
report instability (runaway/blowup) where it occurs. This is a STABILITY CHARACTERISATION of
modelled local rules on real connectome STRUCTURE, NOT a biological-prediction claim ->
evidence_class = synthetic_validation; e3_biological = not_evaluable. Bidirectional (reward !=
strengthen-all). No human->fly transfer. Negatives, failure modes and cross-seed 95% CIs preserved.

REUSE (read-only, never edited here):
  * experiments/EXP-PL04/run_pl04.py -- the learning harness: present()/clear_traces() (clears the
    fast eligibility+Ca traces between odor presentations, gain g untouched), kc_code()/odor_raster()
    (sparse KC codes from the PL01 spiking circuit through the REAL PN->KC wiring), rate_readout(),
    spiking_readout(), similar_pn(), jaccard(), reachable_mask(), mean_ci(), and the FROZEN operating
    point (PN_KC_SCALE/K_APL/MODEL, ODOR_STEPS=6 so the Ca proxy is near steady-state before DA, so
    the magnitude-dependent sign-split is set by bouton strength -- the PL04 reuse note).
  * experiments/EXP-PL01/baseline.py, projectv/circuits/plastic_synapse.py (PL02 rules).

The "no-stabilization" (_nostab) rules below are LOCAL subclasses defined ONLY in this file: they
strip the weight-dependent soft-bound term AND the hard clip from the PL02 rules to test whether the
raw additive form is stable. plastic_synapse.py is NOT edited. A synaptic-scaling (_scaled)
homeostat is likewise applied here, between episodes, as an EXTERNAL mechanism -- not a rule edit.

Run: .venv/bin/python experiments/EXP-PL06/run_pl06.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01/PL04 lesson: tiny tensors -> single thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL01"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL04"))

import run_pl04 as P  # noqa: E402  (read-only reuse of the PL04 learning harness)
from baseline import (  # noqa: E402  (read-only reuse: PL01 fixed-weight compartment)
    build_compartment, FixedWeightMBCompartment, SimConfig, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (read-only reuse: PL02 rules)
    PlasticityParams, baseline_gain_weights, make_rule,
    ThreeFactorSynapse, MagnitudeDependentSynapse, HebbianSynapse,
)

RESULTS = os.path.join(HERE, "results_pl06.json")
DEV = torch.device("cpu")

# ---- FROZEN operating point (inherited verbatim from PL04/PL01; NOT tuned here) ----
PN_KC_SCALE = P.PN_KC_SCALE
K_APL = P.K_APL
MODEL = P.MODEL
LEARN_ETA = P.LEARN_ETA            # 0.02 per-step (shared graded regime, from PL04)
PN_ACTIVE_FRAC = P.PN_ACTIVE_FRAC

# ---- PL06 protocol (bounded compute; 3 seeds) ----
SEEDS = [0, 1, 2]
N_EPISODES_REPEAT = 60             # repeated CS+ reinforcement episodes (saturation / blowup test)
CURVE_STRIDE = 5                   # store the weight-distribution curve every Nth episode
N_EPISODES_COMPETE = 20            # episodes per association in the competing-association test
N_GAP = 20                         # no-reinforcement presentations in the retention test
# overlap sweep: swap_frac 0 => CS_B PN-identical to CS_A (max KC overlap); 1 => disjoint PNs.
OVERLAP_SWAP_FRACS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
BLOWUP_ABS = 10.0                  # |g| beyond the [0,2] band by this much => flagged "diverged"


# ============================================================================================
# NO-STABILIZATION rule variants (LOCAL to this file; plastic_synapse.py NOT edited).
# Each strips BOTH the weight-dependent soft-bound factor AND the hard clip (_bounded -> no-op),
# leaving the raw ADDITIVE update -> the honest test of whether the rule is stable without
# regulation. (The PL02 rules as written carry soft bounds + a [g_min,g_max] clip = stabilization.)
# ============================================================================================
class ThreeFactorNoStab(ThreeFactorSynapse):
    """FLY16-style associative depression WITHOUT the soft floor (*g) or the clip:
    Delta_g = -eta * e * d. DA-gated still, but nothing stops g from running negative."""
    name = "three_factor_nostab"

    def _bounded(self):
        pass  # stabilization removed

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        d = np.asarray(da, dtype=np.float64)
        dg = -self.p.eta * np.outer(self.a_pre, d * self.receptor_mod)  # additive, no soft floor
        self.g += dt * dg


class MagnitudeDependentNoStab(MagnitudeDependentSynapse):
    """Bidirectional magnitude-dependent rule WITHOUT the (g_max-g)/(g-g_min) soft bounds or clip:
    Delta_g = eta * e * d * (s_pos - s_neg). Sign-split preserved, boundedness removed."""
    name = "magnitude_dependent_nostab"

    def _bounded(self):
        pass

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        d = np.asarray(da, dtype=np.float64)
        s = self.local_sign()
        s_pos = np.clip(s, 0.0, None)
        s_neg = np.clip(-s, 0.0, None)
        M = np.outer(self.a_pre, d * self.receptor_mod)
        dg = self.p.eta * M * (s_pos - s_neg)      # additive, no weight-dependent bounds
        self.g += dt * dg


class HebbianNoStab(HebbianSynapse):
    """Pure additive Hebb (NOT DA-gated) WITHOUT the soft upper bound or clip:
    Delta_g = eta * a_pre * post. post = MBON drive grows with g -> positive feedback -> runaway.
    The textbook unregulated-Hebb instability."""
    name = "hebbian_nostab"

    def _bounded(self):
        pass

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        dg = self.p.eta * np.outer(self.a_pre, np.asarray(post, dtype=np.float64))
        self.g += dt * dg


def make_rule_ext(name, w0, bouton, params):
    """make_rule + the PL06-local _nostab variants."""
    ext = {"three_factor_nostab": ThreeFactorNoStab,
           "magnitude_dependent_nostab": MagnitudeDependentNoStab,
           "hebbian_nostab": HebbianNoStab}
    if name in ext:
        return ext[name](w0, bouton, params)
    return make_rule(name, w0, bouton, params)


# ============================================================================================
# External homeostat: synaptic scaling (Turrigiano-style divisive normalisation).
# Applied BETWEEN episodes to an otherwise-unstabilised rule -- keeps each MBON's TOTAL input
# efficacy at its naive value by rescaling that column's gains. A GLOBAL homeostatic mechanism:
# it touches every synapse in the column, including untrained ones (the locality cost, reported).
# ============================================================================================
def synaptic_scale(rule):
    w0 = rule.w0
    cur = (rule.g * w0).sum(axis=0)          # current total input per MBON
    tgt = w0.sum(axis=0)                      # naive total input per MBON (col-normalised ~1)
    factor = np.where(cur > 1e-12, tgt / cur, 1.0)
    rule.g = rule.g * factor[None, :]


# ============================================================================================
# helpers
# ============================================================================================
def g_stats(rule):
    g = rule.g
    return {"min": round(float(g.min()), 4), "max": round(float(g.max()), 4),
            "mean": round(float(g.mean()), 4), "std": round(float(g.std()), 4),
            "frac_nonfinite": round(float((~np.isfinite(g)).mean()), 6)}


def sat_fracs(rule, act, g_min=0.0, g_max=2.0, tol=1e-6):
    """Fraction of CS+-reachable synapses pinned at each g bound (saturation)."""
    rv = rule.g[act]
    n = max(1, rv.size)
    finite = np.isfinite(rv)
    return {"frac_at_g_min": round(float((rv <= g_min + tol).sum()) / n, 4),
            "frac_at_g_max": round(float((rv >= g_max - tol).sum()) / n, 4),
            "frac_nonfinite": round(float((~finite).sum()) / n, 4),
            "n_reachable": int(rv.size)}


def failure_modes(rule, act, g_min=0.0, g_max=2.0, tol=1e-6):
    """Characterise HOW a rule fails on the CS+-reachable synapses, not just whether it blew up.
    Distinguishes (a) RUNAWAY (|g| explodes / non-finite), (b) NEGATIVE/sign-inverted gain
    (g<0: a non-physical regime -- the synapse's sign flips), (c) OUT-OF-BAND (finite but outside
    the biological [g_min,g_max] band). DA-gating can bound runaway yet still permit (b)/(c)."""
    rv = rule.g[act]
    n = max(1, rv.size)
    finite = np.isfinite(rv)
    runaway = bool((~finite).any() or (np.abs(rv[finite]).max() > (g_max + BLOWUP_ABS) if finite.any() else False))
    neg = bool((rv[finite] < -tol).any()) if finite.any() else False
    oob = bool(((rv[finite] < g_min - tol) | (rv[finite] > g_max + tol)).any()) if finite.any() else False
    return {
        "runaway": runaway,
        "negative_gain": neg,
        "out_of_band": oob,
        "frac_negative": round(float((rv[finite] < -tol).sum()) / n, 4) if finite.any() else 1.0,
        "frac_out_of_band": round(float(((rv[finite] < g_min - tol) | (rv[finite] > g_max + tol)).sum()) / n, 4) if finite.any() else 1.0,
        "physical": bool(finite.all() and not runaway and not neg and not oob),
    }


def episode(rule, kc, da, scale=False):
    """One reinforced odor presentation through the PL04 harness, optional synaptic scaling after."""
    P.present(rule, kc, da)      # clears fast traces, 6 odor-only steps then 1 DA step (PL04)
    if scale:
        synaptic_scale(rule)


# ============================================================================================
# (1) REPEATED EPISODES -- saturation vs blowup; weight distribution + homeostasis over episodes
# ============================================================================================
REPEAT_RULES = [
    ("three_factor", False, False),            # stabilised (soft floor + clip)
    ("three_factor_nostab", False, False),     # no stabilisation
    ("three_factor_nostab", False, True),      # no soft bound + synaptic-scaling homeostat
    ("magnitude_dependent", False, False),     # stabilised (soft bounds + clip)
    ("magnitude_dependent_nostab", False, False),
    ("magnitude_dependent_nostab", False, True),
    ("hebbian", False, False),                 # stabilised soft upper bound (NOT DA-gated)
    ("hebbian_nostab", False, False),          # unregulated Hebb -> runaway (NOT DA-gated)
    ("hebbian_nostab", False, True),           # Hebb + synaptic-scaling homeostat
]


def run_repeated(name, scale, w0, bouton, kc_plus, d, seed):
    rule = make_rule_ext(name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    act = P.reachable_mask(kc_plus)
    r0 = P.rate_readout(rule, kc_plus)
    curve = []
    for ep in range(1, N_EPISODES_REPEAT + 1):
        episode(rule, kc_plus, d, scale=scale)
        if ep % CURVE_STRIDE == 0 or ep == 1:
            gs = g_stats(rule)
            curve.append({"episode": ep, "readout": round(P.rate_readout(rule, kc_plus), 6),
                          "g_min": gs["min"], "g_max": gs["max"], "g_mean": gs["mean"],
                          "g_std": gs["std"], **{k: sat_fracs(rule, act)[k]
                                                 for k in ("frac_at_g_min", "frac_at_g_max")}})
    sat = sat_fracs(rule, act)
    fm = failure_modes(rule, act)
    return {
        "rule": name, "stabilization": ("synaptic_scaling" if scale else
                                        ("builtin_soft_bounds" if name in
                                         ("three_factor", "magnitude_dependent", "hebbian")
                                         else "none")),
        "da_gated": bool(rule.da_gated),
        "readout_naive": round(r0, 6),
        "readout_final": round(P.rate_readout(rule, kc_plus), 6),
        "g_stats_final": g_stats(rule),
        "saturation_final": sat,
        "failure_modes": fm,
        "diverged": bool(fm["runaway"]),
        "abs_g_max_final": round(float(np.abs(rule.g).max()), 4),
        "curve": curve,
    }


# ============================================================================================
# (2)/(3) COMPETING ASSOCIATIONS + INTERFERENCE vs KC-code overlap
# ============================================================================================
def run_competition(name, w0, bouton, kc_A, kc_B, d, seed, jacc):
    """Train CS_A to a plateau, snapshot; train CS_B; measure how much B degraded A, split by
    whether A's synapses are SHARED with B (overlap) or A-only. Locality predicts only the shared
    ones move -> graceful, overlap-proportional coexistence rather than catastrophic overwrite."""
    rule = make_rule_ext(name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    actA = P.reachable_mask(kc_A)
    actB = P.reachable_mask(kc_B)
    shared = actA & actB                 # A-reachable KCs that are also B-reachable
    a_only = actA & (~actB)

    rA_naive = P.rate_readout(rule, kc_A)
    for _ in range(N_EPISODES_COMPETE):
        episode(rule, kc_A, d)
    rA_afterA = P.rate_readout(rule, kc_A)
    g_afterA = rule.g.copy()

    rB_afterA = P.rate_readout(rule, kc_B)  # B before learning B
    for _ in range(N_EPISODES_COMPETE):
        episode(rule, kc_B, d)
    rA_afterB = P.rate_readout(rule, kc_A)
    rB_afterB = P.rate_readout(rule, kc_B)

    # g-level interference on A's reachable synapses, partitioned shared vs A-only
    dg = rule.g - g_afterA
    def frac_changed(mask, tol=1e-6):
        rv = dg[mask]
        return (round(float((np.abs(rv) > tol).mean()), 4) if rv.size else 0.0, int(rv.size))
    ch_shared, n_shared = frac_changed(shared)
    ch_aonly, n_aonly = frac_changed(a_only)
    learned_A = rA_afterA - rA_naive                      # signed; depression -> negative
    interference_readout = ((rA_afterB - rA_afterA) / learned_A) if abs(learned_A) > 1e-12 else 0.0
    learned_B = rB_afterB - rB_afterA
    return {
        "rule": name, "kc_jaccard_A_B": round(jacc, 3),
        "readout_A": {"naive": round(rA_naive, 6), "after_A": round(rA_afterA, 6),
                      "after_B": round(rA_afterB, 6)},
        "readout_B": {"before_B": round(rB_afterA, 6), "after_B": round(rB_afterB, 6)},
        "learned_A_signed": round(learned_A, 6),
        "learned_B_signed": round(learned_B, 6),
        "interference_readout_frac": round(float(interference_readout), 4),
        "frac_A_shared_synapses_changed_by_B": ch_shared,
        "frac_A_only_synapses_changed_by_B": ch_aonly,   # locality => ~0
        "n_A_reachable_shared": n_shared, "n_A_reachable_A_only": n_aonly,
    }


# ============================================================================================
# (6) RETENTION WITHOUT REINFORCEMENT
# ============================================================================================
def run_retention(name, w0, bouton, kc_plus, d, seed):
    """After acquisition, present CS+ UNPAIRED (DA=0) for N_GAP episodes and also just let the
    gain sit: does the stored association drift? DA-gated rules have NO intrinsic decay (PL04) ->
    perfect retention (honest negative). A non-gated rule (Hebb) keeps changing even with no DA."""
    rule = make_rule_ext(name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    for _ in range(N_EPISODES_COMPETE):
        episode(rule, kc_plus, d)
    r_trained = P.rate_readout(rule, kc_plus)
    g_trained = rule.g.copy()
    zero_d = np.zeros_like(d)
    for _ in range(N_GAP):
        episode(rule, kc_plus, zero_d)     # CS+ with NO reinforcement
    r_gap = P.rate_readout(rule, kc_plus)
    max_dg = float(np.abs(rule.g - g_trained).max())
    return {"rule": name, "da_gated": bool(rule.da_gated),
            "readout_after_training": round(r_trained, 6),
            "readout_after_unreinforced_gap": round(r_gap, 6),
            "readout_drift_pct": P.pct(r_trained, r_gap),
            "max_abs_gain_drift": round(max_dg, 8),
            "retained_perfectly": bool(max_dg <= 1e-9)}


# ============================================================================================
# main
# ============================================================================================
def main():
    t0 = time.time()
    torch.manual_seed(0)
    print("EXP-PL06 -- stability & continual learning in gamma1pedc via the circuit's OWN local rule\n")
    circ = build_compartment("gamma1pedc")
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    cfg = SimConfig(model=MODEL, dt=0.1, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    p = circ.provenance
    print(f"[circuit] gamma1pedc: {p['counts']}")

    # compartmental PPL101 dopamine (same construction as PL04)
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()

    repeated_per_seed, competition_per_seed, retention_per_seed = [], [], []
    comp_rules = ["three_factor", "magnitude_dependent"]
    ret_rules = ["three_factor", "magnitude_dependent", "hebbian"]

    for sd in SEEDS:
        # odors + KC codes (sparse spiking codes from the PL01 circuit through real PN->KC wiring)
        o_plus = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + sd)
        kc_plus = P.kc_code(sim, circ, o_plus, seed=700 + sd)
        act = P.reachable_mask(kc_plus)

        # (1) repeated episodes
        rep = []
        for name, _hn, scale in REPEAT_RULES:
            rep.append(run_repeated(name, scale, w0, bouton, kc_plus, d, sd))
        repeated_per_seed.append({"seed": sd, "kc_active_csplus": int(act.sum()), "rules": rep})

        # (2)/(3) competing associations across an overlap sweep
        comp = []
        for sf in OVERLAP_SWAP_FRACS:
            o_B = P.similar_pn(o_plus, circ.n_pn, swap_frac=sf, seed=800 + sd + int(sf * 100))
            kc_B = P.kc_code(sim, circ, o_B, seed=900 + sd)
            jacc = P.jaccard(kc_plus, kc_B)
            for name in comp_rules:
                comp.append({"swap_frac": sf,
                             **run_competition(name, w0, bouton, kc_plus, kc_B, d, sd, jacc)})
        competition_per_seed.append({"seed": sd, "rules": comp})

        # (6) retention without reinforcement
        ret = [run_retention(name, w0, bouton, kc_plus, d, sd) for name in ret_rules]
        retention_per_seed.append({"seed": sd, "rules": ret})

        # spiking confirmation (endpoints only, bounded): stabilised bidirectional rule
        print(f"[seed {sd}] CS+ active KCs={int(act.sum())}")
        for r in rep:
            fm = r["failure_modes"]
            flag = ("PHYSICAL/stable" if fm["physical"] else
                    ",".join([m for m in ("runaway", "negative_gain", "out_of_band") if fm[m]]))
            print(f"    {r['rule']:28s} stab={r['stabilization']:18s} "
                  f"g=[{r['g_stats_final']['min']:+.3g},{r['g_stats_final']['max']:+.3g}] "
                  f"|g|max={r['abs_g_max_final']:.3g} satmin={r['saturation_final']['frac_at_g_min']:.2f} "
                  f"satmax={r['saturation_final']['frac_at_g_max']:.2f} -> {flag}")

    # ---- cross-seed aggregation (mean +/- 95% CI), preserving negatives/instabilities ----
    def agg_repeated(name, scale):
        rows = [[r for r in s["rules"]
                 if r["rule"] == name and
                 r["stabilization"] == ("synaptic_scaling" if scale else
                                        ("builtin_soft_bounds" if name in
                                         ("three_factor", "magnitude_dependent", "hebbian")
                                         else "none"))][0]
                for s in repeated_per_seed]
        return {
            "stabilization": rows[0]["stabilization"], "da_gated": rows[0]["da_gated"],
            "abs_g_max_final": P.mean_ci([r["abs_g_max_final"] for r in rows]),
            "g_mean_final": P.mean_ci([r["g_stats_final"]["mean"] for r in rows]),
            "frac_at_g_min": P.mean_ci([r["saturation_final"]["frac_at_g_min"] for r in rows]),
            "frac_at_g_max": P.mean_ci([r["saturation_final"]["frac_at_g_max"] for r in rows]),
            "readout_final": P.mean_ci([r["readout_final"] for r in rows]),
            "any_runaway": bool(any(r["failure_modes"]["runaway"] for r in rows)),
            "any_negative_gain": bool(any(r["failure_modes"]["negative_gain"] for r in rows)),
            "any_out_of_band": bool(any(r["failure_modes"]["out_of_band"] for r in rows)),
            "physical_all_seeds": bool(all(r["failure_modes"]["physical"] for r in rows)),
            "frac_out_of_band": P.mean_ci([r["failure_modes"]["frac_out_of_band"] for r in rows]),
            "n_runaway_of_seeds": int(sum(r["failure_modes"]["runaway"] for r in rows)),
        }

    repeated_summary = {}
    for name, _hn, scale in REPEAT_RULES:
        key = name + ("+synaptic_scaling" if scale else "")
        repeated_summary[key] = agg_repeated(name, scale)

    # interference vs overlap: aggregate per (rule, swap_frac) across seeds
    interference_summary = {}
    for name in comp_rules:
        rows_by_sf = {}
        for s in competition_per_seed:
            for r in s["rules"]:
                if r["rule"] != name:
                    continue
                rows_by_sf.setdefault(r["swap_frac"], []).append(r)
        curve = []
        for sf in OVERLAP_SWAP_FRACS:
            rr = rows_by_sf[sf]
            curve.append({
                "swap_frac": sf,
                "kc_jaccard": P.mean_ci([r["kc_jaccard_A_B"] for r in rr]),
                "interference_readout_frac": P.mean_ci([r["interference_readout_frac"] for r in rr]),
                "frac_A_shared_changed_by_B": P.mean_ci([r["frac_A_shared_synapses_changed_by_B"] for r in rr]),
                "frac_A_only_changed_by_B": P.mean_ci([r["frac_A_only_synapses_changed_by_B"] for r in rr]),
                "learned_B_signed": P.mean_ci([r["learned_B_signed"] for r in rr]),
            })
        interference_summary[name] = curve

    retention_summary = {}
    for name in ret_rules:
        rows = [[r for r in s["rules"] if r["rule"] == name][0] for s in retention_per_seed]
        retention_summary[name] = {
            "da_gated": rows[0]["da_gated"],
            "readout_drift_pct": P.mean_ci([r["readout_drift_pct"] for r in rows]),
            "max_abs_gain_drift": max(r["max_abs_gain_drift"] for r in rows),
            "retained_perfectly_all_seeds": bool(all(r["retained_perfectly"] for r in rows)),
        }

    result = {
        "experiment": "EXP-PL06",
        "milestone": "v2.1 §10 (stability & continual learning; local rules +/- stabilization)",
        "evidence_class": "synthetic_validation",
        "e3_biological": "not_evaluable (no biological fly continual-learning recording to validate against)",
        "scope": ("REAL connectome STRUCTURE (FlyWire/Shiu 630, gamma1pedc) + the PL02 LOCAL rules as "
                  "the learning mechanism. STABILITY CHARACTERISATION of modelled dynamics on real "
                  "structure; NOT a biological-prediction claim. No human->fly transfer."),
        "circuit_counts": p["counts"],
        "compartment_provenance": {"mbon": [(r["cell_type"], r["top_nt"]) for r in p["mbon_readout"]],
                                   "dan": [(r["cell_type"], r["contacts_onto_compartment_mbons"])
                                           for r in p["dan_inputs"]],
                                   "da_per_mbon_normalized": np.round(d, 4).tolist()},
        "frozen_operating_point": {"pn_kc_scale": PN_KC_SCALE, "k_apl": K_APL, "model": MODEL,
                                   "learn_eta_per_step": LEARN_ETA, "odor_steps": P.ODOR_STEPS,
                                   "pair_steps": P.PAIR_STEPS,
                                   "source": "inherited verbatim from EXP-PL04/PL01 (not tuned here)"},
        "protocol": {"seeds": SEEDS, "n_episodes_repeat": N_EPISODES_REPEAT,
                     "n_episodes_compete_per_assoc": N_EPISODES_COMPETE, "n_gap": N_GAP,
                     "overlap_swap_fracs": OVERLAP_SWAP_FRACS, "blowup_abs_threshold": BLOWUP_ABS,
                     "stabilization_conditions": ["builtin_soft_bounds (rule as written)",
                                                  "none (_nostab: additive, no soft bound, no clip)",
                                                  "synaptic_scaling (external divisive normalisation)"]},
        "repeated_episodes_summary": repeated_summary,
        "interference_vs_overlap_summary": interference_summary,
        "retention_summary": retention_summary,
        "repeated_episodes_per_seed": repeated_per_seed,
        "competing_associations_per_seed": competition_per_seed,
        "retention_per_seed": retention_per_seed,
        "safeguards": {
            "hebb_stdp_not_assumed_stable": "unregulated additive rules (_nostab) are RUN and their "
                                            "divergence is reported, not assumed away",
            "reward_not_strengthen_all": "magnitude_dependent depresses some + potentiates other "
                                         "synapses under the SAME dopamine",
            "no_human_to_fly_transfer": True,
            "negatives_preserved": "DA-gated rules have NO intrinsic forgetting (perfect retention); "
                                   "synaptic scaling restores boundedness but violates locality "
                                   "(touches untrained synapses) -- both reported",
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


if __name__ == "__main__":
    main()

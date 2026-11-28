"""EXP-PL04 -- Learning + retention in the gamma1pedc MB compartment via the circuit's
OWN local plasticity rule (OBRI PRD v2.1, milestone M4).

QUESTION (PRD v2.1 §6 PL04): does a connectome-constrained circuit ACQUIRE and RETAIN an
odor association through its OWN local plasticity rule -- with NO whole-network backprop per
experience? PL04's value-add over EXP-FLY16 (which did acquisition/retention/forgetting with
the UNIDIRECTIONAL depression-only rule) is to do it with the v2.1 BIDIRECTIONAL,
magnitude-dependent rule (Davidson 2023: strong boutons depress, weak potentiate), to add
reversal / extinction / generalization, and to keep the no-backprop guarantee and the
offline-param-inference vs in-circuit-learning distinction explicit (§8).

WHAT IS REUSED READ-ONLY (never edited here):
  * experiments/EXP-PL01/baseline.py  -- the anatomically-grounded FIXED-WEIGHT gamma1pedc
    compartment (build_compartment, FixedWeightMBCompartment, make_odor_pn) + its PL01
    operating point (pn_kc_scale=2.0, k_apl=0.02, LIF). The KC sparse code for each odor comes
    from this spiking circuit through the REAL PN->KC wiring.
  * projectv/circuits/plastic_synapse.py -- the PL02 LOCAL plasticity rules. We use the
    magnitude-dependent BIDIRECTIONAL three-factor rule (e) as the learning mechanism, and the
    unidirectional ThreeFactor rule (d, FLY16-style) + the Fixed rule (a) as contrasts.
  * experiments/EXP-FLY21/torch_adex.py -- make_pn_drive (Poisson PN raster).

HONEST SCOPE (§13): connectome STRUCTURE is real (FlyWire/Shiu 630, gamma1pedc); the learning
DYNAMICS are a biologically-MOTIVATED MODEL, NOT fit to any biological learning recording. This
is MODELLED learning on real structure -> evidence class = synthetic_validation;
e3_biological = not_evaluable (no biological fly-learning trace to validate against). No
human->fly parameter transfer. Dopamine is a GATING third factor, not universal reward; reward
does NOT strengthen every synapse (the bidirectional rule depresses some, potentiates others
under the SAME dopamine). Negatives + cross-seed CIs preserved.

OFFLINE vs IN-CIRCUIT (§8): the OFFLINE-inferred/calibrated biological parameters (APL gain,
contacts->mV scale, plasticity eta/tau/theta) are SET ONCE and FROZEN before learning. The
IN-CIRCUIT learning is the running LocalPlasticityRule updating the per-synapse gain g through
local activity+dopamine only. We assert g changes ONLY via rule.step -- no optimizer, no
backward() ever touches g (the rule is pure numpy; the spiking circuit runs inference-only).

Run: .venv/bin/python experiments/EXP-PL04/run_pl04.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01 lesson: tiny tensors -> single thread (66s vs 9.5min)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL01"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-FLY21"))

import torch_adex as ta  # noqa: E402  (read-only reuse: Poisson PN raster)
from baseline import (  # noqa: E402  (read-only reuse: PL01 fixed-weight compartment)
    build_compartment, CompartmentCircuit, FixedWeightMBCompartment, SimConfig, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (read-only reuse: PL02 rules)
    PlasticityParams, baseline_gain_weights, make_rule,
)

RESULTS = os.path.join(HERE, "results_pl04.json")
DEV = torch.device("cpu")

# ---- OFFLINE-SET / FROZEN params (calibration + protocol; NOT learned in-circuit) ----------
# Circuit operating point: taken verbatim from the PL01 baseline (calibrated there to the
# biological KC-sparseness band; an OFFLINE inference step, kept separate from learning).
PN_KC_SCALE = 2.0
K_APL = 0.02
MODEL = "LIF"
# Stimulus protocol (fixed; not tuned per result).
N_STEPS, ODOR_ON, ODOR_OFF = 3000, 500, 2500
PN_ACTIVE_FRAC, PN_RATE_HZ, DT = 0.10, 100.0, 0.1
# Learning protocol (trial structure). An odor presentation is ODOR_STEPS odor-only steps
# (build the local eligibility + Ca proxy; DA-gated rules make NO change here) followed by
# PAIR_STEPS reinforced steps (DA on). This odor->DA order is the one PL02 showed produces
# plasticity (the eligibility trace bridges odor to the later dopamine). The Ca proxy reaches
# near steady-state during the odor steps so the magnitude-dependent sign-split is correctly
# set by bouton strength (Davidson) rather than by how long DA has been on.
N_TRIALS = 12            # CS+ paired trials (CS- unpaired interleaved)
ODOR_STEPS = 6           # odor-only steps per presentation (trace build-up; ~tau_ca/tau_elig)
PAIR_STEPS = 1           # reinforced (DA-on) steps per presentation
PLAST_DT = 1.0           # plasticity-step dt (trace units; matches PL02)
# A SHARED per-step learning rate used for ALL rules so NEITHER saturates -> a graded,
# comparable learning regime (a modelling/protocol choice, reported transparently; NOT fit to
# any biological measurement). Smaller than the PlasticityParams default (0.20) because we apply
# several steps per trial with no passive recovery during acquisition.
LEARN_ETA = 0.02
TAU_RECOVER = 60.0       # passive-recovery time constant for the RETENTION model (free param,
                         # a SEPARATE consolidation model, NOT part of the local rule -- see §retention)
RULES_UNDER_TEST = ["fixed", "three_factor", "magnitude_dependent"]


# ============================================================================================
# odor / KC-code helpers
# ============================================================================================
def odor_raster(n_pn, active_idx, seed):
    return ta.make_pn_drive(n_pn, active_idx, rate_hz=PN_RATE_HZ, n_steps=N_STEPS, dt=DT,
                            device=DEV, seed=seed, onset_step=ODOR_ON, offset_step=ODOR_OFF)


def similar_pn(active_idx, n_pn, swap_frac, seed):
    """A NOVEL odor overlapping `active_idx` in PN space: keep (1-swap_frac), replace the rest
    with fresh PNs. Used to build a held-out generalization odor that overlaps CS+ in KC space."""
    rng = np.random.default_rng(seed)
    active = np.asarray(active_idx)
    k_keep = int(round((1.0 - swap_frac) * len(active)))
    keep = rng.choice(active, size=k_keep, replace=False)
    pool = np.setdiff1d(np.arange(n_pn), active)
    add = rng.choice(pool, size=len(active) - k_keep, replace=False)
    return np.sort(np.concatenate([keep, add]))


def kc_code(sim, circ, active_pn, seed):
    """Sparse KC activity for one odor, from the SPIKING compartment through the real PN->KC
    wiring. Returned as a BINARY membership vector (KC in the sparse code or not): this matches
    the plasticity rule's Ca-reference calibration (ca_ref_activity=1.0), so the magnitude-
    dependent sign-split is set by BOUTON strength (as intended) rather than by the KC rate
    scale. KC->MBON plasticity is feed-forward and does NOT change the KC code, so each odor's
    KC code is computed ONCE and reused for all plasticity steps/readouts."""
    out = sim.run_odor(odor_raster(circ.n_pn, active_pn, seed=seed))
    return (out["kc_counts"].astype(np.float64) > 0).astype(np.float64)


def jaccard(a, b):
    sa, sb = set(np.where(a > 0)[0]), set(np.where(b > 0)[0])
    return len(sa & sb) / max(1, len(sa | sb))


# ============================================================================================
# readouts (two, kept honest): fast RATE readout (what the rule controls) + a through-circuit
# SPIKING readout (rebuild the compartment with learned gain -> genuine MBON spiking response)
# ============================================================================================
def rate_readout(rule, kc):
    """Mean MBON-gamma1pedc response under the CURRENT learned efficacy g*w0 (reflects weights)."""
    return float((kc @ rule.weights()).mean())


def spiking_readout(circ, rule, active_pn, cfg, seed):
    """Through-circuit SPIKING MBON response under the learned gain: rebuild the fixed-weight
    compartment with W_KC_MBON scaled by the per-synapse learned gain and run the odor raster.
    Confirms the rate readout tracks a genuine spiking MBON change (not an artefact of the
    rate approximation)."""
    circ2 = CompartmentCircuit(
        name=circ.name, pn_ids=circ.pn_ids, kc_ids=circ.kc_ids, mbon_ids=circ.mbon_ids,
        dan_ids=circ.dan_ids, W_PN_KC=circ.W_PN_KC,
        W_KC_MBON=circ.W_KC_MBON * rule.g,  # learned gain applied to raw contacts (g=1 -> naive)
        W_DAN_MBON=circ.W_DAN_MBON, provenance=circ.provenance)
    sim = FixedWeightMBCompartment(circ2, cfg, device="cpu")
    out = sim.run_odor(odor_raster(circ.n_pn, active_pn, seed=seed))
    return float(np.mean(out["mbon_rate_hz"]))


# ============================================================================================
# the LOCAL learning loop (the ONLY place g changes)
# ============================================================================================
def clear_traces(rule):
    """Clear the FAST, within-presentation synapse-local traces (eligibility, Ca proxy, STDP
    timing) between distinct odor presentations -- WITHOUT touching the gain g (the memory).
    Essential for locality: otherwise one odor's eligibility would bleed into the NEXT odor's
    dopamine window and write plasticity onto the wrong (unpaired) synapses. Uses only the
    rule's public state attributes; the plastic_synapse module is NOT edited."""
    for attr in ("a_pre", "e", "ca", "x_pre", "y_post"):
        getattr(rule, attr)[:] = 0.0


def present(rule, kc, da, odor_steps=ODOR_STEPS, pair_steps=PAIR_STEPS, dt=PLAST_DT):
    """Present one odor as odor-only steps (DA off: builds the local eligibility + Ca proxy)
    followed by reinforced steps (DA on). `da` is the compartmental dopamine vector (per MBON);
    da all-zero => UNPAIRED presentation (no reinforcement anywhere). Traces are cleared first so
    this presentation's eligibility cannot have come from a previous odor. post = MBON activity
    under current efficacy (local; used by Hebb/STDP, harmless for the DA-gated rules)."""
    clear_traces(rule)
    zero_da = np.zeros_like(da)
    for _ in range(odor_steps):
        rule.step(kc, kc @ rule.weights(), zero_da, dt=dt)   # odor alone: no DA -> no change (DA-gated)
    for _ in range(pair_steps):
        rule.step(kc, kc @ rule.weights(), da, dt=dt)        # reinforced: DA on


def pct(a, b):
    return round(100.0 * (b - a) / a, 2) if a else 0.0


def reachable_mask(kc_plus):
    """CS+-reachable KC->MBON synapses = active CS+ KCs x the 2 gamma1pedc MBONs (both DA-bathed)."""
    return (kc_plus > 0)


# ============================================================================================
# one full experiment for one plasticity rule (one seed)
# ============================================================================================
def run_rule(name, circ, w0, bouton, cfg, odors, kcs, d, seed):
    params = PlasticityParams(seed=seed, eta=LEARN_ETA)  # documented defaults; NOT fit to data
    rule = make_rule(name, w0, bouton, params)
    zero_d = np.zeros_like(d)
    kc_plus, kc_minus, kc_novel = kcs["csplus"], kcs["csminus"], kcs["novel"]
    kc_c1, kc_c2 = kcs["ctrl1"], kcs["ctrl2"]
    act = reachable_mask(kc_plus)

    def readouts():
        return {k: round(rate_readout(rule, v), 6) for k, v in kcs.items()}

    before = readouts()
    before_spk = {o: round(spiking_readout(circ, rule, odors[o], cfg, seed=5000 + i), 3)
                  for i, o in enumerate(["csplus", "csminus", "novel"])}

    g_naive = rule.g.copy()

    # ---- ACQUISITION: CS+ paired with PPL101 dopamine; CS- unpaired (no DA) ----
    acq_curve = []
    for t in range(N_TRIALS):
        present(rule, kc_plus, d)         # CS+ odor->DA (reinforced)
        present(rule, kc_minus, zero_d)   # CS- unpaired (no DA anywhere)
        acq_curve.append({"trial": t + 1,
                           "csplus": round(rate_readout(rule, kc_plus), 6),
                           "csminus": round(rate_readout(rule, kc_minus), 6),
                           "novel": round(rate_readout(rule, kc_novel), 6)})
    after = readouts()
    after_spk = {o: round(spiking_readout(circ, rule, odors[o], cfg, seed=5000 + i), 3)
                 for i, o in enumerate(["csplus", "csminus", "novel"])}
    g_trained = rule.g.copy()

    # ---- weight-change structure (the memory trace): which synapses up/down/unchanged ----
    dg = rule.g - g_naive
    rv = dg[act]                       # CS+-reachable synapses
    other = dg[~act]                   # CS+-inactive KCs (should be exactly unchanged: DA-gated)
    trace = {
        "n_reachable_synapses": int(rv.size),
        "n_strengthen": int((rv > 1e-6).sum()),
        "n_weaken": int((rv < -1e-6).sum()),
        "n_unchanged": int((np.abs(rv) <= 1e-6).sum()),
        "mean_dg_up": round(float(rv[rv > 1e-6].mean()), 5) if (rv > 1e-6).any() else 0.0,
        "mean_dg_down": round(float(rv[rv < -1e-6].mean()), 5) if (rv < -1e-6).any() else 0.0,
        "bidirectional": bool((rv > 1e-6).any() and (rv < -1e-6).any()),
        "max_abs_change_on_inactive_KC": round(float(np.abs(other).max()), 8) if other.size else 0.0,
    }

    acq = {"csplus_change_pct": pct(before["csplus"], after["csplus"]),
           "csminus_change_pct": pct(before["csminus"], after["csminus"]),
           "ctrl1_change_pct": pct(before["ctrl1"], after["ctrl1"]),
           "ctrl2_change_pct": pct(before["ctrl2"], after["ctrl2"]),
           "novel_change_pct": pct(before["novel"], after["novel"])}
    acq_spk = {o: pct(before_spk[o], after_spk[o]) for o in before_spk}

    # specificity + generalization
    specificity = {
        "csplus_vs_csminus_ratio": (round(abs(acq["csplus_change_pct"]) /
                                          (abs(acq["csminus_change_pct"]) + 1e-9), 1)),
        "csplus_vs_ctrl_mean_ratio": round(abs(acq["csplus_change_pct"]) /
                                           (np.mean([abs(acq["ctrl1_change_pct"]),
                                                     abs(acq["ctrl2_change_pct"])]) + 1e-9), 1),
        "generalization_novel_frac_of_csplus": (round(acq["novel_change_pct"] /
                                                acq["csplus_change_pct"], 3)
                                                if acq["csplus_change_pct"] else 0.0),
        "novel_kc_overlap_with_csplus_jaccard": round(jaccard(kc_plus, kc_novel), 3),
    }

    # ---- RETENTION / forgetting. The local rule has NO intrinsic decay term, so with no
    # further input the memory is held INDEFINITELY (perfect retention -- an honest negative).
    # A graded forgetting curve requires a SEPARATE passive-recovery/consolidation model
    # g(t)=g_naive+(g_trained-g_naive)*exp(-t/tau) (same form FLY16 used; tau an offline free
    # param). We report BOTH so the distinction is explicit. ----
    delays = [0, 15, 30, 60, 120, 240]
    retention_decay, retention_nodecay = [], []
    denom_plus = (before["csplus"] - after["csplus"])
    for dly in delays:
        g_dec = g_naive + (g_trained - g_naive) * np.exp(-dly / TAU_RECOVER)
        rule.g = g_dec
        rd = rate_readout(rule, kc_plus)
        frac = round((before["csplus"] - rd) / denom_plus, 3) if abs(denom_plus) > 1e-12 else 0.0
        retention_decay.append({"delay": dly, "csplus_readout": round(rd, 6),
                                "memory_retained_frac": frac})
        # no-decay: g frozen -> readout constant at the trained value
        rule.g = g_trained
        retention_nodecay.append({"delay": dly, "csplus_readout": round(after["csplus"], 6),
                                  "memory_retained_frac": 1.0})
    rule.g = g_trained.copy()

    # ---- EXTINCTION: CS+ presented UNPAIRED (da=0) after acquisition. For a DA-gated rule this
    # produces NO weight change -> NO extinction via CS+-alone. Honest negative: extinction in
    # the fly is an ACTIVE process driven by a reward-omission / opposing DAN, which the extracted
    # gamma1pedc inputs (PPL101 only, aversive) do not provide. ----
    g_pre_ext = rule.g.copy()
    for _ in range(N_TRIALS):
        present(rule, kc_plus, zero_d)   # CS+ unpaired
    ext_readout = rate_readout(rule, kc_plus)
    extinction = {
        "csplus_readout_after_acq": round(after["csplus"], 6),
        "csplus_readout_after_cs_alone": round(ext_readout, 6),
        "change_pct": pct(after["csplus"], ext_readout),
        "max_abs_gain_change": round(float(np.abs(rule.g - g_pre_ext).max()), 8),
        "note": ("CS+-alone drives NO plasticity for the DA-gated rule (extinction needs an "
                 "opposing/reward-omission DAN not present in gamma1pedc inputs)"),
    }
    rule.g = g_trained.copy()

    # ---- REVERSAL: swap contingencies -- now CS- is PAIRED with DA, CS+ is UNPAIRED. Track the
    # CS+ and CS- readouts across the reversal block (ties to Handler contingency reversal). ----
    rev_curve = []
    for t in range(N_TRIALS):
        present(rule, kc_minus, d)        # CS- now reinforced
        present(rule, kc_plus, zero_d)    # CS+ now unpaired
        rev_curve.append({"trial": t + 1,
                          "csplus": round(rate_readout(rule, kc_plus), 6),
                          "csminus": round(rate_readout(rule, kc_minus), 6)})
    reversal = {
        "csplus_readout": [round(after["csplus"], 6), round(rate_readout(rule, kc_plus), 6)],
        "csminus_readout": [round(after["csminus"], 6), round(rate_readout(rule, kc_minus), 6)],
        "csplus_change_pct_during_reversal": pct(after["csplus"], rate_readout(rule, kc_plus)),
        "csminus_change_pct_during_reversal": pct(after["csminus"], rate_readout(rule, kc_minus)),
        "curve": rev_curve,
        "note": ("reversal writes a NEW association onto CS- KCs; CS+ (now unpaired) is frozen "
                 "by the DA-gate -- behavioural CS+ weakening would need passive decay or an "
                 "opposing DAN (same limitation as extinction)"),
    }
    rule.g = g_trained.copy()

    return {
        "rule": name,
        "da_gated": bool(rule.da_gated),
        "bidirectional_capable": bool(rule.bidirectional),
        "before_rate": before, "after_rate": after,
        "before_spiking_rate_hz": before_spk, "after_spiking_rate_hz": after_spk,
        "acquisition_pct_rate": acq, "acquisition_pct_spiking": acq_spk,
        "acquisition_curve": acq_curve,
        "weight_trace": trace,
        "specificity": specificity,
        "retention_with_passive_recovery": retention_decay,
        "retention_no_decay_local_rule": retention_nodecay,
        "extinction": extinction,
        "reversal": reversal,
        "final_gain_range": [round(float(rule.g.min()), 4), round(float(rule.g.max()), 4)],
    }


# ============================================================================================
# no-backprop + offline/in-circuit verification (STRICT, §8/§13)
# ============================================================================================
def verify_no_backprop(circ, w0, bouton, kc_plus, d, seed):
    """(1) locality: zeroing one presynaptic KC leaves its ENTIRE synapse row unchanged;
    (2) DA-gating: CS+ with da=0 leaves DA-gated weights exactly unchanged;
    (3) the rule is pure-numpy with no autograd graph -> structurally no network backprop;
    (4) g changes ONLY via rule.step (an explicit in-circuit update, not an optimizer)."""
    checks = {}
    # (1) locality
    rule = make_rule("magnitude_dependent", w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    kc0 = kc_plus.copy()
    silent = int(np.where(kc0 > 0)[0][0])     # pick one active KC and silence it
    kc0[silent] = 0.0
    g0 = rule.g.copy()
    present(rule, kc0, d)
    checks["locality_silenced_KC_row_unchanged"] = bool(
        np.allclose(rule.g[silent], g0[silent]))
    checks["locality_other_rows_did_change"] = bool(not np.allclose(rule.g, g0))
    # (2) DA-gating: CS+ alone -> no change
    rule2 = make_rule("magnitude_dependent", w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    g2 = rule2.g.copy()
    present(rule2, kc_plus, np.zeros_like(d))
    checks["da_gating_csplus_alone_no_change"] = bool(np.array_equal(rule2.g, g2))
    # (3) no autograd anywhere in the plasticity state
    checks["plasticity_state_is_numpy_no_autograd"] = bool(isinstance(rule.g, np.ndarray))
    # (4) spiking circuit runs inference-only (no tensor requires grad)
    cfg = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    checks["spiking_weights_no_grad"] = bool(
        (not sim.W_kc_mbon.requires_grad) and (not sim.W_pn_kc.requires_grad))
    checks["all_pass"] = all(v for k, v in checks.items())
    return checks


# ============================================================================================
# main
# ============================================================================================
def mean_ci(vals):
    a = np.asarray(vals, dtype=np.float64)
    m = float(a.mean())
    sd = float(a.std(ddof=1)) if a.size > 1 else 0.0
    ci = 1.96 * sd / np.sqrt(a.size) if a.size > 1 else 0.0  # normal-approx 95% CI
    return {"mean": round(m, 4), "sd": round(sd, 4), "ci95": round(float(ci), 4), "n": int(a.size),
            "values": [round(float(x), 4) for x in a]}


def main():
    t0 = time.time()
    torch.manual_seed(0)
    print("EXP-PL04 -- learning + retention in gamma1pedc via the circuit's OWN local rule\n")
    circ = build_compartment("gamma1pedc")
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    cfg = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    p = circ.provenance
    print(f"[circuit] gamma1pedc: {p['counts']}")
    print(f"          MBON readout: {[(r['cell_type'], r['top_nt']) for r in p['mbon_readout']]}")
    print(f"          DAN (dopamine): {[(r['cell_type'], r['contacts_onto_compartment_mbons']) for r in p['dan_inputs']]}")

    # compartmental PPL101 dopamine: activate all gamma1pedc DANs (both PPL101) -> per-MBON DA
    dan_pattern = np.ones(circ.n_dan, dtype=np.float64)
    d = dan_pattern @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    print(f"          compartmental DA (per MBON, normalized): {np.round(d, 3).tolist()}")

    seeds = [0, 1, 2]
    per_seed = []
    for sd in seeds:
        # odors (PN patterns); KC codes from the SPIKING circuit (computed once each)
        odors = {
            "csplus": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + sd),
            "csminus": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + sd),
            "ctrl1": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=300 + sd),
            "ctrl2": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=400 + sd),
        }
        odors["novel"] = similar_pn(odors["csplus"], circ.n_pn, swap_frac=0.4, seed=500 + sd)
        kcs = {k: kc_code(sim, circ, v, seed=700 + sd) for k, v in odors.items()}
        kc_overlaps = {
            "csplus_csminus": round(jaccard(kcs["csplus"], kcs["csminus"]), 3),
            "csplus_novel": round(jaccard(kcs["csplus"], kcs["novel"]), 3),
            "csplus_ctrl1": round(jaccard(kcs["csplus"], kcs["ctrl1"]), 3),
        }
        rules_out = {name: run_rule(name, circ, w0, bouton, cfg, odors, kcs, d, sd)
                     for name in RULES_UNDER_TEST}
        nobp = verify_no_backprop(circ, w0, bouton, kcs["csplus"], d, sd)
        per_seed.append({"seed": sd, "kc_active_csplus": int((kcs["csplus"] > 0).sum()),
                         "kc_overlaps": kc_overlaps, "rules": rules_out, "no_backprop": nobp})
        print(f"[seed {sd}] CS+ active KCs={int((kcs['csplus']>0).sum())}  overlaps={kc_overlaps}  "
              f"no_backprop_all_pass={nobp['all_pass']}")
        for name in RULES_UNDER_TEST:
            r = rules_out[name]
            print(f"    {name:20s} CS+ {r['acquisition_pct_rate']['csplus_change_pct']:+7.2f}%  "
                  f"CS- {r['acquisition_pct_rate']['csminus_change_pct']:+6.2f}%  "
                  f"novel {r['acquisition_pct_rate']['novel_change_pct']:+6.2f}%  "
                  f"trace[up/down]={r['weight_trace']['n_strengthen']}/{r['weight_trace']['n_weaken']}  "
                  f"spk CS+ {r['acquisition_pct_spiking']['csplus']:+6.2f}%")

    # ---- cross-seed aggregation (mean +/- 95% CI), preserving negatives ----
    agg = {}
    for name in RULES_UNDER_TEST:
        agg[name] = {
            "acq_csplus_pct": mean_ci([s["rules"][name]["acquisition_pct_rate"]["csplus_change_pct"] for s in per_seed]),
            "acq_csminus_pct": mean_ci([s["rules"][name]["acquisition_pct_rate"]["csminus_change_pct"] for s in per_seed]),
            "acq_novel_pct": mean_ci([s["rules"][name]["acquisition_pct_rate"]["novel_change_pct"] for s in per_seed]),
            "acq_csplus_spiking_pct": mean_ci([s["rules"][name]["acquisition_pct_spiking"]["csplus"] for s in per_seed]),
            "csplus_vs_csminus_ratio": mean_ci([s["rules"][name]["specificity"]["csplus_vs_csminus_ratio"] for s in per_seed]),
            "generalization_frac": mean_ci([s["rules"][name]["specificity"]["generalization_novel_frac_of_csplus"] for s in per_seed]),
            "n_strengthen": mean_ci([s["rules"][name]["weight_trace"]["n_strengthen"] for s in per_seed]),
            "n_weaken": mean_ci([s["rules"][name]["weight_trace"]["n_weaken"] for s in per_seed]),
            "bidirectional": bool(all(s["rules"][name]["weight_trace"]["bidirectional"] for s in per_seed)),
            "extinction_change_pct": mean_ci([s["rules"][name]["extinction"]["change_pct"] for s in per_seed]),
            "reversal_csminus_pct": mean_ci([s["rules"][name]["reversal"]["csminus_change_pct_during_reversal"] for s in per_seed]),
            "reversal_csplus_pct": mean_ci([s["rules"][name]["reversal"]["csplus_change_pct_during_reversal"] for s in per_seed]),
            "max_abs_change_on_inactive_KC": max(s["rules"][name]["weight_trace"]["max_abs_change_on_inactive_KC"] for s in per_seed),
        }

    # bidirectional vs unidirectional contrast (honest, at THIS compartment)
    uni, bi = agg["three_factor"], agg["magnitude_dependent"]
    contrast = {
        "acq_csplus_uni_vs_bi": [uni["acq_csplus_pct"]["mean"], bi["acq_csplus_pct"]["mean"]],
        "specificity_uni_vs_bi": [uni["csplus_vs_csminus_ratio"]["mean"], bi["csplus_vs_csminus_ratio"]["mean"]],
        "generalization_uni_vs_bi": [uni["generalization_frac"]["mean"], bi["generalization_frac"]["mean"]],
        "sign_structure": {
            "three_factor": "depression-only (n_strengthen==0 by construction)",
            "magnitude_dependent": f"bidirectional={bi['bidirectional']} "
                                   f"(up~{bi['n_strengthen']['mean']}, down~{bi['n_weaken']['mean']})"},
        "reversal_csminus_uni_vs_bi": [uni["reversal_csminus_pct"]["mean"], bi["reversal_csminus_pct"]["mean"]],
    }

    result = {
        "experiment": "EXP-PL04",
        "milestone": "v2.1 M4 (learning + retention via the circuit's OWN local rule; no backprop)",
        "evidence_class": "synthetic_validation",
        "scope": ("REAL connectome STRUCTURE (FlyWire/Shiu 630, gamma1pedc compartment) + the PL02 "
                  "LOCAL bidirectional magnitude-dependent plasticity rule as the learning "
                  "mechanism. MODELLED learning on real structure; NOT validated against any "
                  "biological learning recording."),
        "e3_biological": "not_evaluable (no biological fly-learning recording to validate against)",
        "circuit_counts": p["counts"],
        "compartment_provenance": {"mbon": [(r["cell_type"], r["top_nt"]) for r in p["mbon_readout"]],
                                   "dan": [(r["cell_type"], r["contacts_onto_compartment_mbons"]) for r in p["dan_inputs"]],
                                   "da_per_mbon_normalized": np.round(d, 4).tolist()},
        "offline_vs_in_circuit": {
            "offline_inferred_frozen": {
                "note": "set ONCE before learning; a calibration/param-inference step, NOT learned in-circuit",
                "pn_kc_scale": PN_KC_SCALE, "k_apl": K_APL, "model": MODEL,
                "kc_sparseness_calibration_source": "EXP-PL01 (biological 5-10% band)",
                "learn_eta_per_step": LEARN_ETA,
                "plasticity_defaults": "PlasticityParams (tau/theta documented defaults; NOT fit to data; "
                                       "per-step eta set to a shared graded-regime value, reported)",
                "retention_tau_recover": TAU_RECOVER},
            "in_circuit_learning": {
                "note": "the ONLY thing that learns: per-synapse gain g updated by the local rule "
                        "from local activity+dopamine; g changes ONLY via rule.step; no optimizer, "
                        "no backward() touches g"},
        },
        "learning_protocol": {"n_trials": N_TRIALS, "odor_steps": ODOR_STEPS,
                              "pair_steps": PAIR_STEPS, "learn_eta": LEARN_ETA,
                              "plast_dt": PLAST_DT, "pn_active_frac": PN_ACTIVE_FRAC,
                              "pn_rate_hz": PN_RATE_HZ, "sim_ms": N_STEPS * DT,
                              "cs_plus": "paired with compartmental PPL101 dopamine",
                              "cs_minus": "unpaired (zero dopamine)"},
        "no_backprop_verification": {"per_seed": [s["no_backprop"] for s in per_seed],
                                     "all_seeds_pass": all(s["no_backprop"]["all_pass"] for s in per_seed)},
        "cross_seed_summary": agg,
        "bidirectional_vs_unidirectional_contrast": contrast,
        "per_seed": per_seed,
        "safeguards": {
            "reward_not_strengthen_all": "bidirectional rule depresses some + potentiates other "
                                         "synapses under the SAME dopamine (see weight_trace)",
            "dopamine_is_gating_not_universal_reward": True,
            "ca_vs_efficacy_separate": "observation (Ca/ACh) modelled separately in PL02; here the "
                                       "Ca proxy only sets the per-synapse sign, a weight change "
                                       "still requires the dopamine gate",
            "no_human_to_fly_transfer": True,
            "stationary_model_distinguishable": "the 'fixed' rule shows exactly 0 change on every "
                                                "measure (before==after) -> a correct-stationary "
                                                "model is separable from a learning one",
            "negatives_preserved": "local rule has NO intrinsic forgetting (perfect retention w/o a "
                                   "separate decay model); CS+-alone does NOT extinguish; CS+ frozen "
                                   "under reversal -- all reported, not hidden"},
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


if __name__ == "__main__":
    main()

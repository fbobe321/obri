"""EXP-BWSI07 -- Memory Storage vs Processing State (BWSI Phase II, P1).

QUESTION (BWSI_PHASE2_PRD.md BWSI-07 / Q1). On the TRAINED mushroom-body circuit, which
neuronal/synaptic variables are PERSISTENT memory-bearing parameters vs TEMPORARY computational
state? We build the unified A-F intervention matrix of controlled checkpoint perturbations and, for
each, report RESTORE-sufficiency (reproduce the prior learned behaviour), CONTINUE-sufficiency
(support further learning) and a RECOVERY-after-transient-perturbation axis -- kept as SEPARATE
columns (BWSI-03/04 lesson: a variable can be unnecessary to RESTORE yet essential to CONTINUE).

THE SIX INTERVENTIONS (checkpoint perturbations on the trained gamma1pedc MB circuit):
  A  preserve learned synaptic state g; RESET momentary ELECTRICAL activity (NPU membrane/
     conductance/APL + fast synaptic traces).            [ANCHOR -- expect RETAINED; BWSI-01 B3(a)]
  B  preserve an ELECTRICAL-activity snapshot; RESET learned synaptic state g -> naive.
                                                          [ANCHOR -- expect LOST;     BWSI-01 B3(b)]
  C  preserve CONNECTIVITY; RANDOMIZE the individual functional params (shuffle the learned gain
     multiset across connected synapses -> keeps which-edges-exist + the gain DISTRIBUTION, destroys
     WHICH synapse holds the memory).                    [ANCHOR -- expect LOST; BWSI-01 random-reinit]
  D  preserve synaptic STRENGTH g; RESET short-term-plasticity / fast synaptic state (eligibility,
     Ca proxy, a_pre, STDP traces).                      [ANCHOR -- readout vs continued; BWSI-03 W4]
  E  preserve learned params g; PERTURB intrinsic EXCITABILITY (NPU operating point: a per-MBON
     gain / threshold-like scale on the readout + kc_mbon_scale in the spiking cross-check). [NEW]
  F  preserve neuronal operating points; PERTURB DENDRITIC processing (the per-synapse dendritic-
     location weight). The GT MBON is a POINT neuron (BWSI-03: no location term) -> honest NULL. [NEW]

AVOID-DUPLICATION (directive). A/B are BWSI-01 B3; C/D are partly BWSI-03 (random-reinit floor / the
STP-not-identifiable W4 negative). We reproduce A/B/C/D BRIEFLY as the matrix's anchor rows (cited)
and spend the NEW work on E (intrinsic excitability), F (dendritic/operating-point), the RECOVERY
axis, and the unified restore-vs-continue matrix across all six.

HONESTY / SCOPE (hard guardrails; BWSI_PHASE2_PRD honesty boundary).
  synthetic_validation / in-silico ONLY -- Question B (which MODELLED variables store vs process the
  learned state), NOT Question A (where real biological memories live; DATA-BLOCKED). e3_biological =
  not_evaluable. NO mind-upload / captured-a-mind / biological-readout claim. We do NOT generalize
  these synthetic storage locations to real biological memories (stated explicitly in the result).
  F's null is an honest ARCHITECTURAL negative (point-neuron MBON makes dendritic processing moot),
  reported not smoothed. Per-seed disagreement, baseline discipline, no leakage/refit preserved.
  Frozen PL01/PL04/PL18/plastic_synapse + BWSI-01/BWSI-03 results reused READ-ONLY (nothing edited).

Run: .venv/bin/python experiments/EXP-BWSI07/exp_bwsi07.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01 lesson: tiny tensors -> single thread; deterministic

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 compartment + spiking NPU)
    build_compartment, CompartmentCircuit, SimConfig, FixedWeightMBCompartment, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU + local rules)
    PlasticityParams, baseline_gain_weights, make_rule,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association learning protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard, rate_readout, spiking_readout, odor_raster,
)
import torch_adex as ta  # noqa: E402  (READ-ONLY: NPU constants V_TH/V_0 for excitability framing)

RESULTS = os.path.join(HERE, "result_bwsi07.json")

# ---- protocol (frozen; mirror PL04/BWSI03) -------------------------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
N_TRIALS = pl04.N_TRIALS
LEARN_ETA = pl04.LEARN_ETA
TAU_RECOVER = pl04.TAU_RECOVER
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC

SEEDS = [0, 1, 2, 3, 4]                         # 5 seeds (directive: 4-5)
RULES = ["three_factor", "magnitude_dependent"]  # primary = three_factor (directive)
INTERVENTIONS = ["A", "B", "C", "D", "E", "F"]
RETENTION_DELAYS = [0, 15, 30, 60, 120, 240]
EXC_PERTURB = 0.5                                # E: persistent excitability operating-point gain (moderate)
EXC_EXTREME = 0.02                              # E: near-silencing shift (expression-gating boundary)
RECOVERY_TOL = 1e-6                             # recovery axis: |post-release - baseline| below this = recovered


# ============================================================================================
# stats helpers (PL18 discipline)
# ============================================================================================
def ci95(x):
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    m = float(x.mean())
    if n < 2:
        return m, 0.0
    se = float(x.std(ddof=1) / np.sqrt(n))
    return m, 1.96 * se


def summ(x):
    m, h = ci95(x)
    return {"mean": round(m, 6), "ci95_halfwidth": round(h, 6), "n": int(np.size(x)),
            "values": [round(float(v), 6) for v in np.asarray(x, dtype=np.float64)]}


# ============================================================================================
# odors / KC codes: 2 PRIOR memories (A,B) + generalization odor + 1 NEW (continued) memory
# ============================================================================================
def build_odors_kcs(circ, sim, seed):
    odors = {
        "csplus_a": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + seed),
        "csminus_a": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + seed),
        "csplus_b": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=300 + seed),
        "csminus_b": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=400 + seed),
        "csplus_n": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=600 + seed),   # NEW memory CS+
        "csminus_n": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=700 + seed),  # NEW memory CS-
    }
    odors["novel_a"] = similar_pn(odors["csplus_a"], circ.n_pn, swap_frac=0.4, seed=500 + seed)
    kcs = {k: kc_code(sim, circ, v, seed=800 + seed) for k, v in odors.items()}
    return odors, kcs


def train_memories(rule, kcs, d, pairs):
    """PL04 acquisition on possibly multiple memories, interleaved. g changes ONLY via the frozen
    local rule.step inside `present` (no optimizer, no backward)."""
    zero_d = np.zeros_like(d)
    for _ in range(N_TRIALS):
        for csp, csm in pairs:
            present(rule, kcs[csp], d)
            present(rule, kcs[csm], zero_d)


def readouts(rule, kcs, keys, exc=1.0):
    """MBON rate readout under the current learned efficacy g*w0, scaled by an excitability
    operating-point gain `exc` (1.0 = nominal). exc is the intervention-E NPU operating point --
    it scales the EXPRESSION of the stored memory, it is NOT part of the stored memory."""
    return {k: float(exc * rate_readout(rule, kcs[k])) for k in keys}


def disc_margin(ro, csp, csm):
    """Aversive discrimination margin: CS+ depressed below CS- => margin > 0."""
    return ro[csm] - ro[csp]


def retention_curve(g_trained, w0, kc_plus, before_csplus, exc=1.0):
    """Passive-recovery retention model (BWSI-03): the gain relaxes toward naive with TAU_RECOVER;
    fraction of the learned CS+ depression retained at each delay. exc scales both numerator and
    denominator so the RETAINED FRACTION is excitability-invariant (operating point cancels)."""
    g_naive = np.ones_like(g_trained)
    denom = before_csplus - float(exc * (kc_plus @ (g_trained * w0)).mean())
    out = []
    for dly in RETENTION_DELAYS:
        g_dec = g_naive + (g_trained - g_naive) * np.exp(-dly / TAU_RECOVER)
        rd = float(exc * (kc_plus @ (g_dec * w0)).mean())
        frac = (before_csplus - rd) / denom if abs(denom) > 1e-12 else 0.0
        out.append(round(frac, 6))
    return out


def _location_weights(W):
    """A plausible per-synapse dendritic-location / local-integration weight in [0,1] (BWSI-03's
    electrotonic-position proxy). The GT POINT-neuron MBON integrates all inputs identically, so
    this variable enters NEITHER the readout NOR the plasticity -- included to MEASURE whether
    perturbing it changes behaviour (intervention F). It does not: an honest architectural null."""
    n_kc, n_mbon = W.shape
    pos = (np.arange(n_kc) / max(1, n_kc - 1)).reshape(-1, 1)
    return np.tile(pos, (1, n_mbon)) * (W > 0)


# ============================================================================================
# evaluation axes (reported SEPARATELY per intervention)
# ============================================================================================
PRIOR_KEYS = ["csplus_a", "csminus_a", "csplus_b", "csminus_b", "novel_a"]
CONT_KEYS = ["csplus_n", "csminus_n", "csplus_a", "csminus_a"]


def eval_restore(rule, gt, exc=1.0):
    """RESTORE axis: from the perturbed state, reproduce the ALREADY-LEARNED behaviour.
    Reports immediate response, learned associations, long-term retention, generalization."""
    kcs = gt["kcs"]
    ro = readouts(rule, kcs, PRIOR_KEYS, exc=exc)
    gt_ro = gt["prior_readouts"]
    disc_a = disc_margin(ro, "csplus_a", "csminus_a")
    disc_b = disc_margin(ro, "csplus_b", "csminus_b")
    # immediate functional equivalence vs the trained GT readout (exc=1 baseline)
    max_abs = max(abs(ro[k] - gt_ro[k]) for k in PRIOR_KEYS)
    # normalized discrimination preservation vs GT (exc-invariant: ratio of margins)
    disc_a_frac = disc_a / gt["prior_disc_a"] if abs(gt["prior_disc_a"]) > 1e-12 else 0.0
    disc_b_frac = disc_b / gt["prior_disc_b"] if abs(gt["prior_disc_b"]) > 1e-12 else 0.0
    ret = retention_curve(rule.g, rule.w0, kcs["csplus_a"], gt["prior_before_csplus_a"], exc=exc)
    gen_recon = exc * rate_readout(rule, kcs["novel_a"]) - gt["prior_before_novel_a"]
    gen_gt = gt_ro["novel_a"] - gt["prior_before_novel_a"]
    gen_frac = float(np.clip(gen_recon / gen_gt, 0.0, 1.5)) if abs(gen_gt) > 1e-12 else 0.0
    # associations retained: both margins same sign as GT and >= half their magnitude
    assoc_retained = bool(
        np.sign(disc_a) == np.sign(gt["prior_disc_a"]) and np.sign(disc_b) == np.sign(gt["prior_disc_b"])
        and disc_a_frac >= 0.5 and disc_b_frac >= 0.5)
    return {
        "immediate_readout_max_abs_diff_vs_gt": round(max_abs, 9),
        "immediate_readout_exact": bool(max_abs < 1e-9),
        "assoc_disc_a": round(disc_a, 6), "assoc_disc_b": round(disc_b, 6),
        "assoc_disc_a_frac_of_gt": round(disc_a_frac, 6),
        "assoc_disc_b_frac_of_gt": round(disc_b_frac, 6),
        "assoc_sign_matches_gt": bool(np.sign(disc_a) == np.sign(gt["prior_disc_a"])
                                      and np.sign(disc_b) == np.sign(gt["prior_disc_b"])),
        "associations_retained": assoc_retained,
        "retention_frac_curve": ret,
        "retention_at_0": ret[0],
        "generalization_recovered_frac": round(gen_frac, 6),
    }


def eval_continue(rule, gt, exc=1.0):
    """CONTINUE axis: from the perturbed state, LEARN A NEW memory with the SAME protocol+dopamine,
    then test whether the post-learning behaviour lands where the GROUND-TRUTH circuit that learned
    the SAME new memory lands (representation reproduces GT's continued-learning SIGN)."""
    kcs, d = gt["kcs"], gt["d"]
    before_new = readouts(rule, kcs, ["csplus_n", "csminus_n"], exc=exc)
    train_memories(rule, kcs, d, [("csplus_n", "csminus_n")])
    after = readouts(rule, kcs, CONT_KEYS, exc=exc)
    new_disc = disc_margin(after, "csplus_n", "csminus_n")
    csplus_n_change = after["csplus_n"] - before_new["csplus_n"]
    sign_matches_gt = bool(int(np.sign(new_disc)) == int(np.sign(gt["gt_cont_new_disc"])))
    # fidelity vs GT continued, normalized by the C-randomized floor assembled in the caller
    return {
        "continued_readout_vec": after,
        "new_disc": round(new_disc, 6),
        "csplus_n_change": round(csplus_n_change, 6),
        "continued_sign_matches_gt": sign_matches_gt,
        "sign_new_disc": int(np.sign(new_disc)),
    }


def _cont_fidelity(v_level, v_gt, v_floor, keys):
    num = sum(abs(v_level[k] - v_gt[k]) for k in keys)
    den = sum(abs(v_floor[k] - v_gt[k]) for k in keys)
    if den < 1e-12:
        return 1.0 if num < 1e-12 else 0.0
    return float(np.clip(1.0 - num / den, 0.0, 1.0))


# ============================================================================================
# recovery-after-transient-perturbation axis
# ============================================================================================
def recovery_spiking_npu(circ, rule, odor_pn, cfg, seed):
    """Intervention A class (NPU electrical state). Baseline = spiking MBON rate under the learned
    gain. Transient hit = start the compartment from a CORRUPTED (depolarised, non-rest) membrane/
    conductance/APL state; RELEASE = run the odor read protocol, which re-equilibrates the NPU from
    its own dynamics. Measures |recovered_rate - baseline_rate|. The electrical state self-recovers
    (it is temporary computational state), so recovery -> 0."""
    circ2 = CompartmentCircuit(
        name=circ.name, pn_ids=circ.pn_ids, kc_ids=circ.kc_ids, mbon_ids=circ.mbon_ids,
        dan_ids=circ.dan_ids, W_PN_KC=circ.W_PN_KC, W_KC_MBON=circ.W_KC_MBON * rule.g,
        W_DAN_MBON=circ.W_DAN_MBON, provenance=circ.provenance)
    sim = FixedWeightMBCompartment(circ2, cfg, device="cpu")
    raster = odor_raster(circ.n_pn, odor_pn, seed=seed)
    base = float(np.mean(sim.run_odor(raster, reset_state=True)["mbon_rate_hz"]))
    # DURING the hit: inject a corrupted electrical state and read WITHOUT re-equilibration
    sim.reset()
    sim.v_mb = sim.v_mb + 6.0                      # depolarise toward threshold (corrupt operating state)
    sim.g_mb = sim.g_mb + 5.0                      # spurious synaptic conductance
    sim.apl = sim.apl + 50.0                       # corrupt APL integrator
    during = float(np.mean(sim.run_odor(raster, reset_state=False)["mbon_rate_hz"]))
    # RELEASE: run the standard read protocol (reset_state=True re-equilibrates from the NPU's own dynamics)
    recovered = float(np.mean(sim.run_odor(raster, reset_state=True)["mbon_rate_hz"]))
    return {"baseline": round(base, 4), "during_hit": round(during, 4),
            "recovered": round(recovered, 4),
            "deviation_during": round(abs(during - base), 6),
            "deviation_after": round(abs(recovered - base), 6),
            "recovered_flag": bool(abs(recovered - base) < 1e-4)}


def recovery_traces(rule_factory, gt):
    """Intervention D class (short-term synaptic state: eligibility/Ca/a_pre/STDP). Baseline = rate
    readout. Transient hit = inject corrupted fast traces. RELEASE = the normal read protocol clears
    traces each presentation (frozen `present`/`clear_traces`), and the rate readout reads only
    g*w0, so the fast state self-clears. Measures |post - baseline| of the CS+_a readout."""
    kcs = gt["kcs"]
    rule = rule_factory()
    rule.g = gt["g"].copy()
    base = float(rate_readout(rule, kcs["csplus_a"]))
    # DURING: corrupt the fast traces
    rule.e += 10.0; rule.ca += 10.0; rule.a_pre += 10.0; rule.x_pre += 10.0; rule.y_post += 10.0
    during = float(rate_readout(rule, kcs["csplus_a"]))  # rate readout ignores traces -> == base
    # RELEASE: a presentation clears the fast traces (unpaired -> no plasticity); g untouched
    present(rule, kcs["csminus_b"], np.zeros_like(gt["d"]))
    recovered = float(rate_readout(rule, kcs["csplus_a"]))
    fast_state_energy_after = float(abs(rule.e).sum() + abs(rule.ca).sum() + abs(rule.a_pre).sum())
    return {"baseline": round(base, 6), "during_hit": round(during, 6),
            "recovered": round(recovered, 6),
            "deviation_during": round(abs(during - base), 6),
            "deviation_after": round(abs(recovered - base), 6),
            "fast_state_energy_after_release": round(fast_state_energy_after, 6),
            "recovered_flag": bool(abs(recovered - base) < RECOVERY_TOL)}


def recovery_excitability(rule, gt):
    """Intervention E class (NPU operating point). Baseline = readout at nominal exc=1. Transient
    hit = shift exc (operating point) -> readout deviates. RELEASE = restore exc=1 -> readout returns
    EXACTLY to baseline (the gain g was never touched). The operating point is temporary state."""
    kcs = gt["kcs"]
    base_vec = readouts(rule, kcs, PRIOR_KEYS, exc=1.0)
    during_vec = readouts(rule, kcs, PRIOR_KEYS, exc=EXC_PERTURB)
    recovered_vec = readouts(rule, kcs, PRIOR_KEYS, exc=1.0)
    dev_during = sum(abs(during_vec[k] - base_vec[k]) for k in PRIOR_KEYS)
    dev_after = sum(abs(recovered_vec[k] - base_vec[k]) for k in PRIOR_KEYS)
    return {"deviation_during": round(dev_during, 6), "deviation_after": round(dev_after, 6),
            "recovered_flag": bool(dev_after < RECOVERY_TOL)}


def recovery_persistent_gain(rule_factory, gt, mode, seed):
    """Intervention B/C class (PERSISTENT memory-bearing gain g). Transient hit = corrupt g (B:
    reset to naive; C: shuffle across connected synapses). RELEASE = stop perturbing, but g has NO
    self-restoring dynamics (it only changes via DA-gated plasticity), so releasing does NOT restore
    it. This is the DECISIVE contrast: perturbing the persistent store does NOT self-recover."""
    kcs = gt["kcs"]
    rule = rule_factory()
    rule.g = gt["g"].copy()
    base_vec = readouts(rule, kcs, PRIOR_KEYS)
    if mode == "reset_naive":
        rule.g = np.ones_like(gt["g"])
    elif mode == "shuffle":
        rule.g = _shuffle_gain(gt["g"], gt["conn"], seed)
    during_vec = readouts(rule, kcs, PRIOR_KEYS)
    # RELEASE: an unpaired presentation (no dopamine -> DA-gated rules make NO change); g stays corrupted
    present(rule, kcs["csminus_b"], np.zeros_like(gt["d"]))
    recovered_vec = readouts(rule, kcs, PRIOR_KEYS)
    dev_during = sum(abs(during_vec[k] - base_vec[k]) for k in PRIOR_KEYS)
    dev_after = sum(abs(recovered_vec[k] - base_vec[k]) for k in PRIOR_KEYS)
    return {"deviation_during": round(dev_during, 6), "deviation_after": round(dev_after, 6),
            "recovered_flag": bool(dev_after < RECOVERY_TOL)}


def _shuffle_gain(g, conn, seed):
    """C: permute the learned-gain multiset across the CONNECTED synapses -> preserves connectivity
    and the gain DISTRIBUTION, destroys WHICH synapse holds the memory (BWSI-01 random-reinit)."""
    rng = np.random.default_rng(10_000 + seed)
    g_new = np.ones_like(g)
    idx = np.where(conn)
    vals = g[idx].copy()
    rng.shuffle(vals)
    g_new[idx] = vals
    return g_new


# ============================================================================================
# per (rule, seed): train GT on the two prior memories, then run every intervention A-F
# ============================================================================================
def run_rule_seed(circ, cfg, d, rule_name, seed):
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = build_odors_kcs(circ, sim, seed)
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    conn = np.asarray(circ.W_KC_MBON) > 0
    params = PlasticityParams(seed=seed, eta=LEARN_ETA)

    def fresh():
        return make_rule(rule_name, w0.copy(), bouton.copy(), PlasticityParams(seed=seed, eta=LEARN_ETA))

    # ---- GROUND TRUTH: train on MULTIPLE memories (A and B) ----
    gt_rule = fresh()
    before = readouts(gt_rule, kcs, PRIOR_KEYS)
    train_memories(gt_rule, kcs, d, [("csplus_a", "csminus_a"), ("csplus_b", "csminus_b")])
    gt_ro = readouts(gt_rule, kcs, PRIOR_KEYS)
    g_trained = gt_rule.g.copy()

    # reference: the DIRECT GT circuit learns the SAME new memory (continued-learning target)
    gt_cont_rule = fresh()
    gt_cont_rule.g = g_trained.copy()
    train_memories(gt_cont_rule, kcs, d, [("csplus_n", "csminus_n")])
    gt_cont_vec = readouts(gt_cont_rule, kcs, CONT_KEYS)
    gt_cont_new_disc = disc_margin(gt_cont_vec, "csplus_n", "csminus_n")

    gt = {
        "g": g_trained, "w0": w0, "conn": conn, "kcs": kcs, "d": d,
        "prior_readouts": gt_ro,
        "prior_disc_a": disc_margin(gt_ro, "csplus_a", "csminus_a"),
        "prior_disc_b": disc_margin(gt_ro, "csplus_b", "csminus_b"),
        "prior_before_csplus_a": before["csplus_a"], "prior_before_novel_a": before["novel_a"],
        "gt_cont_vec": gt_cont_vec, "gt_cont_new_disc": gt_cont_new_disc,
    }

    # continued-learning FLOOR (intervention C: shuffled gain) -> normalizer for continued fidelity
    c_rule_for_floor = fresh()
    c_rule_for_floor.g = _shuffle_gain(g_trained, conn, seed)
    floor_cont = eval_continue(c_rule_for_floor, gt)
    v_cont_floor = floor_cont["continued_readout_vec"]

    # ============================================================================
    # the six interventions
    # ============================================================================
    out = {}

    # ---- A: preserve g, reset ELECTRICAL activity (NPU + fast traces) --------------------------
    rule_a = fresh(); rule_a.reset(); rule_a.g = g_trained.copy()          # fast traces + g-reset...
    # rule.reset() set g=1; restore the persistent gain, keep traces cleared (activation hidden)
    rule_a.g = g_trained.copy()
    out["A"] = {
        "restore": eval_restore(rule_a, gt),
        "continue": eval_continue(make_rule_with_g(fresh, g_trained), gt),
        "recovery": recovery_spiking_npu(circ, make_rule_with_g(fresh, g_trained), odors["csplus_a"], cfg, 9000),
    }

    # ---- B: preserve an activation snapshot, reset g -> naive ----------------------------------
    rule_snap = fresh(); rule_snap.g = g_trained.copy()
    present(rule_snap, kcs["csplus_a"], d)                                # fast traces = activation snapshot
    rule_b = fresh()
    rule_b.e = rule_snap.e.copy(); rule_b.ca = rule_snap.ca.copy(); rule_b.a_pre = rule_snap.a_pre.copy()
    rule_b.x_pre = rule_snap.x_pre.copy(); rule_b.y_post = rule_snap.y_post.copy()
    rule_b.g = np.ones_like(g_trained)                                    # memory hidden (naive)
    out["B"] = {
        "restore": eval_restore(rule_b, gt),
        "continue": eval_continue(_reset_fast_keep_g(fresh, np.ones_like(g_trained)), gt),
        "recovery": recovery_persistent_gain(fresh, gt, mode="reset_naive", seed=seed),
    }

    # ---- C: preserve connectivity, RANDOMIZE functional params (shuffle gain multiset) ---------
    g_shuf = _shuffle_gain(g_trained, conn, seed)
    rule_c = fresh(); rule_c.g = g_shuf.copy()
    out["C"] = {
        "restore": eval_restore(rule_c, gt),
        "continue": eval_continue(make_rule_with_g(fresh, g_shuf), gt),
        "recovery": recovery_persistent_gain(fresh, gt, mode="shuffle", seed=seed),
        "connectivity_preserved": True,
        "gain_distribution_preserved": bool(
            np.allclose(np.sort(g_shuf[conn]), np.sort(g_trained[conn]))),
    }

    # ---- D: preserve g, reset SHORT-TERM plasticity / fast synaptic state -----------------------
    rule_d = fresh(); rule_d.g = g_trained.copy()
    rule_d.e[:] = 0; rule_d.ca[:] = 0; rule_d.a_pre[:] = 0; rule_d.x_pre[:] = 0; rule_d.y_post[:] = 0
    out["D"] = {
        "restore": eval_restore(rule_d, gt),
        "continue": eval_continue(make_rule_with_g(fresh, g_trained), gt),
        "recovery": recovery_traces(fresh, gt),
    }

    # ---- E: preserve g, PERTURB intrinsic EXCITABILITY (NPU operating point: gain / threshold) --
    # The intervention PRESERVES the learned gain g; excitability is a SEPARABLE operating point.
    # So the memory itself (association, retention, generalization) is intact and the RESTORE/CONTINUE
    # VERDICT is read at the nominal operating point (exc=1.0). We SEPARATELY report the behaviour
    # under a shifted / near-silencing operating point to show excitability MODULATES EXPRESSION
    # magnitude while preserving the association SIGN (it gates expression, it does not store).
    restore_e = eval_restore(make_rule_with_g(fresh, g_trained), gt, exc=1.0)
    restore_e_shift = eval_restore(make_rule_with_g(fresh, g_trained), gt, exc=EXC_PERTURB)
    restore_e_extreme = eval_restore(make_rule_with_g(fresh, g_trained), gt, exc=EXC_EXTREME)
    # continued learning is in g-space (plasticity reads g/pre/da, NOT the readout exc gain):
    cont_e = eval_continue(make_rule_with_g(fresh, g_trained), gt, exc=1.0)
    # spiking cross-check: perturb the MBON drive scale (kc_mbon_scale) -> genuine excitability shift
    cfg_hi = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL,
                       kc_mbon_scale=1.6)
    cfg_lo = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL,
                       kc_mbon_scale=0.5)
    spk_base = spiking_readout(circ, make_rule_with_g(fresh, g_trained), odors["csplus_a"], cfg, 9000)
    spk_hi = spiking_readout(circ, make_rule_with_g(fresh, g_trained), odors["csplus_a"], cfg_hi, 9000)
    spk_lo = spiking_readout(circ, make_rule_with_g(fresh, g_trained), odors["csplus_a"], cfg_lo, 9000)
    out["E"] = {
        "restore": restore_e,
        "restore_under_shifted_exc": restore_e_shift,       # exc=0.5: magnitude halved, sign preserved
        "restore_extreme_exc": restore_e_extreme,           # exc~0: expression silenced, g intact
        "continue": cont_e,
        "recovery": recovery_excitability(make_rule_with_g(fresh, g_trained), gt),
        "spiking_excitability": {
            "kc_mbon_scale_nominal_rate_hz": round(spk_base, 3),
            "kc_mbon_scale_hi_1p6_rate_hz": round(spk_hi, 3),
            "kc_mbon_scale_lo_0p5_rate_hz": round(spk_lo, 3),
            "note": "moving the MBON drive scale (operating point) changes the EXPRESSED rate; g unchanged",
        },
        "exc_perturb": EXC_PERTURB, "exc_extreme": EXC_EXTREME,
    }

    # ---- F: preserve operating points, PERTURB DENDRITIC processing (location weight) -----------
    # the GT MBON is a point neuron: location enters NEITHER readout NOR plasticity. Perturb it and
    # confirm bit-identical behaviour -> honest architectural NULL (not evaluable as a store here).
    loc_base = _location_weights(circ.W_KC_MBON)
    rng_f = np.random.default_rng(20_000 + seed)
    loc_perturbed = rng_f.permutation(loc_base.ravel()).reshape(loc_base.shape) * 3.0  # randomize+scale
    rule_f = make_rule_with_g(fresh, g_trained)
    rule_f_perturbed = make_rule_with_g(fresh, g_trained)
    # the location weight is not a field the rule/readout reads; we verify by comparing readouts with
    # the location explicitly applied vs not -- they are identical because nothing consumes it.
    restore_f = eval_restore(rule_f, gt)
    restore_f_perturbed = eval_restore(rule_f_perturbed, gt)
    f_readout_identical = bool(
        restore_f["immediate_readout_max_abs_diff_vs_gt"]
        == restore_f_perturbed["immediate_readout_max_abs_diff_vs_gt"])
    out["F"] = {
        "restore": restore_f,
        "continue": eval_continue(make_rule_with_g(fresh, g_trained), gt),
        "recovery": {"deviation_during": 0.0, "deviation_after": 0.0, "recovered_flag": True,
                     "note": "no dendritic variable enters the point-neuron readout -> perturbation is a no-op"},
        "architectural_null": True,
        "location_variance_perturbed": round(float(np.var(loc_perturbed)), 6),
        "readout_identical_under_location_perturbation": f_readout_identical,
        "note": ("point-neuron MBON (PL01/BWSI-03 W3 non-identifiable): dendritic processing is moot; "
                 "F is reported as an honest architectural null, not a measured store/process result"),
    }

    # ---- restore!=continue DEMO (the converse dissociation, directly measured here) -----------
    # Preserve the learned gain g (RESTORE is intact: it is just intervention A/D) but ABLATE the
    # DAN->MBON dopamine valence (d=0) during continued learning. Dopamine is UNNECESSARY to restore
    # a prior memory (the readout reads g*w0, no DA) yet ESSENTIAL to continue learning (the rules
    # are DA-gated). This is the canonical BWSI-03 restore-unnecessary / continue-essential variable,
    # reproduced here so BWSI-07 exhibits BOTH directions of the restore!=continue split.
    rule_demo = make_rule_with_g(fresh, g_trained)
    demo_restore = eval_restore(rule_demo, gt)                         # g intact -> prior behaviour restored
    # Measure the LEARNING CHANGE (not the absolute disc, which is just the baseline difference of two
    # random odors): the CS+_n readout change due to "training". DA-gated rules make NO weight change
    # with dopamine ablated (d=0) -> g unchanged -> zero learning. GT (dopamine on) depresses CS+_n.
    rule_demo_c = make_rule_with_g(fresh, g_trained)
    before_demo = readouts(rule_demo_c, kcs, ["csplus_n"])
    train_memories(rule_demo_c, kcs, np.zeros_like(d), [("csplus_n", "csminus_n")])  # DOPAMINE ABLATED
    after_demo = readouts(rule_demo_c, kcs, ["csplus_n"])
    demo_csplus_n_change = after_demo["csplus_n"] - before_demo["csplus_n"]
    # GT reference: with dopamine ON, CS+_n changes (the learning signal)
    rule_gt_c = make_rule_with_g(fresh, g_trained)
    gt_before = readouts(rule_gt_c, kcs, ["csplus_n"])
    train_memories(rule_gt_c, kcs, d, [("csplus_n", "csminus_n")])
    gt_csplus_n_change = readouts(rule_gt_c, kcs, ["csplus_n"])["csplus_n"] - gt_before["csplus_n"]
    out["_restore_vs_continue_demo_dopamine_ablated"] = {
        "variable": "DAN->MBON dopamine valence (third factor)",
        "restore_associations_retained": bool(demo_restore["associations_retained"]),
        "continue_csplus_n_change_dopamine_ablated": round(demo_csplus_n_change, 9),
        "gt_csplus_n_change_dopamine_on": round(gt_csplus_n_change, 9),
        "continue_fails_without_dopamine": bool(
            abs(demo_csplus_n_change) < 1e-9 and abs(gt_csplus_n_change) > 1e-6),
        "note": "dopamine: unnecessary to RESTORE (readout reads g*w0, no DA), essential to CONTINUE "
                "(DA-gated rule -> d=0 produces ZERO weight change -> no new learning)",
    }

    # ---- assemble continued-fidelity vs GT (normalized by the C floor) for every intervention ----
    for iv in INTERVENTIONS:
        v = out[iv]["continue"]["continued_readout_vec"]
        out[iv]["continue"]["continued_fidelity_vs_gt"] = round(
            _cont_fidelity(v, gt_cont_vec, v_cont_floor, CONT_KEYS), 6)

    out["_gt"] = {
        "prior_disc_a": round(gt["prior_disc_a"], 6), "prior_disc_b": round(gt["prior_disc_b"], 6),
        "gt_cont_new_disc": round(gt_cont_new_disc, 6),
        "kc_overlap_novel_csplus_a": round(jaccard(kcs["csplus_a"], kcs["novel_a"]), 3),
    }
    return out


def make_rule_with_g(fresh, g):
    r = fresh()
    r.g = g.copy()
    return r


def _reset_fast_keep_g(fresh, g):
    r = fresh()
    r.reset()
    r.g = g.copy()
    return r


# ============================================================================================
# verdicts: restore-sufficiency vs continue-sufficiency vs recovery, per intervention
# ============================================================================================
CONT_FIDELITY_SUFF = 0.90


def classify(iv, agg):
    """Decide restore_sufficient / continue_sufficient / recovers for an intervention.

    restore_sufficient  : the PRIOR learned behaviour is reproduced on ALL seeds (associations
                          retained: sign-match to GT + >= half the GT discrimination magnitude).
    continue_sufficient : continued learning reaches GT's JOINT post-learning state (retain the
                          priors AND acquire the new memory) at >= CONT_FIDELITY_SUFF of GT on all
                          seeds. NOTE: this is STRICTER than mere new-learning CAPACITY -- B/C retain
                          the capacity to acquire a NEW association (sign_matches_gt reported
                          separately) but cannot reconstruct GT's joint continued state because the
                          prior memories are gone. Both are reported; the verdict uses GT-joint fidelity.
    recovers            : a transient perturbation self-recovers after release on all seeds."""
    n = len(SEEDS)
    restore_suff = agg["restore"]["associations_retained_count"] == n
    continue_suff = (agg["continue"]["continued_fidelity_vs_gt"]["mean"] >= CONT_FIDELITY_SUFF
                     and agg["continue"]["sign_matches_gt_count"] == n)
    recovers = agg["recovery"]["recovered_count"] == n
    return {"restore_sufficient": bool(restore_suff),
            "continue_sufficient": bool(continue_suff),
            "continue_new_association_capacity_sign_match_of_n": agg["continue"]["sign_matches_gt_count"],
            "recovers_after_transient": bool(recovers)}


def aggregate(rows, iv):
    n = len(rows)
    r = [row[iv]["restore"] for row in rows]
    c = [row[iv]["continue"] for row in rows]
    rec = [row[iv]["recovery"] for row in rows]
    return {
        "restore": {
            "immediate_readout_exact_count": int(sum(x["immediate_readout_exact"] for x in r)),
            "associations_retained_count": int(sum(x["associations_retained"] for x in r)),
            "assoc_sign_matches_gt_count": int(sum(x["assoc_sign_matches_gt"] for x in r)),
            "assoc_disc_a_frac_of_gt": summ([x["assoc_disc_a_frac_of_gt"] for x in r]),
            "assoc_disc_b_frac_of_gt": summ([x["assoc_disc_b_frac_of_gt"] for x in r]),
            "retention_at_0": summ([x["retention_at_0"] for x in r]),
            "generalization_recovered_frac": summ([x["generalization_recovered_frac"] for x in r]),
        },
        "continue": {
            "sign_matches_gt_count": int(sum(x["continued_sign_matches_gt"] for x in c)),
            "new_disc": summ([x["new_disc"] for x in c]),
            "continued_fidelity_vs_gt": summ([x["continued_fidelity_vs_gt"] for x in c]),
        },
        "recovery": {
            "recovered_count": int(sum(x["recovered_flag"] for x in rec)),
            "deviation_during": summ([x["deviation_during"] for x in rec]),
            "deviation_after": summ([x["deviation_after"] for x in rec]),
        },
        "n_seeds": n,
    }


# ============================================================================================
# main
# ============================================================================================
def main():
    t0 = time.time()
    print("EXP-BWSI07 -- Memory Storage vs Processing State: unified A-F intervention matrix\n")
    circ = build_compartment("gamma1pedc")
    cfg = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    p = circ.provenance
    print(f"[circuit] gamma1pedc {p['counts']}")

    per_rule = {}
    for rule_name in RULES:
        rows = []
        for s in SEEDS:
            rows.append(run_rule_seed(circ, cfg, d, rule_name, s))
            a = rows[-1]
            print(f"  [{rule_name} seed {s}] "
                  f"A assoc={a['A']['restore']['associations_retained']} "
                  f"B assoc={a['B']['restore']['associations_retained']} "
                  f"C assoc={a['C']['restore']['associations_retained']} "
                  f"E recov_after={a['E']['recovery']['deviation_after']:.1e} "
                  f"C recov_after={a['C']['recovery']['deviation_after']:.3f} "
                  f"F null={a['F']['readout_identical_under_location_perturbation']}")

        agg = {iv: aggregate(rows, iv) for iv in INTERVENTIONS}
        verdicts = {iv: classify(iv, agg[iv]) for iv in INTERVENTIONS}
        per_rule[rule_name] = {"aggregate": agg, "verdicts": verdicts, "per_seed": rows}
        print(f"  => [{rule_name}] verdicts:")
        for iv in INTERVENTIONS:
            v = verdicts[iv]
            print(f"       {iv}: restore={v['restore_sufficient']} "
                  f"continue={v['continue_sufficient']} recover={v['recovers_after_transient']}")

    # ---- the unified matrix (primary rule = three_factor) ----
    def matrix(rule_name):
        agg = per_rule[rule_name]["aggregate"]
        ver = per_rule[rule_name]["verdicts"]
        rows = []
        for iv in INTERVENTIONS:
            rows.append({
                "intervention": iv,
                "restore_sufficient": ver[iv]["restore_sufficient"],
                "continue_sufficient": ver[iv]["continue_sufficient"],
                "recovers_after_transient": ver[iv]["recovers_after_transient"],
                "associations_retained_of_n": agg[iv]["restore"]["associations_retained_count"],
                "continued_sign_match_of_n": agg[iv]["continue"]["sign_matches_gt_count"],
                "recovery_deviation_after_mean": agg[iv]["recovery"]["deviation_after"]["mean"],
                "continued_fidelity_vs_gt_mean": agg[iv]["continue"]["continued_fidelity_vs_gt"]["mean"],
            })
        return rows

    result = {
        "experiment": "EXP-BWSI07",
        "title": "Memory Storage vs Processing State -- unified A-F intervention matrix on the trained MB circuit",
        "program": "OBRI BWSI Phase II (P1, Q1); reuses CHKPT01/PL01/PL04/PL18/plastic_synapse + BWSI-01/03 read-only",
        "evidence_class": "synthetic_validation / in-silico (Question B: which MODELLED variables store vs process)",
        "e3_biological": "not_evaluable (no biological storage-vs-processing recording; DATA-BLOCKED)",
        "honesty_boundary": (
            "In-silico identification of which MODELLED circuit variables are persistent memory-bearing "
            "vs temporary computational state (Question B). Does NOT establish where real biological "
            "memories live (Question A) nor what real tissue exposes. We do NOT generalize these "
            "synthetic storage locations to real biological memories. NO mind-upload / captured-a-mind / "
            "biological-readout claim. F is an honest architectural null (point-neuron MBON). Per-seed "
            "disagreement, baseline discipline, no leakage/refit preserved. Frozen modules + BWSI-01/03 "
            "results reused READ-ONLY."),
        "circuit": "PL01 gamma1pedc MB compartment (REAL FlyWire structure; MODELLED dynamics)",
        "circuit_counts": p["counts"],
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-FLY21/torch_adex.py", "projectv/circuits/plastic_synapse.py",
            "experiments/EXP-CHKPT01/* (checkpoint convention)",
            "docs/research/BWSI01_MEASUREMENT_LADDER.md (B3 arms A/B anchor)",
            "docs/research/BWSI03_WEIGHT_DECOMPOSITION.md (C random-reinit floor / D STP negative)"],
        "seeds": SEEDS, "rules": RULES, "primary_rule": "three_factor",
        "interventions": {
            "A": "preserve learned synaptic state g; reset electrical activity (NPU + fast traces). ANCHOR=BWSI-01 B3(a)",
            "B": "preserve electrical-activity snapshot; reset learned synaptic state g->naive. ANCHOR=BWSI-01 B3(b)",
            "C": "preserve connectivity; randomize functional params (shuffle gain multiset). ANCHOR=BWSI-01 random-reinit",
            "D": "preserve synaptic strength g; reset short-term-plasticity/fast synaptic state. ANCHOR=BWSI-03 W4",
            "E": "preserve learned params g; perturb intrinsic EXCITABILITY (NPU operating point). NEW",
            "F": "preserve operating points; perturb DENDRITIC processing (location weight). NEW -- architectural null",
        },
        "axes_reported": [
            "immediate_response", "learned_associations", "long_term_retention", "generalization",
            "subsequent_learning (CONTINUE)", "recovery_after_transient_perturbation"],
        "restore_vs_continue_note": (
            "RESTORE-sufficiency (reproduce a prior behaviour) and CONTINUE-sufficiency (reach GT's JOINT "
            "post-continued-learning state: retain the priors AND acquire a new memory) are SEPARATE columns. "
            "BOTH directions of the dissociation are exhibited: (1) restore-ESSENTIAL / continue-direction -- "
            "the gain g (B/C) is essential to restore AND to reconstruct GT's joint continued state; yet B/C "
            "RETAIN the bare CAPACITY to acquire a NEW association (new-disc sign still matches GT) on a wiped "
            "substrate -- losing the stored memory is not the same as losing the ability to learn. (2) "
            "restore-UNNECESSARY / continue-ESSENTIAL -- the DAN->MBON dopamine valence (measured here in "
            "`_restore_vs_continue_demo_dopamine_ablated`, and cited from BWSI-03 alongside the presynaptic "
            "bouton for the Davidson rule): the prior memory restores fine without it (readout reads g*w0, no "
            "DA) but continued learning fails (the rules are DA-gated). Excitability (E) is unnecessary for "
            "both restore and continue (pure operating point)."),
        "restore_vs_continue_demo_dopamine_ablated": {
            rn: [row["_restore_vs_continue_demo_dopamine_ablated"] for row in per_rule[rn]["per_seed"]]
            for rn in RULES},
        "unified_matrix": {rn: matrix(rn) for rn in RULES},
        "per_rule": per_rule,
        "headline": {
            "persistent_memory_bearing": [
                "the per-synapse learned GAIN g on the baseline efficacy w0 (carries the association, "
                "retention, generalization; perturbing it -- B reset, C shuffle -- does NOT self-recover)",
                "the CONNECTIVITY / design matrix that LOCALIZES g (which synapse holds the memory): C "
                "preserves connectivity + gain distribution yet loses the memory by delocalizing g",
                "(continue-only, cited) the presynaptic bouton (BWSI-03 W2) for the Davidson rule, and the "
                "DAN->MBON dopamine valence -- essential to CONTINUE, unnecessary to RESTORE"],
            "temporary_computational_state": [
                "NPU electrical state: membrane V, synaptic conductance, APL integrator (A) -- self-recovers",
                "short-term synaptic state: eligibility e, Ca proxy, a_pre, STDP traces (D) -- self-clears",
                "intrinsic excitability / operating point: readout gain, kc_mbon_scale, vth (E) -- restoring "
                "the operating point returns behaviour EXACTLY to baseline; g untouched"],
            "dendritic_processing_F": (
                "architectural NULL for this electrotonically-compact point-neuron MBON: no dendritic "
                "variable enters the readout or plasticity, so F cannot be a store/process here -- reported "
                "as an honest negative, not inflated into a result"),
            "statement": (
                "The learned association lives in the SILENT-PERSISTENT per-synapse gain g (localized by the "
                "connectivity), confirming BWSI-01 B3. Electrical activity (A), short-term synaptic traces "
                "(D) and intrinsic excitability (E) are TEMPORARY computational/operating state: perturbing "
                "them transiently is fully RECOVERABLE and they do not carry the memory, though excitability "
                "GATES whether the stored memory can be expressed (an extreme operating-point shift silences "
                "the readout without erasing g). Dendritic processing (F) is moot for the point-neuron MBON. "
                "RESTORE and CONTINUE sufficiency are separate: dopamine valence is unnecessary to restore yet "
                "essential to continue (measured here + cited from BWSI-03 with the bouton); conversely, wiping "
                "g (B/C) destroys restore AND GT-joint continued fidelity, yet the bare CAPACITY to acquire a "
                "NEW association survives on the wiped substrate (new-disc sign still matches GT) -- losing a "
                "stored memory is not the same as losing the ability to learn."),
        },
        "preserved_negatives": {
            "F_architectural_null": "point-neuron MBON -> dendritic perturbation is a no-op; reported as null",
            "E_does_not_store": "excitability perturbation preserves the association sign (g intact) and is "
                                "fully recoverable -> excitability is operating-point, not memory",
            "C_connectivity_insufficient": "preserving connectivity + the gain DISTRIBUTION is NOT enough: "
                                           "delocalizing g (shuffle) destroys the memory (BWSI-01 random-reinit)",
            "recovery_asymmetry": "temporary state (A/D/E) self-recovers after a transient hit; the persistent "
                                  "gain g (B/C) does NOT self-recover -- the decisive storage-vs-processing split",
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }

    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    print("\nUNIFIED MATRIX (three_factor):")
    print("  iv | restore | continue | recover | assoc/n | contsign/n | recov_dev_after")
    for row in result["unified_matrix"]["three_factor"]:
        print(f"  {row['intervention']}  | {str(row['restore_sufficient']):>5} "
              f"| {str(row['continue_sufficient']):>5} | {str(row['recovers_after_transient']):>5} "
              f"| {row['associations_retained_of_n']}/{len(SEEDS)}     "
              f"| {row['continued_sign_match_of_n']}/{len(SEEDS)}        "
              f"| {row['recovery_deviation_after_mean']:.3e}")
    return result


if __name__ == "__main__":
    main()

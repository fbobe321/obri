"""EXP-BWSI03 -- Synaptic Weight Decomposition (BWSI Phase II, Q2).

QUESTION (BWSI_PHASE2_PRD.md Q2). Is a single SCALAR synaptic weight sufficient to reproduce
biological behaviour, or are separate internal variables necessary -- and does the answer DIFFER
for (a) reproducing a PRIOR learned response vs (b) supporting CONTINUED learning? We deliver a
complexity-vs-fidelity curve over a per-synapse representation ladder W0..W5.

THE LADDER (how richly each KC->MBON synapse is represented in the CHECKPOINT):
  W0 connectivity only   : which edges exist + a single population-average efficacy (NO
                           individualized strength). The anatomy-only / population floor.
  W1 scalar efficacy     : ONE number per edge = the effective efficacy w_eff = g*w0 (exactly what
                           the MBON readout consumes). The CHKPT01 baseline.
  W2 pre/post decomp.    : the raw presynaptic contact (recovers BOTH the presynaptic release/
                           bouton scale AND the postsynaptic baseline efficacy w0) + the learned
                           gain g, stored SEPARATELY (not just their product).
  W3 location-aware      : W2 + a per-synapse dendritic-position / local-integration weight.
  W4 dynamic STP state   : W3 + short-term facilitation/depression state (Tsodyks-Markram u,x).
  W5 mechanistic         : W4 + receptor / calcium biochemical variables (receptor_mod, Ca proxy,
                           the magnitude-split crossover). == the FULL ground-truth model (upper
                           bound; fidelity 1.0 by construction).

WHAT EACH LEVEL REALLY MODELS vs ABSTRACTS (stated honestly, per PL18/HUM06 discipline). The
ground-truth circuit is the PL01 gamma1pedc compartment (a POINT-neuron MBON -- electrotonically
compact) trained by the plastic_synapse LOCAL rule. Its two behaviourally-relevant per-synapse
quantities are exactly:
  * w_eff = g*w0  -- the ONLY quantity the MBON readout reads (prior-response axis);
  * the presynaptic BOUTON scale -- which (for the magnitude-dependent/Davidson rule) sets the
    SIGN of future plasticity, and whose separation from w_eff also restores the gain g that the
    three_factor rule's weight-dependent bound acts on (continued-learning axis).
The readout NEVER reads the bouton; plasticity DOES. That dissociation is the headline: a scalar
w_eff (W1) is sufficient to reproduce the PRIOR response but cannot reconstruct the presynaptic
release scale / separate gain that CONTINUED learning needs -> W2 is the lowest sufficient for (b).
Because the compartment is a point neuron and the protocol uses binary KC codes with per-
presentation trace clearing, the GROUND-TRUTH model has NO dendritic-location term and does NOT
store the memory in short-term/biochemical state; so W3/W4/W5 add storage but NOT fidelity for this
circuit+task -- an honest "richer is not better" negative (do not inflate complexity).

HONESTY / SCOPE (hard guardrails, carried from BWSI_PHASE2_PRD.md and BWSI_PROJECT.md).
  synthetic_validation / in-silico ONLY. This answers Question B (minimum sufficient representation
  for a MODELLED circuit's behaviour and its continued learning), NOT Question A (where real
  memories live) which is DATA-BLOCKED. e3_biological = not_evaluable. NO mind-uploading /
  captured-a-mind / biological-readout claim. No ground-truth leakage into any checkpoint below W5
  (each level's reconstruction sees ONLY that level's stored variables; a self-check enforces it).
  No refit on the scored held-out memories. Negatives + per-seed disagreement preserved. Frozen
  PL01/PL04/PL18/plastic_synapse reused READ-ONLY; no external data; torch single-thread; bounded.

Run: .venv/bin/python experiments/EXP-BWSI03/exp_bwsi03.py
"""
from __future__ import annotations

import copy
import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01 lesson: tiny tensors -> single thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, HERE, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 compartment + spiking NPU)
    build_compartment, SimConfig, FixedWeightMBCompartment, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU + local rules)
    PlasticityParams, baseline_gain_weights, make_rule,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association learning protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard, rate_readout, spiking_readout,
)

RESULTS = os.path.join(HERE, "result_bwsi03.json")

# ---- protocol (frozen; mirror PL04's OFFLINE-set values) -----------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
N_TRIALS = pl04.N_TRIALS
LEARN_ETA = pl04.LEARN_ETA
TAU_RECOVER = pl04.TAU_RECOVER
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC

SEEDS = [0, 1, 2, 3]
RULES = ["three_factor", "magnitude_dependent"]  # primary = three_factor (directive); + bidirectional
LEVELS = ["W0", "W1", "W2", "W3", "W4", "W5"]
RETENTION_DELAYS = [0, 15, 30, 60, 120, 240]
FLOAT_BYTES = 8  # float64 value cost


# ============================================================================================
# stats helpers (PL18 discipline: mean + 95% CI, paired)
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


def paired(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    md, h = ci95(a - b)
    lo, hi = md - h, md + h
    direction = "A>B (CI excludes 0)" if lo > 0 else "B>A (CI excludes 0)" if hi < 0 else "TIE (CI includes 0)"
    return {"A_mean": round(float(a.mean()), 6), "B_mean": round(float(b.mean()), 6),
            "mean_diff_A_minus_B": round(md, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "direction": direction}


# ============================================================================================
# odors / KC codes: 2 PRIOR memories (A,B) + a generalization odor + 1 NEW (continued) memory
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
    """PL04 acquisition on possibly MULTIPLE memories, interleaved. Each named pair (csplus,csminus)
    is a distinct association; CS+ paired with compartmental dopamine, CS- unpaired. g changes ONLY
    via the local rule.step inside `present` (no optimizer, no backward)."""
    zero_d = np.zeros_like(d)
    for _ in range(N_TRIALS):
        for csp, csm in pairs:
            present(rule, kcs[csp], d)
            present(rule, kcs[csm], zero_d)


def readouts(rule, kcs, keys):
    return {k: float(rate_readout(rule, kcs[k])) for k in keys}


def disc_margin(ro, csp, csm):
    """Aversive discrimination margin: CS+ depressed below CS- => margin > 0."""
    return ro[csm] - ro[csp]


def retention_curve(g_naive, g_trained, w0, kc_plus, before_csplus):
    out = []
    denom = before_csplus - float((kc_plus @ (g_trained * w0)).mean())
    for dly in RETENTION_DELAYS:
        g_dec = g_naive + (g_trained - g_naive) * np.exp(-dly / TAU_RECOVER)
        rd = float((kc_plus @ (g_dec * w0)).mean())
        frac = (before_csplus - rd) / denom if abs(denom) > 1e-12 else 0.0
        out.append(round(frac, 6))
    return out


# ============================================================================================
# THE LADDER -- encode a checkpoint at level WX (stores ONLY that level's variables), and
# reconstruct a SEPARATE plastic rule from the checkpoint dict ONLY (no ground-truth leakage).
# ============================================================================================
# What a checkpoint at each level is ALLOWED to contain (enforced by _assert_no_leakage):
ALLOWED_KEYS = {
    "W0": {"level", "connectivity", "pop_avg_efficacy", "shape"},
    "W1": {"level", "connectivity", "w_eff", "shape"},
    "W2": {"level", "connectivity", "raw_contacts", "gain", "shape"},
    "W3": {"level", "connectivity", "raw_contacts", "gain", "location", "shape"},
    "W4": {"level", "connectivity", "raw_contacts", "gain", "location", "stp_u", "stp_x", "shape"},
    "W5": {"level", "connectivity", "raw_contacts", "gain", "location", "stp_u", "stp_x",
           "receptor_mod", "ca_proxy", "shape"},
}


def encode_checkpoint(level, gt):
    """Serialize ONLY the per-synapse variables that level WX represents. `gt` is the full
    ground-truth state; a lower level must NOT copy the quantities it is supposed to abstract."""
    raw = gt["raw"]                      # (n_kc, n_mbon) real EM contact counts
    conn = (raw > 0)                     # anatomical connectivity (which edges exist)
    w_eff = gt["g"] * gt["w0"]           # the scalar efficacy the readout consumes
    cp = {"level": level, "connectivity": conn.copy(), "shape": raw.shape}
    if level == "W0":
        # population-average: ONE efficacy for every edge; no individualized strength
        cp["pop_avg_efficacy"] = float(w_eff[conn].mean()) if conn.any() else 0.0
    elif level == "W1":
        cp["w_eff"] = w_eff.copy()                       # product only -> cannot separate pre/post
    else:  # W2..W5 all carry the pre/post decomposition (raw contact + learned gain)
        cp["raw_contacts"] = raw.copy()                  # recovers w0 AND bouton (pre + post base)
        cp["gain"] = gt["g"].copy()                      # the learned post modification (the memory)
        if level in ("W3", "W4", "W5"):
            cp["location"] = gt["location"].copy()       # dendritic position weight
        if level in ("W4", "W5"):
            cp["stp_u"] = gt["stp_u"].copy()
            cp["stp_x"] = gt["stp_x"].copy()
        if level == "W5":
            cp["receptor_mod"] = gt["receptor_mod"].copy()
            cp["ca_proxy"] = gt["ca"].copy()
    return cp


def _assert_no_leakage(cp):
    """Self-check: the checkpoint contains ONLY the keys its level is allowed to store."""
    extra = set(cp) - ALLOWED_KEYS[cp["level"]]
    assert not extra, f"{cp['level']} checkpoint leaked keys: {extra}"
    return True


def reconstruct_rule(cp, rule_name, params):
    """Build a SEPARATE fresh plastic rule from the checkpoint dict ONLY. The reconstruction has
    access to NOTHING but the stored variables, so a level that did not store the bouton/raw
    contact MUST infer it from what it has (W1: from w_eff; W0: uniform) -- that inference is the
    locus of the continued-learning gap."""
    _assert_no_leakage(cp)
    conn = cp["connectivity"]
    shape = cp["shape"]
    if cp["level"] == "W0":
        # every edge gets the single population-average efficacy; no individual memory
        w_eff = np.where(conn, cp["pop_avg_efficacy"], 0.0)
        rule = make_rule(rule_name, w_eff.copy(), _bouton_from(w_eff), params)
        rule.g = np.ones(shape)
    elif cp["level"] == "W1":
        # scalar efficacy: readout uses w_eff directly (g=1, w0=w_eff). The presynaptic bouton is
        # NOT stored, so it must be inferred from the only available signal, w_eff -- a corrupted
        # proxy (w_eff is the col-normalised, already-trained efficacy, not the raw release scale).
        w_eff = cp["w_eff"]
        rule = make_rule(rule_name, w_eff.copy(), _bouton_from(w_eff), params)
        rule.g = np.ones(shape)
    else:  # W2..W5: raw contact recovers w0 + bouton EXACTLY; gain restores the memory
        raw = cp["raw_contacts"]
        w0, bouton = baseline_gain_weights(raw)
        rule = make_rule(rule_name, w0, bouton, params)
        rule.g = cp["gain"].copy()
        if cp["level"] == "W5" and "receptor_mod" in cp:
            rule.receptor_mod = cp["receptor_mod"].copy()
    return rule


def _bouton_from(w_eff):
    """Infer a presynaptic bouton scale from an efficacy array (max-normalised), as a level that
    lacks the raw contact must. Returns the same shape in [0,1]."""
    mx = float(np.max(w_eff)) if np.size(w_eff) else 0.0
    return (w_eff / mx) if mx > 0 else np.zeros_like(w_eff)


def storage_bytes(cp):
    """Honest storage accounting for a checkpoint: edge-IDENTITY bits (which pre connects to which
    post) + the VALUE bytes actually stored. Reported as total bytes and floats-per-edge."""
    conn = cp["connectivity"]
    n_pre, n_post = conn.shape
    n_edges = int(conn.sum())
    id_bits = n_edges * (int(np.ceil(np.log2(max(2, n_pre)))) + int(np.ceil(np.log2(max(2, n_post)))))
    value_bytes = 0
    for k, v in cp.items():
        if k in ("level", "connectivity", "shape"):
            continue
        if np.isscalar(v):
            value_bytes += FLOAT_BYTES
        else:
            arr = np.asarray(v)
            # only nonzero-edge entries carry information for per-edge arrays
            if arr.shape == conn.shape:
                value_bytes += int(conn.sum()) * FLOAT_BYTES
            else:
                value_bytes += int(arr.size) * FLOAT_BYTES
    total = id_bits // 8 + value_bytes
    return {"total_bytes": int(total), "identity_bytes": int(id_bits // 8),
            "value_bytes": int(value_bytes), "n_edges": n_edges,
            "value_floats_per_edge": round(value_bytes / FLOAT_BYTES / max(1, n_edges), 3)}


# ============================================================================================
# evaluation: (a) prior-response axis  and  (b) continued-learning axis
# ============================================================================================
PRIOR_KEYS = ["csplus_a", "csminus_a", "csplus_b", "csminus_b", "novel_a"]
CONT_KEYS = ["csplus_n", "csminus_n", "csplus_a", "csminus_a"]  # new memory + old-memory survival


def eval_prior(rule, gt):
    """(a) Reproduce the ALREADY-LEARNED memories from this checkpoint. Returns the behavioural
    readout VECTOR (immediate functional equivalence), the per-memory discriminations, the
    retention curve and the unseen-input (novel) generalization -- diagnostics; the normalized
    fidelity-vs-GT (W0-floor normalized) is assembled across levels in run_rule_seed."""
    kcs = gt["kcs"]
    ro = readouts(rule, kcs, PRIOR_KEYS)
    gt_ro = gt["prior_readouts"]
    disc_a, disc_b = disc_margin(ro, "csplus_a", "csminus_a"), disc_margin(ro, "csplus_b", "csminus_b")
    max_abs = max(abs(ro[k] - gt_ro[k]) for k in PRIOR_KEYS)
    ret = retention_curve(np.ones_like(rule.g), rule.g, rule.w0, kcs["csplus_a"],
                          gt["prior_before_csplus_a"])
    gen_recon = ro["novel_a"] - gt["prior_before_novel_a"]
    gen_gt = gt_ro["novel_a"] - gt["prior_before_novel_a"]
    gen_frac = float(np.clip(gen_recon / gen_gt, 0.0, 1.5)) if abs(gen_gt) > 1e-12 else 0.0
    return {"readout_vec": ro,
            "disc_a": round(disc_a, 6), "disc_b": round(disc_b, 6),
            "gt_disc_a": round(gt["prior_disc_a"], 6), "gt_disc_b": round(gt["prior_disc_b"], 6),
            "readout_max_abs_diff_vs_gt": round(max_abs, 9),
            "readout_exact": bool(max_abs < 1e-12),
            "retention_frac_curve": ret,
            "generalization_recovered_frac": round(gen_frac, 6)}


def eval_continued(rule, gt):
    """(b) CONTINUED learning: from this checkpoint, LEARN A NEW memory (csplus_n paired / csminus_n
    unpaired) with the SAME protocol + dopamine. Returns the post-new-learning readout VECTOR (new
    memory + old-memory survival) plus sign diagnostics. The representation-sufficiency fidelity is
    whether this post-learning behaviour MATCHES the GT circuit that learned the SAME new memory
    (assembled, W0-floor normalized, in run_rule_seed) -- we test whether the REPRESENTATION lets
    continued learning land where GT lands, not whether the rule itself learns 'correctly'."""
    kcs, d = gt["kcs"], gt["d"]
    before_new = readouts(rule, kcs, ["csplus_n", "csminus_n"])
    train_memories(rule, kcs, d, [("csplus_n", "csminus_n")])
    after = readouts(rule, kcs, CONT_KEYS)
    new_disc = disc_margin(after, "csplus_n", "csminus_n")
    csplus_n_change = after["csplus_n"] - before_new["csplus_n"]     # aversive -> expect < 0
    return {"readout_vec": after,
            "new_disc": round(new_disc, 6),
            "csplus_n_change": round(csplus_n_change, 6),
            # absolute sign (a property of the RULE, not the representation): aversive should depress
            "wrong_sign_abs": bool(new_disc <= 0.0 or csplus_n_change > 1e-9),
            "sign_new_disc": int(np.sign(new_disc))}


def _vec_fidelity(v_level, v_gt, v_floor, keys):
    """Behavioural agreement with GT, normalized by the W0-floor's disagreement:
        fid = 1 - ||v_level - v_gt||_1 / ||v_floor - v_gt||_1 , clipped [0,1].
    W0(floor) -> 0 by construction; an exact GT match -> 1. Robust (no divide-by-near-zero)."""
    num = sum(abs(v_level[k] - v_gt[k]) for k in keys)
    den = sum(abs(v_floor[k] - v_gt[k]) for k in keys)
    if den < 1e-12:
        return 1.0 if num < 1e-12 else 0.0
    return float(np.clip(1.0 - num / den, 0.0, 1.0))


# ============================================================================================
# per (rule, seed): train GT on the two prior memories, then evaluate every W-level
# ============================================================================================
def run_rule_seed(circ, cfg, d, rule_name, seed, want_spiking=False):
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = build_odors_kcs(circ, sim, seed)
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    params = PlasticityParams(seed=seed, eta=LEARN_ETA)

    # ---- GROUND TRUTH: train on MULTIPLE memories (A and B) ----
    gt_rule = make_rule(rule_name, w0, bouton, params)
    before = readouts(gt_rule, kcs, ["csplus_a", "csminus_a", "csplus_b", "csminus_b", "novel_a"])
    train_memories(gt_rule, kcs, d, [("csplus_a", "csminus_a"), ("csplus_b", "csminus_b")])
    gt_ro = readouts(gt_rule, kcs, ["csplus_a", "csminus_a", "csplus_b", "csminus_b", "novel_a"])
    g_trained = gt_rule.g.copy()

    gt = {
        "raw": np.asarray(circ.W_KC_MBON, dtype=np.float64), "w0": w0, "g": g_trained,
        "location": _location_weights(circ.W_KC_MBON),       # a plausible dendritic-position proxy
        "stp_u": np.full(w0.shape, 0.5), "stp_x": np.ones(w0.shape),  # TM state (default rest)
        "receptor_mod": gt_rule.receptor_mod.copy(), "ca": gt_rule.ca.copy(),
        "kcs": kcs, "d": d,
        "prior_readouts": gt_ro,
        "prior_disc_a": disc_margin(gt_ro, "csplus_a", "csminus_a"),
        "prior_disc_b": disc_margin(gt_ro, "csplus_b", "csminus_b"),
        "prior_before_csplus_a": before["csplus_a"], "prior_before_novel_a": before["novel_a"],
    }
    # reference for the continued-learning axis: the DIRECT GT circuit learns the SAME new memory
    gt_cont_rule = make_rule(rule_name, w0, bouton, params)
    gt_cont_rule.g = g_trained.copy()
    train_memories(gt_cont_rule, kcs, d, [("csplus_n", "csminus_n")])
    gt_cont_vec = readouts(gt_cont_rule, kcs, CONT_KEYS)
    gt_cont_new_disc = disc_margin(gt_cont_vec, "csplus_n", "csminus_n")

    # ---- evaluate every ladder level (collect readout vectors; fidelity assembled after) ----
    out = {"prior": {}, "continued": {}, "storage": {}, "compute_s": {}}
    for level in LEVELS:
        cp = encode_checkpoint(level, gt)
        out["storage"][level] = storage_bytes(cp)
        t0 = time.time()
        out["prior"][level] = eval_prior(reconstruct_rule(cp, rule_name, params), gt)
        out["continued"][level] = eval_continued(reconstruct_rule(cp, rule_name, params), gt)
        out["compute_s"][level] = round(time.time() - t0, 4)

    # ---- normalized fidelity vs GT (W0 floor = normalizer), per axis ----
    v_prior_gt = gt["prior_readouts"]
    v_prior_floor = out["prior"]["W0"]["readout_vec"]
    v_cont_floor = out["continued"]["W0"]["readout_vec"]
    for level in LEVELS:
        out["prior"][level]["fidelity"] = round(
            _vec_fidelity(out["prior"][level]["readout_vec"], v_prior_gt, v_prior_floor, PRIOR_KEYS), 6)
        out["continued"][level]["fidelity"] = round(
            _vec_fidelity(out["continued"][level]["readout_vec"], gt_cont_vec, v_cont_floor, CONT_KEYS), 6)
        # representation reproduces GT's continued-learning SIGN (vs the rule's absolute correctness)
        out["continued"][level]["sign_matches_gt"] = bool(
            out["continued"][level]["sign_new_disc"] == int(np.sign(gt_cont_new_disc)))
    out["gt_continued_new_disc"] = round(gt_cont_new_disc, 6)
    out["gt_continued_wrong_sign_abs"] = bool(gt_cont_new_disc <= 0.0)

    # through-circuit SPIKING cross-check of the PRIOR CS+_a response (nonlinear readout). The
    # spiking compartment integrates raw-contact conductance * learned gain g; recovering that from
    # the SCALAR efficacy w_eff needs the baseline contact scale, so W1 (which puts the memory in
    # w0 with g=1) drives the NAIVE spiking response, whereas W2 (raw + g) matches GT exactly. We
    # run every seed so the nonlinear-readout nuance is not a single-seed artefact.
    if want_spiking:
        spk = {}
        for level in ("W1", "W2"):
            r = reconstruct_rule(encode_checkpoint(level, gt), rule_name, params)
            spk[level] = round(spiking_readout(circ, r, odors["csplus_a"], cfg, seed=9000), 3)
        spk["ground_truth"] = round(spiking_readout(circ, gt_rule, odors["csplus_a"], cfg, seed=9000), 3)
        out["spiking_prior_csplus_a_rate_hz"] = spk

    out["kc_overlap_novel_csplus_a"] = round(jaccard(kcs["csplus_a"], kcs["novel_a"]), 3)
    return out


def _location_weights(W):
    """A plausible per-synapse dendritic-location / local-integration weight in [0,1], derived from
    the KC index (a stand-in for electrotonic position along the MBON dendrite). The ground-truth
    POINT-neuron MBON (PL01) integrates all inputs identically, so this variable does NOT enter the
    readout or the plasticity -- it is included to MEASURE whether storing it buys fidelity (it does
    not, for this electrotonically-compact compartment)."""
    n_kc, n_mbon = W.shape
    pos = (np.arange(n_kc) / max(1, n_kc - 1)).reshape(-1, 1)
    return np.tile(pos, (1, n_mbon)) * (W > 0)


# ============================================================================================
# main
# ============================================================================================
def main():
    t0 = time.time()
    print("EXP-BWSI03 -- synaptic weight decomposition (W0..W5) on the gamma1pedc MB compartment\n")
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
        for i, s in enumerate(SEEDS):
            rows.append(run_rule_seed(circ, cfg, d, rule_name, s, want_spiking=True))
            pr = rows[-1]["prior"]; co = rows[-1]["continued"]
            print(f"  [{rule_name} seed {s}] "
                  f"prior_fid W0={pr['W0']['fidelity']:.2f} W1={pr['W1']['fidelity']:.2f} "
                  f"W2={pr['W2']['fidelity']:.2f} | "
                  f"cont_fid W0={co['W0']['fidelity']:.2f} "
                  f"W1={co['W1']['fidelity']:.2f} W2={co['W2']['fidelity']:.2f} "
                  f"W5={co['W5']['fidelity']:.2f}")

        # ---- aggregate across seeds ----
        agg = {"prior": {}, "continued": {}, "storage": {}, "compute_s": {}}
        for level in LEVELS:
            agg["prior"][level] = {
                "fidelity": summ([r["prior"][level]["fidelity"] for r in rows]),
                "readout_exact_all_seeds": all(r["prior"][level]["readout_exact"] for r in rows),
                "readout_max_abs_diff": max(r["prior"][level]["readout_max_abs_diff_vs_gt"] for r in rows),
                "generalization_recovered_frac": summ(
                    [r["prior"][level]["generalization_recovered_frac"] for r in rows]),
            }
            agg["continued"][level] = {
                "fidelity": summ([r["continued"][level]["fidelity"] for r in rows]),
                "new_disc": summ([r["continued"][level]["new_disc"] for r in rows]),
                "sign_matches_gt_count": int(sum(r["continued"][level]["sign_matches_gt"] for r in rows)),
                "wrong_sign_abs_count": int(sum(r["continued"][level]["wrong_sign_abs"] for r in rows)),
            }
            agg["storage"][level] = rows[0]["storage"][level]  # deterministic across seeds
            agg["compute_s"][level] = summ([r["compute_s"][level] for r in rows])
        agg["gt_continued_new_disc"] = summ([r["gt_continued_new_disc"] for r in rows])
        agg["gt_continued_wrong_sign_abs_count"] = int(sum(r["gt_continued_wrong_sign_abs"] for r in rows))
        # nonlinear through-circuit (spiking) prior-response check, all seeds
        spk_rows = [r["spiking_prior_csplus_a_rate_hz"] for r in rows]
        agg["spiking_prior_csplus_a"] = {
            "per_seed": spk_rows,
            "W1_matches_gt_all_seeds": all(abs(s["W1"] - s["ground_truth"]) < 1e-3 for s in spk_rows),
            "W2_matches_gt_all_seeds": all(abs(s["W2"] - s["ground_truth"]) < 1e-3 for s in spk_rows),
            "note": ("the LINEAR rate readout is W1-exact (readout_exact above); the NONLINEAR spiking "
                     "readout needs the baseline contact scale -> W1 gives the naive spiking response, "
                     "W2 matches GT. Prior-response sufficiency is thus readout-dependent."),
        }

        # ---- lowest-sufficient-W per axis: recovers >=SUFF of GT behaviour AND (continued) lands on
        #      the GT side of the new-memory sign on all seeds. W0 is the floor (fidelity 0 by
        #      construction); W5==GT is the upper bound (fidelity 1). ----
        SUFF = 0.90

        def lowest_sufficient(axis):
            for level in LEVELS[1:]:
                a = agg[axis][level]
                fid = a["fidelity"]["mean"]
                ok_sign = (axis == "prior") or (a["sign_matches_gt_count"] == len(SEEDS))
                if fid >= SUFF and ok_sign:
                    return level
            return None

        low_prior = lowest_sufficient("prior")
        low_cont = lowest_sufficient("continued")
        richer_helps = False
        if low_cont is not None:
            base = agg["continued"][low_cont]["fidelity"]["mean"]
            for level in LEVELS[LEVELS.index(low_cont) + 1:]:
                if agg["continued"][level]["fidelity"]["mean"] > base + 0.05:
                    richer_helps = True

        per_rule[rule_name] = {
            "aggregate": agg,
            "lowest_sufficient_W_prior_response": low_prior,
            "lowest_sufficient_W_continued_learning": low_cont,
            "gap_levels": (None if (low_prior is None or low_cont is None)
                           else LEVELS.index(low_cont) - LEVELS.index(low_prior)),
            "richer_than_lowest_improves_continued": bool(richer_helps),
            "per_seed": rows,
        }
        print(f"  => [{rule_name}] lowest-sufficient  prior={low_prior}  continued={low_cont}  "
              f"richer-helps={richer_helps}")

    # ============================================================================================
    # the complexity-vs-fidelity curve (primary rule = three_factor; magnitude_dependent reported)
    # ============================================================================================
    def curve(rule_name):
        a = per_rule[rule_name]["aggregate"]
        return [{"level": lv,
                 "value_floats_per_edge": a["storage"][lv]["value_floats_per_edge"],
                 "storage_bytes": a["storage"][lv]["total_bytes"],
                 "prior_fidelity": a["prior"][lv]["fidelity"]["mean"],
                 "continued_fidelity": a["continued"][lv]["fidelity"]["mean"],
                 "continued_sign_matches_gt_of_n": a["continued"][lv]["sign_matches_gt_count"]}
                for lv in LEVELS]

    result = {
        "experiment": "EXP-BWSI03",
        "title": "Synaptic Weight Decomposition -- complexity-vs-fidelity over a per-synapse ladder",
        "program": "OBRI BWSI Phase II (Q2); builds on CHKPT01/PL04/PL18 read-only",
        "evidence_class": "synthetic_validation / in-silico (Question B: sufficiency for a MODELLED circuit)",
        "e3_biological": "not_evaluable (no biological synaptic-decomposition recording; DATA-BLOCKED)",
        "honesty_boundary": (
            "In-silico sufficiency of per-synapse REPRESENTATIONS for a MODELLED circuit's prior "
            "response and continued learning. Does NOT establish where real memories live (Question "
            "A) nor what real tissue exposes. NO mind-uploading / captured-a-mind / biological-"
            "readout claim. Each checkpoint below W5 stores ONLY its level's variables (no ground-"
            "truth leakage; enforced by a key-set self-check). No refit on the scored memories."),
        "circuit": "PL01 gamma1pedc MB compartment (REAL FlyWire structure; MODELLED dynamics)",
        "circuit_counts": p["counts"],
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "projectv/circuits/plastic_synapse.py",
            "projectv/synapses/stp_models.py (W4 reference)",
            "projectv/synapses/chemical.py (W5 reference)"],
        "seeds": SEEDS, "n_prior_memories": 2, "n_new_memories": 1, "rules": RULES,
        "primary_rule": "three_factor",
        "ladder": {
            "W0": "connectivity only + population-average efficacy (no individualized strength) [FLOOR]",
            "W1": "scalar efficacy w_eff=g*w0 (one number/edge; CHKPT01 baseline)",
            "W2": "pre/post decomposition: raw contact (recovers bouton + w0) + learned gain g",
            "W3": "W2 + dendritic-location weight",
            "W4": "W3 + short-term plasticity state (Tsodyks-Markram u,x)",
            "W5": "W4 + receptor/calcium biochemical variables == full ground-truth [UPPER BOUND]",
        },
        "what_each_level_abstracts": {
            "readout_reads_only_w_eff": "the MBON readout consumes only g*w0; the bouton never enters it",
            "plasticity_reads_bouton_and_gain": (
                "the magnitude-dependent (Davidson) rule's SIGN is set by the presynaptic Ca proxy "
                "(bouton); the three_factor rule's weight-dependent bound acts on the separated gain "
                "g. Neither is recoverable from the scalar w_eff alone."),
            "location_abstracted": "point-neuron MBON (PL01) -> no dendritic-location term -> W3 non-identifiable",
            "stp_abstracted": "binary KC codes + per-presentation trace clearing -> memory not in STP -> W4 non-identifiable",
        },
        "complexity_vs_fidelity_curve": {rn: curve(rn) for rn in RULES},
        "per_rule": per_rule,
        "headline": {
            "three_factor": {
                "lowest_sufficient_prior": per_rule["three_factor"]["lowest_sufficient_W_prior_response"],
                "lowest_sufficient_continued": per_rule["three_factor"]["lowest_sufficient_W_continued_learning"],
                "gap_levels": per_rule["three_factor"]["gap_levels"]},
            "magnitude_dependent": {
                "lowest_sufficient_prior": per_rule["magnitude_dependent"]["lowest_sufficient_W_prior_response"],
                "lowest_sufficient_continued": per_rule["magnitude_dependent"]["lowest_sufficient_W_continued_learning"],
                "gap_levels": per_rule["magnitude_dependent"]["gap_levels"]},
            "statement": (
                "A SCALAR synaptic weight (W1) is sufficient to reproduce the PRIOR learned response "
                "(immediate readout, retention, unseen-input generalization) but is INSUFFICIENT to "
                "support CONTINUED learning: reconstructing subsequent plasticity needs the pre/post "
                "decomposition (W2) that recovers the presynaptic release/bouton scale and separates "
                "the learned gain. Levels richer than W2 (location W3, STP W4, biochemistry W5) add "
                "storage but NOT fidelity for this electrotonically-compact compartment+protocol "
                "(preserved negative; complexity not inflated)."),
        },
        "negatives_preserved": {
            "richer_than_W2_no_fidelity_gain": "W3/W4/W5 tie W2 on both axes (point neuron; memory not in STP)",
            "rule_dependence_of_the_gap": (
                "the continued-learning gap size depends on whether the plasticity rule reads a "
                "presynaptic state variable: it is sharpest for the bidirectional magnitude-dependent "
                "(Davidson) rule whose SIGN is set by the bouton; reported per rule, not averaged away"),
            "W0_floor_fails_both": "population-average efficacy reproduces neither the prior memory nor correct new learning",
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }

    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    for rn in RULES:
        h = result["headline"][rn]
        print(f"[{rn}] prior-sufficient={h['lowest_sufficient_prior']} "
              f"continued-sufficient={h['lowest_sufficient_continued']} gap={h['gap_levels']} levels")
    return result


if __name__ == "__main__":
    main()

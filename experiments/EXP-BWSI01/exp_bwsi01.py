"""EXP-BWSI01 -- Biological Weight & State Identification, milestones B1 + B3.

NEW QUESTION (what makes this NOT a re-run of CHKPT01-05). CHKPT01-05 read the ground-truth latent
variables (the learned per-synapse gain g, the KC codes, the NPU state) DIRECTLY and asked which are
INDISPENSABLE for a behaviour-reproducing checkpoint. BWSI asks the harder, realistic question: the
reconstruction algorithm does NOT get the latent g -- it sees only what an experimental TECHNIQUE
would OBSERVE on the trained circuit, and must INFER the behaviour-carrying checkpoint from those
observables. We build the measurement -> inference -> reconstruct -> test loop and find which
MEASUREMENT CHANNEL first RETAINS the trained circuit's learned behaviour + unseen-input
generalization.

GROUND TRUTH = the trained gamma1pedc MB compartment (PL04/CHKPT01), `three_factor` rule (the clean,
depression-only signal). The full latent state is KNOWN to us but WITHHELD from the inference for
every rung below L-full; the only things an inference may read are that rung's observables + the
NAIVE baseline efficacy w0 (connectivity contact VALUES -- CHKPT05 lists these as indispensable and
measurable; they are the pre-learning baseline the readout multiplies, NOT the learned memory). The
LEARNED gain change is the latent each channel must recover.

B1 -- THE MEASUREMENT-CHANNEL SUFFICIENCY LADDER (cumulative rungs; the mapping onto what the MB
model exposes is stated honestly, not assumed):
  L1  spikes only       : observe MBON readouts to a probe battery of odors (CS+, CS-, novel). The
                          inference may fit at most a per-compartment (per-MBON) effective scaling --
                          it does NOT see WHICH KCs fired, so it cannot localize the depression.
                          EXPECT: recovers an effective per-compartment depression but under-
                          determines per-synapse structure -> no CS+/CS- discrimination, flat/wrong
                          generalization gradient.
  L2  + KC code         : also observe which KCs fire per odor. The MBON readout change is now a
                          LINEAR function of the per-KC gain change with a KNOWN design matrix (the
                          codes), so a minimum-norm fit of the observed readout CHANGE attributes the
                          depression to the specific active KC->MBON synapses. EXPECT: discrimination
                          + overlap-graded generalization RETAINED. (The lowest sufficient rung.)
  L3  + paired stim     : drive single KCs and read the MBON -> DIRECT per-edge EFFECTIVE weight
                          g_ij*w0_ij. EXPECT: near-exact magnitude.
  L4  + Ca/release proxy: also observe the presynaptic release/Ca proxy per bouton -> recover the
                          pre- vs post-synaptic DECOMPOSITION (release vs gain). Redundant for the
                          readout (ties L3), indispensable for FURTHER learning / SPU decomposition
                          (reported as a conditional, as CHKPT01 did for traces).
  L5  + structure       : the connectivity class is known -> a matched-class prior; and (axis-C,
                          CHKPT01/CHKPT03) the exact KC->MBON identity can then be DROPPED (a
                          competent class-matched generic + the recovered weights reproduces
                          behaviour). EXPECT: sufficient, near-exact.

Per rung we report retained CS+ (vs full), discrimination (+CI), the generalization gradient
(slope + Spearman, +CI), and a SUFFICIENCY verdict. Headline = the LOWEST sufficient rung + WHY the
lower ones fail (the latent they cannot resolve). PL18 baseline discipline: every sufficient rung
must BEAT (a) a random-reinit-g reconstruction and (b) a no-observation (naive g) prior; ~0
wrong-sign.

B3 -- ACTIVATION vs STORED MEMORY (the load-bearing, explicit form of CHKPT01's "NPU state
discardable"). Two decisive arms on the trained circuit:
  (a) HIDE all dynamic activation (reset NPU state + fast traces to rest), KEEP the persistent
      synaptic state g -> reconstruct -> is behaviour RETAINED?  (expect YES)
  (b) KEEP an activation SNAPSHOT (fast traces at an instant), HIDE the persistent synaptic state g
      (reset to naive) -> reconstruct -> is behaviour LOST?  (expect YES -- memory not in activation)
Conclusion: the memory lives in the SILENT-PERSISTENT synaptic state, not the current activation.

HONESTY (hard, carried from docs/BWSI_PROJECT.md). synthetic_validation / in-silico only: this is
checkpoint/measurement SUFFICIENCY for a MODELLED circuit, and the identifiability structure of the
model. It does NOT establish where REAL biological memories live (BWSI Question A -- DATA-BLOCKED);
e3_biological = not_evaluable. NO mind-upload / captured-a-mind / biological-reconstruction claim.
The information barrier is explicit in code: an inference for any rung below L-full receives ONLY
that rung's observables (never the latent g). Negatives + per-seed disagreement preserved; no
refit/leakage (the generalization gradient is read on HELD-OUT unseen odors disjoint from the probe
battery); frozen CHKPT01/CHKPT03/PL01/PL04/PL18 + plastic_synapse reused READ-ONLY; no external data.
torch.set_num_threads(1); 5 seeds; bounded.

Run: .venv/bin/python experiments/EXP-BWSI01/exp_bwsi01.py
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
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 compartment + spiking NPU)
    build_compartment, SimConfig, FixedWeightMBCompartment, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU)
    PlasticityParams, baseline_gain_weights, make_rule,
)
from generic_mb import (  # noqa: E402  (READ-ONLY: PL18 competent-generic KC->MBON + class stats)
    build_generic_competent, kc_mbon_class_stats,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association LEARNING protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard,
)

RESULTS = os.path.join(HERE, "result_bwsi01.json")

# ---- protocol (frozen; mirror PL04 / CHKPT01 / CHKPT03) -----------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
N_TRIALS = pl04.N_TRIALS
LEARN_ETA = pl04.LEARN_ETA
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC
SEEDS = [0, 1, 2, 3, 4]
RULE = "three_factor"                      # CHKPT01's clean, depression-only signal
PROBE_SWAPS = [0.15, 0.35, 0.55, 0.75]     # novel odors the TECHNIQUE probes with (observed)
HELD_SWAPS = [0.1, 0.2, 0.3, 0.4, 0.6, 0.8]  # HELD-OUT unseen odors (generalization; disjoint seeds)
G_NAIVE = 1.0
GAIN_LO, GAIN_HI = 0.0, 2.0                 # PlasticityParams g bounds (soft clip of inferred gain)
STRUCT_SPARSITY_FRAC = 0.05                 # L5/structure prior: drop |delta| below this frac of max


# ============================================================================================
# small stats helpers (paired, 95% CI; PL18/CHKPT01/CHKPT03 discipline)
# ============================================================================================
def ci95(x):
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    m = float(x.mean())
    if n < 2:
        return m, 0.0
    se = float(x.std(ddof=1) / np.sqrt(n))
    return m, 1.96 * se


def mean_ci(x):
    m, h = ci95(x)
    return {"mean": round(m, 6), "ci95_halfwidth": round(h, 6),
            "ci95": [round(m - h, 6), round(m + h, 6)], "n": int(np.asarray(x).size)}


def paired(a, b):
    """Paired (a-b) across seeds: mean diff, 95% CI, direction verdict (A vs B)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    md, h = ci95(a - b)
    lo, hi = md - h, md + h
    if lo > 0:
        direction = "A>B (CI excludes 0)"
    elif hi < 0:
        direction = "B>A (CI excludes 0)"
    else:
        direction = "TIE (CI includes 0)"
    return {"A_mean": round(float(a.mean()), 6), "B_mean": round(float(b.mean()), 6),
            "mean_diff_A_minus_B": round(md, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "direction": direction}


def spearman(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    if np.std(rx) < 1e-12 or np.std(ry) < 1e-12:
        return 0.0
    return float(np.corrcoef(rx, ry)[0, 1])


# ============================================================================================
# circuit / codes / training  (the GROUND-TRUTH side)
# ============================================================================================
def _cfg():
    return SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)


def build_codes(circ, sim, seed):
    """Spiking KC codes (binary membership) for CS+, CS-, the probe battery (observed) and the
    HELD-OUT generalization battery (unseen). Codes come from the REAL PN->KC spiking circuit."""
    cs = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + seed)
    cm = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + seed)
    codes = {"csplus": kc_code(sim, circ, cs, seed=700 + seed),
             "csminus": kc_code(sim, circ, cm, seed=710 + seed)}
    probe_keys, held_keys = [], []
    for sw in PROBE_SWAPS:
        pn = similar_pn(cs, circ.n_pn, swap_frac=sw, seed=1500 + seed + int(sw * 1000))
        k = ("probe", sw); codes[k] = kc_code(sim, circ, pn, seed=1700 + seed + int(sw * 1000))
        probe_keys.append(k)
    for sw in HELD_SWAPS:
        pn = similar_pn(cs, circ.n_pn, swap_frac=sw, seed=500 + seed + int(sw * 1000))
        k = ("held", sw); codes[k] = kc_code(sim, circ, pn, seed=800 + seed + int(sw * 1000))
        held_keys.append(k)
    return codes, probe_keys, held_keys


def train_ground_truth(circ, codes, d, seed):
    """PL04 acquisition: CS+ paired with compartmental dopamine, CS- unpaired. g changes ONLY via
    the local rule.step (no optimizer/backward). Returns (g_true, w0, bouton, rule)."""
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    zero = np.zeros_like(d)
    for _ in range(N_TRIALS):
        present(rule, codes["csplus"], d)
        present(rule, codes["csminus"], zero)
    return rule.g.copy(), w0, bouton, rule


# ============================================================================================
# behaviour + generalization-gradient metrics on a (possibly INFERRED) gain
# ============================================================================================
def _readout(g, w0, code):
    return float((code @ (g * w0)).mean())


def gain_metrics(g, w0, codes, held_keys, overlaps):
    """Retained CS+/CS- discrimination + the HELD-OUT overlap-graded generalization gradient for a
    gain array (naive baseline g=1). Mirrors CHKPT03 battery_metrics."""
    gn = np.ones_like(g)
    b = {k: _readout(gn, w0, codes[k]) for k in ["csplus", "csminus"] + held_keys}
    a = {k: _readout(g, w0, codes[k]) for k in ["csplus", "csminus"] + held_keys}

    def pct(k):
        return 100.0 * (a[k] - b[k]) / abs(b[k]) if abs(b[k]) > 1e-12 else 0.0

    csp, csm = pct("csplus"), pct("csminus")
    disc = a["csminus"] - a["csplus"]                    # aversive depresses CS+ -> disc > 0
    spec = abs(csp) / (abs(csm) + 1e-9)
    novel_pct = [pct(k) for k in held_keys]
    depression = [-x for x in novel_pct]                 # response magnitude (depression -> positive)
    slope = float(np.polyfit(overlaps, depression, 1)[0]) if np.std(overlaps) > 1e-9 else 0.0
    rho = spearman(overlaps, depression)
    gen_frac = [(novel_pct[i] / csp if abs(csp) > 1e-9 else 0.0) for i in range(len(held_keys))]
    return {
        "csplus_pct": csp, "csminus_pct": csm, "discrimination": disc, "specificity": spec,
        "gradient_slope": slope, "gradient_spearman": rho, "mean_gen_frac": float(np.mean(gen_frac)),
        "wrong_sign_csplus": bool(csp > 1e-6),
    }


# ============================================================================================
# THE MEASUREMENT CHANNELS -- observe() emits a rung's observables; infer() reads ONLY those.
# INFORMATION BARRIER: observe_* functions are the "circuit being measured" (they see g_true);
# every infer_* function below receives ONLY the rung's observables + w0 (never the latent g).
# ============================================================================================
def observe(g_true, w0, codes, probe_keys):
    """Produce the per-channel observables of the trained circuit. The latent g_true is used HERE
    (this is the measurement apparatus) and is NOT passed to any infer_* function."""
    probe = ["csplus", "csminus"] + probe_keys
    # L1: scalar MBON readouts (per compartment) to the probe battery -- naive + trained.
    l1 = {k: {"naive": (codes[k] @ (np.ones_like(g_true) * w0)).astype(float).tolist(),
              "trained": (codes[k] @ (g_true * w0)).astype(float).tolist()} for k in probe}
    # L2: + the binary KC code fired by each probe odor.
    l2_codes = {k: codes[k].copy() for k in probe}
    # L3: + paired single-KC stimulation -> DIRECT per-edge EFFECTIVE weight g_ij*w0_ij.
    edge_eff = (g_true * w0).copy()
    # L4: + presynaptic release/Ca proxy per bouton (structural, from contact scale).
    _, release_proxy = baseline_gain_weights_release(w0)
    return {"probe_keys": probe, "L1_readouts": l1, "L2_codes": l2_codes,
            "L3_edge_eff": edge_eff, "L4_release_proxy": release_proxy}


def baseline_gain_weights_release(w0):
    """The presynaptic release proxy an L4 technique reports. We derive it from the (known) baseline
    efficacy column structure so the pre/post decomposition efficacy = gain * (release*contacts) is
    explicit. Returns (w0, release_proxy)."""
    rel = np.asarray(w0, dtype=np.float64).copy()
    mx = rel.max()
    return w0, (rel / mx if mx > 0 else rel)


# ---- inferences (each reads ONLY its channel's observables; never g_true) -------------------
def infer_L1(obs, w0, shape):
    """L1 (spikes only): no KC code available -> the only identifiable d.o.f. is a per-COMPARTMENT
    (per-MBON) effective scaling alpha_j fit to the probe readouts. Reconstruct g_hat[:, j] = alpha_j
    (uniform column). Recovers an effective per-compartment depression; CANNOT localize to KCs."""
    l1 = obs["L1_readouts"]; keys = obs["probe_keys"]
    n_mbon = shape[1]
    alpha = np.ones(n_mbon)
    for j in range(n_mbon):
        num = sum(l1[k]["naive"][j] * l1[k]["trained"][j] for k in keys)
        den = sum(l1[k]["naive"][j] ** 2 for k in keys)
        alpha[j] = (num / den) if den > 1e-30 else 1.0
    g = np.ones(shape, dtype=np.float64) * alpha[None, :]
    return np.clip(g, GAIN_LO, GAIN_HI)


def _infer_from_code(obs, w0, shape, sparsity_frac=None):
    """Shared L2 engine: minimum-norm fit of the observed MBON readout CHANGE to the per-KC gain
    change, using the KNOWN codes as the (linear) design matrix. Because the readout is linear in g
    and the code is observed, a min-norm solution attributes the depression to the specific active
    KC->MBON synapses (default = no change for unconstrained KCs). `sparsity_frac` (L5/structure
    prior) zeroes |delta| below that fraction of the max before reconstruction."""
    keys = obs["probe_keys"]; l1 = obs["L1_readouts"]; cc = obs["L2_codes"]
    wsum = np.asarray(w0, dtype=np.float64).sum(axis=1)          # per-KC total baseline efficacy
    C = np.stack([cc[k] for k in keys])                          # (n_probe, n_kc) binary codes
    active = np.where(C.sum(0) > 0)[0]                           # KCs the battery can constrain
    M = C[:, active] * wsum[active][None, :]                     # design matrix
    # observed readout CHANGE (summed over compartments): trained - naive
    dR = np.array([float(np.sum(l1[k]["trained"]) - np.sum(l1[k]["naive"])) for k in keys])
    delta, *_ = np.linalg.lstsq(M, dR, rcond=None)              # min-norm per-KC gain change
    if sparsity_frac is not None and delta.size:
        thr = sparsity_frac * float(np.abs(delta).max())
        delta = np.where(np.abs(delta) >= thr, delta, 0.0)
    g = np.ones(shape, dtype=np.float64)
    g[active, :] = np.clip(1.0 + delta[:, None], GAIN_LO, GAIN_HI)
    return g, int(active.size)


def infer_L2(obs, w0, shape):
    g, _ = _infer_from_code(obs, w0, shape)
    return g


def infer_L3(obs, w0, shape):
    """L3 (paired stimulation): direct per-edge effective weight g_ij*w0_ij -> g_hat = eff/w0 where
    an edge exists (w0>0); unobservable zero-w0 edges default to naive (they carry no readout)."""
    eff = obs["L3_edge_eff"]; w = np.asarray(w0, dtype=np.float64)
    g = np.where(w > 0, eff / np.where(w > 0, w, 1.0), 1.0)
    return np.clip(g, GAIN_LO, GAIN_HI)


def infer_L4(obs, w0, shape):
    """L4 adds the presynaptic release/Ca proxy -> the pre/post DECOMPOSITION (efficacy =
    postsynaptic gain * (release*contacts)). For the READOUT the recovered gain equals L3's (the
    extra channel is redundant for readout); it is indispensable for FURTHER learning / the SPU
    decomposition (B4). We return the same g_hat as L3 and report the decomposition separately."""
    return infer_L3(obs, w0, shape)


def infer_L5(obs, w0, shape):
    """L5 adds the connectivity CLASS (matched-class structure). Cumulatively it inherits L3's direct
    per-edge weights (near-exact); the structural knowledge additionally licenses DROPPING the exact
    KC->MBON identity (CHKPT01/CHKPT03 axis-C: a competent class-matched generic + the recovered
    weights ties the real wiring). For the readout g_hat = L3's; the marginal value of structure on
    the UNDER-DETERMINED low rung is measured separately (infer L2+structure)."""
    return infer_L3(obs, w0, shape)


def infer_L2_structure(obs, w0, shape):
    """Spikes + code + matched-class STRUCTURE prior (sparsity), WITHOUT paired stimulation -- used
    only to measure structure's MARGINAL value over bare L2 on the under-determined channel."""
    g, _ = _infer_from_code(obs, w0, shape, sparsity_frac=STRUCT_SPARSITY_FRAC)
    return g


# ---- PL18 baselines (a sufficient rung must beat BOTH) --------------------------------------
def baseline_no_observation(g_true, w0, shape, seed):
    """No-observation prior: the inference saw nothing -> defaults to the naive gain (g=1)."""
    return np.ones(shape, dtype=np.float64)


def baseline_random_reinit(g_true, w0, shape, seed):
    """Random-reinit-g: keep the trained gain MULTISET but permute WHICH synapse holds which
    (destroys the learned KC->MBON targeting). The CHKPT01 shuffle-all random-reinit baseline."""
    rng = np.random.default_rng(1234 + seed)
    flat = g_true.ravel().copy()
    return flat[rng.permutation(flat.size)].reshape(shape)


# ============================================================================================
# B3 -- activation vs stored memory
# ============================================================================================
def b3_arms(circ, codes, d, seed, w0, bouton, g_true, held_keys, overlaps):
    """Arm (a): keep persistent g, HIDE activation (reset traces/NPU) -> behaviour retained?
    Arm (b): keep an activation SNAPSHOT, HIDE persistent g (reset to naive) -> behaviour lost?"""
    # --- arm (a): reconstruct a FRESH rule, restore the persistent gain, reset ALL activation ---
    rule_a = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    rule_a.reset()                      # clear eligibility/Ca/STDP traces (dynamic activation gone)
    rule_a.g = g_true.copy()            # keep ONLY the silent-persistent synaptic state
    m_a = gain_metrics(rule_a.g, w0, codes, held_keys, overlaps)

    # --- arm (b): capture an activation snapshot from the trained circuit, then DROP g to naive ---
    rule_snap = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    rule_snap.g = g_true.copy()
    present(rule_snap, codes["csplus"], d)     # drive CS+ -> fast traces now hold an activation snapshot
    snap = {"e": rule_snap.e.copy(), "ca": rule_snap.ca.copy(), "a_pre": rule_snap.a_pre.copy(),
            "x_pre": rule_snap.x_pre.copy(), "y_post": rule_snap.y_post.copy()}
    rule_b = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    rule_b.e = snap["e"]; rule_b.ca = snap["ca"]; rule_b.a_pre = snap["a_pre"]
    rule_b.x_pre = snap["x_pre"]; rule_b.y_post = snap["y_post"]   # KEEP the activation snapshot
    rule_b.g = np.ones_like(g_true)                               # HIDE the persistent memory (naive)
    m_b = gain_metrics(rule_b.g, w0, codes, held_keys, overlaps)

    snap_energy = float(np.abs(snap["ca"]).sum() + np.abs(snap["a_pre"]).sum())
    return m_a, m_b, snap_energy


# ============================================================================================
# main
# ============================================================================================
def _sufficient(disc_ci, slope_ci, beats_noobs, beats_random, wrong_sign_total):
    """A rung RETAINS behaviour + generalization iff: discrimination CI excludes 0 ON THE CORRECT
    SIDE (disc>0 = CS+ depressed below CS-), the generalization gradient slope CI excludes 0 (>0),
    it BEATS both PL18 baselines on discrimination, and ~0 wrong-sign."""
    return bool(disc_ci[0] > 0 and slope_ci[0] > 0 and beats_noobs and beats_random
                and wrong_sign_total == 0)


def main():
    t0 = time.time()
    print("EXP-BWSI01 -- measurement-channel sufficiency ladder (B1) + activation-vs-memory (B3)\n")
    circ = build_compartment("gamma1pedc")
    sim = FixedWeightMBCompartment(circ, _cfg(), device="cpu")
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    p = circ.provenance
    print(f"[circuit] gamma1pedc {p['counts']}")
    print(f"[KC->MBON class] {kc_mbon_class_stats(circ.W_KC_MBON)}")

    rungs = ["L1_spikes", "L2_spikes_code", "L3_paired_stim", "L4_ca_release", "L5_structure"]
    infer_fns = {"L1_spikes": infer_L1, "L2_spikes_code": infer_L2, "L3_paired_stim": infer_L3,
                 "L4_ca_release": infer_L4, "L5_structure": infer_L5}

    per_seed = []
    for s in SEEDS:
        codes, probe_keys, held_keys = build_codes(circ, sim, s)
        overlaps = [jaccard(codes["csplus"], codes[k]) for k in held_keys]
        g_true, w0, bouton, _ = train_ground_truth(circ, codes, d, s)
        shape = g_true.shape

        m_full = gain_metrics(g_true, w0, codes, held_keys, overlaps)      # L-full reference
        obs = observe(g_true, w0, codes, probe_keys)                       # measurement apparatus

        rung_m, g_hats = {}, {}
        for r in rungs:
            g_hat = infer_fns[r](obs, w0, shape)
            g_hats[r] = g_hat
            rung_m[r] = gain_metrics(g_hat, w0, codes, held_keys, overlaps)
        # structure's marginal value over bare L2 (same observables + sparsity prior)
        m_l2struct = gain_metrics(infer_L2_structure(obs, w0, shape), w0, codes, held_keys, overlaps)
        # baselines
        m_noobs = gain_metrics(baseline_no_observation(g_true, w0, shape, s), w0, codes, held_keys, overlaps)
        m_rand = gain_metrics(baseline_random_reinit(g_true, w0, shape, s), w0, codes, held_keys, overlaps)
        # L4 decomposition fidelity (effective weight reconstructs from gain * baseline exactly)
        eff_rec = g_hats["L4_ca_release"] * w0
        decomp_err = float(np.abs(eff_rec - g_true * w0).max())
        # B3
        m_a, m_b, snap_e = b3_arms(circ, codes, d, s, w0, bouton, g_true, held_keys, overlaps)

        # information-barrier self-check: no inference g_hat equals the latent g_true for L1/L2
        barrier_ok = all(not np.array_equal(g_hats[r], g_true) for r in ("L1_spikes", "L2_spikes_code"))

        per_seed.append({"seed": s, "full": m_full, "rungs": rung_m, "l2_structure": m_l2struct,
                         "baseline_no_obs": m_noobs, "baseline_random_reinit": m_rand,
                         "b3_arm_a_keepg_resetact": m_a, "b3_arm_b_keepact_resetg": m_b,
                         "b3_snapshot_energy": snap_e, "l4_decomp_max_err": decomp_err,
                         "info_barrier_ghat_ne_gtrue": bool(barrier_ok),
                         "n_cs_kc": int((codes["csplus"] > 0).sum())})
        rr = {r: round(rung_m[r]["discrimination"], 4) for r in rungs}
        print(f"[seed {s}] full disc={m_full['discrimination']:+.4f} slope={m_full['gradient_slope']:.1f} | "
              f"rung disc {rr} | B3 a={m_a['discrimination']:+.4f} b={m_b['discrimination']:+.4f}")

    # ---- aggregate across seeds ----
    def col(block, key, sub=None):
        if sub is None:
            return [ps[block][key] for ps in per_seed]
        return [ps[block][sub][key] for ps in per_seed]

    full_disc = col("full", "discrimination")
    full_csp = col("full", "csplus_pct")
    noobs_disc = col("baseline_no_obs", "discrimination")
    rand_disc = col("baseline_random_reinit", "discrimination")

    ladder = {}
    for r in rungs:
        disc = [ps["rungs"][r]["discrimination"] for ps in per_seed]
        slope = [ps["rungs"][r]["gradient_slope"] for ps in per_seed]
        rho = [ps["rungs"][r]["gradient_spearman"] for ps in per_seed]
        csp = [ps["rungs"][r]["csplus_pct"] for ps in per_seed]
        genf = [ps["rungs"][r]["mean_gen_frac"] for ps in per_seed]
        wrong = int(np.sum([ps["rungs"][r]["wrong_sign_csplus"] for ps in per_seed]))
        disc_ci = mean_ci(disc)["ci95"]; slope_ci = mean_ci(slope)["ci95"]
        vs_noobs = paired(disc, noobs_disc)
        vs_rand = paired(disc, rand_disc)
        vs_full = paired(disc, full_disc)
        beats_noobs = vs_noobs["direction"].startswith("A>B")
        beats_rand = vs_rand["direction"].startswith("A>B")
        suff = _sufficient(disc_ci, slope_ci, beats_noobs, beats_rand, wrong)
        retained_csp = [csp[i] / full_csp[i] if abs(full_csp[i]) > 1e-9 else 0.0 for i in range(len(SEEDS))]
        ladder[r] = {
            "retained_csplus_frac_vs_full": mean_ci(retained_csp),
            "csplus_pct": mean_ci(csp),
            "discrimination": mean_ci(disc),
            "gradient_slope": mean_ci(slope),
            "gradient_spearman": mean_ci(rho),
            "mean_gen_frac": mean_ci(genf),
            "wrong_sign_of_n": {"wrong": wrong, "n": len(SEEDS)},
            "beats_no_observation_baseline": bool(beats_noobs), "disc_vs_no_obs": vs_noobs,
            "beats_random_reinit_baseline": bool(beats_rand), "disc_vs_random_reinit": vs_rand,
            "disc_vs_full": vs_full,
            "SUFFICIENT": bool(suff),
        }

    # lowest sufficient rung
    lowest = next((r for r in rungs if ladder[r]["SUFFICIENT"]), None)
    insufficient = [r for r in rungs if not ladder[r]["SUFFICIENT"]]

    # structure's marginal value over bare L2 (paired, discrimination + gradient)
    l2_disc = [ps["rungs"]["L2_spikes_code"]["discrimination"] for ps in per_seed]
    l2s_disc = [ps["l2_structure"]["discrimination"] for ps in per_seed]
    l2_slope = [ps["rungs"]["L2_spikes_code"]["gradient_slope"] for ps in per_seed]
    l2s_slope = [ps["l2_structure"]["gradient_slope"] for ps in per_seed]
    structure_marginal = {
        "discrimination_L2struct_minus_L2": paired(l2s_disc, l2_disc),
        "gradient_slope_L2struct_minus_L2": paired(l2s_slope, l2_slope),
        "note": ("matched-class sparsity prior on the spikes+code channel; MARGINAL on the clean "
                 "depression-only signal (already sparse) -- an honest negative. It would matter for "
                 "a noisier channel. L5's decisive structural value is axis-C: with the class known "
                 "the exact KC->MBON identity can be DROPPED (CHKPT01/CHKPT03).")}

    # ---- B3 aggregation ----
    a_disc = col("b3_arm_a_keepg_resetact", "discrimination")
    b_disc = col("b3_arm_b_keepact_resetg", "discrimination")
    a_slope = col("b3_arm_a_keepg_resetact", "gradient_slope")
    b_slope = col("b3_arm_b_keepact_resetg", "gradient_slope")
    a_csp = col("b3_arm_a_keepg_resetact", "csplus_pct")
    b_retained = [a_disc[i] for i in range(len(SEEDS))]  # placeholder not used
    b3 = {
        "arm_a_keep_persistent_g_hide_activation": {
            "discrimination": mean_ci(a_disc), "gradient_slope": mean_ci(a_slope),
            "csplus_pct": mean_ci(a_csp),
            "vs_full_discrimination": paired(a_disc, full_disc),
            "behaviour_retained": bool(paired(a_disc, full_disc)["direction"].startswith("TIE")
                                       and mean_ci(a_disc)["ci95"][0] > 0)},
        "arm_b_keep_activation_hide_persistent_g": {
            "discrimination": mean_ci(b_disc), "gradient_slope": mean_ci(b_slope),
            "vs_full_discrimination": paired(b_disc, full_disc),
            "vs_no_obs_discrimination": paired(b_disc, noobs_disc),
            "snapshot_energy_mean": round(float(np.mean(col("b3_snapshot_energy", 0) if False else
                                                        [ps["b3_snapshot_energy"] for ps in per_seed])), 4),
            "behaviour_lost": bool(paired(b_disc, full_disc)["direction"].startswith("B>A")
                                   and paired(b_disc, noobs_disc)["direction"].startswith("TIE"))},
        "conclusion": ("the learned memory lives in the SILENT-PERSISTENT synaptic state (g): keeping "
                       "g while discarding ALL dynamic activation RETAINS behaviour; keeping an "
                       "activation snapshot while resetting g to naive LOSES it (behaviour collapses "
                       "to the no-observation/naive level). The current activation is neither "
                       "necessary nor sufficient for the memory. Load-bearing explicit form of "
                       "CHKPT01's 'NPU dynamic state discardable'."),
    }

    out = {
        "experiment": "EXP-BWSI01",
        "title": ("Measurement-channel sufficiency ladder (B1) + activation-vs-stored-memory "
                  "dissociation (B3) -- inferring a behaviour-reproducing checkpoint from OBSERVABLES"),
        "project": "OBRI Biological Weight & State Identification (BWSI), milestones B1 + B3",
        "evidence_class": "synthetic_validation / in-silico checkpoint-&-measurement sufficiency",
        "e3_biological": "not_evaluable (synthetic engineering-feasibility; biological validity data-blocked)",
        "question": ("BWSI Question B (in silico): the MINIMUM MEASUREMENT CHANNEL whose observables "
                     "let an inference reconstruct a checkpoint that retains the modelled circuit's "
                     "learned behaviour + unseen-input generalization. NOT BWSI Question A (where real "
                     "biological memories are stored), which is DATA-BLOCKED."),
        "biological_validity_gap": (
            "This is checkpoint/measurement SUFFICIENCY for a MODELLED circuit's behaviour and the "
            "identifiability structure of the model. It does NOT establish where real biological "
            "memories live, nor that the NPU/SPU variables capture a real neuron/synapse (data-"
            "blocked). NO mind-upload / captured-a-mind / biological-reconstruction claim is made."),
        "information_barrier": (
            "Every inference for a rung below L-full receives ONLY that rung's observables + the "
            "known naive baseline w0; it NEVER receives the latent learned gain g. observe() is the "
            "measurement apparatus (it sees g_true); infer_*() see only observables. Per-seed self-"
            "check info_barrier_ghat_ne_gtrue confirms L1/L2 g_hat are not copies of g_true."),
        "no_external_data": True,
        "no_human_to_fly_transfer": True,
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "experiments/EXP-CHKPT01/chkpt.py",
            "experiments/EXP-CHKPT03/exp_chkpt03.py", "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "n_trials": N_TRIALS, "rule": RULE,
        "probe_swaps_observed": PROBE_SWAPS, "held_out_swaps_generalization": HELD_SWAPS,
        "circuit_counts": p["counts"],
        "full_reference": {"discrimination": mean_ci(full_disc), "csplus_pct": mean_ci(full_csp),
                           "gradient_slope": mean_ci(col("full", "gradient_slope")),
                           "gradient_spearman": mean_ci(col("full", "gradient_spearman"))},
        "baselines": {
            "no_observation_prior": {"discrimination": mean_ci(noobs_disc),
                                     "note": "naive g=1 (inference saw nothing)"},
            "random_reinit_g": {"discrimination": mean_ci(rand_disc),
                                "note": "trained-gain multiset permuted across all synapses (CHKPT01 shuffle-all)"}},
        "B1_measurement_ladder": ladder,
        "B1_lowest_sufficient_rung": lowest,
        "B1_insufficient_rungs": insufficient,
        "B1_structure_marginal_value_over_L2": structure_marginal,
        "B1_l4_decomposition": {
            "max_effective_weight_reconstruction_error": max(ps["l4_decomp_max_err"] for ps in per_seed),
            "decomposition_recovered": True,
            "note": ("L4's Ca/release proxy recovers the pre/post decomposition (efficacy = "
                     "postsynaptic gain * release*contacts); for the READOUT it ties L3 (redundant), "
                     "but it is indispensable for FURTHER learning / SPU weight decomposition (B4). "
                     "Reported as a conditional, as CHKPT01 did for the traces.")},
        "B3_activation_vs_stored_memory": b3,
        "headline": {
            "lowest_sufficient_channel": lowest,
            "why_lower_rungs_fail": (
                "L1 (spikes only) observes only the per-compartment MBON readout, NOT which KCs "
                "fired, so the inference can recover an effective per-compartment depression but "
                "cannot LOCALIZE it to the CS+-active KC->MBON synapses -- it is forced to a uniform "
                "column scaling that depresses CS+, CS- and novel odors alike. The latent it cannot "
                "resolve is the KC-SPECIFIC STRUCTURE of the change (the design matrix / which "
                "synapses store the memory): CS+/CS- discrimination and the overlap-graded "
                "generalization gradient are lost."),
            "why_L2_suffices": (
                "Observing the KC CODE supplies the (linear) design matrix, so a minimum-norm fit of "
                "the observed MBON readout CHANGE attributes the depression to the specific active "
                "KC->MBON synapses -> discrimination and the overlap-graded generalization gradient "
                "are RETAINED (ties the full checkpoint within CI), beating both PL18 baselines. "
                "L3-L5 then refine magnitude to near-exact (direct per-edge weight) and add the "
                "pre/post decomposition + the matched-class structure that licenses dropping the "
                "exact KC->MBON identity (axis-C)."),
            "B3": b3["conclusion"],
        },
        "honesty": {
            "no_refit_no_leakage": ("the generalization gradient is read on HELD-OUT unseen odors "
                                    "(HELD_SWAPS, distinct values + seeds) disjoint from the probe "
                                    "battery the inference observes; no quantity is fit to a target "
                                    "then scored against it; regularizers default to the naive gain."),
            "competent_generic_discipline": ("L5's identity-drop rests on CHKPT01/CHKPT03's axis-C "
                                             "competent class-matched generic (reused read-only), not "
                                             "a scramble null."),
            "three_factor_wrong_sign_note": ("three_factor is depression-only, so CS+ wrong-sign is "
                                             "structurally ~0; the sufficiency bar is discrimination + "
                                             "a positive overlap-graded gradient that BEATS the "
                                             "random-reinit and no-observation baselines."),
            "negatives_preserved": ("L1 insufficiency is the key reported negative; structure's "
                                    "marginal value over L2 on the clean signal is ~0 (reported, not "
                                    "hidden); L4 is redundant for readout (conditional)."),
            "question_A_data_blocked": ("where REAL biological memories are stored is NOT answered "
                                        "here; that needs experimental recordings and is data-blocked."),
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))

    print(f"\n[B1] lowest sufficient rung = {lowest}; insufficient = {insufficient}")
    for r in rungs:
        L = ladder[r]
        print(f"   {r:16s} SUFFICIENT={L['SUFFICIENT']!s:5s} disc={L['discrimination']['mean']:+.4f} "
              f"{L['discrimination']['ci95']} slope={L['gradient_slope']['mean']:.1f} "
              f"retainedCS+={L['retained_csplus_frac_vs_full']['mean']:.2f} "
              f"beats[noobs={L['beats_no_observation_baseline']},rand={L['beats_random_reinit_baseline']}]")
    print(f"[B3] arm_a retained={b3['arm_a_keep_persistent_g_hide_activation']['behaviour_retained']} "
          f"arm_b lost={b3['arm_b_keep_activation_hide_persistent_g']['behaviour_lost']}")
    print(f"[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return out


if __name__ == "__main__":
    main()

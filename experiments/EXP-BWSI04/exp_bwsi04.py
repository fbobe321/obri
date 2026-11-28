"""EXP-BWSI04 -- Static Biological Checkpoint Reconstruction (BWSI Phase II, P0 FLAGSHIP).

THE QUESTION (BWSI_PHASE2_PRD.md Q5 / directive). Can measurements RESEMBLING what preserved
tissue could reveal recover the HIDDEN learned state of a simulated circuit well enough to
reconstruct its memories -- retention of multiple stored associations (incl. a RARELY-activated
one), responses to UNSEEN inputs, AND CONTINUED learning -- versus the full ground truth? We
deliver a MINIMUM-MEASUREMENT FRONTIER: the lowest measurement channel (and which specific
observables) that achieves sufficient reconstruction.

HONESTY BOUNDARY (load-bearing, read first -- carried from BWSI_PHASE2_PRD.md + BWSI05).
  synthetic_validation / in-silico ONLY. A successful synthetic reconstruction demonstrates ONLY
  the properties of its SIMULATED measurement process; it does NOT establish that real preserved
  tissue exposes the same information. Question A (where real memories live / what real tissue
  exposes) stays DATA-BLOCKED; e3_biological = not_evaluable. NO mind-upload / "read a brain's
  weights" / captured-a-memory claim. The reconstruction agent receives NO hidden parameters --
  only simulated preserved-tissue MEASUREMENTS (+ their stated noise model), enforced per channel
  by a key-set barrier (_assert_no_leakage, reused from BWSI-03's pattern).

ANCHORING IN BWSI-05 (the measurement model is NOT free invention).
  BWSI-05's preservation matrix found: structure robustly exposes CONNECTIVITY, synapse MORPHOLOGY
  (prep-dependent), molecular IDENTITY/COUNT (receptor number via SDS-FRL = the strongest
  structural proxy for the POSTsynaptic weight COMPONENT) -- but NO method demonstrates recovery of
  the FUNCTIONAL synaptic weight or RELEASE PROBABILITY from preserved tissue (release-side state is
  transient; "not demonstrated by any method"). We encode exactly that asymmetry:
    * the POSTsynaptic/geometry factor (the learned gain g) has a NOISY, fixation-biased structural
      correlate (synapse size -> receptor count -> high-res receptor), recovered progressively
      better S1->S3 but never exactly;
    * the PRESYNAPTIC/RELEASE factor p_rel (release probability) has NO static structural correlate.
      Structure exposes only release CAPACITY (contact count, active-zone size); the functional
      release probability is HARD/impossible to read from pure structure (BWSI-05 Rows C/H).
  Hence the forward map latent->observable is LOSSY + NOISY (safeguard 2): size is a noisy monotone
  function of (post-gain, contact count) times a multiplicative FIXATION distortion (BWSI-05 S02
  ECS collapse / S04 PSD-thickening bias) plus heteroscedastic noise -- the hidden weight is NEVER
  written directly into the morphology.

SAFEGUARDS (the experiment is meaningless without these; director + independent reviewer check).
  1. structure gives POST (noisy) not the functional weight, and NOT release prob -> encoded above.
  2. hidden weight NOT encoded directly into synthetic morphology -> lossy/noisy/biased forward map.
  3. NON-TRIVIAL inverse: the latent->observable map uses a DIFFERENT functional family + noise
     (softplus + multiplicative log-normal fixation) than the reconstruction's ASSUMED inverse
     (linear-in-log residual + quantile-match to a processing-library gain PRIOR). The
     reconstruction FITS (it never sees the forward params); we also report that the blind
     structural reconstruction stays STRICTLY BELOW the S5 oracle (the inverse does not trivially
     reveal the answer).
  4. ADVERSARIAL DECOY (echo BWSI-02): a morphological feature (decoy_morph) that CORRELATES with
     the learned gain but is CAUSALLY IRRELEVANT. A decoy-ONLY reconstruction is scored and must
     FAIL continued learning / the rare memory (correlation != the functional information); the
     credited reconstruction never reads it.
  5. NO ground-truth leakage: per-channel key-set barrier; the reconstruction sees ONLY a channel's
     observables + stated noise, never the latent (g / p_rel / w0_true / bouton_true).

THE MEASUREMENT LADDER (simulated preserved-tissue observables).
  S0 anatomy only          : connection existence + cell types/topology. NO per-synapse strength.
  S1 synapse morphology    : + contact count (geometry) + synapse SIZE (noisy, fixation-biased
                             proxy of post-gain). Recovers structural baseline w0; crude gain.
  S2 + molecular markers   : + receptor COUNT (SDS-FRL proxy; LESS noisy post-gain) + AZ marker
                             (structural release CAPACITY, NOT functional release prob).
  S3 enhanced structural   : + high-res receptor distribution (lowest-noise post-gain) + AZ SIZE +
                             dendrite position. Best structural post-gain; still NO release prob.
  S4 + living calibration  : + a SMALL number of paired living-tissue recordings (functional
                             efficacy + release for K synapses) that ANCHOR the structure->function
                             mapping (the unknown efficacy SCALE/fixation bias AND the AZ->release
                             calibration). Fits, does not invert. Closes most of the gap; the
                             irreducible per-synapse release component caps it below S5.
  S5 full model state      : the ground-truth UPPER BOUND (all latents). INACCESSIBLE to the
                             reconstruction; reported as the ceiling only.

RULES. Per directive, run BOTH three_factor (primary) AND magnitude_dependent (Davidson). BWSI-03
showed the pre/post split matters for the bidirectional Davidson rule (its plasticity SIGN is set
by the presynaptic release scale) -- the interesting case here: continued learning should need the
release factor that only S4 anchors.

Run: .venv/bin/python experiments/EXP-BWSI04/exp_bwsi04.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01 lesson: tiny tensors -> single thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, HERE,
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 compartment + spiking NPU)
    build_compartment, CompartmentCircuit, SimConfig, FixedWeightMBCompartment, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU + local rules)
    PlasticityParams, baseline_gain_weights, make_rule,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard, rate_readout, spiking_readout,
)
from generic_mb import build_generic_competent  # noqa: E402  (READ-ONLY: 2nd independent topology)

RESULTS = os.path.join(HERE, "result_bwsi04.json")

# ---- protocol (frozen; mirror PL04/BWSI03) ----------------------------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
LEARN_ETA = pl04.LEARN_ETA
TAU_RECOVER = pl04.TAU_RECOVER
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC

SEEDS = [0, 1, 2, 3, 4]                       # 5 seeds (directive: 4-5)
CIRCUITS = ["gamma1pedc_real", "generic_competent"]   # multiple INDEPENDENT circuits
RULES = ["three_factor", "magnitude_dependent"]       # primary + Davidson
CHANNELS = ["S0", "S1", "S2", "S3", "S4", "S5"]
N_TRIALS_MAIN = 8                            # trials for the well-trained memories A, B
N_TRIALS_RARE = 2                            # the RARELY-activated memory R (few presentations)
RETENTION_DELAYS = [0, 30, 60, 120]
SUFF = 0.90                                  # sufficiency bar (fraction of GT, floor-normalized)

# ---- forward measurement-model noise (documented; BWSI-05-motivated) --------------------------
# Multiplicative FIXATION distortion (ECS collapse / PSD-thickening bias, BWSI-05 S02/S04) +
# heteroscedastic additive noise, DECREASING along the structural ladder (size -> receptor ->
# high-res receptor are progressively less noisy proxies of the post-gain).
SIG_SIZE = 0.55       # S1 synapse-size proxy noise (high)
SIG_FIX_SIZE = 0.30   # S1 fixation multiplicative log-normal sd
SIG_REC = 0.28        # S2 receptor-count proxy noise (medium)
SIG_FIX_REC = 0.15    # S2 fixation sd
SIG_REC_HI = 0.06     # S3 high-res receptor proxy noise (low)
SIG_FIX_HI = 0.04     # S3 fixation sd
SIG_AZ = 0.22         # active-zone marker noise (S2, structural release feature; noisy)
SIG_AZ_HI = 0.08      # active-zone SIZE noise (S3/S4; less noisy)
PREL_AZ_COEF = 0.50   # how much the (independent) AZ feature drives release prob (calibratable)
PREL_RANDOM_SD = 0.05  # irreducible per-synapse release component (NOT recoverable; caps S4<S5)
PREL_BASE = 0.72      # mean release probability
PREL_LO, PREL_HI = 0.40, 1.0
DECOY_COUPLING = 1.0  # how strongly the decoy correlates with the learned gain (in-sample)
DECOY_NOISE = 0.4     # decoy noise (it is a correlated-but-non-causal shadow of g)
N_CALIB = 32          # S4 paired living-tissue recordings (a SMALL calibration set)
SIG_CALIB = 0.06      # living-recording measurement noise
GAIN_PRIOR_SPREAD = 0.19  # processing-library prior on the learned-gain sd (recon rescaling target).
                          # NOTE (F01, disclosed): this ~matches the three_factor TRUE trained-gain
                          # sd (~0.195); the F01 robustness sweep re-runs the structural channels
                          # with mismatched spreads (0.10, 0.35) to show insufficiency does NOT hinge
                          # on it. Justified as a reusable-processing-library population statistic
                          # (the PL04 odor-association regime's typical learned-gain spread), not a
                          # per-instance secret; S4 refines the SCALE per instance from calibration.
FLOAT_BYTES = 8

# ---- F02 RELEASE STRUCTURAL-LEGIBILITY SWEEP (reviewer finding): vary how much of the release
# variance any structural feature can explain, from the favourable default down to a BWSI-05-
# consistent 'release is structurally near-invisible' regime. S4's one positive result (Davidson
# continued learning) rides this coupling, so we make it CONTINGENT on it.
SWEEP_AZ_COEF = [0.50, 0.25, 0.10, 0.0]     # AZ->release coupling (0.50 = default favourable; 0.0 = none)
SWEEP_RAND_SD = [0.05, 0.15, 0.30]          # irreducible (unrecoverable) release sd
# ---- F01 gain-prior robustness: re-run structural channels with mismatched library priors ----
SWEEP_GAIN_SPREAD = [0.10, 0.19, 0.35]

# ---- a fixed processing-library PRIOR over learned gains (NOT this instance's secret memory) ---
# The reusable checkpoint schema supplies the EXPECTED population distribution of KC->MBON gains
# (mostly naive g=1; a sparse tail of depressed boutons; a few potentiated). The reconstruction
# uses this POPULATION prior (a quantile target), NOT the per-instance learned values.
def _gain_prior_quantiles(n, seed=12345):
    rng = np.random.default_rng(seed)
    comp = rng.random(n)
    g = np.ones(n)
    dep = comp < 0.33
    g[dep] = rng.uniform(0.15, 0.9, size=int(dep.sum()))     # depressed tail
    pot = comp > 0.92
    g[pot] = rng.uniform(1.05, 1.5, size=int(pot.sum()))     # small potentiated tail
    return np.sort(g)


# ==============================================================================================
# stats helpers (PL18 discipline: mean + 95% CI)
# ==============================================================================================
def ci95(x):
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    m = float(x.mean()) if n else 0.0
    if n < 2:
        return m, 0.0
    se = float(x.std(ddof=1) / np.sqrt(n))
    return m, 1.96 * se


def summ(x):
    m, h = ci95(x)
    xs = np.asarray(x, dtype=np.float64)
    return {"mean": round(m, 6), "ci95_halfwidth": round(h, 6), "n": int(xs.size),
            "ci95": [round(m - h, 6), round(m + h, 6)],
            "values": [round(float(v), 6) for v in xs]}


# ==============================================================================================
# odors / KC codes: 2 well-trained memories (A,B) + 1 RARELY-activated (R) + unseen + 1 NEW
# ==============================================================================================
PRIOR_KEYS = ["csplus_a", "csminus_a", "csplus_b", "csminus_b", "csplus_r", "csminus_r"]
RARE_KEYS = ["csplus_r", "csminus_r"]
UNSEEN_KEYS = ["novel_a", "novel_r"]
CONT_KEYS = ["csplus_n", "csminus_n", "csplus_a", "csminus_a"]


def build_odors_kcs(circ, sim, seed):
    o = {
        "csplus_a": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + seed),
        "csminus_a": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + seed),
        "csplus_b": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=300 + seed),
        "csminus_b": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=400 + seed),
        "csplus_r": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=610 + seed),   # RARE memory CS+
        "csminus_r": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=710 + seed),
        "csplus_n": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=800 + seed),   # NEW (continued) CS+
        "csminus_n": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=900 + seed),
    }
    o["novel_a"] = similar_pn(o["csplus_a"], circ.n_pn, swap_frac=0.4, seed=500 + seed)
    o["novel_r"] = similar_pn(o["csplus_r"], circ.n_pn, swap_frac=0.4, seed=550 + seed)
    kcs = {k: kc_code(sim, circ, v, seed=1500 + seed) for k, v in o.items()}
    return o, kcs


def readouts(rule, kcs, keys):
    return {k: float(rate_readout(rule, kcs[k])) for k in keys}


def train_memories(rule, kcs, d, pairs, n_trials):
    zero_d = np.zeros_like(d)
    for _ in range(n_trials):
        for csp, csm in pairs:
            present(rule, kcs[csp], d)
            present(rule, kcs[csm], zero_d)


# ==============================================================================================
# GROUND TRUTH: hidden latent = {structure n, structural baseline w0_struct, learned gain g
# (post, THE MEMORY), hidden functional release prob p_rel (no static correlate)}. Train, freeze.
# ==============================================================================================
def make_latent(W_kc_mbon, rng, az_coef=None, rand_sd=None):
    """Build the hidden per-synapse latent for one circuit instance.
    The functional release probability p_rel is driven by an INDEPENDENT active-zone feature az
    (NOT by contact count -- so capacity, measurable at S1, does NOT reveal release) plus an
    IRREDUCIBLE random part. Per BWSI-05 (Rows C/H): release prob has no static correlate; AZ size
    is a structural feature whose functional link to release is a LIVING correlation that only
    paired recordings (S4) anchor. Without that calibration, az is just 'a structural feature'.

    ``az_coef`` / ``rand_sd`` override PREL_AZ_COEF / PREL_RANDOM_SD -- used by the F02 RELEASE
    STRUCTURAL-LEGIBILITY SWEEP to vary how much of the release variance a structural feature can
    (even in principle) explain, from the favourable default down to a BWSI-05-consistent
    'release is structurally near-invisible' regime (az_coef->0, rand_sd large)."""
    az_coef = PREL_AZ_COEF if az_coef is None else az_coef
    rand_sd = PREL_RANDOM_SD if rand_sd is None else rand_sd
    raw = np.asarray(W_kc_mbon, dtype=np.float64)
    conn = raw > 0
    w0_struct, _cap = baseline_gain_weights(raw)         # col-normalised structural baseline
    n = raw                                              # contact count (structural)
    k = int(conn.sum())
    az = np.zeros_like(raw)                              # latent active-zone feature (indep of n)
    az[conn] = rng.uniform(0.0, 1.0, k)
    p_rel = np.ones_like(raw)
    p_rel[conn] = np.clip(
        PREL_BASE + az_coef * (az[conn] - 0.5) + rand_sd * rng.standard_normal(k),
        PREL_LO, PREL_HI)
    return {"raw": raw, "conn": conn, "w0_struct": w0_struct, "n": n,
            "az": az, "p_rel": p_rel}


def train_ground_truth(circ, rule_name, latent, kcs, d, seed):
    """Train the GT rule (built on the TRUE functional w0_true = w0_struct*p_rel and the TRUE
    functional bouton = capacity*p_rel) on A, B (well-trained) + R (rare). Freeze g = the memory."""
    conn = latent["conn"]
    w0_true = latent["w0_struct"] * latent["p_rel"]
    bouton_true = latent["n"] * latent["p_rel"]
    mx = bouton_true[conn].max() if conn.any() else 1.0
    bouton_true = bouton_true / (mx if mx > 0 else 1.0)
    params = PlasticityParams(seed=seed, eta=LEARN_ETA)
    rule = make_rule(rule_name, w0_true.copy(), bouton_true.copy(), params)
    train_memories(rule, kcs, d, [("csplus_a", "csminus_a"), ("csplus_b", "csminus_b")], N_TRIALS_MAIN)
    train_memories(rule, kcs, d, [("csplus_r", "csminus_r")], N_TRIALS_RARE)   # the RARE memory
    gt = {
        "g": rule.g.copy(), "w0_true": w0_true, "bouton_true": bouton_true,
        "params": params, "rule_name": rule_name,
        "w0_struct": latent["w0_struct"], "n": latent["n"], "conn": conn,
        "p_rel": latent["p_rel"], "az": latent["az"],
        "prior_readouts": readouts(rule, kcs, PRIOR_KEYS),
        "unseen_readouts": readouts(rule, kcs, UNSEEN_KEYS),
    }
    # continued-learning reference: the DIRECT GT circuit learns the SAME new memory
    gt_cont = make_rule(rule_name, w0_true.copy(), bouton_true.copy(), params)
    gt_cont.g = gt["g"].copy()
    train_memories(gt_cont, kcs, d, [("csplus_n", "csminus_n")], N_TRIALS_MAIN)
    gt["cont_readouts"] = readouts(gt_cont, kcs, CONT_KEYS)
    gt["cont_new_disc"] = gt["cont_readouts"]["csminus_n"] - gt["cont_readouts"]["csplus_n"]
    return gt


# ==============================================================================================
# FORWARD MEASUREMENT MODEL -- latent -> observables (lossy, noisy, fixation-biased). The hidden
# weight is NEVER written directly. Each channel's dict holds ONLY observables + noise descriptor.
# ==============================================================================================
# What a channel's measurement dict is ALLOWED to contain (enforced by _assert_no_leakage).
ALLOWED_OBS = {
    "S0": {"channel", "conn", "pop_avg_efficacy", "noise_model", "assumption"},
    "S1": {"channel", "conn", "pop_avg_efficacy", "contact_count", "synapse_size", "decoy_morph",
           "noise_model", "assumption"},
    "S2": {"channel", "conn", "pop_avg_efficacy", "contact_count", "synapse_size", "receptor_count",
           "az_marker", "decoy_morph", "noise_model", "assumption"},
    "S3": {"channel", "conn", "pop_avg_efficacy", "contact_count", "synapse_size", "receptor_count",
           "az_marker", "receptor_hi", "az_size", "dendrite_pos", "decoy_morph", "noise_model",
           "assumption"},
    "S4": {"channel", "conn", "pop_avg_efficacy", "contact_count", "synapse_size", "receptor_count",
           "az_marker", "receptor_hi", "az_size", "dendrite_pos", "decoy_morph", "calib_pairs",
           "noise_model", "assumption"},
    "S5": {"channel", "g_true", "w0_true", "bouton_true", "noise_model", "assumption"},
}
# the latent-only arrays that must NEVER appear verbatim in a structural channel's measurements
_LATENT_FORBIDDEN = ("g", "p_rel", "w0_true", "bouton_true")


def measure(channel, gt, latent, rng):
    """Simulate preserved-tissue observables for one channel. Independent generative mappings:
    size uses a SOFTPLUS-in-gain * log-normal FIXATION distortion + additive noise (NOT the
    reconstruction's assumed linear-in-log inverse). receptor/high-res are progressively lower
    noise. The release factor p_rel has NO direct observable -- only the AZ CAPACITY (az_*)."""
    conn = latent["conn"]
    n = latent["n"]
    g = gt["g"]
    idx = conn
    k = int(conn.sum())
    m = {"channel": channel}
    if channel == "S0":
        m["conn"] = conn.copy()
        # anatomy + ONE population-average efficacy (the BWSI-03 W0 FLOOR): a single coarse number,
        # NOT a per-synapse strength -- the normalizer for the fidelity scale.
        w_eff = gt["g"] * gt["w0_true"]
        m["pop_avg_efficacy"] = float(w_eff[conn].mean()) if conn.any() else 0.0
        m["assumption"] = ("anatomy only: connection existence + cell types/topology + ONE "
                           "population-average efficacy (no individualized strength) -- FLOOR")
        m["noise_model"] = "none (binary connectivity + one scalar)"
        return m

    if channel == "S5":   # ceiling: full latent, inaccessible to the reconstruction
        m["g_true"] = g.copy(); m["w0_true"] = gt["w0_true"].copy()
        m["bouton_true"] = gt["bouton_true"].copy()
        m["assumption"] = "full ground-truth model state (UPPER BOUND; inaccessible)"
        m["noise_model"] = "none"
        return m

    # ---- structural channels S1..S4 ----
    m["conn"] = conn.copy()
    # the ONE bulk functional scalar (a population-average efficacy from bulk physiology; NOT a
    # per-synapse weight) -- granted so the global scale is not the (trivial) limiting factor; the
    # per-synapse functional weights still require the structural/calibration channels below.
    w_eff_all = gt["g"] * gt["w0_true"]
    m["pop_avg_efficacy"] = float(w_eff_all[conn].mean()) if conn.any() else 0.0
    base = np.log1p(n)                       # contact-geometry baseline (bigger contact -> bigger)
    # S1 synapse SIZE: softplus(gain) * multiplicative log-normal fixation + additive noise (HIGH)
    softp = np.log1p(np.exp(2.0 * (g - 1.0)))                     # softplus nonlinearity (forward)
    fix = np.exp(SIG_FIX_SIZE * rng.standard_normal(g.shape))     # fixation distortion (S02/S04)
    size = np.zeros_like(g)
    size[idx] = (0.5 * base[idx] + softp[idx]) * fix[idx] + SIG_SIZE * rng.standard_normal(k)
    m["contact_count"] = (n * conn).copy()                       # geometry: contact count
    m["synapse_size"] = size
    # ADVERSARIAL DECOY: correlates with the learned gain but causally inert (BWSI-02 echo)
    decoy = np.zeros_like(g)
    decoy[idx] = DECOY_COUPLING * (g[idx] - 1.0) + DECOY_NOISE * rng.standard_normal(k)
    m["decoy_morph"] = decoy
    m["assumption"] = ("synapse morphology: contact count (geometry) + size as a NOISY, "
                       "fixation-biased monotone proxy of the POSTsynaptic gain (BWSI-05 Row B/H)")
    m["noise_model"] = {"size_sd": SIG_SIZE, "fixation_lognormal_sd": SIG_FIX_SIZE,
                        "link": "softplus(gain)*lognormal_fixation + additive (forward-only)"}
    if channel == "S1":
        return m

    # S2 receptor COUNT (SDS-FRL proxy; LESS noisy post-gain) + AZ marker (CAPACITY, not p_rel)
    rec = np.zeros_like(g)
    rec[idx] = np.maximum(0.0, (0.4 * base[idx] + 1.2 * g[idx])
                          * (1.0 + SIG_REC * rng.standard_normal(k))
                          * np.exp(SIG_FIX_REC * rng.standard_normal(k)))
    m["receptor_count"] = np.round(rec * 5.0)                    # discretised count
    az_marker = np.zeros_like(g)
    az_marker[idx] = latent["az"][idx] * (1.0 + SIG_AZ * rng.standard_normal(k))
    m["az_marker"] = az_marker                 # structural AZ feature (functional link unknown)
    m["assumption"] = (m["assumption"] + " | + molecular markers: receptor COUNT (strongest "
                       "structural POST proxy, BWSI-05 Row D) + active-zone marker = release "
                       "CAPACITY, NOT functional release probability (Row C)")
    m["noise_model"] = {"size_sd": SIG_SIZE, "receptor_sd": SIG_REC, "az_sd": SIG_AZ,
                        "release_probability": "NO static correlate (BWSI-05 Rows C/H)"}
    if channel == "S2":
        return m

    # S3 high-res receptor (lowest-noise post-gain) + AZ SIZE + dendrite position
    rec_hi = np.zeros_like(g)
    rec_hi[idx] = np.maximum(0.0, (0.3 * base[idx] + 1.3 * g[idx])
                             * (1.0 + SIG_REC_HI * rng.standard_normal(k))
                             * np.exp(SIG_FIX_HI * rng.standard_normal(k)))
    m["receptor_hi"] = rec_hi
    az_size = np.zeros_like(g)
    az_size[idx] = latent["az"][idx] * (1.0 + SIG_AZ_HI * rng.standard_normal(k))
    m["az_size"] = az_size
    pos = (np.arange(g.shape[0]) / max(1, g.shape[0] - 1)).reshape(-1, 1)
    m["dendrite_pos"] = np.tile(pos, (1, g.shape[1])) * conn     # electrotonic position (point MBON)
    m["assumption"] = (m["assumption"] + " | + enhanced structural: high-res receptor distribution "
                       "(lowest-noise POST proxy) + AZ size + dendritic organisation. STILL no "
                       "functional release probability.")
    m["noise_model"] = {"receptor_hi_sd": SIG_REC_HI, "az_sd": SIG_AZ,
                        "release_probability": "NO static correlate (BWSI-05 Rows C/H)"}
    if channel == "S3":
        return m

    # S4 + limited living-tissue calibration: a SMALL set of paired recordings anchoring the
    # structure->function mapping (efficacy scale + AZ->release calibration). Fits, not inverts.
    all_edges = np.array(np.where(conn)).T
    sel = rng.choice(len(all_edges), size=min(N_CALIB, len(all_edges)), replace=False)
    pairs = []
    w_eff_true = gt["g"] * gt["w0_true"]
    for e in sel:
        i, j = int(all_edges[e][0]), int(all_edges[e][1])
        pairs.append({
            "i": i, "j": j,
            # noisy LIVING functional measurements of THESE K synapses only
            "func_efficacy": float(w_eff_true[i, j] * (1.0 + SIG_CALIB * rng.standard_normal())),
            "func_release": float(gt["bouton_true"][i, j] * (1.0 + SIG_CALIB * rng.standard_normal())),
            "rec_hi": float(rec_hi[i, j]), "az_size": float(az_size[i, j]),
            "contact": float(n[i, j]),
        })
    m["calib_pairs"] = pairs
    m["assumption"] = (m["assumption"] + " | + limited living-tissue calibration: K paired "
                       "recordings anchor the structure->function mapping (BWSI-06 design target).")
    m["noise_model"] = {"receptor_hi_sd": SIG_REC_HI, "n_calibration_pairs": int(len(pairs)),
                        "calibration_sd": SIG_CALIB}
    return m


def _assert_no_leakage(meas):
    """Barrier (BWSI-03 pattern): a channel's measurement dict contains ONLY allowed observable
    keys, and (for structural channels) none of the latent-only arrays appear verbatim."""
    ch = meas["channel"]
    extra = set(meas) - ALLOWED_OBS[ch]
    assert not extra, f"{ch} measurement leaked keys: {extra}"
    return True


def assert_meas_has_no_latent(meas, gt):
    """Stronger check: no structural channel's observable array equals a latent array byte-for-byte."""
    if meas["channel"] in ("S0", "S5"):
        return True
    latent_arrays = {"g": gt["g"], "p_rel": gt["p_rel"], "w0_true": gt["w0_true"],
                     "bouton_true": gt["bouton_true"]}
    for key, val in meas.items():
        if not isinstance(val, np.ndarray):
            continue
        for lname, larr in latent_arrays.items():
            if val.shape == larr.shape and np.array_equal(val, larr):
                raise AssertionError(f"{meas['channel']}.{key} equals latent {lname} (leak)")
    return True


# ==============================================================================================
# RECONSTRUCTION -- fit a SEPARATE rule from a channel's measurements ONLY (never the latent).
# ==============================================================================================
def _struct_baseline(raw):
    """Structural baseline efficacy recovered from contact counts (col-normalised). Available from
    S1+ (contact geometry is measurable); structure CANNOT supply the p_rel factor."""
    return baseline_gain_weights(raw)[0]


def _recover_gain(signal, contact, conn, spread=GAIN_PRIOR_SPREAD):
    """Recover a gain field from a channel's POST signal. The reconstruction (a) removes the
    structural contact-count trend by a robust LINEAR-IN-LOG fit (a DIFFERENT inverse family than
    the softplus*lognormal forward map -- it never sees the forward params), then (b) rescales the
    residual to the processing-library prior gain SPREAD (a population statistic, not the instance's
    secret values). Low-noise signals -> residual tracks the true (g-1) -> faithful recovery; high
    noise -> residual is mostly noise -> degraded. Deterministic. The SCALE is set by the library
    PRIOR (F01: for the training regime here this prior ~matches the true gain sd, DISCLOSED, so the
    gain scale is NOT materially biased -- the structural bound is the noisy per-synapse PATTERN;
    F01's robustness sweep confirms insufficiency holds under mismatched priors too). S4 refines the
    scale per instance from calibration."""
    g = np.ones_like(signal)
    z = np.zeros_like(signal)                            # standardized residual field (for S4 calib)
    edges = np.where(conn)
    y = signal[edges].astype(np.float64)
    if y.size < 3:
        return g, z
    x = np.log1p(contact[edges].astype(np.float64))
    A = np.vstack([x, np.ones_like(x)]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)         # naive structural trend (library form)
    r = y - A @ coef                                     # residual carries the gain deviation
    s = r.std()
    if s < 1e-12:
        return g, z
    z[edges] = r / s
    g[edges] = np.clip(1.0 + z[edges] * spread, 0.0, 2.0)  # prior-set scale (biased until S4)
    return g, z


def reconstruct(channel, meas, gt_shape_hint=None, gain_spread=GAIN_PRIOR_SPREAD):
    """Build (w0_recon, g_recon, bouton_recon) from the channel's measurements ONLY.
    S0 floor; S1-S3 structural (no release prob); S4 living-calibration; S5 oracle (ceiling).
    ``gain_spread`` is the processing-library prior on the learned-gain sd (F01 robustness check
    varies it to show the structural-insufficiency conclusion does not hinge on its exact value)."""
    _assert_no_leakage(meas)
    ch = meas["channel"]
    if ch == "S5":
        return meas["w0_true"].copy(), meas["g_true"].copy(), meas["bouton_true"].copy()
    conn = meas["conn"]
    shape = conn.shape
    if ch == "S0":
        # anatomy only: one population-average efficacy for EVERY edge; no individual memory (FLOOR)
        pae = meas["pop_avg_efficacy"]
        w0 = np.where(conn, pae, 0.0)
        return w0, np.ones(shape), np.where(conn, 1.0, 0.0)

    raw = meas["contact_count"]
    w0_struct = _struct_baseline(raw)
    n_norm = np.zeros(shape)
    if conn.any():
        n_norm[conn] = raw[conn] / raw[conn].max()
    # pick the lowest-noise POST signal available at this channel for the gain estimate
    if ch == "S1":
        post_signal = meas["synapse_size"]
    elif ch == "S2":
        post_signal = meas["receptor_count"].astype(np.float64)
    else:  # S3, S4
        post_signal = meas["receptor_hi"]
    g_recon, z_resid = _recover_gain(post_signal, raw, conn, spread=gain_spread)

    if ch in ("S1", "S2", "S3"):
        # NO functional release prob recoverable from structure -> capacity-only bouton + the
        # structural baseline. The ONE bulk scalar sets the GLOBAL efficacy scale (so scale is not
        # the limiting factor), but the PER-SYNAPSE p_rel variation stays unrecovered -> bottleneck.
        w0_recon = w0_struct.copy()
        cur = float((g_recon[conn] * w0_recon[conn]).mean()) if conn.any() else 0.0
        if cur > 1e-12:
            w0_recon = w0_recon * (meas["pop_avg_efficacy"] / cur)   # global-scale anchor (bulk scalar)
        bouton_recon = n_norm.copy()
        return w0_recon, g_recon, bouton_recon

    # ch == "S4": fit the structure->function mapping from the K paired living recordings. The
    # calibration anchors (1) the AZ-feature -> functional-release map and (2) the efficacy scale,
    # recovering the PER-SYNAPSE release factor that pure structure cannot (BWSI-05 Rows C/H). The
    # IRREDUCIBLE random release component + calibration noise cap S4 below the S5 ceiling.
    az_meas = meas["az_size"]
    pairs = meas["calib_pairs"]
    az_c, fr_c, fe_c, cap_c, z_c, w_c = [], [], [], [], [], []
    for pr in pairs:
        i, j = pr["i"], pr["j"]
        az_c.append(pr["az_size"] - 0.5); fr_c.append(pr["func_release"]); fe_c.append(pr["func_efficacy"])
        cap_c.append(n_norm[i, j]); z_c.append(z_resid[i, j]); w_c.append(w0_struct[i, j])
    az_c = np.asarray(az_c); fr_c = np.asarray(fr_c); fe_c = np.asarray(fe_c)
    cap_c = np.asarray(cap_c); z_c = np.asarray(z_c); w_c = np.asarray(w_c)
    az_dev = az_meas - 0.5
    # RELEASE factor (robust, capacity-weighted => NO small-denominator blow-up): func_release ~
    # C*capacity*(1 + r*(az-0.5)). Regress func_release on [capacity, capacity*(az-0.5)]; the
    # coefficient RATIO gives the AZ->release slope, recovering the per-synapse release shape the
    # measured (well-resolved) AZ feature supports. This is the ONE thing S4 adds over S3: the
    # living-anchored structure->release calibration. The POST gain keeps its S3 structural estimate
    # (receptor pattern; the prior spread already matches the training regime).
    Xr = np.vstack([cap_c, cap_c * az_c]).T
    psi, *_ = np.linalg.lstsq(Xr, fr_c, rcond=None)
    r_slope = float(psi[1] / psi[0]) if abs(psi[0]) > 1e-9 else 0.0
    r_slope = float(np.clip(r_slope, -1.8, 1.8))
    prel_hat = np.ones(shape)
    prel_hat[conn] = np.clip(1.0 + r_slope * az_dev[conn], 0.1, 2.0)
    mean_p = prel_hat[conn].mean() if conn.any() else 1.0
    prel_hat[conn] /= (mean_p if mean_p > 1e-9 else 1.0)   # unit-mean shape; global scale via anchor
    g_cal = g_recon                                        # S3 structural POST estimate (unchanged)
    w0_recon = w0_struct * prel_hat                        # calibrated per-synapse functional baseline
    cur = float((g_cal[conn] * w0_recon[conn]).mean()) if conn.any() else 0.0
    if cur > 1e-12:
        w0_recon = w0_recon * (meas["pop_avg_efficacy"] / cur)   # global-scale anchor
    bouton_recon = np.zeros(shape)
    bouton_recon[conn] = n_norm[conn] * prel_hat[conn]
    mx = bouton_recon[conn].max() if conn.any() else 1.0
    bouton_recon[conn] /= (mx if mx > 0 else 1.0)
    return w0_recon, g_cal, bouton_recon


def build_rule(w0, g, bouton, rule_name, params):
    rule = make_rule(rule_name, w0.copy(), bouton.copy(), params)
    rule.g = g.copy()
    return rule


# ==============================================================================================
# SCORING: retention (incl rare), unseen inputs, continued learning -- floor-normalized fidelity
# ==============================================================================================
def _vec_fidelity(v_level, v_gt, v_floor, keys):
    num = sum(abs(v_level[k] - v_gt[k]) for k in keys)
    den = sum(abs(v_floor[k] - v_gt[k]) for k in keys)
    if den < 1e-12:
        return 1.0 if num < 1e-12 else 0.0
    return float(np.clip(1.0 - num / den, 0.0, 1.0))


def score_channel(channel, w0, g, bouton, gt, kcs, d, floors):
    rule_name = gt["rule_name"]
    params = gt["params"]
    rule = build_rule(w0, g, bouton, rule_name, params)
    prior = readouts(rule, kcs, PRIOR_KEYS)
    unseen = readouts(rule, kcs, UNSEEN_KEYS)
    # continued learning from this reconstruction
    cont_rule = build_rule(w0, g, bouton, rule_name, params)
    train_memories(cont_rule, kcs, d, [("csplus_n", "csminus_n")], N_TRIALS_MAIN)
    cont = readouts(cont_rule, kcs, CONT_KEYS)
    new_disc = cont["csminus_n"] - cont["csplus_n"]
    out = {
        "retention_fidelity": _vec_fidelity(prior, gt["prior_readouts"], floors["prior"], PRIOR_KEYS),
        "rare_retention_fidelity": _vec_fidelity(prior, gt["prior_readouts"], floors["prior"], RARE_KEYS),
        "unseen_fidelity": _vec_fidelity(unseen, gt["unseen_readouts"], floors["unseen"], UNSEEN_KEYS),
        "continued_fidelity": _vec_fidelity(cont, gt["cont_readouts"], floors["cont"], CONT_KEYS),
        "continued_sign_matches_gt": bool(np.sign(new_disc) == np.sign(gt["cont_new_disc"])),
        "new_disc": round(new_disc, 6),
    }
    return out


# ==============================================================================================
# one instance = (circuit, rule, seed): train GT, measure every channel, reconstruct, score.
# ==============================================================================================
def run_instance(circ, cfg, d, kcs, rule_name, seed, circuit_name):
    # deterministic per-instance seed (NO process-randomized hash())
    cidx = CIRCUITS.index(circuit_name)
    ridx = RULES.index(rule_name)
    rng = np.random.default_rng(10_000 * seed + 1000 * cidx + 100 * ridx)
    latent = make_latent(circ.W_KC_MBON, rng)
    gt = train_ground_truth(circ, rule_name, latent, kcs, d, seed)

    # floors (S0) per key-set, for normalization
    w0_0, g_0, b_0 = reconstruct("S0", measure("S0", gt, latent, rng))
    f_rule = build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    floors = {"prior": readouts(f_rule, kcs, PRIOR_KEYS),
              "unseen": readouts(f_rule, kcs, UNSEEN_KEYS)}
    f_cont = build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    train_memories(f_cont, kcs, d, [("csplus_n", "csminus_n")], N_TRIALS_MAIN)
    floors["cont"] = readouts(f_cont, kcs, CONT_KEYS)

    per_channel = {}
    diagnostics = {}
    conn0 = latent["conn"]
    g_true_edges = gt["g"][conn0]
    gain_pattern_corr = {}
    for ch in CHANNELS:
        meas = measure(ch, gt, latent, rng)
        _assert_no_leakage(meas)
        assert_meas_has_no_latent(meas, gt)
        w0, g, bouton = reconstruct(ch, meas)
        per_channel[ch] = score_channel(ch, w0, g, bouton, gt, kcs, d, floors)
        # how well is the POST memory PATTERN recovered (vs the functional-fidelity scores)?
        if ch in ("S1", "S2", "S3", "S4", "S5") and g_true_edges.std() > 1e-9 and g[conn0].std() > 1e-9:
            gain_pattern_corr[ch] = round(float(np.corrcoef(g[conn0], g_true_edges)[0, 1]), 4)
    diagnostics["gain_pattern_corr"] = gain_pattern_corr

    # ---- safeguard diagnostics ----
    # (a) DECOY: correlation of decoy with the true gain (in-sample) + a decoy-ONLY reconstruction
    meas_s2 = measure("S2", gt, latent, rng)
    conn = latent["conn"]
    dec = meas_s2["decoy_morph"][conn]
    gtrue = gt["g"][conn]
    decoy_corr = float(np.corrcoef(dec, gtrue)[0, 1]) if dec.size > 1 else 0.0
    g_decoy, _ = _recover_gain(meas_s2["decoy_morph"], meas_s2["contact_count"], conn)
    w0_struct = _struct_baseline(meas_s2["contact_count"])
    n_norm = np.zeros_like(gt["g"]); n_norm[conn] = latent["n"][conn] / latent["n"][conn].max()
    decoy_scores = score_channel("decoy_only", w0_struct, g_decoy, n_norm, gt, kcs, d, floors)
    # the real S3 reconstruction that IGNORES the decoy, for the "not credited for the decoy" check
    diagnostics["decoy"] = {
        "decoy_corr_with_true_gain": round(decoy_corr, 4),
        "decoy_only_retention_fidelity": round(decoy_scores["retention_fidelity"], 4),
        "decoy_only_rare_fidelity": round(decoy_scores["rare_retention_fidelity"], 4),
        "decoy_only_continued_fidelity": round(decoy_scores["continued_fidelity"], 4),
    }
    # (b) NON-TRIVIAL INVERSE: the blind structural best (S3) stays strictly below the S5 oracle
    diagnostics["nontrivial_inverse"] = {
        "S3_retention_fidelity": round(per_channel["S3"]["retention_fidelity"], 4),
        "S5_retention_fidelity": round(per_channel["S5"]["retention_fidelity"], 4),
        "S3_below_S5_ceiling": bool(per_channel["S3"]["retention_fidelity"]
                                    < per_channel["S5"]["retention_fidelity"] - 1e-6),
        "S3_continued_fidelity": round(per_channel["S3"]["continued_fidelity"], 4),
        "S4_continued_fidelity": round(per_channel["S4"]["continued_fidelity"], 4),
    }
    return {"per_channel": per_channel, "diagnostics": diagnostics,
            "gt_cont_new_disc": round(gt["cont_new_disc"], 6),
            "n_edges": int(conn.sum())}


# ==============================================================================================
# main
# ==============================================================================================
def _circuit_matrix(name, base_circ, seed):
    """Return a CompartmentCircuit for the named independent circuit (shares PN->KC so KC codes
    are reused; the KC->MBON structure -- hence the reconstruction problem -- differs)."""
    if name == "gamma1pedc_real":
        return base_circ
    W = build_generic_competent(np.asarray(base_circ.W_KC_MBON, dtype=np.float64), seed=7 + seed)
    return CompartmentCircuit(
        name=f"generic_{seed}", pn_ids=base_circ.pn_ids, kc_ids=base_circ.kc_ids,
        mbon_ids=base_circ.mbon_ids, dan_ids=base_circ.dan_ids,
        W_PN_KC=base_circ.W_PN_KC, W_KC_MBON=W, W_DAN_MBON=base_circ.W_DAN_MBON,
        provenance={"generic_competent_of": "gamma1pedc", "seed": seed})


def _floors_for(gt, rule_name, latent, kcs, d, rng):
    w0_0, g_0, b_0 = reconstruct("S0", measure("S0", gt, latent, rng))
    f_rule = build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    floors = {"prior": readouts(f_rule, kcs, PRIOR_KEYS),
              "unseen": readouts(f_rule, kcs, UNSEEN_KEYS)}
    f_cont = build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    train_memories(f_cont, kcs, d, [("csplus_n", "csminus_n")], N_TRIALS_MAIN)
    floors["cont"] = readouts(f_cont, kcs, CONT_KEYS)
    return floors


def release_sensitivity_sweep(base, cfg, d, kcs_by_seed):
    """F02: S4 continued-learning fidelity (Davidson) across the AZ->release coupling x irreducible-
    release grid. Identifies WHERE S4 stops reaching the 0.90 bar -- i.e. how structurally legible
    release must be ASSUMED for the one positive result to hold."""
    grid = {}
    for coef in SWEEP_AZ_COEF:
        for rsd in SWEEP_RAND_SD:
            s3c, s4c, s4sign = [], [], 0
            for cname in CIRCUITS:
                for s in SEEDS:
                    circ = _circuit_matrix(cname, base, s)
                    rng = np.random.default_rng(10_000 * s + 1000 * CIRCUITS.index(cname) + 55)
                    latent = make_latent(circ.W_KC_MBON, rng, az_coef=coef, rand_sd=rsd)
                    gt = train_ground_truth(None, "magnitude_dependent", latent, kcs_by_seed[s], d, s)
                    floors = _floors_for(gt, "magnitude_dependent", latent, kcs_by_seed[s], d, rng)
                    for ch, bucket in (("S3", s3c), ("S4", s4c)):
                        w0, g, bo = reconstruct(ch, measure(ch, gt, latent, rng))
                        sc = score_channel(ch, w0, g, bo, gt, kcs_by_seed[s], d, floors)
                        bucket.append(sc["continued_fidelity"])
                        if ch == "S4" and sc["continued_sign_matches_gt"]:
                            s4sign += 1
            s4 = summ(s4c)
            grid[f"az_coef={coef}|rand_sd={rsd}"] = {
                "S4_continued_fidelity": s4,
                "S3_continued_fidelity": summ(s3c),
                "S4_sign_match_count": s4sign, "n": len(s3c),
                "S4_reaches_0.90": bool(s4["mean"] >= SUFF and s4sign == len(s3c)),
                "release_variance_explained_by_az_frac": round(
                    (coef ** 2 / 12.0) / (coef ** 2 / 12.0 + rsd ** 2 + 1e-12), 3),
            }
    reach = [k for k, v in grid.items() if v["S4_reaches_0.90"]]
    return {"grid": grid, "cells_where_S4_reaches_0.90": reach,
            "default_cell": f"az_coef={PREL_AZ_COEF}|rand_sd={PREL_RANDOM_SD}"}


def gain_prior_robustness(base, cfg, d, kcs_by_seed):
    """F01: re-run the structural channels (S1-S3) for BOTH rules under MISMATCHED gain-prior
    spreads; the structural-insufficiency conclusion must hold regardless of the exact prior."""
    out = {}
    for rule_name in RULES:
        per_spread = {}
        # train each instance's GT once (prior spread is a RECONSTRUCTION-only choice)
        insts = []
        for cname in CIRCUITS:
            for s in SEEDS:
                circ = _circuit_matrix(cname, base, s)
                rng = np.random.default_rng(10_000 * s + 1000 * CIRCUITS.index(cname)
                                            + 100 * RULES.index(rule_name))
                latent = make_latent(circ.W_KC_MBON, rng)
                gt = train_ground_truth(None, rule_name, latent, kcs_by_seed[s], d, s)
                floors = _floors_for(gt, rule_name, latent, kcs_by_seed[s], d, rng)
                insts.append((gt, latent, s, rng, floors))
        for sp in SWEEP_GAIN_SPREAD:
            ret3, cont3 = [], []
            for gt, latent, s, rng, floors in insts:
                w0, g, bo = reconstruct("S3", measure("S3", gt, latent, rng), gain_spread=sp)
                sc = score_channel("S3", w0, g, bo, gt, kcs_by_seed[s], d, floors)
                ret3.append(sc["retention_fidelity"]); cont3.append(sc["continued_fidelity"])
            per_spread[f"gain_spread={sp}"] = {
                "S3_retention_fidelity": summ(ret3),
                "S3_continued_fidelity": summ(cont3),
                "S3_reaches_0.90_retention": bool(summ(ret3)["mean"] >= SUFF),
            }
        out[rule_name] = {
            "note_true_trained_gain_sd_approx": 0.195,
            "disclosed_default_prior_matches_true": True,
            "per_spread": per_spread,
            "insufficiency_holds_all_spreads": all(
                not v["S3_reaches_0.90_retention"] for v in per_spread.values()),
        }
    return out


def main():
    t0 = time.time()
    print("EXP-BWSI04 -- static biological checkpoint reconstruction (minimum-measurement frontier)\n")
    base = build_compartment("gamma1pedc")
    cfg = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    d = np.ones(base.n_dan) @ np.asarray(base.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    print(f"[circuit] gamma1pedc {base.provenance['counts']}")

    # KC codes depend only on PN->KC (shared) -> compute ONCE per seed, reuse across circuits.
    sim = FixedWeightMBCompartment(base, cfg, device="cpu")
    kcs_by_seed = {}
    for s in SEEDS:
        _, kcs_by_seed[s] = build_odors_kcs(base, sim, s)
    print(f"[kc codes] computed for {len(SEEDS)} seeds ({time.time()-t0:.1f}s)")

    per_rule = {}
    for rule_name in RULES:
        instances = []
        for cname in CIRCUITS:
            for s in SEEDS:
                circ = _circuit_matrix(cname, base, s)
                res = run_instance(circ, cfg, d, kcs_by_seed[s], rule_name, s, cname)
                res["circuit"] = cname; res["seed"] = s
                instances.append(res)
        # aggregate per channel across the 2 circuits x 5 seeds = 10 independent instances
        agg = {}
        for ch in CHANNELS:
            agg[ch] = {
                "retention_fidelity": summ([i["per_channel"][ch]["retention_fidelity"] for i in instances]),
                "rare_retention_fidelity": summ([i["per_channel"][ch]["rare_retention_fidelity"] for i in instances]),
                "unseen_fidelity": summ([i["per_channel"][ch]["unseen_fidelity"] for i in instances]),
                "continued_fidelity": summ([i["per_channel"][ch]["continued_fidelity"] for i in instances]),
                "continued_sign_match_count": int(sum(i["per_channel"][ch]["continued_sign_matches_gt"] for i in instances)),
                "n_instances": len(instances),
            }

        def frontier(metric, need_sign=False):
            for ch in CHANNELS[1:5]:   # S1..S4 (S0 floor, S5 ceiling excluded)
                a = agg[ch]
                ok = a[metric]["mean"] >= SUFF
                if need_sign:
                    ok = ok and a["continued_sign_match_count"] == len(instances)
                if ok:
                    return ch
            return None

        per_rule[rule_name] = {
            "aggregate": agg,
            "frontier_retention": frontier("retention_fidelity"),
            "frontier_rare_retention": frontier("rare_retention_fidelity"),
            "frontier_unseen": frontier("unseen_fidelity"),
            "frontier_continued_learning": frontier("continued_fidelity", need_sign=True),
            "decoy": {
                "corr_with_true_gain": summ([i["diagnostics"]["decoy"]["decoy_corr_with_true_gain"] for i in instances]),
                "decoy_only_retention_fidelity": summ([i["diagnostics"]["decoy"]["decoy_only_retention_fidelity"] for i in instances]),
                "decoy_only_continued_fidelity": summ([i["diagnostics"]["decoy"]["decoy_only_continued_fidelity"] for i in instances]),
            },
            "nontrivial_inverse": {
                "S3_below_S5_all_instances": int(sum(i["diagnostics"]["nontrivial_inverse"]["S3_below_S5_ceiling"] for i in instances)),
            },
            "gain_pattern_corr": {
                ch: summ([i["diagnostics"]["gain_pattern_corr"][ch] for i in instances
                          if ch in i["diagnostics"]["gain_pattern_corr"]])
                for ch in ("S1", "S2", "S3", "S4")
            },
            "per_instance": instances,
        }
        fr = per_rule[rule_name]
        print(f"  [{rule_name}] frontier: retention={fr['frontier_retention']} "
              f"rare={fr['frontier_rare_retention']} unseen={fr['frontier_unseen']} "
              f"continued={fr['frontier_continued_learning']}")
        for ch in CHANNELS:
            a = agg[ch]
            print(f"     {ch}: ret={a['retention_fidelity']['mean']:.2f} "
                  f"rare={a['rare_retention_fidelity']['mean']:.2f} "
                  f"unseen={a['unseen_fidelity']['mean']:.2f} "
                  f"cont={a['continued_fidelity']['mean']:.2f} "
                  f"sign={a['continued_sign_match_count']}/{len(instances)}")

    # ---- F02 release structural-legibility sweep + F01 gain-prior robustness (reviewer findings) ----
    print(f"\n[F02] release structural-legibility sweep ({time.time()-t0:.1f}s)...")
    release_sweep = release_sensitivity_sweep(base, cfg, d, kcs_by_seed)
    for k, v in release_sweep["grid"].items():
        print(f"   {k}: S4 cont={v['S4_continued_fidelity']['mean']:.2f} "
              f"sign={v['S4_sign_match_count']}/{v['n']} reaches0.90={v['S4_reaches_0.90']} "
              f"(az explains {v['release_variance_explained_by_az_frac']:.0%} of release var)")
    print(f"   => S4 reaches 0.90 ONLY in cells: {release_sweep['cells_where_S4_reaches_0.90']}")
    print(f"\n[F01] gain-prior robustness ({time.time()-t0:.1f}s)...")
    gain_robust = gain_prior_robustness(base, cfg, d, kcs_by_seed)
    for rn, v in gain_robust.items():
        print(f"   [{rn}] insufficiency holds all spreads: {v['insufficiency_holds_all_spreads']} "
              f"({ {sp: round(d2['S3_retention_fidelity']['mean'],2) for sp,d2 in v['per_spread'].items()} })")

    result = {
        "experiment": "EXP-BWSI04",
        "title": "Static Biological Checkpoint Reconstruction -- minimum-measurement frontier",
        "program": "OBRI BWSI Phase II (Q5, P0 FLAGSHIP); builds on BWSI-03 decomposition + BWSI-05 matrix",
        "evidence_class": "synthetic_validation / in-silico (Question B: sufficiency of a SIMULATED measurement process)",
        "e3_biological": "not_evaluable (no biological preserved-tissue weight recovery; DATA-BLOCKED)",
        "honesty_boundary": (
            "In-silico ONLY. A successful synthetic reconstruction demonstrates ONLY the properties "
            "of its SIMULATED measurement process; it does NOT establish that real preserved tissue "
            "exposes the same information. Question A stays data-blocked. NO mind-upload / read-a-"
            "brain's-weights claim. The reconstruction sees ONLY per-channel observables + stated "
            "noise, never the latent (key-set barrier). The forward map is lossy/noisy/fixation-"
            "biased and uses an independent generative family from the reconstruction's inverse."),
        "circuit": "PL01 gamma1pedc MB compartment (REAL FlyWire structure) + a generic competent-matched topology",
        "circuit_counts": base.provenance["counts"],
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "experiments/EXP-CHKPT01/chkpt.py (pattern)",
            "experiments/EXP-BWSI03/exp_bwsi03.py (W2+ decomposition + no-leakage pattern)",
            "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "circuits": CIRCUITS, "rules": RULES, "primary_rule": "three_factor",
        "n_independent_instances": len(SEEDS) * len(CIRCUITS),
        "measurement_ladder": {
            "S0": "anatomy only (connectivity + cell types/topology) -- FLOOR",
            "S1": "synapse morphology (contact count + size: noisy fixation-biased POST proxy)",
            "S2": "+ molecular markers (receptor count = strongest POST proxy; AZ marker = capacity, NOT release prob)",
            "S3": "+ enhanced structural (high-res receptor, AZ size, dendrite) -- still NO release prob",
            "S4": "+ limited living-tissue calibration (K paired recordings anchor structure->function)",
            "S5": "full model state (UPPER BOUND; inaccessible to the reconstruction)",
        },
        "suff_threshold": SUFF,
        "per_rule": per_rule,
        "headline": {
            rn: {
                "frontier_retention": per_rule[rn]["frontier_retention"],
                "frontier_rare_retention": per_rule[rn]["frontier_rare_retention"],
                "frontier_unseen": per_rule[rn]["frontier_unseen"],
                "frontier_continued_learning": per_rule[rn]["frontier_continued_learning"],
            } for rn in RULES
        },
        "bottleneck": (
            "the PRESYNAPTIC/RELEASE factor (p_rel): it has no static structural correlate (BWSI-05 "
            "Rows C/H), so pure structure (S1-S3) is bounded -- strongest for the bidirectional "
            "magnitude_dependent (Davidson) rule whose plasticity SIGN is set by the release scale."),
        "F02_release_sensitivity_sweep": release_sweep,
        "F02_headline_contingency": (
            "CONTINGENT (and FRAGILE) RESULT (reviewer F02). The sweep shows S4's one positive -- "
            "closing the Davidson continued-learning axis to >=0.90 -- survives ONLY in the LOW-"
            "RELEASE-VARIANCE / structurally-legible corner: it requires the IRREDUCIBLE release sd "
            "to be small (rand_sd=0.05; S4 reaches 0.90 for every coupling there, including az_coef=0 "
            "where release is near-constant so ignoring it is harmless). As soon as release carries "
            "SUBSTANTIAL UNEXPLAINED variance (rand_sd>=0.15) -- the regime CONSISTENT with BWSI-05's "
            "finding that release probability has NO demonstrated static correlate -- S4 FALLS to "
            "~0.82-0.88 (below the bar) for ALL couplings, including the favourable az_coef=0.50. So "
            "the positive is NOT a robust capability: under a realistic weak/absent coupling with "
            "meaningful release variance it EVAPORATES, and S4 reverts toward the pure-structure S3 "
            "value (~0.88, itself below 0.90). The default favourable cell (az_coef=0.50, "
            "rand_sd=0.05) lets one near-cleanly-observed feature explain ~89% of release variance -- "
            "an OPTIMISTIC assumption about measurement physics that BWSI-05 does not support. The "
            "honest, BWSI-05-consistent conclusion is that even living-anchored structure does not "
            "reliably recover the release factor; our headline S4 positive holds only under the "
            "optimistic setting and is reported as contingent, not as a demonstrated capability."),
        "F01_gain_prior_robustness": gain_robust,
        "F01_disclosure": (
            "GAIN_PRIOR_SPREAD=0.19 ~matches the three_factor TRUE trained-gain sd (~0.195) -- "
            "DISCLOSED. It is used as a reusable-processing-library population statistic (the typical "
            "learned-gain spread of the PL04 odor-association regime), NOT a per-instance secret. The "
            "robustness sweep re-runs the structural channels with mismatched priors (0.10, 0.35): "
            "the structural-INSUFFICIENCY conclusion holds regardless. For three_factor the gain SCALE "
            "is therefore NOT 'biased until S4' (the prior already matches); the bounding factor there "
            "is the noisy per-synapse gain PATTERN, not a scale bias."),
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


if __name__ == "__main__":
    main()

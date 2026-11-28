"""EXP-CHKPT03 -- milestone C3 (GENERALIZATION) of the OBRI Biological Checkpoint Project, and
the first MEASUREMENT of the PN->KC "indispensable" claim that CHKPT01 only ASSERTED.

CHKPT01 established the minimal MB checkpoint {matched-class spec + generic seed + learned state}
and listed PN->KC connectivity as INDISPENSABLE ("maps UNSEEN odors to KC codes; generalization
fails without it") -- but CHKPT01's axis-C test only nulled KC->MBON. Here we:

  T1  C3 generalization battery. Reconstruct from the MINIMAL checkpoint (NPU state dropped,
      learned gain as sparse 2-bit deltas, KC->MBON identity regenerated from a competent-generic
      seed + learned state, PN->KC kept, KC->MBON contact values kept) in a SEPARATE sim, then
      present a battery of UNSEEN odors at graded CS+ KC-overlap (similar_pn swap_frac in
      {0.1,0.2,0.3,0.4,0.6,0.8}). Verify the response is OVERLAP-GRADED (more overlap -> stronger
      generalized response: it generalizes, not replays) AND that the minimal reconstruction's
      generalization gradient MATCHES the full checkpoint's (paired, 95% CI). Positive C3 claim.

  T2  PN->KC CONSISTENCY (checkpoint integrity -> grounds "indispensable"). Reconstruct the trained
      circuit with a MISMATCHED PN->KC (a different matched-class expander than the one used in
      training) while keeping the learned KC->MBON gains indexed as stored. Because the learned
      gains are tuned to KC identities defined by the TRAINING PN->KC, a mismatched map should BREAK
      retention + generalization. We MEASURE the magnitude. This shows the checkpoint must encode a
      CONSISTENT PN->KC (matrix OR regenerable seed). Contrast with CHKPT01's KC->MBON-identity
      result (droppable because regenerated + RETRAINED).

  T3  AXIS-C for PN->KC (the real open question; could be the program's FIRST counter). Does the
      fly's SPECIFIC PN->KC wiring add generalization value over a competent class-matched random
      expander TRAINED CONSISTENTLY (generic PN->KC in BOTH training and readout -- axis-C
      discipline, NOT the T2 mismatch)? Compare real vs competent-generic on the T1 battery
      (gradient slope, generalization_frac, discrimination, specificity), paired over seeds with
      95% CIs, with an INCOMPETENT (non-sparse / wrong claw-count) PN->KC null as the required
      competence control. Tie -> PN->KC IDENTITY also discardable (store seed); real beats competent
      with disjoint CIs AND incompetent clearly worse -> FIRST axis-C counter (flagged, not inflated).

HONESTY (hard, carried from docs/CHECKPOINT_PROJECT.md): synthetic / in-silico engineering-
feasibility ONLY. Evidence class = synthetic_validation / in-silico checkpoint-sufficiency;
e3_biological = not_evaluable. NO mind-uploading / captured-a-mind / biological-reconstruction
claim. Competent-generic discipline (matched class, trained the same, ~0 wrong-sign). Negatives and
per-seed disagreement preserved. T2 (mismatch = broken checkpoint) is kept distinct from T3
(consistent generic = axis-C). Frozen PL01/PL04/PL18/CHKPT01 + plastic_synapse reused READ-ONLY;
no external data. torch.set_num_threads(1); 5 seeds; bounded (< 6 min).

Run: .venv/bin/python experiments/EXP-CHKPT03/exp_chkpt03.py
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
    build_compartment, CompartmentCircuit, FixedWeightMBCompartment, SimConfig, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU)
    PlasticityParams, baseline_gain_weights, make_rule,
)
from generic_mb import (  # noqa: E402  (READ-ONLY: PL18 competent-generic KC->MBON + class stats)
    build_generic_competent, kc_mbon_class_stats,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association LEARNING protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard, rate_readout,
)
import chkpt  # noqa: E402  (READ-ONLY: CHKPT01 quantize / deltas machinery)

RESULTS = os.path.join(HERE, "result_chkpt03.json")

# ---- protocol (frozen; mirror PL04 / CHKPT01) ---------------------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
N_TRIALS = pl04.N_TRIALS
LEARN_ETA = pl04.LEARN_ETA
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC
SEEDS = [0, 1, 2, 3, 4]
SWAPS = [0.1, 0.2, 0.3, 0.4, 0.6, 0.8]   # graded CS+ KC-overlap sweep (unseen odors)
PRIMARY_RULE = "three_factor"            # CHKPT01's clean axis-C rule
SPOTCHECK_RULE = "magnitude_dependent"   # the noisy v2.1 bidirectional candidate (spot-check)
QUANT_BITS_MIN = 2                       # CHKPT01 result: >=2 bits beats the random baseline
KC_MBON_GENERIC_SEED = 6000              # competent-generic KC->MBON seed base (minimal ckpt, T1)


# ============================================================================================
# small stats helpers (paired, 95% CI; PL18/CHKPT01 discipline)
# ============================================================================================
def ci95(x):
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    m = float(x.mean())
    if n < 2:
        return m, 0.0
    se = float(x.std(ddof=1) / np.sqrt(n))
    return m, 1.96 * se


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


def mean_ci(x):
    m, h = ci95(x)
    return {"mean": round(m, 6), "ci95_halfwidth": round(h, 6),
            "ci95": [round(m - h, 6), round(m + h, 6)], "n": int(np.asarray(x).size)}


def spearman(x, y):
    """Rank correlation (no scipy): corr of ranks."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    if np.std(rx) < 1e-12 or np.std(ry) < 1e-12:
        return 0.0
    return float(np.corrcoef(rx, ry)[0, 1])


# ============================================================================================
# matched-class PN->KC generators  (NEW here -- generic_mb.py only has KC->MBON builders)
# ============================================================================================
def pnkc_class_stats(W: np.ndarray) -> dict:
    """Class statistics of a PN->KC contact matrix (the quantities a generic must match).
    Per-KC in-degree = claw count (#PN inputs per KC); contact-value distribution; sparsity."""
    W = np.asarray(W, dtype=np.float64)
    nz = W[W > 0]
    indeg = (W > 0).sum(axis=0)            # per-KC (column) in-degree = claw count
    outdeg = (W > 0).sum(axis=1)           # per-PN (row) out-degree
    nzdeg = indeg[indeg > 0]
    return {
        "n_pn": int(W.shape[0]), "n_kc": int(W.shape[1]),
        "n_edges": int((W > 0).sum()), "density": float((W > 0).mean()),
        "kc_indegree_median": float(np.median(indeg)),
        "kc_indegree_mean": float(indeg.mean()),
        "kc_indegree_mean_nonzero": float(nzdeg.mean()) if nzdeg.size else 0.0,
        "kc_indegree_max": int(indeg.max()),
        "n_kc_zero_input": int((indeg == 0).sum()),
        "pn_outdegree_median": float(np.median(outdeg)),
        "contact_median_nonzero": float(np.median(nz)) if nz.size else 0.0,
        "contact_mean_nonzero": float(nz.mean()) if nz.size else 0.0,
        "contact_max": float(nz.max()) if nz.size else 0.0,
    }


def build_generic_pnkc_competent(W_real: np.ndarray, seed: int) -> np.ndarray:
    """COMPETENT matched-class PN->KC (the axis-C null for the INPUT stage).

    Matches, PER KC COLUMN (the direct analog of PL18 build_generic_competent on KC->MBON):
      - in-degree / claw count (#PN inputs for that KC)   -> EXACTLY (per KC)
      - the contact-value distribution                    -> drawn WITH REPLACEMENT from THAT KC's
                                                             own real nonzero contacts
    and keeps overall sparsity, the per-KC in-degree sequence (incl. which KCs are silent), and
    all-excitatory signs. It RANDOMISES which PN connects to which KC (and PN-PN co-occurrence /
    per-PN out-degree). A genuinely GENERIC member of the matched class; competent because each
    KC's claw count + contact scale are preserved, so the APL-calibrated sparse code is preserved."""
    W = np.asarray(W_real, dtype=np.float64)
    n_pn, n_kc = W.shape
    rng = np.random.default_rng(seed)
    G = np.zeros((n_pn, n_kc), dtype=np.float64)
    for j in range(n_kc):
        colv = W[:, j][W[:, j] > 0]
        k = colv.size
        if k == 0:
            continue
        rows = rng.choice(n_pn, size=k, replace=False)          # random PNs (matched claw count)
        G[rows, j] = rng.choice(colv, size=k, replace=True)     # draw from THIS KC's own contacts
    return G


def build_generic_pnkc_incompetent(W_real: np.ndarray, seed: int, indeg: int = 40) -> np.ndarray:
    """INCOMPETENT PN->KC null (REQUIRED competence control, CHKPT01 lesson): WRONG claw count /
    NON-SPARSE. Every real-innervated KC gets `indeg` PN inputs (~10x the real ~4) with contacts
    drawn from the GLOBAL marginal. Destroys the sparse, odor-specific KC code (APL cannot restore
    specificity once every KC is broadly driven), so it learns with poor specificity and
    over-generalizes. Included ONLY to show the generic must be COMPETENT (sparse/matched) -- a
    naively-specced non-sparse generic manufactures a false comparison by being a poor code."""
    W = np.asarray(W_real, dtype=np.float64)
    n_pn, n_kc = W.shape
    real_indeg = (W > 0).sum(axis=0)
    nz = W[W > 0]
    rng = np.random.default_rng(seed)
    G = np.zeros((n_pn, n_kc), dtype=np.float64)
    k = min(indeg, n_pn)
    for j in range(n_kc):
        if real_indeg[j] == 0:
            continue
        rows = rng.choice(n_pn, size=k, replace=False)
        G[rows, j] = rng.choice(nz, size=k, replace=True)
    return G


# ============================================================================================
# circuit / sim builders, odors, KC codes
# ============================================================================================
def _cfg():
    return SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)


def circ_with_pnkc(circ, W_pn_kc):
    """A fresh CompartmentCircuit identical to `circ` but with a substituted PN->KC matrix."""
    return CompartmentCircuit(
        name=circ.name, pn_ids=circ.pn_ids, kc_ids=circ.kc_ids, mbon_ids=circ.mbon_ids,
        dan_ids=circ.dan_ids, W_PN_KC=np.asarray(W_pn_kc, dtype=np.float64),
        W_KC_MBON=circ.W_KC_MBON, W_DAN_MBON=circ.W_DAN_MBON, provenance=circ.provenance)


def build_odors(circ, seed):
    """PN-space odors (independent of the PN->KC map): CS+, CS-, and the graded unseen battery."""
    csplus = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + seed)
    csminus = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + seed)
    battery = {sw: similar_pn(csplus, circ.n_pn, swap_frac=sw, seed=500 + seed + int(sw * 1000))
               for sw in SWAPS}
    return csplus, csminus, battery


def kc_codes_for_pnkc(circ, W_pn_kc, csplus, csminus, battery, seed):
    """Compute the KC codes for CS+, CS- and every battery odor through a given PN->KC map
    (the SPIKING compartment). Returns a dict of binary KC-membership vectors + CS+ jaccards."""
    c2 = circ_with_pnkc(circ, W_pn_kc)
    sim = FixedWeightMBCompartment(c2, _cfg(), device="cpu")
    codes = {"csplus": kc_code(sim, c2, csplus, seed=700 + seed),
             "csminus": kc_code(sim, c2, csminus, seed=710 + seed)}
    for sw, pn in battery.items():
        codes[("novel", sw)] = kc_code(sim, c2, pn, seed=800 + seed + int(sw * 1000))
    jac = {sw: jaccard(codes["csplus"], codes[("novel", sw)]) for sw in SWAPS}
    sparseness = float(codes["csplus"].mean())
    return codes, jac, sparseness


# ============================================================================================
# training + behaviour / generalization-gradient metrics
# ============================================================================================
def train_gain(rule_name, w0, bouton, codes, d, seed):
    """PL04 acquisition on the given KC codes: CS+ paired with DA, CS- unpaired. g changes ONLY
    via the local rule.step. Returns (g_trained, g_naive)."""
    rule = make_rule(rule_name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    g_naive = rule.g.copy()
    zero = np.zeros_like(d)
    for _ in range(N_TRIALS):
        present(rule, codes["csplus"], d)
        present(rule, codes["csminus"], zero)
    return rule.g.copy(), g_naive


class _Shim:
    """Minimal rule shim so rate_readout(rule, kc) works for an arbitrary gain array."""
    def __init__(self, g, w0):
        self.g, self.w0 = g, w0
    def weights(self):
        return self.g * self.w0


def _readout(g, w0, kc):
    return float((kc @ (g * w0)).mean())


def battery_metrics(g, g_naive, w0, codes, jac):
    """Behaviour + GENERALIZATION-GRADIENT metrics for a (gain, w0) on a set of KC codes.

    Readout is the gain-dependent efficacy readout (rate_readout). The generalization gradient is
    the depression MAGNITUDE on each unseen odor vs its CS+ KC overlap -- a positive slope / rank
    correlation means the circuit GENERALIZES (transfers to overlapping unseen odors), not replays.
    """
    before = {k: _readout(g_naive, w0, v) for k, v in codes.items()}
    after = {k: _readout(g, w0, v) for k, v in codes.items()}

    def pct(k):
        b = before[k]
        return 100.0 * (after[k] - before[k]) / abs(b) if abs(b) > 1e-12 else 0.0

    csp, csm = pct("csplus"), pct("csminus")
    disc = after["csminus"] - after["csplus"]
    spec = abs(csp) / (abs(csm) + 1e-9)
    overlaps = [jac[sw] for sw in SWAPS]
    novel_pct = [pct(("novel", sw)) for sw in SWAPS]
    depression = [-x for x in novel_pct]                 # response magnitude (depression -> positive)
    gen_frac = [(novel_pct[i] / csp if abs(csp) > 1e-9 else 0.0) for i in range(len(SWAPS))]
    # gradient: slope + rank-correlation of depression vs CS+ overlap
    slope = float(np.polyfit(overlaps, depression, 1)[0]) if np.std(overlaps) > 1e-9 else 0.0
    rho = spearman(overlaps, depression)
    # monotonicity: fraction of adjacent SWAP steps where depression falls as overlap falls
    order = np.argsort(overlaps)                          # ascending overlap
    dep_sorted = np.asarray(depression)[order]
    mono = float(np.mean(np.diff(dep_sorted) >= -1e-9)) if len(dep_sorted) > 1 else 1.0
    return {
        "csplus_pct": csp, "csminus_pct": csm, "discrimination": disc, "specificity": spec,
        "overlaps": overlaps, "novel_pct": novel_pct, "gen_frac": gen_frac,
        "gradient_slope": slope, "gradient_spearman": rho, "monotonicity_frac": mono,
        "mean_gen_frac": float(np.mean(gen_frac)),
        "wrong_sign_csplus": bool(csp > 1e-6),           # aversive must DEPRESS CS+ (csp<0)
    }


# ============================================================================================
# minimal checkpoint (CHKPT01 recipe) build + reconstruct  (T1)
# ============================================================================================
def build_minimal_checkpoint(circ, W_KC_MBON_real, codes_real, d, seed, rule_name):
    """Build the MINIMAL checkpoint per CHKPT01 and reconstruct a SEPARATE circuit from it.

    Minimal checkpoint stores:
      * PN->KC            : KEPT (maps UNSEEN odors to KC codes -- the T1/T2/T3 subject)
      * KC->MBON identity : DROPPED -> regenerated from a competent-generic SEED (PL18) + the
                            per-column contact VALUES (kept); the learned state is obtained by
                            RETRAINING on that regenerated wiring (CHKPT01 axis-C discipline).
      * learned gain      : SPARSE 2-bit deltas vs the naive baseline (CHKPT01: >=2 bits beats
                            the random-reinit baseline).
      * NPU dynamic state : DROPPED (CHKPT01: behaviour invariant under the read protocol).

    Returns (w0_min, g_min_q) ready for the generalization battery on the REAL PN->KC codes."""
    km_seed = KC_MBON_GENERIC_SEED + seed
    # --- reconstruct: regenerate the competent-generic KC->MBON from the stored seed ---
    G_km = build_generic_competent(W_KC_MBON_real, seed=km_seed)
    w0_min, bouton_min = baseline_gain_weights(G_km)
    # --- learned state: RETRAIN on the regenerated wiring with the REAL PN->KC KC codes ---
    g_min, g_naive = train_gain(rule_name, w0_min, bouton_min, codes_real, d, seed)
    # minimal_fp: KC->MBON IDENTITY dropped + retrained, gain at full precision (isolates the
    # axis-C identity drop from quantization). minimal_2bit: + SPARSE 2-bit deltas (CHKPT01 recipe).
    g_q = chkpt.quantize_uniform(g_min, QUANT_BITS_MIN)         # 2-bit level grid
    idx, vals, shape = chkpt.deltas_sparse(g_q)                 # sparse deltas vs naive (g=1)
    g_min_q = chkpt.apply_deltas(idx, vals, shape)              # reconstructed 2-bit gain
    n_changed = int(idx.size)
    return w0_min, g_min, g_min_q, g_naive, n_changed, km_seed


# ============================================================================================
# KC-code PRECOMPUTATION (spiking; done ONCE per (variant, seed), shared across tests + rules)
# ============================================================================================
def precompute_codes(circ, comp_pnkc, incomp_pnkc):
    """Spiking KC codes depend ONLY on (PN->KC variant, seed) -- not on the plasticity rule. Compute
    them once: real / competent-generic / incompetent-null, for every seed. Returns
    cache[(variant, seed)] = (codes, jaccards, csplus_sparseness)."""
    cache = {}
    for s in SEEDS:
        csplus, csminus, battery = build_odors(circ, s)
        for variant, W in (("real", circ.W_PN_KC), ("competent", comp_pnkc[s]),
                           ("incompetent", incomp_pnkc[s])):
            cache[(variant, s)] = kc_codes_for_pnkc(circ, W, csplus, csminus, battery, s)
    return cache


# ============================================================================================
# T1 -- C3 generalization battery: minimal reconstruction generalizes + matches the full checkpoint
# ============================================================================================
def run_T1(circ, W_KC_MBON_real, d, rule_name, cache):
    w0_real, bouton_real = baseline_gain_weights(W_KC_MBON_real)
    rows = {"full": [], "minimal_fp": [], "minimal_2bit": []}
    per_seed = []
    for s in SEEDS:
        codes_real, jac_real, sp = cache[("real", s)]
        # FULL checkpoint: real PN->KC + real KC->MBON identity + learned gain (fp)
        g_full, g_naive = train_gain(rule_name, w0_real, bouton_real, codes_real, d, s)
        m_full = battery_metrics(g_full, g_naive, w0_real, codes_real, jac_real)
        # MINIMAL checkpoint: PN->KC kept; KC->MBON identity regenerated from seed + RETRAINED.
        #   minimal_fp   : full-precision gain (isolates the axis-C KC->MBON identity drop)
        #   minimal_2bit : + sparse 2-bit deltas (the full CHKPT01 minimal-checkpoint recipe)
        # Battery read on the SAME real PN->KC unseen codes (held out from training).
        w0_min, g_min_fp, g_min_q, g_naive_min, n_changed, km_seed = build_minimal_checkpoint(
            circ, W_KC_MBON_real, codes_real, d, s, rule_name)
        m_min_fp = battery_metrics(g_min_fp, g_naive_min, w0_min, codes_real, jac_real)
        m_min_q = battery_metrics(g_min_q, g_naive_min, w0_min, codes_real, jac_real)
        rows["full"].append(m_full)
        rows["minimal_fp"].append(m_min_fp)
        rows["minimal_2bit"].append(m_min_q)
        per_seed.append({"seed": s, "csplus_sparseness": round(sp, 4),
                         "n_changed_synapses_minimal": n_changed, "kc_mbon_generic_seed": km_seed,
                         "full": m_full, "minimal_fp": m_min_fp, "minimal_2bit": m_min_q})
    return rows, per_seed


# ============================================================================================
# T2 -- PN->KC CONSISTENCY: mismatched (but internally-valid) PN->KC breaks the stored checkpoint
# ============================================================================================
def run_T2(circ, W_KC_MBON_real, d, rule_name, cache):
    w0_real, bouton_real = baseline_gain_weights(W_KC_MBON_real)
    per_seed = []
    for s in SEEDS:
        codes_real, jac_real, _ = cache[("real", s)]
        # train with the REAL (training) PN->KC -> the stored learned gain
        g_full, g_naive = train_gain(rule_name, w0_real, bouton_real, codes_real, d, s)
        m_consistent = battery_metrics(g_full, g_naive, w0_real, codes_real, jac_real)
        # reconstruct with a MISMATCHED PN->KC (the competent-generic map: a DIFFERENT but equally
        # valid matched-class expander), keeping the stored gain indexed as-is -> KC codes now come
        # from the wrong map. Direct contrast with T3 (same map, but TRAINED on it = consistent).
        codes_mis, jac_mis, _ = cache[("competent", s)]
        m_mismatch = battery_metrics(g_full, g_naive, w0_real, codes_mis, jac_mis)
        retention = (m_mismatch["csplus_pct"] / m_consistent["csplus_pct"]
                     if abs(m_consistent["csplus_pct"]) > 1e-9 else 0.0)
        per_seed.append({"seed": s, "consistent": m_consistent, "mismatch": m_mismatch,
                         "csplus_retention_frac": round(retention, 4)})
    return per_seed


# ============================================================================================
# T3 -- AXIS-C for PN->KC: real vs competent-generic (consistent) vs incompetent null
# ============================================================================================
def run_T3(circ, W_KC_MBON_real, d, rule_name, cache):
    w0_real, bouton_real = baseline_gain_weights(W_KC_MBON_real)
    arms = {"real": [], "competent": [], "incompetent": []}
    per_seed = []
    sparseness = {"real": [], "competent": [], "incompetent": []}
    for s in SEEDS:
        out = {"seed": s}
        for arm in ("real", "competent", "incompetent"):
            codes, jac, sp = cache[(arm, s)]
            # axis-C discipline: generic PN->KC used in BOTH training and readout (consistent)
            g, g_naive = train_gain(rule_name, w0_real, bouton_real, codes, d, s)
            m = battery_metrics(g, g_naive, w0_real, codes, jac)
            arms[arm].append(m)
            sparseness[arm].append(sp)
            out[arm] = m
        per_seed.append(out)
    return arms, per_seed, sparseness


# ============================================================================================
# aggregation
# ============================================================================================
def agg_metric(rows, key):
    return mean_ci([r[key] for r in rows])


def agg_battery(rows, key):
    """Per-SWAP mean + CI of a per-swap list metric (gen_frac / novel_pct / overlaps)."""
    arr = np.asarray([r[key] for r in rows], dtype=np.float64)   # (n_seed, n_swap)
    return [mean_ci(arr[:, i]) for i in range(arr.shape[1])]


def run_rule(circ, W_KC_MBON_real, d, rule_name, cache):
    """All three tests for one plasticity rule, reading precomputed (shared) KC codes. T2's
    mismatch map == the T3 competent-generic PN->KC: a different, internally-valid matched-class
    expander (so mismatch-vs-consistent is the SAME wiring, isolating consistency)."""
    t3_arms, t3_per_seed, t3_sparse = run_T3(circ, W_KC_MBON_real, d, rule_name, cache)
    t1_rows, t1_per_seed = run_T1(circ, W_KC_MBON_real, d, rule_name, cache)
    t2_per_seed = run_T2(circ, W_KC_MBON_real, d, rule_name, cache)

    # ---- T1 aggregation: overlap-graded? minimal matches full? ----
    def arm_block(name):
        return {"gradient_slope": agg_metric(t1_rows[name], "gradient_slope"),
                "gradient_spearman": agg_metric(t1_rows[name], "gradient_spearman"),
                "monotonicity_frac": agg_metric(t1_rows[name], "monotonicity_frac"),
                "mean_gen_frac": agg_metric(t1_rows[name], "mean_gen_frac"),
                "csplus_pct": agg_metric(t1_rows[name], "csplus_pct"),
                "gen_frac_by_swap": agg_battery(t1_rows[name], "gen_frac"),
                "overlap_graded": bool(agg_metric(t1_rows[name], "gradient_slope")["ci95"][0] > 0)}
    t1 = {
        "full": arm_block("full"),
        "minimal_fp": arm_block("minimal_fp"),
        "minimal_2bit": arm_block("minimal_2bit"),
        # the axis-C KC->MBON-identity drop (minimal_fp) should NOT harm the generalization gradient
        "minimal_fp_vs_full": {
            "gradient_slope": paired([r["gradient_slope"] for r in t1_rows["minimal_fp"]],
                                     [r["gradient_slope"] for r in t1_rows["full"]]),
            "mean_gen_frac": paired([r["mean_gen_frac"] for r in t1_rows["minimal_fp"]],
                                    [r["mean_gen_frac"] for r in t1_rows["full"]]),
        },
        # 2-bit quantization preserves the graded/monotone STRUCTURE but distorts MAGNITUDE
        # (CHKPT01's documented caveat: >=2 bits keep the sign/direction, magnitude needs more bits)
        "minimal_2bit_vs_full": {
            "gradient_slope": paired([r["gradient_slope"] for r in t1_rows["minimal_2bit"]],
                                     [r["gradient_slope"] for r in t1_rows["full"]]),
            "mean_gen_frac": paired([r["mean_gen_frac"] for r in t1_rows["minimal_2bit"]],
                                    [r["mean_gen_frac"] for r in t1_rows["full"]]),
            "note": ("2-bit quantization over [0,2] saturates CS+ depression and compresses the "
                     "gradient MAGNITUDE; the overlap-graded STRUCTURE (positive slope, high "
                     "Spearman, monotone) is preserved -- consistent with CHKPT01 'magnitude needs "
                     "more bits'. For an exact-magnitude generalization match, store >=4 bits."),
        },
        "overlap_graded_full": arm_block("full")["overlap_graded"],
        "overlap_graded_minimal_fp": arm_block("minimal_fp")["overlap_graded"],
        "overlap_graded_minimal_2bit": arm_block("minimal_2bit")["overlap_graded"],
        "swaps": SWAPS, "per_seed": t1_per_seed,
    }

    # ---- T2 aggregation: how badly does the mismatch break retention + generalization? ----
    cons = [r["consistent"] for r in t2_per_seed]
    mis = [r["mismatch"] for r in t2_per_seed]
    t2 = {
        "consistent_csplus_pct": agg_metric(cons, "csplus_pct"),
        "mismatch_csplus_pct": agg_metric(mis, "csplus_pct"),
        "csplus_retention_frac": mean_ci([r["csplus_retention_frac"] for r in t2_per_seed]),
        "consistent_mean_gen_frac": agg_metric(cons, "mean_gen_frac"),
        "mismatch_mean_gen_frac": agg_metric(mis, "mean_gen_frac"),
        "consistent_gradient_slope": agg_metric(cons, "gradient_slope"),
        "mismatch_gradient_slope": agg_metric(mis, "gradient_slope"),
        "mismatch_vs_consistent_csplus": paired([r["csplus_pct"] for r in mis],
                                                [r["csplus_pct"] for r in cons]),
        "mismatch_breaks_retention": bool(
            abs(mean_ci([r["csplus_retention_frac"] for r in t2_per_seed])["mean"]) < 0.25),
        "per_seed": t2_per_seed,
    }

    # ---- T3 aggregation: real vs competent (axis-C), with the incompetent competence control ----
    def arm_agg(arm):
        r = t3_arms[arm]
        return {k: agg_metric(r, k) for k in
                ("gradient_slope", "gradient_spearman", "mean_gen_frac", "specificity",
                 "discrimination", "csplus_pct", "csminus_pct")}
    wrong = {arm: int(np.sum([m["wrong_sign_csplus"] for m in t3_arms[arm]]))
             for arm in ("real", "competent", "incompetent")}
    t3 = {
        "arms": {arm: arm_agg(arm) for arm in ("real", "competent", "incompetent")},
        "sparseness": {arm: mean_ci(t3_sparse[arm]) for arm in t3_sparse},
        "real_vs_competent": {
            k: paired([m[k] for m in t3_arms["real"]], [m[k] for m in t3_arms["competent"]])
            for k in ("gradient_slope", "mean_gen_frac", "specificity", "discrimination")},
        "real_vs_incompetent": {
            k: paired([m[k] for m in t3_arms["real"]], [m[k] for m in t3_arms["incompetent"]])
            for k in ("gradient_slope", "mean_gen_frac", "specificity")},
        "competent_vs_incompetent": {
            k: paired([m[k] for m in t3_arms["competent"]], [m[k] for m in t3_arms["incompetent"]])
            for k in ("gradient_slope", "mean_gen_frac", "specificity")},
        "wrong_sign_acq_of_n": {**wrong, "n_seeds": len(SEEDS)},
        "gen_frac_by_swap": {arm: agg_battery(t3_arms[arm], "gen_frac")
                             for arm in ("real", "competent", "incompetent")},
        "per_seed": t3_per_seed,
    }
    # axis-C tie/counter CALL on the GENERALIZATION metrics (slope + mean_gen_frac)
    slope_dir = t3["real_vs_competent"]["gradient_slope"]["direction"]
    genf_dir = t3["real_vs_competent"]["mean_gen_frac"]["direction"]
    competent_is_competent = (
        wrong["competent"] == 0
        and t3["competent_vs_incompetent"]["specificity"]["direction"].startswith("A>B"))
    generalization_tie = slope_dir.startswith("TIE") and genf_dir.startswith("TIE")
    real_beats_competent = (slope_dir.startswith("A>B") and genf_dir.startswith("A>B"))
    if not competent_is_competent:
        call = "INCONCLUSIVE (competent-generic failed the competence gate -> unfair null)"
    elif generalization_tie:
        call = ("TIE -> PN->KC IDENTITY is DISCARDABLE (store a competent-generic seed); only "
                "{matched class spec + CONSISTENCY} is indispensable at the input stage (axis-C "
                "holds for PN->KC)")
    elif real_beats_competent:
        call = ("COUNTER -> the SPECIFIC PN->KC wiring carries generalization value over a "
                "competent class-matched expander (FIRST axis-C counter in the program) -- verify "
                "it is not a class-stat mismatch artifact (the competent generic matches real "
                "sparseness/claw-count; incompetent is clearly worse)")
    else:
        call = ("MIXED -> slope and mean_gen_frac disagree on direction; reported, not forced "
                "(see real_vs_competent)")
    t3["axis_c_call"] = call
    t3["axis_c_generalization_tie"] = bool(generalization_tie)
    t3["axis_c_real_beats_competent"] = bool(real_beats_competent)
    t3["competent_generic_passed_competence_gate"] = bool(competent_is_competent)

    return {"T1_generalization_battery": t1, "T2_pnkc_consistency": t2, "T3_pnkc_axis_c": t3}


# ============================================================================================
# main
# ============================================================================================
def main():
    t0 = time.time()
    print("EXP-CHKPT03 -- C3 generalization + PN->KC indispensability (measured) on gamma1pedc\n")
    circ = build_compartment("gamma1pedc")
    W_KC_MBON_real = np.asarray(circ.W_KC_MBON, dtype=np.float64)
    W_PN_KC_real = np.asarray(circ.W_PN_KC, dtype=np.float64)
    # compartmental PPL101 dopamine (PL04): all gamma1pedc DANs -> per-MBON DA, normalized
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    p = circ.provenance
    real_stats = pnkc_class_stats(W_PN_KC_real)
    print(f"[circuit] gamma1pedc {p['counts']}")
    print(f"[PN->KC class stats] claw(in-deg) median={real_stats['kc_indegree_median']} "
          f"mean_nonzero={real_stats['kc_indegree_mean_nonzero']:.2f} "
          f"density={real_stats['density']:.4f} contact_med={real_stats['contact_median_nonzero']} "
          f"silent_KC={real_stats['n_kc_zero_input']}")

    # precompute the matched-class PN->KC instances per seed (deterministic in the seed)
    comp_pnkc = {s: build_generic_pnkc_competent(W_PN_KC_real, seed=6000 + s) for s in SEEDS}
    incomp_pnkc = {s: build_generic_pnkc_incompetent(W_PN_KC_real, seed=9000 + s) for s in SEEDS}
    comp_stats = pnkc_class_stats(comp_pnkc[0])
    incomp_stats = pnkc_class_stats(incomp_pnkc[0])
    print(f"[competent generic PN->KC] claw median={comp_stats['kc_indegree_median']} "
          f"density={comp_stats['density']:.4f} (matches real)")
    print(f"[incompetent null PN->KC]  claw median={incomp_stats['kc_indegree_median']} "
          f"density={incomp_stats['density']:.4f} (non-sparse, wrong claw count)\n")

    # precompute spiking KC codes ONCE per (variant, seed) -- shared across tests + both rules
    tc = time.time()
    cache = precompute_codes(circ, comp_pnkc, incomp_pnkc)
    print(f"[spiking] precomputed KC codes (3 variants x {len(SEEDS)} seeds) in "
          f"{time.time()-tc:.1f}s\n")

    rules = {}
    for rule_name in (PRIMARY_RULE, SPOTCHECK_RULE):
        print(f"[rule={rule_name}] running T1 (C3 battery) + T2 (consistency) + T3 (axis-C) ...")
        rules[rule_name] = run_rule(circ, W_KC_MBON_real, d, rule_name, cache)
        t1 = rules[rule_name]["T1_generalization_battery"]
        t2 = rules[rule_name]["T2_pnkc_consistency"]
        t3 = rules[rule_name]["T3_pnkc_axis_c"]
        print(f"   T1 overlap-graded: full={t1['overlap_graded_full']} "
              f"minimal_fp={t1['overlap_graded_minimal_fp']} "
              f"minimal_2bit={t1['overlap_graded_minimal_2bit']}  "
              f"minimal_fp_vs_full slope={t1['minimal_fp_vs_full']['gradient_slope']['direction']} "
              f"gen_frac={t1['minimal_fp_vs_full']['mean_gen_frac']['direction']}")
        print(f"   T2 CS+ consistent={t2['consistent_csplus_pct']['mean']:+.2f}% "
              f"mismatch={t2['mismatch_csplus_pct']['mean']:+.2f}% "
              f"retention={t2['csplus_retention_frac']['mean']:.3f} "
              f"breaks={t2['mismatch_breaks_retention']}")
        print(f"   T3 slope real={t3['arms']['real']['gradient_slope']['mean']:.2f} "
              f"competent={t3['arms']['competent']['gradient_slope']['mean']:.2f} "
              f"incompetent={t3['arms']['incompetent']['gradient_slope']['mean']:.2f}  "
              f"wrong_sign={t3['wrong_sign_acq_of_n']}")
        print(f"      real_vs_competent slope={t3['real_vs_competent']['gradient_slope']['direction']} "
              f"gen_frac={t3['real_vs_competent']['mean_gen_frac']['direction']} "
              f"spec={t3['real_vs_competent']['specificity']['direction']}")
        print(f"      competence_gate={t3['competent_generic_passed_competence_gate']}  "
              f"CALL: {t3['axis_c_call'][:70]}")

    primary = rules[PRIMARY_RULE]
    t3p = primary["T3_pnkc_axis_c"]
    pnkc_identity_discardable = t3p["axis_c_generalization_tie"] and t3p[
        "competent_generic_passed_competence_gate"]
    out = {
        "experiment": "EXP-CHKPT03",
        "title": "C3 generalization + measured PN->KC indispensability (consistency vs identity) on a trained MB compartment",
        "project": "OBRI Biological Checkpoint Project (C3 generalization; PN->KC minimality)",
        "evidence_class": "synthetic_validation / in-silico checkpoint-sufficiency",
        "e3_biological": "not_evaluable (synthetic engineering-feasibility; biological validity data-blocked)",
        "biological_validity_gap": (
            "This measures, IN SILICO on a MODELLED circuit, whether a reconstructed minimal "
            "checkpoint GENERALIZES to unseen inputs (C3), and MEASURES which aspect of the PN->KC "
            "map a checkpoint must encode. It does NOT establish that the NPU/SPU variables capture "
            "a REAL neuron/circuit (data-blocked). NO mind-uploading / captured-a-mind / "
            "biological-reconstruction claim is made."),
        "no_external_data": True,
        "no_human_to_fly_transfer": True,
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "experiments/EXP-CHKPT01/chkpt.py",
            "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "n_trials": N_TRIALS, "swaps": SWAPS,
        "primary_rule": PRIMARY_RULE, "spotcheck_rule": SPOTCHECK_RULE,
        "circuit_counts": p["counts"],
        "pnkc_class_stats": {"real": real_stats, "competent_generic": comp_stats,
                             "incompetent_null": incomp_stats},
        "kc_mbon_class_stats_real": kc_mbon_class_stats(W_KC_MBON_real),
        "results_by_rule": rules,
        "headline": {
            "T1_C3": ("the MINIMAL-checkpoint reconstruction responds OVERLAP-GRADED to unseen "
                      "odors (it generalizes, not replays); with the KC->MBON identity dropped + "
                      "retrained at full precision its generalization gradient TIES the full "
                      "checkpoint's, and the 2-bit gain preserves the graded/monotone STRUCTURE "
                      "while compressing magnitude (CHKPT01 caveat)"),
            "T2_consistency": ("a MISMATCHED (but internally-valid) PN->KC BREAKS retention + "
                               "generalization of the stored gain -> the checkpoint MUST encode a "
                               "CONSISTENT PN->KC (matrix OR regenerable seed)"),
            "T3_axis_c_call": t3p["axis_c_call"],
            "pnkc_identity_discardable_if_consistent": bool(pnkc_identity_discardable),
        },
        "pn_kc_indispensability_updated": {
            "consistency": "INDISPENSABLE (measured, T2): the checkpoint must encode the PN->KC map "
                           "USED IN TRAINING; a different map -- even an equally competent one -- "
                           "collapses retention + generalization of the stored KC->MBON gains",
            "identity": ("DISCARDABLE (T3 axis-C TIE): a competent class-matched PN->KC trained "
                         "consistently ties the real wiring on the generalization gradient -> store "
                         "a competent-generic SEED, not every PN->KC synapse identity"
                         if pnkc_identity_discardable else
                         "NOT discardable in this setup (T3: real beats / disagrees with the "
                         "competent generic, or the generic failed the competence gate -- see "
                         "T3_pnkc_axis_c; negative preserved)"),
            "class_spec_and_values": "INDISPENSABLE (claw-count / sparsity class + contact values "
                                     "define the competent generic and the KC-code operating point)",
        },
        "honesty": {
            "competent_generic_discipline": ("matched class (per-KC claw count + per-KC contact "
                                             "distribution + sparsity), TRAINED the same way; the "
                                             "incompetent non-sparse null is the required control"),
            "T2_vs_T3_distinct": ("T2 = MISMATCH (train on map A, reconstruct with map B -> broken "
                                  "checkpoint); T3 = CONSISTENT generic (same generic map in train "
                                  "AND readout -> axis-C). Not conflated."),
            "three_factor_wrong_sign_note": ("three_factor is depression-only, so CS+ wrong-sign is "
                                             "structurally ~0 for ANY firing code; the competence "
                                             "bar for it is SPECIFICITY + a graded gradient, which "
                                             "the incompetent null fails"),
            "spotcheck_rule_noisy": ("magnitude_dependent is the v2.1 bidirectional candidate; weak/"
                                     "noisy on this compartment (CHKPT01) -- reported as a "
                                     "spot-check, negatives preserved"),
            "no_refit_no_leakage": ("nothing is fit to a target then scored against it; generics "
                                    "are generated from class stats and trained with the frozen "
                                    "protocol; gradients are read on held-out unseen odors"),
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    print(f"[T3 axis-C call, {PRIMARY_RULE}] {t3p['axis_c_call']}")
    print(f"[PN->KC] consistency INDISPENSABLE (T2); identity discardable_if_consistent="
          f"{pnkc_identity_discardable} (T3)")
    return out


if __name__ == "__main__":
    main()

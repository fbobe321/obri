"""EXP-CELEGANS03-H5 — feature construction for the H5 (models-too-simple) control.

Reuses the EXP-CELEGANS01 offline cache (trials.npz + Cook2019 connectome) with NO
re-download. Builds, for each (stim, resp) identity pair:

  (A) CONNECTOME-STRUCTURE features (structure-only; NO functional data -> leakage-free
      across any stim-identity split): multi-order signed linear propagation at several
      alphas, direct / 2-hop / 3-hop signed reachability, gap-junction propagation, a
      genuinely NONLINEAR saturating (tanh) propagation at two gains, and generic node
      degree features.
  (B) TARGET-RESPONSIVENESS features (= the CELEGANS01 'stimulus_only' signal): per
      response-neuron training-mean DF/F. These DO use functional data, so they are
      recomputed from TRAINING pairs only, inside each fold (leakage-free by the
      held-stim-identity design, exactly as CELEGANS01's stimulus_only baseline).

HONESTY: a fitted model is NOT recovered wiring / weights / memory. Cook 2019 is a
generic cross-individual reference connectome (labeled substitution). Calcium != spikes.
In-silico engineering capacity test; biological fidelity kept separate.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP01 = os.path.join(os.path.dirname(HERE), "EXP-CELEGANS01")
sys.path.insert(0, EXP01)
import celegans_extract as ext          # noqa: E402
import celegans_connectome as cc        # noqa: E402

SIGN_THR_MEAS = 0.10      # |DF/F| physiological sign threshold (CELEGANS01 identical)
MIN_RESP_PER_STIM = 5
MIN_ANIMALS_HOLDOUT = 2
CACHE = os.path.join(EXP01, "cache")


# --------------------------------------------------------------------------- data load
def load_pooled():
    """Pooled intervention dataset dict[(stim,resp)] -> {dff, n_trials, n_animals}.
    Identical aggregation to EXP-CELEGANS01.load_pooled; REUSES the committed cache."""
    npz = os.path.join(CACHE, "trials.npz")
    if not os.path.exists(npz):
        raise FileNotFoundError(
            "EXP-CELEGANS01 cache trials.npz missing — expected committed offline cache; "
            "refusing to re-download (documented data limitation).")
    d = np.load(npz, allow_pickle=True)
    stim, resp, dff = d["stim"], d["resp"], d["dff"]
    animals = d["animals"]
    agg = {}
    for i in range(len(stim)):
        k = (str(stim[i]), str(resp[i]))
        a = agg.setdefault(k, {"dff": [], "an": set()})
        a["dff"].append(dff[i]); a["an"].add(str(animals[i]))
    pooled = {}
    for k, v in agg.items():
        pooled[k] = {"dff": float(np.nanmean(v["dff"])),
                     "n_trials": len(v["dff"]), "n_animals": len(v["an"])}
    return pooled


def meas_sign(dff):
    return 1 if dff > SIGN_THR_MEAS else (-1 if dff < -SIGN_THR_MEAS else 0)


def neuron_class(name):
    s = name
    while s and s[-1].isdigit():
        s = s[:-1]
    while s and s[-1] in "LRDV" and len(s) > 2:
        s = s[:-1]
    return s


# ------------------------------------------------------- eligible / holdout identities
def eligibility(pooled, cook_set):
    """Reproduce CELEGANS01 eligibility: stim identities in Cook with >= MIN_RESP_PER_STIM
    Cook-named response neurons. eligible_2an prefers >=2 animals for held-out."""
    stim_ids = sorted({s for (s, r) in pooled})

    def cook_resps(s):
        return [(r, pooled[(s, r)]) for (ss, r) in pooled
                if ss == s and r in cook_set]

    eligible = [s for s in stim_ids if s in cook_set and len(cook_resps(s)) >= MIN_RESP_PER_STIM]
    n_an_max = {s: max((pooled[(s, r)]["n_animals"] for (r, _) in cook_resps(s)), default=0)
                for s in eligible}
    eligible_2an = [s for s in eligible if n_an_max[s] >= MIN_ANIMALS_HOLDOUT]
    return eligible, eligible_2an, cook_resps


# --------------------------------------------------------- connectome structure features
_PROP_CACHE = {}


def _normalized_signed(names, chem, gap, w_gj):
    W = cc.signed_weight(names, chem, gap, w_gj)
    sr = np.max(np.abs(np.linalg.eigvals(W)))
    if sr <= 0:
        sr = 1.0
    return W, W / sr


def build_structure_features(names, chem, gap):
    """Return (feat_fn, feat_names). feat_fn(s, r) -> np.array of structural features for
    the (stim s, resp r) pair. All STRUCTURE-only (no functional data)."""
    idx = {n: i for i, n in enumerate(names)}
    n = len(names)

    W_sgn, A = _normalized_signed(names, chem, gap, w_gj=1.0)       # signed, gj weighted
    # linear propagation P_alpha[s,r] = ((I-aA)^-1 - I)[s,r]  (the twin operator)
    linP = {}
    for a in (0.3, 0.6, 0.9):
        M = np.linalg.inv(np.eye(n) - a * A) - np.eye(n)
        linP[a] = M
    A2 = A @ A
    A3 = A2 @ A
    # gap-only propagation (electrical)
    Wg = gap.copy()
    srg = np.max(np.abs(np.linalg.eigvals(Wg)))
    srg = srg if srg > 0 else 1.0
    Ag = Wg / srg
    Pg = np.linalg.inv(np.eye(n) - 0.6 * Ag) - np.eye(n)
    # NONLINEAR saturating (tanh) propagation: H_{t+1} = tanh(alpha * H_t @ A), H_0 = I.
    # H_T[s,r] = saturating/threshold nonlinear response at r to an impulse at s.
    nlP = {}
    for a in (0.6, 0.9):
        H = np.eye(n)
        for _ in range(5):
            H = np.tanh(a * (H @ A))
        nlP[a] = H
    # generic node degree features
    indeg = (chem > 0).sum(0) + (gap > 0).sum(0)
    outdeg = (chem > 0).sum(1) + (gap > 0).sum(1)
    syn_in = (chem + gap).sum(0)
    syn_out = (chem + gap).sum(1)
    reach1 = (np.abs(A) > 0).astype(float)
    reach2 = (np.abs(A2) > 1e-9).astype(float)
    reach3 = (np.abs(A3) > 1e-9).astype(float)

    feat_names = [
        "linP_a0.3", "linP_a0.6", "linP_a0.9", "abs_linP_a0.9",
        "W_direct_signed", "abs_W_direct", "A2_2hop", "A3_3hop",
        "gap_prop", "nlP_tanh_a0.6", "nlP_tanh_a0.9", "abs_nlP_a0.9",
        "outdeg_s", "indeg_r", "log_syn_out_s", "log_syn_in_r",
        "reach_1hop", "reach_2hop", "reach_3hop",
    ]

    def feat_fn(s, r):
        if s not in idx or r not in idx:
            return np.zeros(len(feat_names), dtype=np.float32)
        i, j = idx[s], idx[r]
        return np.array([
            linP[0.3][i, j], linP[0.6][i, j], linP[0.9][i, j], abs(linP[0.9][i, j]),
            W_sgn[i, j], abs(W_sgn[i, j]), A2[i, j], A3[i, j],
            Pg[i, j], nlP[0.6][i, j], nlP[0.9][i, j], abs(nlP[0.9][i, j]),
            outdeg[i], indeg[j], np.log1p(syn_out[i]), np.log1p(syn_in[j]),
            reach1[i, j], reach2[i, j], reach3[i, j],
        ], dtype=np.float32)

    return feat_fn, feat_names

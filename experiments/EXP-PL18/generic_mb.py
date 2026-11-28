"""EXP-PL18 — COMPETENT GENERIC, matched-class models of the mushroom-body KC->MBON layer.

This is the axis-C null for the META_WHAT_WIRING_BUYS thesis applied to PLASTICITY. The axis-C
null is NOT a scramble/degree null (that is axis A/B); it is a GENERIC COMPETENT MEMBER of the
matched architecture class: a FRESH random sparse KC->MBON associative matrix generated from the
real MB's class statistics, with the SAME frozen plasticity rule and the REAL PAM/PPL1
compartment valence applied on top. Only WHICH KC connects to WHICH MBON is randomised.

THREE builders (one axis-C null + two controls that pin down the interpretation):

  * ``build_generic_competent`` (PRIMARY, the axis-C null). Matches, PER MBON COLUMN:
      - convergence (in-degree = #KC inputs)                 -> exactly
      - the bouton-strength / contact-count DISTRIBUTION     -> drawn WITH REPLACEMENT from that
                                                               column's real nonzero contacts
    and keeps sparsity, E/I (all-excitatory), #compartments, and the REAL PAM/PPL1 valence.
    It RANDOMISES which KC connects to which MBON (and the cross-column KC co-occurrence /
    out-degree pattern). This is a genuinely GENERIC member of the matched class, and a COMPETENT
    competitor: because it matches EACH compartment's own convergence + bouton distribution, the
    frozen magnitude rule's per-instance theta sits correctly for every compartment, so it LEARNS
    competently (correct-sign acquisition) — the fair axis-C comparison.

  * ``build_generic_global`` (CONTROL — an UNDER-MATCHED, INCOMPETENT generic). Matches per-MBON
    convergence + sparsity but draws contacts from the GLOBAL contact marginal (meta §6's literal
    spec). This is NOT competent: the MB's associative compartments have ATYPICAL statistics
    (e.g. MBON-gamma1pedc in-degree ~2100 vs median ~440; tighter, lighter-tailed contacts than
    the global max 96), so a global-marginal draw mis-sets the rule's theta for those compartments
    and the generic LEARNS THE WRONG SIGN on many odors. Included ONLY to show that a naively
    specced generic manufactures a FALSE axis-C "counter" purely by being an incompetent learner —
    the task's explicit warning ("the generic must be COMPETENT").

  * ``build_relabel_scramble`` (CONTROL — the axis-A/B null). Permutes KC identities globally:
    preserves per-column convergence AND per-column contact multiset AND cross-column KC
    co-occurrence, randomising only which specific KC is which. Real-beats-this would be an
    axis-A (routing/localisation) effect the thesis already grants; a tie confirms no routing
    advantage for these functional metrics either.

Read-only consumer of projectv.circuits.plastic_synapse (baseline_gain_weights). Deterministic
in the seed. All matrices are plain numpy contact-count arrays (n_kc x n_mbon).
"""
from __future__ import annotations

import numpy as np

from projectv.circuits.plastic_synapse import baseline_gain_weights


def kc_mbon_class_stats(W_real: np.ndarray) -> dict:
    """Class statistics of a KC->MBON contact matrix (the quantities a generic must match)."""
    W = np.asarray(W_real, dtype=np.float64)
    nz = W[W > 0]
    indeg = (W > 0).sum(axis=0)
    outdeg = (W > 0).sum(axis=1)
    return {
        "n_kc": int(W.shape[0]), "n_mbon": int(W.shape[1]),
        "n_edges": int((W > 0).sum()), "density": float((W > 0).mean()),
        "mbon_indegree_median": int(np.median(indeg)),
        "mbon_indegree_mean": float(indeg.mean()),
        "kc_outdegree_median": int(np.median(outdeg)),
        "kc_outdegree_mean": float(outdeg.mean()),
        "contact_median_nonzero": float(np.median(nz)),
        "contact_mean_nonzero": float(nz.mean()),
        "contact_max": float(nz.max()),
    }


def build_generic_competent(W_real: np.ndarray, seed: int) -> np.ndarray:
    """PRIMARY axis-C null: competent matched-class KC->MBON (per-column convergence + per-column
    bouton distribution matched; which KC is randomised)."""
    W = np.asarray(W_real, dtype=np.float64)
    n_kc, n_mbon = W.shape
    rng = np.random.default_rng(seed)
    G = np.zeros((n_kc, n_mbon), dtype=np.float64)
    for j in range(n_mbon):
        colv = W[:, j][W[:, j] > 0]
        k = colv.size
        if k == 0:
            continue
        rows = rng.choice(n_kc, size=k, replace=False)          # random KCs (matched convergence)
        G[rows, j] = rng.choice(colv, size=k, replace=True)     # draw from THIS column's contacts
    return G


def build_generic_global(W_real: np.ndarray, seed: int) -> np.ndarray:
    """CONTROL (under-matched / incompetent): matched convergence + sparsity, contacts drawn from
    the GLOBAL marginal. Manufactures a false counter by learning the wrong sign on atypical
    compartments."""
    W = np.asarray(W_real, dtype=np.float64)
    n_kc, n_mbon = W.shape
    indeg = (W > 0).sum(axis=0)
    nz_vals = W[W > 0]
    rng = np.random.default_rng(seed)
    G = np.zeros((n_kc, n_mbon), dtype=np.float64)
    for j in range(n_mbon):
        k = int(indeg[j])
        if k == 0:
            continue
        rows = rng.choice(n_kc, size=k, replace=False)
        G[rows, j] = rng.choice(nz_vals, size=k, replace=True)
    return G


def build_relabel_scramble(W_real: np.ndarray, seed: int) -> np.ndarray:
    """CONTROL (axis-A/B null): permute KC identities globally. Preserves per-column convergence,
    per-column contact multiset AND cross-column KC co-occurrence; randomises only which KC."""
    W = np.asarray(W_real, dtype=np.float64)
    rng = np.random.default_rng(seed)
    return W[rng.permutation(W.shape[0]), :].copy()


_BUILDERS = {
    "competent": build_generic_competent,
    "global": build_generic_global,
    "scramble": build_relabel_scramble,
}


def generic_gain_weights(W_real: np.ndarray, seed: int, kind: str = "competent"):
    """(w0, bouton), G for a generic/control instance, via the SAME baseline_gain_weights
    construction PL02 uses on the real matrix. ``kind`` in {competent, global, scramble}."""
    G = _BUILDERS[kind](W_real, seed)
    return baseline_gain_weights(G), G

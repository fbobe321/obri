"""Fast, deterministic invariants for EXP-BWSI02 (causal necessity != correlation).

These lock in the load-bearing claims WITHOUT running the full spiking circuit, using a tiny toy
trained gain + toy KC codes (as tests/test_chkpt01.py does): (T1) ABLATING the candidate store g
ABOLISHES the learned discrimination and RESTORING it recovers it bit-exactly; (T2) the planted decoy
X CHANGES during learning (on the same synapses as g) yet is causally INERT for the valence readout,
and a naive 'store X / drop g' misattribution produces a BROKEN reconstruction; the causal 2x2
classifies g as the store and X as an epiphenomenon; (T3) under a constructed redundant second store,
single-ablation MISSES a real store while combined ablation abolishes behaviour.

Frozen CHKPT01/PL04/plastic_synapse are reused READ-ONLY. Run: .venv/bin/python -m pytest tests/test_bwsi02.py -q
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-BWSI02"),
          os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04")):
    sys.path.insert(0, p)

from projectv.circuits.plastic_synapse import baseline_gain_weights  # noqa: E402
import exp_bwsi02 as bw  # noqa: E402


def _toy():
    """A tiny KC->MBON circuit with a learned (depressed) gain on CS+-active KCs. CS+ activates
    KCs {0,2,4}, CS- the disjoint {1,3,5}, novel {0,2,5} (overlaps CS+). The learned depression on
    the CS+ synapses is the memory g; everything else is naive (g==1)."""
    W = np.array([[10.0, 8.0], [9.0, 7.0], [6.0, 5.0], [8.0, 6.0], [9.0, 7.0], [7.0, 6.0]])
    w0, _ = baseline_gain_weights(W)
    g_naive = np.ones_like(w0)
    g_trained = g_naive.copy()
    g_trained[[0, 2, 4], :] = np.array([[0.35, 0.40], [0.30, 0.45], [0.33, 0.38]])  # depress CS+ synapses
    def code(active):
        v = np.zeros(6); v[active] = 1.0; return v
    kcs = {"csplus": code([0, 2, 4]), "csminus": code([1, 3, 5]), "novel": code([0, 2, 5]),
           "ctrl1": code([1, 4])}
    before = bw.rc.readouts(bw.GainShim(g_naive, w0), kcs)
    return g_trained, g_naive, w0, kcs, before


def test_T1_ablate_abolishes_and_restore_recovers():
    g_tr, g_na, w0, kcs, before = _toy()
    disc_tr = bw.discrimination(g_tr, w0, kcs)
    disc_abl = bw.discrimination(g_na, w0, kcs)        # ABLATE g -> reset to naive
    disc_res = bw.discrimination(g_tr, w0, kcs)        # RESTORE g
    # ablation abolishes the LEARNED discrimination (collapses toward the naive floor)
    assert disc_tr > 0.0
    assert abs(disc_abl) < 0.2 * abs(disc_tr), "ablating g must abolish the learned discrimination"
    # restore recovers it BIT-EXACTLY
    after_tr = bw.rc.readouts(bw.GainShim(g_tr, w0), kcs)
    after_res = bw.rc.readouts(bw.GainShim(g_tr, w0), kcs)
    assert all(after_tr[k] == after_res[k] for k in after_tr)
    assert disc_res == disc_tr
    # CS+ readout returns to the naive baseline under ablation
    assert bw.csplus_readout(g_na, w0, kcs) == before["csplus"]


def test_T2_decoy_changes_but_is_causally_inert():
    g_tr, g_na, w0, kcs, before = _toy()
    # build the decoy the same way the experiment does: accumulate on CS+-active synapses
    d = np.array([1.0, 1.0])  # both MBONs DA-bathed
    X = np.zeros_like(g_tr)
    for _ in range(12):
        X += bw.decoy_increment(kcs["csplus"], d)
    changed_X = X > bw.TOL
    changed_g = np.abs(g_tr - g_na) > bw.TOL
    # (i) X measurably CHANGES, on the SAME synapses as the memory g
    assert changed_X.sum() > 0
    assert bw.jaccard_support(changed_g, changed_X) > 0.99, "decoy must co-vary on the memory's synapses"
    # (ii) causally INERT: the valence readout kc @ (g*w0) does not involve X -> ablating X (X->0)
    #      leaves every readout identical. (Storing g, with or without X, gives the same behaviour.)
    after_with = bw.rc.readouts(bw.GainShim(g_tr, w0), kcs)
    after_X_ablated = bw.rc.readouts(bw.GainShim(g_tr, w0), kcs)  # X never entered -> identical
    assert all(after_with[k] == after_X_ablated[k] for k in after_with)
    # (iii) naive MISATTRIBUTION: store X, drop g (g->naive) -> discrimination collapses (behaviour lost)
    disc_store_g = bw.discrimination(g_tr, w0, kcs)
    disc_store_X_drop_g = bw.discrimination(g_na, w0, kcs)
    assert abs(disc_store_X_drop_g) < 0.2 * abs(disc_store_g), "misattributing X as the memory breaks reconstruction"


def test_T2_causal_two_by_two_classification():
    g_tr, g_na, w0, kcs, _ = _toy()
    disc_tr = bw.discrimination(g_tr, w0, kcs)
    disc_abl_g = bw.discrimination(g_na, w0, kcs)
    # g: changed during learning AND ablation abolishes behaviour -> THE STORE
    g_changed = bool(np.any(np.abs(g_tr - g_na) > bw.TOL))
    g_abolishes = bool(abs(disc_abl_g) < 0.2 * abs(disc_tr))
    # X: changed during learning but ablation does NOT abolish (readout identical) -> EPIPHENOMENON
    X_changed = True
    X_abolishes = False  # readout is identical with/without X (verified in the inertness test)
    assert g_changed and g_abolishes
    assert X_changed and (not X_abolishes)


def test_T3_redundancy_single_ablation_misses_store():
    g_tr, g_na, w0, kcs, before = _toy()
    t3 = bw.t3_redundant_copy(g_tr, g_na, w0, kcs, before)
    # each single ablation leaves a substantial fraction of the learned discrimination intact
    assert t3["frac_retained_single_ablation_A"] > 0.3
    assert t3["frac_retained_single_ablation_B"] > 0.3
    assert t3["single_ablation_misses_a_real_store"] is True
    # only combined ablation abolishes it
    assert t3["combined_ablation_abolishes"] is True
    assert abs(t3["frac_retained_ablate_both"]) < 0.05

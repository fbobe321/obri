"""Fast, deterministic invariants for EXP-BWSI01 (measurement-channel sufficiency ladder B1 +
activation-vs-stored-memory dissociation B3).

Two layers: (1) a tiny toy that exercises the REAL inference functions from exp_bwsi01 to prove the
MECHANISM -- spikes-only (L1) cannot localize the change to the CS+-active synapses and under-recovers
discrimination, while observing the KC CODE (L2) supplies the design matrix and recovers it; and the
info barrier holds (the inferred g_hat is NOT a copy of the latent g_true). (2) invariants locked
against the committed result_bwsi01.json: L1 insufficient, L2 the lowest sufficient rung (beats both
baselines), L3 exact, and the B3 dissociation (keep-g/hide-activation retains, keep-activation/hide-g
loses). Frozen CHKPT01/PL01/PL04/PL18 + plastic_synapse are reused READ-ONLY.

Run: .venv/bin/python -m pytest tests/test_bwsi01.py -q
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXP = os.path.join(ROOT, "experiments", "EXP-BWSI01")
for p in (ROOT, EXP,
          os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18")):
    sys.path.insert(0, p)

import exp_bwsi01 as bw  # noqa: E402

RESULT = os.path.join(EXP, "result_bwsi01.json")


def _toy():
    """6 KCs -> 1 MBON column. CS+ activates {0,2,4}; the memory is a depression on exactly those
    synapses (everything else naive g==1). w0 are heterogeneous baseline efficacies."""
    w0 = np.array([[3.0], [1.0], [2.0], [1.0], [4.0], [2.0]])
    g_true = np.ones_like(w0)
    g_true[[0, 2, 4], :] = np.array([[0.3], [0.4], [0.35]])
    codes = {"csplus": _c([0, 2, 4]), "csminus": _c([1, 3, 5]), "novel": _c([0, 2, 5])}
    return w0, g_true, codes


def _c(active):
    v = np.zeros(6)
    v[active] = 1.0
    return v


def test_mechanism_L1_underlocalizes_L2_recovers_and_barrier_holds():
    w0, g_true, codes = _toy()
    probe = ["csplus", "csminus", "novel"]
    obs = bw.observe(g_true, w0, codes, probe)
    shape = g_true.shape

    g_L1 = bw.infer_L1(obs, w0, shape)
    g_L2 = bw.infer_L2(obs, w0, shape)

    # Info barrier: the inference must NOT be a copy of the latent memory.
    assert not np.allclose(g_L1, g_true)
    assert not np.allclose(g_L2, g_true)

    # L1 (spikes only) cannot localize to the CS+ synapses -> it cannot reproduce the CS+ vs CS-
    # readout split; L2 (with the KC code) recovers the effective CS+ readout far better.
    def readout(g, k):
        return float((codes[k][:, None] * (g * w0)).sum())
    true_split = readout(g_true, "csminus") - readout(g_true, "csplus")
    l1_split = readout(g_L1, "csminus") - readout(g_L1, "csplus")
    l2_split = readout(g_L2, "csminus") - readout(g_L2, "csplus")
    assert true_split > 0  # CS+ depressed below CS-
    # L2 reconstructs the CS+/CS- split much better than L1 (L1 forced toward uniform scaling).
    assert abs(l2_split - true_split) < abs(l1_split - true_split)


def test_committed_result_invariants():
    with open(RESULT) as f:
        d = json.load(f)
    lad = d["B1_measurement_ladder"]

    # L1 spikes-only is INSUFFICIENT and beats neither baseline.
    assert lad["L1_spikes"]["SUFFICIENT"] is False
    assert lad["L1_spikes"]["beats_no_observation_baseline"] is False
    assert lad["L1_spikes"]["beats_random_reinit_baseline"] is False

    # L2 (spikes + KC code) is the LOWEST sufficient rung and beats both baselines.
    assert d["B1_lowest_sufficient_rung"] == "L2_spikes_code"
    assert d["B1_insufficient_rungs"] == ["L1_spikes"]
    assert lad["L2_spikes_code"]["SUFFICIENT"] is True
    assert lad["L2_spikes_code"]["beats_no_observation_baseline"] is True
    assert lad["L2_spikes_code"]["beats_random_reinit_baseline"] is True
    assert lad["L2_spikes_code"]["retained_csplus_frac_vs_full"]["mean"] > 0.85

    # L3 paired-stim recovers the readout essentially exactly.
    assert lad["L3_paired_stim"]["retained_csplus_frac_vs_full"]["mean"] > 0.98
    for rung in ("L3_paired_stim", "L4_ca_release", "L5_structure"):
        assert lad[rung]["SUFFICIENT"] is True

    # B3 dissociation: memory lives in the silent-persistent synaptic state.
    b3 = d["B3_activation_vs_stored_memory"]
    assert b3["arm_a_keep_persistent_g_hide_activation"]["behaviour_retained"] is True
    assert b3["arm_b_keep_activation_hide_persistent_g"]["behaviour_lost"] is True

    assert d["status"] == "completed"

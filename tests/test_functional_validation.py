"""Tests for the functional-behaviour validation battery (PRD v1.4 EXP-NF01)."""

import numpy as np

from projectv.validation import functional as fn


def test_first_spike_latency():
    # spikes at 0.12, 0.20 s; onset 0.1 s -> latency 20 ms
    assert abs(fn.first_spike_latency_s([0.12, 0.20], onset_s=0.1) - 0.02) < 1e-9
    assert fn.first_spike_latency_s([], onset_s=0.1) is None
    # spikes only before onset -> no spike after onset
    assert fn.first_spike_latency_s([0.05], onset_s=0.1) is None


def test_isi_adaptation_sign():
    # ISIs growing (10,20,40 ms) -> adapting (positive index)
    adapting = [0.0, 0.010, 0.030, 0.070]
    assert fn.isi_adaptation_index(adapting) > 0
    # ISIs shrinking -> accelerating (negative)
    accel = [0.0, 0.070, 0.100, 0.110]
    assert fn.isi_adaptation_index(accel) < 0
    # too few spikes
    assert fn.isi_adaptation_index([0.0, 0.01]) is None


def test_firing_decision():
    bio = [True, True, False, False]
    mod = [True, False, False, True]
    d = fn.firing_decision(bio, mod)
    assert d["n"] == 4 and d["tp"] == 1 and d["tn"] == 1
    assert d["fp"] == 1 and d["fn"] == 1
    assert abs(d["accuracy"] - 0.5) < 1e-9
    perfect = fn.firing_decision(bio, bio)
    assert perfect["accuracy"] == 1.0


def test_fi_monotonicity():
    amps = [0, 50, 100, 150, 200]
    rising = [0, 2, 5, 9, 14]
    m = fn.fi_monotonicity(amps, rising)
    assert m["spearman"] > 0.99
    assert m["frac_nondecreasing"] == 1.0
    # non-monotone input lowers the monotone fraction
    noisy = [0, 5, 2, 9, 7]
    assert fn.fi_monotonicity(amps, noisy)["frac_nondecreasing"] < 1.0
    assert fn.fi_monotonicity([0, 50], [0, 1]) is None       # too few


def test_repeatability_ceiling_identical_vs_jittered():
    rate = 10000.0
    base = np.array([1000, 2000, 3000, 4000])      # identical spike indices
    identical = fn.repeatability_ceiling([base, base.copy(), base.copy()], rate)
    assert identical["n_repeats"] == 3
    assert identical["mean_pairwise_gamma"] > 0.99      # perfectly reproducible
    assert identical["count_cv"] == 0.0

    # jittered + variable count -> lower gamma, nonzero CV
    jit = [np.array([1000, 2000, 3000, 4000]),
           np.array([1050, 2100, 2950]),             # one fewer, shifted
           np.array([980, 2200, 3100, 4200, 5000])]  # one more
    j = fn.repeatability_ceiling(jit, rate)
    assert j["mean_pairwise_gamma"] < identical["mean_pairwise_gamma"]
    assert j["count_cv"] > 0.0
    assert fn.repeatability_ceiling([base], rate) is None    # needs >=2


def test_baselines():
    assert fn.baseline_no_spike([10, 20, 30]) == [0, 0, 0]
    # nearest-amplitude memorization
    pred = fn.baseline_nearest_amp([0, 100, 200], [0, 5, 12], [90, 210])
    assert pred == [5.0, 12.0]

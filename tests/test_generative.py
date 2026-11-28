"""Tests for the generative neural-dynamics + hemodynamics modules (PRD v1.7)."""
import numpy as np

from projectv.generative.hemodynamics import (
    BalloonParams, balloon_windkessel, canonical_hrf, convolve_bold,
    hrf_gain, integrated_response)
from projectv.generative.neural_mass import WilsonCowanNetwork, WilsonCowanParams
from projectv.generative.spiking import (
    SpikingPopulationNetwork, build_ei_network)


# ---------------- hemodynamics ----------------
def test_canonical_hrf_unit_sum_and_shape():
    h = canonical_hrf(tr=1.0)
    assert abs(h.sum() - 1.0) < 1e-9
    assert h.argmax() in range(4, 8)          # peak near ~5-6 s
    assert (h < 0).any()                      # has a post-stimulus undershoot


def test_convolve_bold_length_and_causality():
    neural = np.zeros(40)
    neural[5] = 1.0
    bold = convolve_bold(neural, tr=1.0)
    assert bold.shape == neural.shape
    assert np.allclose(bold[:5], 0.0)         # causal: nothing before the impulse
    assert bold[6:12].max() > 0               # response follows


def test_balloon_boxcar_response_positive_and_returns():
    dt = 0.05
    n = int(40 / dt)
    z = np.zeros(n)
    z[int(2 / dt):int(6 / dt)] = 1.0          # 4 s stimulus box
    bold = balloon_windkessel(z, dt, BalloonParams())
    peak_i = bold.argmax()
    assert bold[peak_i] > 0.1                 # clear positive BOLD (%-change)
    assert 3.0 < peak_i * dt < 12.0           # peak within physiological window
    assert abs(bold[-1]) < 0.5 * bold[peak_i] # relaxes back toward baseline


def test_integrated_response_is_fixed_linear_gain():
    g = hrf_gain()
    x = np.array([0.0, 1.0, 2.5])
    assert np.allclose(integrated_response(x, g), g * x)


# ---------------- Wilson-Cowan M1 ----------------
def test_wilson_cowan_stable_bounded():
    net = WilsonCowanNetwork(4, seed=1)
    out = net.run(500.0, 0.1, noise=0.0)
    assert np.isfinite(out["E"]).all() and np.isfinite(out["I"]).all()
    assert out["E"].min() >= 0.0 and out["E"].max() <= 0.999
    assert out["I"].min() >= 0.0 and out["I"].max() <= 0.999


def test_wilson_cowan_responds_to_drive():
    net = WilsonCowanNetwork(1, seed=0)
    base = net.run(400.0, 0.1)["E"][-50:].mean()
    net.reset()
    driven = net.run(400.0, 0.1, drive_E_fn=lambda t: 4.0)["E"][-50:].mean()
    assert driven > base + 0.3                # supra-threshold drive raises E activity


def test_wilson_cowan_checkpoint_restore_reproducible():
    net = WilsonCowanNetwork(3, seed=2)
    net.run(100.0, 0.1, drive_E_fn=lambda t: 0.5)
    cp = net.checkpoint()
    a = net.run(100.0, 0.1, drive_E_fn=lambda t: 0.3)["E"]
    net.restore(cp)
    b = net.run(100.0, 0.1, drive_E_fn=lambda t: 0.3)["E"]
    assert np.allclose(a, b)                   # deterministic replay from checkpoint


def test_wilson_cowan_coupling_changes_dynamics():
    C = np.array([[0, 1.0], [1.0, 0]])
    drive = lambda t: np.array([8.0, 0.0])    # region 0 driven, region 1 silent
    iso = WilsonCowanNetwork(2, coupling=C, params=WilsonCowanParams(G=0.0), seed=0)
    r_iso = iso.run(300.0, 0.1, drive_E_fn=drive)["E"]
    cou = WilsonCowanNetwork(2, coupling=C, params=WilsonCowanParams(G=1.5), seed=0)
    r_cou = cou.run(300.0, 0.1, drive_E_fn=drive)["E"]
    # region 1 (undriven) picks up activity via long-range coupling only
    assert r_cou[-50:, 1].mean() > r_iso[-50:, 1].mean() + 0.005


# ---------------- Spiking M2 ----------------
def _spk(g=5.0, J=0.3, seed=1):
    W, pop, exc = build_ei_network(400, 100, 3, p_conn=0.1, J=J, g=g, seed=seed)
    return SpikingPopulationNetwork(W, pop, exc, seed=seed)


def test_dale_law_weight_signs():
    W, pop, exc = build_ei_network(400, 100, 3, J=0.3, g=5.0, seed=0)
    # every excitatory presyn column >= 0; every inhibitory presyn column <= 0
    assert (W[:, exc] >= 0).all()
    assert (W[:, ~exc] <= 0).all()


def test_spiking_silent_below_threshold():
    net = _spk()
    out = net.run(300.0, 0.1, drive_fn=lambda t: __import__("numpy").full(net.N, 5.0),
                  noise=0.0)
    assert out["mean_rate_hz"] < 0.5          # sub-threshold drive -> ~silent


def test_spiking_fires_and_bounded():
    net = _spk()
    out = net.run(400.0, 0.1, drive_fn=lambda t: __import__("numpy").full(net.N, 16.0),
                  noise=4.0)
    assert 2.0 < out["mean_rate_hz"] < 80.0   # plausible, not runaway
    assert np.isfinite(out["rate_hz"]).all()
    assert np.isfinite(net.V).all()


def test_spiking_selective_stimulus():
    net = _spk()

    def drive(t):
        I = np.full(net.N, 16.0)
        if t >= 150:
            I[net.pop_ids == 0] += 6.0
        return I

    out = net.run(400.0, 0.1, drive_fn=drive, noise=4.0)
    t, r = out["t_ms"], out["rate_hz"]
    pre, stim = r[t < 150].mean(0), r[t >= 150].mean(0)
    d = stim - pre
    assert d[0] > 3.0                          # driven population rises
    assert d[0] > 2 * np.abs(d[1:]).max()      # and far more than the others


def test_spiking_checkpoint_restore_reproducible():
    net = _spk()
    net.run(100.0, 0.1, drive_fn=lambda t: np.full(net.N, 16.0), noise=3.0)
    cp = net.checkpoint()
    a = net.run(100.0, 0.1, drive_fn=lambda t: np.full(net.N, 16.0), noise=0.0)
    net.restore(cp)
    b = net.run(100.0, 0.1, drive_fn=lambda t: np.full(net.N, 16.0), noise=0.0)
    assert np.allclose(a["rate_hz"], b["rate_hz"])


# ---------------- GN06 dynamical properties ----------------
def test_autonomous_persistence_and_recovery():
    W, pop, exc = build_ei_network(400, 100, 3, J=0.3, g=5.0, seed=1)
    net = SpikingPopulationNetwork(W, pop, exc, seed=1)
    bg = lambda t: np.full(net.N, 16.0)
    out = net.run(2000.0, 0.1, drive_fn=bg, noise=4.0, rate_bin_ms=250.0)
    r = out["rate_hz"].mean(1)
    assert np.isfinite(r).all()
    assert r[-4:].mean() < 60 and r[-4:].mean() > 1      # bounded, not dead/runaway
    assert r[2:].std() < 0.4 * r[2:].mean()              # stationary (no drift/blowup)


def test_perturbation_relaxes_to_baseline():
    W, pop, exc = build_ei_network(400, 100, 3, J=0.3, g=5.0, seed=1)
    net = SpikingPopulationNetwork(W, pop, exc, seed=1)

    def pulse(t):
        I = np.full(net.N, 16.0)
        if 500 <= t < 600:
            I[net.pop_ids == 0] += 12.0
        return I

    out = net.run(1500.0, 0.1, drive_fn=pulse, noise=4.0, rate_bin_ms=50.0)
    t, rr = out["t_ms"], out["rate_hz"][:, 0]
    base = rr[t < 500].mean()
    peak = rr[(t >= 500) & (t < 650)].max()
    late = rr[t >= 900].mean()
    assert peak > base + 5                                # pulse drives a clear response
    assert abs(late - base) < 0.4 * (peak - base)        # relaxes back toward baseline

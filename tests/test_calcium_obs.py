"""Unit tests for the spike->GCaMP6f calcium forward model (EXP-FLY08).

Checks (PRD §22 honesty): a spike train in -> a plausible transient out; the configured
GCaMP6f decay time constant is recovered from the output; sampling is at the real 1.88 Hz
functional rate; the transform is monotonic and saturating (no hidden free knobs).
"""
import numpy as np
import pytest

from projectv.living.calcium_obs import (
    DANDI_000727_RATE_HZ,
    GCaMP6fParams,
    autocorr_timescale,
    calcium_kernel,
    estimate_decay_tau,
    population_to_regional_calcium,
    spikes_to_calcium,
)


def test_rate_matches_dandi():
    assert abs(DANDI_000727_RATE_HZ - 1.88) < 0.01
    p = GCaMP6fParams()
    assert p.frame_rate == DANDI_000727_RATE_HZ


def test_kernel_shape_fast_rise_slow_decay():
    p = GCaMP6fParams()
    h = calcium_kernel(p)
    assert np.isclose(h.max(), 1.0)
    peak_idx = int(np.argmax(h))
    # rise is fast: peak reached well within a few tau_on
    assert peak_idx * p.sim_dt < 5 * p.tau_on
    # decays monotonically after the peak
    assert np.all(np.diff(h[peak_idx:]) <= 1e-12)


def test_single_spike_produces_transient():
    p = GCaMP6fParams()
    ft, f = spikes_to_calcium([1.0], duration=12.0, params=p)
    assert len(ft) == pytest.approx(12.0 * p.frame_rate, abs=1)
    # baseline strictly before the spike, a rise after it, and return toward baseline
    base = f[ft < 0.5]
    assert np.allclose(base, p.f_baseline, atol=1e-6)
    assert f.max() > p.f_baseline * 1.05          # a real transient
    assert f[-1] < f.max()                         # decays back down


def test_decay_tau_recovered_in_linear_regime():
    # small signal (single spike, high Kd) stays in the ~linear Hill regime, so the output
    # decay reflects tau_off. Use a fine output rate to resolve the decay for the fit.
    p = GCaMP6fParams(hill_kd=1e6, df_f_max=1e6, frame_rate=50.0)
    ft, f = spikes_to_calcium([0.5], duration=5.0, params=p)
    tau = estimate_decay_tau(ft, f)
    assert tau == pytest.approx(p.tau_off, rel=0.15)


def test_monotonic_in_spike_count():
    p = GCaMP6fParams()
    peaks = []
    for nsp in (1, 5, 20, 100):
        sts = list(np.linspace(1.0, 1.2, nsp))
        _, f = spikes_to_calcium(sts, duration=12.0, params=p)
        peaks.append(f.max())
    assert all(b >= a for a, b in zip(peaks, peaks[1:]))   # more spikes -> >= response


def test_saturation_bounded():
    p = GCaMP6fParams()
    sts = list(np.linspace(1.0, 2.0, 5000))                # extreme drive
    _, f = spikes_to_calcium(sts, duration=12.0, params=p)
    ceiling = p.f_baseline * (1.0 + p.df_f_max)
    assert f.max() <= ceiling + 1e-6                        # cannot exceed saturation
    assert f.max() > p.f_baseline * (1.0 + 0.5 * p.df_f_max)  # but is driven high


def test_no_spikes_is_baseline():
    p = GCaMP6fParams()
    _, f = spikes_to_calcium([], duration=10.0, params=p)
    assert np.allclose(f, p.f_baseline)


def test_regional_aggregation():
    p = GCaMP6fParams()
    spikes = {"a": [0.5, 0.6], "b": [1.0], "c": [2.0, 2.1, 2.2]}
    region = {"a": "R1", "b": "R1", "c": "R2"}
    regions, ft, F = population_to_regional_calcium(spikes, region, duration=10.0, params=p)
    assert regions == ["R1", "R2"]
    assert F.shape[0] == 2 and F.shape[1] == len(ft)
    assert F.max() > p.f_baseline                           # activity present


def test_autocorr_timescale_orders():
    # a GCaMP-filtered impulse train should have a longer autocorr timescale than white noise
    p = GCaMP6fParams(frame_rate=20.0)
    rng = np.random.default_rng(0)
    sts = list(np.sort(rng.uniform(0, 30, 40)))
    _, f = spikes_to_calcium(sts, duration=30.0, params=p)
    tau_sig = autocorr_timescale(f, p.frame_rate)
    tau_noise = autocorr_timescale(rng.standard_normal(len(f)), p.frame_rate)
    assert tau_sig > tau_noise
    assert np.isfinite(tau_sig)

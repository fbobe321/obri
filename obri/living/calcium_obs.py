"""Spike -> GCaMP6f calcium FORWARD observation model (OBRI PRD v2.0, EXP-FLY08).

Converts simulated neuron spike trains into *predicted* GCaMP6f fluorescence, so that a
connectome-based spiking model (external/shiu LIF) can be compared to real two-photon calcium
recordings (DANDI 000727) in the recordings' own observable units, at the recordings' own
sampling rate.

Design principles (PRD §4.4, §22 -- honesty):
  * This is a FORWARD model only: spikes -> fluorescence. It is a documented, monotonic,
    parameter-fixed transform of GCaMP6f biophysics. It is NEVER fit to the target recording
    and contains no free knobs tuned to reduce neural-model error -- so any mismatch between
    predicted and observed calcium reflects the *neural model* (or inter-individual / condition
    differences), not a laundered transform.
  * Kinetics: fast rise + exponential decay on the order of a few hundred ms (GCaMP6f),
    implemented as a causal double-exponential kernel convolved with the spike train.
  * Nonlinearity: a saturating Hill function on accumulated calcium (indicators saturate at
    high firing) + a resting baseline F0.
  * Sampling: the continuous fluorescence is integrated and sampled at the REAL functional
    volumetric rate (1.88 Hz, ~0.53 s/volume; DANDI 000727 imaging_rate=1.8797 Hz) -- a sensor
    integrate-and-sample, not point sampling -- so temporal filtering by the indicator AND by
    the slow volumetric acquisition are both represented.

Indicator parameters (documented, GCaMP6f):
  Chen et al., Nature 2013 ("Ultrasensitive fluorescent proteins for imaging neuronal
  activity") report GCaMP6f single-AP kinetics with a fast rise (time-to-peak ~45-80 ms) and a
  half-decay on the order of ~0.14-0.20 s; in-vivo fly whole-brain GCaMP6f effective decay is
  commonly in the few-hundred-ms range. Defaults below (tau_on=0.07 s, tau_off=0.29 s =>
  half-decay ~0.20 s) sit in that documented regime. Hill Kd/n set GCaMP6f's supralinear-then-
  saturating response (Chen 2013 Fig. 3). All are overridable; none are fit to DANDI data.

Evidence label for anything built on this module: the forward model itself is
`synthetic_validation` (its kinetics are validated against documented GCaMP6f biophysics and in
unit tests); a comparison of its output to DANDI recordings is at best a
`held-out biological prediction` at REGIONAL (R1-R2) resolution -- different fly, voxel data,
never per-neuron or same-individual.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

import numpy as np

# Real functional volumetric rate of DANDI 000727 (measured from the NWB imaging_plane).
DANDI_000727_RATE_HZ = 1.8797146533005422


@dataclass(frozen=True)
class GCaMP6fParams:
    """Fixed, documented GCaMP6f forward-model parameters (NOT fit to recordings)."""

    tau_on: float = 0.07          # s, fast rise time constant (GCaMP6f, Chen 2013)
    tau_off: float = 0.29         # s, decay time constant (half-decay ~0.20 s)
    hill_kd: float = 8.0          # saturation midpoint, in units of accumulated kernel area
    hill_n: float = 1.0           # Hill coefficient (1.0 = Michaelis-Menten saturation)
    df_f_max: float = 6.0         # max dF/F0 at saturation (GCaMP6f large dynamic range)
    f_baseline: float = 1.0       # resting fluorescence F0 (arbitrary units)
    sim_dt: float = 0.005         # s, fine integration step for the continuous signal
    frame_rate: float = DANDI_000727_RATE_HZ  # Hz, output sampling (real acquisition rate)

    def __post_init__(self):
        for name in ("tau_on", "tau_off", "sim_dt", "frame_rate", "hill_kd"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be > 0")
        if self.tau_off <= self.tau_on:
            raise ValueError("tau_off (decay) must exceed tau_on (rise) for a GCaMP-like kernel")


def calcium_kernel(params: GCaMP6fParams, dt: float | None = None,
                   span_tau: float = 8.0) -> np.ndarray:
    """Causal, unit-peak double-exponential GCaMP6f response kernel sampled at `dt`.

    h(t) = (exp(-t/tau_off) - exp(-t/tau_on)), t>=0, normalized so max(h)=1.
    Fast rise (tau_on), slow decay (tau_off). Length covers span_tau * tau_off.
    """
    dt = params.sim_dt if dt is None else dt
    n = int(np.ceil(span_tau * params.tau_off / dt))
    t = np.arange(n) * dt
    h = np.exp(-t / params.tau_off) - np.exp(-t / params.tau_on)
    peak = h.max()
    if peak <= 0:
        raise ValueError("degenerate kernel")
    return h / peak


def _spike_train_to_fine(spike_times: Sequence[float], duration: float,
                         dt: float, t0: float = 0.0) -> np.ndarray:
    """Bin spike times into a fine 0/1(+) count vector of length ceil(duration/dt)."""
    n = int(np.ceil(duration / dt))
    counts = np.zeros(n, dtype=np.float64)
    if len(spike_times):
        idx = np.floor((np.asarray(spike_times, dtype=np.float64) - t0) / dt).astype(np.int64)
        idx = idx[(idx >= 0) & (idx < n)]
        np.add.at(counts, idx, 1.0)
    return counts


def _saturate(c: np.ndarray, params: GCaMP6fParams) -> np.ndarray:
    """Hill saturation of accumulated calcium -> dF/F0 (monotonic, bounded by df_f_max)."""
    cn = np.power(np.maximum(c, 0.0), params.hill_n)
    kd = params.hill_kd ** params.hill_n
    return params.df_f_max * cn / (cn + kd)


def _resample_integrate(fine: np.ndarray, sim_dt: float, frame_rate: float) -> np.ndarray:
    """Integrate-and-sample the fine signal into frames at `frame_rate` (sensor-like)."""
    frame_dt = 1.0 / frame_rate
    step = frame_dt / sim_dt
    n_frames = int(np.floor(len(fine) * sim_dt * frame_rate))
    if n_frames <= 0:
        return np.zeros(0)
    out = np.empty(n_frames)
    for k in range(n_frames):
        a = int(round(k * step))
        b = int(round((k + 1) * step))
        b = min(max(b, a + 1), len(fine))
        out[k] = fine[a:b].mean()
    return out


def spikes_to_calcium(spike_times: Sequence[float], duration: float,
                      params: GCaMP6fParams | None = None, t0: float = 0.0,
                      return_fine: bool = False):
    """Forward model a single unit's spike train -> predicted GCaMP6f fluorescence.

    Returns (frame_times, fluorescence) sampled at params.frame_rate, where
    fluorescence = f_baseline * (1 + dF/F0) and dF/F0 is the saturated, kinetically filtered
    response. With return_fine=True also returns (fine_times, fine_fluorescence) at sim_dt.
    """
    p = params or GCaMP6fParams()
    counts = _spike_train_to_fine(spike_times, duration, p.sim_dt, t0)
    kernel = calcium_kernel(p)
    c = np.convolve(counts, kernel)[:len(counts)]        # accumulated calcium proxy
    dff_fine = _saturate(c, p)
    f_fine = p.f_baseline * (1.0 + dff_fine)
    f_frames = _resample_integrate(f_fine, p.sim_dt, p.frame_rate)
    frame_times = (np.arange(len(f_frames)) + 0.5) / p.frame_rate + t0
    if return_fine:
        fine_times = np.arange(len(f_fine)) * p.sim_dt + t0
        return frame_times, f_frames, fine_times, f_fine
    return frame_times, f_frames


def population_to_regional_calcium(
    spikes_by_unit: Mapping[object, Sequence[float]],
    region_of: Mapping[object, object],
    duration: float,
    params: GCaMP6fParams | None = None,
    t0: float = 0.0,
):
    """Aggregate per-unit spikes -> per-region predicted GCaMP6f calcium time series.

    spikes_by_unit : {unit_id: [spike_times,...]}
    region_of      : {unit_id: region_label}
    Returns (regions, frame_times, F) with F of shape (n_regions, n_frames). Per region, the
    forward model is applied to the region's POOLED spike train (summed calcium of its units),
    matching how a voxel integrates many somata/neurites -- then the regional nonlinearity +
    acquisition sampling are applied once. Regions with no mapped units are included as zeros.
    """
    p = params or GCaMP6fParams()
    pooled: dict[object, list[float]] = {}
    for uid, sts in spikes_by_unit.items():
        reg = region_of.get(uid)
        if reg is None:
            continue
        pooled.setdefault(reg, []).extend(sts)
    regions = sorted(pooled.keys(), key=str)
    rows = []
    frame_times = None
    for reg in regions:
        ft, f = spikes_to_calcium(pooled[reg], duration, p, t0)
        frame_times = ft
        rows.append(f)
    if frame_times is None:
        return regions, np.zeros(0), np.zeros((0, 0))
    return regions, frame_times, np.vstack(rows)


def estimate_decay_tau(times: np.ndarray, signal: np.ndarray) -> float:
    """Estimate a single-exponential decay time constant from the falling phase of `signal`.

    Fits log(signal - min) vs time after the peak. Used to confirm the forward model recovers
    the configured GCaMP6f decay (unit test) and to characterize real traces.
    """
    times = np.asarray(times, dtype=float)
    signal = np.asarray(signal, dtype=float)
    k0 = int(np.argmax(signal))
    t = times[k0:]
    y = signal[k0:]
    base = y.min()
    y = y - base
    mask = y > (0.02 * y.max()) if y.max() > 0 else np.zeros_like(y, bool)
    if mask.sum() < 3:
        return float("nan")
    tt = t[mask] - t[mask][0]
    ly = np.log(y[mask])
    slope = np.polyfit(tt, ly, 1)[0]
    if slope >= 0:
        return float("nan")
    return float(-1.0 / slope)


def autocorr_timescale(signal: np.ndarray, frame_rate: float,
                       max_lag: int | None = None) -> float:
    """Decay timescale (s) of the temporal autocorrelation: lag where ACF falls to 1/e.

    A registration-free summary of calcium temporal filtering -- comparable between predicted
    and observed traces sampled at the same rate. Linear-interpolated crossing of 1/e.
    """
    x = np.asarray(signal, dtype=float)
    x = x - x.mean()
    if x.std() == 0 or len(x) < 3:
        return float("nan")
    n = len(x)
    max_lag = max_lag or (n - 1)
    full = np.correlate(x, x, mode="full")
    acf = full[n - 1: n + max_lag] / full[n - 1]
    thr = 1.0 / np.e
    for lag in range(1, len(acf)):
        if acf[lag] <= thr:
            a0, a1 = acf[lag - 1], acf[lag]
            frac = (a0 - thr) / (a0 - a1) if a0 != a1 else 0.0
            return (lag - 1 + frac) / frame_rate
    return float((len(acf) - 1) / frame_rate)

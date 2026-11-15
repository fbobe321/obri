#!/usr/bin/env python3
"""EXP-SYNTH-EPG3 - SYNTHETIC SELF-MOTION / PATH-INTEGRATION task (connectome-INDEPENDENT).

================================  WHAT THIS IS  ================================
The EPG arc (NEWDATA02, SYNTH-EPG, SYNTH-EPG2) converged on a CUE-TRACKING negative: when the
EPG bump just follows the instantaneous visual cue, no connectome routing out-predicts a generic
LOW-PASS of the cue -- because the cue IS the answer. SYNTH-EPG2 named the untested regime where a
ring attractor SHOULD matter: PATH INTEGRATION -- maintaining heading when the target DIVERGES from
the instantaneous cue (darkness / self-motion), where there is no cue to smooth.

This module builds that regime as a fully synthetic, KNOWN-ground-truth self-motion task. NOTHING
here is a biological claim; evidence label = `synthetic_validation` / `in-silico`.

CIRCULARITY FIREWALL (load-bearing):
  * The TRUE heading h(t) is a pure INTEGRAL of a synthetic angular velocity omega(t):
        h(t) = wrap( sum_{s<=t} omega(s) * dt )
    It is defined with NO reference to the connectome, to any ring attractor, or to any model under
    test. It is the connectome-INDEPENDENT ground truth the EPG bump must track.
  * The visual cue c(t) = h(t) + sensory noise is PRESENT only in LIGHT epochs; during DARKNESS
    epochs it is absent (NaN). In darkness the ONLY way to know h is to integrate self-motion.
  * Optional CUE-CONFLICT epochs: in light, the cue is offset from the true heading (a lying cue).
  * The self-motion observation omega_obs(t) = omega(t) + proprioceptive noise is available ALWAYS
    (it is the efference/proprioceptive angular-velocity signal the PEN neurons integrate). This is
    the ONLY signal that carries heading in darkness.

So the target DIVERGES from the instantaneous cue (genuine path integration, not cue tracking), and
any predictor that only smooths the cue MUST fail in darkness. No external data; pure numpy.
"""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np

RATE = 9.18                 # Hz (shared with the EPG arc; frame dt = 1/RATE s)
DT = 1.0 / RATE


def make_angular_velocity(T, rng):
    """Synthetic self-motion angular velocity omega(t) in rad/s: OU drift + intermittent fast
    rotation bouts + rare sharp saccade-like turns. Connectome-independent self-motion."""
    v = np.zeros(T)                                   # rad/frame
    theta = 0.15                                      # OU mean reversion
    for t in range(1, T):
        v[t] = (1 - theta) * v[t - 1] + rng.normal(0, 0.025)
    n_bout = max(4, T // 300)
    for _ in range(n_bout):
        s = rng.integers(0, T - 50)
        L = rng.integers(15, 45)
        amp = rng.uniform(0.12, 0.30) * (1 if rng.random() < 0.5 else -1)   # sustained turn
        v[s:s + L] += amp
    n_sacc = max(2, T // 800)
    for _ in range(n_sacc):
        j = rng.integers(5, T - 2)
        v[j] += rng.uniform(0.5, 1.0) * (1 if rng.random() < 0.5 else -1)
    return v * RATE                                   # rad/s


def make_light_schedule(T, rng, p_light=0.45, min_dark=40, max_dark=280,
                        min_light=25, max_light=70):
    """Alternating LIGHT / DARKNESS epochs. Always begin with a light epoch (the bump is anchored
    to the cue before the first darkness), then alternate. Darkness epochs are long enough for
    integration error to accumulate meaningfully (~4-30 s). Returns boolean `light` (T,)."""
    light = np.zeros(T, bool)
    t = 0
    is_light = True
    # guarantee an initial light anchor
    L0 = rng.integers(min_light, max_light + 1)
    light[:L0] = True
    t = L0
    is_light = False
    while t < T:
        if is_light:
            L = rng.integers(min_light, max_light + 1)
            light[t:t + L] = True
        else:
            L = rng.integers(min_dark, max_dark + 1)
            # dark -> leave False
        t += L
        is_light = not is_light
    return light


def make_trajectory(seed, T=3000, cue_noise_deg=6.0, omega_noise_frac=0.12,
                    conflict=False, conflict_deg=40.0, conflict_frac=0.35):
    """One synthetic self-motion trajectory with known ground-truth heading.

    Returns dict:
      omega_true : rad/s true angular velocity
      omega_obs  : rad/s observed self-motion (proprioceptive noise; available ALWAYS)
      h          : wrapped TRUE heading = integral of omega_true (connectome-independent TARGET)
      cue        : wrapped visual cue = h + sensory noise in LIGHT, NaN in DARKNESS
      light,dark : boolean epoch masks
      conflict_mask : light frames where the cue LIES (cue = h + conflict offset)
    """
    rng = np.random.default_rng(seed)
    omega = make_angular_velocity(T, rng)
    h = np.angle(np.exp(1j * np.cumsum(omega * DT)))             # TRUE heading (omega integral)
    light = make_light_schedule(T, rng)
    dark = ~light

    # observed self-motion: proprioceptive noise scaled to the velocity dynamic range (always on)
    sig_om = max(np.std(omega), 1e-6)
    omega_obs = omega + rng.normal(0, omega_noise_frac * sig_om, T)

    # visual cue: true heading + sensory noise, only in light; NaN in darkness
    cue = h + np.deg2rad(cue_noise_deg) * rng.standard_normal(T)
    conflict_mask = np.zeros(T, bool)
    if conflict:
        # pick contiguous light runs and, in a fraction of them, offset the cue (a lying cue)
        edges = np.diff(np.concatenate([[0], light.astype(int), [0]]))
        starts = np.where(edges == 1)[0]
        ends = np.where(edges == -1)[0]
        for s, e in zip(starts, ends):
            if rng.random() < conflict_frac and e - s >= 10:
                off = np.deg2rad(conflict_deg) * (1 if rng.random() < 0.5 else -1)
                cue[s:e] = cue[s:e] + off
                conflict_mask[s:e] = True
    cue = np.angle(np.exp(1j * cue))
    cue[dark] = np.nan

    return dict(omega_true=omega, omega_obs=omega_obs, h=h, cue=cue,
                light=light, dark=dark, conflict_mask=conflict_mask, T=T)


if __name__ == "__main__":
    tr = make_trajectory(0)
    print("T", tr["T"], "dark frac", round(tr["dark"].mean(), 2),
          "n dark epochs", int(np.sum(np.diff(tr["dark"].astype(int)) == 1)))
    # a cue-only predictor (hold last cue in darkness) vs true heading, in darkness
    cue = tr["cue"].copy()
    last = np.nan
    held = np.empty_like(cue)
    for t in range(len(cue)):
        if np.isfinite(cue[t]):
            last = cue[t]
        held[t] = last
    d = tr["dark"] & np.isfinite(held)
    mae = np.rad2deg(np.mean(np.abs(np.angle(np.exp(1j * (held[d] - tr["h"][d]))))))
    print("hold-last-cue darkness MAE (deg):", round(float(mae), 1), "(chance ~90)")

"""Short-term-plasticity release models of increasing chemistry (for EXP-VF01).

A controlled ladder used to ask: does modelling neurochemistry improve
prediction of real biological synaptic behaviour under held-out conditions?

  * fixed     — electrical-only: every pulse releases the same amount (no STP).
                0 short-term-plasticity parameters. Predicts amplitude ratios = 1.
  * single_tm — Tsodyks-Markram dynamic release (facilitation u, depression x).
                3 params (U, tau_f, tau_d).
  * two_pool  — TM with two depression timescales (fast + slow recovery pools).
                5 params (U, tau_f, a, tau_d1, tau_d2).

All return per-pulse release factors for a stimulus train; metrics are amplitude
ratios relative to the first pulse (PPR, induction, recovery) — the quantities
the Allen Synaptic Physiology dataset measures.
"""

from __future__ import annotations

import numpy as np

from projectv.synapses.chemical import TsodyksMarkram


def train_times_ms(freq_hz=50.0, n_pulses=8, recovery_ms=250.0):
    """8-pulse train at freq_hz, plus one recovery pulse recovery_ms after the last."""
    isi = 1000.0 / freq_hz
    train = [i * isi for i in range(n_pulses)]
    return train + [train[-1] + recovery_ms]


def metrics_from_rel(a) -> dict:
    """Amplitude ratios relative to pulse 1 (match aisynphys STP metrics)."""
    a = np.asarray(a, float)
    return {"ppr": float(a[1] / a[0]),
            "induction_ratio": float(np.mean(a[4:8]) / a[0]),
            "recovery_ratio": float(a[-1] / a[0])}


def rel_fixed(times_ms) -> list[float]:
    return [1.0] * len(times_ms)


def rel_single_tm(times_ms, U, tau_f, tau_d) -> list[float]:
    tm = TsodyksMarkram(U, tau_f, tau_d)
    return [tm.release(t) for t in times_ms]


def rel_saturating(times_ms, U, tau_f, tau_d, k) -> list[float]:
    """Saturating (compressive) release model — amp = 1 - exp(-r/k).

    NOTE (corrected in V-041): saturation COMPRESSES — pushing all amplitudes
    toward the ceiling makes the amplitude RATIO *less* depressed (closer to 1),
    the OPPOSITE direction from the extra depression V-040 found missing. So this
    model is a *directional control*: it cannot supply additional high-frequency
    depression. single_tm is the k -> infinity limit.
    """
    r = rel_single_tm(times_ms, U, tau_f, tau_d)
    return [1.0 - np.exp(-x / k) for x in r]


def rel_desensitizing(times_ms, U, tau_f, tau_d, d, tau_des_ms) -> list[float]:
    """Release x activity-dependent postsynaptic desensitization (depression-INCREASING).

    TM release r=u*x is multiplied by a desensitization factor D in [0,1] that
    decrements by a fraction d on each release and recovers toward 1 with
    tau_des. At high frequency D has less time to recover, so it accumulates ->
    EXTRA depression on top of release depletion — the right direction to test
    V-040's under-prediction of strong high-frequency depression. single_tm is
    the d -> 0 limit (nested; +2 parameters).
    """
    tm = TsodyksMarkram(U, tau_f, tau_d)
    out, D, last = [], 1.0, None
    for t in times_ms:
        if last is not None:
            D = 1.0 - (1.0 - D) * np.exp(-(t - last) / tau_des_ms)   # recover toward 1
        r = tm.release(t)
        out.append(r * D)
        D = D * (1.0 - d)                                            # desensitise
        last = t
    return out


def rel_combined(times_ms, U, tau_f, tau_d, d, tau_des_ms) -> list[float]:
    """COMBINED release-depletion + RELEASE-DEPENDENT desensitization (V-042b).

    TM release r=u*x is multiplied by a desensitization factor D in [0,1]. Unlike
    rel_desensitizing (whose D drops a FIXED fraction d per spike regardless of how
    much was released), here the two mechanisms are mechanistically COUPLED: D is
    driven down in proportion to the transmitter actually RELEASED,
        D <- D * (1 - d * r),
    and recovers toward 1 with tau_des between spikes. So a pulse that releases more
    transmitter (early in a train, high U) also desensitises the postsynapse more,
    and at high frequency D has less time to recover -> extra depression stacked on
    top of release depletion. single_tm is the d -> 0 limit (nested; +2 params over
    single_tm). The (1 - d*r) factor is clamped to [0,1] so D stays a valid fraction.
    """
    tm = TsodyksMarkram(U, tau_f, tau_d)
    out, D, last = [], 1.0, None
    for t in times_ms:
        if last is not None:
            D = 1.0 - (1.0 - D) * np.exp(-(t - last) / tau_des_ms)   # recover toward 1
        r = tm.release(t)
        out.append(r * D)
        D = D * max(0.0, 1.0 - d * r)                                # release-dependent desensitise
        last = t
    return out


def rel_combined_tied(times_ms, U, tau_f, tau_d, d) -> list[float]:
    """Jointly-constrained variant of rel_combined: desensitization recovery is TIED
    to the vesicle-pool recovery timescale (tau_des = tau_d).

    Biophysical rationale + identifiability: the low-frequency induction data poorly
    constrain a free tau_des (it trades off against tau_d). Tying them to a single
    recovery timescale removes that redundancy, giving a 4-param depression-increasing
    model nested between single_tm (3p) and combined (5p). d -> 0 => single_tm.
    """
    return rel_combined(times_ms, U, tau_f, tau_d, d, tau_des_ms=tau_d)


def rel_fast_refractory(times_ms, U, tau_f, tau_d, f, tau_r) -> list[float]:
    """FAST release-site refractoriness — a SECOND, fast-recovering depression
    variable y that MULTIPLIES TM release (V-045 candidate 1).

    Biophysical rationale: a release-ready vesicle must (i) occupy a release site
    whose replenishment is SLOW (the standard TM resource x, tau_d ~ hundreds ms)
    AND (ii) the site must have recovered from its last fusion — a FAST per-site
    refractoriness (two-step priming / site clearance, tau_r ~ 10-50 ms). The two
    availabilities MULTIPLY: rel = u * x * y. This is distinct in FORM from

      * two_pool, which ADDS a weighted mix of two pools (a*x1+(1-a)*x2) with a
        SLOW extra timescale and did NOT help (V-038); here the fast pool is
        MULTIPLICATIVE, so it bites specifically when ISI < tau_r.
      * desensitizing/combined, whose postsynaptic factor drops a fixed (or
        release-scaled) fraction with a FREE recovery timescale; here depletion is
        proportional to utilization u (presynaptic) with a FAST recovery.

    At HIGH frequency y has no time to recover between pulses -> accumulating
    high-frequency-specific depression (the direction of V-040's residual). At low
    frequency y recovers fully between pulses and the model collapses to TM.
    single_tm is the f -> 0 limit (nested; +2 params: f in [0,1], tau_r ms).
    """
    u, x, y, last, out = U, 1.0, 1.0, None, []
    for t in times_ms:
        if last is not None:
            dt = t - last
            u = u * np.exp(-dt / tau_f); u = u + U * (1 - u)
            x = x * np.exp(-dt / tau_d) + (1 - np.exp(-dt / tau_d))
            y = y * np.exp(-dt / tau_r) + (1 - np.exp(-dt / tau_r))   # fast recovery toward 1
        rel = u * x * y
        x = x - u * x                                                 # slow resource consumed
        y = y - f * u * y                                            # fast site refractoriness
        out.append(rel); last = t
    return out


def rel_use_dependent(times_ms, U, tau_f, tau_d, g, tau_u) -> list[float]:
    """USE-DEPENDENT release probability — the baseline release prob U itself
    declines with recent release and recovers (V-045 candidate 2).

    Biophysical rationale: presynaptic Ca-channel inactivation / loss of a
    high-Pr ("superprimed") vesicle sub-population lowers the per-spike release
    probability as activity continues. A factor w in [0,1] multiplies U
    (U_eff = U*w); w DECREMENTS a fraction g per release and recovers toward 1 with
    tau_u. Because w recovers less between closely spaced pulses, U_eff — and hence
    release — drops MORE at high frequency, deepening depression exactly where
    V-040's residual lives. This differs in FORM from desensitization (which scales
    the OUTPUT after release): here the drop feeds back into the TM facilitation
    recursion through U_eff, so it also reshapes facilitation build-up.
    single_tm is the g -> 0 limit (nested; +2 params: g in [0,1], tau_u ms).
    """
    u, x, w, last, out = None, 1.0, 1.0, None, []
    for t in times_ms:
        if last is not None:
            dt = t - last
            w = 1.0 - (1.0 - w) * np.exp(-dt / tau_u)                 # recover release prob toward 1
            u = u * np.exp(-dt / tau_f)
            u = u + (U * w) * (1 - u)                                 # facilitation driven by U_eff=U*w
            x = x * np.exp(-dt / tau_d) + (1 - np.exp(-dt / tau_d))
        else:
            u = U * w                                                # first pulse: w=1 -> u=U
        rel = u * x
        x = x - u * x
        w = w * (1.0 - g)                                            # use-dependent drop in release prob
        last = t
        out.append(rel)
    return out


def rel_dittman(times_ms, U, tau_f, tau_d, rho, tau_ca) -> list[float]:
    """Dittman-Regehr-Stevens (2000) CALCIUM-DEPENDENT RECOVERY of depression
    (V-048 candidate, STANDARD direction).

    Biophysical rationale (DRS 2000, J Neurosci): release depends on facilitation
    (residual-Ca-driven rise of release probability) AND depression whose RECOVERY
    RATE is calcium/activity-dependent. Here TM facilitation (u) and release
    depletion (x) are kept exactly as in single_tm, but the recovery RATE of the
    depression variable x is accelerated by a Ca signal CaXD that builds by 1 per
    spike and decays with tau_ca:

        k_recov = k0 * (1 + rho * CaXD/(CaXD + 1)),   k0 = 1/tau_d
        x <- 1 - (1 - x) * exp(-k_recov * dt)         (Ca-dependent recovery)

    (Michaelis form, half-activation fixed at K_D = 1 spike-equivalent; the free
    Ca parameters are the acceleration amplitude rho and the Ca decay tau_ca.)

    MECHANISTIC DIRECTION (tested honestly, per V-048): the STANDARD DRS form makes
    recovery FASTER at high activity -> LESS depression at high frequency. That is
    the WRONG direction for V-040's residual (which needs MORE high-frequency
    depression). So this function is a directional *hypothesis test*, not an
    assumed solution. The activity-dependent SLOWING variant (right direction) is
    rel_dittman_slowed. rho -> 0 makes recovery Ca-INdependent => EXACTLY single_tm
    (nested; +2 params: rho, tau_ca).
    """
    k0 = 1.0 / tau_d
    u, x, ca, last, out = U, 1.0, 0.0, None, []
    for t in times_ms:
        if last is not None:
            dt = t - last
            ca = ca * np.exp(-dt / tau_ca)                        # Ca recovery signal decays over ISI
            k = k0 * (1.0 + rho * ca / (ca + 1.0))                # Ca-dependent (accelerated) recovery
            u = u * np.exp(-dt / tau_f); u = u + U * (1 - u)
            x = 1.0 - (1.0 - x) * np.exp(-k * dt)                 # recover with Ca-dependent rate
        rel = u * x
        x = x - u * x                                             # resource consumed
        ca = ca + 1.0                                             # spike increments Ca recovery signal
        last = t
        out.append(rel)
    return out


def rel_dittman_slowed(times_ms, U, tau_f, tau_d, rho, tau_ca) -> list[float]:
    """Activity-dependent SLOWING of recovery — the DRS recovery mechanism run in
    the OPPOSITE (depression-INCREASING) direction (V-048 candidate, right direction).

    Same Ca signal CaXD (builds by 1 per spike, decays with tau_ca), but it SLOWS
    recovery instead of accelerating it:

        k_recov = k0 / (1 + rho * CaXD/(CaXD + 1)),   k0 = 1/tau_d

    So at high activity the depression variable x recovers LESS between pulses ->
    EXTRA high-frequency depression (the direction of V-040's residual). This is
    the honest counter-test: if Ca-dependent recovery matters at all for the
    residual, it must act in THIS direction. rho -> 0 => Ca-INdependent recovery =>
    EXACTLY single_tm (nested; +2 params: rho, tau_ca). k_recov stays > 0 for all
    rho >= 0, so x remains a valid resource fraction.
    """
    k0 = 1.0 / tau_d
    u, x, ca, last, out = U, 1.0, 0.0, None, []
    for t in times_ms:
        if last is not None:
            dt = t - last
            ca = ca * np.exp(-dt / tau_ca)
            k = k0 / (1.0 + rho * ca / (ca + 1.0))                # Ca-dependent SLOWING of recovery
            u = u * np.exp(-dt / tau_f); u = u + U * (1 - u)
            x = 1.0 - (1.0 - x) * np.exp(-k * dt)
        rel = u * x
        x = x - u * x
        ca = ca + 1.0
        last = t
        out.append(rel)
    return out


def rel_two_pool(times_ms, U, tau_f, a_frac, tau_d1, tau_d2) -> list[float]:
    u, x1, x2, last, out = U, 1.0, 1.0, None, []
    for t in times_ms:
        if last is not None:
            dt = t - last
            u = u * np.exp(-dt / tau_f); u = u + U * (1 - u)
            x1 = x1 * np.exp(-dt / tau_d1) + (1 - np.exp(-dt / tau_d1))
            x2 = x2 * np.exp(-dt / tau_d2) + (1 - np.exp(-dt / tau_d2))
        avail = a_frac * x1 + (1 - a_frac) * x2
        rel = u * avail
        x1 -= u * x1; x2 -= u * x2
        out.append(rel); last = t
    return out


# model registry: name -> (n_stp_params, predict_metrics(params, times) )
MODELS = {
    "fixed": {"n_params": 0,
              "metrics": lambda p, t: metrics_from_rel(rel_fixed(t))},
    "single_tm": {"n_params": 3,
                  "metrics": lambda p, t: metrics_from_rel(rel_single_tm(t, *p))},
    "two_pool": {"n_params": 5,
                 "metrics": lambda p, t: metrics_from_rel(rel_two_pool(t, *p))},
    "saturating": {"n_params": 4,
                   "metrics": lambda p, t: metrics_from_rel(rel_saturating(t, *p))},
    "desensitizing": {"n_params": 5,
                      "metrics": lambda p, t: metrics_from_rel(rel_desensitizing(t, *p))},
    "combined": {"n_params": 5,
                 "metrics": lambda p, t: metrics_from_rel(rel_combined(t, *p))},
    "combined_tied": {"n_params": 4,
                      "metrics": lambda p, t: metrics_from_rel(rel_combined_tied(t, *p))},
    "fast_refractory": {"n_params": 5,
                        "metrics": lambda p, t: metrics_from_rel(rel_fast_refractory(t, *p))},
    "use_dependent": {"n_params": 5,
                      "metrics": lambda p, t: metrics_from_rel(rel_use_dependent(t, *p))},
    "dittman": {"n_params": 5,
                "metrics": lambda p, t: metrics_from_rel(rel_dittman(t, *p))},
    "dittman_slowed": {"n_params": 5,
                       "metrics": lambda p, t: metrics_from_rel(rel_dittman_slowed(t, *p))},
}

BOUNDS = {
    "single_tm": ([0.05, 5, 20], [0.95, 2000, 3000]),
    "two_pool": ([0.05, 5, 0, 20, 400], [0.95, 2000, 1, 500, 6000]),
    "saturating": ([0.05, 5, 20, 0.02], [0.95, 2000, 3000, 5.0]),
    "desensitizing": ([0.05, 5, 20, 0.0, 10.0], [0.95, 2000, 3000, 0.9, 5000.0]),
    "combined": ([0.05, 5, 20, 0.0, 10.0], [0.95, 2000, 3000, 3.0, 5000.0]),
    "combined_tied": ([0.05, 5, 20, 0.0], [0.95, 2000, 3000, 3.0]),
    "fast_refractory": ([0.05, 5, 20, 0.0, 5.0], [0.95, 2000, 3000, 1.0, 60.0]),
    "use_dependent": ([0.05, 5, 20, 0.0, 10.0], [0.95, 2000, 3000, 0.9, 5000.0]),
    "dittman": ([0.05, 5, 20, 0.0, 5.0], [0.95, 2000, 3000, 20.0, 2000.0]),
    "dittman_slowed": ([0.05, 5, 20, 0.0, 5.0], [0.95, 2000, 3000, 20.0, 2000.0]),
}
X0 = {"single_tm": [0.4, 100, 400], "two_pool": [0.4, 100, 0.5, 100, 1500],
      "saturating": [0.4, 100, 400, 0.5], "desensitizing": [0.4, 100, 400, 0.2, 200.0],
      "combined": [0.4, 100, 400, 0.5, 200.0], "combined_tied": [0.4, 100, 400, 0.5],
      "fast_refractory": [0.4, 100, 400, 0.3, 25.0], "use_dependent": [0.4, 100, 400, 0.2, 200.0],
      "dittman": [0.4, 100, 400, 2.0, 100.0], "dittman_slowed": [0.4, 100, 400, 2.0, 100.0]}

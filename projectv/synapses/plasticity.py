"""Spike-timing-dependent plasticity (Track P, pair-based).

Classic exponential STDP: a pre-before-post pairing potentiates, post-before-pre
depresses, with exponential dependence on Δt. Implemented with per-synapse
pre/post eligibility traces so it runs online in a stepped circuit.

    pre spike : w -= A_minus * post_trace ; pre_trace += 1
    post spike: w += A_plus  * pre_trace  ; post_trace += 1
    traces decay with tau_plus / tau_minus.

Weight is clamped to [w_min, w_max]. This is a mechanism to TEST against
biological plasticity data (Track P / EXP-VF03), not an assertion that biology
uses exactly this rule — the PRD warns a single rule may not represent all
learning.
"""

from __future__ import annotations

import numpy as np


class STDP:
    def __init__(self, w0: float = 0.5, w_min: float = 0.0, w_max: float = 1.0,
                 A_plus: float = 0.01, A_minus: float = 0.012,
                 tau_plus_ms: float = 17.0, tau_minus_ms: float = 34.0):
        self.w = w0
        self.w_min, self.w_max = w_min, w_max
        self.A_plus, self.A_minus = A_plus, A_minus
        self.tau_plus, self.tau_minus = tau_plus_ms, tau_minus_ms
        self.pre_trace = 0.0
        self.post_trace = 0.0

    def step(self, dt_ms: float, pre_spiked: bool, post_spiked: bool) -> float:
        self.pre_trace -= dt_ms * self.pre_trace / self.tau_plus
        self.post_trace -= dt_ms * self.post_trace / self.tau_minus
        if pre_spiked:
            self.w = max(self.w_min, self.w - self.A_minus * self.post_trace)
            self.pre_trace += 1.0
        if post_spiked:
            self.w = min(self.w_max, self.w + self.A_plus * self.pre_trace)
            self.post_trace += 1.0
        return self.w

    def pair(self, dt_ms: float) -> float:
        """Δw for a single pre→post pairing at lag dt_ms (post minus pre time).

        dt>0: pre before post (potentiation); dt<0: post before pre (depression).
        """
        if dt_ms >= 0:
            return self.A_plus * np.exp(-dt_ms / self.tau_plus)
        return -self.A_minus * np.exp(dt_ms / self.tau_minus)


class GraupnerBrunel:
    """Calcium-based bistable synaptic plasticity (Graupner & Brunel 2012).

    A shared calcium trace is bumped by pre (after delay D) and post spikes and
    decays with tau_Ca. Efficacy rho in [0,1] is bistable (attractors near 0/1);
    it potentiates while calcium exceeds theta_p and depresses while it exceeds
    theta_d (theta_d < theta_p). Reproduces STDP windows AND the biologically
    observed frequency dependence of plasticity from a single mechanism — a
    different, more mechanistic hypothesis than pair-based STDP, to be compared.
    Deterministic form (no stochastic term). Literature parameters -> reference.
    """

    def __init__(self, rho0=0.5, tau_ca_ms=20.0, C_pre=1.0, C_post=2.0,
                 delay_ms=13.7, theta_p=1.3, theta_d=1.0,
                 gamma_p=200.0, gamma_d=100.0, tau_rho_ms=150000.0, rho_star=0.5):
        self.rho = rho0
        self.c = 0.0
        self.tau_ca, self.C_pre, self.C_post, self.delay = tau_ca_ms, C_pre, C_post, delay_ms
        self.theta_p, self.theta_d = theta_p, theta_d
        self.gamma_p, self.gamma_d, self.tau_rho = gamma_p, gamma_d, tau_rho_ms
        self.rho_star = rho_star
        self._pending = []   # delayed presynaptic calcium bumps

    def reset(self, rho0=0.5):
        self.rho, self.c, self._pending = rho0, 0.0, []

    def step(self, dt_ms, pre_spiked, post_spiked):
        if pre_spiked:
            self._pending.append(self.delay)
        # deliver delayed pre bumps
        still = []
        for d in self._pending:
            d -= dt_ms
            if d <= 0:
                self.c += self.C_pre
            else:
                still.append(d)
        self._pending = still
        if post_spiked:
            self.c += self.C_post
        self.c -= dt_ms * self.c / self.tau_ca
        drho = (-self.rho * (1 - self.rho) * (self.rho_star - self.rho)
                + self.gamma_p * (1 - self.rho) * (self.c > self.theta_p)
                - self.gamma_d * self.rho * (self.c > self.theta_d)) / self.tau_rho
        self.rho = min(1.0, max(0.0, self.rho + dt_ms * drho))
        return self.rho

#!/usr/bin/env python3
"""EXP-NEWDATA01 - connectome-grounded ring-attractor FORWARD MODEL (fixed; no calcium fit).

Given a cue-azimuth time series phi(t), predict the EPG bump phase theta_hat(t) by driving
the FlyWire EPG ring attractor (connectome-derived effective coupling, Mexican-hat) with the
visual cue through the real ER->EPG projection. The model sees ONLY connectome edges + the
labeled cue; it never sees the test fly's calcium (SPEC.md s3). All constants are fixed a
priori (canonical ring-attractor values), not fit to 000289.

What the connectome supplies (unfitted):
  - EPG ring phase embedding theta_i (connectome_ring.epg_ring_phase)
  - effective EPG<->EPG recurrent coupling C (connectome_ring.effective_epg_coupling:
    local excitation via PEN/PEG + distal inhibition via Delta7 = Mexican-hat)
  - ER->EPG routing W[epg, er] and each ER's azimuth anchor psi_j (its connectome target phase)

Registration (ONLY free quantities; calibrated on TRAIN flies, shared across all flies,
granted equally to every null): a single global circular offset + handedness mapping the
model's internal ring phase to the measured PB-midline Fourier phase. gain is fixed = 1.

Primary null = scrambled connectivity: psi_j (ER azimuth tuning) is held FIXED from the real
connectome, but the ER->EPG routing W is degree-preserved permuted, so the cue drives EPGs at
the WRONG phases -> the bump no longer tracks the cue. (Also scramble of the recurrent C.)
"""
from __future__ import annotations
import numpy as np


def er_azimuth_anchor(W_unsigned, epg_i, epg_phase, er_i):
    """psi_j for each ER = circular-mean EPG-ring phase it targets (REAL connectome)."""
    w = W_unsigned[np.ix_(epg_i, er_i)]        # (n_epg, n_er)
    psi = np.full(len(er_i), np.nan)
    for j in range(len(er_i)):
        wj = w[:, j]
        if wj.sum() > 0:
            psi[j] = np.angle(np.sum(wj * np.exp(1j * epg_phase)))
    return psi


def degree_preserved_permute(M, rng):
    """Permute postsynaptic TARGETS (rows) independently per presynaptic column."""
    M2 = M.copy()
    for c in range(M2.shape[1]):
        M2[:, c] = M2[rng.permutation(M2.shape[0]), c]
    return M2


class RingModel:
    """Connectome-grounded EPG rate ring attractor driven by the visual cue via ER.

    State = EPG rates r (n_epg). Dynamics (Euler, fixed constants):
      tau dr/dt = -r + relu( g_rec * C @ r  -  g_er * (W_er @ u(phi))  +  b_tonic )
    where u(phi)_j = vonMises(psi_j - phi; kappa) is the cue-evoked ER activity and W_er is the
    ER->EPG synapse-count matrix (ER are GABAergic -> net inhibitory input, sign carried by the
    minus). Any global sign/offset of the cue->bump relation is absorbed by the registration.
    """

    def __init__(self, C_epg, W_er, er_psi, epg_phase,
                 tau=0.3, kappa=2.0, g_rec=None, g_er=None, b_tonic=1.0,
                 kappa_rec=None, rate_hz=9.18, dt_sub=3):
        n = C_epg.shape[0]
        self.epg_phase = epg_phase
        # normalize coupling scales so constants are dimensionless & fixed a priori
        c_scale = np.abs(C_epg).mean() + 1e-9
        self.C = (C_epg / c_scale) * (g_rec if g_rec is not None else 0.9)
        er_scale = np.abs(W_er).mean() + 1e-9
        self.W_er = (W_er / er_scale)
        self.g_er = g_er if g_er is not None else 1.2
        self.er_psi = er_psi
        self.valid_er = np.isfinite(er_psi)
        self.tau = tau; self.kappa = kappa; self.b = b_tonic
        self.frame_dt = 1.0 / rate_hz; self.dt_sub = dt_sub
        self.dt = self.frame_dt / dt_sub
        self.ez = np.exp(1j * epg_phase)

    def _cue_input(self, phi_t):
        u = np.zeros(self.W_er.shape[1])
        dphi = np.angle(np.exp(1j * (self.er_psi[self.valid_er] - phi_t)))
        u[self.valid_er] = np.exp(self.kappa * np.cos(dphi)) / np.exp(self.kappa)
        return self.W_er @ u                    # input to each EPG (inhibitory: subtracted)

    def run(self, phi):
        n = self.C.shape[0]
        r = np.full(n, self.b)
        T = len(phi); theta = np.full(T, np.nan); amp = np.full(T, np.nan)
        last_in = np.zeros(n)
        for t in range(T):
            if np.isfinite(phi[t]):
                last_in = self._cue_input(phi[t])
            Iext = self.b - self.g_er * last_in
            for _ in range(self.dt_sub):
                r = r + self.dt * (-r + np.clip(self.C @ r + Iext, 0.0, 50.0)) / self.tau
                r = np.clip(r, 0.0, 50.0)   # saturating rate (bounded; exploratory model)
            z = np.sum(r * self.ez)
            theta[t] = np.angle(z); amp[t] = np.abs(z) / (r.sum() + 1e-9)
        return theta, amp

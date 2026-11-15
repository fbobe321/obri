#!/usr/bin/env python3
"""EXP-NEWDATA02 - RECURRENT connectome ring-attractor forward model + nulls.

Promotes EXP-NEWDATA01's exploratory RingModel to the primary predictor. The recurrence
STRUCTURE (Mexican-hat EPG<->EPG coupling via PEN/PEG excitation + Delta7 inhibition) comes
ENTIRELY from the FlyWire connectome (imported read-only from EXP-NEWDATA01); the ONLY free
quantity is a single global integration time-constant tau (swept, selected leave-one-fly-out,
granted equally to every null). Nothing is fit to the 000289 calcium.

Variants exposed:
  real_recurrent    - connectome C, tau                        (THE model)
  feedforward_only  - instantaneous connectome map (tau->0)    (NEWDATA01 predictor)
  raw_cue           - theta_hat = phi                          (THE key baseline)
  scrambled_recur   - degree-preserved shuffled C, tau         (connectome-specificity null)
  lowpass_cue       - circular exp low-pass of phi, tau        (generic-smoothing null)
  drive_blind       - constant                                 (persistence floor; built in runner)
"""
from __future__ import annotations
import os, sys
import numpy as np

_E1 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "EXP-NEWDATA01")
sys.path.insert(0, _E1)
import connectome_ring as cr          # read-only import of NEWDATA01 connectome extraction
import forward_model as fm            # read-only import of the RingModel + helpers

RATE = 9.18
KAPPA = 2.0                           # ER tuning width (fixed a priori, == NEWDATA01)
# Fixed canonical operating point of the ring attractor (validated EPG-BLIND on a synthetic
# cue: the connectome Mexican-hat sustains a coherent single bump that is cue-steerable).
# Gain control = divisive normalization to fixed total activity A (the Delta7 global-inhibition
# role) -- this is what makes the connectome attractor steerable rather than frozen.
G_REC = 2.0                           # recurrent (attractor pinning / persistence) gain -- FIXED
G_ER = 1.0                            # cue drive gain -- FIXED
B_TONIC = 0.1                         # tonic baseline -- FIXED
A_NORM = 1.0                          # total EPG activity (divisive normalization) -- FIXED
DT_SUB = 3                            # Euler substeps/frame (fixed)
# The SINGLE global free quantity granted to every variant: the integration time-constant tau
# (seconds), swept and selected leave-one-fly-out. tau sets the persistence/lag timescale.


def build_connectome():
    """Return all FIXED connectome quantities (no calcium, no fit)."""
    allsub = cr.load_subcircuit()
    ids, idx, Wsigned, W, sign = cr.build_matrix(allsub)
    epg_i, epg_phase, ringscore = cr.epg_ring_phase(allsub, W)
    grp = allsub["grp"].to_numpy()
    er_i = np.where(grp == "ER")[0]
    W_er = W[np.ix_(epg_i, er_i)]
    psi = fm.er_azimuth_anchor(W, epg_i, epg_phase, er_i)
    C_epg = cr.effective_epg_coupling(allsub, W, sign, epg_i)
    ez = np.exp(1j * epg_phase)
    Chat = C_epg / (np.abs(C_epg).max() + 1e-9)     # scaled recurrent coupling
    return dict(epg_phase=epg_phase, ez=ez, C_epg=C_epg, Chat=Chat, W_er=W_er, psi=psi,
                ringscore=float(ringscore), n_epg=int(len(epg_i)), n_er=int(len(er_i)),
                er_anchored=int(np.isfinite(psi).sum()))


def scramble_C(Chat, rng):
    """Degree-preserved permutation of the EPG<->EPG coupling (destroys ring topology,
    preserves the weight multiset / recurrent inertia). Permute post targets per pre col."""
    return fm.degree_preserved_permute(Chat, rng)


def _cue_drive(con, kappa=KAPPA):
    """Precompute the ER->EPG cue-input landscape as a function of cue phase: returns a
    callable phi -> D (n_epg,), normalized to unit max-abs. Connectome-derived, FIXED."""
    psi = con["psi"]; W_er = con["W_er"]; v = np.isfinite(psi)
    Wv = W_er[:, v]; psiv = psi[v]
    def D(phi_t):
        u = np.exp(kappa * np.cos(np.angle(np.exp(1j * (psiv - phi_t))))) / np.exp(kappa)
        d = Wv @ u
        return d / (np.abs(d).max() + 1e-9)
    return D


def run_recurrent(phi, con, tau, Chat=None):
    """Connectome ring-attractor bump phase over phi(t) (divisive-normalized rate dynamics).
    Chat defaults to the real connectome coupling; tau in seconds; tau<=0 -> feedforward."""
    if tau is not None and tau <= 0:
        return feedforward(phi, con)
    Cuse = con["Chat"] if Chat is None else Chat
    ez = con["ez"]; n = len(ez)
    Dfun = _cue_drive(con)
    r = np.ones(n) * (A_NORM / n)
    dt = (1.0 / RATE) / DT_SUB
    out = np.full(len(phi), np.nan)
    last = np.zeros(n)
    for t in range(len(phi)):
        if np.isfinite(phi[t]):
            last = Dfun(phi[t])
        for _ in range(DT_SUB):
            tot = G_REC * (Cuse @ r) + G_ER * last + B_TONIC
            r = r + (dt / float(tau)) * (-r + np.maximum(tot, 0.0))
            r = np.maximum(r, 0.0)
            s = r.sum()
            if s > 1e-9:
                r = r * (A_NORM / s)          # divisive normalization (Delta7 global inhib)
        out[t] = np.angle(r @ ez)
    return out


def feedforward(phi, con, kappa=KAPPA):
    """NEWDATA01 instantaneous connectome map: bump phase = phase of the ER-driven EPG
    input landscape at cue phi(t). Zero dynamical free parameters (tau->0 limit)."""
    psi = con["psi"]; W_er = con["W_er"]; ez = con["ez"]
    v = np.isfinite(psi); fin = np.isfinite(phi)
    th = np.full(len(phi), np.nan)
    if not fin.any():
        return th
    pv = phi[fin]
    dphi = np.angle(np.exp(1j * (psi[v][None, :] - pv[:, None])))
    u = np.exp(kappa * np.cos(dphi)) / np.exp(kappa)
    drive = u @ W_er[:, v].T
    z = drive @ ez
    th[fin] = np.angle(z)
    return th


def lowpass_cue(phi, tau, rate=RATE):
    """Circular exponential low-pass of the cue (generic smoothing null; no connectome).
    a = 1 - exp(-dt/tau), dt = 1/rate. tau<=0 => raw cue."""
    if tau is None or tau <= 0:
        return np.where(np.isfinite(phi), phi, np.nan)
    a = 1.0 - np.exp(-(1.0 / rate) / float(tau))
    z = None; out = np.full(len(phi), np.nan)
    for t in range(len(phi)):
        if np.isfinite(phi[t]):
            e = np.exp(1j * phi[t])
            z = e if z is None else (1 - a) * z + a * e
        if z is not None:
            out[t] = np.angle(z)
    return out

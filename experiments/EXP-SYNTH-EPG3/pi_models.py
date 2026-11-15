#!/usr/bin/env python3
"""EXP-SYNTH-EPG3 - PATH-INTEGRATION predictors: the connectome ring attractor (with its FlyWire
PEN angular-velocity shift wiring) vs the LOAD-BEARING null, a generic leaky angular-velocity
integrator, plus cue baselines + a scrambled-wiring control.

All connectome quantities are extracted READ-ONLY from the frozen EXP-NEWDATA01/02 build:
  * EPG ring phase embedding, Mexican-hat EPG<->EPG coupling Chat, ER->EPG cue drive  -> via
    EXP-NEWDATA02.recurrent_model.build_connectome()  (unchanged, imported).
  * PEN (P-EN) angular-velocity shift operator  -> extracted here from the SAME FlyWire signed
    matrix (connectome_ring.build_matrix): EPG->PEN->EPG two-synapse loop, split by PEN left/right
    side. In the FlyWire wiring left PEN shift the bump one way (~-6 deg), right PEN the other
    (~+5 deg); angular velocity gates the two sides asymmetrically -> the bump ROTATES at a rate set
    by self-motion. This is the canonical ring-attractor path integrator, taken from the connectome,
    NOT invented and NOT fit to the task.

FAIRNESS / no fit-to-win:
  * The connectome integrator's SHAPE (which EPG each PEN reads and writes, the L/R asymmetry, the
    per-column gain, the ring geometry) is 100% connectome. Its ONLY free scalars are the recurrent
    integration time-constant tau and a single velocity CALIBRATION c (how self-motion maps to PEN
    gain). Both are granted and selected held-out (leave-one-trajectory-out).
  * The GENERIC leaky integrator gets the SAME self-motion input and the SAME number of free scalars
    (velocity gain g + cue-pull rate kappa_cue), also selected held-out. It does the SAME integration
    computation with NO connectome structure (a scalar phase, uniform, no population, no wiring).
  => connectome vs generic isolates whether the SPECIFIC FlyWire wiring confers a path-integration
     advantage beyond the generic "any ring attractor integrates" computation.
"""
from __future__ import annotations
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
for _p in ("EXP-NEWDATA02", "EXP-NEWDATA01"):
    sys.path.insert(0, os.path.join(_ROOT, "experiments", _p))
import recurrent_model as rm          # read-only: connectome, Chat, cue drive, run params
import connectome_ring as cr          # read-only: FlyWire signed matrix (for PEN extraction)

RATE = rm.RATE
DT = 1.0 / RATE
DT_SUB = rm.DT_SUB

_CON = None
_PEN = None


def get_connectome():
    """Frozen connectome dict (EPG ring phase, Chat, ER->EPG drive) -- read-only, cached."""
    global _CON
    if _CON is None:
        _CON = rm.build_connectome()
    return _CON


def extract_pen_operator():
    """Extract the FlyWire PEN angular-velocity SHIFT operator (read-only), aligned to the SAME EPG
    ring-phase embedding the frozen connectome uses. Returns M_in (PEN<-EPG, n_pen x n_epg), M_out
    (EPG<-PEN, n_epg x n_pen), both unit-scaled, and side (+1 right, -1 left) per PEN. The asymmetric
    combine M_out @ (side * relu(M_in @ r)) is the connectome's velocity-driven bump rotation."""
    global _PEN
    if _PEN is not None:
        return _PEN
    allsub = cr.load_subcircuit()
    _, _, _, W, _ = cr.build_matrix(allsub)
    epg_i, epg_phase, _ = cr.epg_ring_phase(allsub, W)
    grp = allsub["grp"].to_numpy().astype(str)
    side_lbl = allsub["side"].to_numpy().astype(str)
    pen_i = np.where(np.char.startswith(grp, "PEN"))[0]
    M_in = W[np.ix_(pen_i, epg_i)].astype(float)     # PEN <- EPG
    M_out = W[np.ix_(epg_i, pen_i)].astype(float)    # EPG <- PEN
    side = np.where(side_lbl[pen_i] == "right", 1.0, -1.0)
    # unit-scale so the velocity calibration c is interpretable and not absorbing raw synapse counts
    M_in = M_in / (M_in.sum(1, keepdims=True) + 1e-9)
    M_out = M_out / (np.abs(M_out).sum() + 1e-9) * M_out.shape[0]
    con = get_connectome()
    assert len(epg_i) == con["n_epg"], "EPG embedding mismatch vs frozen connectome"
    _PEN = dict(M_in=M_in, M_out=M_out, side=side, n_pen=len(pen_i),
                epg_phase=epg_phase)
    return _PEN


# ---------------------------------------------------------------------------------------------
# CONNECTOME velocity-integration GAIN g_conn(psi): the heading-dependent angular-velocity gain
# that the FlyWire PEN wiring confers on the ring attractor, extracted connectome-intrinsically.
# ---------------------------------------------------------------------------------------------
# WHY A PHASE REDUCTION. The full population attractor was probed directly (see
# population_attractor_diag): the frozen EPG<->EPG coupling Chat IS a clean ring operator (maps a
# bump to a sharp output at the same phase, resultant ~0.99), but at the frozen operating point it
# sustains only a BROAD bump, and the raw per-PEN drive M_out@(side*relu(M_in@r)) is dominated by
# incoherent per-neuron structure that the attractor's re-sharpening discards. The quantity the
# attractor ACTUALLY integrates is the TANGENTIAL (rotation) component of the PEN drive -- the
# standard neural-field phase reduction d(center)/dscale = sum_i drive_i*sin(phi_i-psi)/R. Measured
# this way the PEN wiring is a COHERENT integrator (rotation gain > 0 at 100% of ring positions --
# always the correct direction) but with a strongly HEADING-DEPENDENT gain (std/mean ~0.6, ~0.04x
# to ~1.8x around the ring). That heading-dependent gain IS the specific-wiring signature, and the
# phase reduction is the faithful, attractor-relevant way to carry it. The reduction grants the
# connectome its best shot (it is not crippled by the separate, documented bump-sharpening limit).


def velocity_gain_table(pen, con, n=180, kappa=2.0):
    """Connectome-intrinsic, METRIC-FREE angular-velocity integration gain g_conn(psi) of the PEN
    wiring, as a function of bump ring position psi (radians). Uses NO synthetic task, NO baseline,
    NO MAE -- so it cannot be fit-to-win (parallels SYNTH-EPG2's channel_distortion_floor). Returns
    (psis, g_raw, g_shape) where g_shape is g_raw normalized to MEAN 1 (the overall scale is granted
    as the free calibration c; only the SHAPE / non-uniformity is the wiring contribution)."""
    ph = con["epg_phase"]; ez = con["ez"]
    M_in, M_out, side = pen["M_in"], pen["M_out"], pen["side"]
    psis = np.linspace(-np.pi, np.pi, n, endpoint=False)
    g = np.empty(n)
    for k, psi in enumerate(psis):
        b = np.exp(kappa * np.cos(ph - psi)); b /= b.sum()
        a = np.maximum(M_in @ b, 0.0)
        drive = M_out @ (side * a)
        R = abs(b @ ez)
        g[k] = float(np.sum(drive * np.sin(ph - psi)) / (R + 1e-9))
    g_shape = g / (np.mean(g) + 1e-12)
    return psis, g, g_shape


def make_gain_fn(psis, g_shape):
    """Periodic linear interpolation of the heading-gain shape -> callable g(psi)."""
    def g(psi):
        return float(np.interp(np.angle(np.exp(1j * psi)), psis, g_shape, period=2 * np.pi))
    return g


def uniform_gain_fn(psi):
    """Flat gain (generic integrator): g_conn(psi) == 1 everywhere (no wiring structure)."""
    return 1.0


# ---------------------------------------------------------------------------------------------
# (a) CONNECTOME path integrator = phase reduction of the ring attractor carrying g_conn(psi).
# ---------------------------------------------------------------------------------------------
def connectome_integrator(cue, omega_obs, light, gain_shape_fn, c_vel, kappa_cue):
    """Ring-attractor bump phase (phase reduction) with the FlyWire PEN heading-dependent velocity
    gain. IDENTICAL update to the generic integrator EXCEPT the velocity gain is the connectome's
    g_conn(psi) (wiring) instead of uniform:
        psi += c_vel * g_conn(psi) * omega_obs * dt            (wiring velocity integration)
        if light: psi += kappa_cue * angle(cue - psi) * dt      (cue re-anchor, same as generic)
    c_vel (overall velocity calibration) and kappa_cue (cue-pull) are its ONLY free scalars -- the
    SAME count the generic integrator gets -- selected held-out. g_conn SHAPE is pure wiring, not fit.
    Output registered to true heading at scoring time (its ring coord is offset/sign-arbitrary)."""
    T = len(cue)
    out = np.full(T, np.nan)
    th = 0.0; seeded = False
    for t in range(T):
        if not seeded:
            if light[t] and np.isfinite(cue[t]):
                th = cue[t]; seeded = True
            else:
                out[t] = th; continue
        th = th + c_vel * gain_shape_fn(th) * omega_obs[t] * DT
        if light[t] and np.isfinite(cue[t]):
            th = th + kappa_cue * np.angle(np.exp(1j * (cue[t] - th))) * DT
        th = np.angle(np.exp(1j * th))
        out[t] = th
    return out


def scramble_gain_shape(g_shape, rng):
    """Permute the heading-gain SHAPE around the ring: destroys the SPECIFIC arrangement of the
    FlyWire heading-dependent gains while preserving their exact multiset (same non-uniformity,
    random placement). Tests whether the SPECIFIC wiring layout -- not just its gain spread -- matters."""
    return rng.permutation(g_shape)


# ---------------------------------------------------------------------------------------------
# (b) THE LOAD-BEARING NULL: generic leaky angular-velocity integrator (no connectome structure).
# ---------------------------------------------------------------------------------------------
def generic_integrator(cue, omega_obs, light, g_vel, kappa_cue):
    """THE LOAD-BEARING NULL: generic leaky angular-velocity integrator (architecture-CLASS null, the
    1-D reduction of ANY ring attractor). Provably IDENTICAL to connectome_integrator EXCEPT the
    velocity gain is UNIFORM (g_conn(psi) == 1) -- no wiring, no population, no heading dependence:
      theta += g_vel * omega_obs * dt ; if light: theta += kappa_cue*angle(cue-theta)*dt.
    Same self-motion input, same cue, same two free scalars (g_vel, kappa_cue), same held-out
    selection -> connectome vs generic isolates ONLY the effect of the FlyWire heading-gain SHAPE."""
    return connectome_integrator(cue, omega_obs, light, uniform_gain_fn, g_vel, kappa_cue)


# ---------------------------------------------------------------------------------------------
# (c) cue-only baselines (MUST fail in darkness -- no cue to smooth) + (d) drive-blind.
# ---------------------------------------------------------------------------------------------
def raw_cue(cue, *_):
    """Instantaneous cue; hold last seen value through darkness (no self-motion input)."""
    out = np.empty(len(cue)); last = np.nan
    for t in range(len(cue)):
        if np.isfinite(cue[t]):
            last = cue[t]
        out[t] = last
    return out


def lowpass_cue(cue, tau):
    """Circular exp low-pass of the cue (generic smoothing null); holds last state in darkness."""
    a = 1.0 - np.exp(-DT / float(tau))
    z = None; out = np.full(len(cue), np.nan)
    for t in range(len(cue)):
        if np.isfinite(cue[t]):
            e = np.exp(1j * cue[t]); z = e if z is None else (1 - a) * z + a * e
        if z is not None:
            out[t] = np.angle(z)
    return out


def drive_blind(cue, *_):
    """Constant heading = mean of the available (light) cue. Persistence floor."""
    fin = np.isfinite(cue)
    c = np.angle(np.mean(np.exp(1j * cue[fin]))) if fin.any() else 0.0
    return np.full(len(cue), c)

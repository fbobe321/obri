"""Wilson-Cowan neural-mass network (OBRI PRD v1.7, model M1).

Each region has interacting excitatory (E) and inhibitory (I) populations with
local recurrent weights and long-range E->E coupling. This is the cheap
biological-dynamics baseline: it has persistent internal state, recurrent
connections, E/I balance, and can produce spontaneous and stimulus-driven
population activity — the architectural requirements of PRD §3.3 at population scale.

State evolves by its OWN equations; external drive is explicit; target fMRI is never
injected. Checkpoint/restore separate simulation state from any measurement state.

Classic refractory Wilson-Cowan form (bounded activity in [0,1)):
    tau_E dE/dt = -E + (1 - E) * Sig_E( c_EE E - c_EI I + G (C @ E) + P_E )
    tau_I dI/dt = -I + (1 - I) * Sig_I( c_IE E - c_II I + P_I )
Units: time in ms (tau in ms, dt in ms); activities dimensionless.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def _sigmoid(x, a, theta):
    """Logistic with baseline subtracted so S(0)=0 (no spontaneous drive at rest=0)."""
    return 1.0 / (1.0 + np.exp(-a * (x - theta))) - 1.0 / (1.0 + np.exp(a * theta))


def wilson_cowan_steady_state(drive_E, coupling=None, params: "WilsonCowanParams | None" = None,
                              n_iter: int = 120, dt_ms: float = 0.5, drive_I=0.0):
    """Vectorized steady-state E/I activity for a batch of external drives.

    For TRIAL-RESPONSE (scalar-beta) data there is no time course to predict, so the
    generative network's observable per trial is its fixed-point population activity.
    This integrates the Wilson-Cowan ODE (same equations as WilsonCowanNetwork) to
    steady state, vectorized over a batch of stimuli -> fast enough to FIT.

    drive_E : (batch, K) external excitatory drive per population.
    coupling: (K, K) long-range E->E weights (diagonal ignored); None => isolated.
    Returns E_ss (batch, K). Recurrence/coupling/E-I nonlinearity all act here, so a
    pure feed-forward control is recovered by params with c_EE=0, G=0.
    """
    p = params or WilsonCowanParams()
    d = np.atleast_2d(np.asarray(drive_E, float))
    B, K = d.shape
    if coupling is None:
        C = np.zeros((K, K))
    else:
        C = np.asarray(coupling, float).copy()
        np.fill_diagonal(C, 0.0)
    E = np.zeros((B, K))
    I = np.zeros((B, K))
    for _ in range(n_iter):
        long_range = p.G * (E @ C.T)
        xE = p.c_EE * E - p.c_EI * I + long_range + d
        xI = p.c_IE * E - p.c_II * I + drive_I
        E = E + dt_ms * (-E + (1.0 - E) * _sigmoid(xE, p.a_E, p.theta_E)) / p.tau_E
        I = I + dt_ms * (-I + (1.0 - I) * _sigmoid(xI, p.a_I, p.theta_I)) / p.tau_I
        np.clip(E, 0.0, 0.999, out=E)
        np.clip(I, 0.0, 0.999, out=I)
    return E


@dataclass
class WilsonCowanParams:
    tau_E: float = 10.0     # ms
    tau_I: float = 20.0     # ms
    c_EE: float = 16.0
    c_EI: float = 12.0
    c_IE: float = 15.0
    c_II: float = 3.0
    a_E: float = 1.3
    theta_E: float = 4.0
    a_I: float = 2.0
    theta_I: float = 3.7
    G: float = 0.0          # global long-range coupling gain (0 => isolated regions)


class WilsonCowanNetwork:
    """A network of Wilson-Cowan regions with long-range E->E coupling.

    coupling C: (n_regions, n_regions), C[r,s] = weight from region s onto region r
    (row r = inputs to region r). Diagonal is ignored (local handled by c_EE).
    """

    def __init__(self, n_regions: int, coupling: np.ndarray | None = None,
                 params: WilsonCowanParams | None = None, seed: int = 0):
        self.n = int(n_regions)
        self.p = params or WilsonCowanParams()
        if coupling is None:
            C = np.zeros((self.n, self.n))
        else:
            C = np.asarray(coupling, dtype=float).copy()
            assert C.shape == (self.n, self.n), "coupling must be (n_regions,n_regions)"
        np.fill_diagonal(C, 0.0)
        self.C = C
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self, E0=None, I0=None, noise0: float = 0.0):
        self.E = np.zeros(self.n) if E0 is None else np.asarray(E0, float).copy()
        self.I = np.zeros(self.n) if I0 is None else np.asarray(I0, float).copy()
        if noise0:
            self.E = np.clip(self.E + self.rng.normal(0, noise0, self.n), 0, 0.99)
            self.I = np.clip(self.I + self.rng.normal(0, noise0, self.n), 0, 0.99)
        self.t_ms = 0.0

    def step(self, dt_ms: float, drive_E=None, drive_I=None, noise: float = 0.0):
        """Advance one timestep. drive_E/drive_I: scalar or (n_regions,) external input."""
        p = self.p
        pE = np.zeros(self.n) if drive_E is None else np.asarray(drive_E, float) + np.zeros(self.n)
        pI = np.zeros(self.n) if drive_I is None else np.asarray(drive_I, float) + np.zeros(self.n)
        long_range = p.G * (self.C @ self.E)
        xE = p.c_EE * self.E - p.c_EI * self.I + long_range + pE
        xI = p.c_IE * self.E - p.c_II * self.I + pI
        dE = (-self.E + (1.0 - self.E) * _sigmoid(xE, p.a_E, p.theta_E)) / p.tau_E
        dI = (-self.I + (1.0 - self.I) * _sigmoid(xI, p.a_I, p.theta_I)) / p.tau_I
        self.E = self.E + dt_ms * dE
        self.I = self.I + dt_ms * dI
        if noise:
            self.E = self.E + self.rng.normal(0, noise, self.n)
            self.I = self.I + self.rng.normal(0, noise, self.n)
        # activities are probabilities of firing -> bounded [0,1)
        np.clip(self.E, 0.0, 0.999, out=self.E)
        np.clip(self.I, 0.0, 0.999, out=self.I)
        self.t_ms += dt_ms
        return self.E, self.I

    def run(self, dur_ms: float, dt_ms: float, drive_E_fn=None, drive_I_fn=None,
            noise: float = 0.0, record: bool = True):
        """Integrate for dur_ms. drive_*_fn(t_ms) -> scalar or (n_regions,). Returns
        dict with time (ms), E (steps,n), I (steps,n) if record else final state."""
        nsteps = int(round(dur_ms / dt_ms))
        if record:
            Erec = np.empty((nsteps, self.n))
            Irec = np.empty((nsteps, self.n))
            trec = np.empty(nsteps)
        for k in range(nsteps):
            t = self.t_ms
            dE = drive_E_fn(t) if drive_E_fn else None
            dI = drive_I_fn(t) if drive_I_fn else None
            self.step(dt_ms, dE, dI, noise=noise)
            if record:
                Erec[k] = self.E
                Irec[k] = self.I
                trec[k] = self.t_ms
        if record:
            return {"t_ms": trec, "E": Erec, "I": Irec}
        return {"E": self.E.copy(), "I": self.I.copy(), "t_ms": self.t_ms}

    # separation of simulation state vs measurement state (PRD §3.3)
    def checkpoint(self) -> dict:
        return {"E": self.E.copy(), "I": self.I.copy(), "t_ms": self.t_ms}

    def restore(self, cp: dict):
        self.E = np.asarray(cp["E"], float).copy()
        self.I = np.asarray(cp["I"], float).copy()
        self.t_ms = float(cp["t_ms"])

"""Multiscale reconstruction / information-sufficiency engine (OBRI PRD v1.7, EXP-TC03).

The central OBRI question is NOT "can we predict fMRI" but "can we recover the neural
SYSTEM that generated it." This module builds a known reference network with hidden
internal state, observes it through a ladder of increasingly degraded measurements
(full electrical -> population electrical -> fMRI-like BOLD -> BOLD+structure ->
BOLD+sparse electrical/calcium), reconstructs the generator from each, and scores the
reconstruction at THREE levels (Bassett/Sporns-style identifiability, sharpened per the
project lead):

  1. OUTPUT equivalence     — reproduces the observations it was fit to.
  2. FUNCTIONAL equivalence — predicts the true network under NEW stimuli + perturbation.
  3. INTERNAL-STATE equivalence — recovers connectivity, E/I, adaptation, hidden calcium
                                  trajectory, and time constants.

A reconstruction can pass (1)+(2) yet fail (3) — the key evidence for OBRI. The hidden
calcium state builds on EXP-NI04 (tau_Ca is unidentifiable from coarse observation but
recoverable from a direct optical calcium measurement).

Reference model (population-rate mean field with a hidden calcium/adaptation state):
    tau_E dE_k/dt = -E_k + phi( sum_j W_kj E_j - g_SK c_k + gain_k stim_k(t) )
    tau_Ca dc_k/dt = -c_k + E_k                 # calcium integrates activity (hidden)
    phi(x) = 1/(1+exp(-(x-theta)/sigma))        # known fixed transfer
Units: ms. This is the mean field of a spiking E/I network; spiking-level model mismatch
is a further test (documented, not claimed here).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np


@dataclass
class RefParams:
    W: np.ndarray            # (K,K) signed connectivity (presyn j -> postsyn k)
    gain: np.ndarray         # (K,) stimulus input gain
    g_SK: float              # calcium-adaptation (SK) strength
    tau_Ca: float            # ms, calcium time constant (hidden-state timescale)
    tau_E: float = 20.0
    theta: float = 0.3
    sigma: float = 0.12

    @property
    def K(self):
        return self.W.shape[0]


def _phi(x, theta, sigma):
    return 1.0 / (1.0 + np.exp(np.clip(-(x - theta) / sigma, -40.0, 40.0)))


def simulate(p: RefParams, stim: np.ndarray, dt: float):
    """Integrate the reference model. stim: (T,K) -> E (T,K), c (T,K)."""
    T, K = stim.shape
    E = np.zeros((T, K)); c = np.zeros((T, K))
    e = np.zeros(K); cc = np.zeros(K)
    for t in range(T):
        I = p.W @ e - p.g_SK * cc + p.gain * stim[t]
        de = (-e + _phi(I, p.theta, p.sigma)) / p.tau_E
        dc = (-cc + e) / p.tau_Ca
        e = np.clip(e + dt * de, 0.0, 1.0)
        cc = np.clip(cc + dt * dc, 0.0, 1.0)
        E[t] = e; c[t] = cc
    return E, c


def make_reference(K=4, seed=0) -> RefParams:
    """Ground-truth network: Dale-structured E/I connectivity + a hidden calcium state."""
    rng = np.random.default_rng(seed)
    is_inh = np.zeros(K, bool); is_inh[-1] = True          # last population inhibitory
    W = np.zeros((K, K))
    mask = rng.random((K, K)) < 0.6
    np.fill_diagonal(mask, False)
    mag = rng.uniform(0.4, 1.2, (K, K))
    for j in range(K):
        W[:, j] = mask[:, j] * mag[:, j] * (-1.5 if is_inh[j] else 1.0)
    gain = rng.uniform(0.5, 1.5, K)
    return RefParams(W=W, gain=gain, g_SK=0.8, tau_Ca=600.0)


def make_stimuli(K, dt, epoch_ms=3000.0, n_epoch=8, seed=1):
    """Block stimuli: each epoch drives a (random) subset of populations."""
    rng = np.random.default_rng(seed)
    steps = int(epoch_ms / dt)
    blocks = []
    for _ in range(n_epoch):
        amp = rng.uniform(0, 1.2, K) * (rng.random(K) < 0.6)
        blocks.append(np.tile(amp, (steps, 1)))
    return np.concatenate(blocks, 0)


# --------------------------- observation ladder --------------------------- #
def _gamma_hrf(dt_s, peak_s=3.0, length_s=16.0):
    t = np.arange(0, length_s, dt_s)
    a, b = (peak_s / 0.5), 0.5
    h = t ** a * np.exp(-t / b)
    return h / (h.sum() + 1e-12)


def to_bold(E, dt, tr=1.0, noise=0.03, seed=0, pool=None):
    """fMRI-like observation: spatial POOLING + HRF low-pass + TR downsample + noise.

    Real fMRI voxels pool many neural populations into fewer, noisy, hemodynamically
    blurred channels. `pool` is an (M,K) matrix mapping K populations -> M observed
    channels (default: identity = one clean channel per population, the *generous* case).
    With M<K the per-population activity is not separately observed -> the key realism that
    makes internal reconstruction a genuine inverse problem. Returns (n_tr, M).
    """
    dt_s = dt / 1000.0
    h = _gamma_hrf(dt_s)
    T, K = E.shape
    P = np.eye(K) if pool is None else np.asarray(pool, float)
    src = E @ P.T                                           # (T, M) pooled neural sources
    M = src.shape[1]
    y = np.stack([np.convolve(src[:, m], h, mode="full")[:T] for m in range(M)], 1)
    step = int(round(tr / dt_s))
    yb = y[::step]
    rng = np.random.default_rng(seed)
    yb = yb + rng.normal(0, noise * (yb.std() + 1e-9), yb.shape)
    return yb


# --------------------------- reconstruction ------------------------------- #
def _pack(p: RefParams, support=None):
    """Flatten free params -> vector. If support given, only those W entries are free."""
    if support is None:
        w = p.W.ravel()
    else:
        w = p.W[support]
    return np.concatenate([w, p.gain, [p.g_SK], [np.log(p.tau_Ca)]])


def _unpack(vec, K, support=None, sign=None):
    if support is None:
        W = vec[:K * K].reshape(K, K); off = K * K
    else:
        W = np.zeros((K, K)); W[support] = vec[:support.sum()]; off = int(support.sum())
    if sign is not None:
        W = np.abs(W) * sign                                # enforce known E/I sign (structure)
    gain = vec[off:off + K]; off += K
    g_SK = max(vec[off], 0.0); off += 1
    tau_Ca = float(np.exp(np.clip(vec[off], np.log(20.0), np.log(5000.0))))  # floor/ceiling
    return W, gain, g_SK, tau_Ca


def reconstruct(target, kind, truth: RefParams, stim, dt, *, tr=1.0,
                sparse_pop=0, restarts=3, maxiter=60, seed=0, pool=None):
    """Fit a RefParams (same class) to an observation `target` of unknown origin.

    kind: 'full' (E+c), 'pop' (E), 'bold', 'bold+struct', 'bold+calcium', 'bold+efys'.
    Returns dict: best params, all-restart output losses + internal params (for
    non-identifiability spread), and the fitted trajectories.
    """
    from scipy.optimize import minimize
    K = truth.K
    support = truth.W != 0 if "struct" in kind else None
    sign = np.sign(truth.W) if "struct" in kind else None
    rng = np.random.default_rng(seed)

    def forward(vec):
        W, gain, g_SK, tau_Ca = _unpack(vec, K, support, sign)
        p = replace(truth, W=W, gain=gain, g_SK=g_SK, tau_Ca=tau_Ca)
        return p, simulate(p, stim, dt)

    def loss(vec):
        p, (E, c) = forward(vec)
        if kind == "full":
            return float(((E - target["E"]) ** 2).mean() + ((c - target["c"]) ** 2).mean())
        if kind == "pop":
            return float(((E - target["E"]) ** 2).mean())
        # BOLD-based (extras combine: a kind may contain several of struct/calcium/efys)
        yb = to_bold(E, dt, tr=tr, noise=0.0, pool=pool)
        l = float(((yb - target["bold"]) ** 2).mean())
        if "calcium" in kind:
            l += float(((c[:, sparse_pop] - target["c_sparse"]) ** 2).mean())
        if "efys" in kind:
            l += float(((E[:, sparse_pop] - target["E_sparse"]) ** 2).mean())
        return l

    def blind_init():
        """Random init BLIND to the hidden reference params (only shapes/structure known)."""
        if support is None:
            w = rng.normal(0, 0.5, K * K)
        else:
            w = rng.uniform(0.1, 1.0, int(support.sum()))   # magnitudes only; sign from prior
        gain = rng.uniform(0.2, 1.5, K)
        g_SK = rng.uniform(0.0, 1.5)
        tau = np.log(rng.uniform(150.0, 1500.0))
        return np.concatenate([w, gain, [g_SK], [tau]])

    best = None; outs = []
    for r in range(restarts):
        x0 = blind_init()
        res = minimize(loss, x0, method="L-BFGS-B",
                       options={"maxiter": maxiter, "maxfun": maxiter * 60})
        p, (E, c) = forward(res.x)
        outs.append({"loss": float(res.fun), "W": p.W.copy(),
                     "tau_Ca": p.tau_Ca, "g_SK": p.g_SK})
        if best is None or res.fun < best["loss"]:
            best = {"loss": float(res.fun), "params": p, "E": E, "c": c}
    best["restarts"] = outs
    return best


# --------------------------- equivalence metrics -------------------------- #
def _corr(a, b):
    a = np.ravel(a) - np.mean(a); b = np.ravel(b) - np.mean(b)
    return float((a @ b) / (np.sqrt((a @ a) * (b @ b)) + 1e-12))


def observe(p: RefParams, stim, dt, kind, pool=None):
    """Produce the observable array for a given params under `stim` (noise-free)."""
    E, c = simulate(p, stim, dt)
    if kind == "full":
        return np.concatenate([E, c], 1)
    if kind == "pop":
        return E
    return to_bold(E, dt, tr=1.0, noise=0.0, pool=pool)


def output_heldout(truth: RefParams, recon: RefParams, test_stim, dt, kind, pool=None):
    """OUTPUT equivalence on HELD-OUT stimuli (not the training fit): correlate the
    reconstruction's observable against the true observable under NEW stimuli."""
    return _corr(observe(recon, test_stim, dt, kind, pool),
                 observe(truth, test_stim, dt, kind, pool))


def functional_equivalence(truth, recon, K, dt, seed=99):
    """Run BOTH under NEW stimuli + a perturbation (lesion a population); compare outputs."""
    new_stim = make_stimuli(K, dt, n_epoch=4, seed=seed)
    Et, _ = simulate(truth, new_stim, dt)
    Er, _ = simulate(recon, new_stim, dt)
    # perturbation: silence population 0's input gain
    tp = replace(truth, gain=truth.gain.copy()); tp.gain[0] = 0.0
    rp = replace(recon, gain=recon.gain.copy()); rp.gain[0] = 0.0
    Etp, _ = simulate(tp, new_stim, dt); Erp, _ = simulate(rp, new_stim, dt)
    return {"novel_stim_r": _corr(Et, Er), "perturbation_r": _corr(Etp, Erp)}


def internal_equivalence(truth: RefParams, recon: RefParams, true_c, recon_c):
    W_err = np.linalg.norm(recon.W - truth.W) / (np.linalg.norm(truth.W) + 1e-9)
    return {"W_corr": _corr(recon.W, truth.W),
            "W_rel_err": float(W_err),
            "tau_Ca_true": truth.tau_Ca, "tau_Ca_recon": recon.tau_Ca,
            "tau_Ca_rel_err": abs(recon.tau_Ca - truth.tau_Ca) / truth.tau_Ca,
            "calcium_state_r": _corr(recon_c, true_c),
            "g_SK_true": truth.g_SK, "g_SK_recon": recon.g_SK}

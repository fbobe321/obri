"""Graded biological plasticity for reconstruction-fidelity tests (OBRI PRD v1.7, EXP-TC06).

Extends the population-rate reference (reconstruct.RefParams) with a GRADED, timescale-aware
plasticity rule — not an on/off learning switch. Learning strengthens excitatory recurrent
pathways by Hebbian co-activation; a forgetting time constant returns them toward baseline,
giving learning, retention, forgetting, and recovery over different timescales:

    W_eff = W0 + M                      (M >= 0: the LEARNED component = the memory)
    tau_E dE_k/dt = -E_k + phi( (W_eff E)_k - g_SK c_k + gain_k stim_k(t) )
    tau_Ca dc_k/dt = -c_k + E_k
    dM_ij/dt = eta * E_i * E_j * is_exc_j  -  M_ij / tau_forget     (clipped to [0, w_max])

The learning rule parameters (eta, tau_forget) and the learned trajectory M(t) are HIDDEN
state to be recovered by reconstruction (EXP-TC06), never exposed to the reconstructor.
Units: ms.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from projectv.generative.reconstruct import _phi


@dataclass
class PlasticParams:
    W0: np.ndarray                 # (K,K) baseline connectivity (presyn j -> postsyn k)
    gain: np.ndarray               # (K,)
    g_SK: float
    tau_Ca: float                  # ms
    eta: float                     # learning rate (per ms, scaled)
    tau_forget: float              # ms, forgetting / retention timescale
    is_exc: np.ndarray             # (K,) excitatory presyn mask (plastic sources)
    tau_E: float = 20.0
    theta: float = 0.3
    sigma: float = 0.12
    w_max: float = 2.5

    @property
    def K(self):
        return self.W0.shape[0]


def simulate_plastic(p: PlasticParams, stim: np.ndarray, dt: float, M0=None,
                     record_M: bool = True):
    """Integrate activity + calcium + the learned component M. stim: (T,K).

    Returns dict: E (T,K), c (T,K), and either M (T,K,K) if record_M else M_final (K,K).
    M0 lets a protocol continue from a prior learned state (e.g. after a delay)."""
    T, K = stim.shape
    E = np.zeros((T, K)); C = np.zeros((T, K))
    e = np.zeros(K); cc = np.zeros(K)
    M = np.zeros((K, K)) if M0 is None else np.array(M0, float).copy()
    exc = p.is_exc.astype(float)
    Mrec = np.zeros((T, K, K)) if record_M else None
    for t in range(T):
        W_eff = p.W0 + M
        I = W_eff @ e - p.g_SK * cc + p.gain * stim[t]
        de = (-e + _phi(I, p.theta, p.sigma)) / p.tau_E
        dc = (-cc + e) / p.tau_Ca
        # Hebbian potentiation of excitatory pathways (soft-bounded) + decay (forgetting).
        # No self-connections (autapses): zero the diagonal so a population cannot grow
        # runaway self-excitation and latch.
        hebb = p.eta * np.outer(e, e) * exc[None, :] * (1.0 - M / p.w_max)
        np.fill_diagonal(hebb, 0.0)
        dM = hebb - M / p.tau_forget
        e = np.clip(e + dt * de, 0.0, 1.0)
        cc = np.clip(cc + dt * dc, 0.0, 1.0)
        M = np.clip(M + dt * dM, 0.0, p.w_max)
        E[t] = e; C[t] = cc
        if record_M:
            Mrec[t] = M
    out = {"E": E, "c": C}
    out["M"] = Mrec if record_M else M
    return out


def make_plastic_reference(K=3, seed=0) -> PlasticParams:
    """Ground-truth plastic network: Dale-structured baseline + a hidden learning rule."""
    rng = np.random.default_rng(seed)
    is_exc = np.ones(K, bool); is_exc[-1] = False          # last population inhibitory
    W0 = np.zeros((K, K))
    mask = rng.random((K, K)) < 0.6
    np.fill_diagonal(mask, False)
    mag = rng.uniform(0.3, 1.0, (K, K))
    for j in range(K):
        W0[:, j] = mask[:, j] * mag[:, j] * (1.0 if is_exc[j] else -1.5)
    gain = rng.uniform(0.6, 1.4, K)
    return PlasticParams(W0=W0, gain=gain, g_SK=0.7, tau_Ca=500.0,
                         eta=0.006, tau_forget=3000.0, is_exc=is_exc,
                         theta=0.5, w_max=0.7)


def make_learning_reference():
    """Controlled all-excitatory plastic reference for learning-reconstruction tasks
    (EXP-TC06 / OBRI-RC T3). Learnable pathway pop0->pop2 is ABSENT at baseline."""
    W0 = np.zeros((3, 3))
    W0[1, 0] = 0.45
    W0[0, 1] = 0.25
    return PlasticParams(W0=W0, gain=np.array([1.2, 0.8, 0.9]), g_SK=1.1, tau_Ca=500.0,
                         eta=0.006, tau_forget=3000.0, is_exc=np.array([True, True, True]),
                         theta=0.5, w_max=0.7)


def reconstruct_plastic(target_bolds, stims, pool, dt, template, *, plastic=True,
                        use_calcium=False, c0_targets=None, restarts=3, maxiter=60, seed=0):
    """Blind fit of plastic params (W0, gain, g_SK, tau_Ca, [eta, tau_forget]) to reproduce
    pooled BOLD across protocols. Never reads the reference's hidden params. Returns the best
    PlasticParams. `plastic=False` fixes eta=0 (the non-plastic output-predictor control)."""
    from dataclasses import replace

    from scipy.optimize import minimize

    from projectv.generative.reconstruct import to_bold
    K = template.K
    rng = np.random.default_rng(seed)

    def unpack(v):
        W0 = v[:K * K].reshape(K, K)
        gain = v[K * K:K * K + K]
        g_SK = max(v[K * K + K], 0.0)
        tau_Ca = float(np.exp(np.clip(v[K * K + K + 1], np.log(50), np.log(3000))))
        eta = float(np.exp(np.clip(v[K * K + K + 2], np.log(1e-4), np.log(0.05)))) if plastic else 0.0
        tau_f = float(np.exp(np.clip(v[K * K + K + 3], np.log(500), np.log(20000))))
        return replace(template, W0=W0, gain=gain, g_SK=g_SK, tau_Ca=tau_Ca,
                       eta=eta, tau_forget=tau_f)

    def loss(v):
        p = unpack(v)
        tot = 0.0
        for i, (st, tg) in enumerate(zip(stims, target_bolds)):
            o = simulate_plastic(p, st, dt, record_M=False)
            yb = to_bold(o["E"], dt, tr=1.0, noise=0.0, pool=pool)
            n = min(len(yb), len(tg))
            tot += float(((yb[:n] - tg[:n]) ** 2).mean())
            if use_calcium and c0_targets is not None:
                tot += float(((o["c"][:, 0][:len(c0_targets[i])] - c0_targets[i]) ** 2).mean())
        return tot

    best = None
    for _ in range(restarts):
        x0 = np.concatenate([rng.normal(0, 0.4, K * K), rng.uniform(0.3, 1.5, K),
                             [rng.uniform(0, 1.2)], [np.log(rng.uniform(100, 2000))],
                             [np.log(rng.uniform(5e-4, 0.02))], [np.log(rng.uniform(1000, 10000))]])
        r = minimize(loss, x0, method="L-BFGS-B", options={"maxiter": maxiter})
        if best is None or r.fun < best.fun:
            best = r
    return unpack(best.x)

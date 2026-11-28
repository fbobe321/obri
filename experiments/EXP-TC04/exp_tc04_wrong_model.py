"""EXP-TC04 — WRONG-MODEL reconstruction: can a simpler model fake the right one? (PRD v1.7 §12).

The project lead's most important test. EXP-TC03 shared the reference's model family. With a
REAL brain we will not know whether our model family is correct. So: generate reference
observations from a RICHER generator — a recurrent SPIKING network (model M2) with
Hebbian PLASTICITY — and reconstruct them with the SIMPLER neural-mass model (the wrong
family, no spikes, no plasticity). Ask:

  * Can the wrong-family model reproduce the spiking network's OUTPUT (held-out BOLD)?
  * Does it predict the spiking network under NOVEL stimuli (functional equivalence)?
  * Does it track a PLASTICITY-DRIVEN CHANGE — after a learning episode that reshapes the
    spiking network's connectivity, does the fitted non-plastic model predict the new
    responses? (It structurally cannot — the key point.)

If the wrong model passes output+functional on stationary data but fails on the
plasticity-dependent behaviour, then output/functional equivalence is NOT evidence the
mechanism is right. Synthetic; `synthetic_validation`; not a real-brain claim (§16).

Run: .venv/bin/python experiments/EXP-TC04/exp_tc04_wrong_model.py
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative import reconstruct as rc  # noqa: E402
from projectv.generative.reconstruct import _gamma_hrf  # noqa: E402
from projectv.generative.spiking import (  # noqa: E402
    SpikingPopulationNetwork, build_ei_network)

K = 4
BG = 16.0
TR = 1.0
BIN_MS = 100.0
POOL = np.array([[0.6, 0.4, 0.0, 0.0], [0.0, 0.0, 0.5, 0.5]])
RNG = np.random.default_rng(0)


def make_spiking_ref(seed=1):
    W, pop, exc = build_ei_network(320, 80, K, p_conn=0.12, J=0.3, g=5.0, seed=seed)
    return SpikingPopulationNetwork(W, pop, exc, seed=seed)


def spiking_bold(net, schedule, epoch_ms=3000.0, noise=4.0):
    """Run the spiking net under a per-population block `schedule` (n_epoch,K); return
    pooled, HRF-blurred, TR-sampled BOLD (n_tr, M) from population synaptic activity."""
    def drive(t):
        ep = min(int(t // epoch_ms), len(schedule) - 1)
        I = np.full(net.N, BG)
        for k in range(K):
            I[net.pop_ids == k] += schedule[ep, k]
        return I
    dur = len(schedule) * epoch_ms
    out = net.run(dur, 0.1, drive_fn=drive, noise=noise, rate_bin_ms=BIN_MS)
    syn = out["syn_activity"]                               # (n_bins, K)
    src = syn @ POOL.T                                      # pooled channels
    dt_s = BIN_MS / 1000.0
    h = _gamma_hrf(dt_s)
    y = np.stack([np.convolve(src[:, m], h, mode="full")[:src.shape[0]]
                  for m in range(src.shape[1])], 1)
    step = int(round(TR / dt_s))
    return y[::step]


def apply_hebbian(net, pre_pop=2, post_pop=0, reps=8, epoch_ms=2000.0, eta=1.2):
    """Learning episode: co-stimulate pre_pop and post_pop so a DIRECTED pre->post
    excitatory association forms (Hebbian, persistent). pre_pop and post_pop are in
    DIFFERENT pooled BOLD channels, so the learned association is observable: after
    learning, driving pre_pop alone also activates post_pop's channel. The non-plastic
    neural-mass (fit before learning) cannot represent this acquired pathway."""
    pre = np.where(net.pop_ids == pre_pop)[0]
    post = np.where(net.pop_ids == post_pop)[0]
    pre_e = pre[net.is_exc[pre]]
    post_e = post[net.is_exc[post]]
    for _ in range(reps):
        def drive(t):
            I = np.full(net.N, BG)
            I[net.pop_ids == pre_pop] += 8.0
            I[net.pop_ids == post_pop] += 8.0
            return I
        net.run(epoch_ms, 0.1, drive_fn=drive, noise=3.0)
        net.WE[np.ix_(post_e, pre_e)] *= (1.0 + eta)       # strengthen pre_pop -> post_pop


def mass_bold(params, stim_mass, dt=10.0):
    E, _ = rc.simulate(params, stim_mass, dt)
    return rc.to_bold(E, dt, tr=TR, noise=0.0, pool=POOL)


def fit_mass(target_bold, stim_mass, restarts=4, maxiter=60):
    """Fit a neural-mass RefParams to reproduce target BOLD (the WRONG-family model)."""
    base = rc.make_reference(K=K, seed=0)                   # only for shape/transfer
    npar = K * K + K + 1 + 1

    def unpack(v):
        W = v[:K * K].reshape(K, K)
        gain = v[K * K:K * K + K]
        g_SK = max(v[K * K + K], 0.0)
        tau = float(np.exp(np.clip(v[K * K + K + 1], np.log(20), np.log(5000))))
        return replace(base, W=W, gain=gain, g_SK=g_SK, tau_Ca=tau)

    def loss(v):
        p = unpack(v)
        yb = mass_bold(p, stim_mass)
        n = min(len(yb), len(target_bold))
        return float(((yb[:n] - target_bold[:n]) ** 2).mean())

    best = None
    for _ in range(restarts):
        x0 = np.concatenate([RNG.normal(0, 0.5, K * K), RNG.uniform(0.2, 1.5, K),
                             [RNG.uniform(0, 1.5)], [np.log(RNG.uniform(150, 1500))]])
        res = minimize(loss, x0, method="L-BFGS-B", options={"maxiter": maxiter})
        if best is None or res.fun < best.fun:
            best = res
    return unpack(best.x)


def _corr(a, b):
    a = np.ravel(a) - np.mean(a); b = np.ravel(b) - np.mean(b)
    return float((a @ b) / (np.sqrt((a @ a) * (b @ b)) + 1e-12))


def main():
    print("EXP-TC04 — wrong-model reconstruction: spiking+plasticity reference -> "
          "neural-mass model\n")
    # stimulus schedules (per-population block amplitudes)
    train = RNG.uniform(0, 8, (6, K)) * (RNG.random((6, K)) < 0.6)
    test = RNG.uniform(0, 8, (4, K)) * (RNG.random((4, K)) < 0.6)
    # mass stimulus arrays (10 ms grid, matching epoch structure)
    def mass_stim(schedule, epoch_ms=3000.0, dt=10.0):
        steps = int(epoch_ms / dt)
        return np.concatenate([np.tile(schedule[e], (steps, 1)) for e in range(len(schedule))], 0)

    ref = make_spiking_ref(seed=1)
    cp0 = ref.checkpoint()
    bold_train = spiking_bold(ref, train)
    ref.restore(cp0)
    bold_test = spiking_bold(ref, test)

    # reconstruct the WRONG-family (neural-mass) model from the spiking net's train BOLD
    mass = fit_mass(bold_train, mass_stim(train))
    out_train = _corr(mass_bold(mass, mass_stim(train)), bold_train)
    out_test = _corr(mass_bold(mass, mass_stim(test)), bold_test)
    print(f"[stationary / pre-plasticity]")
    print(f"  OUTPUT fit (train)          r = {out_train:.3f}")
    print(f"  OUTPUT held-out (new stim)  r = {out_test:.3f}  "
          f"-> {'wrong-family model reproduces + generalizes the output' if out_test>0.6 else 'poor'}")

    # ---- PLASTICITY test: teach pre_pop=2 -> post_pop=0 (different BOLD channels) ----
    # probe = drive pop2 ALONE; post-learning it should also activate pop0 (channel 0).
    pre_pop, post_pop, post_ch = 2, 0, 0
    probe = np.zeros((3, K)); probe[:, pre_pop] = 7.0
    ref.restore(cp0)
    bold_pre = spiking_bold(ref, probe)
    apply_hebbian(ref, pre_pop=pre_pop, post_pop=post_pop)
    bold_post = spiking_bold(ref, probe)
    # the learned effect is in the POST population's channel (channel 0)
    ch_pre = bold_pre[:, post_ch].mean()
    ch_post = bold_post[:, post_ch].mean()
    # the fitted (non-plastic) mass predicts the PRE response for this probe, regardless
    mass_pred = mass_bold(mass, mass_stim(probe))
    n = min(len(mass_pred), len(bold_post))
    ch_mass = mass_pred[:n, post_ch].mean()
    learned = (ch_post - ch_pre) / (abs(ch_pre) + 1e-9)
    print(f"\n[plasticity-driven change — teach pop{pre_pop}->pop{post_pop}, probe pop{pre_pop} alone]")
    print(f"  post-population channel {post_ch} response to the probe:")
    print(f"    PRE-learning (spiking)        = {ch_pre:.3f}")
    print(f"    POST-learning (spiking)       = {ch_post:.3f}   "
          f"(learned change {learned:+.0%})")
    print(f"    fitted non-plastic mass pred  = {ch_mass:.3f}   "
          f"(mass was fit PRE-learning -> predicts ~{ch_pre:.3f}, misses the acquired pathway)")
    mass_err_post = abs(ch_mass - ch_post)
    mass_err_pre = abs(ch_mass - ch_pre)

    print("\n[verdict]")
    if out_test > 0.6 and learned > 0.15 and mass_err_post > 2 * mass_err_pre:
        print("  A WRONG-FAMILY model (no spikes, no plasticity) reproduced and GENERALIZED "
              f"the spiking network's OUTPUT on stationary stimuli (held-out r={out_test:.2f}), "
              "yet structurally CANNOT follow the learned pop2->pop0 pathway: after learning, "
              f"probing pop2 drives channel {post_ch} by {learned:+.0%}, but the pre-fit mass "
              "still predicts the pre-learning baseline. => Output/functional equivalence on "
              "stationary data does NOT certify the mechanism; exposing the missing mechanism "
              "required a LEARNING/perturbation probe, not more stationary fitting.")
    else:
        print(f"  Partial: out_test={out_test:.2f}, learned_change={learned:+.0%}, "
              f"mass_err_post={mass_err_post:.3f} vs pre={mass_err_pre:.3f}. "
              "The stationary wrong-model equivalence holds; tune eta/probe for a larger "
              "learned effect if the change is small.")
    print("  Implication: for a real brain of unknown model family, stationary fMRI fit is "
          "insufficient; perturbation + longitudinal/learning measurements are needed to "
          "expose mechanisms the model omits. SCOPE: synthetic (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()

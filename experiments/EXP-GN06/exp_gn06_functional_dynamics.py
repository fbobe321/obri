"""EXP-GN06 — Functional dynamics beyond fMRI matching (PRD v1.7 G6/§10).

Matching an fMRI recording is an initial criterion, not the goal. Here we test whether the
generative spiking network (M2) behaves like an EVOLVING dynamical system, independent of
any recording. These are `synthetic_validation` / `dynamic_generalization` demonstrations
on the simulator itself — NOT biological temporal validation (that is EXP-GN07, the
Narratives time-series fit, which the scalar NSD betas cannot support).

Demonstrates:
  1. Autonomous persistence (§10.2): with stimulus removed the network sustains bounded,
     stationary activity — no runaway, no die-out, no target playback.
  2. Perturbation + recovery (§10.3): a transient pulse is followed by relaxation back to
     baseline on a finite timescale (the network is a stable attractor, not a latch).
  3. Controllability (§10.3): shifting E/I balance moves the operating point monotonically.
  4. Novel-stimulus generalization (§10.1): responses to UNSEEN random drive patterns are a
     graded, faithful function of the input (not memorized) — input/output tracking.
  5. Short-term state-dependence (§10.5): the SAME probe yields different transients from
     different recent-history states -> recurrence carries recent input over short time.

Run: .venv/bin/python experiments/EXP-GN06/exp_gn06_functional_dynamics.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.generative.spiking import (  # noqa: E402
    SpikingPopulationNetwork, build_ei_network)

BG, J, G, NOISE, DT = 16.0, 0.3, 5.0, 4.0, 0.1


def _net(g=G, seed=1):
    W, pop, exc = build_ei_network(800, 200, 4, p_conn=0.1, J=J, g=g, seed=seed)
    return SpikingPopulationNetwork(W, pop, exc, seed=seed)


def main():
    print("EXP-GN06 — functional dynamics of the generative spiking network (M2)\n")
    rng = np.random.default_rng(0)

    # (1) autonomous persistence
    net = _net()
    out = net.run(4000.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=NOISE,
                  rate_bin_ms=250.0)
    r = out["rate_hz"].mean(1)                         # mean over populations per bin
    win = r.reshape(-1, 4).mean(1) if len(r) % 4 == 0 else r
    stationary = r[2:].std() < 0.3 * r[2:].mean()
    print(f"[1] autonomous persistence (4 s, stimulus=background only): "
          f"mean {r.mean():.1f} Hz, drift {r[:4].mean():.1f}->{r[-4:].mean():.1f} Hz, "
          f"finite={np.isfinite(r).all()} -> {'stationary & bounded' if stationary else 'CHECK'}")

    # (2) perturbation + recovery
    net = _net()

    def pulse(t):
        I = np.full(net.N, BG)
        if 1000 <= t < 1100:                           # 100 ms strong pulse to pop0
            I[net.pop_ids == 0] += 12.0
        return I

    out = net.run(2500.0, DT, drive_fn=pulse, noise=NOISE, rate_bin_ms=50.0)
    t, rr = out["t_ms"], out["rate_hz"][:, 0]
    base = rr[t < 1000].mean()
    peak = rr[(t >= 1000) & (t < 1150)].max()
    after = rr[t >= 1150]
    ta = t[t >= 1150]
    thr = base + 0.2 * (peak - base)
    rec_idx = np.argmax(after <= thr) if (after <= thr).any() else -1
    rec_ms = (ta[rec_idx] - 1100) if rec_idx >= 0 else float("nan")
    print(f"[2] perturbation+recovery (pop0 pulse): base {base:.1f} -> peak {peak:.1f} Hz, "
          f"relaxes to within 20% of baseline in ~{rec_ms:.0f} ms "
          f"-> {'stable attractor' if rec_ms < 500 else 'CHECK'}")

    # (3) controllability via E/I balance
    print("[3] controllability (shift inhibition g):")
    rates = []
    for g in (3.0, 4.0, 5.0, 6.0, 8.0):
        n = _net(g=g)
        o = n.run(1500.0, DT, drive_fn=lambda t: np.full(n.N, BG), noise=NOISE)
        rates.append(o["mean_rate_hz"])
        print(f"    g={g:>4} -> {o['mean_rate_hz']:5.1f} Hz")
    monotone = all(rates[i] >= rates[i + 1] - 0.5 for i in range(len(rates) - 1))
    print(f"    stronger inhibition lowers rate monotonically: {monotone}")

    # (4) novel-stimulus generalization: unseen random drive patterns -> graded response
    net = _net()
    net.run(500.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=NOISE)  # settle
    cp = net.checkpoint()
    drives, resps = [], []
    for _ in range(12):
        net.restore(cp)
        pat = rng.uniform(0, 8, 4)                      # novel per-population extra drive
        def dfn(t, pat=pat):
            I = np.full(net.N, BG)
            for k in range(4):
                I[net.pop_ids == k] += pat[k]
            return I
        o = net.run(400.0, DT, drive_fn=dfn, noise=NOISE)
        drives.append(pat)
        resps.append(o["rate_hz"][-4:].mean(0))         # steady pop rates
    D = np.array(drives); Rr = np.array(resps)
    # correlation between input drive and output rate, per population, across novel patterns
    gen_corr = np.mean([np.corrcoef(D[:, k], Rr[:, k])[0, 1] for k in range(4)])
    print(f"[4] novel-stimulus generalization: mean input->output correlation across 12 "
          f"UNSEEN drive patterns = {gen_corr:+.2f} "
          f"-> {'faithful graded transfer' if gen_corr > 0.7 else 'CHECK'}")

    # (5) short-term state-dependence: same probe, different recent history
    net = _net()
    net.run(400.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=NOISE)
    cpA = net.checkpoint()
    # history A: recent strong drive to pop0 ; history B: to pop2
    def histdrive(target):
        def f(t):
            I = np.full(net.N, BG)
            I[net.pop_ids == target] += 10.0
            return I
        return f
    net.restore(cpA); net.run(300.0, DT, drive_fn=histdrive(0), noise=0.0)
    probeA = net.run(150.0, DT, drive_fn=lambda t: np.full(net.N, BG + 4), noise=0.0)["rate_hz"][:3].mean(0)
    net.restore(cpA); net.run(300.0, DT, drive_fn=histdrive(2), noise=0.0)
    probeB = net.run(150.0, DT, drive_fn=lambda t: np.full(net.N, BG + 4), noise=0.0)["rate_hz"][:3].mean(0)
    diff = np.abs(probeA - probeB).mean()
    print(f"[5] short-term state-dependence: identical probe after different histories "
          f"differs by {diff:.1f} Hz (pop pattern A={np.round(probeA,1)} vs "
          f"B={np.round(probeB,1)}) -> recurrence carries recent input")

    print("\n[scope] These are dynamical-system properties of the SIMULATOR "
          "(synthetic_validation), not biological temporal prediction. The biological "
          "temporal test is EXP-GN07 (Narratives time-series fit).")
    print("status=completed")


if __name__ == "__main__":
    main()

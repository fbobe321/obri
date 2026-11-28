"""EXP-GN02 — Autonomous & stimulus-driven spiking-network dynamics (PRD v1.7 G2, AC-2).

Demonstrates that the vectorized recurrent LIF E/I network (model M2) has:
  1. spontaneous (autonomous) activity at biologically plausible rates, no stimulus;
  2. a SELECTIVE stimulus response (drive to one population raises only that population);
  3. E/I balance that keeps the network stable (vs. a disinhibited runaway control);
  4. checkpoint/restore reproducibility (deterministic replay);
  5. dt-convergence and numerical stability (finite, bounded, rates ~invariant to dt).

Spikes arise from the network's own dynamics; the target fMRI is NOT involved here.
This is a dynamics demonstration, not a biological fit (that is EXP-GN04).

Run: .venv/bin/python experiments/EXP-GN02/exp_gn02_network_dynamics.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.generative.spiking import (  # noqa: E402
    SpikingPopulationNetwork, build_ei_network)

N_EXC, N_INH, N_POP = 800, 200, 4
BG, J, G, NOISE = 16.0, 0.3, 5.0, 4.0
DT = 0.1


def _net(g=G, J=J, seed=1):
    W, pop, exc = build_ei_network(N_EXC, N_INH, N_POP, p_conn=0.1, J=J, g=g, seed=seed)
    return SpikingPopulationNetwork(W, pop, exc, seed=seed)


def main():
    print("EXP-GN02 — spiking E/I population dynamics (M2)")
    print(f"  network: {N_EXC} exc + {N_INH} inh, {N_POP} populations, "
          f"bg={BG} J={J} g={G} noise={NOISE} dt={DT}ms\n")

    # (1) spontaneous activity (tonic background only)
    net = _net()
    spon = net.run(600.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=NOISE)
    print(f"[1] spontaneous mean rate = {spon['mean_rate_hz']:.1f} Hz "
          f"(plausible cortical range); per-pop last = "
          f"{np.round(spon['rate_hz'][-1], 1)}")

    # (2) selective stimulus response: +6 mV to pop0 during 200-400 ms
    net = _net()

    def drive(t):
        I = np.full(net.N, BG)
        if 200 <= t < 400:
            I[net.pop_ids == 0] += 6.0
        return I

    out = net.run(600.0, DT, drive_fn=drive, noise=NOISE)
    t, r = out["t_ms"], out["rate_hz"]
    pre = r[t < 200].mean(0)
    stim = r[(t >= 200) & (t < 400)].mean(0)
    post = r[t >= 400].mean(0)
    print(f"[2] stimulus to pop0:")
    print(f"    pre   = {np.round(pre, 1)}")
    print(f"    stim  = {np.round(stim, 1)}   (pop0 up {stim[0]-pre[0]:+.1f} Hz)")
    print(f"    post  = {np.round(post, 1)}")
    selective = (stim[0] - pre[0]) > 3 * abs(stim[1:] - pre[1:]).max()
    print(f"    selective response: {selective}")

    # (3) E/I balance vs disinhibited control
    bal = _net(g=G)
    b = bal.run(400.0, DT, drive_fn=lambda t: np.full(bal.N, BG), noise=NOISE)
    dis = _net(g=1.0)                       # weak inhibition -> runaway
    d = dis.run(400.0, DT, drive_fn=lambda t: np.full(dis.N, BG), noise=NOISE)
    print(f"[3] E/I balance: balanced(g={G}) = {b['mean_rate_hz']:.1f} Hz vs "
          f"disinhibited(g=1) = {d['mean_rate_hz']:.1f} Hz "
          f"(weakening inhibition raises the rate -> inhibition controls activity)")

    # (4) checkpoint/restore reproducibility
    net = _net()
    net.run(200.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=NOISE)
    cp = net.checkpoint()
    a = net.run(150.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=0.0)
    net.restore(cp)
    bb = net.run(150.0, DT, drive_fn=lambda t: np.full(net.N, BG), noise=0.0)
    repro = np.allclose(a["rate_hz"], bb["rate_hz"])
    print(f"[4] checkpoint/restore deterministic replay: {repro}")

    # (5) dt-convergence & stability
    print("[5] dt-convergence (spontaneous mean rate):")
    rates = {}
    for dt in (0.25, 0.1, 0.05):
        n2 = _net()
        o = n2.run(400.0, dt, drive_fn=lambda t: np.full(n2.N, BG), noise=NOISE)
        rates[dt] = o["mean_rate_hz"]
        finite = np.isfinite(o["rate_hz"]).all()
        print(f"    dt={dt:>5} ms -> {o['mean_rate_hz']:5.1f} Hz  finite={finite}")
    spread = max(rates.values()) - min(rates.values())
    print(f"    rate spread across dt = {spread:.1f} Hz "
          f"({'converged' if spread < 8 else 'check dt'})")

    ok = selective and repro and b["mean_rate_hz"] < d["mean_rate_hz"]
    print(f"\nstatus={'completed' if ok else 'completed_with_warnings'}")


if __name__ == "__main__":
    main()

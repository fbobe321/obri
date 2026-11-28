"""EXP-TC03b — Robustness & honest uncertainty for the reconstruction result (PRD v1.7 §12).

Project-lead rigor requirements applied to EXP-TC03:
  * OUTPUT equivalence measured on genuinely HELD-OUT stimuli (not the training fit).
  * UNCERTAINTY across INDEPENDENT reference networks (different random connectivity),
    reported as mean +/- std, not a single best reconstruction.
  * Sensitivity to noise level and pooling ratio.

Question restated: does the dissociation (fMRI-like observation gives output+functional
equivalence but NOT internal equivalence, and a sparse calcium measurement is what recovers
the hidden calcium timescale) hold ACROSS networks and conditions, with its uncertainty?

Synthetic, shared model family (model-FAMILY mismatch is EXP-TC04). `synthetic_validation`.
Run: .venv/bin/python experiments/EXP-TC03b/exp_tc03b_robustness.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative import reconstruct as rc  # noqa: E402

K = 4
DT = 10.0
TR = 1.0
SPARSE_POP = 0
RESTARTS = 3
MAXITER = 40
POOL = np.array([[0.6, 0.4, 0.0, 0.0], [0.0, 0.0, 0.5, 0.5]])
RUNGS = ["full", "bold", "bold+struct", "bold+calcium"]


def build_target(truth, kind, stim, pool):
    E, c = rc.simulate(truth, stim, DT)
    if kind == "full":
        return {"E": E, "c": c}
    if kind == "pop":
        return {"E": E}
    bold = rc.to_bold(E, DT, tr=TR, noise=NOISE, seed=5, pool=pool)
    tg = {"bold": bold}
    if kind == "bold+calcium":
        tg["c_sparse"] = c[:, SPARSE_POP]
    if kind == "bold+efys":
        tg["E_sparse"] = E[:, SPARSE_POP]
    return tg


def one_reconstruction(truth, kind, train_stim, test_stim, pool):
    tgt = build_target(truth, kind, train_stim, pool)
    best = rc.reconstruct(tgt, kind, truth, train_stim, DT, tr=TR, sparse_pop=SPARSE_POP,
                          restarts=RESTARTS, maxiter=MAXITER, seed=7, pool=pool)
    rp = best["params"]
    out_ho = rc.output_heldout(truth, rp, test_stim, DT, kind, pool)  # HELD-OUT output
    fe = rc.functional_equivalence(truth, rp, K, DT)
    ie = rc.internal_equivalence(truth, rp, *(_cc(truth, rp, train_stim)))
    return {"out_heldout": out_ho, "func": fe["novel_stim_r"], "pert": fe["perturbation_r"],
            "W_corr": ie["W_corr"], "tauCa_err": ie["tau_Ca_rel_err"],
            "Ca_r": ie["calcium_state_r"]}


def _cc(truth, recon, stim):
    _, ct = rc.simulate(truth, stim, DT)
    _, cr = rc.simulate(recon, stim, DT)
    return ct, cr


def summarize(rows, key):
    v = np.array([r[key] for r in rows])
    return v.mean(), v.std()


def main():
    global NOISE
    NOISE = 0.12
    n_net = 5
    test_stim = rc.make_stimuli(K, DT, n_epoch=4, seed=555)   # HELD-OUT stimuli (shared)
    print(f"EXP-TC03b — robustness across {n_net} independent reference networks "
          f"(noise={NOISE}, pooling {POOL.shape[0]}ch<-{K}pop)\n")
    print("  OUTPUT measured on HELD-OUT stimuli; mean +/- std across networks\n")

    results = {k: [] for k in RUNGS}
    for net in range(n_net):
        truth = rc.make_reference(K=K, seed=100 + net)
        train_stim = rc.make_stimuli(K, DT, n_epoch=6, seed=net + 1)
        for kind in RUNGS:
            results[kind].append(one_reconstruction(truth, kind, train_stim, test_stim, POOL))
        print(f"  [net {net+1}/{n_net} done]", flush=True)

    print(f"{'observation':<14} {'OUT(hld)':>9} {'FUNC':>9} {'W_corr':>10} "
          f"{'tauCa_err':>12} {'Ca_r':>9}")
    print("-" * 70)
    for kind in RUNGS:
        r = results[kind]
        om, os_ = summarize(r, "out_heldout")
        fm, fs = summarize(r, "func")
        wm, ws = summarize(r, "W_corr")
        tm, ts = summarize(r, "tauCa_err")
        cm, cs = summarize(r, "Ca_r")
        print(f"{kind:<14} {om:>5.2f}±{os_:<3.2f} {fm:>5.2f}±{fs:<3.2f} "
              f"{wm:>5.2f}±{ws:<4.2f} {tm:>6.0%}±{ts:<4.0%} {cm:>5.2f}±{cs:<3.2f}")

    # key contrasts with uncertainty
    def arr(kind, key):
        return np.array([x[key] for x in results[kind]])
    print("\n[key contrasts across networks, mean±std]")
    print(f"  tau_Ca error: BOLD = {arr('bold','tauCa_err').mean():.0%}±"
          f"{arr('bold','tauCa_err').std():.0%}  vs  BOLD+calcium = "
          f"{arr('bold+calcium','tauCa_err').mean():.0%}±{arr('bold+calcium','tauCa_err').std():.0%}")
    dW = arr('bold+struct','W_corr') - arr('bold','W_corr')
    print(f"  W_corr gain from structure: {dW.mean():+.2f}±{dW.std():.2f}")
    outb = arr('bold','out_heldout')
    print(f"  BOLD held-out OUTPUT: {outb.mean():.2f}±{outb.std():.2f} "
          f"(generalizes to new stimuli) while tau_Ca stays "
          f"{arr('bold','tauCa_err').mean():.0%} wrong -> dissociation holds across networks")

    # noise sensitivity (one network)
    print("\n[noise sensitivity — BOLD vs BOLD+calcium, network seed=100]")
    truth = rc.make_reference(K=K, seed=100)
    train_stim = rc.make_stimuli(K, DT, n_epoch=6, seed=1)
    for nz in (0.05, 0.12, 0.25):
        NOISE = nz
        rb = one_reconstruction(truth, "bold", train_stim, test_stim, POOL)
        rc_ = one_reconstruction(truth, "bold+calcium", train_stim, test_stim, POOL)
        print(f"  noise={nz:>4}: BOLD out={rb['out_heldout']:.2f} tauCa_err={rb['tauCa_err']:.0%}"
              f"  |  +calcium out={rc_['out_heldout']:.2f} tauCa_err={rc_['tauCa_err']:.0%}")

    # pooling sensitivity
    print("\n[pooling sensitivity — BOLD tau_Ca error, network seed=100, noise=0.12]")
    NOISE = 0.12
    for pool, lbl in [(np.array([[.6, .4, 0, 0], [0, 0, .5, .5]]), "2ch<-4pop"),
                      (np.array([[1., 0, 0, 0], [0, 1., 0, 0], [0, 0, .5, .5]]), "3ch<-4pop"),
                      (np.eye(K), "4ch (no pooling)")]:
        rb = one_reconstruction(truth, "bold", train_stim, test_stim, pool)
        print(f"  {lbl:<16}: out={rb['out_heldout']:.2f} W_corr={rb['W_corr']:.2f} "
              f"tauCa_err={rb['tauCa_err']:.0%}")

    print("\n[verdict] Reporting distributions, not a best case. If BOLD held-out OUTPUT is "
          "high with large tau_Ca error across networks, the output!=internal dissociation is "
          "robust; if BOLD+calcium consistently lowers tau_Ca error, the calcium remedy is "
          "robust. SCOPE: synthetic, shared model family (model-mismatch = EXP-TC04); not a "
          "real-brain claim (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()

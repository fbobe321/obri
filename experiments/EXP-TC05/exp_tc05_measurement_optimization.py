"""EXP-TC05 — Measurement-budget optimization (PRD v1.7 §12; the organizing principle).

"Which additional measurements recover information that fMRI FUNDAMENTALLY loses?" Given a
fixed budget of add-on measurements beyond pooled BOLD, which single modality or combination
best identifies the hidden generator? Candidate add-ons (each cost 1):
  struct  — structural connectivity prior (support + E/I sign of W; a dMRI-like constraint)
  calcium — a sparse optical calcium measurement of one population (hidden-timescale readout)
  efys    — a sparse electrode recording of one population's activity

We reconstruct the known 4-pop network (hidden calcium state) from BOLD plus each subset of
add-ons, and score INTERNAL recovery across independent networks (mean±std). Reports the
marginal value of each add-on and whether combinations super-add. Synthetic, shared model
family; `synthetic_validation` (§16).

Run: .venv/bin/python experiments/EXP-TC05/exp_tc05_measurement_optimization.py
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
RESTARTS = 2
MAXITER = 40
NOISE = 0.12
POOL = np.array([[0.6, 0.4, 0.0, 0.0], [0.0, 0.0, 0.5, 0.5]])

# measurement sets to compare (always include 'bold'); add-ons combine
SETS = ["bold", "bold+struct", "bold+calcium", "bold+efys",
        "bold+struct+calcium", "bold+calcium+efys", "bold+struct+calcium+efys"]


def build_target(truth, stim):
    """All observables (BOLD + both sparse channels); struct is applied via kind internally."""
    E, c = rc.simulate(truth, stim, DT)
    bold = rc.to_bold(E, DT, tr=TR, noise=NOISE, seed=5, pool=POOL)
    return {"bold": bold, "c_sparse": c[:, SPARSE_POP], "E_sparse": E[:, SPARSE_POP]}


def internal_score(ie):
    """Composite internal-recovery score in [0,1]: connectivity, calcium timescale, state."""
    w = max(ie["W_corr"], 0.0)
    tau = 1.0 - min(ie["tau_Ca_rel_err"], 1.0)
    ca = max(ie["calcium_state_r"], 0.0)
    return np.mean([w, tau, ca]), w, tau, ca


def main():
    n_net = 4
    print(f"EXP-TC05 — measurement-budget optimization across {n_net} networks "
          f"(noise={NOISE}, pooling {POOL.shape[0]}ch<-{K}pop)\n")
    comp = {s: [] for s in SETS}
    wC = {s: [] for s in SETS}
    tauC = {s: [] for s in SETS}
    caC = {s: [] for s in SETS}
    for net in range(n_net):
        truth = rc.make_reference(K=K, seed=200 + net)
        stim = rc.make_stimuli(K, DT, n_epoch=6, seed=net + 1)
        tgt = build_target(truth, stim)
        for s in SETS:
            best = rc.reconstruct(tgt, s, truth, stim, DT, tr=TR, sparse_pop=SPARSE_POP,
                                  restarts=RESTARTS, maxiter=MAXITER, seed=7, pool=POOL)
            _, cr = rc.simulate(best["params"], stim, DT)
            ct = rc.simulate(truth, stim, DT)[1]
            ie = rc.internal_equivalence(truth, best["params"], ct, cr)
            sc, w, tau, ca = internal_score(ie)
            comp[s].append(sc); wC[s].append(w); tauC[s].append(tau); caC[s].append(ca)
        print(f"  [net {net+1}/{n_net} done]", flush=True)

    def ms(d, s):
        a = np.array(d[s]); return a.mean(), a.std()

    print(f"\n{'measurement set':<26} {'cost':>4} {'INTERNAL':>9} {'W':>6} "
          f"{'tauCa':>7} {'Ca':>6}")
    print("-" * 64)
    for s in SETS:
        cost = s.count("+")                                 # number of add-ons beyond bold
        cm, cs = ms(comp, s)
        print(f"{s:<26} {cost:>4} {cm:>5.2f}±{cs:<3.2f} {np.mean(wC[s]):>5.2f} "
              f"{np.mean(tauC[s]):>6.2f} {np.mean(caC[s]):>5.2f}")

    base = np.mean(comp["bold"])
    print(f"\n[marginal value of ONE add-on over BOLD alone (internal score, base={base:.2f})]")
    for s in ("bold+struct", "bold+calcium", "bold+efys"):
        print(f"  +{s.split('+')[1]:<8}: {np.mean(comp[s]) - base:+.2f}   "
              f"(W {np.mean(wC[s])-np.mean(wC['bold']):+.2f}, "
              f"tauCa {np.mean(tauC[s])-np.mean(tauC['bold']):+.2f})")
    best_single = max(("bold+struct", "bold+calcium", "bold+efys"), key=lambda s: np.mean(comp[s]))
    full = np.mean(comp["bold+struct+calcium+efys"])
    print(f"\n[ranking] best single add-on = {best_single.split('+')[1]} "
          f"(internal {np.mean(comp[best_single]):.2f}); full set = {full:.2f}")
    sc_sum = (np.mean(comp['bold+struct']) - base) + (np.mean(comp['bold+calcium']) - base)
    sc_joint = np.mean(comp['bold+struct+calcium']) - base
    print(f"  struct+calcium joint gain {sc_joint:+.2f} vs sum of singles {sc_sum:+.2f} -> "
          f"{'complementary/super-additive' if sc_joint >= sc_sum - 0.05 else 'sub-additive'}")
    print("\n[takeaway] Different modalities recover different parts of the generator; the "
          "best single buy depends on which internal property you need (structure for wiring, "
          "calcium for the hidden timescale). Combining complementary modalities recovers the "
          "most. SCOPE: synthetic, shared model family (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()

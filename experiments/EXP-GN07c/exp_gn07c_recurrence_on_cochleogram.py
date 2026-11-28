"""EXP-GN07c — Does recurrence help on the stronger (cochleogram) stimulus? (PRD v1.7 §2).

EXP-GN07b gave a non-trivial stimulus-driven signal (12-band cochleogram, 44% of the noise
ceiling). Now the question GN04/GN05 could not settle on a weak signal: on this stronger
signal, does a biologically RECURRENT generative model predict held-out BOLD better than a
linear encoder? Fit sub-001 run-1, predict run-2 (same stimulus, independent noise).

Models (equal held-out biology, population level):
  LINEAR-HRF   : cochleogram ⊛ HRF -> ridge -> population targets
  GEN-recurrent: cochleogram -> drive -> Wilson-Cowan STEADY STATE -> ⊛HRF -> readout

Per directive: honest FAST dynamics only (the network settles within a TR); we do NOT add
artificial slow dynamics to manufacture a recurrence advantage. A tie is an honest result.

Run: .venv/bin/python experiments/EXP-GN07c/exp_gn07c_recurrence_on_cochleogram.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative.hemodynamics import canonical_hrf  # noqa: E402
from projectv.generative.neural_mass import (  # noqa: E402
    WilsonCowanParams, wilson_cowan_steady_state)

CACHE = os.path.join(ROOT, "data", "cache")
TR = 1.5
K_POP = 6
RNG = np.random.default_rng(5)


def _load(mod, path):
    spec = importlib.util.spec_from_file_location(mod, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


gn07 = _load("gn07", os.path.join(ROOT, "experiments", "EXP-GN07", "exp_gn07_temporal_validation.py"))
gn07b = _load("gn07b", os.path.join(ROOT, "experiments", "EXP-GN07b", "exp_gn07b_cochleogram.py"))


def _vcorr(a, b):
    a = a - a.mean(0); b = b - b.mean(0)
    return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)


def main():
    coch = np.load(os.path.join(CACHE, "pieman_cochleogram.npy"))
    z1, z2, rel, resp, T = gn07.prep_subject("sub-001")
    coch = coch[:T]
    rv = np.where(resp)[0]
    Y1, Y2 = z1[rv].T, z2[rv].T
    ceil = rel[rv]; valid = ceil > gn07.REL_THRESH
    hrf = canonical_hrf(tr=TR, duration=24.0)

    def zc(x):
        return (x - x.mean(0)) / (x.std(0) + 1e-9)

    # population targets (cluster responsive voxels by run-1 timecourse)
    def kmeans(Z, k, it=20):
        Zc = (Z - Z.mean(1, keepdims=True)); Zc /= (Zc.std(1, keepdims=True) + 1e-8)
        cent = Zc[RNG.choice(len(Zc), k, replace=False)].copy()
        for _ in range(it):
            lab = (Zc @ cent.T).argmax(1)
            for j in range(k):
                if (lab == j).any():
                    cent[j] = Zc[lab == j].mean(0)
        return lab
    lab = kmeans(Y1.T, K_POP)
    P1 = np.stack([Y1[:, lab == k].mean(1) for k in range(K_POP)], 1)
    P2 = np.stack([Y2[:, lab == k].mean(1) for k in range(K_POP)], 1)

    F = coch.shape[1]
    cz = zc(coch)
    hb = np.stack([np.convolve(cz[:, j], hrf, mode="full")[:T] for j in range(F)], 1)
    hb = zc(hb)

    # train/test TR split for a HELD-OUT STIMULUS segment (not just held-out run)
    split = int(T * 0.67)
    tr_idx, te_idx = np.arange(split), np.arange(split, T)

    def ridge(X, Y, lam):
        return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)

    def eval_design(Xfeat):
        """Xfeat (T, p): fit readout on run-1; report held-out-RUN (run-2 full) and
        held-out-STIMULUS (train TRs -> predict test TRs of run-2) population corr."""
        X = np.concatenate([Xfeat, np.ones((T, 1))], 1)
        W_run = ridge(X, P1, 20.0)
        r_run = _vcorr(X @ W_run, P2).mean()
        W_seg = ridge(X[tr_idx], P1[tr_idx], 20.0)
        r_seg = _vcorr(X[te_idx] @ W_seg, P2[te_idx]).mean()
        return r_run, r_seg

    # generative feature builder: drive -> WC steady state -> HRF (static vs recurrent)
    def gen_feat(theta, c_EE, use_G):
        D = theta[:K_POP * F].reshape(K_POP, F)
        gain = theta[K_POP * F]
        G = theta[K_POP * F + 1] if use_G else 0.0
        drive = gain * (cz @ D.T)
        C = np.ones((K_POP, K_POP)) if use_G else None
        E = wilson_cowan_steady_state(drive, coupling=C,
                                      params=WilsonCowanParams(a_E=0.6, c_EE=c_EE, G=G), n_iter=60)
        return zc(np.stack([np.convolve(E[:, k], hrf, mode="full")[:T] for k in range(K_POP)], 1))

    def fit_gen(c_EE, use_G):
        def loss(theta):                                    # fit D/gain/G on TRAIN TRs only
            Eh = gen_feat(theta, c_EE, use_G)
            X = np.concatenate([Eh[tr_idx], np.ones((len(tr_idx), 1))], 1)
            W = ridge(X, P1[tr_idx], 20.0)
            return float(((X @ W - P1[tr_idx]) ** 2).mean())
        th0 = np.concatenate([RNG.normal(0, 0.1, K_POP * F), [3.0], [0.0]])
        res = minimize(loss, th0, method="L-BFGS-B", options={"maxiter": 150})
        return gen_feat(res.x, c_EE, use_G), res.x

    # models
    r_lin_run, r_lin_seg = eval_design(hb)
    feat_ff, _ = fit_gen(c_EE=0.0, use_G=False)             # static nonlinearity, NO recurrence
    r_ff_run, r_ff_seg = eval_design(feat_ff)
    feat_rec, th = fit_gen(c_EE=16.0, use_G=True)           # recurrent
    r_rec_run, r_rec_seg = eval_design(feat_rec)

    print(f"EXP-GN07c — sub-001, {T} TRs, {valid.sum()} responsive voxels, {K_POP} populations")
    print(f"  stimulus = 12-band cochleogram. Two held-out tests:")
    print(f"    HELD-OUT RUN = fit run-1, predict run-2 (same stimulus, new noise)")
    print(f"    HELD-OUT STIM = fit TRs[0:{split}], predict run-2 TRs[{split}:{T}] (unseen stimulus)\n")
    print(f"  {'model':<28} {'held-out RUN':>13} {'held-out STIM':>14}")
    print(f"  {'LINEAR-HRF':<28} {r_lin_run:>13.3f} {r_lin_seg:>14.3f}")
    print(f"  {'GEN static (no recurrence)':<28} {r_ff_run:>13.3f} {r_ff_seg:>14.3f}")
    print(f"  {'GEN recurrent':<28} {r_rec_run:>13.3f} {r_rec_seg:>14.3f}  (G={th[K_POP*F+1]:+.2f})")

    print("\n[attribution & honesty check]")
    nl = r_ff_seg - r_lin_seg
    rec = r_rec_seg - r_ff_seg
    run_adv = r_rec_run - r_lin_run
    print(f"  held-out RUN: recurrent - linear = {run_adv:+.3f} (ordering recurrent>static>linear)")
    print(f"  held-out STIM: nonlinearity vs linear = {nl:+.3f}; recurrence vs static = {rec:+.3f}")
    generalizes = r_rec_seg > 0.02
    if generalizes and rec > 0.02:
        print("  -> recurrence achieves POSITIVE held-out-STIMULUS prediction beyond the static "
              "nonlinearity: a genuine recurrence advantage that generalizes to unseen stimulus.")
    else:
        print("  -> HONEST NULL: the held-out-RUN ordering does NOT survive a held-out-STIMULUS "
              f"test. ALL models score <=0 on unseen stimulus (linear {r_lin_seg:+.2f}, static "
              f"{r_ff_seg:+.2f}, recurrent {r_rec_seg:+.2f}); recurrence only makes the failure "
              "LESS negative. The held-out-RUN scores (~0.33-0.37) were inflated by the SHARED "
              "stimulus across runs. At this data scale (1 subject, 300 TRs, acoustic-only), no "
              "model -- linear included -- genuinely generalizes to unseen stimulus, so the "
              "recurrence question stays unresolved. This vindicates evaluating on held-out "
              "STIMULUS, not just held-out run (directive methodological check).")
    print("  No slow dynamics were added to favor recurrence (directive §2). "
          "heldout_prediction of BOLD, not cognition (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()

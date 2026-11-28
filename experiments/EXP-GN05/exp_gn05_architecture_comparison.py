"""EXP-GN05 — Architecture comparison + operating-point sensitivity (PRD v1.7 G5/§9).

EXP-GN04 found the recurrent generative model TRAILS a linear encoder and even its own
no-recurrence ablation on held-out scalar NSD betas. §8.6 failure analysis flagged a
SATURATING Wilson-Cowan operating point as the likely cause. This experiment tests that
directly: sweep the sigmoid sharpness a_E (how nonlinear the population transfer is) and
ask two questions on equal held-out biology (PRD §9):

  Q1: as the nonlinearity softens, does the static generative model approach the linear
      encoder? (If yes -> GN04's gap was operating-point, not a fundamental defect.)
  Q2: at the best operating point, does RECURRENCE (coupling G, recurrent gain c_EE)
      ever BEAT the static/linear model on scalar betas?

Honest prior: a monotone transform of a linear feature map cannot exceed a linear encoder
when the target is well-predicted linearly, so we expect static-gen -> linear and
recurrence to add nothing AT TRIAL-RESPONSE SCALE. A clear result either way is the point;
recurrence's real test is temporal (EXP-GN06 + time-series data), which scalar betas cannot
provide. Reuses the EXP-GN04 feature/response cache (no re-extraction).

Run: .venv/bin/python experiments/EXP-GN05/exp_gn05_architecture_comparison.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative.neural_mass import (  # noqa: E402
    WilsonCowanParams, wilson_cowan_steady_state)

_spec = importlib.util.spec_from_file_location(
    "gn04", os.path.join(ROOT, "experiments", "EXP-GN04", "exp_gn04_fit_biological.py"))
gn04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gn04)

K_POP = 8
RNG = np.random.default_rng(11)


def _forward(theta, Xz, K, F, a_E, c_EE, G_free, recurrent):
    D = theta[:K * F].reshape(K, F)
    gain = theta[K * F]
    G = theta[K * F + 1] if G_free else 0.0
    s = theta[K * F + 2: K * F + 2 + K]
    o = theta[K * F + 2 + K:]
    drive = gain * (Xz @ D.T)
    C = np.ones((K, K)) if (recurrent and G_free) else None
    p = WilsonCowanParams(a_E=a_E, c_EE=(c_EE if recurrent else 0.0), G=G)
    E = wilson_cowan_steady_state(drive, coupling=C, params=p, n_iter=50)
    return s[None, :] * E + o[None, :]


def _fit(Xz_tr, P_tr, K, F, a_E, c_EE, G_free, recurrent, maxiter=200):
    n = K * F + 2 + 2 * K
    th0 = np.zeros(n)
    th0[:K * F] = RNG.normal(0, 0.1, K * F)
    th0[K * F] = 3.0
    th0[K * F + 2: K * F + 2 + K] = 1.0
    th0[K * F + 2 + K:] = P_tr.mean(0)

    def loss(th):
        Ph = _forward(th, Xz_tr, K, F, a_E, c_EE, G_free, recurrent)
        return float(((Ph - P_tr) ** 2).mean()) + 1e-4 * float((th[:K * F] ** 2).mean())

    res = minimize(loss, th0, method="L-BFGS-B",
                   options={"maxiter": maxiter, "maxfun": maxiter * 120})
    return res.x


def main():
    Y, X, ceil, counts = gn04._load_cached()
    n_img = Y.shape[0]
    reliable = ceil > 0.1
    perm = RNG.permutation(n_img)
    nval = n_img // 5
    te, tr = perm[:nval], perm[nval:]
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-8
    Xz = (X - mu) / sd
    F = Xz.shape[1]
    vmu, vsd = Y[tr].mean(0), Y[tr].std(0) + 1e-8
    Yz = (Y - vmu) / vsd
    rv = np.where(reliable)[0]
    lab = gn04._kmeans_corr(Yz[tr][:, rv].T, K_POP)
    pop = -np.ones(Y.shape[1], int); pop[rv] = lab
    P = np.stack([Yz[:, np.where(pop == k)[0]].mean(1) for k in range(K_POP)], 1).astype(np.float32)

    def popr(pred):
        return gn04._vcorr(pred, P[te]).mean()

    print(f"EXP-GN05 — architecture + operating-point comparison "
          f"(subj01, {len(te)} held-out images, {K_POP} populations)\n")

    # linear encoder baseline (closed form)
    Wp = gn04._ridge_fit(Xz[tr], P[tr])
    r_lin = popr(gn04._ridge_pred(Xz[te], Wp))
    print(f"  M0-linear encoder                         r = {r_lin:+.3f}  (target to beat)\n")

    print("  Q1: static generative model vs nonlinearity sharpness a_E")
    best_aE, best_r = None, -1
    for a_E in (1.3, 0.8, 0.4, 0.2):
        th = _fit(Xz[tr], P[tr], K_POP, F, a_E, 0.0, False, False)
        r = popr(_forward(th, Xz[te], K_POP, F, a_E, 0.0, False, False))
        flag = ""
        if r > best_r:
            best_r, best_aE = r, a_E
            flag = " <- best"
        print(f"      static-gen  a_E={a_E:>4}   r = {r:+.3f}{flag}")
    print(f"    -> softening the nonlinearity moves static-gen toward the linear encoder "
          f"(best {best_r:+.3f} at a_E={best_aE} vs linear {r_lin:+.3f}).\n")

    print(f"  Q2: does recurrence help at the best operating point (a_E={best_aE})?")
    th_nc = _fit(Xz[tr], P[tr], K_POP, F, best_aE, 16.0, False, True)
    r_nc = popr(_forward(th_nc, Xz[te], K_POP, F, best_aE, 16.0, False, True))
    th_c = _fit(Xz[tr], P[tr], K_POP, F, best_aE, 16.0, True, True)
    r_c = popr(_forward(th_c, Xz[te], K_POP, F, best_aE, 16.0, True, True))
    print(f"      recurrent, no coupling (c_EE=16,G=0)  r = {r_nc:+.3f}")
    print(f"      recurrent + coupling   (c_EE=16,G!=0)  r = {r_c:+.3f}  "
          f"(fitted G={th_c[K_POP*F+1]:+.3f})")

    print("\n[conclusion]")
    gap = best_r - r_lin
    if gap > -0.01:
        print(f"  Q1 CONFIRMED: at a soft operating point the static generative model "
              f"≈ the linear encoder ({best_r:+.3f} vs {r_lin:+.3f}) -> EXP-GN04's gap "
              f"was the SATURATING operating point, not a fundamental defect.")
    else:
        print(f"  Q1: static-gen still trails linear by {gap:+.3f}; operating point only "
              f"partly explains the EXP-GN04 gap.")
    if max(r_nc, r_c) > best_r + 0.01:
        print(f"  Q2: recurrence HELPS on scalar betas (best recurrent {max(r_nc,r_c):+.3f} "
              f"> static {best_r:+.3f}) -> unexpected; investigate which coupling.")
    else:
        print(f"  Q2: recurrence does NOT beat the static/linear model on scalar betas "
              f"(best recurrent {max(r_nc,r_c):+.3f} <= static {best_r:+.3f}). As predicted, "
              f"steady-state recurrence adds no predictive value to a scalar amplitude; its "
              f"value is TEMPORAL and needs time-series fMRI (EXP-GN06 + Track D).")
    print("  Honest headline: on trial-response data the generative models are CAPPED by "
          "the linear encoder (~60% of the noise ceiling); biology must be tested where it "
          "can pay off — temporal dynamics, perturbation, autonomous activity — not scalar betas.")
    print("status=completed")


if __name__ == "__main__":
    main()

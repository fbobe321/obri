"""EXP-GN04 — Fit the generative network to biological fMRI; held-out test (PRD v1.7 G4).

THE FIRST CENTRAL SCIENTIFIC EXPERIMENT. Can a biologically inspired recurrent
population network be calibrated to reproduce measured NSD responses and then PREDICT
WITHHELD images — and does the biological recurrence help versus simpler models?

Scope (honest): NSD betas are single-trial GLM estimates, so this is a TRIAL-RESPONSE
experiment. The generative network's observable per trial is its fixed-point population
activity (Wilson-Cowan steady state); temporal-BOLD validation needs time-series data
(see GENERATIVE_FMRI_DATA.md). The target beta is NEVER injected: held-out prediction
is driven by the stimulus features only.

Models compared (PRD §9 / AC-6):
  M0-mean        : predict the per-voxel train mean (no stimulus)         -> floor
  M0-linear      : ridge encoder, features -> population/voxel response   -> strong baseline
  GEN-recurrent  : features -> drive -> Wilson-Cowan STEADY STATE -> readout (M1)
  GEN-norecur    : same, recurrence removed (c_EE=0, G=0) -> single static nonlinearity

Fitted params are kept small/interpretable (PRD §8.2): a feature->drive linear map, a
drive gain, a coupling gain G, and a per-population affine readout; the neuron/network
constants stay at the EXP-GN02 operating point. Evaluation: held-out voxelwise /
population correlation vs the repeat noise ceiling.

Run: .venv/bin/python experiments/EXP-GN04/exp_gn04_fit_biological.py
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

# reuse TB02's CPU feature extractor + loader
_spec = importlib.util.spec_from_file_location(
    "tb02", os.path.join(ROOT, "experiments", "EXP-TB02", "exp_tb02_image_encoding.py"))
tb02 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tb02)

CACHE = os.path.join(ROOT, "data", "cache", "gn_subj01_imgdata.npz")
K_POP = 8
RNG = np.random.default_rng(7)


def _vcorr(a, b):
    a = a - a.mean(0); b = b - b.mean(0)
    return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)


def _load_cached():
    if os.path.exists(CACHE):
        d = np.load(CACHE)
        return d["Y"], d["X"], d["ceil"], d["counts"]
    import h5py
    B, order10k, master = tb02.load()                       # n_vox x n_trials
    n_vox = B.shape[0]
    uimg, inv, counts = np.unique(order10k, return_inverse=True, return_counts=True)
    n_img = len(uimg)
    Y = np.zeros((n_img, n_vox), np.float32)
    for t in range(B.shape[1]):
        Y[inv[t]] += B[:, t]
    Y /= counts[:, None]
    master_u = master[np.array([np.nonzero(order10k == im)[0][0] for im in uimg])]
    rep2 = uimg[counts >= 2]
    h1 = np.zeros((len(rep2), n_vox), np.float32); h2 = np.zeros_like(h1)
    for i, im in enumerate(rep2):
        tr = np.nonzero(order10k == im)[0][:2]
        h1[i] = B[:, tr[0]]; h2[i] = B[:, tr[1]]
    ceil = _vcorr(h1, h2)
    print(f"extracting features for {n_img} images (cached after first run)...")
    with h5py.File(tb02.STIM, "r") as f:
        ib = f["imgBrick"]
        X = np.stack([tb02.image_features(ib[int(m) - 1]) for m in master_u]).astype(np.float32)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez(CACHE, Y=Y, X=X, ceil=ceil, counts=counts)
    return Y, X, ceil, counts


def _kmeans_corr(profiles, k, iters=25):
    """Tiny k-means on z-scored voxel response profiles (correlation space)."""
    Z = (profiles - profiles.mean(1, keepdims=True))
    Z = Z / (Z.std(1, keepdims=True) + 1e-8)
    idx = RNG.choice(len(Z), k, replace=False)
    cent = Z[idx].copy()
    lab = np.zeros(len(Z), int)
    for _ in range(iters):
        sim = Z @ cent.T                                    # correlation (centered, unit-std)
        lab = sim.argmax(1)
        for j in range(k):
            m = lab == j
            if m.any():
                cent[j] = Z[m].mean(0)
    return lab


def _ridge_fit(X, Y, lam=10.0):
    Xb = np.concatenate([X, np.ones((len(X), 1))], 1)
    A = Xb.T @ Xb + lam * np.eye(Xb.shape[1])
    return np.linalg.solve(A, Xb.T @ Y)


def _ridge_pred(X, W):
    return np.concatenate([X, np.ones((len(X), 1))], 1) @ W


def _gen_forward(theta, Xz, K, F, params, recurrent):
    """theta -> predicted population activity P_hat (n_img x K)."""
    D = theta[:K * F].reshape(K, F)
    gain = theta[K * F]
    G = theta[K * F + 1] if recurrent else 0.0
    s = theta[K * F + 2: K * F + 2 + K]
    o = theta[K * F + 2 + K:]
    drive = gain * (Xz @ D.T)                               # (n_img, K)
    C = np.ones((K, K)) if recurrent else None
    p = WilsonCowanParams(c_EE=params.c_EE if recurrent else 0.0, G=G)
    E = wilson_cowan_steady_state(drive, coupling=C, params=p, n_iter=80)
    return s[None, :] * E + o[None, :]


def _fit_gen(Xz_tr, P_tr, K, F, recurrent):
    params = WilsonCowanParams()
    n = K * F + 2 + 2 * K
    th0 = np.zeros(n)
    th0[:K * F] = RNG.normal(0, 0.1, K * F)
    th0[K * F] = 3.0                                        # drive gain
    th0[K * F + 1] = 0.0                                    # G
    th0[K * F + 2: K * F + 2 + K] = 1.0                    # readout scale
    th0[K * F + 2 + K:] = P_tr.mean(0)                     # readout offset

    def loss(th):
        Ph = _gen_forward(th, Xz_tr, K, F, params, recurrent)
        return float(((Ph - P_tr) ** 2).mean()) + 1e-4 * float((th[:K * F] ** 2).mean())

    res = minimize(loss, th0, method="L-BFGS-B",
                   options={"maxiter": 400, "maxfun": 40000})
    return res.x, params


def main():
    Y, X, ceil, counts = _load_cached()
    n_img, n_vox = Y.shape
    reliable = ceil > 0.1
    print(f"EXP-GN04 — subj01: {n_img} images, {n_vox} voxels "
          f"({reliable.sum()} reliable, ceiling>0.1)")

    # standardize features (train stats applied everywhere)
    perm = RNG.permutation(n_img)
    nval = n_img // 5
    te, tr = perm[:nval], perm[nval:]
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-8
    Xz = (X - mu) / sd
    F = Xz.shape[1]

    # z-score voxel responses on train (so correlations, not scales, are compared)
    vmu = Y[tr].mean(0); vsd = Y[tr].std(0) + 1e-8
    Yz = (Y - vmu) / vsd

    # populations from reliable voxels (correlation k-means on train responses)
    rv = np.where(reliable)[0]
    lab_r = _kmeans_corr(Yz[tr][:, rv].T, K_POP)
    pop = -np.ones(n_vox, int)
    pop[rv] = lab_r
    # population target = mean z-scored response of each cluster's reliable voxels
    P = np.zeros((n_img, K_POP), np.float32)
    for k in range(K_POP):
        vk = np.where(pop == k)[0]
        P[:, k] = Yz[:, vk].mean(1)
    print(f"  populations: sizes = {[int((pop==k).sum()) for k in range(K_POP)]}")

    # ---- population-level held-out prediction ----
    Wp = _ridge_fit(Xz[tr], P[tr])
    pred_lin = _ridge_pred(Xz[te], Wp)
    th_rec, prm = _fit_gen(Xz[tr], P[tr], K_POP, F, recurrent=True)
    th_ff, _ = _fit_gen(Xz[tr], P[tr], K_POP, F, recurrent=False)
    pred_rec = _gen_forward(th_rec, Xz[te], K_POP, F, prm, True)
    pred_ff = _gen_forward(th_ff, Xz[te], K_POP, F, prm, False)

    def popr(pred):
        return _vcorr(pred, P[te]).mean()

    print("\n[population-level held-out correlation, mean over "
          f"{K_POP} populations, n_test={len(te)} images]")
    print(f"  M0-mean       : {_vcorr(np.tile(P[tr].mean(0),(len(te),1)), P[te]).mean():+.3f}")
    print(f"  M0-linear     : {popr(pred_lin):+.3f}")
    print(f"  GEN-norecur   : {popr(pred_ff):+.3f}")
    print(f"  GEN-recurrent : {popr(pred_rec):+.3f}   (fitted G={th_rec[K_POP*F+1]:+.3f})")

    # ---- voxel-level held-out (map populations -> voxels for the generative model) ----
    # readout: each reliable voxel regressed on its population's predicted activity +
    # the full population vector (shared linear readout), fit on train.
    Ptr_hat_rec = _gen_forward(th_rec, Xz[tr], K_POP, F, prm, True)
    Wvox = _ridge_fit(Ptr_hat_rec, Yz[tr][:, rv], lam=5.0)
    Pte_hat_rec = _gen_forward(th_rec, Xz[te], K_POP, F, prm, True)
    vox_pred_gen = _ridge_pred(Pte_hat_rec, Wvox)
    # direct linear encoder features->voxels (TB02/TB03 style strong baseline)
    Wdir = _ridge_fit(Xz[tr], Yz[tr][:, rv], lam=10.0)
    vox_pred_lin = _ridge_pred(Xz[te], Wdir)

    r_gen = _vcorr(vox_pred_gen, Yz[te][:, rv])
    r_lin = _vcorr(vox_pred_lin, Yz[te][:, rv])
    cr = ceil[rv]
    valid = cr > 0.1
    print(f"\n[voxel-level held-out correlation, {valid.sum()} reliable voxels]")
    print(f"  noise ceiling (single-rep reliability) mean : {cr[valid].mean():.3f}")
    print(f"  M0-linear encoder  r = {r_lin[valid].mean():.3f}  "
          f"({r_lin[valid].mean()/cr[valid].mean()*100:.0f}% of ceiling)")
    print(f"  GEN-recurrent      r = {r_gen[valid].mean():.3f}  "
          f"({r_gen[valid].mean()/cr[valid].mean()*100:.0f}% of ceiling)")

    print("\n[interpretation]")
    gen, lin = r_gen[valid].mean(), r_lin[valid].mean()
    if gen > lin + 0.01:
        print("  Generative recurrent model PREDICTS held-out betas better than the "
              "linear encoder -> supports H2 (biological organization helps).")
    elif abs(gen - lin) <= 0.01:
        print("  Generative recurrent model TIES the linear encoder on held-out betas. "
              "At trial-response scale the steady-state dynamics neither help nor hurt "
              "prediction here -> H2 NOT supported at this data/scale (honest null); "
              "the recurrence's value must be tested with temporal/perturbation data.")
    else:
        print("  Generative model TRAILS the linear encoder -> the imposed dynamics add "
              "constraint, not predictive power, at this scale (honest partial "
              "falsification of H2 here).")
    print("  NOTE: matching betas is at most heldout_prediction; it is NOT evidence of "
          "reconstructed neurons or cognition (PRD §16).")
    print("status=completed")


if __name__ == "__main__":
    main()

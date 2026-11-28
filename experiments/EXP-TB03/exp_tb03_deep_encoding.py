#!/usr/bin/env python3
"""EXP-TB03 — do DEEP vision features predict brain activity better than Gabor? (Track B).

EXP-TB02 predicted held-out-image fMRI responses with a low-level/Gabor (V1-style)
encoder (0.59 of the noise ceiling). EXP-TB03 asks the PRD v1.5 Track-B question:
does a model that represents OBJECTS and VISUAL CONCEPTS (a pretrained CNN) predict
human visual-cortex activity better than one that only detects edges and contrast?

Same pipeline, same held-out-by-IMAGE split (seed 0) for an apples-to-apples contrast:
  * gabor      — 14 low-level + Gabor features (the EXP-TB02 baseline).
  * cnn_mid    — a mid CNN layer (mid-level form/texture), global-avg-pooled + PCA.
  * cnn_high   — the penultimate CNN layer (semantic/object), global-avg-pooled + PCA.
Ridge encoding -> per-voxel held-out r over reliable voxels, vs the repeat noise ceiling.

Compute: one-time CNN feature extraction for ~3700 images is CPU-feasible (minutes);
an internal CUDA GPU host (verified free) is reserved for GPU-bound work (foundation
models — deferred per directive). Evidence level: `biological_recording` for the
brain data; the CNN is an inductive-bias comparison, not a claim about biology.

HONESTY: better encoding = better prediction of fMRI-resolution ACTIVITY, NOT that the
brain computes like a CNN, and NOT perception/cognition.

Usage:  .venv/bin/python experiments/EXP-TB03/exp_tb03_deep_encoding.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nsd                                 # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

NSD_DIR = os.path.join(ROOT, "data", "raw", "nsd")
BETA_DIR = os.path.join(NSD_DIR, "subj01", "betas_func1pt8mm")
STIM = os.path.join(NSD_DIR, "nsd_stimuli.hdf5")
N_SESSIONS = 8
RNG = np.random.default_rng(0)


# ---- responses (reuse EXP-TB01/02 logic) ---------------------------------
def load_responses():
    roi = os.path.join(NSD_DIR, "subj01", "nsdgeneral.nii.gz")
    cols = [nsd.load_roi_voxels(os.path.join(BETA_DIR, f"betas_session{s:02d}.nii.gz"), roi)
            for s in range(1, N_SESSIONS + 1)]
    B = np.concatenate(cols, axis=1).astype(np.float32)
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order10k = nsd.trial_image_index(ed, B.shape[1])
    master = ed["subjectim"][0][order10k - 1]
    return B, order10k, master


def vcorr(a, b):
    a = a - a.mean(0); b = b - b.mean(0)
    return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)


def gabor_features_all(master_u):
    import h5py
    from scipy.signal import fftconvolve
    sz = 96
    half = 7
    y, x = np.mgrid[-half:half + 1, -half:half + 1]
    ks = []
    for theta in np.linspace(0, np.pi, 4, endpoint=False):
        for freq in (0.12, 0.30):
            sigma = 0.56 / freq
            xr = x * np.cos(theta) + y * np.sin(theta)
            g = np.exp(-(xr ** 2 + (-x * np.sin(theta) + y * np.cos(theta)) ** 2) / (2 * sigma ** 2))
            ks.append((g * np.cos(2 * np.pi * freq * xr), g * np.sin(2 * np.pi * freq * xr)))
    feats = []
    with h5py.File(STIM, "r") as f:
        ib = f["imgBrick"]
        idx = np.linspace(0, 424, sz).astype(int)
        for m in master_u:
            img = ib[int(m) - 1]
            g = img[np.ix_(idx, idx)].astype(np.float32).mean(2) / 255.0
            v = [g.mean(), g.std()] + [img[:, :, c].mean() / 255.0 for c in range(3)]
            gx, gy = np.gradient(g); v.append(float(np.sqrt(gx ** 2 + gy ** 2).mean()))
            gc = g - g.mean()
            for re, im in ks:
                e = fftconvolve(gc, re, "same") ** 2 + fftconvolve(gc, im, "same") ** 2
                v.append(float(np.sqrt(e).mean()))
            feats.append(v)
    return np.asarray(feats, np.float32)


def cnn_features_all(master_u):
    """Mid + high CNN layer features (global-avg-pooled), CPU."""
    import h5py
    import torch
    from torchvision.models import resnet18, ResNet18_Weights
    from torchvision.models.feature_extraction import create_feature_extractor
    torch.set_num_threads(os.cpu_count() or 4)
    w = ResNet18_Weights.IMAGENET1K_V1
    net = create_feature_extractor(resnet18(weights=w).eval(),
                                   return_nodes={"layer2": "mid", "avgpool": "high"})
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    mid, high = [], []
    with h5py.File(STIM, "r") as f, torch.no_grad():
        ib = f["imgBrick"]
        bs = 64
        for i in range(0, len(master_u), bs):
            chunk = master_u[i:i + bs]
            imgs = np.stack([ib[int(m) - 1] for m in chunk]).astype(np.float32) / 255.0  # b,425,425,3
            t = torch.from_numpy(imgs).permute(0, 3, 1, 2)
            t = torch.nn.functional.interpolate(t, size=224, mode="bilinear", align_corners=False)
            t = (t - mean) / std
            out = net(t)
            mid.append(out["mid"].mean((2, 3)).numpy())            # b x 128
            high.append(out["high"].squeeze(-1).squeeze(-1).numpy())  # b x 512
    return np.concatenate(mid).astype(np.float32), np.concatenate(high).astype(np.float32)


def pca_fit_transform(Xtr, Xte, k):
    mu = Xtr.mean(0)
    Xtr0, Xte0 = Xtr - mu, Xte - mu
    U, S, Vt = np.linalg.svd(Xtr0, full_matrices=False)
    k = min(k, Vt.shape[0])
    P = Vt[:k].T
    return Xtr0 @ P, Xte0 @ P


def ridge_encode(Xtr, Xte, Ytr, Yte, alpha_scale=1.0):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr = (Xtr - mu) / sd; Xte = (Xte - mu) / sd
    Xtr = np.c_[Xtr, np.ones(len(Xtr))]; Xte = np.c_[Xte, np.ones(len(Xte))]
    f = Xtr.shape[1]
    W = np.linalg.solve(Xtr.T @ Xtr + alpha_scale * len(Xtr) * np.eye(f), Xtr.T @ Ytr)
    return Xte @ W


def main() -> int:
    try:
        import torch  # noqa: F401
    except Exception:
        print("torch not installed; EXP-TB03 needs torch+torchvision (CPU ok)."); return 1
    if not os.path.exists(STIM):
        print("NSD stimuli not downloaded."); return 1

    B, order10k, master = load_responses()
    n_vox = B.shape[0]
    uimg, inv, counts = np.unique(order10k, return_inverse=True, return_counts=True)
    n_img = len(uimg)
    Y = np.zeros((n_img, n_vox), np.float32)
    for t in range(B.shape[1]):
        Y[inv[t]] += B[:, t]
    Y /= counts[:, None]
    master_u = master[np.array([np.nonzero(order10k == im)[0][0] for im in uimg])]

    # noise ceiling + reliable voxels (single-rep reliability)
    rep2 = uimg[counts >= 2]
    h1 = np.zeros((len(rep2), n_vox), np.float32); h2 = np.zeros_like(h1)
    for i, im in enumerate(rep2):
        tr = np.nonzero(order10k == im)[0][:2]; h1[i] = B[:, tr[0]]; h2[i] = B[:, tr[1]]
    ceil = vcorr(h1, h2); reliable = ceil > 0.1

    # features
    print(f"extracting features for {n_img} images (gabor + resnet18 mid/high)...")
    Xg = gabor_features_all(master_u)
    Xmid, Xhigh = cnn_features_all(master_u)

    # identical held-out-by-image split (seed 0, matches EXP-TB02)
    perm = RNG.permutation(n_img); ntest = n_img // 5
    te, trn = perm[:ntest], perm[ntest:]
    Ytr, Yte = Y[trn], Y[te]

    def summ(v, m):
        v = v[m]; v = v[np.isfinite(v)]
        meds = [np.median(RNG.choice(v, len(v))) for _ in range(800)]
        return (round(float(np.median(v)), 4), round(float(np.percentile(meds, 2.5)), 4),
                round(float(np.percentile(meds, 97.5)), 4))

    results = {}
    # gabor (no PCA)
    Pg = ridge_encode(Xg[trn], Xg[te], Ytr, Yte)
    results["gabor"] = summ(vcorr(Pg, Yte), reliable)
    # cnn mid / high (PCA to 200)
    for name, X in (("cnn_mid", Xmid), ("cnn_high", Xhigh)):
        Xtr, Xte = pca_fit_transform(X[trn], X[te], 200)
        P = ridge_encode(Xtr, Xte, Ytr, Yte)
        results[name] = summ(vcorr(P, Yte), reliable)
    cl = summ(ceil, reliable)
    frac = {k: round(results[k][0] / cl[0], 3) for k in results}
    best = max(results, key=lambda k: results[k][0])
    cnn_best = max(results["cnn_mid"][0], results["cnn_high"][0])

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-TB03 deep vs Gabor fMRI encoding (NSD subj01)")
    with reg.run("EXP-TB03", title="Do deep (object) features predict brain activity better than Gabor?",
                 seed=0, params={"dataset": "NSD subj01", "roi": "nsdgeneral",
                                 "n_images": int(n_img), "n_voxels": int(n_vox),
                                 "cnn": "resnet18 (imagenet), layer2+avgpool, PCA-200"}) as run:
        metrics = {"n_images": int(n_img), "n_reliable_voxels": int(reliable.sum()),
                   "encoding_r_reliable": results, "repeat_noise_ceiling_r": cl,
                   "fraction_of_ceiling": frac, "best_model": best,
                   "cnn_beats_gabor": bool(cnn_best > results["gabor"][2])}
        reg.log_metrics(run, metrics)
        card.record("scientific", "deep_vs_gabor_encoding",
                    f"gabor={results['gabor'][0]} cnn_mid={results['cnn_mid'][0]} "
                    f"cnn_high={results['cnn_high'][0]} (ceiling {cl[0]}); best={best}",
                    validated_against="biological_recording",
                    note="held-out-image encoding; does object/concept representation beat edges? "
                         "prediction of fMRI-resolution activity, not cognition")
        p = reg.add_artifact(run, "exp_tb03.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01, nsdgeneral: {n_img} images, {int(reliable.sum())} reliable voxels")
    print(f"  held-out-IMAGE encoding r (median over reliable voxels):")
    for k in ("gabor", "cnn_mid", "cnn_high"):
        print(f"    {k:9}: {results[k][0]} [{results[k][1]}, {results[k][2]}]  ({frac[k]} of ceiling)")
    print(f"    ceiling : {cl[0]} [{cl[1]}, {cl[2]}]")
    print(f"  best = {best}; CNN beats Gabor = {metrics['cnn_beats_gabor']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""EXP-TB02 — image-conditioned fMRI encoding, held out by IMAGE (PRD v1.5 Track B).

EXP-TB01 predicted an individual's unseen responses from repeats. EXP-TB02 goes to
the richer, stimulus-CONDITIONED question (PRD v1.5 Track B: "conditioning on
controlled visual experiences"): predict the voxel response to a PREVIOUSLY UNSEEN
IMAGE from the image's content.

Baselines before a foundation model (§3): a classic low-level visual encoder —
luminance, RMS contrast, colour, edge energy, and a small Gabor filter bank (the
V1-style model, Kay et al. 2008) — all CPU-computable. Ridge regression maps image
features -> voxel responses; evaluated on HELD-OUT IMAGES (never in training, no
leakage), vs baselines (training-mean = null; shuffled-feature) and the repeat
noise ceiling.

HONESTY (PRD v1.5 §4): predicting a ~1.8 mm / ~1.6 s fMRI pattern from low-level
image features is a level-2 (predict unseen activity), image-conditioned encoding
result — NOT visual experience, perception, or cognition. Low-level features
mainly drive early visual cortex; they are a baseline, not a model of seeing.
`validated_against=biological_recording`.

Usage:  .venv/bin/python experiments/EXP-TB02/exp_tb02_image_encoding.py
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
TR_PER_SESSION = 750
FEAT_SIZE = 96                       # downsample images for features
RNG = np.random.default_rng(0)


# ---- low-level image features (CPU) --------------------------------------
def _resize_gray(img, size):
    # nearest-neighbour downsample of a 425x425x3 uint8 image to size x size gray
    idx = np.linspace(0, img.shape[0] - 1, size).astype(int)
    g = img[np.ix_(idx, idx)].astype(np.float32).mean(2) / 255.0
    return g


def _gabor_kernels(size=15):
    ks = []
    half = size // 2
    y, x = np.mgrid[-half:half + 1, -half:half + 1]
    for theta in np.linspace(0, np.pi, 4, endpoint=False):
        for freq in (0.12, 0.30):
            sigma = 0.56 / freq
            xr = x * np.cos(theta) + y * np.sin(theta)
            g = np.exp(-(xr ** 2 + (-x * np.sin(theta) + y * np.cos(theta)) ** 2) / (2 * sigma ** 2))
            ks.append((g * np.cos(2 * np.pi * freq * xr), g * np.sin(2 * np.pi * freq * xr)))
    return ks


_KERNELS = _gabor_kernels()


def image_features(img):
    from scipy.signal import fftconvolve
    g = _resize_gray(img, FEAT_SIZE)
    feats = [g.mean(), g.std()]                               # luminance, RMS contrast
    feats += [img[:, :, c].mean() / 255.0 for c in range(3)]  # colour means
    gx, gy = np.gradient(g)
    feats.append(float(np.sqrt(gx ** 2 + gy ** 2).mean()))    # edge energy
    gc = g - g.mean()
    for re, im in _KERNELS:                                   # Gabor energy (orient x scale)
        e = fftconvolve(gc, re, mode="same") ** 2 + fftconvolve(gc, im, mode="same") ** 2
        feats.append(float(np.sqrt(e).mean()))
    return np.array(feats, np.float32)


def load():
    import h5py
    roi = os.path.join(NSD_DIR, "subj01", "nsdgeneral.nii.gz")
    cols = [nsd.load_roi_voxels(os.path.join(BETA_DIR, f"betas_session{s:02d}.nii.gz"), roi)
            for s in range(1, N_SESSIONS + 1)]
    B = np.concatenate(cols, axis=1).astype(np.float32)       # n_vox x n_trials
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order10k = nsd.trial_image_index(ed, B.shape[1])          # 1..10000 subj image
    subjectim = ed["subjectim"][0]                            # subj01 -> master 1..73000
    master = subjectim[order10k - 1]                          # trial -> imgBrick row (1-based)
    return B, order10k, master


def main() -> int:
    if not os.path.exists(STIM):
        print("NSD stimuli not downloaded."); return 1
    import h5py
    B, order10k, master = load()
    n_vox = B.shape[0]

    # per-image: average betas over presentations; track repeat count
    uimg, inv, counts = np.unique(order10k, return_inverse=True, return_counts=True)
    n_img = len(uimg)
    Y = np.zeros((n_img, n_vox), np.float32)
    for t in range(B.shape[1]):
        Y[inv[t]] += B[:, t]
    Y /= counts[:, None]
    master_u = master[np.array([np.nonzero(order10k == im)[0][0] for im in uimg])]  # imgBrick row per image

    # repeat noise ceiling (per voxel) from images with >=2 presentations
    rep2 = uimg[counts >= 2]
    h1 = np.zeros((len(rep2), n_vox), np.float32); h2 = np.zeros_like(h1)
    for i, im in enumerate(rep2):
        tr = np.nonzero(order10k == im)[0][:2]
        h1[i] = B[:, tr[0]]; h2[i] = B[:, tr[1]]
    def vcorr(a, b):
        a = a - a.mean(0); b = b - b.mean(0)
        return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)
    ceil = vcorr(h1, h2)                                      # per-voxel single-rep reliability
    reliable = ceil > 0.1

    # features for each unique image
    print(f"extracting features for {n_img} images...")
    with h5py.File(STIM, "r") as f:
        ib = f["imgBrick"]
        X = np.stack([image_features(ib[int(m) - 1]) for m in master_u]).astype(np.float32)

    # held-out split by IMAGE
    perm = RNG.permutation(n_img)
    ntest = n_img // 5
    te, trn = perm[:ntest], perm[ntest:]
    Xtr, Xte = X[trn], X[te]
    Ytr, Yte = Y[trn], Y[te]
    # z-score features (on train), add bias
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr = (Xtr - mu) / sd; Xte = (Xte - mu) / sd
    Xtr = np.c_[Xtr, np.ones(len(Xtr))]; Xte = np.c_[Xte, np.ones(len(Xte))]
    # ridge closed-form (shared across voxels)
    alpha = 1.0 * len(trn)
    f_ = Xtr.shape[1]
    W = np.linalg.solve(Xtr.T @ Xtr + alpha * np.eye(f_), Xtr.T @ Ytr)   # f x n_vox
    Pte = Xte @ W

    enc_r = vcorr(Pte, Yte)                                   # per-voxel held-out encoding r
    # baselines
    base_null = vcorr(np.repeat(Ytr.mean(0, keepdims=True), len(te), 0), Yte)   # ~0
    Xsh = Xte[RNG.permutation(len(te))]
    base_shuf = vcorr(Xsh @ W, Yte)

    def summ(v, m=None):
        v = v if m is None else v[m]
        v = v[np.isfinite(v)]
        meds = [np.median(RNG.choice(v, len(v))) for _ in range(1000)]
        return (round(float(np.median(v)), 4), round(float(np.percentile(meds, 2.5)), 4),
                round(float(np.percentile(meds, 97.5)), 4))

    enc = summ(enc_r, reliable); encall = summ(enc_r)
    nulls = summ(base_null, reliable); shuf = summ(base_shuf, reliable); cl = summ(ceil, reliable)
    # fraction of the noise ceiling explained (reliable voxels)
    frac_ceiling = round(float(enc[0] / cl[0]), 3) if cl[0] > 0 else None

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-TB02 image-conditioned fMRI encoding (NSD subj01)")
    with reg.run("EXP-TB02", title="Predict fMRI response to UNSEEN images from low-level features",
                 seed=0, params={"dataset": "NSD subj01", "roi": "nsdgeneral",
                                 "n_images": int(n_img), "n_voxels": int(n_vox),
                                 "n_features": int(X.shape[1]), "held_out": "by image (20%)"}) as run:
        metrics = {
            "n_images": int(n_img), "n_voxels": int(n_vox), "n_features": int(X.shape[1]),
            "n_reliable_voxels": int(reliable.sum()),
            "encoding_r_reliable": enc, "encoding_r_all_voxels": encall,
            "baseline_null_r": nulls, "baseline_shuffled_feature_r": shuf,
            "repeat_noise_ceiling_r": cl,
            "fraction_of_noise_ceiling": frac_ceiling,
            "beats_baselines": bool(enc[1] > max(nulls[2], shuf[2])),
        }
        reg.log_metrics(run, metrics)
        card.record("scientific", "image_conditioned_encoding",
                    f"held-out-image encoding r={enc[0]} [{enc[1]},{enc[2]}] "
                    f"(ceiling {cl[0]}; {frac_ceiling} of ceiling) vs null {nulls[0]} shuffle {shuf[0]}",
                    validated_against="biological_recording",
                    note="low-level + Gabor features -> voxel response for UNSEEN images; "
                         "early-visual encoding baseline, NOT perception/cognition")
        p = reg.add_artifact(run, "exp_tb02.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01, nsdgeneral ROI: {n_vox} voxels, {n_img} images, {X.shape[1]} low-level features")
    print(f"  held-out-IMAGE encoding (reliable voxels, n={int(reliable.sum())}):")
    print(f"    encoding r        = {enc[0]} [{enc[1]}, {enc[2]}]")
    print(f"    null baseline r   = {nulls[0]} [{nulls[1]}, {nulls[2]}]")
    print(f"    shuffled-feat r   = {shuf[0]} [{shuf[1]}, {shuf[2]}]")
    print(f"    repeat ceiling r  = {cl[0]} [{cl[1]}, {cl[2]}]   -> explains {frac_ceiling} of ceiling")
    print(f"    beats baselines   = {metrics['beats_baselines']}")
    print(f"  (image-conditioned prediction of fMRI-resolution activity -- NOT perception or cognition)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

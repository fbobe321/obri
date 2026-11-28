#!/usr/bin/env python3
"""EXP-D01 — repeated-recording signal recovery (Track D, G-D1).

PRD v1.1. Tests whether combining repeated fMRI observations of the SAME image
improves the estimate of a human subject's brain response. Uses NSD subj01,
8 downloaded sessions (6000 trials), masked to the nsdgeneral visual ROI.

For images shown >=3 times, hold out one repeat and ask: does averaging 1 vs 2
repeats predict the held-out repeat better? Report test-retest reliability vs
repeat count, the Spearman-Brown prediction, and a noise ceiling.

Honesty (PRD v1.1 §2, §7): improved reliability is better SIGNAL ESTIMATION of
a ~1.8 mm / 1.6 s fMRI measurement — NOT recovery of neurons, spatial detail
below resolution, or memories. `validated_against=biological_recording`.

Usage:  .venv/bin/python experiments/living_brain/exp_d01_repeated.py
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
N_SESSIONS = 8
TR_PER_SESSION = 750


def load_responses():
    """Return (B: n_vox x n_trials %signal, order: image idx per trial)."""
    roi = os.path.join(NSD_DIR, "subj01", "nsdgeneral.nii.gz")
    cols = []
    for s in range(1, N_SESSIONS + 1):
        nii = os.path.join(BETA_DIR, f"betas_session{s:02d}.nii.gz")
        cols.append(nsd.load_roi_voxels(nii, roi))
    B = np.concatenate(cols, axis=1)                 # n_vox x (N_SESSIONS*750)
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order = nsd.trial_image_index(ed, B.shape[1])
    return B, order


def repeat_matrices(B, order, n_rep=3):
    """Images with >= n_rep presentations -> first n_rep single-trial responses.

    Returns R: list of n_rep arrays, each (n_img x n_vox); columns aligned by image.
    """
    vals, counts = np.unique(order, return_counts=True)
    imgs = vals[counts >= n_rep]
    mats = [np.empty((len(imgs), B.shape[0]), dtype=np.float32) for _ in range(n_rep)]
    for i, img in enumerate(imgs):
        trials = np.nonzero(order == img)[0][:n_rep]
        for r in range(n_rep):
            mats[r][i] = B[:, trials[r]]
    return imgs, mats


def voxel_reliability(estimate, heldout):
    """Per-voxel Pearson correlation across images between estimate and held-out."""
    e = estimate - estimate.mean(0, keepdims=True)
    h = heldout - heldout.mean(0, keepdims=True)
    num = (e * h).sum(0)
    den = np.sqrt((e ** 2).sum(0) * (h ** 2).sum(0)) + 1e-12
    return num / den


def main() -> int:
    if not os.path.isdir(BETA_DIR) or len(os.listdir(BETA_DIR)) < N_SESSIONS:
        print("NSD betas not downloaded."); return 1
    B, order = load_responses()
    imgs, (R1, R2, R3) = repeat_matrices(B, order, n_rep=3)
    n_img, n_vox = R1.shape

    # held-out R3; estimate from k=1 (R1) and k=2 (mean R1,R2)
    rel1 = voxel_reliability(R1, R3)
    rel2 = voxel_reliability((R1 + R2) / 2.0, R3)

    # restrict headline to voxels with real signal (k=1 reliability > 0.1)
    reliable = rel1 > 0.1
    med1 = float(np.median(rel1[reliable])) if reliable.any() else float("nan")
    med2 = float(np.median(rel2[reliable])) if reliable.any() else float("nan")
    # Spearman-Brown: reliability of a 2-average predicted from single-trial r
    sb_pred = 2 * med1 / (1 + med1)

    # noise ceiling (NSD-style ncsnr from the 3 repeats)
    R = np.stack([R1, R2, R3], 0)                    # 3 x n_img x n_vox
    var_noise = R.var(0, ddof=1).mean(0)             # mean within-image variance
    var_total = R.mean(0).var(0, ddof=1)             # variance of trial-mean across images
    ncsnr = np.sqrt(np.clip(var_total - var_noise / 3.0, 0, None) / (var_noise + 1e-12))
    nc = 100 * ncsnr ** 2 / (ncsnr ** 2 + 1.0 / 3.0)  # noise ceiling (%) for 3-avg

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-D01 NSD repeated-recording reliability (subj01)")
    with reg.run("EXP-D01", title="Repeated fMRI observations improve signal estimate",
                 seed=0, params={"dataset": "NSD subj01", "sessions": N_SESSIONS,
                                 "roi": "nsdgeneral", "n_voxels": int(n_vox),
                                 "n_images_3rep": int(n_img)}) as run:
        metrics = {
            "n_images_with_3_repeats": int(n_img),
            "n_voxels_roi": int(n_vox),
            "n_reliable_voxels": int(reliable.sum()),
            "median_reliability_k1": round(med1, 4),
            "median_reliability_k2_heldout": round(med2, 4),
            "spearman_brown_pred_k2": round(sb_pred, 4),
            "reliability_gain_k1_to_k2": round(med2 - med1, 4),
            "median_noise_ceiling_pct_reliable":
                round(float(np.median(nc[reliable])), 2) if reliable.any() else None,
            "snr_improvement_factor_sqrt2": round(float(np.sqrt(2)), 3),
        }
        reg.log_metrics(run, metrics)
        card.record("scientific", "replication_accuracy", round(med2, 3),
                    validated_against="biological_recording",
                    note=f"held-out repeat prediction: k=1 r={med1:.3f} -> k=2 r={med2:.3f} "
                         f"(Spearman-Brown predicted {sb_pred:.3f})")
        card.record("scientific", "uncertainty_calibration",
                    f"noise_ceiling~{metrics['median_noise_ceiling_pct_reliable']}%",
                    validated_against="biological_recording",
                    note="NSD-style noise ceiling for a 3-repeat average over reliable voxels")
        card.record("human_reconstruction", "patch_coverage",
                    f"{int(reliable.sum())}/{int(n_vox)} reliable nsdgeneral voxels",
                    validated_against="biological_recording",
                    note="improved SIGNAL ESTIMATE, not spatial super-resolution")
        p = reg.add_artifact(run, "exp_d01.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01, {N_SESSIONS} sessions, nsdgeneral ROI: {n_vox} voxels, "
          f"{n_img} images with 3 repeats")
    print(f"  held-out repeat prediction (reliable voxels, n={int(reliable.sum())}):")
    print(f"    k=1 reliability r = {med1:.3f}")
    print(f"    k=2 reliability r = {med2:.3f}   (Spearman-Brown predicted {sb_pred:.3f})")
    print(f"    gain k1->k2        = {med2 - med1:+.3f}")
    print(f"  median noise ceiling (3-avg, reliable voxels) = "
          f"{metrics['median_noise_ceiling_pct_reliable']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

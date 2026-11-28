"""Natural Scenes Dataset (NSD) access + loaders (Track D, FR-D02/D03).

NSD is a 7T human fMRI dataset (8 subjects, thousands of natural images, many
repeated 3x). Access requires the NSD Data Access Agreement (completed by the
project owner). The S3 bucket is public-read once terms are accepted.

This module provides bounded, resumable S3 downloads and loaders for the trial
design (`nsd_expdesign.mat`), ROI masks, and single-trial betas, so repeated-
trial experiments (EXP-D01) run on a visual ROI without mirroring the dataset.

Honesty: NSD betas are GLM single-trial response *estimates*; averaging repeats
improves the signal *estimate*, which is not the same as recovering neurons or
spatial detail below the ~1.8 mm / 1.6 s resolution.
"""

from __future__ import annotations

import os
import urllib.request

import numpy as np

BASE = "https://natural-scenes-dataset.s3.amazonaws.com/"
_HEADERS = {"User-Agent": "projectv/0.1 (NSD; agreement accepted by owner)"}
BETA_SCALE = 300.0   # NSD betas stored as int16 = (signal-change %) * 300


def download(key: str, dest: str, *, verbose: bool = True) -> str:
    """Resumable download of an S3 object by key."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        if verbose:
            print(f"  [skip] {os.path.basename(dest)}")
        return dest
    resume = os.path.getsize(tmp) if os.path.exists(tmp) else 0
    req = urllib.request.Request(BASE + key, headers=dict(_HEADERS))
    if resume:
        req.add_header("Range", f"bytes={resume}-")
    mode = "ab" if resume else "wb"
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, mode) as fh:
        while True:
            buf = r.read(1 << 20)
            if not buf:
                break
            fh.write(buf)
    os.rename(tmp, dest)
    if verbose:
        print(f"  [done] {os.path.basename(dest)} ({os.path.getsize(dest)/1e9:.2f} GB)")
    return dest


def load_expdesign(path: str) -> dict:
    """Return trial design: masterordering (trial->image idx 1..10000, each 3x)."""
    from scipy.io import loadmat
    m = loadmat(path)
    return {"masterordering": m["masterordering"].ravel().astype(int),
            "sharedix": m["sharedix"].ravel().astype(int),
            "subjectim": m["subjectim"].astype(int)}


def load_roi_voxels(betas_nii: str, roi_nii: str, roi_value_min: float = 0.5):
    """Load a betas session volume masked to an ROI -> (voxels x trials) %signal.

    NSD func1pt8mm betas are 4D int16 (X,Y,Z,trials). The ROI mask shares the
    volume grid. Returns float32 array scaled to %-signal-change.
    """
    import nibabel as nib
    roi = nib.load(roi_nii).get_fdata()
    mask = roi >= roi_value_min
    img = nib.load(betas_nii)
    data = np.asanyarray(img.dataobj)            # (X,Y,Z,trials) int16
    vox = data[mask]                             # (n_vox, trials)
    return vox.astype(np.float32) / BETA_SCALE


def session_betas_key(subject: str, session: int, space: str = "func1pt8mm",
                      model: str = "betas_fithrf_GLMdenoise_RR") -> str:
    return (f"nsddata_betas/ppdata/{subject}/{space}/{model}/"
            f"betas_session{session:02d}.nii.gz")


def trial_image_index(expdesign: dict, n_trials: int) -> np.ndarray:
    """Image index (1..10000) for the first n_trials stimulus trials."""
    return expdesign["masterordering"][:n_trials]

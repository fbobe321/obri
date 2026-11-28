"""EXP-GN01 — Generative-fMRI dataset audit + leakage-safe split manifest (PRD v1.7 G1).

Audits the LOCAL NSD assets for one subject and emits an image-level train/val/test
manifest in which the held-out TEST set is the NSD "shared" images (sharedix), so a
generative model never sees a test image's response during calibration.

Honest scope: NSD func1pt8mm betas are single-trial GLM response ESTIMATES, not a
continuous BOLD time-series. This audit therefore scopes EXP-GN0x as a TRIAL-RESPONSE
experiment and records that temporal validation needs a time-series dataset.

Run:  .venv/bin/python experiments/EXP-GN01/exp_gn01_dataset_audit.py [subj01]
No heavy compute; loads the expdesign table + ROI mask header only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.living import nsd  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NSD = os.path.join(ROOT, "data", "raw", "nsd")
MANIFEST_DIR = os.path.join(ROOT, "data-manifests")
TRIALS_PER_SESSION = 750
VAL_FRACTION = 0.15
SEED = 20261111


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def _count_roi_voxels(subject: str) -> int:
    roi = os.path.join(NSD, subject, "nsdgeneral.nii.gz")
    if not os.path.exists(roi):
        return -1
    import nibabel as nib
    data = np.asanyarray(nib.load(roi).dataobj)
    return int((data >= 0.5).sum())


def audit(subject: str = "subj01") -> dict:
    expdesign = nsd.load_expdesign(os.path.join(NSD, "nsd_expdesign.mat"))
    master = expdesign["masterordering"]              # 1..10000 image slots, each <=3x
    sharedix = set(int(x) for x in expdesign["sharedix"].ravel())

    # how many sessions are actually present locally
    beta_dir = os.path.join(NSD, subject, "betas_func1pt8mm")
    sessions = sorted(
        int(f[len("betas_session"):-len(".nii.gz")])
        for f in os.listdir(beta_dir) if f.startswith("betas_session"))
    n_trials = len(sessions) * TRIALS_PER_SESSION
    trials_img = master[:n_trials]                    # image slot per trial (1-indexed)

    # repeats available locally, per image slot
    slots, counts = np.unique(trials_img, return_counts=True)
    repeat_hist = {int(c): int((counts == c).sum()) for c in np.unique(counts)}

    seen = set(int(s) for s in slots)
    test_imgs = sorted(seen & sharedix)               # withheld shared images
    trainval = sorted(seen - sharedix)
    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(trainval))
    n_val = int(round(len(trainval) * VAL_FRACTION))
    val_imgs = sorted(trainval[i] for i in perm[:n_val])
    train_imgs = sorted(trainval[i] for i in perm[n_val:])

    def _trials_for(img_set):
        s = set(img_set)
        return int(sum(1 for v in trials_img if int(v) in s))

    manifest = {
        "experiment": "EXP-GN01",
        "prd": "v1.7-G1",
        "generated": date.today().isoformat(),
        "code_commit": _git_commit(),
        "subject": subject,
        "data_form": "single_trial_glm_betas",
        "data_form_note": (
            "NSD func1pt8mm betas are per-trial GLM response ESTIMATES, NOT a "
            "continuous BOLD time-series. Scope = trial-response. Temporal BOLD "
            "validation requires a time-series dataset (not invented here)."),
        "roi": "nsdgeneral",
        "roi_voxels": _count_roi_voxels(subject),
        "sessions_local": sessions,
        "trials_local": n_trials,
        "unique_images_local": len(seen),
        "repeat_histogram_images_by_count": repeat_hist,
        "split_by": "image_slot (1..10000); test = NSD shared images (sharedix)",
        "counts": {
            "test_images": len(test_imgs), "test_trials": _trials_for(test_imgs),
            "val_images": len(val_imgs), "val_trials": _trials_for(val_imgs),
            "train_images": len(train_imgs), "train_trials": _trials_for(train_imgs),
        },
        "leakage_controls": [
            "image-level split: val/test images disjoint from train",
            "repeats kept within a split (for noise ceiling), never across splits",
            "held-out eval drives network with stimulus only; target beta never injected",
        ],
        "split": {"train_images": train_imgs, "val_images": val_imgs,
                  "test_images": test_imgs},
        "data_keys": {
            "betas": nsd.session_betas_key(subject, sessions[0]) if sessions else None,
            "roi": f"nsddata/ppdata/{subject}/func1pt8mm/roi/nsdgeneral.nii.gz",
            "expdesign": "nsddata/experiments/nsd/nsd_expdesign.mat",
        },
    }
    return manifest


def main():
    subject = sys.argv[1] if len(sys.argv) > 1 else "subj01"
    m = audit(subject)
    os.makedirs(MANIFEST_DIR, exist_ok=True)
    out = os.path.join(MANIFEST_DIR, f"gn01_{subject}_splits.json")
    with open(out, "w") as fh:
        json.dump(m, fh, indent=2)

    c = m["counts"]
    print(f"EXP-GN01 dataset audit — {subject}  (commit {m['code_commit']})")
    print(f"  data form      : {m['data_form']}  (trial-response scope)")
    print(f"  ROI (nsdgeneral): {m['roi_voxels']} voxels")
    print(f"  sessions local : {m['sessions_local']}  -> {m['trials_local']} trials")
    print(f"  unique images  : {m['unique_images_local']}")
    print(f"  repeats/image  : {m['repeat_histogram_images_by_count']}  (count:n_images)")
    print(f"  split (images) : train={c['train_images']} val={c['val_images']} "
          f"test(shared)={c['test_images']}")
    print(f"  split (trials) : train={c['train_trials']} val={c['val_trials']} "
          f"test={c['test_trials']}")
    print(f"  wrote manifest : {os.path.relpath(out, ROOT)}")
    # sanity: no image appears in two splits
    s = m["split"]
    assert not (set(s["train_images"]) & set(s["val_images"]))
    assert not (set(s["train_images"]) & set(s["test_images"]))
    assert not (set(s["val_images"]) & set(s["test_images"]))
    print("  leakage check  : OK (train/val/test image sets disjoint)")
    print("status=completed")


if __name__ == "__main__":
    main()

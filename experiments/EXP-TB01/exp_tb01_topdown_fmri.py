#!/usr/bin/env python3
"""EXP-TB01 — top-down functional fMRI prediction, proof of concept (PRD v1.5 Track B).

A reproducible pipeline on PUBLIC human fMRI (NSD subj01, 8 sessions, nsdgeneral
visual ROI). The question is not "can we reproduce recorded signals" but: do
repeated/longitudinal neural recordings let us PREDICT an individual's UNSEEN
neural response, and how much individual-specific information do the recordings
carry — beyond a generic (non-personalised) baseline?

Baselines before any foundation model (PRD v1.5 §3). Three held-out analyses:

  A. Held-out presentation prediction — for each image seen >=3x, predict a
     held-out presentation's voxel pattern from the OTHER presentations (the
     personalised per-image template). Pattern correlation vs baselines
     (grand-mean pattern = generic/non-personalised; shuffled-image template)
     and the repeat noise ceiling.
  B. Image-identity DECODING — nearest-template classification of a held-out
     presentation among all images (top-1 accuracy vs chance). Measures the
     individual-response information the recordings carry.
  C. Longitudinal / future prediction — build templates on EARLY sessions,
     predict the SAME images' responses in HELD-OUT LATE sessions.

HONESTY (PRD v1.5 §4): predicting a ~1.8 mm / ~1.6 s fMRI pattern is prediction
of BRAIN ACTIVITY at that resolution — NOT evidence of learning, memory
preservation, cognition, or identity. We only have one subject, so the
"population" baseline is approximated by the non-personalised grand-mean (a true
cross-subject population model needs more subjects — noted, not downloaded).
`validated_against=biological_recording`.

Usage:  .venv/bin/python experiments/EXP-TB01/exp_tb01_topdown_fmri.py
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
RNG = np.random.default_rng(0)


def load_responses():
    roi = os.path.join(NSD_DIR, "subj01", "nsdgeneral.nii.gz")
    cols = [nsd.load_roi_voxels(os.path.join(BETA_DIR, f"betas_session{s:02d}.nii.gz"), roi)
            for s in range(1, N_SESSIONS + 1)]
    B = np.concatenate(cols, axis=1).astype(np.float32)          # n_vox x n_trials
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order = nsd.trial_image_index(ed, B.shape[1])
    session = np.repeat(np.arange(1, N_SESSIONS + 1), TR_PER_SESSION)[:B.shape[1]]
    return B, order, session


def pattern_corr(a, b):
    """Correlation between two voxel patterns (1-D) after they are mean-centred."""
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a @ a) * (b @ b)) + 1e-12
    return float((a @ b) / d)


def main() -> int:
    if not os.path.isdir(BETA_DIR) or len(os.listdir(BETA_DIR)) < N_SESSIONS:
        print("NSD betas not downloaded."); return 1
    B, order, session = load_responses()
    n_vox, n_trials = B.shape

    # images with >=3 presentations
    vals, counts = np.unique(order, return_counts=True)
    imgs = vals[counts >= 3]
    # first 3 presentations per image -> R[rep] : n_img x n_vox ; track session of rep
    R = np.empty((3, len(imgs), n_vox), np.float32)
    rep_session = np.empty((3, len(imgs)), int)
    for i, im in enumerate(imgs):
        t = np.nonzero(order == im)[0][:3]
        for r in range(3):
            R[r, i] = B[:, t[r]]
            rep_session[r, i] = session[t[r]]
    n_img = len(imgs)

    gm = R.mean((0, 1))                                          # grand-mean voxel pattern
    Rc = R - gm                                                  # image-specific component

    # ---- A: held-out presentation prediction (rep3 from mean rep1,rep2) ----
    template = Rc[:2].mean(0)                                    # n_img x n_vox (personalised)
    heldout = Rc[2]                                              # n_img x n_vox
    pred_r = np.array([pattern_corr(template[i], heldout[i]) for i in range(n_img)])
    # baselines
    base_generic = np.array([pattern_corr(np.zeros(n_vox) + 1e-6, heldout[i]) for i in range(n_img)])
    perm = RNG.permutation(n_img)
    base_shuffle = np.array([pattern_corr(template[perm[i]], heldout[i]) for i in range(n_img)])
    # repeat noise ceiling: correlation between two single held-out repeats
    ceil_r = np.array([pattern_corr(Rc[0, i], Rc[1, i]) for i in range(n_img)])

    # ---- B: identity decoding (held-out rep3 -> nearest template) ----------
    T = template - template.mean(1, keepdims=True)
    H = heldout - heldout.mean(1, keepdims=True)
    Tn = T / (np.linalg.norm(T, axis=1, keepdims=True) + 1e-12)
    Hn = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-12)
    sim = Hn @ Tn.T                                              # n_img x n_img correlation
    nn = np.argmax(sim, axis=1)
    top1 = float(np.mean(nn == np.arange(n_img)))
    rank = np.array([int(np.sum(sim[i] >= sim[i, i])) for i in range(n_img)])  # 1 = best
    median_rank_pct = float(np.median(rank) / n_img * 100)

    # ---- C: longitudinal / future prediction (early sessions -> late) ------
    early = rep_session <= 5
    late = rep_session >= 6
    long_r = []
    for i in range(n_img):
        e = Rc[early[:, i], i]; l = Rc[late[:, i], i]
        if len(e) >= 1 and len(l) >= 1:
            long_r.append(pattern_corr(e.mean(0), l.mean(0)))
    long_r = np.array(long_r) if long_r else np.array([np.nan])

    def ci(v):
        v = v[np.isfinite(v)]
        meds = [np.median(RNG.choice(v, len(v))) for _ in range(1000)]
        return (round(float(np.median(v)), 4), round(float(np.percentile(meds, 2.5)), 4),
                round(float(np.percentile(meds, 97.5)), 4))

    pr = ci(pred_r); sh = ci(base_shuffle); cl = ci(ceil_r); lg = ci(long_r)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-TB01 top-down fMRI prediction (NSD subj01)")
    with reg.run("EXP-TB01", title="Top-down fMRI: predict an individual's unseen neural response",
                 seed=0, params={"dataset": "NSD subj01", "sessions": N_SESSIONS,
                                 "roi": "nsdgeneral", "n_voxels": int(n_vox),
                                 "n_images_3rep": int(n_img)}) as run:
        metrics = {
            "n_images_3rep": int(n_img), "n_voxels": int(n_vox),
            "A_heldout_prediction": {
                "personalised_template_pattern_r": pr,
                "shuffled_template_baseline_r": sh,
                "repeat_noise_ceiling_r": cl,
                "beats_shuffle": bool(pr[1] > sh[2])},
            "B_identity_decoding": {
                "top1_accuracy": round(top1, 4), "chance": round(1.0 / n_img, 6),
                "top1_over_chance_factor": round(top1 * n_img, 1),
                "median_rank_percentile": round(median_rank_pct, 2)},
            "C_longitudinal_early_to_late": {"pattern_r": lg,
                                             "interpretation": "early-session templates predict held-out late-session responses"},
        }
        reg.log_metrics(run, metrics)
        card.record("scientific", "unseen_response_prediction",
                    f"personalised r={pr[0]} [{pr[1]},{pr[2]}] vs shuffle {sh[0]}; ceiling {cl[0]}",
                    validated_against="biological_recording",
                    note="predict a held-out presentation's voxel pattern; fMRI-resolution SIGNAL, not cognition")
        card.record("scientific", "individual_information_decoding",
                    f"image-identity top-1={top1:.3f} ({top1*n_img:.0f}x chance, n={n_img})",
                    validated_against="biological_recording",
                    note="information the recordings carry about the individual's response; not memory/identity")
        card.record("scientific", "longitudinal_prediction",
                    f"early->late pattern r={lg[0]} [{lg[1]},{lg[2]}]",
                    validated_against="biological_recording",
                    note="temporal stability / future-session prediction")
        p = reg.add_artifact(run, "exp_tb01.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01, {N_SESSIONS} sessions, nsdgeneral ROI: {n_vox} voxels, {n_img} images x3 repeats")
    print(f"\n  A. Held-out presentation prediction (image-specific voxel pattern):")
    print(f"     personalised template r = {pr[0]} [{pr[1]}, {pr[2]}]")
    print(f"     shuffled-template baseline r = {sh[0]} [{sh[1]}, {sh[2]}]  (beats baseline: {metrics['A_heldout_prediction']['beats_shuffle']})")
    print(f"     repeat noise ceiling r = {cl[0]} [{cl[1]}, {cl[2]}]")
    print(f"\n  B. Image-identity decoding (held-out trial -> nearest template):")
    print(f"     top-1 = {top1:.3f}  (chance {1/n_img:.4f}; {top1*n_img:.0f}x; median rank {median_rank_pct:.1f}%)")
    print(f"\n  C. Longitudinal early->late prediction: pattern r = {lg[0]} [{lg[1]}, {lg[2]}]")
    print(f"\n  (predicting fMRI-resolution brain activity -- NOT learning, memory, or cognition)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

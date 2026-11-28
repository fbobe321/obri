#!/usr/bin/env python3
"""EXP-TB04 — does an individual's response CHANGE with repeated exposure, and is it
predictable? (PRD v1.5 Track B; the "predict how the brain changes through experience"
milestone).

NSD images are each shown ~3x across sessions (often days apart). We ask: as a person
sees the same image again, does the fMRI response change, and — crucially — WHICH kind
of change is it? We deliberately separate three things the directive warns not to
conflate:

  * temporary ADAPTATION  -> the change depends on RECENCY (short lag since last view);
  * FAMILIARITY / cumulative -> the change depends on cumulative exposure COUNT
                                 (presentation number) independent of lag;
  * genuine LEARNING       -> NOT claimed here (needs behavioural/retention evidence).

Measures, per image with >=3 presentations (in temporal order), over reliable voxels:
  - response MAGNITUDE (std of the voxel pattern) per presentation;
  - image-specific pattern EXPRESSION (corr with the leave-one-out template);
  - LAG (trials since the previous presentation).
Then: is there a repetition effect? does it track COUNT or LAG? and is the change
PREDICTABLE on held-out images?

HONESTY: single-subject fMRI repetition effects are classically repetition suppression
(adaptation), not learning. We report the effect and its recency/count dependence, and
do NOT equate any of them with learning or memory. `biological_recording`.

Usage:  .venv/bin/python experiments/EXP-TB04/exp_tb04_repetition_change.py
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
TR = 750
RNG = np.random.default_rng(0)


def load():
    roi = os.path.join(NSD_DIR, "subj01", "nsdgeneral.nii.gz")
    cols = [nsd.load_roi_voxels(os.path.join(BETA_DIR, f"betas_session{s:02d}.nii.gz"), roi)
            for s in range(1, N_SESSIONS + 1)]
    B = np.concatenate(cols, axis=1).astype(np.float32)
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order = nsd.trial_image_index(ed, B.shape[1])
    session = np.repeat(np.arange(1, N_SESSIONS + 1), TR)[:B.shape[1]]
    return B, order, session


def corr(a, b):
    a = a - a.mean(); b = b - b.mean()
    return float((a @ b) / (np.sqrt((a @ a) * (b @ b)) + 1e-12))


def ci(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    meds = [np.median(RNG.choice(v, len(v))) for _ in range(2000)]
    return (round(float(np.median(v)), 4), round(float(np.percentile(meds, 2.5)), 4),
            round(float(np.percentile(meds, 97.5)), 4))


def main() -> int:
    B, order, session = load()
    n_vox = B.shape[0]

    # reliable voxels from single-rep reliability
    uimg, inv, counts = np.unique(order, return_inverse=True, return_counts=True)
    rep2 = uimg[counts >= 2]
    h1 = np.zeros((len(rep2), n_vox), np.float32); h2 = np.zeros_like(h1)
    for i, im in enumerate(rep2):
        tr = np.nonzero(order == im)[0][:2]; h1[i] = B[:, tr[0]]; h2[i] = B[:, tr[1]]
    def vcorr(a, b):
        a = a - a.mean(0); b = b - b.mean(0)
        return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)
    reliable = vcorr(h1, h2) > 0.1
    rv = np.nonzero(reliable)[0]

    imgs3 = uimg[counts >= 3]
    # per image: 3 presentations in temporal order
    mag = [[], [], []]      # magnitude per presentation
    expr = [[], [], []]     # image-specific expression per presentation
    lags = [[], []]         # lag(trials) for presentations 2,3
    per_img = []            # (mag1,mag2,mag3) for held-out predictability
    for im in imgs3:
        tr = np.sort(np.nonzero(order == im)[0])[:3]
        R = [B[rv][:, t] for t in tr]                        # reliable-voxel patterns
        m = [float(np.std(x)) for x in R]
        for p in range(3):
            mag[p].append(m[p])
            others = np.mean([R[q] for q in range(3) if q != p], axis=0)
            expr[p].append(corr(R[p], others))
        lags[0].append(int(tr[1] - tr[0])); lags[1].append(int(tr[2] - tr[1]))
        per_img.append(m)
    per_img = np.array(per_img)                              # n_img x 3

    # (1) repetition effect: magnitude & expression by presentation number
    mag_by_p = [ci(mag[p]) for p in range(3)]
    expr_by_p = [ci(expr[p]) for p in range(3)]
    # normalized magnitude change p1->p3 (per image), bootstrap
    ratio31 = per_img[:, 2] / (per_img[:, 0] + 1e-9)
    ratio_ci = ci(ratio31)

    # (2) recency vs cumulative: does the drop depend on LAG?
    #   change_p = mag_p - mag_1 for p=2,3 ; correlate with lag since previous
    d2 = per_img[:, 1] - per_img[:, 0]; d3 = per_img[:, 2] - per_img[:, 1]
    lag2 = np.array(lags[0], float); lag3 = np.array(lags[1], float)
    recency_corr = corr(np.concatenate([d2, d3]), np.concatenate([lag2, lag3]))
    # count effect controlling for lag: regress mag on (presentation#, lag) pooled
    P = np.concatenate([np.full(len(imgs3), 1.0), np.full(len(imgs3), 2.0), np.full(len(imgs3), 3.0)])
    M = np.concatenate([per_img[:, 0], per_img[:, 1], per_img[:, 2]])
    L = np.concatenate([np.zeros(len(imgs3)), lag2, lag3])
    X = np.c_[np.ones_like(P), P, L]
    beta, *_ = np.linalg.lstsq(X, M, rcond=None)
    # standardized-ish coefficients
    count_coef = float(beta[1] * P.std() / (M.std() + 1e-9))
    lag_coef = float(beta[2] * L.std() / (M.std() + 1e-9))

    # (3) predictability on HELD-OUT images: does modeling the repetition gain help?
    perm = RNG.permutation(len(imgs3)); nt = len(imgs3) // 5
    te, trn = perm[:nt], perm[nt:]
    gain = float(np.median(per_img[trn, 2] / (per_img[trn, 0] + 1e-9)))   # learned p1->p3 gain
    pred_gain = per_img[te, 0] * gain
    pred_static = per_img[te, 0]                                           # assume no change
    err_gain = float(np.median(np.abs(pred_gain - per_img[te, 2])))
    err_static = float(np.median(np.abs(pred_static - per_img[te, 2])))

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-TB04 repetition change (NSD subj01)")
    with reg.run("EXP-TB04", title="Does the individual response change with repeated exposure, predictably?",
                 seed=0, params={"dataset": "NSD subj01", "roi": "nsdgeneral",
                                 "n_images_3rep": int(len(imgs3)), "n_reliable_voxels": int(reliable.sum())}) as run:
        metrics = {
            "n_images_3rep": int(len(imgs3)), "n_reliable_voxels": int(reliable.sum()),
            "magnitude_by_presentation": {f"p{p+1}": mag_by_p[p] for p in range(3)},
            "expression_by_presentation": {f"p{p+1}": expr_by_p[p] for p in range(3)},
            "magnitude_ratio_p3_over_p1": ratio_ci,
            "recency_corr_change_vs_lag": round(recency_corr, 3),
            "standardized_count_coef": round(count_coef, 3),
            "standardized_lag_coef": round(lag_coef, 3),
            "predictability": {"err_static_model": round(err_static, 4),
                               "err_repetition_gain_model": round(err_gain, 4),
                               "gain_helps": bool(err_gain < err_static),
                               "fitted_p1_to_p3_gain": round(gain, 3)},
            "interpretation": "adaptation if change tracks LAG (recency); familiarity if it tracks COUNT independent of lag; learning NOT claimed",
        }
        reg.log_metrics(run, metrics)
        card.record("scientific", "repetition_change",
                    f"magnitude p1->p3 ratio={ratio_ci[0]} [{ratio_ci[1]},{ratio_ci[2]}]; "
                    f"count_coef={count_coef:.3f} lag_coef={lag_coef:.3f} recency_r={recency_corr:.3f}",
                    validated_against="biological_recording",
                    note="repetition suppression? adaptation(lag) vs familiarity(count); NOT learning")
        card.record("scientific", "change_predictability",
                    f"held-out p3 |err| static={err_static:.3f} -> repetition-gain={err_gain:.3f} "
                    f"(gain helps={metrics['predictability']['gain_helps']})",
                    validated_against="biological_recording",
                    note="is the experience-driven change predictable on held-out images?")
        p = reg.add_artifact(run, "exp_tb04.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01, {len(imgs3)} images x3 presentations, {int(reliable.sum())} reliable voxels")
    print(f"\n  (1) Response MAGNITUDE by presentation (std over reliable voxels):")
    for p in range(3):
        print(f"       p{p+1}: {mag_by_p[p][0]} [{mag_by_p[p][1]}, {mag_by_p[p][2]}]")
    print(f"       magnitude ratio p3/p1 = {ratio_ci[0]} [{ratio_ci[1]}, {ratio_ci[2]}]  (<1 = repetition suppression)")
    print(f"  Image-specific EXPRESSION by presentation: "
          f"p1={expr_by_p[0][0]} p2={expr_by_p[1][0]} p3={expr_by_p[2][0]}")
    print(f"\n  (2) Adaptation vs familiarity: standardized count_coef={count_coef:.3f} "
          f"lag_coef={lag_coef:.3f}; recency corr(change,lag)={recency_corr:.3f}")
    print(f"\n  (3) Predictability (held-out images, |err| on p3 magnitude):")
    print(f"       static model = {err_static:.4f}  ->  repetition-gain model = {err_gain:.4f} "
          f"(gain helps = {metrics['predictability']['gain_helps']}, fitted gain={gain:.3f})")
    print(f"\n  (adaptation != familiarity != learning; learning is NOT claimed here)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

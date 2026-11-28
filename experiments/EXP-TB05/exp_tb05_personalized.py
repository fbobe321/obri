#!/usr/bin/env python3
"""EXP-TB05 — is there PERSON-SPECIFIC brain structure beyond the stimulus? (Track B).

The central PRD v1.5 question: can we predict something about a person's brain that
CANNOT be predicted from the stimulus alone — because it is specific to that
individual? With two subjects (NSD subj01 + subj02) and the SHARED images both saw,
we partition one subject's reliable response geometry into three parts:

  * STIMULUS (generic): explained by deep image features (the EXP-TB03 encoder space);
  * POPULATION (another real brain): explained by the OTHER subject's geometry;
  * PERSON-SPECIFIC: reliable structure UNIQUE to this subject beyond both.

Method is representational (RSA), so it needs NO voxel correspondence across brains
(different people have different voxels): each subject's image x image representational
dissimilarity matrix (RDM) lives in image space. We compare RDMs and do variance
partitioning against the subject's own split-half noise ceiling.

HONESTY: two subjects is the MINIMUM; "person-specific reliable structure" here means
reproducible response geometry not explained by the stimulus model or the other
subject — it is NOT a claim about memory, identity, or that we have reconstructed the
person. `biological_recording`.

Usage:  .venv/bin/python experiments/EXP-TB05/exp_tb05_personalized.py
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
STIM = os.path.join(NSD_DIR, "nsd_stimuli.hdf5")
N_SESSIONS = 8
RNG = np.random.default_rng(0)


def load_subject(subj_idx, subj_name):
    bdir = os.path.join(NSD_DIR, subj_name, "betas_func1pt8mm")
    roi = os.path.join(NSD_DIR, subj_name, "nsdgeneral.nii.gz")
    cols = [nsd.load_roi_voxels(os.path.join(bdir, f"betas_session{s:02d}.nii.gz"), roi)
            for s in range(1, N_SESSIONS + 1)]
    B = np.concatenate(cols, axis=1).astype(np.float32)
    ed = nsd.load_expdesign(os.path.join(NSD_DIR, "nsd_expdesign.mat"))
    order10k = nsd.trial_image_index(ed, B.shape[1])
    master = ed["subjectim"][subj_idx][order10k - 1]            # trial -> imgBrick row
    return B, master


def reliable_mask(B, master):
    um, counts = np.unique(master, return_counts=True)
    rep2 = um[counts >= 2]
    h1 = np.zeros((len(rep2), B.shape[0]), np.float32); h2 = np.zeros_like(h1)
    for i, m in enumerate(rep2):
        tr = np.nonzero(master == m)[0][:2]; h1[i] = B[:, tr[0]]; h2[i] = B[:, tr[1]]
    a = h1 - h1.mean(0); b = h2 - h2.mean(0)
    rel = (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)
    return rel > 0.1


def rdm(X):
    """lower-triangle of 1 - correlation RDM for rows of X (images x voxels)."""
    C = np.corrcoef(X)
    iu = np.tril_indices(len(X), -1)
    return (1 - C)[iu]


def deep_feature_rdm(master_shared):
    import torch
    from torchvision.models import resnet18, ResNet18_Weights
    from torchvision.models.feature_extraction import create_feature_extractor
    import h5py
    net = create_feature_extractor(resnet18(weights=ResNet18_Weights.IMAGENET1K_V1).eval(),
                                   return_nodes={"avgpool": "h"})
    mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
    feats = []
    with h5py.File(STIM, "r") as f, torch.no_grad():
        ib = f["imgBrick"]
        for i in range(0, len(master_shared), 64):
            ch = master_shared[i:i + 64]
            im = np.stack([ib[int(m) - 1] for m in ch]).astype(np.float32) / 255.0
            t = torch.from_numpy(im).permute(0, 3, 1, 2)
            t = torch.nn.functional.interpolate(t, 224, mode="bilinear", align_corners=False)
            feats.append(net((t - mean) / std)["h"].squeeze(-1).squeeze(-1).numpy())
    return rdm(np.concatenate(feats))


def avg_response(B, master, imgs, half=None):
    """repeat-averaged response per image (optionally a repeat half)."""
    Y = np.zeros((len(imgs), B.shape[0]), np.float32)
    for i, m in enumerate(imgs):
        tr = np.nonzero(master == m)[0]
        if half == 0:
            tr = tr[::2]
        elif half == 1:
            tr = tr[1::2]
        Y[i] = B[:, tr].mean(1)
    return Y


def main() -> int:
    for subj in ("subj01", "subj02"):
        if not os.path.isdir(os.path.join(NSD_DIR, subj, "betas_func1pt8mm")):
            print(f"{subj} betas not downloaded."); return 1
    B1, m1 = load_subject(0, "subj01")
    B2, m2 = load_subject(1, "subj02")
    rel1, rel2 = reliable_mask(B1, m1), reliable_mask(B2, m2)

    # shared images seen >=3x by BOTH subjects (for split-half ceiling)
    u1, c1 = np.unique(m1, return_counts=True); u2, c2 = np.unique(m2, return_counts=True)
    s1 = set(u1[c1 >= 3].tolist()); s2 = set(u2[c2 >= 3].tolist())
    shared = np.array(sorted(s1 & s2))
    if len(shared) < 20:
        print(f"only {len(shared)} shared images >=3x in both; need >=20"); return 1

    Y1 = avg_response(B1, m1, shared)[:, rel1]
    Y2 = avg_response(B2, m2, shared)[:, rel2]
    rdm1, rdm2 = rdm(Y1), rdm(Y2)
    # subj02 split-half ceiling (person-specific reliable geometry)
    Y2a = avg_response(B2, m2, shared, half=0)[:, rel2]
    Y2b = avg_response(B2, m2, shared, half=1)[:, rel2]
    rdm2a, rdm2b = rdm(Y2a), rdm(Y2b)
    print(f"deep features for {len(shared)} shared images...")
    rdmF = deep_feature_rdm(shared)

    def rz(a, b):
        return float(np.corrcoef(a, b)[0, 1])

    # correlations among RDMs (Pearson on the dissimilarity vectors)
    r_cross = rz(rdm1, rdm2)              # population: another brain
    r_feat = rz(rdmF, rdm2)              # stimulus/generic
    r_ceiling = rz(rdm2a, rdm2b)        # subj02 split-half (reliable-geometry ceiling)

    # variance partitioning of subj02 RDM: features, +subj01 (population), unique
    def r2(preds):
        X = np.c_[np.ones(len(rdm2)), *preds]
        beta, *_ = np.linalg.lstsq(X, rdm2, rcond=None)
        pred = X @ beta
        ss = 1 - np.sum((rdm2 - pred) ** 2) / np.sum((rdm2 - rdm2.mean()) ** 2)
        return float(ss)
    r2_feat = r2([rdmF])
    r2_feat_pop = r2([rdmF, rdm1])
    ceiling_r2 = r_ceiling ** 2 if r_ceiling > 0 else 0.0
    # person-specific reliable structure = (reliable total) - (explained by features+pop),
    # expressed as fraction of the split-half ceiling
    person_specific_frac = round(float(max(0.0, (ceiling_r2 - r2_feat_pop)) / (ceiling_r2 + 1e-9)), 3)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-TB05 personalized / person-specific structure (NSD subj01+02)")
    with reg.run("EXP-TB05", title="Is there person-specific brain structure beyond the stimulus?",
                 seed=0, params={"subjects": ["subj01", "subj02"], "roi": "nsdgeneral",
                                 "n_shared_images": int(len(shared)),
                                 "n_reliable_vox": {"subj01": int(rel1.sum()), "subj02": int(rel2.sum())}}) as run:
        metrics = {
            "n_shared_images": int(len(shared)),
            "rdm_corr_cross_subject_population": round(r_cross, 4),
            "rdm_corr_stimulus_features": round(r_feat, 4),
            "rdm_corr_subj02_split_half_ceiling": round(r_ceiling, 4),
            "variance_partition_of_subj02_geometry": {
                "R2_features_only": round(r2_feat, 4),
                "R2_features_plus_population": round(r2_feat_pop, 4),
                "R2_ceiling_split_half": round(ceiling_r2, 4),
                "person_specific_fraction_of_ceiling": person_specific_frac},
            "interpretation": "person-specific = reliable response geometry NOT explained by the deep-feature stimulus model OR the other subject; two subjects is minimal; NOT memory/identity",
        }
        reg.log_metrics(run, metrics)
        card.record("scientific", "person_specific_structure",
                    f"subj02 geometry: features R2={r2_feat:.3f}, +population R2={r2_feat_pop:.3f}, "
                    f"ceiling R2={ceiling_r2:.3f}; person-specific = {person_specific_frac} of ceiling",
                    validated_against="biological_recording",
                    note="can we predict something person-specific BEYOND the stimulus and a generic brain? (RSA, 2 subjects)")
        p = reg.add_artifact(run, "exp_tb05.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  NSD subj01+subj02, {len(shared)} shared images x3; "
          f"reliable vox subj01={int(rel1.sum())} subj02={int(rel2.sum())}")
    print(f"  Representational-geometry correlations with subj02 (RSA):")
    print(f"    stimulus deep-features r = {r_feat:.3f}")
    print(f"    other subject (population) r = {r_cross:.3f}")
    print(f"    subj02 split-half ceiling r = {r_ceiling:.3f}")
    print(f"  Variance partition of subj02 geometry:")
    print(f"    R2 features only          = {r2_feat:.3f}")
    print(f"    R2 features + population   = {r2_feat_pop:.3f}")
    print(f"    R2 ceiling (split-half)    = {ceiling_r2:.3f}")
    print(f"    => PERSON-SPECIFIC reliable structure = {person_specific_frac} of the ceiling")
    print(f"  (person-specific = reliable geometry beyond stimulus+other-brain; NOT memory/identity)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

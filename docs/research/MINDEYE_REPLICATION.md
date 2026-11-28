# EXP-ME01 — MindEye / MindEye2 Architecture Audit & Staged Replication Plan

**Date:** 2026-11-11 · **PRD:** v1.6 Workstream B1 · **Status:** reference audit (Stage 1 in progress)

> OBRI **builds on** MindEye/MindEye2 rather than reinventing fMRI→image decoding. This
> document audits the reference implementations, their licenses, and resource needs, maps
> them to OBRI's existing NSD baselines, and defines a **staged**, resource-constrained
> replication — **held-out validation and honest evidence levels throughout**. Critically,
> we separate *information recovered from the fMRI signal* from *content supplied by the
> pretrained generative model*: a reconstructed image can look right because of SDXL's
> priors, not because the brain recording contained that detail.

## 1. Reference implementations (acquired, pinned, git-ignored)

| repo | path (git-ignored `external/`) | pinned commit | license | size |
|---|---|---|---|---|
| MindEye2 | `external/mindeye2` (branch ICML_release) | `9ec7eff15fc4a7c7c991a53a9be262792246a02e` | **MIT** (MedARC 2023) | 2.2 GB |
| MindEye (original) | `external/mindeye1` | `6b30ea53c0f98b0a79b8f6828b6787a5913fd08d` | **MIT** (MedARC 2022) | 973 MB |

Paper: MindEye2, Scotti et al., ICML 2024 (arXiv:2403.11207). **License audit:** both MIT →
Apache-2.0-compatible; usable with attribution. **We do not merge their code into OBRI
core** — it stays in `external/` (git-ignored), referenced and adapted via our own scripts
with attribution. Pretrained **model weights** (HuggingFace) are **not** downloaded yet
(Stage-gated).

## 2. Architecture (MindEye2) — component-by-component

Code: `external/mindeye2/src/{models.py,Train.ipynb,recon_inference.ipynb,enhanced_recon_inference.ipynb,final_evaluations.ipynb,utils.py,modeling_git.py}`.

1. **Input / preprocessing.** Per-subject **flattened single-trial fMRI voxels** in the
   `nsdgeneral` ROI (subject-specific voxel count), from the prepared HF dataset
   `pscotti/mindeyev2` (webdataset), normalized. (NOT raw NSD `nii` betas — see §4.)
2. **Subject-specific alignment — `RidgeRegression`.** A per-subject linear layer maps each
   subject's voxels into a **shared latent dimension**. This is the cross-person functional
   alignment; only this layer is subject-specific.
3. **Shared backbone — `BrainNetwork`.** A residual MLP (dim `hidden_dim`, default large;
   reducible to 1024/512) shared across all subjects → a brain embedding.
4. **Contrastive / retrieval head.** Aligns the brain embedding to **OpenCLIP ViT-bigG**
   image embeddings (CLIP space) with a CLIP/MixCo contrastive loss. *This is the core
   signal-recovery path and is cheap (no diffusion).* Metric: image **retrieval** accuracy.
5. **Diffusion prior — `DiffusionPrior`/`PriorNetwork`.** Maps the brain embedding to the
   CLIP image latent (generation target).
6. **Low-level submodule — `blurry_recon` (optional).** A VAE path for low-level structure;
   **removable** (`--no-blurry_recon`) for weaker compute.
7. **Image generation — SDXL unCLIP** from the predicted CLIP latent, plus an **enhanced**
   refinement stage. **← the pretrained generative prior lives here.**
8. **Captions — GIT** (`modeling_git.py`).
9. **Metrics (`final_evaluations.ipynb`):** retrieval (fwd/bwd), low-level (PixCorr, SSIM,
   AlexNet(2,5)), high-level (Inception, CLIP, EffNet-B, SwAV).
10. **Individualization.** Multi-subject **pretraining** (leave-one-subject-out) → **fine-tune**
    to the held-out subject (`--multisubject_ckpt`), with `--num_sessions` controlling how much
    of that subject's data is used.

**Signal vs generative prior (the honesty axis):** steps 2–4 (and retrieval metrics) measure
what the fMRI *contains*; steps 5–7 add SDXL's learned image priors. OBRI will weight
**retrieval + CLIP-embedding prediction** (signal-level) over visually attractive generations
when judging *information recovered from the brain*.

## 3. Resource requirements & OBRI's constrained plan

- Original paper: **8×A100 80GB**. README: a **single GPU** trains the full 40-session model
  in ~1 day, and weaker compute works "with very minimal performance impact" via
  `hidden_dim=1024`(or 512), `--no-blurry_recon`, smaller batch, and `--num_sessions=N`.
- **OBRI hardware:** authorized host **gpu-host-A (Quadro RTX 8000, 48 GB, verified free)**;
  local CPU + torch (CPU) for feature caching/retrieval-only. **Do not** launch the full
  8×A100 config.
- **Cheapest scientifically-useful entry = the retrieval/contrastive path** (no diffusion,
  no SDXL): brain→CLIP mapping + retrieval accuracy, reduced `hidden_dim`, `--no-blurry_recon`.
  This runs on one GPU (or CPU for small subsets) and **directly yields the data-sufficiency
  curve** the project lead prioritized.

## 4. Compatibility with OBRI's existing NSD data

- We have **raw NSD** `func1pt8mm` betas (subj01 + subj02, 8 sessions each) + `nsdgeneral`
  ROI + `nsd_stimuli.hdf5`. MindEye expects the **prepared** `pscotti/mindeyev2` voxel
  webdataset + precomputed CLIP targets — a *different* representation. Two paths: (a)
  download the bounded HF subset for the target subject(s) (Stage 1–2), or (b) convert our
  betas to MindEye's flattened-voxel format (more work; our ROI matches `nsdgeneral`).
- OBRI's **EXP-TB01–TB05** already encode/decode on raw NSD and establish baselines
  (held-out-image encoding r=0.19 with deep features = 0.93 of the noise ceiling; no
  person-specific structure detected in 54 shared images). MindEye's **retrieval** and
  **CLIP-prediction** are the natural common-evaluation bridge (AC-3).

## 5. Staged replication (per PRD §4; held-out, resource-gated)

- **Stage 1 — reference audit (this doc).** Repos pinned, licensed, architecture mapped;
  identify the **bounded HF data subset** needed (one subject's voxels + shared eval set +
  CLIP targets) and estimate its size **before** downloading (budget: 55/100 GB used).
- **Stage 2 — baseline inference.** With a pretrained checkpoint + bounded data, run
  `recon_inference` on a small held-out set; verify preprocessing, voxel ordering,
  normalization, image indexing against our NSD understanding.
- **Stage 3 — quantitative eval.** Reproduce **retrieval** + representation metrics on
  held-out NSD; document deviations from published numbers.
- **Stage 4 — resource-constrained adaptation.** Train a **reduced** model
  (retrieval-first, `hidden_dim≤1024`, `--no-blurry_recon`, small batch) on gpu-host-A;
  run the **data-sufficiency study** (`--num_sessions` = minimal / ~1 h / several h / all)
  → the information-ceiling curve (EXP-PR01). Compare to OBRI's ridge/encoding baselines.
- **Stage 5 — extended training.** Only if evidence shows added compute answers a question
  simpler runs cannot. Record all deviations.

## 6. Deliverables / acceptance mapping
EXP-ME01 (this audit) → AC-1. Stage 2–3 → EXP-ME02 (AC-2) + baseline comparison (AC-3).
Stage 4 data-sufficiency → EXP-PR01 (AC-4, with explicit subject/stimulus leakage controls).
Reproduce scripts + manifests under `experiments/EXP-ME0*/`; HF data recorded in
`data-manifests/` with provenance; no third-party code merged into OBRI core.

## Reproduce (Stage 1)
```bash
# code already cloned + pinned (git-ignored):
git -C external/mindeye2 rev-parse HEAD   # 9ec7eff...
git -C external/mindeye1 rev-parse HEAD   # 6b30ea5...
# Stage 2+ requires the bounded pscotti/mindeyev2 HF subset (budget-checked) — not yet downloaded.
```

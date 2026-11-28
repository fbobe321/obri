# EXP-BIOREC-DESIGN — EXPRESSION vs NEURAL control (REVIEW.md BLOCKER-1 / MAJOR-2)

**Script:** `expression_control.py` · **derived stats:** `expression_control.json`
**Env:** `.venv/bin/python` (numpy, scipy), CPU ≤2 threads, deterministic (seed 20261121).
Imports the committed `run_biorec.py` read-only and re-aggregates its own per-entry predictions; extracts
expression proxies straight from the raw `.mat` recordings via the committed data layer. No committed file
modified. This is the BIOREC **neural** dataset (not the R2 behavioral held-out; no R2 gate applies).

## The question (answered plainly)
> After controlling for baseline-F / ROI-size expression proxies, is there ANY demonstrated individual
> **NEURAL** signal (amplitude residual or odor-pattern), or is the fingerprint consistent with pure
> measurement/expression idiosyncrasy?

## VERDICT — **the fingerprint is consistent with measurement/expression idiosyncrasy; no individual NEURAL signal is demonstrated.**

- The per-(fly,glomerulus) individual **amplitude** fingerprint (the within-glom deviation that *is* the
  signal) is **84.5% explained (PN) / 92.1% (ORN)** by two crude, recoverable expression proxies
  (ROI segment size + pre-stimulus baseline). **ROI-size alone — which has no possible arithmetic coupling
  to a baseline-subtracted amplitude — explains 76.8% (PN) / 80.5% (ORN).**
- A proxy-only amplitude scale reproduces **96% of the individual margin over the within-date control**
  (PN: proxy-scale R²=0.778 vs own 0.792 vs within-date 0.464 → +0.316 of the +0.330 own margin). The
  fly's own *measured* amplitude beats its proxy-reconstruction by only **+0.014 R²** (PN) / +0.023 (ORN).
- The genuinely-**neural odor-PATTERN** individuality (amplitude removed, odor-response *shape* only) is
  **≈0**: matched circuit **R²=−0.025 (PN)** / +0.088 (ORN); individual odor-pattern margin over the
  within-date control = **+0.019 (PN)** / +0.031 (ORN). The structure-free model's 0.119 odor-pattern R²
  is almost entirely **shared** DoOR structure, not individual.
- The small amplitude residual not captured by these two proxies (own−proxy = +0.014 PN) **cannot be
  attributed to physiology**, because the dominant classical expression proxy — raw GCaMP brightness F0 —
  was divided out upstream (`grnResponse` is already ΔF/F; `clusterVolU` is a binary 0/1 mask) and is
  **unrecoverable** here. Absence of that proxy means residual amplitude is unattributable, not neural.

**Bottom line:** the batch-robust individual fingerprint is a per-glomerulus response-**amplitude** scale
that is ~85–92% expression-explained with a tiny unattributable residual, and carries **no** demonstrable
individual odor-response-pattern (neural) information. This is a valid, important **negative**.

## What was extracted, and from where
From each raw recording folder (`…clusterResponses_Volumes.mat`), per cluster mapped to a target glomerulus:
- **ROI size** = `clusterInfoU[j].Area` (voxel count; verified identical to `np.count_nonzero(clusterVolU[j])`).
  The direct segmentation-size measurement idiosyncrasy. Strong, clean, no coupling to amplitude.
- **baseline-F** = median over the loader's pre-stim frames (python 0:5) of `grnResponse[o,j,0:5]`, averaged
  over odors. **Caveat:** `grnResponse` is already ΔF/F (mean 0, range ≈[−0.7, 1.2]) → the *raw* GCaMP
  brightness F0 was divided out and is NOT recoverable; this baseline-F is only the residual pre-stim offset
  of the ΔF/F trace (weak proxy, and partly coupled to a baseline-subtracted amplitude → ROI-size alone is
  the load-bearing proxy and already carries the verdict).
Aggregated per (fly, glom) by mean over that fly's recordings (fly-atomic, aligned to `run_biorec.build_arm`).
Proxy coverage: 6825/6825 scored PN entries (525 fly×glom pairs); 3094/3094 ORN (238 pairs).

## Independent reproduction of REVIEW.md (same committed pipeline)
| quantity (PN) | this control | REVIEW.md |
|---|---|---|
| pooled R²: matched / structfree / shared / within-date | 0.268 / 0.254 / 0.033 / 0.039 | identical |
| expression-scale null (own × shared profile) R² | 0.792 | 0.792 |
| expression-scale null margin over within-date | +0.330 [0.234, 0.44] | +0.323 |
| between-(fly,glom) amplitude fraction of variance | 39.2% | 39% |
| odor-pattern R²: matched / structfree / within-date | −0.025 / 0.119 / −0.036 | −0.025 / 0.122 / −0.036 |
| individual odor-pattern margin (matched − within-date) | +0.019 | +0.019 |

## Honest caveats on this control
- These two proxies are a **lower bound** on expression idiosyncrasy (the brightness/F0 channel is missing).
  The true expression-explained fraction is ≥ 84.5%. So residual-survival over-states any "neural" remainder.
- The residual-amplitude-vs-within-date margin (+0.186 PN, CI excludes 0) is reported in the JSON but is
  **not** evidence for neural individuality: it beats a *weak* within-date baseline (residual R²=−0.026),
  while the fair test (own vs proxy-reconstructed amplitude) leaves only +0.014. Do not read +0.186 as neural.
- ROI-size/baseline-F could in principle co-vary with physiology; we cannot exclude that, but the direction
  of the ambiguity here removes support *from* the neural claim (amplitude is dominated by a segmentation/
  measurement scale), which is the conservative reading the review demanded.

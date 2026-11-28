# RECON-CONFIRM — pre-registered cre-line confirmation of the B1b all-active positive

**Frozen 2026-11-27, BEFORE any all-active or AdEx MODEL score was computed on the
new cells** (only the model-free Noise-2 reliability ceiling — a data-reproducibility
statistic — was computed, exactly as B1 computes it before any fit). The all-active
NEURON sims (`confirm_run_allactive.py`) and the Option-A long-square AdEx fits
(`confirm_score.py`) are NOT run until after this file + `confirm_manifest.json` are
committed. Verified: `allactive/ckpt/` and `allactive/ckpt_ls_control/` contained only
the 9 held B1b cells at freeze time (no new-cell model score existed).

## 1. What is being confirmed (the post-hoc finding from B1b)
In `ALLACTIVE_RESULT.md` / `REFIT_CONTROL_RESULT.md`, on 9 held Allen mouse cortical
cells, the shipped **all-active multi-compartment model out-reconstructs a
refit-matched reduced AdEx** on held-out frozen-noise spike timing (gamma Γ, Δ=3 ms),
surviving the refit-matched control (Option A: AdEx fit on LONG-SQUARE, scored on
held-out Noise-2). The advantage was carried by the **NON-Htr3a subgroup** (n=7, Option-A
Δ **+0.218** CI[+0.083,+0.390], 7/7 positive), while **Htr3a** (n=2) was equivocal/negative.
**The cre-line split was POST-HOC.** This confirmation tests it out-of-sample on NEW
cells with the split frozen in advance.

## 2. Corpus (NEW cells, disjoint from the 9 B1b cells and the held 30)
Enumerated all **107 Allen all-active mouse cells** (template 491455321), excluded the
held 30, prioritized Htr3a (the weak point) + Pvalb/Nr5a1/Rorb/Scnn1a, fetched 30 new
full triples (ephys NWB + non-superseded SWC + shipped all-active fit.json), and applied
the **same model-free inclusion filter B1 used**. The frozen eligible manifest is
`confirm_manifest.json` (committed with this file). Inclusion (frozen):
`n_noise2 ≥ 3` AND `splitA` present (≥4 supra-rheobase long-square steps, so the Option-A
AdEx fit is defined exactly as B1b) AND Noise-2 reliability-ceiling bootstrap **95% CI
lower bound > 0**.

**Result of the data-only filter — 19 confirm-eligible new cells, frozen:**

| subgroup | n | cell IDs (cre) |
|---|---|---|
| **non-Htr3a (primary)** | **11** | 321707905,330080937,333785935 (Pvalb); 386049446,386970660,422738880,476457450,483020137 (Nr5a1); 479179020 (Rorb); 323834998 (Scnn1a-Tg3); 354190013 (Scnn1a-Tg2) |
| **Htr3a** | **8** | 464188580,474267418,475622680,475622793,478107198,479220013,481001895,482516216 |

Per-cell frozen splits (held-out `predict_Noise2` sweeps, `splitA fit_LS` long-square
sweeps, rheobase, reliability ceiling + CI + MDE) are in `confirm_manifest.json`.
Htr3a vs non-Htr3a is assigned from the Allen cre line, frozen here.

## 3. Hypothesis (frozen, directional)
1. **Primary:** the NON-Htr3a new cells show an all-active model-class Γ advantage over
   the refit-matched (long-square-fit) AdEx, **CI-separated from 0 and positive** —
   replicating the B1b direction out-of-sample.
2. **Htr3a:** do **not** show a clear advantage (equivocal; CI expected to include 0 or
   be negative). Reported separately; not required to be negative for the primary to pass.

## 4. Metric + primary test (identical to B1b)
- **Metric:** gamma coincidence factor (Jolivet–Kistler, **Δ = 3.0 ms**, chance-normalized),
  epoch **[10, 21] s**, data spikes at full rate (−20 mV / 2 ms refractory). Suprathreshold
  Vm amplitude is **NOT** a pass channel — **timing Γ only**.
- **Models (both reused verbatim from B1b pipeline):** all-active = shipped Allen fit
  (NEURON 9.0.2, dt 0.025 ms, clipped [9,21]s, axon truncated), **not re-fit** →
  MODEL-CLASS fidelity, not individual specificity. Control AdEx = reduced single-compartment
  **refit on the cell's LONG-SQUARE** sweeps (B1 Split-A recipe, gamma objective, DE
  seed=20261127 popsize=6 maxiter=8), scored on held-out Noise-2. Both fit on long-square,
  neither sees noise → clean model-class comparison on held-out noise.
- **Primary statistic:** per non-Htr3a cell Δ_A = Γ(all-active) − Γ(AdEx-LS); subgroup
  **mean Δ_A** with a **cell-grouped bootstrap 95% CI** (10 000 resamples, seed 20261127).
- **Secondary (context, non-gating):** Option B = held-corpus same-cre-line donor AdEx
  template (donors fit on their own Noise-1; new cell's data never used), reused from
  committed `ckpt_full`. Per-cell signs; robustness to dropping the dominant non-Htr3a cell.

## 5. Decision rule (frozen, applied in `confirm_score.py`)
Primary subgroup = **non-Htr3a confirm-eligible** cells. Let n = its size, need_pos = ⌈0.7·n⌉.
- **CONFIRMED** iff `n ≥ 5` AND mean Δ_A > 0 AND bootstrap 95% CI lower bound > 0 AND
  ≥ need_pos cells individually positive AND robust to dropping the single most dominant
  cell (its CI stays separated > 0).
- **NOT CONFIRMED** iff `n ≥ 5` but the CI includes 0 or mean Δ_A ≤ 0 (fails to replicate),
  or reversed (CI entirely ≤ 0).
- **UNDERPOWERED** iff `n < 5`: report the exact n, point estimate and CI, and the corpus
  size that would be needed — do NOT stretch it into a positive or a null.

A positive, a null, and a negative are all valid pre-registered outcomes and will be
reported exactly as found. No ORKB/strong claim is registered by this file; promotion of
`CLM-NEURON-ALLACTIVE-RECON-DESCRIPTIVE` depends on the frozen verdict.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

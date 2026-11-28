# CELEGANS01 — C. elegans held-out-INTERVENTION causal twin (RESULTS)

**Experiment:** EXP-CELEGANS01 · **PRD:** `docs/PRD_CAUSAL_TWIN.md` (Flagship A) ·
**Qualification:** `docs/research/CELEGANS00_QUAL.md` · **Date:** 2026-11-18
**Evidence class:** held-out CAUSAL biological prediction · **Seed:** 0 · **Runtime:** ~17 s (modeling) + ~11 min bounded streaming (one-off cache)
**Data:** DANDI 001075 (Randi/Leifer 2023, CC-BY-4.0, worm/no-PII); Cook 2019 connectome via `cect` (labeled cross-individual substitution).

**One-line verdict:** This **LINEAR connectome-constrained propagation model** (`P = (I − αA)⁻¹ − I`) is **FALSIFIED as a causal twin under the registered criterion**: it does **not** beat the trivial *stimulus-only* baseline on response-magnitude prediction (on **n = 29** withheld identities — a small-sample limit; see §power). It *does* carry a small amount of connectome-SPECIFIC amplitude-rank information, **robustly** beating a 60-draw degree-preserving randomized-null ensemble (0/60 nulls reach the twin; p ≈ 0.016). The negative is correctly scoped to **this linear-propagation model class — NOT to "the connectome has no predictive value"**; a richer (nonlinear / extrasynaptic) instantiation is the open question. This is a **valid, informative NEGATIVE**, quantitatively consistent with Randi/Leifer 2023's finding that **anatomy only weakly predicts function**. No claim of recovered wiring, memory, or identity.

---

## What was done (registered design, followed)

1. **GATE-4 atlas reproduced FIRST** from the segmentation NWBs (bounded streaming; raw ~4 TB imaging never fetched).
2. **Intervention dataset** pooled BY IDENTITY across **104/110 animals** (6 files had no resolvable stims): single-neuron optogenetic stims of confidently-identified neurons (NeuroPAL id-confidence ≥ 0.75), with each identified response neuron's calcium DF/F. **98,340** trial-response rows → **26,419** pooled identity pairs over **222** stim identities / **283** response identities. Unlabeled/low-confidence ROIs **discarded, not imputed**.
3. **Held-out ~20% of whole stimulated IDENTITIES** (29 of 145+29), preferring identities estimable in ≥ 2 animals. Held-out identities never touched training, selection, normalization, or thresholds.
4. **Connectome-constrained propagation + calcium observation model.** Cook 2019 name-indexed chemical + gap-junction adjacency (302 cells); presynaptic neurotransmitter signs (26 canonical GABAergic = inhibitory, else excitatory; gap junctions +). Linear propagation operator `P = (I − α·A)⁻¹ − I` (A = signed weight normalized by spectral radius). Params (α, w_gj, sign threshold) fit on TRAINING interventions only → **FROZEN, serialized (1.46 MB pickle), reloaded with NO refit** to predict held-out identities.
5. **Scored vs 5 baselines at equal budget** + a degree-preserving connectivity-randomized null.
6. **Primary metric:** per-withheld-identity response-SIGN accuracy + amplitude SPEARMAN rank-corr; CIs by bootstrap over withheld identities.

## GATE-4 atlas — reproduced (sanity baseline)

| quantity | value | Randi/Leifer 2023 expectation |
|---|---|---|
| anatomy↔function Spearman (|DF/F| vs Cook synapse count, 20,542 pairs) | **0.039** | weak positive (anatomy weakly predicts function) ✓ |
| P(response) when anatomically connected | **0.257** | > unconnected ✓ |
| P(response) when NOT anatomically connected | **0.205** | — |
| median |DF/F| (pooled) | 0.043 | sparse, heavy-tailed ✓ |

**Reproduced:** a direct anatomical connection raises the chance of a functional response, but anatomy explains very little of the functional variance — the central Randi/Leifer 2023 result.

## Held-out causal prediction (29 withheld identities)

| model | sign acc [95% CI] | **amplitude Spearman [95% CI]** |
|---|---|---|
| **Connectome twin** | 0.785 [0.767, 0.802] | **0.074 [0.032, 0.113]** |
| stimulus-only (per-neuron grand mean) | 0.800 [0.784, 0.816] | **0.129 [0.098, 0.160]** ← best |
| cell-class | 0.743 [0.724, 0.763] | 0.102 [0.069, 0.135] |
| empirical response-library | 0.791 [0.770, 0.809] | −0.022 [−0.070, 0.026] |
| connectivity-randomized null | 0.787 [0.756, 0.814] | 0.021 [−0.013, 0.058] |
| fitted statistical | 0.778 [0.763, 0.794] | −0.010 [−0.053, 0.030] |

**Sign accuracy is NOT discriminative here**: most pooled responses are below the 0.10 |DF/F| "response" threshold (median |DF/F| = 0.043), so "no-response" dominates and every model, including the null, scores ~0.78–0.80 by predicting mostly "none." The **amplitude rank-correlation is the decisive metric.**

## The two decisive comparisons (paired bootstrap over withheld identities)

| comparison | Δ (twin − baseline) amplitude | CI-separated? |
|---|---|---|
| **(A2) twin vs stimulus-only** — *the decisive test* | −0.055 [−0.116, 0.006] | **twin does NOT beat (loses/ties)** |
| **(B) twin vs randomized null** — *60-draw ensemble* | twin 0.0737 > null max 0.0605 (mean 0.022); **0/60 ≥ twin, p ≈ 0.016** | **twin WINS (connectome adds info)** |
| (A1) twin vs empirical response-library | +0.096 [0.041, 0.150] | twin "wins" — but **near-vacuous** (see note) |

On SIGN, all comparisons are ties except stimulus-only is marginally better (Δ = −0.015 [−0.030, −0.002]).

**Null-ensemble (correction, independently reproduced):** the committed "+0.048 [0.015, 0.085]" rested on a *single* degree-preserving shuffle (its CI is over held identities, not shuffle draws). Replacing it with a **60-shuffle null ensemble** (seeds 1000–1059, same pipeline, params refit on TRAIN): max null amp-Spearman = **0.0605** < twin **0.0737**; **0 of 60 nulls reach the twin** (p ≈ 1/61 ≈ 0.016). So "connectome adds info over degree alone" is **more robust** than the single-draw figure showed.

**On (A1) — de-emphasized:** the empirical-response-library *itself failed* (amp-Spearman −0.022, i.e. anti-correlated), so "twin beats library" is near-vacuous and does **not** carry the verdict. The verdict rests entirely on **(A2) losing to stimulus-only** + **(B) beating the null ensemble**.

## Verdicts (registered falsification applied straight)

- **Does the LINEAR-propagation twin BEAT empirical-response-library + stimulus-only (both, CI-separated)?** **NO.** It **loses to stimulus-only** (the empirical-library "win" is vacuous — that baseline itself failed). → **FALSIFIED as a causal twin** per the registered criterion ("fails if it does not beat empirical-library + stimulus-only"). **Scope: this falsifies the linear operator `(I−αA)⁻¹−I`, not the connectome's predictive value in general.**
- **Does connectome-SPECIFIC structure beat the degree-preserving randomized null?** **YES** on amplitude-rank, under a **60-draw null ensemble** (0/60 nulls ≥ twin, p ≈ 0.016). → **"connectome adds predictive info" is NOT falsified**: the specific wiring carries a small amount of causal amplitude-rank information beyond degree alone.

**Reconciliation (honest):** The connectome genuinely contributes a little (it beats the randomized null and the response-library), but the dominant structure in calcium response *magnitude* is **stim-identity-independent**: some response neurons are intrinsically more responsive / more reliably measured regardless of which neuron is stimulated, and the trivial stimulus-only predictor captures that better than connectome propagation captures the stim-specific part. This is exactly the Randi/Leifer 2023 picture — anatomy weakly predicts function; much of the function↔structure gap is extrasynaptic / neuromodulatory / intrinsic and is not in a synaptic wiring diagram.

## Robustness of the negative — selection & power <a name="power"></a>

- **Not a grid-truncation / objective artifact.** The committed selection sat at the (α, w_gj) grid boundary (α = 0.95, w_gj = 2.0, both maxed) and its objective mixes a non-discriminative sign term — two fairness concerns *against* the twin. A **wide-grid, amplitude-only re-selection** (α 0.1–0.99, w_gj 0–8) reaches only held amp-Spearman **0.083** (at α = 0.99, w_gj = 8) — still far below **stimulus-only 0.129**. So widening the search or dropping the sign term does **not** rescue the twin; the negative is real, not a selection artifact.
- **Power limit (stated explicitly).** The decisive test is on **n = 29** withheld identities. twin vs stimulus-only is Δ = −0.055 with CI **[−0.116, +0.006]** — the twin is *near-significantly worse* but the CI grazes zero, so this is "fails to beat / loses," bounded by small-sample power, **not** "proven strictly worse." A larger held-out identity set (or more animals per identity) would tighten this.

## Identifiable vs hidden response properties

- **Identifiable (weakly):** stim-specific amplitude-RANK — the connectome improves it over degree-randomized null and over the response-library, but not over the stim-independent mean.
- **Hidden / not identifiable here:** response SIGN (anatomy ~uninformative beyond class imbalance), fine onset timing (calcium low-pass; secondary, not scored as primary), and anything state-dependent (no behavioral/neuromodulatory state recorded — the primary scientific limit).

## Honesty / evidence ceiling

Evidence ceiling = held-out CAUSAL biological prediction of calcium responses to stims of withheld neuron identities. This is **NOT** mind-upload, **NOT** memory/identity recovery, **NOT** single-synapse-weight recovery; **a fitted propagation model ≠ recovered biological wiring.** calcium ≠ spikes (explicit DF/F observation model; fine timing blurred). Across-animal pooling by identity ≠ same individual. Cook 2019 is a **generic cross-individual reference connectome — a labeled substitution**, tested against the randomized null. Stim may co-activate neighbors. The negative is preserved and reported straight; it is as informative as a positive — it localizes the missing biological variable (extrasynaptic/neuromodulatory/intrinsic state) that a synaptic connectome alone cannot supply.

## Leakage safeguards (independent-reviewer focus)

- Withheld identities excluded from training, model SELECTION (α, w_gj grid), NORMALIZATION, and sign-threshold calibration — all fit on TRAINING pairs only.
- Each baseline's decision threshold fit on training only; the empirical-library excludes self-match (matches the held-out regime).
- The twin is serialized to disk and **reloaded with no refit** before predicting held-out identities (asserted in tests, including deterministic reload).
- No bulk data committed: the streamed per-trial cache + frozen pickle live only under the gitignored `experiments/EXP-CELEGANS01/cache/`.
- `tests/test_celegans01.py` asserts: atlas reproduced; held-out split is by whole IDENTITY (not trials); held identities absent from training stims; frozen-reload no-refit; all three decisive comparisons computed with CIs; falsification-verdict internal consistency; no-bulk-data.

## Most valuable next real-world experiment

Add the **Bentley 2016 extrasynaptic (monoamine + neuropeptide) connectome** as a second structural prior and test whether it closes the gap to the stimulus-only baseline on amplitude-rank — the registered follow-up and the one change most likely to convert this negative into a connectome-adds-substantial-info positive, per Randi/Leifer 2023.

## Deliverables

`experiments/EXP-CELEGANS01/{exp_celegans01.py, celegans_extract.py, celegans_connectome.py, result_celegans01.json}` · `tests/test_celegans01.py` · `docs/research/CELEGANS01_RESULTS.md` · `data-manifests/dandi001075_celegans.yaml`.

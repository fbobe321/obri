# EXP-SNSR-01 — RESULT: held-out C. elegans optogenetic-perturbation prediction (functional-connectivity twin)

**Date:** 2026-11-22 · **Frozen design:** commit 358de19 (pre-registered → adversarial review PASS → overclaim-corrected → frozen) · **Run:** once, director-authorized (module gate token; on-disk DANDI-001075-derived `EXP-CELEGANS01/cache/trials.npz`, not new external data) · **Independent held-out review:** `EXP-SNSR-01_HELDOUT_REVIEW.md` (VALID-POSITIVE; 0 BLOCKER, 0 leakage/bug, 3 characterization caveats). Raw result in gitignored `cache/result_snsr01_real.json` (data never committed; key numbers captured here).

> **Scope:** engineering/predictive test on real biological data. **Behavioral/response PREDICTION, not neural reconstruction.** [MEASURED]: connectome topology, NeuroPAL identity, ΔF/F responses, stim identity. [INFERRED]: functional edge weights/kernels.

## Headline — **VALID pre-registered POSITIVE, bounded and small.**
On real held-out C. elegans optogenetic data, a **leakage-safe functional-connectivity twin** (a learned structure→function edge map fit on *training* identities' measured responses, applied to *held* identities' KNOWN anatomy) became the **first model in this C. elegans series to beat the stimulus-only baseline on withheld neuron identities** — by a **small margin**: amp-Spearman **0.1515 vs 0.1291 (+0.0225, CI [0.0050, 0.0405]), n=29 held identities**. The gain is a **first-hop structure→function correction (α=0.3, shallow)**, **NOT** deep connectome propagation. (CELEGANS01's linear-anatomy twin was a bounded negative, 0.074 < 0.129; this functional-class model clears the bar the linear class failed.)

## Pre-registered GO rule — all 4 clauses met (but 2 are weak bars)
| # | clause | value | strength |
|---|---|---|---|
| 1 | beats stimulus-only (paired held-id CI) | +0.0225, CI [0.0050, 0.0405] | **SUBSTANTIVE but small — this is the result** |
| 2 | cluster-bootstrap over 104 subjects excludes 0 | +0.0217, CI [0.0081, 0.0355] | moderate / corroborating (controls animal-driven artifact) |
| 3 | beats ≥60-draw degree-null (0/60 ≥ twin) | twin−null **only +0.0106 (~4σ)** | **WEAK by construction** (MINOR-4) |
| 4 | beats incumbent linear-anatomy twin | +0.0778, CI [0.0244, 0.1309] | **LOW BAR — incumbent already falsified** |

The positive **rests substantively on clause 1**, corroborated by clause 2. Clause 3 is weak: the degree-null mean (0.141) already exceeds stimulus-only (0.129), and the twin's largest g-coefficient is `same_class` (0.085) — a **shuffle-invariant** feature — so most of 0.1515 is retained by the null; the chem/gap-wiring-specific contribution is only ~0.01. Clause 4 beats an already-falsified model.

## Robustness & validity (independent review)
- **No artifact / leakage / bug.** Frozen run-once honored (bit-identical to 358de19); split independently reconstructed (29 held ⊆ 174 eligible, held∩train=∅, matches CELEGANS01 exactly); **leakage guards executed on the REAL data** (audit set ∩ held = ∅ — the fit read zero held identities; structural multi-mode guard passed); sanity anchors reproduce (stim-only 0.129, incumbent 0.074); GO clauses recomputed bit-identical from per-identity scores.
- **Broad-based, not one-identity-driven:** 19/29 held identities have twin > stimulus-only (median per-id +0.013).
- **Fresh-split robustness (MINOR-2, non-gating):** 8 fresh random 29/145 splits — **all 8 positive** (mean +0.0227, = the committed split → not a cherry-pick of the previously-seen split); 6/8 CI-exclude 0 (the 2 that don't are the +0.013 small-margin tail). Reproducible across splits, confirmed small.

## What this does and does NOT license
- **LICENSED:** a leakage-safe functional-connectivity twin predicts held-out optogenetic response amplitudes **slightly but reliably better than stimulus-only** (+0.022 Spearman, CI [0.005, 0.041]; n=29) — the first held-out positive over stimulus-only in this series.
- **NOT LICENSED:** "the connectome predicts held-out causal interventions" (α=0.3 ⇒ no deep propagation; wiring-specific contribution ~0.01). **NOT** recovered biological wiring, single-synapse weights, memory, or identity. Calcium ≠ spikes; across-animal pooling by identity ≠ same individual; n=29 small, CI lower bounds hug 0.

## Honest one-sentence summary (for the owner)
A leakage-safe functional-connectivity twin became the first model in this series to beat the stimulus-only baseline on withheld C. elegans neuron identities — but by a small margin (0.151 vs 0.129, +0.022, CI [0.005, 0.041], n=29), driven by a learned first-hop structure→function correction rather than deep connectome propagation, with two of the four GO clauses being weak bars — a genuine, pre-registered, bounded positive, **not** evidence that "the connectome predicts causal interventions."

## Disposition
A real, modest, reproducible positive — the first held-out causal-response positive in the mission's C. elegans line, and a genuine functional-vs-anatomical model-class improvement (consistent with Randi 2023's "signal lives in functional connectivity"). It motivates (not proves) the functional-connectivity direction. No overclaim; preserve this as bounded.

> **REFINEMENT (EXP-SNSR-02, `EXP-SNSR-02_RESULT.md`, 2026-11-22):** the hop-stratified follow-up localizes this +0.0225 — it is a **FIRST-HOP structure→function correction that does NOT extend beyond first-hop** (≥2-hop Δ only +0.0095, CI includes 0). Importantly, **neither stratum alone is CI-separated**; the aggregate's significance comes from pooling (high-ranked ~9% first-hop targets carry disproportionate rank weight). The aggregate positive STANDS (pre-registered endpoint, reproduces, 8/8 fresh splits) but is first-hop-localized and does not survive hop-stratification. The "richer kernel/nonlinear class" next-step was TESTED (SNSR-02's M2/M3 + explicit-2-hop β) and found no deep extension (β selected 0.0) → the binding constraint is better-controlled measured data, not a richer model class.

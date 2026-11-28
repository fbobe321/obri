# OBRI Alternative Evaluation-Endpoints — Ranked Feasibility Matrix (WP-G)

**Date:** 2026-11-25 · **Work package:** WP-G (B1-readiness campaign) · **Resource:** CPU-only, design + feasibility only.
**Mandate:** the worm negatives may reflect the **MODEL**, the **MEASUREMENTS**, or the **EVALUATION ENDPOINT**. This
matrix evaluates *endpoint* alternatives — different questions one could ask of the same (or adjacent) data — and ranks
them by **(expected information gain × feasibility-now × decisiveness)**. The lead endpoint (H1) is pre-registered
separately in `experiments/EXP-WORM-H1/DESIGN.md`; this document places it in the field of alternatives and ranks the rest.

**Builds on (cited, not re-derived):** `docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (WP-C) ·
`docs/OBRI_BIOFIDELITY_GAP_V2_VERIFICATION.md` · `docs/OBRI_INDIVIDUAL_SPECIFIC_ARCHITECTURE.md` (WP-F) ·
`docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` · `experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md` ·
`experiments/EXP-SNSR/`, `experiments/EXP-CELEGANS01/`, `experiments/EXP-INDIV-FUNC/` (Flavell geometry-vs-function
wall), `experiments/EXP-HYDRA-INDIV/` (low-rank wall), `experiments/EXP-FISH15-CLEM/` (N=1 wall).

**Evidence vocabulary (held strictly):** `[MEASURED]` / `[INFERRED]` / `[MODEL-PREDICTED]`. All feasibility/score
judgements are analyst judgement = **[MODEL-PREDICTED]**. **Identified ≠ Reconstructed ≠ Validated.** No endpoint below
is asserted to *reconstruct* an individual; the strongest any runnable-now endpoint licenses is a statement about the
**evaluation regime** on a **generic** structural substrate.

---

## 0. The three competing explanations this matrix must keep separate

The campaign's convergent negatives are compatible with three non-exclusive causes (WP-C Part G; synthesis review §4):

- **MODEL** — the estimator/architecture is wrong or too simple. **Largely refuted** already (CELEGANS03-H5: a richer
  multi-hop nonlinear MLP was *worse* than stimulus-only; five estimator classes 0→6 DOF all land the same side).
- **MEASUREMENT** — the observable (GCaMP ΔF/F, inferred sign, counts-as-weights) cannot carry the signal. **Partly
  open** (calcium forward model untested — WP-C H3; measured weights data-blocked — H2).
- **EVALUATION ENDPOINT** — the *question/regime* (across-animal pooling by identity, amp-Spearman vs a strong marginal
  baseline) is the binding constraint, not the model or the measurement. **The least-tested axis** — and the one WP-C
  rates HIGHEST common-cause risk (S1 pooling; measured ceiling ρ≈0.11–0.18).

**This matrix's organizing claim:** because the MODEL axis is largely refuted and the ENDPOINT axis is least-tested,
the highest-value next endpoints are the ones that **vary the evaluation regime** (pooling, estimand) while holding the
measurement fixed — led by H1. Endpoints that merely re-ask the across-animal question with a new metric inherit the
S1 ceiling and are low-value; endpoints that need data OBRI does not hold are high-value but **not runnable now**.

---

## 1. The ranked matrix

Scores are 1–5 analyst judgement ([MODEL-PREDICTED]). **IG** = expected information gain (how much a result moves the
MODEL/MEASUREMENT/ENDPOINT fork). **Feas-now** = runnable on open data OBRI holds, CPU-scale. **Decisive** = are *both*
outcomes informative (not just a positive)? **Rank = IG × Feas-now × Decisive**, with blocked-but-high-value endpoints
flagged rather than buried.

| # | Endpoint | Biological evidence | Controls (decisive nulls) | Distinguishable hypotheses | Data limitations | Statistical feasibility | IG | Feas-now | Decisive | **Rank** |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** | **Within-animal perturbation-response held-out (H1)** — predict a held-out stimulated identity's response from the same animal's other perturbations; own vs shared-latent vs foreign-animal | intra ρ=0.61 vs across 0.11; idiosyncrasy 4.55× signal ([MEASURED], B1-FEAS) | **N1 shared-latent/low-rank null; N2 mismatched-animal control** (both mandatory); trainability gate; strongest-anatomy proxy | across-animal **ceiling** (ENDPOINT) vs structure-insufficient (MODEL/MEAS) — **separates the fork** | generic connectome; single-trial (ρ≈0.61 cap); calcium≠spikes; thin per-animal training (~11 conds) | **Powered**: animal-clustered MDE ≈0.02–0.03 over 61 animals / ~1,165 instances; 2–3× tighter than n=29 across-animal bound | 5 | 5 | 5 | **1 — BUILD** |
| **2** | **Within-animal cross-condition generalization** — does generic structure predict an animal's unseen responses (held-out condition), *without* the individual-specificity (N2) claim | same ρ anchors; SNSR-01 first-hop +0.0225 ([MEASURED]/[INFERRED]) | shared-latent null; strongest-anatomy proxy (no mismatched-animal arm) | "generic structure predicts this individual's unseen responses" vs not — a **weaker** sibling of H1 | same as H1 minus the foreign-animal requirement | runnable now; **largely a sub-arm of H1** (the Δ_pop arm) — little marginal value as a standalone | 3 | 5 | 4 | **2** |
| **3** | **Intervention-conditioned neural state (held-out intervention prediction)** — predict the response to a *withheld* stim/silence motif (stim-A/silence-B/read-C) | B1 feasibility: perturbation endpoint ~100–300× more weight-identifiable than passive (**simulation-only**, not biology) | held-out motif; mismatched-animal; matched-shuffle | **MODEL vs MEASUREMENT vs ENDPOINT at the causal-efficacy layer** — the *only* endpoint that reaches it | **DATA-BLOCKED** — single-neuron inhibitory silencing + whole-brain GCaMP + NeuroPAL **exists in no species**; DANDI:001075 is stimulation-only | would be decisive IF data existed; **not runnable now** | **5** | **1** | 5 | **3 (highest value, DATA-BLOCKED → NO-GO-TO-BUILD now; the B1 owner-gated forward path)** |
| **4** | **Individual-specific parameter recovery under explicit noise** — recover θ_individual (gain/state/edge-corrections) and test identifiability | gain/state activity-identifiable; deep efficacy degenerate (0/27 passive-identifiable, B1-FEAS) | solution-ensemble (flat ridge); self-consistency **excluded** | identifiability ≠ reconstruction — tests the **MODEL**, not biology | risk of **simulation self-consistency** passed as fidelity; passive endpoint leaves efficacy degenerate | runnable as **design-validation / H1's power instrument**, not a standalone biological endpoint | 2 | 4 | 3 | **4** |
| **5** | **High-leverage circuit-motif prediction** — are specific motifs (feedforward/recurrent/first-hop) better predicted? | SNSR-01 first-hop +0.0225; SNSR-02 deep β=0 ([MEASURED]) | hop-stratified; fan-out deep-scramble | first-hop-carries vs deep-insufficient — **largely already answered** (SNSR-02 bounded-negative) | inherits S1 pooling if run across-animal | runnable; **partially done** → modest incremental | 2 | 4 | 3 | **5** |
| **6** | **Sensory-to-motor prediction** — predict behaviour/motor output from neural state | F7 embodiment: 0 crawlers / ~292k evals — neural-drive bottleneck ([MODEL-PREDICTED] negative) | behaviour held-out; shuffle | MODEL vs MEASUREMENT at the motor readout | **DANDI:001075 has no paired behaviour** (immobilised, stim-only); needs Kato/Zimmer-class whole-brain+behaviour data | not runnable on this atlas; different dataset required | 3 | 1 | 3 | **6 (data-limited on this atlas)** |
| **7** | **Short-timescale adaptation** — does the model predict response change across repeats? | adaptation is real in C. elegans ([MEASURED] literature) | repeat-order held-out | MEASUREMENT (dynamics) vs MODEL (stateless) | **single-trial** data (median 1/cond, p90 2); 20 s amplitude endpoint integrates timing out | thin repeats → underpowered on this data | 2 | 1 | 2 | **7 (data-limited)** |
| **8** | **Response latency** — predict response onset/timing | timing differences exist ([MEASURED]) | latency held-out | MEASUREMENT (temporal) vs MODEL | **calcium temporal low-pass** blurs latency; observation model already integrates 20 s amplitude | poorly resolved by GCaMP → lowest feasibility | 1 | 1 | 2 | **8 (calcium-blocked)** |

---

## 2. Reading the ranking (what it says about MODEL vs MEASUREMENT vs ENDPOINT)

- **The top runnable endpoint (H1) is the one that varies the ENDPOINT/regime axis** (within-animal vs across-animal
  pooling) — exactly the axis the MODEL-refuting negatives never varied, and the one WP-C rates highest common-cause
  risk. It is the only runnable endpoint that **separates** "across-animal channel exhausted (ENDPOINT)" from
  "structure insufficient (MODEL/MEASUREMENT)." Everything else either re-inherits the across-animal ceiling (#2, #5),
  tests the model not the biology (#4), or needs data OBRI does not hold (#3, #6, #7, #8).
- **The highest-information endpoint overall (#3, held-out intervention / causal-efficacy layer) is DATA-BLOCKED** —
  the silencing measurement exists in no species. It is the mission's forward path (B1, owner-gated), **NO-GO-TO-BUILD
  on open data now**, and — per the synthesis caveat — the "~100–300× identifiable" figure is **simulation-only
  feasibility, not evidence measured weights will succeed.** It must not be run or promoted as a biological result on
  current data.
- **The MEASUREMENT axis is best probed not by an endpoint here but by WP-C's H3** (re-score frozen outputs through a
  calibrated GCaMP forward model) — a cheap, high-leverage *re-scoring*, not a new endpoint; noted here so it is not
  lost, but it belongs to the gap-report hypothesis list, not this endpoint matrix.
- **Endpoints #6–#8 are data-limited on DANDI:001075** (no paired behaviour; single-trial; calcium temporal blur). They
  are not dead in principle but require a different dataset; they are ranked low **for this campaign's available data**,
  not condemned universally.

## 3. The three walls respected (why the lower ranks are honest, not defeatist)

- **Flavell geometry-vs-function** (`EXP-INDIV-FUNC`): beating a weak anatomical proxy is a low bar; H1 (#1) pre-commits
  the *strongest* proxy + shared-latent null, so it does not repeat the Flavell error. Endpoints that cannot beat a
  strong proxy are correctly down-ranked.
- **Hydra low-rank** (`EXP-HYDRA-INDIV`): a rank-~3 code makes any held-out neuron predictable → the low-rank null is
  mandatory (H1 N1). H1's causal-perturbation target is less vulnerable than Hydra's spontaneous-activity target, which
  is *why* it is runnable where Hydra's is NO-GO.
- **Fish1.5 N=1** (`EXP-FISH15-CLEM`): the individual-specificity (mismatched-animal) control is undefined at N=1.
  DANDI:001075's N=104 named-neuron animals make N2 well-defined — the single reason the top endpoint is feasible here
  and was not in fish.

---

## 4. Top-3 and the handback

1. **H1 — within-animal perturbation-response held-out** (runnable, powered, decisive on the central fork). **BUILD**
   (pre-registered in `experiments/EXP-WORM-H1/DESIGN.md`).
2. **Within-animal cross-condition generalization** (runnable; licenses "generic structure → unseen within-animal
   responses"; largely the Δ_pop sub-arm of H1 — run *inside* H1, not as a separate experiment).
3. **Intervention-conditioned held-out (causal-efficacy layer)** — **highest information gain of all**, the mission's
   gold-standard forward path, but **DATA-BLOCKED → NO-GO-TO-BUILD on open data** (the B1 owner-gated target; its
   identifiability advantage is simulation-only, not demonstrated biology).

**The ENDPOINT verdict for the campaign:** the worm negatives are **least-excluded on the EVALUATION-ENDPOINT axis**;
H1 is the one runnable experiment that tests it decisively, and it is the **logically-prior ICR test** that must precede
any MEASUREMENT (measured-weights, MMB) conclusion. If H1 BUILDs and survives independent review, it is the campaign's
first legitimate compute experiment for director gating.

---

## 5. Discipline / boundaries

Design + feasibility only. Read-only throughout; **no sweep, no compute job, no data committed, no download.** No frozen
fit, `.22`, forge-train, DB listener, or ORKB record modified or write-queried. All scores are analyst judgement
([MODEL-PREDICTED]); no biological ground truth invented; no simulation self-consistency claimed as fidelity; MEASURED /
INFERRED / MODEL-PREDICTED and Identified / Reconstructed kept distinct. Negatives preserved. This matrix promotes
nothing to ORKB; consequential endpoint selection (H1 BUILD) is director-gated after independent adversarial review.

*Sources: the cited OBRI docs above; DANDI:001075 (Randi/Leifer) coverage via the committed `trials.npz` cache
(read-only, verification pass); the three individual-specific walls (Flavell/Hydra/Fish1.5) as cited; prior art
(Cook 2019; Campagnola 2022; Witvliet 2021) as cited in the source docs.*

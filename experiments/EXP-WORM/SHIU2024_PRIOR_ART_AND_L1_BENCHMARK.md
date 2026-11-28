# EXP-WORM — Shiu et al. 2024 MANDATORY PRIOR ART + Level-1 circuit-participation benchmark DESIGN

**Status:** DESIGN + prior-art record only. **No run, no GPU, no commit, no outreach.** Research/design pass, CPU/web.
**Date:** 2026-11-24 · **Priority:** P0 (owner directive) · Working dir `.`.
**Gating (binding):** the worm L1 RUN is gated on (i) independent design review AND (ii) completion of the live
receptor-sign frozen evaluation on `.22` — **do not alter that eval's protocol or touch the GPU run.**
**Primary sources** verified from PMC / Nature / GitHub / DANDI; links inline and in §8.

---

## 0. One-paragraph bottom line

Shiu et al. 2024 is a **Level-1 (circuit-prediction) result**: a connectome-wired, NT-signed, single-global-gain
leaky-integrate-and-fire (LIF) model predicts *which* neurons participate in a sensorimotor pathway with 91%
classification consistency over 164 testable predictions — **circuit/behavioral classification consistency, NOT
time-resolved neural-activity accuracy and NOT whole-brain emulation.** OBRI's worm has been tested only at **L2**
(time-resolved amplitude reconstruction of held-out optogenetic responses) and is **L2-negative** (held amp-Spearman
0.0889 < stimulus-only 0.1291 in the M5 regime; a bounded, small first-hop-only positive in the SNSR refit, 0.1515 vs
0.1291). **The worm has never been scored at L1.** The Shiu endpoint — *does single-neuron stimulation of A drive a
predicted downstream set S above threshold* — is **directly measurable on the existing DANDI:001075 single-neuron-stim
atlas already on disk**, and is a **participation CLASSIFICATION (Average Precision, scored against measured prevalence)
distinct from the L2 amp-Spearman the SNSR/CELEGANS harness scored to date.** It is runnable on existing data, but with
a **null-leaning prior:** because the L1 label is a binarization of the same ΔF/F ranked by the same model score, the
probable (and valid) outcome is the SNSR **first-hop-small / deep-null** pattern re-expressed as AP — NOT a headline L1
positive. The pre-registered bar is **beating the target-marginal participation baseline** (the L1 analogue of the
stim-only predictor that already beat the model at L2), NOT beating AUC=0.5 or a Shiu-style % consistency (which true
negatives inflate). A bounded L1 record — small first-hop AP gain or deep-null — is **neither L2 nor emulation.**

---

## 1. Mandatory prior-art record — Shiu, Sapkota, Shin et al. 2024

**Citation.** Shiu PK, Sterne GR, Spiller N, Sapkota R, Shin et al. *A Drosophila computational brain model reveals
sensorimotor processing.* **Nature 634, 210–219 (2024).** doi:10.1038/s41586-024-07763-9.
Open-access preprint (bioRxiv, PMC): *A leaky integrate-and-fire computational model based on the connectome of the
entire adult Drosophila brain reveals insights into sensorimotor processing*, **PMC10187186**.

### What Shiu did (primary-sourced)
- **Substrate.** FlyWire adult *Drosophila* central-brain connectome, materialization **version 630**: **>125,000
  neurons, ~50M synapses.** Edges weighted ∝ **anatomical synaptic connection count** (number of synapses A→B).
- **Sign.** **Predicted** neurotransmitter identity per neuron (Eckstein et al. neurotransmitter predictions) sets each
  synapse excitatory/inhibitory — *predicted*, not measured per edge.
- **Dynamics.** A plain **leaky-integrate-and-fire** model; **every neuron treated identically** as a spiking unit.
- **ONE global free parameter — the model is NOT parameter-free.** A single global synaptic strength
  **W_syn = 0.275 mV**, **calibrated/tuned on a feeding-circuit response**: W_syn was chosen so that activation of
  sugar gustatory receptor neurons (GRNs) at 100 Hz produced ~**80% of maximal MN9** (feeding motor neuron) firing.
  One scalar, fit to one feeding readout; **no behavior-training, no per-edge weight fitting.**
- **No basal firing.** Basal firing of every neuron is assumed **0 Hz**.

### The headline result and its exact caveat (do NOT overstate)
- **91% consistency across 164 testable predictions** against empirical *Drosophila* data; **84% when one group is
  excluded** (the optogenetic split-GAL4 activation panel in which the vast majority of cell types correctly did *not*
  elicit MN9 activation — i.e. the overall figure is partly carried by true negatives).
- **CRITICAL framing:** this is **circuit / behavioral CLASSIFICATION consistency** — does the model put the right
  neurons in the "activated" vs "not activated" bin, and does silencing the right intermediate abolish the output.
  It is **NOT neural-activity (amplitude / time-course) accuracy**, and **NOT whole-brain emulation.** The scored
  endpoint is **participation**, not a correlation of firing rates.

### Methodology — the intervention / circuit-prediction endpoint (extracted precisely; see §3)
- **Stimulation.** Drive chosen sensory neurons with Poisson/Poisson-like input at a set frequency; a downstream neuron
  is **classified "activated" if it fires > 0 Hz.** Prediction = the **set of downstream participants.**
- **Silencing.** Each of the top ~200 responsive neurons is silenced by **removing all of its outgoing edges**; the
  endpoint is whether the predicted motor output (MN9) **drops to ≤ 80% of control** — a thresholded
  participation/necessity call, again **classification, not amplitude.**
- **Necessity / wiring control.** In the **published Nature version**, sugar-GRN activation drove a motor response in
  **all correct-connectome simulations but in only ~1 of 100 shuffled-connectome simulations** — a degree-style
  connectome shuffle demonstrating the predictions **require the actual wiring.** (This shuffled-wiring anecdote is in
  the Nature paper; it is not in the earlier PMC preprint text. No shuffled-*neurotransmitter* control is reported.)

### Acknowledged limitations (verbatim scope, binding for honesty)
The model: treats every neuron identically as a spiking neuron; **ignores neuron morphology**; ignores
**neurotransmitter-receptor-specific dynamics**; does **not** account for **gap junctions**, **non-spiking neurons**,
**internal state**, or **long-range neuropeptides**; and **assumes basal firing = 0**. An explicit consequence the
authors flag: with a zero baseline, **inhibitory connections onto an inactive neuron have no effect** — so the model
systematically **breaks inhibitory-circuit predictions.** These are exactly the mechanisms OBRI's worm receptor-sign
work is grounded against (§6).

### The Shiu → Eon connection (provenance, relevant to OBRI's EON-FLYBRAIN assessment)
- Lead author **Philip Shiu** is associated with **Eon Systems** (the fly-brain-emulation lineage OBRI already assessed
  under `experiments/EON-FLYBRAIN`). Eon maintains a **public fork of the model**:
  `github.com/eonsystemspbc/drosophila_brain_model_lif` (forked from Phil's original LIF model) and a broader
  `github.com/eonsystemspbc/fly-brain` (Brian2 / Brian2CUDA / PyTorch / NEST-GPU / neuromorphic backends). Treat Eon
  materials as **interested-party** sources; prefer the peer-reviewed Nature paper + the original author repo.

### Public code / data / reproductions (accessions & links)
- **Official model code:** `github.com/philshiu/Drosophila_brain_model` (manipulate any FlyWire-ID neuron; outputs spike
  times + rates of all affected neurons). Brian2-based LIF.
- **Connectome data:** FlyWire **materialization v630** (`flywire.ai` / Codex); NT predictions from Eckstein et al.
- **GPU / JAX / community reproductions** (confirmed, independent of the authors):
  `github.com/Pronexsteam/brainlab` (single-GPU whole-brain LIF, validated against the Shiu reference),
  `github.com/Kisame76/drosophila-brain-mlx` and `github.com/RandomMike1280/LauFF-MLX` (Apple MLX/Metal, FlyWire v630 +
  MaleCNS v1.0, checked against Brian2, with a **degree-preserving shuffled-connectome control** reimplemented), plus
  the curated index `github.com/cobanov/awesome-fly`. A JAX/GPU reproduction exists in this public ecosystem; OBRI does
  **not** need it for the worm benchmark (the worm reuses OBRI's own committed CPU harness, §4).

> Provenance labels used below: `[MEASURED]` = Cook topology / NeuroPAL identity / stim identity / measured ΔF/F;
> `[INFERRED]` = any model's edge weights, kernels, or signs; `[PREDICTED-NT]` = Shiu's predicted-neurotransmitter sign.

---

## 2. The THREE-LEVEL framing (owner's organizing lens) — and the key insight

| Level | Question | Endpoint type | Shiu 2024 | OBRI worm status |
|---|---|---|---|---|
| **L1 — circuit prediction** | *Which* neurons / pathways mediate a sensory→motor transform? | **Participation CLASSIFICATION** (activated vs not; silencing abolishes output) | **Demonstrated** (91% / 164) | **UNTESTED** |
| **L2 — neural-dynamics reconstruction** | Time-resolved activity + intervention-response **amplitude** | **Amplitude correlation** (amp-Spearman) | not claimed | **NEGATIVE** (M5: held 0.0889 < stim-only 0.1291; SNSR refit small +0.022 first-hop-only) |
| **L3 — organism emulation** | Reproduce the behaving organism | whole-system fidelity | not claimed | not attempted |

**KEY INSIGHT (state explicitly):** **OBRI's worm is L2-negative but has NOT been tested at L1 — it may be
L1-capable.** The two endpoints are different quantities. A model can fail to reconstruct response *amplitudes*
(L2) while still correctly predicting *which* downstream neurons participate (L1), because participation is a
coarser, threshold-ranked, sign-aware question that the connectome + receptor-sign may answer even when the fine
amplitude map is unlearnable from the available data. **A L1 positive is NOT emulation (not L3) and NOT L2.** This is
precisely the gap the benchmark below fills, and the honest ceiling on any L1 claim.

---

## 3. Shiu's intervention / circuit-prediction methodology, extracted precisely

The scored quantity is **circuit PARTICIPATION**, a classification/consistency metric, **not an amplitude correlation**:

1. **Forward (stimulation) prediction.** Stimulate source set A → simulate LIF → **threshold** each downstream neuron
   on firing (> 0 Hz = "participant"). Compare the predicted **participant set S_pred** to the empirically observed
   responder set S_meas. Score = agreement of the binary "participates / does not" call (hits + correct rejections),
   aggregated to the 91%/164 consistency.
2. **Perturbation (silencing) prediction.** Remove all outgoing edges of an intermediate B; re-simulate; score whether
   the predicted terminal output changes in the predicted direction (MN9 ≤ 80% of control = "necessary"). Again a
   **thresholded participation/necessity call**, not an amplitude fit.
3. **Necessity control.** Degree-style **shuffled-connectome** ensemble: the same stimulation yields the predicted
   motor participation in correct wiring but almost never (~1/100) under shuffle ⇒ predictions **require real wiring.**

**The endpoint is a set-membership / ranking question (who participates), evaluated as classification consistency.**
It is categorically different from Spearman-correlating predicted vs measured response *magnitudes*.

---

## 4. DESIGN — the worm Level-1 circuit-participation benchmark (design-first, reuses committed assets)

**Name (proposed):** EXP-WORM-L1 (participation-classification benchmark). **Endpoint:** predict **WHICH downstream
neurons PARTICIPATE** (respond above a physiological threshold) under **single-neuron optogenetic stimulation** — a
**participation CLASSIFICATION (Average Precision), DISTINCT from the L2 amp-Spearman and scored against the
target-marginal baseline that beat the model at L2, NOT against AUC=0.5 or a Shiu-style % consistency.**

### 4.1 Committed assets reused (no new data, no new external download)
- **Connectome:** Cook et al. 2019 hermaphrodite connectome (302 neurons, 3709 chemical edges, gap edges) —
  `experiments/EXP-WORM/gpu/outputs/cook_herm.npz` (the exact edge set/ordering `worm_infer.load_data()` uses).
- **Receptor-grounded sign:** frozen `experiments/EXP-WORM/gpu/receptor_sign_table.npz` (+ `.provenance.json`) —
  CeNGEN receptor expression × Fenyves/Hobert NT atlas × Fenyves NT+R rule, built with **zero** access to the
  DANDI:001075 functional recordings (independence guard documented in the provenance). **Postsynaptic receptor
  determines sign** (see §6).
- **Causal-2hop relay motifs:** `experiments/EXP-CAUSAL2HOP/relay_motifs_v4.json` (A→B→C feedforward relays, measured
  power-floored) for endpoint (b), the silencing sub-test.
- **Stim→whole-brain atlas:** **DANDI:001075** (Randi/Leifer 2023, *whole-brain activity during **single-neuron**
  stimulation*), **already extracted on disk** to per-trial stim→response ΔF/F in `EXP-CELEGANS01/cache/` (trials +
  `f_sub-*.json`; the extractor excludes the directly-stimulated neuron and keeps downstream responders).
- **Harness:** the SNSR / CELEGANS leakage-safe eval harness (`exp_celegans01.py`, `snsr01_twin.py`,
  `snsr02_hopstrat.py`): held-identity splits, leakage guards, degree-preserving configuration-model shuffle
  (`degree_preserving_shuffle`), null ensembles, cluster-bootstrap over subjects — all directly portable.

### 4.2 Pre-committed LABEL, DENOMINATOR, and PRIMARY decision rule (frozen before any scoring)

These are the load-bearing specifications the review flags (B1, B2, M1–M3); all are pinned here before the run and are
not re-openable at scoring time.

**Participation label [B2].** `participate(A→r) = 1` iff **measured `|ΔF/F(A→r)| > SIGN_THR_MEAS = 0.10`** — the
pre-committed, data-independent physiological constant reused from the frozen CELEGANS01/SNSR experiments
(`exp_celegans01.py:28`). Labels come **purely from measured ΔF/F**; identity confidence `CONF_THR = 0.75` for both
stim and response. No model quantity enters the label.

**Candidate set / denominator [B2].** For each held source A the scorable candidates = **every Cook-named neuron that is
recorded for that source and is not A itself** — the **honest set including true non-responders**, NOT the
`_eligible_resps` ≥5-response set (`MIN_RESP_PER_STIM=5`), which is positive-heavy and would inflate AP via selection
bias. **The measured participation prevalence (base rate of `|ΔF/F|>0.10`) within this denominator is reported, and AP
is interpreted against `chance = prevalence` (never 0.5).** Per-source scores with `<8 candidates` or `<2 positives` are
dropped (pre-committed) to avoid unstable single-source values dominating the average [m4].

**Model drive score.** Rank candidates by the **connectome + receptor-grounded-sign propagation drive** from the
committed Cook graph with `receptor_sign_table` signs (signed reachability / short-path drive). Threshold-free (rank
only) — no model-side threshold is fit, which is cleaner than the harness's TRAIN-fit sign-accuracy.

**THE SINGLE PRIMARY DECISION RULE [B1, M1, M2, M3] — one metric, one comparison, one rung, one CI:**

> **Metric:** **Average Precision (AP)** — not ROC-AUC (optimistic under the class imbalance here), not the AUC/AP pair.
> **Computation:** **per-SOURCE AP** (AP over A's own candidate set), **averaged over held sources** — NOT pooled across
> all (A,target) pairs (pooling inflates via target-marginals: some neurons are globally responsive regardless of
> source). Mirrors the frozen per-identity scoring convention (`snsr01_twin.py` per-identity loop).
> **Comparison baseline:** the **TARGET-MARGINAL participation predictor** = rank each held source's candidates by their
> **TRAIN-estimated marginal participation rate** (source-independent per-target response rate over TRAINING pairs only)
> — the exact L1 analogue of `stimulus_only_predictor` (the per-response-neuron TRAIN grand-mean that **beat the model
> at L2**). **NOT** a degree / shortest-path null, and **NOT** AUC=0.5 or Shiu-style % consistency: SNSR already showed
> the degree-null mean (0.141) exceeds stim-only, and Shiu's 91% is carried by true negatives (drops to 84% without the
> all-negative group) — beating those is meaningless.
> **Mechanism rung:** **rung (ii) only** — structural reachability **+ receptor-grounded sign** (the actual object of
> interest). Rungs (i)/(iii)/(iv) below are **secondary/exploratory**.
> **CI:** **held-source paired CI** on `AP(model) − AP(target-marginal)`, computed exactly as the frozen harness
> computes `twin_minus_stimulus_only`; **corroborated** by the subject cluster-bootstrap. GO (bounded-positive) iff this
> paired CI excludes 0 **in the FIRST-HOP stratum**; the aggregate and deep strata are reported but do not by themselves
> license a participation claim.
> **Hop stratification is PRIMARY [M2]:** AP is reported **FIRST-HOP (d=1) vs DEEP (d≥2)** separately, using the
> committed `hop_distances`/BFS on the binarized Cook graph (`snsr02_hopstrat.py`), **before** any aggregate. This
> prevents SNSR-01's pooling artifact (aggregate significant only because the ~9% high-ranked first-hop targets carry
> the rank weight). A first-hop-only gain is reported as first-hop-only and **never** escalated to "the connectome
> predicts participation."

**The four owner questions, mapped to this single rule:**

**(a) Can the model predict pathway participation?** → the PRIMARY rule above: per-source first-hop AP, model (rung ii)
vs target-marginal baseline, held-source paired CI. This is the Shiu forward endpoint ported to the worm, scored
against the correct trivial baseline.

**(b) Does silencing an intermediate produce the predicted change?** (ties to EXP-CAUSAL2HOP) **Model-side necessity
predictions are design-complete now; the biological silencing test is NEW-DATA-GATED and stays separate.** On
`relay_motifs_v4.json` A→B→C the model predicts B necessary for A→C participation. The forward half (does stimulating A
drive C above threshold) is measurable on 001075; the **silencing half (physically removing B) needs NEW simultaneous
B-silence + A-stim data** 001075 lacks — the gap the causal-2hop package addresses. The RUN reports ONLY the
forward-participation portion and **never** states "biology confirms B necessary" [m5].

**(c) Are correct anatomy + receptor-sign genuinely NECESSARY?** Necessity = **real model ≫ ALL THREE nulls**, each with
CI separation; the honest ceiling on the gap is ~0.01 (the SNSR magnitude), stated up front:
- **Shuffled-wiring null** — degree-preserving directed-configuration-model shuffle of the Cook chemical graph +
  symmetric gap shuffle (`degree_preserving_shuffle`, already ported CELEGANS01→SNSR); the worm analogue of Shiu's 1/100.
- **Shuffled-sign null** — permute `receptor_sign_table` signs (preserving ±ratio); the control **Shiu did NOT run**
  (he had no measured-sign control) — a genuine OBRI value-add.
- **DISTANCE / proximity null [M4]** — a distance-preserving null (or inter-neuron physical distance as a covariate
  baseline). C. elegans functional responses correlate with physical proximity, so "real ≫ degree+sign shuffle" can be
  a **spatial artifact**; the necessity claim is valid only if the model also beats a proximity-matched predictor,
  isolating wiring beyond both degree and anatomy-independent proximity. These are **secondary** to the §4.2 primary
  rule (they qualify a positive, they do not define GO).

**(d) Does adding detailed dynamics IMPROVE participation, or just add complexity?** **Secondary/exploratory ladder**,
each rung scored on the SAME per-source first-hop AP: (i) structural reachability (parameter-free); (ii) + receptor-sign
= **the primary rung**; (iii) + first-hop functional kernel = **the ALREADY-FROZEN SNSR-01 twin on the identical
committed 145/29 split, NOT refit** (`frozen_twin.pkl`; no new fitted DOF), scored on held only [m1]; (iv) + propagation
depth. Report ΔAP per rung. Honest prior (SNSR-01/02: deep propagation added ~0.01, did not survive hop-stratification,
β-2hop selected 0.0): mechanism beyond first-hop likely does **not** improve participation — a flat ladder is the
expected, publishable "detailed dynamics add complexity, not accuracy" result.

### 4.3 Leakage invariances (clean — stated explicitly per review m2)
1. **Threshold is a pre-committed data-independent constant** (`SIGN_THR_MEAS = 0.10`), reused from prior frozen
   experiments — not fit on held, no circularity.
2. **Labels come purely from measured ΔF/F** — no model-structure quantity leaks into the ground-truth label.
3. **`receptor_sign_table` was built with ZERO access to DANDI:001075** (provenance `honesty_label`: scRNA-seq / CeNGEN
   / Fenyves, an independent modality; held responses never read).
4. **AP needs no model-side threshold** (rank-based), and the **held set is scored ONCE** (frozen split, run-once token,
   as with SNSR-01).

### 4.4 Honest ceilings baked into the design
Calcium ≠ spikes (GCaMP observation model; fine timing blurred); across-animal pooling by identity ≠ same individual;
participation AP is a **binarization of the same ΔF/F the L2 amp-Spearman already scored, ranked by the same model
drive** — it is a coarser re-view, not a new endpoint independent of the L2 negative (review #1). The near-certain
structure is **first-hop-small / deep-null**; **AP CIs are wide and prevalence-sensitive at n(held) ≈ 29** with small
per-source candidate counts, so a deep-stratum null and an at/below-baseline aggregate are the probable, fully valid
outcomes. **A bounded participation positive licenses only "the worm connectome + receptor-sign predicts, in the
first hop, which downstream neurons participate slightly better than the target-marginal baseline" — it is L1, NOT L2
(amplitude), NOT L3 (emulation), and NOT recovered weights / memory / identity.**

### 4.5 Review-closure crosswalk (EXP-WORM-L1_REVIEW.md → where addressed)
| # | Review fix | Closed in |
|---|---|---|
| B1 | Primary baseline = **target-marginal** participation predictor (not degree null) | §4.2 PRIMARY rule (comparison baseline) |
| B2 | Pre-committed **label + denominator + prevalence**; AP chance = prevalence; drop ≥5-response positive-heavy set | §4.2 (label / candidate set) |
| M1 | **Per-source AP** averaged over held sources + cluster-bootstrap, NOT pooled | §4.2 PRIMARY rule (computation) |
| M2 | **Hop-stratified (d=1 vs d≥2) AP as PRIMARY** | §4.2 (hop stratification) |
| M3 | **ONE** primary: AP / vs target-marginal / rung ii / held-id paired CI | §4.2 PRIMARY rule |
| M4 | Add **distance/proximity null** to necessity controls | §4.2 (c), third null |
| m1 | Rung (iii) = **frozen SNSR-01 twin**, identical split, not refit | §4.2 (d)(iii) |
| m2 | State the **4 leakage invariances**; held scored once | §4.3 |
| m3 | **Null-leaning prior** in §0/§5 | §0, §5 |
| m4 | AP vs prevalence; drop per-source <8 candidates / <2 positives | §4.2, §4.4 |
| m5 | Biological silencing arm **firmly new-data-gated** | §4.2 (b) |

---

## 5. CRITICAL feasibility — is the L1 benchmark RUNNABLE NOW on existing DANDI:001075 data?

**YES for the forward participation endpoint — this is the key feasibility answer.** DANDI:001075 (Randi/Leifer 2023)
**is** a **single-neuron-stimulation → whole-brain** calcium atlas, which is exactly the Shiu forward design: stimulate
one neuron, read which downstream neurons respond. The data are **already extracted and on disk**
(`EXP-CELEGANS01/cache/` per-trial stim-identity → downstream ΔF/F, confidence-filtered), so **no new external data and
no new download are required** for endpoint (a) and the three necessity nulls (c). The silencing arm (b) needs NEW
simultaneous-silencing data and stays gated (as the causal-2hop proposal already states).

**Is a participation (AP) endpoint genuinely UNMEASURED?** **Yes, but narrowly — and the review correctly cautions it
is a coarser re-view of the same data, not a new question independent of L2.** The SNSR-01/02 and CELEGANS-01
evaluations scored **amplitude-Spearman** (`spearmanr(|pred|, |ΔF/F|)`) as the **pre-registered decision endpoint = L2**,
with a secondary **3-class per-pair sign-accuracy** (excite/inhibit/none at the *same* 0.10 threshold — the "0" class IS
"does not participate", fit on training pairs, **non-decisive**). So a thresholded participation call is **not
conceptually new**; L1's genuine delta is narrow but real: it uses a **threshold-free, rank-based AP** (no TRAIN-fit
model-side threshold) **per source** against the **target-marginal baseline**, rather than per-pair sign-accuracy — a
legitimately coarser, tail-weighted view. It has **never been the scored/decision endpoint** in this series and is
unmeasured *as an AP-vs-target-marginal L1 metric*, but (per review #1) its outcome is **constrained by the L2 negative**
and expected to re-express the first-hop-small / deep-null pattern.

**→ RUNNABLE-NOW L1 RECORD (flagged), with a NULL-LEANING prior.** OBRI can produce an **L1 participation record on
EXISTING data** even though **L2 is negative**: it reuses committed assets, needs no new data, and directly answers
owner questions (a), (c), (d). **But the probable, and fully valid, outcome is NOT a headline L1 positive.** The L1
participation label is a deterministic binarization of the very ΔF/F the L2 amp-Spearman already scored, ranked by the
*same* model drive score (review #1), so L1 is a coarser re-view of the same data — not a question independent of the
L2 outcome. The L2 negative (deep-stratum significantly BELOW the trivial baseline; SNSR deep Δ CI includes 0) therefore
constrains L1: **the a-priori expectation is the SNSR first-hop-small / deep-null pattern re-expressed as AP** — a
small, first-hop-localized AP gain over the correct trivial baseline at best, and a deep-stratum null or
at/below-baseline aggregate. That null is a legitimate, publishable result that discharges the owner directive; it is
**not** a failure and must be pre-registered as the likely outcome. What L1 cleanly adds is a threshold-free, rank-based
re-view that separates "connectome predicts *which* neurons participate (L1)" from the settled "connectome barely
improves amplitude reconstruction (L2)" — scored honestly against the baseline that already beat the model at L2.

---

## 6. Caution (owner, BINDING) — do NOT transplant the fly's NT-sign assumptions to C. elegans

Shiu's sign is **predicted-presynaptic-NT** with a **zero-baseline** assumption that **breaks inhibitory predictions**
(inhibition onto a silent neuron has no effect). **Do NOT port that scheme to the worm.** The worm benchmark MUST use
the **receptor-grounded sign** — `receptor_sign_table.npz`, where **the POSTSYNAPTIC receptor determines the sign**
(e.g. glutamate → GluCl/AVR = inhibitory vs glutamate → GLR/NMR = excitatory; Fenyves 2020 NT+R rule over CeNGEN
receptor expression). This is a strictly better, measurement-grounded sign model than Shiu's, and it is the controlled
quantity in the shuffled-sign necessity test (§4.2c). Carrying the fly's basal-0 / presynaptic-only sign assumption
into the worm would reintroduce exactly the inhibitory-circuit failure mode Shiu acknowledges.

---

## 7. Should we reproduce ONE fly feeding-circuit intervention first?

**Recommendation: NO as a blocker; OPTIONAL as a cheap methodology smoke-test — go straight to the worm L1 benchmark.**
Rationale: (i) the worm L1 benchmark reuses OBRI's **own committed, leakage-audited** harness and data — the
participation-scoring + shuffle-control methodology does **not** depend on the fly code being correct; (ii) a fly
feeding-circuit reproduction (public `philshiu/Drosophila_brain_model`, Brian2, CPU-feasible for a single circuit)
validates *their* pipeline, not OBRI's worm scoring, so it is not on the critical path; (iii) it would, however, be a
**low-cost (CPU) confidence check** that we have correctly understood the participation/silencing endpoint before
freezing the worm pre-registration — useful but not required. **Proposed order:** freeze the worm L1 design → (optional,
time-permitting) reproduce one fly sugar-GRN→MN9 participation + one silencing call as a methodology sanity check →
independent review → run worm L1 **after** the live receptor-sign eval completes.

---

## 8. Sources (primary)

- Shiu et al. *A Drosophila computational brain model reveals sensorimotor processing.* Nature 634:210–219 (2024).
  https://www.nature.com/articles/s41586-024-07763-9 · doi:10.1038/s41586-024-07763-9
- Open-access preprint: PMC10187186. https://pmc.ncbi.nlm.nih.gov/articles/PMC10187186/
- Official code: https://github.com/philshiu/Drosophila_brain_model
- Eon fork (Shiu→Eon link): https://github.com/eonsystemspbc/drosophila_brain_model_lif ·
  https://github.com/eonsystemspbc/fly-brain
- GPU/JAX community reproductions: https://github.com/Pronexsteam/brainlab ·
  https://github.com/Kisame76/drosophila-brain-mlx · https://github.com/RandomMike1280/LauFF-MLX ·
  index: https://github.com/cobanov/awesome-fly
- Connectome: FlyWire materialization v630 (flywire.ai / Codex); NT predictions: Eckstein et al.
- Worm data: DANDI:001075 (Randi/Leifer 2023), version `0.240930.1859` — single-neuron-stim whole-brain atlas.
- Committed worm assets: `experiments/EXP-WORM/gpu/outputs/cook_herm.npz`,
  `experiments/EXP-WORM/gpu/receptor_sign_table.npz` (+ `.provenance.json`),
  `experiments/EXP-CAUSAL2HOP/relay_motifs_v4.json`, `experiments/EXP-CELEGANS01/` + `experiments/EXP-SNSR/` harness.

---

## 9. HARD-RULE compliance

Research/design only — **no run, no GPU, no commit, no outreach** (director commits; the live `.22` receptor-sign eval
untouched). Primary-sourced. Honest **L1 ≠ L2 ≠ L3** maintained throughout. Reuses committed assets only. The worm L1
**RUN** is gated on **independent review AND completion of the live receptor-sign frozen eval.** Fly NT-sign
assumptions are **not** transplanted to the worm (receptor-grounded sign only).

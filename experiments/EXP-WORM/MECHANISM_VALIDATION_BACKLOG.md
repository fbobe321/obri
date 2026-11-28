# EXP-WORM — MECHANISM-VALIDATION BACKLOG (ranked, falsifiable, feasibility-on-existing-data)

**Work package:** OBRI WP-D (Missing-Mechanism Research), governing PRD
`docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md` (mechanisms F1–F8; evaluation levels L1–L6; modules B0–B7).
**Date:** 2026-11-24 · **Author:** OBRI WP-D agent · **Status:** DESIGN / EVIDENCE ONLY.
**HARD RULES honored:** CPU-only, read-only. **No run, no sweep, no GPU, no data committed, no outreach.**
The frozen EXP-WORM receptor-sign evaluation (`.22`/`.21`) and its assets are **untouched**; nothing here
contends for those GPUs. Every candidate below is flagged for **director review before any run**.

> **What this document is.** A *ranked* backlog of bounded, falsifiable mechanism-validation experiments,
> ranked by **(biological evidence × discriminating power × feasibility-on-EXISTING-data)**. It **extends**
> — does not repeat — the settled OBRI work: the broad missing-mechanism map
> (`D2_MISSING_MECHANISMS.md`), the functional-measurement inventory (`FUNCTIONAL_MEASUREMENT_INVENTORY.md`),
> the Shiu prior-art + L1 design (`SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md`), the reconstruction architecture
> and requirements matrix (`docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md`, `D4_REQUIREMENTS_MATRIX.md`,
> `MODEL_DISCRIMINATION_MAP.md`), and the CAUSAL-TWIN / SNSR negatives. It cites those as settled and adds
> the **per-mechanism experiment designs, strong baselines, and existing-vs-gated verdicts** they did not
> individually specify.

---

## 0. What is already settled (cite, do not re-derive)

| Mechanism (F#) | Settled status (source) | Consequence for this backlog |
|---|---|---|
| **F1 receptor-specific SIGN** | Receptor-grounded per-edge sign table **built + frozen** (`receptor_sign_table.npz`, 32.3% coverage, **429 flips / 11.6%**, built with **zero DANDI:001075 access** — provenance verified this pass). The held-out sign experiment is the **frozen** EXP-WORM run (`ADD_MEASURED_PROPERTY_DESIGN.md`, candidate (b), reviewer GO). | **Sign is owned by the frozen run — do NOT duplicate.** The *kinetics* half of F1 (ionotropic vs metabotropic timing) is **not** addressed → below (C7, resolution-blocked). |
| **F4 functional synaptic efficacy (count≠weight)** | SNSR-01 first-hop **+0.0225** (held-id CI excl 0); **SNSR-02 bounded-negative beyond first hop** (Δ_DEEP +0.0095, CI incl 0; explicit-2-hop β=0.0). Per-edge measured weight = **data-blocked** (`D4 #2`, `MODEL_DISCRIMINATION_MAP`). | Amplitude efficacy is **settled first-hop-only**. Remaining *computable-now* angle = the Sale & Richardson parameter-free path reconciliation (C4). Per-edge weight stays gated. |
| **F2 neuropeptide / extrasynaptic** | **CELEGANS02 negative** (inferred edges → w=0, linear twin, RETIRED, scoped). Measured edge weights = **the #1 missing measurement**, owner-gated (`D5 §6`, `D4 #9`). | Measured-edge test stays **data-blocked** (C6). One narrow computable-now sub-test exists (unc-31 pairs) → C6. |
| **F3 graded/conductance dynamics** | C. elegans largely **graded/non-spiking** (biological fact, `D5 L2`); ephys-constrained conductance models exist for **~8 named classes** (Nicoletti 2019/2024) — a small subset, not 302 cells. | The **dynamics-class** question (graded vs LIF) is **untested on worm data** and computable now → C2. Full per-cell conductance = VC-blocked. |
| **F6 gap junctions** | Structure **measured** (Cook `Wg`, 2196 edges); conductance **data-blocked**; **never isolated as a mechanism** — only folded into CELEGANS03-H5, where it added nothing (`D4 #3`). | "Never isolated" = a genuine, bounded, computable-now gap → C3. |
| **baseline / tonic inhibitory activity** | Shiu's **basal-firing = 0** assumption is flagged (Shiu doc §1) as the one that **structurally breaks inhibitory predictions** (inhibition onto a silent neuron has no effect). **Not tested in any OBRI worm experiment.** | **The least-explored high-value mechanism** and directly computable now against signed ΔF/F → **C1 (top rank).** |

**The convergent honest prior over ALL candidates (binding):** three independent OBRI lines (CAUSAL-TWIN
negatives, CELEGANS03-H5 refutation of "models-too-simple", SNSR-02 deep-null) establish that on DANDI:001075
the binding constraint is **better-controlled measured data, not a richer model class.** Therefore the a-priori
expectation for every *amplitude* candidate below is the **SNSR first-hop-small / deep-null pattern**. A
candidate earns a high rank only if it tests a **qualitatively different capability** (e.g. producing an
inhibitory response *at all*) rather than an amplitude refinement the deep-null already governs.

---

## 1. RANKED BACKLOG (score = biological-evidence × discriminating-power × feasibility-on-existing-data)

| Rank | ID | Mechanism (F#) | Discriminating question | Data | Feasibility | Honest prior |
|---|---|---|---|---|---|---|
| **1** | **C1** | **baseline / tonic activity** (inhibition visibility) | Can measured **negative-ΔF/F (inhibitory)** responses be reproduced *at all*, and only with a non-zero operating point? | **DANDI:001075 (on disk)** | **NOW** (CPU rank-based; optional GPU-ABC) | **Best shot at a positive** — tests an absent capability, not an amplitude tweak |
| **2** | **C2** | **graded vs LIF dynamics** (F3) | Does graded/non-spiking dynamics beat a Shiu-style LIF of identical wiring+sign on worm participation? | **DANDI:001075 (on disk)** | **NOW** (GPU-ABC; CPU for rank-only) | Likely **null/small** — calcium @1.7 s blurs spiking vs graded (L6) |
| **3** | **C3** | **electrical gap junctions** (F6) | Does isolating gap-junction coupling improve held-out participation over a chemical-only + gap-shuffle null? | **DANDI:001075 (on disk)** | **NOW** (CPU rank-based; optional GPU-ABC) | Likely **small/null** — single unidentifiable `ggap`; H5 precedent |
| **4** | **C4** | **polysynaptic efficacy** (F4) | Does Sale & Richardson's parameter-free 2-step-path signal survive the degree-null on held-out amplitude? | **DANDI:001075 (on disk)** | **NOW** (parameter-free, CPU) | Likely **absorbed by degree-null** → reconciles with SNSR-02 |
| **5** | **C5** | **receptor sign — necessity** (F1) | Is the *real* receptor-sign flip pattern necessary (beats flip-matched null) for the inhibitory-response subset? | **DANDI:001075 (on disk)** | **NOW** but **defer** (frozen run owns sign) | first-hop-small; **do not contend with frozen run** |
| **6** | **C6** | **neuropeptide / extrasynaptic** (F2) | Do measured extrasynaptic (`unc-31`) pairs carry responses a synaptic-only model cannot? | partial NOW / **weights GATED** | narrow NOW; full **BLOCKED** | measured edge weights = #1 gated measurement |
| **7** | **C7** | **receptor KINETICS** (F1 second half) | Do metabotropic (slow) vs ionotropic (fast) edges differ in response timing? | **BLOCKED** (1.7 s calcium) | not feasible on 001075 | resolution-blocked; needs voltage/faster imaging |

---

## 2. Per-candidate detail (the 8 required fields each)

### C1 — Baseline / tonic activity: can inhibition be reproduced at all? *(TOP RANK, computable NOW)*

**(1) Best available measurement + source.** DANDI:001075 (Randi/Leifer 2023) single-neuron-stim →
whole-brain **signed** ΔF/F, **already extracted on disk** (`EXP-CELEGANS01/cache/f_sub-*.json`, 114 files,
confidence-filtered, 145/29 identity split). The dataset's **negative-ΔF/F responses are the measured
inhibitory-response set** — the signal this experiment targets. Receptor-grounded inhibitory edges from the
frozen `receptor_sign_table.npz` (518 covered-inhibitory + 428 postsynaptic flips) name *which* edges should
produce them. [MEASURED] ΔF/F, stim identity; [INFERRED] edge sign.

**(2) Published model implementations.** The contrast is a **model-class** one that already exists in-repo:
(i) the **zero-baseline LIF** family (B0-SHIU; `philshiu/Drosophila_brain_model` form) — Shiu's explicit
assumption that *inhibition onto a silent neuron has no effect*; (ii) the **non-zero-baseline graded**
membrane model (`closedloop/connectome_ns.py`, Wicks/Kunert form) which has a tonic operating point. No new
external model needed.

**(3) Parameter uncertainty.** The single new knob is the **tonic drive / resting operating point** (and, in
the graded model, `{Vth, kw, El}` that set where neurons sit relative to the inhibitory reversal). All are
`[INFERRED]`/BlindGuess today (D2 B1). But the *test is deliberately coarse*: it asks whether a non-zero
baseline is **necessary to reproduce negative responses at all**, which is robust to the exact tonic value.

**(4) Smallest testable circuit.** The held-out **inhibitory-response subset**: all (stim A → responder r)
pairs where (a) the receptor table predicts A→…→r net-inhibitory on the first hop, and (b) r is recorded for
A. Scored per held source, first-hop stratum primary (per the frozen L1 convention, `SHIU §4.2`).

**(5) Strong baseline (matched-null, flip-matched-style).** The **zero-baseline model is itself the strong
null** — it is the *status-quo field assumption* (Shiu), not a strawman. Two arms, identical wiring + identical
frozen sign + identical global gain, differing **only** in baseline: `baseline=0` (Shiu) vs `baseline>0`
(tonic). Plus a **sign-flip-matched null** (permute which inhibitory edges carry the flip, as in
`ADD_MEASURED_PROPERTY_DESIGN §3`) to prove any gain is the *real* inhibitory pattern, not merely "some
inhibition."

**(6) Falsifiable bounded experiment + pre-committed decision rule.**
- **Endpoint:** recovery of the **signed negative-response subset** — report (i) per-source AP for predicting
  `ΔF/F(A→r) < −0.10` (measured-inhibition participation), non-zero-baseline vs zero-baseline; and (ii)
  signed-response Spearman on that subset. Held-source paired CI, scored **once** on the locked 29 held.
- **GO (bounded-positive) iff:** non-zero-baseline beats zero-baseline on the negative-subset AP with
  **held-source paired CI excluding 0 in the first-hop stratum**, AND it beats the flip-matched null
  (rank-based p≤0.05). A pure zero-baseline model that cannot produce *any* negative response scores at
  chance on this subset by construction — the pre-registered contrast.
- **STOP/null:** if the non-zero-baseline arm does **not** separate, the honest reading is that at calcium
  resolution the inhibitory subset is not recoverable from wiring+sign even with a baseline → reinforces the
  data-limited verdict for inhibition specifically.

**(7) Can existing observations already distinguish the hypotheses? YES — this is the key feasibility win.**
The negative-ΔF/F responses **already exist on disk**; the receptor-sign inhibitory edges already exist; both
model arms already exist in-repo. No new data. The discrimination is **computable now**, and — unlike every
amplitude candidate — it is **not** a coarser re-view of the settled amp-Spearman: it is a *signed,
subset-specific* endpoint that the sign-blind SNSR/CELEGANS primary never scored, and that the frozen
sign-experiment scores only as a non-gating secondary (S1/S2) **without a zero-baseline arm**. This experiment
adds the zero-baseline contrast the frozen run does not run.

**(8) Honest prior.** **Mildly positive — the best-positioned candidate.** A non-zero baseline is a genuine
qualitative enabler (a zero-baseline model *cannot* express inhibition — Shiu's own acknowledged failure),
so first-hop inhibitory edges with a correct receptor sign have a real chance of a bounded positive on the
negative subset. The deep stratum will still likely be null (SNSR-02). Ceiling: this would show "a non-zero
operating point is necessary to see inhibition in the first hop," **not** amplitude reconstruction, **not**
recovered conductances, **not** reconstruction.

**Blockers:** none for the computable-now rank-based version. The optional ABC-fit refinement is GPU
(schedule on `.20` or after receptor-sign frees `.22/.21`; **never** contend). Honest caveat: the inhibitory
subset is a **minority** of responses → power is limited; report n(negatives) per source and drop sparse sources.

---

### C2 — Graded vs LIF dynamics (F3): is LIF appropriate for the worm? *(computable NOW)*

**(1) Measurement + source.** DANDI:001075 on disk (participation + signed amplitude), 145/29 split.
**(2) Published implementations.** Both exist: B0-SHIU **LIF** (retained for cross-species comparison per PRD
§Primary-reference) vs the in-repo **graded** model (`connectome_ns.py`); c302 (MIT) is the reusable graded
scaffold if a richer conductance arm is wanted. **(3) Parameter uncertainty.** Both arms share the same six
globally-fit edge-class scalars (`worm_infer.py` PARAMS); the *only* structural difference under test is
spiking-threshold-reset (LIF) vs graded-sigmoid release — no extra DOF if gains are matched. **(4) Smallest
circuit.** The full held-out participation set, first-hop stratum primary. **(5) Strong baseline.** The LIF
arm **is** the matched null — same wiring, same frozen sign, same gain, same global scale (literally B0-SHIU
ported to the worm connectome). This directly answers the PRD's explicit "do NOT assume LIF is appropriate"
question with a controlled ablation. **(6) Experiment + rule.** Per-source first-hop AP (participation) +
amp-Spearman (amplitude), graded vs LIF, held-source paired CI, scored once. **GO iff** graded beats LIF with
paired CI excl 0 in the first-hop stratum. **(7) Existing data distinguishes? YES, now** — no new data; both
models runnable on the committed harness; the rank-based participation version needs **no fitting (CPU)**.
**(8) Honest prior: likely NULL or small.** Calcium at ~1.7 s is a slow, saturating proxy (L6 HARD RULE) that
**blurs the very spiking-vs-graded distinction** this tests, and the data-limited verdict predicts model-class
changes wash out. A clean null is the expected, publishable "detailed dynamics add complexity, not accuracy"
result — and it would be the **first controlled worm test of LIF-appropriateness**, which the PRD demands.
**Blockers:** calcium observation model caps resolvability (the discriminating modality — voltage/spikes — is
not in open data); GPU only if the ABC-fit arm is added.

---

### C3 — Electrical gap junctions (F6), isolated for the first time *(computable NOW)*

**(1) Measurement + source.** Cook `Wg` gap matrix (2196 edges, on disk `cook_herm.npz`) + DANDI:001075
responses. [MEASURED] gap *adjacency*; [DATA-BLOCKED] gap *conductance*. **(2) Implementations.** The graded
model already carries `Igap` with a single scalar `ggap` (`connectome_ns.py:82,112`); Izquierdo-Beer 2018 [PR]
is the published warrant that gap coupling is the inter-unit coordinator. **(3) Parameter uncertainty.**
`ggap` is one BlindGuess scalar → carry an *ensemble* over a prior range, do not collapse (NI02/03 preserve-
uncertainty rule). **(4) Smallest circuit.** Downstream responders reachable via a gap edge but **not** via any
chemical path (the subset where gaps can add information the chemical graph cannot). **(5) Strong baseline.**
Two nulls: (i) **chemical-only** (`ggap=0`); (ii) **gap-shuffle** — permute gap edges preserving gap-degree
(the `degree_preserving_shuffle` already ported CELEGANS01→SNSR). A real-gap win must beat **both**.
**(6) Experiment + rule.** Per-source first-hop AP on the gap-reachable subset, real-gap vs `ggap=0` vs
gap-shuffle, held-source paired CI, scored once. **GO iff** real gaps beat *both* nulls with CI excl 0,
first-hop. **(7) Existing data distinguishes? YES, now** — all assets on disk; **isolating gap junctions as a
mechanism has never been done** (D4 #3 folded them into H5), so even a null is a non-duplicative, informative
result. **(8) Honest prior: small/null** — a single unidentifiable conductance, and H5 found gaps added
nothing in a richer MLP. Ceiling: a structural-coupling result, not a measured gap conductance. **Blockers:**
gap *conductance* is data-blocked (dual-patch, invasive, not open) → only the *structural* contribution is
testable now; GPU only for the ABC-ensemble arm.

---

### C4 — Polysynaptic efficacy: Sale & Richardson path-predictor reconciliation (F4) *(computable NOW)*

**(1) Source.** Cook connectome + Randi atlas (both on disk). **(2) Implementation.** Re-implement Sale &
Richardson 2026 (bioRxiv `10.64898/2026.11.03.762695`, **PREPRINT**) parameter-free 2-step-path predictor.
**(3) Parameter uncertainty.** None — parameter-free (a feasibility asset). **(4) Smallest circuit.** The ≥2-hop
(DEEP) held-out stratum where all current models tie. **(5) Strong baseline.** The **degree-preserving null**
(SNSR-02's own) — the exact control that absorbed the deep signal before. **(6) Experiment + rule.** Score the
path predictor in the committed SNSR-02 hop-stratified held-out harness on **amplitude** vs the degree-null;
**GO iff** it beats the degree-null on the DEEP stratum with CI excl 0. **(7) Existing data distinguishes?
YES, now** — resolves a live contradiction (their "2-step paths carry predictive info" vs SNSR-02's
explicit-2-hop β=0.0) **without new data** (`MODEL_DISCRIMINATION_MAP` candidate C2). **(8) Honest prior: the
2-step signal is probably the degree/path-count structure the degree-null already absorbs** → reconciles with,
does not overturn, SNSR-02. If it *survives* the degree-null, that is a genuine new beyond-first-hop signal and
would be the most consequential positive in the set. **Blockers:** depends on faithfully reproducing another
group's preprint method first (flag preprint status; reconcile endpoint before use).

---

### C5 — Receptor-sign NECESSITY (F1) — computable now but **DEFER** (frozen run owns sign)

Design-complete via the frozen `ADD_MEASURED_PROPERTY_DESIGN.md` (candidate (b), flip-matched null, GO rule).
**Do not open a parallel sign experiment** — it would duplicate and could be read as contending with the
frozen `.22/.21` run. The one *non-duplicative* extension is the **signed-inhibitory-subset** necessity angle,
which is **folded into C1** (C1 uses the flip-matched null on the negative subset the frozen primary scores
sign-blind). Rank 5 = settled/absorbed, listed for completeness. **Blocker:** frozen-run ownership; honor the
PRD freeze.

---

### C6 — Neuropeptide / extrasynaptic (F2) — narrow-NOW, measured-weights **BLOCKED**

**(1) Source.** Randi 2023 identifies **≥53 candidate purely-extrasynaptic (`unc-31`) pairs** — measured
*anchor* that the wireless layer carries real signal (`D5 §L3b`). Ripoll-Sánchez 2023 inferred edges (31,417)
are **expression-predicted, not measured**. **(2) Implementations.** Synaptic-only twin (CELEGANS01) vs
+inferred-edges (CELEGANS02, **already negative, RETIRED**). **(3) Parameter uncertainty.** Edge weights
`[INFERRED]`/unconstrained — the source of CELEGANS02's unidentifiability. **(4) Smallest circuit.** The
`unc-31` extrasynaptic pairs that have **no** chemical/gap path. **(5) Baseline.** A synaptic-only model that
structurally cannot connect those pairs. **(6) Experiment + rule.** Narrow computable-now test: do the ≥53
`unc-31`-pair responses on disk show above-null structure a synaptic-only model cannot produce? **GO** would be
suggestive only (n small). **(7) Existing data distinguishes? PARTIALLY** — the narrow unc-31 anchor test is
computable now, but the **decisive** test (measured extrasynaptic edge *weights* co-registered to function) is
the **#1 missing measurement**, owner-gated, exists in no species. **(8) Honest prior:** the inferred-edge
linear instantiation is a **scoped negative** (do not generalize to "extrasynaptic unimportant"); the narrow
unc-31 test is underpowered. **Blocker:** measured edge weights — owner-gated, no open dataset.

---

### C7 — Receptor KINETICS (F1 second half) — **BLOCKED on observation resolution**

The frozen sign experiment addresses receptor *sign*; receptor **kinetics** (fast ionotropic vs slow
metabotropic/GPCR timing, flagged by CeNGEN metabotropic expression) is **not** addressed. **Verdict: not
feasible on DANDI:001075** — distinguishing fast vs slow synaptic kinetics requires sub-second temporal
resolution, but the open functional data is GCaMP at **~1.7 s volume rate** (L6), which filters out the
kinetic signature. Needs voltage imaging / faster indicators / targeted ephys → **new-measurement territory**,
M7 roadmap. Documented here as an evaluated-but-not-runnable mechanism (per the completion gate).

---

## 3. Computable-NOW on DANDI:001075 (no new data) vs BLOCKED — the owner's priority question

**Computable NOW on the existing on-disk atlas (no new measurement):** **C1** (baseline/inhibition), **C2**
(graded vs LIF), **C3** (gap junctions isolated), **C4** (path-predictor reconciliation). C1/C3 have a
**CPU-only rank-based participation** form (no ABC fitting); C2/C4 likewise have parameter-free/rank-only
forms; the amplitude/ABC refinements are GPU but schedulable off the frozen pool.

**Blocked on new / gated measurement:** **C6 measured extrasynaptic weights** (the #1 missing measurement,
owner-gated), **C7 receptor kinetics** (1.7 s calcium resolution), full **per-cell conductances** (VC,
invasive), **per-edge functional weights** and **release statistics** (owner-gated) — all confirmed by
`D4_REQUIREMENTS_MATRIX` (11 of 15 mechanisms UNKNOWN **for lack of measurement, not model**).

**Feasibility honesty:** all four computable-now candidates share the **same ceiling** — they are scored on
calcium (≠ spikes, ≠ voltage; across-animal pooling by identity ≠ same individual), so a bounded positive is
L1/first-hop at best and is **prediction, never reconstruction**. The honest expected modal outcome across
C2/C3/C4 is **null/deep-null** (data-limited verdict); **C1 is the one with a real shot at a positive** because
it tests a qualitatively absent capability (producing an inhibitory response at all) rather than an amplitude
refinement.

---

## 4. ≤8-line SUMMARY (for director review)

1. **Ranked top-3:** **C1 baseline/tonic-activity → inhibition visibility** (can the measured negative-ΔF/F
   subset be reproduced *at all*, and only with a non-zero operating point — the zero-baseline Shiu model as
   the strong matched null); **C2 graded-vs-LIF dynamics** (first controlled worm test of the PRD's
   "LIF-is-not-appropriate" claim); **C3 gap junctions isolated for the first time** (vs chemical-only +
   gap-shuffle nulls).
2. **Computable NOW on DANDI:001075 with no new data:** **C1, C2, C3, and C4** (Sale & Richardson path-predictor
   reconciliation) — all reuse the committed 145/29 harness; C1/C3 have CPU-only rank-based forms.
3. **Single highest-value:** **C1** — it is the only candidate testing a *qualitatively absent* capability
   (a zero-baseline model structurally cannot express inhibition — Shiu's own acknowledged failure mode),
   uses the under-exploited **signed** ΔF/F already on disk, is **not** a re-view of the settled sign-blind
   amp-Spearman, and does **not** contend with the frozen sign run.
4. **Honest prior:** C2/C3/C4 most likely **null/deep-null** (data-limited, not model-limited — settled);
   **C1 mildly positive at first-hop** at best. All are prediction, not reconstruction; **flag C1 for director
   review before any run — design/evidence only, nothing launched.**

---

## 5. Provenance / honesty footer
Design/evidence synthesis only. **No code run, no sim, no sweep, no GPU touched, no data downloaded, no
external contact; director commits.** The frozen receptor-sign evaluation and `.22/.21` GPUs are **untouched**.
Model-structure claims verified against committed assets this pass (`connectome_ns.py`, `worm_infer.py`,
`receptor_sign_table.provenance.json` — coverage 32.3%, 429 flips confirmed; `EXP-CELEGANS01/cache/` 114
extracted subjects on disk). Biology/prior-art is primary-sourced [PR] (Shiu 2024 10.1038/s41586-024-07763-9;
Fenyves 2020 10.1371/journal.pcbi.1007974; Izquierdo-Beer 2018; Ripoll-Sánchez 2023 10.1016/j.neuron.2023.09.043;
Randi 2023 10.1038/s41586-023-06683-4; Nicoletti 2019 10.1371/journal.pone.0218738) or cites a settled OBRI doc
[DOC] rather than re-deriving it (D2, D4, D5, MODEL_DISCRIMINATION_MAP, SHIU2024, FUNCTIONAL_MEASUREMENT_INVENTORY,
SNSR-02, CELEGANS01/02/03-H5). Sale & Richardson 2026 is a **PREPRINT** (flagged). Honesty boundaries held:
[MEASURED] ≠ [INFERRED] ≠ [IN-SILICO]; a computable-now participation/signed-subset win is **L1/first-hop
prediction**, not amplitude (L2), not emulation (L3), not recovered weights/conductances/memory; calcium ≠
voltage ≠ spikes; across-animal pooling ≠ same individual. A null is the honest, pre-registered modal outcome
for C2/C3/C4 and a fully valid result.

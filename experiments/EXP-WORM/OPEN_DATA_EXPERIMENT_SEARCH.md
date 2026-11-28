# EXP-WORM — Broader Open-Data Experiment Search (beyond C1–C4)

**Work package:** OBRI Night Work ON-3 (P1) · **Date:** 2026-11-24 · **Author:** OBRI ON-3 agent.
**Type:** search / triage only — **CPU-only, read-only. No run, no fit, no sweep, no GPU, no bulk download,
no outreach.** Only dataset metadata/manifests and published descriptions were fetched (bounded header/API
checks); nothing committed to `.research_data`. The frozen receptor-sign evaluation (`.22`/`.21`) and its
assets were **not touched**. Every candidate below is flagged **for director review before any full design** —
this document launches nothing.

**Mandate (owner, qualifying the earlier overclaim).** C1–C4 being foregone on DANDI:001075 is **not** proof
that *every* useful open-data mechanism experiment is exhausted. This pass searches **beyond C1–C4** — other
open C. elegans / small-nervous-system datasets and different endpoints/mechanisms — for an experiment that
clears the **same three bars** C1–C4 were judged on:
1. **Construct validity** — endpoint measures the *mechanism*, with a decisive matched null controlling the
   operative confound, buildable from committed/open data.
2. **Power on existing data** — the held positive/test class is large enough for an honest CI to exclude 0.
3. **Non-duplication** — genuinely distinct from (a) the frozen receptor-sign run and (b) the settled
   SNSR / CAUSAL-TWIN beyond-first-hop negatives.

Per the mandate, C1–C4 are **not re-screened** here (see `MECHANISM_VALIDATION_BACKLOG.md`,
`C1_DESIGN_REVIEW.md`, `C234_FEASIBILITY_SCREEN.md`). This is a search of the space *they did not cover*.

---

## 0. The invariant that governs the whole search (why the dataset, not the model, is the limit)

C1–C4 each died on a **measurement wall**, not a modelling one (`C234_FEASIBILITY_SCREEN §4`). Collapsing the
four verdicts, every open-data worm mechanism test to date is capped by **three walls that are properties of
the measurement modality, not of DANDI:001075 specifically:**

- **W1 — resolution.** The functional readout is GCaMP calcium at a **~1–1.7 s volume rate**, integrated over a
  multi-second window. This **filters out sub-second kinetics / dynamics-class signatures** (killed C2 graded-vs-LIF
  and C7 receptor-kinetics).
- **W2 — across-animal pooling.** Identity-pooled responses across many individuals ≠ a reconstructed individual
  (bounds every positive to L1/first-hop *prediction*, never reconstruction).
- **W3 — stimulation-only, no silencing.** The only causal perturbation in open data is **excitatory** optogenetic
  stimulation; there is **no systematic whole-brain inhibitory / silencing perturbation**, which is what a
  *necessity* test of an inhibitory edge requires (the construct that sank C1).

**The search question therefore sharpens to:** does any *other* open worm dataset **break W1, W2, or W3** — i.e.
offer voltage/faster indicators, within-individual causal edge tests, or silencing — or does any *different
endpoint* evade them? If no open dataset breaks the walls, then widening the dataset list cannot widen the
mechanism-test space, and the C1–C4 negative generalizes — which is itself the owner's answer.

---

## 1. Search space surveyed (datasets — accessibility verified this pass)

Fetched live 2026-11-24 via the DANDI REST API (dandiset metadata) and web metadata; **no asset bytes pulled.**

| Source | What it is | Modality / perturbation | Access (verified) | Breaks a wall? |
|---|---|---|---|---|
| **DANDI 001075** (Randi/Leifer) | single-neuron **optogenetic-stim** → whole-brain response atlas | calcium; **excitatory** stim | OPEN (C1–C4 incumbent) | — (the walls were measured *here*) |
| **DANDI 000776** (Flavell/Atanas 2023) | 38 freely-moving worms, whole-brain + behavior, NeuroPAL | calcium ~1.667 Hz; **observational** (no perturbation) | OPEN, CC-BY | W2 partial (within-individual) — but no perturbation |
| **DANDI 000981** (Curr Biol 2026) | whole-brain **chemosensory** responses, **both sexes**, NeuroPAL | calcium; **sensory** stim | OPEN, 47 assets / 82 GB | No (sensory input ≠ per-edge causal; calcium) |
| **DANDI 001623** (Dunn et al. 2025, Curr Biol) | whole-brain + **closed-loop targeted optogenetics**, short-term memory / decision task | calcium; **targeted excitatory** stim in a VR task | OPEN, 95 assets / 774 GB | No (still excitatory stim + calcium; emergent-manifold endpoint) |
| **DANDI 000565 / 000692** | immobilized / semi-restricted whole-brain **spontaneous** GCaMP + NeuroPAL | calcium; **spontaneous** (no stim) | OPEN (565: 21 assets; 692: 9 assets) | No (spontaneous; global-state confound) |
| **DANDI 000541** | NeuroPAL microfluidic-chip images + GCaMP activity | calcium; chip-delivered | OPEN, 21 assets | No |
| **DANDI 000472 / 000714 / 000715** | NeuroPAL **structural atlas** images (positions/colors) | **structural only, no timeseries** | OPEN | No (no function) |
| **DANDI 000449 / 000680** | (Voleti SCAPE moving; spontaneous) | — | OPEN but **0 published assets** (empty/draft) | n/a |
| **Kato 2015 + Nichols 2017** (Zimmer lab) | immobilized whole-brain spontaneous (Kato); global sleep/quiescence state (Nichols) | calcium; **spontaneous** | OPEN on **OSF** (osf.io/2395t) | No (spontaneous; pre-NeuroPAL) |
| **WormID / "Unifying community datasets"** corpus | **108 worms, 6 datasets, 5 labs**, harmonized NeuroPAL IDs | aggregates the **spontaneous + identified** sets above | OPEN | No — it is an **identity-labelling** corpus, not new causal leverage |

**Decisive structural finding:** **none** of these breaks W1/W2/W3. Every open worm functional set is **GCaMP
calcium** (no open voltage / faster-indicator whole-brain set exists); the only causal perturbation anywhere is
**excitatory** stimulation (001075, 001623) — **no open silencing**; the within-individual sets (000776, spontaneous
corpus) are **observational** and dominated by the global motor-command manifold (Kato 2015's central finding),
so their within-animal structure is a behavioral-state correlate, not a causal edge test. Broadening the dataset
list **adds more calcium, not a new modality.**

---

## 2. Per-candidate three-bar verdicts (the experiments C1–C4 did not cover)

### N1 — Sex-dimorphism of chemosensory response vs the sex-specific connectome (DANDI 000981) — **FOREGONE**
*Design.* 000981 records whole-brain chemosensory responses in **both sexes** (NeuroPAL-identified). The one
genuinely novel mechanism angle in the whole search: does the **sex-specific wiring** (Cook male vs hermaphrodite
connectome) predict the **measured sex-difference** in response better than a sex-label-shuffle null? Untouched by
all prior OBRI work (which is hermaphrodite-only).
- **Bar 1 construct — FAIL.** A measured hermaphrodite↔male response difference is confounded by sex-differences in
  **receptor expression, sensory-neuron complement, and neuromodulatory tone**, not wiring alone. No matched null
  can isolate "wiring" from the co-varying receptor/neuromodulator differences from calcium responses → the
  endpoint scores a sex nuisance correlate.
- **Bar 2 power — FAIL (likely).** ~47 assets split across two sexes; the decisive "dimorphic-edge × recorded-responder"
  subset is first-hop-concentrated and small — the C1/C3 n≈2 pattern.
- **Bar 3 non-dup — FAIL.** Despite the novel topic, the endpoint is still "connectome predicts a calcium response,"
  which routes to the settled data-limited structure→function verdict, now with an *added* uncontrollable confound.
- **Verdict: FOREGONE** (construct + power). It is the **single most novel** untouched direction, so it is flagged
  below as the only one worth a director's glance — but it is foregone on construct, not merely power.

### N2 — Spontaneous functional-connectivity vs connectome (Kato/Nichols OSF; 000565/000692/000776; WormID corpus) — **FOREGONE**
*Design.* Does connectome structure predict pairwise **spontaneous** cross-correlation / lagged coupling beyond a
degree+distance null, pooled over the 108-worm identified corpus?
- **Bar 1 construct — FAIL (decisive).** Kato 2015's own result is that worm spontaneous activity is **low-dimensional,
  organized by a single global motor-command manifold**; pairwise correlations are dominated by **co-membership in
  that latent state**, not by the connecting edge. The required control (regress out the global state) removes most of
  the signal; what remains is the settled functional-correlation ≠ connectome-weight question.
- **Bar 3 non-dup — FAIL.** This is the CAUSAL-TWIN / functional-correlation question already settled **negative**
  (correlation structure does not recover measured weights), now on more animals of the same modality.
- **Verdict: FOREGONE** (construct + non-dup). More identified worms raise *n* but cannot remove the global-state
  confound or the calcium wall. The WormID corpus’ value is **neuron-ID robustness**, not a new mechanism.

### N3 — Connectome prediction of the working-memory oscillation / neural manifold (DANDI 001623, Dunn 2025) — **FOREGONE**
*Design.* 001623 is the one genuinely different perturbation paradigm: **closed-loop targeted optogenetics** +
whole-brain imaging in a sensory-guided **short-term-memory** decision task (memory held in the relative *phase* of
two distributed neural oscillators). A mechanism test would ask whether a connectome property predicts the
memory-oscillation / manifold structure beyond a matched null.
- **Bar 1 construct — FAIL.** The endpoint is an **emergent dynamical-systems / manifold-phase** property, several
  levels above an edge mechanism; there is **no clean edge-level matched null** for "phase-coded working memory,"
  and the confounds (global state, task structure, population geometry) are enormous. Still **calcium** (W1) and the
  optogenetics is **excitatory targeted stim**, not silencing (W3).
- **Bar 2 power / Bar 3 non-dup — FAIL/weak.** Task- and animal-specific; across-animal calcium; routes to the same
  data-limited structure→function verdict for any edge-level claim.
- **Verdict: FOREGONE** for a bounded *mechanism-validation* now. **Noted for the future:** it is the most
  interesting open worm dataset for an eventual *emulation*-level (L3) question — "does a reconstructed model
  reproduce the working-memory oscillator phase?" — but that is aspirational, not a bar-clearing mechanism test, and
  the data is 774 GB (no bulk pull). Analysis code is open (focolab/2025-dunn-et-al-curr-biol).

### N4 — Identified-circuit motif with a strong prior: AFD→AIY Ca-gated sign switch (lit + 001075) — **FOREGONE**
*Design.* The best-measured worm microcircuit (`FUNCTIONAL_MEASUREMENT_INVENTORY §3`): AFD→AIY signalling switches
excitatory↔inhibitory as a function of AFD intracellular Ca (Luo 2014). Falsifiable: does AFD stimulation produce the
**measured Ca-gated nonlinear sign** in AIY?
- **Bar 2 power — FAIL (decisive).** In 001075 this is a **single edge** with few observations — the n≈2 catastrophe
  that sank C1 (negatives) and C3 (gap subset). The measured sign-switch ground truth lives in **scattered literature**
  (Luo 2014; eNeuro 2020), not one held-out open dataset.
- **Bar 1 construct — partial.** The prior is strong and specific, but the nonlinearity needs sub-second AFD-Ca state
  the calcium readout blurs (W1).
- **Verdict: FOREGONE** (power + resolution). A genuine validation *target* someday, not a powered open-data experiment now.

### N5 — Cross-lab external replication of the SNSR first-hop positive (000565 / 000981 / 000692 identified responses) — **FOREGONE *as a mechanism* (flagged as a robustness item)**
*Design.* OBRI's one durable positive is the **first-hop structure→function** signal (SNSR-01, +0.0225, held CI
excl 0). The new identified datasets (immobilized/spontaneous/chemosensory) could serve as an **independent,
cross-lab held-out test** of that first-hop signal.
- **Bar 3 non-dup — FAIL by definition.** It re-tests the *settled* SNSR-01 endpoint, not a new mechanism.
- **But:** it is the **one constructive thing the broadened dataset list genuinely enables** — external validation of
  the first-hop positive on independent animals/labs would strengthen (or honestly qualify) the single OBRI positive.
- **Verdict: FOREGONE as a "new mechanism beyond C1–C4"** (duplicative), **but flagged for director review as a
  low-cost robustness / external-replication item** — explicitly a confirmatory check, not a new mechanism and not a
  reconstruction claim. (Honest caveat: spontaneous/sensory responses are not single-neuron-stim first-hop pairs, so
  the replication is approximate, not a like-for-like of 001075's stim design.)

### N6 — Adaptation / response time-constant signatures across datasets — **FOREGONE (= C7, resolution-blocked)**
Response-kinetics / adaptation endpoints (metabotropic-slow vs ionotropic-fast) require sub-second resolution; **every**
open worm set is ≥~1 Hz whole-brain calcium (W1). No open voltage/faster-indicator whole-brain dataset exists to
break it. **FOREGONE** on the same wall as C7, now confirmed across the full dataset list, not just 001075.

### (Flavell 000776 mechanism-angle — out of scope / already owned.) 
000776 within-individual neural↔behavior is **already the Track-D direction** (`FLAVELL_000776_READINESS.md`) and is
**observational** (no perturbation); the committed Flavell power work even reads **UNDERPOWERED → NO-GO**
(`FLAVELL_POWER.md`). It is a decoding/individuality testbed, **not** a connectome-edge-mechanism experiment, and is
already claimed — so it is not a new mechanism candidate for this search.

---

## 3. Synthesis — the search is dataset-invariant

| Candidate | Breaks W1 (resolution)? | Breaks W2 (same-animal causal)? | Breaks W3 (silencing)? | Three-bar verdict |
|---|---|---|---|---|
| N1 sex-dimorphism (000981) | No | No | No | **FOREGONE** (construct+power) — *most novel* |
| N2 spontaneous FC (Kato/Nichols/corpus) | No | No (observational) | No | **FOREGONE** (construct+non-dup) |
| N3 memory manifold (001623 Dunn) | No | No | No (excitatory stim) | **FOREGONE** (construct) |
| N4 AFD→AIY motif | No | No | No | **FOREGONE** (power+resolution) |
| N5 cross-lab first-hop replication | No | No | No | **FOREGONE as mechanism** → flagged robustness item |
| N6 kinetics/adaptation | No | No | No | **FOREGONE** (= C7) |

**No candidate breaks any wall, and none clears all three bars.** The reason is structural and now
*demonstrated across the full open corpus*, not asserted from one dataset: **there is no open whole-brain worm
dataset with voltage/faster-indicator imaging, within-individual causal edge tests, or inhibitory/silencing
perturbation.** Every open set is identity-pooled calcium with (at most) *excitatory* stimulation. Therefore the
mechanism-test space is bounded by the measurement modality, and widening the dataset search **confirms** rather than
overturns the C1–C4 / SNSR / CAUSAL-TWIN convergent negative. The measurements that would unblock each class — voltage
/ sub-second kinetics, measured gap & per-edge conductances, within-individual silencing, a causal-2-hop acquisition —
remain **new-measurement (owner-gated) territory**, exactly as `C234_FEASIBILITY_SCREEN §4` localized.

---

## 4. Bottom line

**Does ANY new viable open-data mechanism experiment exist beyond C1–C4?** **No.** Across 12 DANDI C. elegans
dandisets, the Kato 2015 / Nichols 2017 OSF sets, the 108-worm WormID identity corpus, the Dunn 2025 closed-loop
memory set, and six distinct new endpoint classes, **zero candidates clear construct validity · power · non-duplication**
on open data. Each dies on the same three measurement walls that killed C1–C4, which are invariant across the
open worm corpus. This **strengthens the B1 case**: the binding constraint is better-controlled **measured data**
(a new modality or a within-individual causal/silencing acquisition), **not** a richer model or an unexamined dataset.

**If forced to name a single "best" lead** (none viable as a bar-clearing mechanism):
- **Most novel direction:** **N1** (sex-dimorphism on DANDI 000981) — the only genuinely untouched *topic*, but
  **FOREGONE on construct + power** (sex confounds receptor/neuromodulator with wiring).
- **Most constructive use of the new data:** **N5** (external cross-lab replication of the first-hop positive on
  000565/000981/000692) — **not a new mechanism** (duplicative of SNSR-01 by design), but a cheap robustness check
  on OBRI's one durable positive, which the director may wish to scope separately.

Neither is a GO. **The honest result is "none" — a disciplined, pre-registered negative that documents the search
breadth rather than inventing a viable experiment.**

---

## 5. ≤8-line summary

1. **Searched (all accessibility-verified this pass, metadata only):** 12 DANDI C. elegans dandisets (incl. 000776
   Flavell behavior, 000981 both-sexes chemosensory, 001623 Dunn closed-loop memory, 000565/000692 spontaneous),
   Kato 2015 + Nichols 2017 (OSF), and the 108-worm WormID identity corpus.
2. **Endpoints surveyed:** sex-dimorphism (N1), spontaneous functional-connectivity (N2), memory/manifold (N3),
   AFD→AIY Ca-gated-sign motif (N4), cross-lab first-hop replication (N5), kinetics/adaptation (N6).
3. **Any new viable mechanism experiment beyond C1–C4? NO** — none clears construct validity · power · non-duplication.
4. **Why (dataset-invariant):** every open worm set is **identity-pooled GCaMP calcium** with at most **excitatory**
   stimulation — **no open voltage/faster-indicator, no within-individual causal edge test, no silencing.** The limit
   is the measurement modality, not the dataset or model.
5. **Single best candidate:** **none viable.** Most *novel* = N1 (sex-dimorphism, 000981) but FOREGONE on construct+power;
   most *constructive* = N5 external replication of the SNSR first-hop positive — a robustness item, **not** a new mechanism.
6. **This strengthens B1:** the forward path is new *measurement* (voltage/kinetics, measured conductances,
   within-individual silencing / causal-2-hop), owner-gated — consistent with C1–C4 and the SNSR/CAUSAL-TWIN negatives.
7. **Search/triage only — nothing launched; frozen `.22/.21` receptor-sign run untouched; no bulk download; director commits.**
8. **Flag:** if the director wants one item progressed, it is **N5 as a scoped robustness replication** (not a mechanism)
   — any mechanism claim remains open-data-foregone pending a new measurement modality.

---

### Provenance / honesty footer
Search/triage only; no code run, no sim, no sweep, no GPU, no bulk data download, no outreach (director commits this
md). Dataset accessibility verified live 2026-11-24 via the DANDI REST API (`api.dandiarchive.org`, dandiset metadata
for 000449/000541/000565/000680/000692/000776/000981/001075/001623 and the NeuroPAL atlas sets) and web metadata for
Kato 2015 / Nichols 2017 (OSF osf.io/2395t) and the WormID "unifying community datasets" corpus; **only
metadata/manifests and published descriptions were read — no asset bytes pulled.** Dunn et al. 2025 characterized from
the Current Biology abstract + focolab GitHub. Prior OBRI status cited, not re-derived: `MECHANISM_VALIDATION_BACKLOG.md`,
`C1_DESIGN_REVIEW.md`, `C234_FEASIBILITY_SCREEN.md`, `FUNCTIONAL_MEASUREMENT_INVENTORY.md`, `D2_MISSING_MECHANISMS.md`,
`FLAVELL_000776_READINESS.md` / `FLAVELL_POWER.md`, `EXP-DATASCAN/DATASET_CATALOG.md`, and the settled
`EXP-SNSR-02_RESULT.md` / CAUSAL-TWIN negatives. Honesty boundaries held: `[MEASURED]` calcium ≠ `[INFERRED]` sign /
weight; calcium ≠ voltage ≠ spikes; across-animal identity pooling ≠ a reconstructed individual; a first-hop
prediction ≠ reconstruction. **FOREGONE-ON-OPEN-DATA is a valid, pre-registered outcome and is preserved as such; the
honest "none" documents search breadth and strengthens the measured-data (B1) case rather than hiding a dead end.**

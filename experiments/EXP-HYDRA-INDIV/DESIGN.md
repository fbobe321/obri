# EXP-HYDRA-INDIV · DESIGN + GO/NO-GO-TO-BUILD (pre-registration)

**Status:** DESIGN ONLY. No run, no build, no bulk download (0 bytes of activity data fetched). Metadata-only
assessment of the Dryad deposit + the paper's published structure. Design-first; any build is gated on
independent review. **This document's own verdict is NO-GO-TO-BUILD — see §9.**

**Lens (owner pivot 2026-11-25):** MEASURED function, INDIVIDUAL-SPECIFIC (same-animal, not across-animal
pooling), ideally runnable on open data to replenish the idle GPU queue.
**Lineage / hard-won lessons this design is bound by:**
- **Flavell geometry-vs-function confound** (`experiments/EXP-INDIV-FUNC/DESIGN.md`; Flavell DANDI:000776 line
  found NO signal / underpowered): a unit's "predictability" came from shared population geometry, not
  individual function; Δ_pop = R²_own − R²_shared ≤ 0.
- **B1-FEAS individual-specificity signature** (`experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md`;
  `docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` L80): on **DANDI:001075 (C. elegans, stimulus-locked,
  identified neurons)**, intra-animal **r≈0.610** vs across-animal **r≈0.110** (across-animal reliability
  ceiling ≈0.18; idiosyncrasy ≈4.5× the reproducible signal). This is the within-vs-across prior the proposed
  experiment wants to reproduce — **borrowed from a different system and paradigm** (see §7, RISK-2).
- **SNSR-03 retirement** (`experiments/EXP-SNSR/EXP-SNSR-03_REVIEW.md`): a build is correctly RETIRED when
  **every live outcome routes to the same forward action** / the decisive estimand is unidentifiable or
  INCONCLUSIVE at the available N. NO-GO-to-build that saves a build→freeze→review→run cycle is a *valid*
  outcome, not a failure.

---

## 1. The scientific question (pivot-aligned)
> Within a single Hydra, does same-animal functional structure carry **INDIVIDUAL-SPECIFIC** information
> **BEYOND a shared, low-rank population code** — i.e. can a withheld neuron's activity be predicted from the
> rest of the SAME animal's population *better than* (i) a shared low-dimensional latent and (ii) a
> MISMATCHED-animal model applied to the same held-out neurons?

Dataset: **Lovas & Yuste 2021, Hydra whole-body Ca²⁺ imaging** (Dryad `doi:10.5061/dryad.k6djh9w6k`, CC0,
~98.8 GB; `Intact_Animals.zip` = 19.87 GB, sha-256 dd8da482…). Proposed model: a population→held-out-neuron
sequence model; decisive controls = the two pre-committed nulls below.

---

## 2. Real dataset structure (metadata-only; numbers as found)

Assessed from: the Dryad deposit descriptor + file API (lawful, metadata only); the foundational structure
paper **Dupre & Yuste 2017, "Non-overlapping Neural Networks in Hydra vulgaris"** (PMC5423359, open); and the
**Lovas & Yuste 2021** reported sample sizes (STAR Methods paywalled at Cell; numbers taken from open abstract
/ results text and cited as such). The per-animal zip central directory could **not** be read: both the Dryad
file-download API (`/api/v2/files/763050/download`, HTTP 401) and the public file-stream route
(`/downloads/file_stream/763050`, HTTP 403 anti-bot) are access-controlled. **No bypass attempted** (discipline);
the per-animal N below rests on the paper's reported numbers, not on a central-directory read.

| Quantity | Value (as found) | Source |
|---|---|---|
| Deposit total | 98.83 GB: **Aggregates 55.13 GB, Dissociated_Cells 23.70 GB, Intact_Animals 19.87 GB, Neurite_Outgrowth 0.14 GB** | Dryad file API (file ids 763047/763046/763050/763045) |
| Nature of deposit | **REASSEMBLY study** (dissociate → image reaggregation at 0/8/24/48/72 h). Intact animals are the **comparative reference group**, the smallest activity archive. | Dryad abstract; Lovas & Yuste 2021 |
| **N intact animals** | **≈ 5–6** (intact = reference cohort: "n = 5 experiments" for the intact-vs-72h RP comparison; "n = 6" for the synchronization graph analysis). **Small.** | Lovas & Yuste 2021 results (open text) |
| Neurons per animal | **a few hundred to a few thousand**, size-dependent (Hydra grows/shrinks with feeding); GCaMP6s labels **96 ± 3%** of neurons ("essentially all"). Order **hundreds** tracked per intact animal. | Dupre & Yuste 2017 |
| Recording length | **~30 min analysis window** @ **2.85 Hz** (≈5,000 frames; some bouts 7,200 frames ≈42 min). | Dryad note; Lovas & Yuste 2021 |
| Data products | spike rasters (time×neuron), weighted coactivity/adjacency ("normcospikeweights"), Louvain community labels, track coordinates + fluorescence, MATLAB code. | Dryad usage notes |
| **Effective dimensionality** | **≈ 3 (at most ~4).** ~**90%** of neurons belong to **exactly one** of three **non-overlapping** ensembles — **CB 36.8±1.9%, RP1 37.1±1.6%, RP2 16±2%** (+ STN/other ≈9.9%). Ensembles fire **near-simultaneously (within one frame, ≤30 ms)** → massively synchronized, rank-~3 discrete block code. | Dupre & Yuste 2017 |

**The one number that governs this design:** the population is **rank ≈ 3 by the dataset's own published
biology**, and each neuron's membership is **discrete and single** (one ensemble). That fact is the whole
ballgame (§7).

---

## 3. The proposed split + the two PRE-COMMITTED nulls (GO clauses)

Signal: per-neuron spike train (or z-scored ΔF/F) from the released rasters. Held out **by neuron AND by time**
(a disjoint held-out neuron set × a held-out late-time block); leakage-safe (the held-out neuron never enters
train; the shared latent is fit on TRAIN neurons/time only).

Predictor for a held-out neuron *k* in animal *A*: a sequence model reading animal *A*'s remaining population.
Primary quantity = held-out predictive skill **R²_own(k)** (or rank/AUC per MMCOMBO discipline).

**GO requires BOTH clauses to clear, pre-committed, animal-clustered:**
- **GO-(i) beat the LOW-RANK / SHARED-LATENT null.** Fit a shared low-dimensional latent (PCA-of-population /
  ensemble-mean / cross-animal shared code, rank *d* ≈ 3–8) on TRAIN and predict neuron *k* from it: **R²_pop(k)**.
  Require **Δ_pop = R²_own − R²_pop > 0** with the animal-clustered CI excluding 0. (This is the exact Flavell
  anti-confound: individual-specific function must beat shared geometry, not just chance.)
- **GO-(ii) beat the MISMATCHED-ANIMAL control.** The SAME fitted model applied with a foreign animal *B≠A*
  must do worse on *A*'s held-out neurons: **Δ_mm = R²_own − R²_foreign > 0**, animal-clustered CI excluding 0
  (the within-vs-across r≈0.61/0.11 signature, if it transfers).

Uncertainty: **cluster bootstrap with ANIMAL as the resampling unit** (never neuron/trial). MDE on both Δ must
be pre-registered reachable.

---

## 4. Pre-registered decision rule
- **GO (→ build → review → freeze → run):** GO-(i) AND GO-(ii) both pre-committed reachable at the real N with
  a pre-registered MDE, AND neither null is structurally guaranteed to win.
- **BOUNDED-NEGATIVE-DECISIVE:** the test can place a *tight* animal-clustered upper bound on Δ_pop and Δ_mm
  below a pre-set δ_equiv (equivalence) — i.e. decisively conclude "no individual-specific residual above the
  shared code," cleanly, at adequate power.
- **INCONCLUSIVE → RETIRE (no run):** if the live outcomes cannot be separated at the available N — i.e. the
  shared-latent null cannot be beaten *by construction*, and/or the mismatched-animal control is ill-defined or
  animal-underpowered — the build is RETIRED (SNSR-03 rule). **This is the branch this design lands in (§7–§9).**

---

## 5. Power / MDE estimate (the decisive-power gate)
- **Animal clusters = ≈5–6.** Cluster-robust / cluster-bootstrap inference with ~5 clusters has effective df ≈ 4
  and very wide CIs; this is the same power wall that sank the fly 3-per-batch prototype and that EXP-INDIV-FUNC
  was explicitly redesigned to escape. The mismatched-animal contrast Δ_mm (own vs ~4 foreign animals), clustered
  by animal, is **near-unpowered** — MDE on Δ_mm is large relative to any plausible effect.
- **Residual dimensionality for Δ_pop ≈ 0.** With ~90% of neurons in 3 synchronous ensembles, a rank-3 shared
  latent already captures essentially all *predictable* variance of a held-out neuron. The individual-specific
  residual the model must find to make Δ_pop > 0 is, by the dataset's structure, **near the noise floor** — the
  MDE needed to detect it is below what ~5 animals × hundreds-of-correlated-neurons (effective df governed by
  animals, not neurons) can resolve. Δ_pop ≤ 0 is the *expected* outcome (Flavell parity), not a detectable
  positive.

**Verdict of the power gate: the dual-null test is NOT decisively powered. GO is structurally near-precluded;
BOUNDED-NEGATIVE-DECISIVE is blocked by the ~5-cluster CI width and the ill-defined control; the overwhelming
live outcome is INCONCLUSIVE.** This is the SNSR-03 configuration.

---

## 6. The falsifier / honest prior
- **Honest prior: P(clean GO) ≈ low single-digit %.** The proposed experiment is *expected* to reproduce the
  Flavell result (Δ_pop ≤ 0) because Hydra is a near-perfect realization of the low-rank confound: discrete,
  single-membership, near-simultaneous ensembles. A held-out neuron is predictable almost entirely *because of
  ensemble redundancy*, i.e. shared geometry — exactly the quantity the shared-latent null removes.
- **Falsifier (if it were run):** NEGATIVE iff held-out R²_own does not exceed the shared-latent null (GO-(i)
  fails) — which the structure predicts. But the test cannot *decisively* return that negative either, because
  the mismatched-animal leg (GO-(ii)) is ill-defined and ~5-animal-underpowered (§7). So it lands INCONCLUSIVE,
  not BOUNDED-NEGATIVE-DECISIVE.

---

## 7. Why BOTH pre-committed GO clauses fail *structurally, before any run*

**RISK-1 (fatal) — the low-rank null is unbeatable by construction.** The population is rank ≈ 3 with discrete,
single-ensemble membership and ≤30 ms synchrony (Dupre & Yuste 2017: CB 36.8% / RP1 37.1% / RP2 16%,
non-overlapping). A shared low-dimensional latent predicts any held-out neuron as well as any individual-specific
model, so **Δ_pop = R²_own − R²_pop ≤ 0 is near-guaranteed by the dataset's own established biology.** Here the
geometry-vs-function confound is not a *risk to be controlled* (as it was a risk in Flavell) — it is a
**structural certainty**. GO-(i) cannot be cleared.

**RISK-2 (fatal) — the mismatched-animal control is ill-defined AND data-blocked.**
- *No cross-animal neuron identity.* Hydra neurons are unnamed, non-stereotyped in position, and vary in number
  per animal (growth/feeding). There is **no correspondence** by which "the SAME model, held-out neuron *k*" can
  be applied to a foreign animal. Any animal-agnostic model is defined only over the shared ensemble/low-rank
  structure — so own-vs-foreign **collapses onto the shared-latent axis**, re-entangling the very confound GO-(i)
  is meant to remove. Contrast C. elegans DANDI:001075, where the r=0.61/0.11 signature exists *precisely because*
  neurons are identified by name and the paradigm is stimulus-locked.
- *Borrowed, non-transferring prior.* The r≈0.610/0.110 within-vs-across signature is from a **stimulus-locked,
  identified-neuron, causal-perturbation** worm paradigm. Hydra here is **spontaneous, unnamed-neuron, whole-body
  synchronized.** The prior does not transfer; assuming it would is the manufacture-a-GO trap.
- *Data-blocked on N.* Even granting a definition, **N ≈ 5–6 intact animals** → ~4–5 animal clusters → the
  mismatched-animal contrast is animal-underpowered (§5). This is the "usable N of animals" gate the task names:
  **failed.**

**RISK-3 — the deposit is a reassembly study, not an individual-function deposit.** Intact animals are a small
reference cohort (19.87 GB, the smallest activity archive). The rich N is in aggregates/dissociated — which are
*not* intact individuals and carry their own (reassembly-stage) confounds. There is no large intact-animal cohort
to rescue the power.

**Convergence (SNSR-03 pattern):** every live outcome routes to the same action. GO is structurally precluded
(RISK-1/2). BOUNDED-NEGATIVE-DECISIVE is blocked (RISK-2 ill-defined control + ~5-cluster CI). INCONCLUSIVE is
the expected landing and reads "measured open data cannot identify an individual-specific residual above the
rank-3 shared code" — which is **already the Flavell conclusion** OBRI holds. No branch yields a new,
decision-relevant result. A build would spend a GPU pull + a build→freeze→review→run cycle to, at best, restate
Flavell and, at worst, manufacture a confounded weak-positive from ensemble redundancy.

---

## 8. Discipline / what was and was NOT done
- **Lawful, metadata-only.** Dryad descriptor + file API read (sizes, sha-256, structure). **0 bytes** of
  activity data fetched. The per-animal central-directory read was attempted via the API download (401) and the
  public file-stream (403 anti-bot) and **abandoned without bypass** when both were access-controlled; the Cell
  STAR Methods paywall (403) was respected. The per-animal N rests on the paper's **reported** numbers, cited.
- Synthetic/literature reasoning labelled as such. Finding/designing ≠ a result. No data committed (md only).

---

## 9. RECOMMENDATION

### **NO-GO-TO-BUILD.**

**One-line reason:** Hydra's activity is a rank-~3 discrete single-membership ensemble code, so the low-rank
null is **unbeatable by construction** (Flavell confound guaranteed, not risked), AND the mismatched-animal
control is **ill-defined (no cross-animal neuron identity, spontaneous paradigm) and data-blocked (N≈5–6
intact animals)** — so both pre-committed GO clauses fail before any run and every live outcome lands
INCONCLUSIVE (SNSR-03 pattern). Building would consume a GPU pull to, at best, restate the Flavell conclusion.

**This is NOT the next GPU pull.** Protecting the idle fleet from a confounded/underpowered run is the valuable
outcome here. The forward path for a *clean* same-animal individual-function/causal result remains the
owner-gated **Fish1.5 CLEM** (same-animal co-registered EM + calcium at single-cell resolution; Zenodo:19231045,
gate-blocked) — not Hydra.

*If the director overrides to build anyway (minimum conditions):* (a) exhibit, on the real released rasters, an
individual-specific residual that survives a rank-3 shared-latent null on at least one animal (TRAIN-side dry
estimate) **before** committing GPU; (b) replace the mismatched-animal control with an operational,
identity-free definition that does not collapse onto the shared code, and show it is powered at N≈5; (c) drop the
borrowed r=0.61/0.11 prior. Absent all three, the build does not earn its keep.

---
*Design/analysis only. No build, freeze, run, or commit of data performed. All dataset numbers are from the
Dryad metadata API and the cited open literature (Dupre & Yuste 2017 PMC5423359; Lovas & Yuste 2021 open
abstract/results); the paywalled STAR Methods were not accessed and access-controlled download routes were not
bypassed.*

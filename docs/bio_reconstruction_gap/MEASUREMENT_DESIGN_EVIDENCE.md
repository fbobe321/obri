# MEASUREMENT-DESIGN EVIDENCE — Orthogonal biological measurements that break the n×Pr degeneracy

**Flagship C · Biological Reconstruction Gap Analysis · ORI evidence-search · Date: 2026-11-19**
**Verification:** every paper checked by real HTTP against the OpenAlex works API (title/year/venue/citations
confirmed) and every dataset against its archive API (Zenodo records API; Allen S3 bounded range-read;
DANDI search API). Nothing is cited unless it returned a live, verifiable response on 2026-11-19. No bulk
downloads were performed (metadata + a single 16-byte range-read of the Allen SQLite). Machine-readable log:
`measurement_evidence.jsonl`.

## Why this search — the degeneracy to break
SYNPHYS01 → SYNSNN03 established, with synthetic ground truth and mismatched generative/inference models,
that:
- **Mean-only** response pins only the **product** n·Pr·Q — `n` and `Pr` are formally **non-identifiable**
  (SYNSNN03 RESULT 3: n=2,Pr=0.5 and n=10,Pr=0.1 give identical means).
- **Variance / MPFA** breaks the degeneracy **only in an ideal binomial regime**, and is **overconfident
  and wrong** under realistic departures — correlated/non-binomial release (ρ≥0.2), measurement noise
  (SNR≤5), and strong Pr heterogeneity (CV_p≥0.6) collapse CI coverage while the CI stays tight
  (SYNSNN03 RESULT 1–2). Crucially, these failures come from pulling **more statistics out of the same
  recording** — they do not add an independent physical constraint.

So the owner's question: **what is the smallest set of ORTHOGONAL measurements — probing INDEPENDENT physics,
not more statistics from one recording — that distinguishes mechanisms left degenerate under mean + variance?**
Below, each candidate is separated into **DEMONSTRATED** (experimentally shown) vs **PROPOSED/technique-only**,
and into **ACCESSIBLE DATASET** vs **technique only**.

---

## Verified evidence table

| # | Measurement (class) | Independent parameter it pins (orthogonal physics) | DEMONSTRATED or PROPOSED | Accessible dataset? (id / license) | Orthogonal to | Feasibility for OBRI |
|---|---|---|---|---|---|---|
| 1 | **Direct optical quantal analysis** — iGluSnFR / glutamate-sensor imaging of single synapses (Dürst 2022; Oertner 2002) | **Pr and release-site number DIRECTLY**, by optically counting glutamate-release events at a single active zone — observation of release itself, not the electrical variance model | **DEMONSTRATED** | **YES — Zenodo `10.5281/zenodo.6997651` (rec. 6997652), CC-BY-4.0** (Source Data incl. optical quantal histograms at 1 & 4 mM Ca²⁺; figure-level, not raw imaging) | mean+variance (MPFA); presynaptic patch | **High** (sensor deployable; open re-analysis substrate). Limit: hippocampal slice; processed figure data |
| 2 | **MPFA across [Ca²⁺]/Pr states** — tracing the Var–Mean **parabola** by varying release probability (Silver 2003; Clements & Silver 2000; Reid & Clements 1999; Scheuss & Neher 2001) | **Separates N from Pr**: the parabola **curvature** across *several true Pr states* fixes N, the slope fixes Q — the classic way the mean cannot | **DEMONSTRATED** | **PARTIAL** — no open archive of raw multi-Ca parabolas; the **Ca-sweep subset lives in Dürst 2022 Zenodo** (1 vs 4 mM, CC-BY-4.0); otherwise in-paper data only | mean-only; single-state variance | **High as a design principle** (vary Ca); limited reusable open data |
| 3 | **Multi-frequency STP / recovery trains** — depression–facilitation–recovery kinetics (Allen SynPhys / Campagnola 2022; Tsodyks & Markram 1997; Costa 2013; Barri 2016) | **Vesicle-pool dynamics + effective Pr** from depression/recovery **time constants** — a temporal constraint orthogonal to single-frequency amplitude variance | **DEMONSTRATED** + inference methods | **YES — Allen Synaptic Physiology (`aisynphys`)**, public S3 SQLite (multi-frequency trains + recovery), Allen Terms of Use (open, cite-required); **verified HTTP 206, `SQLite format 3`, 176 MB** | single-frequency mean+variance; optical quantal | **High** (large, immediately queryable). Limit: cortical slice, sampled pairs |
| 4 | **Pharmacological dissection** — use-dependent MK-801 NMDAR block for Pr (Hessler 1993; Rosenmund 1993) | **Pr directly**, from the *rate* of progressive open-channel block across stimuli (receptor-occupancy kinetics) — independent of amplitude variance | **DEMONSTRATED** | **NO — technique only** (DANDI search = 0 quantal/pharmacology deposits) | mean+variance; optical quantal; STP | **Moderate** — cheap/direct for Pr but needs fresh wet-lab; no open data |
| 5 | **Direct presynaptic electrophysiology** — patch / capacitance / caged-Ca at the calyx of Held (Borst & Sakmann 1996; Schneggenburger & Neher 2000; Schneggenburger, Meyer & Neher 1999) | **Release machinery DIRECTLY** — RRP size N, Ca-sensitivity, Pr — from presynaptic voltage-clamp + membrane-capacitance fusion tracking | **DEMONSTRATED** (gold-standard) | **NO — technique only** (DANDI "calyx of Held" = 0) | *all* postsynaptic-based estimators | **Low for scale** — giant-synapse-restricted; a validation **anchor**, not scalable to small circuits |

**Identifiability theory underpinning the whole table:** Gontier & Pfister 2020, *Identifiability of a Binomial
Synapse* (`10.3389/fncom.2020.558477`, verified) — formal confirmation that single-channel recordings leave
binomial-synapse parameters partly unidentifiable, which is exactly why orthogonal channels are required.
Review anchors: *Parsing Out the Variability … Using Optical Quantal Analysis* (`10.3389/fnsyn.2019.00022`),
*Model-Based Inference of Synaptic Transmission* (`10.3389/fnsyn.2019.00021`), both verified OA-gold.

All 25 DOIs above resolved on OpenAlex with matching title/venue/year (see `measurement_evidence.jsonl` for
per-paper citation counts and OA status). Two of my initial DOI guesses were wrong and were corrected by
OpenAlex title-search before inclusion (Oertner 2002 → `10.1038/nn867`; Reid & Clements 1999 →
`10.1111/j.1469-7793.1999.0121r.x`); one more (Costa 2013 → `10.3389/fncom.2013.00075`) likewise.

---

## Synthesis — the 3–5 most promising + accessible orthogonal measurements to ADD to mean+variance

Ranked by **(adds independent physics) × (demonstrated) × (open, immediately accessible) × (relevance to
the n×Pr degeneracy)**:

1. **Direct optical quantal analysis (iGluSnFR), with the Dürst 2022 open dataset — TOP.** This is the single
   measurement that attacks the degeneracy at its root: it **observes release events directly**, giving Pr
   and release-site number without any binomial-variance inference, so it is immune to the exact failure
   modes (correlated release, additive noise, Pr heterogeneity) that make MPFA overconfident in SYNSNN03.
   It is **DEMONSTRATED** and, uniquely among the five, has an **open CC-BY-4.0 dataset** (Zenodo
   `10.5281/zenodo.6997651`). **Caveat:** the Zenodo files are figure-level Source Data (quantal/Ca
   histograms in xlsx/pdf), not raw imaging — good for re-analysis of the quantal and Ca-dependence results,
   not for full reconstruction from raw movies.

2. **MPFA across [Ca²⁺] states (the Ca-sweep), not single-state variance.** The orthogonal gain here is **not**
   more statistics from one recording (SYNSNN03 shows that is fragile) — it is forcing the synapse through
   **several independent true Pr states** by varying external Ca, so the Var–Mean **parabola** is actually
   traced and N separates from Pr. **DEMONSTRATED** (Silver 2003; Reid & Clements 1999). Open reusable data
   is **partial**: the Ca-sweep subset exists in the Dürst 2022 Zenodo deposit (1 vs 4 mM), but raw
   multi-Ca electrical parabolas are in-paper only.

3. **Multi-frequency STP / recovery trains (Allen Synaptic Physiology) — most accessible at scale.** Depression
   and recovery **time constants** add a *temporal* constraint orthogonal to amplitude variance, pinning
   vesicle-pool dynamics and effective Pr. **DEMONSTRATED** with the largest **open, immediately queryable**
   dataset of the five (Allen `aisynphys` S3 SQLite, verified live), measured on identified cortical pairs.
   **Caveat:** STP is still an *electrical postsynaptic* channel, so it is only partially independent of the
   variance recording that shares the same noise sources — weaker orthogonality than optical/presynaptic.

4. **MK-801 use-dependent block for Pr — cheapest independent Pr readout, but no open data.** Receptor-occupancy
   kinetics give Pr by a completely different physical route. **DEMONSTRATED** (Hessler 1993; Rosenmund 1993)
   but **technique-only** — no reusable open dataset was found, so it is a *design recommendation* (run it),
   not a reanalysis route.

5. **Presynaptic patch/capacitance (calyx) — the ground-truth anchor, not a scalable measurement.** The only
   channel that reads the release machinery (N, RRP, Ca-sensitivity) **directly on the presynaptic side**, and
   therefore the ideal validator for all the postsynaptic estimators. **DEMONSTRATED** and gold-standard, but
   **technique-only** and **restricted to giant synapses** — not feasible in the small circuits OBRI targets.

### Does any ACCESSIBLE dataset pair multiple orthogonal measurements on the SAME synapses? (the ideal)
- **YES — Dürst 2022 (Zenodo `10.5281/zenodo.6997651`, CC-BY-4.0).** It pairs **(a) direct optical quantal
  analysis** (iGluSnFR → Pr per synapse) with **(b) a [Ca²⁺] sweep** (optical quantal histograms at 1 mM vs
  4 mM Ca²⁺) **on the same imaged Schaffer-collateral synapses** — i.e. measurement classes #1 and #2
  co-registered on one preparation. This is the closest open match to the owner's ideal.
- **Partially — Allen Synaptic Physiology.** It pairs **amplitude + CV (variance)** with **multi-frequency STP**
  on the same identified pairs — but both are *electrical postsynaptic* channels, so this is "two views from
  one recording," less orthogonal than optical+Ca.
- **No open dataset** pairs the two *most* independent channels — **direct optical quantal** and **presynaptic
  patch ground truth** — on the same synapses.

### Honest gaps / blockers
- **DANDI — the main open neuro archive — has essentially zero single-synapse quantal/presynaptic data.**
  Searches for "calyx of Held", "multiple probability fluctuation", "quantal analysis synaptic",
  "iGluSnFR glutamate release" all returned **0 dandisets**. Quantal data lives on Allen S3, Zenodo, or only
  in paper figures — it is not in the archive OBRI's other pipelines use.
- **Two of the five measurements are technique-only** (MK-801 pharmacology; presynaptic patch) — recommendable
  as experiments, but with **no reusable open dataset** to reanalyze.
- **The Dürst open data is figure-level**, not raw — it supports re-analysis of the published quantal/Ca
  results, not an independent reconstruction from raw imaging.
- **Scale/species mismatch persists.** Every accessible dataset here is mammalian **slice** (hippocampus,
  cortex); none is a whole small nervous system, and none pairs these synaptic measurements with circuit
  behaviour.
- **STP's orthogonality is partial** — it shares the postsynaptic electrical recording (and its noise) with
  the variance estimate, so it does not fully escape the shared-noise failure modes SYNSNN03 identified.

### Bottom line (research-only)
The degeneracy that mean+variance cannot break is best attacked by **a measurement that observes release
directly rather than inferring it from more statistics**. The ranked, verified recommendation is:
**(1) direct optical quantal imaging** + **(2) a Ca²⁺ sweep to trace the Pr parabola** — a pairing that
already exists on **one open CC-BY-4.0 dataset on the same synapses** (Dürst 2022) — with **(3) multi-frequency
STP** (Allen SynPhys, open at scale) as the orthogonal temporal constraint, and **(4) MK-801 Pr** and
**(5) presynaptic patch** as demonstrated-but-technique-only channels to add in fresh experiments / as the
ground-truth anchor. *No modelling or simulation performed here — verification only.*

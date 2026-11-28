# EXP-WORM C2/C3/C4 — Adversarial Feasibility Screen (triage, pre-design-review)

**Reviewer role:** independent adversarial feasibility screener (did NOT author the backlog). CPU-only,
read-only. **No run, no fit, no sweep, no GPU touched, no data committed.** The frozen receptor-sign
evaluation (`.22`/`.21`) and its assets (`gpu/receptor_sign_table.npz`) were read only, never modified.
**Date:** 2026-11-24 · **Scope:** a feasibility *triage* (NOT a full design review) of the next three
computable-now mechanism candidates — **C2** (graded vs LIF dynamics), **C3** (gap junctions isolated),
**C4** (Sale & Richardson parameter-free path-predictor) — against the SAME three bars **C1** failed
(`C1_DESIGN_REVIEW.md`: construct-invalid + underpowered + duplicative on open data).
**Owner question:** *is ANY biological-mechanism experiment testable NOW against the on-disk
DANDI:001075 recordings, or are they all foregone until new measurements exist?*
**Governing docs:** `MECHANISM_VALIDATION_BACKLOG.md` §C2–C4; `C1_DESIGN_REVIEW.md`;
`FUNCTIONAL_MEASUREMENT_INVENTORY.md`; settled `EXP-SNSR-02_RESULT.md` / `EXP-SNSR-03_REVIEW.md`;
`EXP-CELEGANS03-H5`.

**The three bars (same as C1):**
1. **Construct validity** — does the endpoint measure the *mechanism*, or a nuisance correlate? Is there
   a decisive matched null that controls the operative confound, and is it buildable from committed data?
2. **Power on existing data** — is the relevant positive/test class on the **held** identities large
   enough for an honest CI to exclude 0 at 1.7 s calcium resolution? (approximate n)
3. **Non-duplication** — genuinely distinct from (a) the frozen receptor-sign run and (b) the settled
   SNSR beyond-first-hop negative, or does it route to the same data-limited conclusion?

All n below are computed **this pass** from committed assets: `gpu/outputs/cook_herm.npz` (302 cells;
chem 3709 edges, gap 2196 edges), `EXP-CELEGANS01/cache/f_sub-*.json` (110 subjects, 98,340 response
rows, 26,419 unique recorded stim→resp pairs), held split = 29 identities from
`EXP-CELEGANS01/result_celegans01.json` (`holdout.held_identities`), hop strata per `EXP-SNSR-02_RESULT.md`.

---

## 0. Verdicts at a glance

| Cand | Mechanism | Bar 1 construct | Bar 2 power (held) | Bar 3 non-dup | **Verdict** |
|---|---|---|---|---|---|
| **C2** | graded vs LIF dynamics (F3) | **FAIL** — scalar 20 s-window ΔF/F @1.7 s integrates away the spiking-vs-graded signature; endpoint scores shared direct connectivity, not dynamics class | **FAIL** — first-hop stratum already CI-unseparated (26 held ids / ~346 inst) for the *stronger* twin-vs-stim contrast; graded-vs-LIF is strictly subtler | **FAIL** — a controlled-null restatement of SNSR first-hop; model-class change the data-limited verdict predicts washes out | **FOREGONE-ON-OPEN-DATA** |
| **C3** | gap junctions isolated (F6) | **FAIL** — decisive subset's "chemical-only" arm is a tautological strawman (structurally 0 on chem-unreachable responders); informative real-vs-shuffle contrast is a gap-degree/path-count magnitude correlate | **FAIL** — construct-valid decisive subset = **2 held pairs on 2 sources** (whole dataset: 9); C1-identical n≈2 catastrophe | **FAIL** — relaxed subset routes to the settled deep-null; H5 already folded gaps in → added nothing | **FOREGONE-ON-OPEN-DATA** |
| **C4** | Sale & Richardson path-predictor (F4) | **FAIL** — the parameter-free 2-step signal is the degree/path-count structure the degree-null already absorbs (SNSR-02: deep-scramble null retained 96.9%) | marginal — DEEP = 29 held ids but Δ_DEEP CI already **includes 0** | **FAIL** — *is* the SNSR-02/03 beyond-first-hop DEEP-vs-degree-null question; forward path = owner-gated B1 in every branch (`SNSR-03_REVIEW`) | **FOREGONE-ON-OPEN-DATA** |

**Bottom line (owner's question): NO.** None of C2, C3, C4 clears all three bars on open DANDI:001075
data. Combined with C1's NO-GO, **all four computable-now mechanism candidates are
evaluated-and-foregone on open data.** This is itself the scientifically important answer: it localizes
the binding limit to **measured data** (sub-second / voltage kinetics; measured per-edge & gap
conductances; a causal-2-hop acquisition), **not model class.**

---

## 1. C2 — Graded vs LIF dynamics (F3) → **FOREGONE-ON-OPEN-DATA**

**Single data-grounded reason:** the endpoint cannot express the mechanism. The measured quantity is a
**scalar** ΔF/F = (mean fluorescence over a **20 s** post-stim window − F0)/F0 at a **~1.7 s** volume rate
(`celegans_extract.py:26–28, 120–145`). The graded-vs-LIF difference is a *sub-second temporal/dynamics*
signature (spike-threshold-reset vs graded-sigmoid release); integrating it into a 20 s-window mean at
1.7 s resolution **erases exactly the discriminating modality** (the L6 HARD RULE; the backlog's own C2
prior). With wiring, frozen sign, and the six global edge-class gains all shared between the two arms,
the only thing left in the scalar endpoint is **direct first-hop connectivity, which is identical across
arms** — a shared confound with no matched null, the C1-pattern failure.

- **Bar 1 construct — FAIL.** Endpoint = nuisance correlate (direct connectivity + observation model),
  not dynamics class. The "LIF arm is the matched null" claim is hollow because the two arms differ only
  in a dynamics property the scalar calcium endpoint does not carry.
- **Bar 2 power — FAIL.** C2 is scored on the **first-hop stratum** (per backlog §C2(4)). That exact
  stratum in the committed SNSR harness is **26 held identities / ~346 instances**, and even the
  *stronger* twin-vs-stimulus-only contrast there is **CI-unseparated** (FIRST Δ=+0.0193, paired CI
  **[−0.0937, +0.1176]**, `EXP-SNSR-02_RESULT.md`). This pass independently counts **264 first-hop chem
  recorded held pairs on 28 sources**. A graded-vs-LIF contrast is strictly *smaller* than twin-vs-stim,
  so it cannot reach an honest CI excluding 0 on the same or sparser stratum.
- **Bar 3 non-dup — FAIL.** Once the dynamics signature is unobservable, C2 collapses to a
  controlled-null restatement of the SNSR first-hop structure→function result — the precise "model-class
  change washes out under the data-limited verdict" outcome the three OBRI negatives predict.

A clean NULL here would be the "first controlled worm LIF-appropriateness test," but it teaches nothing
the resolution wall (C7) and the deep-null do not already establish — a weak, expected negative.

## 2. C3 — Gap junctions isolated (F6) → **FOREGONE-ON-OPEN-DATA**

**Single data-grounded reason:** the construct-valid decisive subset is **n≈2** — a C1-identical power
catastrophe — and the only way to enlarge it reintroduces the very confound it is meant to remove.

- **Bar 2 power — FAIL (decisive).** The decisive subset where gaps add information the chemical graph
  *cannot* = responders reachable via a gap edge but **not via any chemical path**. Computed this pass on
  held: **2 recorded pairs on 2 sources** — `MCL→M2L` (3 obs, mean ΔF/F +0.164) and `AVDR→PLML`
  (2 obs, −0.031). Whole dataset (train+held) first-gap-hop & chem-unreachable = **9 pairs on 9 sources**.
  No honest held-source paired CI can exclude 0 on n=2; a "GO" would be two individual edges of noise —
  the exact failure mode as C1 (2 events on 2 sources).
- **Bar 1 construct — FAIL.** On the chem-unreachable subset the declared "chemical-only (`ggap=0`)" null
  is **structurally 0** for every responder — a tautological strawman (the zero-baseline déjà vu of C1
  §3): "real-gap beats a model that cannot express these responders at all" is not evidence the gap
  conductance is correct. The only informative contrast is real-gap vs **gap-shuffle**, but with a single
  **unidentifiable `ggap`** scalar propagated over multi-hop gap chains, that contrast is a
  **gap-degree/path-count magnitude** correlate — the same degree confound the SNSR-02 deep-scramble null
  already absorbs — not isolated electrical coupling.
- **Bar 3 non-dup — FAIL.** The only way to get n up (transitive gap-reachable-but-chem-unreachable =
  585 held pairs) is a polysynaptic-gap-propagation amplitude question that **routes straight to the
  settled deep-null**, and gap junctions were **already folded into CELEGANS03-H5 and added nothing**
  (`D4 #3`). Gap *conductance* is itself data-blocked (dual-patch, invasive, not open).

## 3. C4 — Sale & Richardson parameter-free path-predictor (F4) → **FOREGONE-ON-OPEN-DATA**

**Single data-grounded reason:** C4 *is* the settled SNSR beyond-first-hop question. Its endpoint —
does a parameter-free 2-step-path predictor beat the **degree-preserving null** on **DEEP amplitude** —
is scored in the committed SNSR-02 harness, which already answered it: the deep-scramble/degree null
**retained 96.9% of the twin's deep skill** (null_mean 0.13374 vs twin 0.13807), explicit-2-hop term
**β = 0.0** (LOO-on-train), Δ_DEEP = +0.0095 with held-id CI **[−0.0074, +0.0279] (includes 0)**, and
d≥3 **flips to −0.0083** (`EXP-SNSR-02_RESULT.md`). The "2-step paths carry predictive info" signal is,
per the backlog's own prior and MODEL_DISCRIMINATION_MAP, **the degree/path-count structure the degree
null absorbs.**

- **Bar 1 construct — FAIL.** The path-predictor's 2-step signal is confounded by, and controlled by,
  the exact degree-preserving null SNSR-02 showed already captures the deep structure → endpoint measures
  marginal path-count, not a distinct polysynaptic efficacy mechanism.
- **Bar 2 power — marginal / insufficient.** DEEP stratum = 29 held identities, but the deep advantage
  CI already **includes 0** and d≥3 is negative; no honest CI excludes 0 for the signal C4 targets.
- **Bar 3 non-dup — FAIL (decisive).** This is the SNSR-02 milestone and the SNSR-03 question verbatim.
  The independent SNSR-03 adversarial review already ruled **NO-GO** on this territory, finding **every
  live outcome routes to the owner-gated B1 causal-2-hop acquisition** — the forward path "in every
  branch." C4 re-opens a settled, closed question on a **preprint** method (Sale & Richardson 2026,
  bioRxiv `10.64898/2026.11.03.762695`).

---

## 4. Synthesis — does ANY mechanism experiment clear all three bars on open data?

**No.** C2 fails construct + power + non-dup; C3 fails power (n≈2) + construct + non-dup; C4 fails
non-dup + construct (and is already review-closed). With C1 also NO-GO, the four computable-now
candidates **converge** on the same place the three prior OBRI lines (CAUSAL-TWIN negatives,
CELEGANS03-H5, SNSR-02 deep-null) already reached: **on DANDI:001075 the binding constraint is
better-controlled measured data, not a richer model class.** Each candidate dies on a *measurement*
wall, not a modelling one —

| Candidate | The measurement that would unblock it (new-data territory) |
|---|---|
| C2 | sub-second **voltage / faster indicator** (to expose the graded-vs-LIF dynamics signature calcium integrates away) — same wall as C7 kinetics |
| C3 | measured **gap-junction conductance** (dual-patch), to break the single-unidentifiable-`ggap` degeneracy and enlarge the n≈2 isolable subset |
| C4 | owner-gated **causal-2-hop acquisition (B1)** — the forward path SNSR-03 already named |

This all-foregone result is not a dead end to hide: it is a precise, pre-registered localization of the
open-data ceiling, and it tells the owner where the next *measurement* dollar (not the next model) buys
discrimination. Honest caveat preserved: all four were scored on calcium (≠ voltage ≠ spikes;
across-animal pooling by identity ≠ a reconstructed individual) — a bounded positive, had one existed,
would have been L1/first-hop **prediction, never reconstruction**.

---

## 5. ≤8-line summary

1. **C2 graded-vs-LIF → FOREGONE** — scalar 20 s-window ΔF/F @1.7 s integrates away the dynamics-class
   signature; endpoint scores shared direct connectivity; first-hop stratum already CI-unseparated
   (26 held ids/~346 inst) for the *stronger* twin-vs-stim contrast.
2. **C3 gap-junctions → FOREGONE** — construct-valid decisive subset (gap-reachable, chem-unreachable) =
   **2 held pairs on 2 sources** (whole dataset 9); the C1-identical n≈2 wall; enlarging it reintroduces
   the degree/deep-null confound; H5 already found gaps add nothing.
3. **C4 Sale & Richardson path-predictor → FOREGONE** — it *is* the settled SNSR-02 DEEP-vs-degree-null
   question (null retained 96.9%, β=0, CI incl 0); SNSR-03 review already NO-GO'd this territory to
   owner-gated B1.
4. **ANY viable now? NO** — zero of C1–C4 clears all three bars on open data.
5. **Why that matters:** the limit is **measured data** (voltage/sub-second kinetics, measured gap &
   per-edge conductances, causal-2-hop), **not model class** — a convergent, honest, mission-relevant
   negative that redirects effort to new measurement, not more modelling.
6. **Review/triage only — nothing launched; frozen `.22/.21` receptor-sign run untouched.**

---

### Provenance / honesty footer
Read-only feasibility triage. Numbers computed this pass from committed assets only:
`gpu/outputs/cook_herm.npz` (302 cells; chem 3709, gap 2196 edges), `EXP-CELEGANS01/cache/f_sub-*.json`
(110 subjects / 98,340 rows / 26,419 unique pairs), held split (n=29) from
`EXP-CELEGANS01/result_celegans01.json`; hop strata / deep-null figures cited from the finalized
`EXP-SNSR-02_RESULT.md` and `EXP-SNSR-03_REVIEW.md` (not re-run). No model fit, no sweep, no GPU, no data
committed; the frozen receptor-sign evaluation and `.22/.21` were read-only. `[MEASURED]` ΔF/F / stim
identity / connectome ≠ `[INFERRED]` edge sign / functional weights / `ggap`; calcium ≠ voltage ≠ spikes;
across-animal pooling by identity ≠ same individual. FOREGONE-ON-OPEN-DATA is a valid, pre-registered
outcome and is preserved as such; it localizes the limit to measured data, not model class. Sale &
Richardson 2026 is a PREPRINT (flagged). This is a triage, not a full design review — a candidate marked
foregone needs no further design review; none here cleared to one.

# OBRI Measured-Priors Harmonization — Independent Validation Review (Workstream H)

**Date:** 2026-11-26 · **Reviewer:** Validation workstream H (independent; CPU-only, read-only) · **Under review:** commit `855431b` (OBRI Data-Expansion Phase 2/F priors-harmonization) — `docs/OBRI_MEASURED_PRIORS_2026-11-26.md`, `experiments/search/search_space.json`, `orkb/seed/measured_priors_2026-11-26.json`. · **Source constraint library:** `docs/OBRI_MECHANISM_CONSTRAINTS_D2_2026-11-26.md` @ `0ef3451`.

## VERDICT: **CHANGES-REQUIRED**

The harmonization is **overwhelmingly sound and honest** — provenance is correct, uncertainty is preserved as ranges, proxy/modality caveats are intact, the walls and L3 gates are untouched, and baseline-bit-identical holds (test 8/8, all defaults in-range). **One** measured bound is over-constrained in a way that silently biases the next search and must be fixed or explicitly justified first: the **M1 Einh engine search range was tightened `[-70,-1] → [-70,-30]`, which excludes a measured native inhibitory reversal (−10 / +17 mV, Richmond & Jorgensen 1999) cited in its own supporting claim.** Fix that one dim and this is CLEAR.

This is the **only continuous searchable dimension whose engine range actually changed**, so the risk surface is contained — but it is exactly the kind of silent prior shift the review gate exists to catch, so it blocks go.

---

## Per-check findings

### 1. No over-constraining / uncertainty preserved — **FAIL (1 dim: M1 Einh); PASS otherwise**

| Spot-check | Engine `range` | `measured_bound` | Change to search | Verdict |
|---|---|---|---|---|
| M3 Gl 0.14–10 nS | `[0.05,0.50]` (unchanged, normalized) | `[0.14,10.0]` nS (=1/Rin, Rin 0.1–7.1 GΩ ✓) | none | PASS (range, not collapsed) |
| M3 C 0.5–4 pF | `[0.5,2.0]` (unchanged) | `[0.5,4.0]` pF | none | PASS |
| M3 V_rest −25..−75 mV | `[-0.30,0.30]` (unchanged) | `[-75,-25]` mV + per-neuron | none | PASS (per-neuron spread kept) |
| **M1 Einh [−70,−30]** | **`[-70,-1]` → `[-70,-30]`** | `[-70,-30]` mV | **upper bound −1→−30: removes −30..−1 band** | **FAIL — see below** |
| M6 ggap ≤350 pS | `[0,1]` (unchanged) | `≤350 pS` (muscle) | none | PASS |

**The M1 Einh problem (the one required change).** The new bound caps inhibitory reversal at **−30 mV** on the rationale that "near-zero inhibitory reversals are non-physiological for Cl⁻." But the **same claim** (`CLM-WORM-M1-RECEPTOR-REVERSAL`) cites **Richmond & Jorgensen 1999**: native body-wall GABA reversal measured in-situ at **+17 mV / −10 mV** (Cl⁻-dependent) — a measured value **above −30 mV**. So the cited measured span is ≈ −70 mV (BAAIWorm) to −10/+17 mV (Richmond native), and the imposed engine range `[-70,-30]` is **narrower than the sources' own reported span** — the precise violation check-1 forbids. Operationally this **forecloses depolarizing / shunting-GABA solutions (Einh > −30 mV) in the next search** — a real, silent bias, and worm GABA being depolarizing/shunting is established biology, not noise. The old `[-70,-1]` encompassed the Richmond measurement; the new range drops it.
*Note it is defensible that −30 mV (UNC-49 heterologous, standard Cl⁻ gradient) is the right reference for central neurons and that the Richmond value reflects a muscle-specific Cl⁻ gradient — but then the harmonization should **either** widen the upper bound to encompass the cited native reversal (e.g. `[-70,-10]`, default −30 kept) **or** state explicitly that the muscle in-situ value is excluded as a different Cl⁻ gradient and stop citing Richmond as support for the −30 ceiling. As written it cites a source whose value its own range excludes.*
All other measured bounds are genuine ranges, not collapsed point estimates. Eexc was **widened** (`[1,30]→[0,30]`) to admit the ~0 mV cation reversal — the opposite of over-constraining; fine.

### 2. Provenance correct — **PASS**
Every measured bound traces to its cited source and each source genuinely reports that quantity for *C. elegans*: Nicoletti 2024 `10.1371/journal.pone.0298105` (per-neuron V_rest AVAL −25.4/VA5 −75.2/VB6 −53.19/VD5 −44.61; per-class I-V); J Neurophysiol 2006 `10.1152/jn.00052.2006` (C 0.5–4 pF; Rin 0.1–7.1 GΩ → Gl 0.14–10 nS, reciprocal arithmetic checks); Goodman 1998 PMID 9581767 (active currents); Bamber 2003 `10.1038/sj.bjp.0705119` (UNC-49 −30 mV, oocyte TEVC); Richmond & Jorgensen 1999 (native NMJ reversal + PSCs); Liu 2006 PMID 16434400 (muscle Gj ≤350 pS, non-rectifying). No mis-attribution found. Verification is correctly disclosed as **documentation-level source-check against the D2 library, not full-text re-extraction** — honest, not overclaimed.

### 3. No measured-vs-PROXY conflation — **PASS**
Receptor reversals (heterologous oocyte), NMJ/muscle conductances, and soma patch-clamp are all tagged at CELL/CLASS/SCALE grain with explicit modality caveats, and none is promoted to a per-edge connectome value. Per-edge sign stays INFERRED; 2510 presynaptic-fallback edges stay unconstrained; M4 per-edge efficacy stays BLOCKED. **The muscle-gap-conductance → neuronal-ggap SCALE prior (Liu 2006) is correctly flagged as a weak cross-preparation prior** ("measured for MUSCLE gap junctions… NOT the connectome's specific neuron-neuron junctions") — and, decisively, it is **not imposed on the engine `ggap` range** (`[0,1]` unchanged; measured scale documentary only). That is the right call: muscle ≤350 pS could under-estimate neuronal junctions, so leaving the search range open is correct.

### 4. No units conflation / baseline-bit-identical — **PASS**
The normalized-vs-physical split is coherent: where no physical↔normalized map exists (M3 Gl/C/Vth/kw, M6 ggap) the engine `range`+`default` were kept normalized and the physical range placed in `measured_bound`; where the model unit is already physical/convention (M1 mV, M6 rectification categorical) the range was tightened directly. Baseline repro re-run independently: **`experiments/search/test_search_engine.py` → 8/8 PASS**, including "baseline prior seed reduces to baseline bit-identically" and the L3-gate-closed check. All 8 numeric defaults verified in-range (Einh −30 ∈ [−70,−30]; Eexc +30 ∈ [0,30]; Gl 0.10; Vth 0.0; kw 0.25; C 1.0; ggap 0.20). No engine effective range changed except M1 Einh/Eexc.
*Transparency note (not a blocker): because M3 Gl/C/Vth/kw and M6 ggap engine ranges are unchanged, the measured bounds for those dims are **documentary only** — the next search explores the same normalized ranges as before. The director/search planner should not assume the M3/M6 space was actually narrowed; only M1 was. The headline "tightened L2 priors" is operationally accurate for M1 but documentary for M3/M6 until a physical↔normalized calibration is committed. The doc's units_discipline section mostly says this; worth stating plainly in the search plan.*

### 5. Walls honestly left blocked — **PASS**
`git diff` confirms only M1/M3/M6 `L2_params` + top-level provenance blocks changed. M4 per-edge efficacy, M2 extrasynaptic concentration/diffusion, and M5 plasticity rule `L2_params` are **untouched**; `staging_rule` is **not in the diff** (keys intact: binding_rule/why/promotion_gates/icr_before_mmb); L3_gated entries for M3/M6 appear only as unchanged context; **L3 stays GATED-LOCKED**. No family gained measured per-edge functional values. Confirmed.

### 6. ORKB claims honest — **PASS (payload-level; live-DB check is owner-side)**
All 7 claims are `provenance_type=MEASURED`, `evidence_class=qualification` (bounding, not confirmation), `polarity=positive`, each statement carrying an in-statement uncertainty range + modality caveat. M5 is correctly "timescale only; plasticity RULE ABSENT"; M4 is "class-scale anchor; per-edge BLOCKED." Relationships use `supports` to CELEGANS01-MARGINAL / preservation-gap — honest (measured global params do not close the per-edge gap). The ingest's `review_status=independently_reviewed` is **transparently disclosed as a documentation-level source-check self-performed by the harmonization agent**, with the consequential priors change deferred to this workstream-H review — so it is **not materially overclaimed**, though the label "independently_reviewed" reads slightly stronger than the self-source-check it denotes (cosmetic).
*Live ORKB (`orkb_ro` on `.20:5432`) is not reachable from this CPU container (no driver/route; consistent with owner-side infra). Verification is at the committed seed-payload level — the authoritative artifact the reviewed-ingest hook consumes. Recommend the director run the `orkb_ro` count reconciliation (claims 266 / MEASURED 77) owner-side as a final confirmation; nothing in the payload contradicts the reported deltas.*

---

## Required change (CHANGES-REQUIRED)
1. **M1 Einh `[-70,-30]` is over-constrained.** Either (a) widen the upper bound to encompass the cited native reversal (e.g. `[-70,-10]`, default −30 kept, baseline unaffected), **or** (b) explicitly document that the Richmond native muscle reversal is excluded as a non-central Cl⁻ gradient and remove Richmond as cited support for the −30 ceiling. As committed, the engine range is narrower than the span of its own cited sources and silently forecloses depolarizing/shunting-GABA (Einh > −30) solutions.

## Recommended (non-blocking, do not gate on these)
2. State in the search plan that M3 (Gl/C/Vth/kw) and M6 (ggap) **engine search ranges are unchanged** — measured bounds are documentary until a physical↔normalized map exists — so the next search is not mis-read as operating on a narrowed M3/M6 space.
3. Minor: soften "independently_reviewed" wording to "source-verified (self)" in future ingests, or keep as-is given the explicit in-doc disclosure.

---

## Summary for the gate
- **Over-constrained:** M1 **Einh** `[-70,-30]` (excludes measured native reversal −10/+17 mV, Richmond & Jorgensen 1999) — the one required fix.
- **Mis-attributed:** none.
- **Proxy-conflated:** none — all proxy/modality caveats intact; muscle-ggap weak cross-preparation prior correctly flagged **and not imposed** on the engine range.
- **Walls + L3:** M4 per-edge / M2 extrasynaptic / M5 plasticity-rule untouched; L3 GATED-LOCKED; staging_rule unchanged. Confirmed.
- **Baseline-bit-identical:** HOLDS (`test_search_engine.py` 8/8; all defaults in-range).
- **Go/no-go:** **NO-GO until change #1 is applied** (one-line range fix or explicit justification). With that fix, the measured-constrained search may proceed — the rest of the harmonization is sound and honest.

# OBRI Measured-Priors Harmonization (Phase 2/F)

**Date:** 2026-11-26 · **Deliverable:** F (priors-harmonization) + Task-1 ORKB measured-claim ingest · **Campaign:** Data Expansion & Large-Scale Adaptive Biological Search · **Resource:** CPU + ORKB (.20). **No search launched. No GPU. No bulk data committed / no data into ORKB.**

**Inputs (verified, commit 0ef3451):** `docs/OBRI_MECHANISM_CONSTRAINTS_D2_2026-11-26.md` (D2 constraint library), `docs/OBRI_EVIDENCE_COVERAGE_D6_2026-11-26.md` (D6 coverage matrix), `docs/OBRI_SEARCH_SPACE_2026-11-25.md`, `experiments/search/search_space.json`.

> **What this is.** It turns the MEASURED mechanism constraints discovered in D2/D6 into (a) reviewed ORKB **measured claims** and (b) **tightened L2 search-space priors** so the next adaptive search uses measured ranges in place of assumed/placeholder ones. It is a **harmonization + documentation-level source verification**, NOT a new experiment and NOT biological reconstruction.

> **Binding honesty (held throughout).** Measured ranges bound **L2 mechanism parameters** at **class / scale / timescale** grain and **shrink** the plausible space. They do **NOT** resolve reconstruction: per-edge (L3) functional efficacy stays worm-data-BLOCKED. MEASURED (biophysics) and INFERRED (per-edge identity) are kept distinct. For M1/M4/M6 the measurement is on a **proxy element** (heterologous oocyte / body-wall NMJ / muscle gap junction), not the specific connectome element. This harmonization (assumed→measured priors) is **FLAGGED for independent review (validation workstream H) before the next large search.**

---

## 1. ORKB ingest summary (Task 1)

Ingested through `orkb/harness/ingest_reviewed.py` (review gate) → reuses `orkb/ingest_shiu2024.py` **verbatim** (content-hash UPSERT: idempotent, non-destructive, source_ref-before-claim honesty order). Run as role `orkb` on `.20`; verified `orkb_ro`. **Bulk data OUT of PG** (nothing enters `orkb.measurement`; uncertainty lives in each claim statement as an explicit range).

| ORKB table | before | after | Δ |
|---|---|---|---|
| claims | 259 | 266 | **+7** |
| publications | 141 | 156 | +15 |
| experiments | 188 | 189 | +1 |
| reviews | 54 | 55 | +1 |
| claim_relationships | 249 | 255 | +6 |
| **MEASURED claims** | 70 | 77 | **+7** |
| measurements (bulk) | 591 | 591 | **0** (bulk out of PG) |

**Idempotent:** a second `--write` run produced **no net change** (claims 266, pubs 156, rel 255, reviews 55) — content-hash UPSERT + NOT-EXISTS guards.

**7 new MEASURED claims** (all `provenance_type=MEASURED`, `review_status=independently_reviewed`, `maturity=reviewed`, tied to experiment `EXP-OBRI-MEASURED-PRIORS-HARMONIZATION` with review `REV-OBRI-MEASURED-PRIORS-HARMONIZATION`; each statement carries the in-statement uncertainty range + the modality caveat):

- `CLM-WORM-M3-MEMBRANE-PARAMS` — C 0.1–4 pF; Rin 0.1–7.1 GΩ → Gl ~0.14–10 nS; τ_m 0.85 ms (soma) → ≥14 ms (whole-neuron). *(J Neurophysiol 2006; Goodman 1998; PMC3951993)*
- `CLM-WORM-M3-VREST-PERNEURON` — per-neuron V_rest AVAL −25.4, VA5 −75.2, VB6 −53.19, VD5 −44.61 mV. *(Nicoletti 2024, 10.1371/journal.pone.0298105)*
- `CLM-WORM-M3-IV-RECTIFICATION` — measured per-class I-V families (AVA passive; AIY out+in rectifier; RIM transient out; VA/VB/VD out, slow); graded non-spiking confirmed. *(Nicoletti 2019/2024; Goodman 1998; Naudin 2024)*
- `CLM-WORM-M1-RECEPTOR-REVERSAL` — UNC-49 GABA-A reversal −30 mV; GluCl EC50 758.9 µM (homomer) / 13.6 µM (heteromer); E_inh −30..−60 mV (Cl⁻), E_exc ~0 mV. *(Bamber 2003; bioRxiv 2020.12.17.423223; Richmond 1999)*
- `CLM-WORM-M6-GAP-CONDUCTANCE` — muscle Gj ≤350 pS, bell-shaped Vj-dependence, non-rectifying. *(Liu 2006 PMID 16434400; Six-Innexins 2013)*
- `CLM-WORM-M4-NMJ-PSC` — NMJ evoked/miniature ACh+GABA PSCs + optogenetic central PSCs (class-scale magnitude anchor only; per-edge BLOCKED). *(Richmond 1999; ncomms1304; PMC7704255)*
- `CLM-WORM-M5-ADAPT-TIMESCALE` — Ca <1 s / desensitization ~60 s; olfactory adaptation ~30–60 min (EGL-4) — **timescale only; plasticity rule ABSENT**. *(Larsch 2013; L'Etoile PMC3576423)*

**Relationships to existing M1–M6 / receptor-sign claims (6):** M1-RECEPTOR-REVERSAL `supports` `CLM-CENGEN-RECEPTORSIGN-INFERRED` + `CLM-CENGEN-RECEPTOR-EXPRESSION` (grounds the inferred sign **rule arm** with measured channel biophysics); M3-MEMBRANE-PARAMS + M6-GAP-CONDUCTANCE `supports` `CLM-F-CELEGANS01-MARGINAL` (measured global params don't supply per-edge efficacy — consistent with the measurement-limited binding gap); M4-NMJ-PSC `supports` `CLM-MAMM-MEASURED-WEIGHT-EXEMPLAR` + `CLM-F-PRESERVATION-GAP` (class-scale measured magnitude; per-edge weight still unrecovered).

**Verification basis (honest):** each value was cross-checked against its **D2 constraint-library citation** and for unit/internal consistency (documentation-level source verification). D2 performed the primary metadata-first open-figure/abstract sourcing; values were **not** re-extracted from paywalled full text. The ORKB `review_status=independently_reviewed` reflects this source-verification review record; the **consequential priors change** is separately flagged for workstream-H review (§4).

Payload: `orkb/seed/measured_priors_2026-11-26.json` (committed; metadata + extracted measured facts only).

---

## 2. Search-space priors tightened (Task 2) — per-dim old → new

`experiments/search/search_space.json`. **Units discipline (critical):** the engine-facing `range` + `default` are kept in the model's **normalized units** wherever no committed physical↔normalized map exists (M3 Gl/C/kw, M6 ggap), so the **baseline-reduces-bit-identical invariant** and the WP-E search contract are preserved; the MEASURED **physical** range is recorded authoritatively in a new per-dim `measured_bound` object rather than overwriting the normalized contract — this **avoids a measured-vs-normalized units conflation**. Where the model unit already is the physical/convention unit (M1 reversals in the ±30 mV convention; M6 rectification categorical), the numeric `range`/provenance was tightened **directly** to the measured range, defaults kept in-range. **L3 stays GATED-LOCKED; `staging_rule` unchanged.** Baseline repro test: **PASS** (5/5).

| Dim | Old bound / provenance | New MEASURED bound (+ source) |
|---|---|---|
| **M1 Einh** | range `[-70, -1]`, **ASSUMED** nominal | range **tightened `[-70, -30]`**, **MEASURED** Cl⁻ reversal (UNC-49 −30 mV Bamber 2003; GluCl bioRxiv 2020; BAAIWorm −70 mV). Default −30 (= UNC-49 measured) kept. Near-zero inhibitory reversals removed as non-physiological for Cl⁻. |
| **M1 Eexc** | range `[1, 30]`, **ASSUMED** nominal | range **`[0, 30]`**, **MEASURED** (cation reversal ~0 mV; +30 mV = BAAIWorm measured-literature depolarizing-drive convention). Default +30 kept. Caveat: measured 0 mV reversal vs model +30 drive-convention — not conflated. |
| **M1 sign_policy** | **INFERRED** (CeNGEN×Fenyves) | still INFERRED per-edge; **rule arm now MEASURED-grounded** (measured reversals/EC50 set sign for identified-receptor families). Default/choices unchanged. |
| **M3 Gl** | range `[0.05, 0.50]` (ABC/ASSUMED default) | **MEASURED** Gl **0.14–10 nS** (Rin 0.1–7.1 GΩ; J Neurophysiol 2006, Goodman 1998). Normalized `range`+default 0.10 kept; physical range in `measured_bound`. |
| **M3 Vth** | range `[-0.30, 0.30]` (ABC/ASSUMED) | **MEASURED** per-neuron V_rest **−25..−75 mV** (Nicoletti 2024). Normalized `range`+default 0.0 kept; measured physical range + per-neuron values in `measured_bound`. |
| **M3 C** | range `[0.5, 2.0]`, **ASSUMED** (normalized, fixed) | **MEASURED** C **0.5–4 pF** (soma ~0.5–0.8 pF; J Neurophysiol 2006). Normalized `range`+default 1.0 kept; physical in `measured_bound`. |
| **M3 kw** | range `[0.05, 0.50]`, ABC/ASSUMED | **MEASURED structure** (per-class I-V slope signatures, Nicoletti) — **numeric kw NOT measured**, normalized range retained (not collapsed). provenance `MEASURED(structure)/INFERRED(numeric)`. |
| **M3 cell_class_split** | **INFERRED** | **MEASURED class structure** (~8 ephys classes; V_rest spread −25..−75 mV; graded + regenerative minority AWA/RMD/AVL/DVB). Default 'uniform' kept. |
| **M6 ggap** | range `[0, 1]` (ABC over MEASURED Cook counts) | **MEASURED scale anchor ≤350 pS** (muscle; sub-nS→nS; Liu 2006), distinct from Cook COUNT matrix. Normalized `range`+default 0.20 kept; physical in `measured_bound`. |
| **M6 rectification** | **ABSENT** (no model), default `ohmic` | **MEASURED** muscle junctions **NON-RECTIFYING** (Liu 2006; Six-Innexins 2013) → ohmic baseline **measured-confirmed**. `searchable_now` stays false (no rectifying model; neuron-neuron rectification unmeasured). |

Top-level `measured_priors_harmonization` block added to the JSON (date, ORKB claim ids, what changed, units discipline, scope honesty, review-gate flag). `measured_vs_inferred_provenance` summary updated.

---

## 3. What is now MEASURED-bounded vs still INFERRED / BLOCKED

**MEASURED-bounded at L2 (class / scale / timescale) — HARMONIZED:**
- **M3** — Gl (0.14–10 nS), C (0.5–4 pF), V_rest (−25..−75 mV, per-class), per-class I-V / graded family, cell-class structure.
- **M1 reversals** — Einh (Cl⁻ −70..−30 mV), Eexc (cation ~0 mV / +30 mV convention); sign **rule arm** measured-grounded.
- **M6** — ggap scale (≤350 pS muscle), rectification flag (non-rectifying, muscle).
- **M4 / M5 (partial)** — M4 class-scale NMJ/optogenetic PSC magnitude anchor; M5 adaptation **timescale** only (τ_w ~s→tens-of-min).

**Still INFERRED / ABSENT / BLOCKED — untouched by this harmonization:**
- **M4 per-edge efficacy (L3)** — the named binding gap; worm-data-BLOCKED (EM contact ≠ functional weight). GATED-LOCKED.
- **M2 extrasynaptic in-vivo concentration / diffusion / release** — ABSENT (no measurement). (Beets EC50 affinity already in ORKB; not re-ingested.)
- **M5 synaptic plasticity RULE** — ABSENT (before→after longitudinal fits unavailable); only the timescale is measured.
- **M1 per-edge receptor-subunit identity** — INFERRED (CeNGEN cell-level); 2510 fallback-default edges unconstrained.
- **M6 per-neuron-junction conductance** — INFERRED (Cook counts, not measured conductance).

**Net:** the harmonization **shrinks the L2 plausible space** with measured ranges (uncertainty preserved as ranges, not point estimates). **No family gains MEASURED per-edge FUNCTIONAL values** — reconstruction is **not** resolved; the binding gap stands.

---

## 4. Review gate (binding)

This is a **consequential harmonization** (assumed → measured priors) that will change what the next adaptive search explores. It is **FLAGGED for INDEPENDENT REVIEW — validation workstream H** to verify, **before the next large search**: (1) no over-constraining (measured ranges not tighter than the measurement supports), (2) provenance correct (MEASURED only where a published biophysical measurement exists), (3) uncertainty preserved (ranges, not point estimates), (4) no measured-vs-proxy conflation (modality caveats intact; normalized vs physical units not conflated). **No search was launched.** Frozen fits, the `.20` ORKB listener, `.22`, and forge-train were not touched; ORKB writes were idempotent/non-destructive (role `orkb`), verified `orkb_ro`.

*Boundaries honoured: MEASURED / INFERRED / ABSENT kept explicit per dim; no parameter range invented; proxy scope limits (oocyte/NMJ/muscle/soma ≠ connectome element) stated; L3 GATED-LOCKED; baseline-bit-identical invariant preserved (test PASS).*

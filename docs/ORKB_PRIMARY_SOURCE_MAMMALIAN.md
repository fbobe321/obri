# ORKB Primary Source — MAMMALIAN measured-weight / functional-connectomics exemplars (Wave 8, FINAL)

**Target #8 — the FINAL entry in the owner's primary-source sequence**
`Shiu → Randi → Creamer → neuropeptide → CeNGEN → OpenWorm → Izquierdo → **MAMMALIAN**`.
Sources #1–#7 are committed; #7 (Izquierdo-Beer) was committed `3d533ae` with an explicit GO to mammalian.
This wave **completes the owner's 8-source primary-source corpus.**

Produced by the reusable primary-source pipeline (`orkb/ingest_mammalian.py` → `orkb/ingest_shiu2024.py`,
reused **VERBATIM** across all eight waves: content-hash UPSERT, idempotent, non-destructive). Metadata +
extracted facts **ONLY** (no bulk data, no paper text; the measured datasets — Allen SynPhys `aisynphys`,
MICrONS CAVE/BossDB, Marks & Goard Dryad — are indexed as **METADATA ONLY**, 0 bytes bulk-ingested).

## The INVERTED guardrail (the point of this wave)
Unlike the pure worm **MODEL** layers (OpenWorm Wave 6, Izquierdo Wave 7 — which are `MODEL-PREDICTED` /
`LITERATURE-INTERPRETED` and **never** `MEASURED`), mammalian sources include genuinely **MEASURED** data.
The honesty discipline is the **OPPOSITE** guardrail: tag **MEASURED** where the paper reports measured
biology, **INFERRED / LITERATURE-INTERPRETED** where it does not, and keep the two cleanly separated — **no
under-tagging measured data as inferred, and no over-tagging model/inferred results as measured.** A **nonzero
MEASURED count is EXPECTED and correct here.**

## Binding context — mammalian single-neuron leg is CLOSED
`docs/OBRI_DIRECTOR_DECISION_2026-11-25_MAMM_LEG_CLOSED.md` (owner-authorized). This ingestion does **NOT**
reopen mammalian experiments and launches **NO** experiment. It ingests the mammalian primary sources as
**REFERENCE / measured-weight EXEMPLARS** that ground OBRI's forward direction (the strategic pivot names
same-animal **MEASURED** functional weights as the leading direction; the SCOPED worm convergent-negative points
to measured functional weights as the missing/untested quantity). No OBRI review row is asserted, so the DB
honesty invariants (`claim_requires_source`; reviewed-requires-review) hold trivially.

## Sources ingested + lawful access route (4; favor fully-OA)

| # | Source | DOI | PMCID | Access route | Role |
|---|--------|-----|-------|--------------|------|
| 1 | **Seeman, Campagnola et al. 2018**, *Sparse recurrent excitatory connectivity in the microcircuit of the adult mouse and human cortex*, eLife | `10.7554/eLife.37349` | PMC6158007 | **OA CC-BY** — full text via sanctioned **NCBI E-utilities efetch** (db=pmc) | MEASURED multipatch connection probability + EPSP amplitude (strength) + kinetics |
| 2 | **Campagnola, Seeman et al. 2022**, *Local connectivity and synaptic dynamics in mouse and human neocortex*, Science | `10.1126/science.abj5861` | PMC9970277 | **NOT in PMC OA subset** (`isOpenAccess=N`) → **ABSTRACT-ONLY** from the lawfully-public Europe PMC abstract; full text **not fetched, not bypassed** | The canonical Allen SynPhys MEASURED functional-weight resource (mouse + human) |
| 3 | **The MICrONS Consortium 2025**, *Functional connectomics spanning multiple areas of mouse visual cortex*, Nature | `10.1038/s41586-025-08790-w` | PMC11981939 | **OA CC-BY** — full text via **NCBI efetch** | MEASURED calcium function (~75k neurons) **co-registered** with MEASURED EM structure (>200k cells, ~0.5B synapses) — the mammalian same-tissue analog |
| 4 | **Marks & Goard 2021**, *Stimulus-dependent representational drift in primary visual cortex*, Nat Commun | `10.1038/s41467-021-25436-3` | PMC8397766 | **OA CC-BY** — full text via **NCBI efetch**; data Dryad `10.25349/D9M606` (CC0) | MEASURED chronic LONGITUDINAL functional variability (gratings stable, naturalistic movies drift) |

**3 of 4 fully OA** (read in full text); **1 abstract-only** (Campagnola Science, non-OA) — flagged in-record
exactly as the Izquierdo agent flagged its one non-OA paper. **No paywall / anti-bot control bypassed on any
paper.** Measured datasets indexed as METADATA only.

## MEASURED-vs-INFERRED provenance breakdown (live, verified via `orkb_ro`)
**9 claims total — MEASURED 4 · INFERRED 1 · LITERATURE-INTERPRETED 4** (cleanly separated):

- **MEASURED (4):**
  - `CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS` — Allen SynPhys measured connection probability + PSP amplitude
    (strength) + short-term plasticity dynamics, mouse **and** human (→ mechanism **F4**). *[abstract-only source; measured biology reported in the abstract]*
  - `CLM-SEEMAN-MEASURED-CONNECTIVITY` — measured multipatch recurrent excitatory connectivity + EPSP amplitude, adult mouse/human V1 (→ **F4**).
  - `CLM-MICRONS-MEASURED-STRUCT-FUNC` — measured calcium function co-registered with measured EM structure in one awake mouse.
  - `CLM-MARKS-GOARD-MEASURED-DRIFT` — measured chronic longitudinal drift (gratings stable, movies drift) (→ **F5**).
- **INFERRED (1):**
  - `CLM-MICRONS-WEIGHT-INFERRED` — the MICrONS per-connection functional **weight** is **EM-predicted/inferred**, not measured (EM contacts ≠ measured weight).
- **LITERATURE-INTERPRETED (4):**
  - `CLM-SYNPHYS-CONSUMES-MEASURES-ASSUMES-NETWORK` — measured slice weights → in-vivo **network-function** bridge is a separate inferred layer.
  - `CLM-MARKS-GOARD-STATIC-WEIGHT-ASSUMPTION` — the static/time-invariant-weight **modeling assumption**, read against measured drift (→ **F5**).
  - `CLM-MAMM-MEASURED-WEIGHT-EXEMPLAR` — the synthesis: these sources are MEASURED-functional-property exemplars.
  - `CLM-MAMM-CROSS-SPECIES-SCOPING` — the cross-species guardrail (below).

## Measured-vs-inferred dependency trace (consumes/measures vs assumes), per source
- **Allen SynPhys (Seeman 2018 / Campagnola 2022):** **MEASURES** pairwise connection probability + PSP amplitude
  (strength) + STP in ex-vivo slices (MEASURED). **INFERS** (separate layer): any step from measured slice-level
  pairwise weights to in-vivo **network-level** function — the measured dataset does not itself certify it.
  (`CLM-SYNPHYS-CONSUMES-MEASURES-ASSUMES-NETWORK` → depends_on the measured parents.)
- **MICrONS (2025):** **MEASURES** structure (EM) **and** function (calcium) in the **same tissue** (MEASURED).
  **INFERS:** the per-connection functional **weight** (EM-predicted proxy) — the exact quantity OBRI names as the
  binding gap stays INFERRED even in a same-tissue structure+function dataset.
  (`CLM-MICRONS-WEIGHT-INFERRED` [INFERRED] → depends_on `CLM-MICRONS-MEASURED-STRUCT-FUNC` [MEASURED].)
- **Marks & Goard (2021):** **MEASURES** chronic longitudinal functional variability (MEASURED). **INFERS:** that
  the static-weight modeling assumption is contradicted — an interpretation of the measured drift, not a new
  measurement. (`CLM-MARKS-GOARD-STATIC-WEIGHT-ASSUMPTION` → depends_on the measured parent.)

## Grounding OBRI's forward path — convergence / B1 links (resolve live)
`CLM-MAMM-MEASURED-WEIGHT-EXEMPLAR` **supports**:
- mechanism **F4** (functional synaptic strengths — efficacy ≠ count; STP/STD; release prob) — the exemplar class;
- `CLM-B1-FEASIBILITY` — the B1 initiative (acquire **measured** functional synaptic strengths, incorporate, test
  held-out prediction); these mammalian weights exemplify that measured-weight frontier;
- `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED` — **"measured-weight exemplar" semantics**: the mammalian measured weights
  are the **kind** of measured functional property the SCOPED worm negative identifies as **UNTESTED/missing**;
- `CLM-WORM-RECEPTORSIGN-NOGO` — complementary: the worm NO-GO bounds **inferred** properties; mammalian supplies
  the **measured** exemplar the worm program still lacks.

## Cross-species scoping (load-bearing guardrail — NO over-claim)
`CLM-MAMM-CROSS-SPECIES-SCOPING` is linked to the worm negative by **`depends_on`** (a bound/scoping edge),
**deliberately NOT `supports`** — so nothing reads as "mammalian resolves the worm gap." The scoping is explicit:
different **species** (mouse/human cortex vs *C. elegans*), different **circuit** (neocortical microcircuit / mouse
visual cortex vs the whole worm nervous system), measured **in cortex/visual cortex, not the worm**; and the worm
convergent-negative is scoped to *C. elegans* **across-animal INFERRED** structure — **whether MEASURED functional
weights would succeed IN THE WORM remains UNTESTED.** Mammalian measured weights **EXEMPLIFY** the measured-weight
class; they do **NOT** resolve the worm gap.

## Counts before → after (live ORKB on `.20`, port 5440)
| table | before | after | Δ |
|-------|-------:|------:|--:|
| publication | 138 | 141 | **+3** (Seeman, Campagnola, Marks & Goard new; **MICrONS pub pre-existed** from prior `EXP-ANAT00` MICrONS-access work — **enriched in place, not duplicated**) |
| claim | 248 | 257 | +9 |
| dataset | 41 | 44 | +3 |
| claim_relationship | 188 | 219 | +31 |
| source_ref | 1502 | 1524 | +22 |

## Idempotency + non-destructiveness
- **Ran ingest TWICE** — run 2 produced **identical** counts (pub 141, claim 257, dataset 44, rel 219, sref 1524):
  **2nd run adds 0 rows.** Relationships + source_refs are NOT-EXISTS-guarded; all upserts are content-hash gated.
- **Non-destructive:** the pre-existing MICrONS publication node was ENRICHED, not overwritten/deleted; no frozen
  receptor-sign fits, `.22` controller, `.20` forge-train, or DB listener touched. No experiment/review asserted.

## Acceptance + live `orkb_ro` confirmation
`orkb/acceptance_mammalian.py` — **7 tests, ALL PASS (exit 0)** on `.20`:
(a) 4 pubs present; (b) **MEASURED nonzero (4) AND provenance correctly mixed AND no over-tag** (MICrONS weight is
INFERRED, scoping is not MEASURED, all 4 measured sources carry a MEASURED claim); (c) measured-vs-inferred
dependency trace recorded; (d) cross-species scoping present with **no over-claim** that mammalian resolves the
worm; (e) convergence/B1 links resolve (F4/F5 + worm-negative + B1-feasibility + receptor-sign NO-GO + EXP-WORM);
(f) OA full-text section anchors + abstract-only paper flagged; (g) idempotency witness (every seed relationship =
exactly one row).

Verified via **`orkb_ro`** (read-only): provenance breakdown MEASURED 4 / INFERRED 1 / LITERATURE-INTERPRETED 4;
the convergence/B1 and cross-species-scoping edges resolve; and **`orkb_ro` cannot write** (`permission denied for
table author` on an attempted INSERT).

## Reproduce (on `.20`, with the ORKB venv)
```bash
# code synced to /tmp/orkb_ingest (reused prior-agent staging dir)
ORKB_PRIMARY_SRC=seed/mammalian_primary_source.json ${ORKB_DATA_DIR}/pgenv/bin/python ingest_mammalian.py   # idempotent
ORKB_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro" ${ORKB_DATA_DIR}/pgenv/bin/python acceptance_mammalian.py
```

**This completes the owner's 8-source primary-source corpus.**

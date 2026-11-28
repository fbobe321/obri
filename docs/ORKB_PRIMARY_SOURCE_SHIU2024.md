# ORKB Primary-Source Ingestion — Shiu et al. 2024 (pipeline proof, P0 #1 paper)

**Status:** DONE — reusable primary-source ingestion pipeline established and proven on the #1 P0 paper.
**Date:** 2026-11-25 · **Resource:** CPU/web only; DB writes to the live ORKB on `.20` (localhost PostgreSQL
`:5432`, user-local). All writes UPSERT-by-canonical-id + content-hash deduped (concurrency-safe against the
running full-corpus ingestion a277d60d). **No paywall bypass; licenses respected; metadata + extracted facts
only (no bulk data, no copied paper PDF).**

**Target.** Shiu PK, Sterne GR, Spiller N, Franconville R, et al. *A Drosophila computational brain model
reveals sensorimotor processing.* **Nature 634, 210–219 (2024).** doi **10.1038/s41586-024-07763-9**
(**open access, PMC11446845, CC-BY-4.0**). Author code: `github.com/philshiu/Drosophila_brain_model`
(MIT), already cloned at `external/shiu` @ `91bdd1e`.

## Deliverables (committed)
- `orkb/ingest_shiu2024.py` — **reusable, paper-agnostic** primary-source ingester (reads a primary-source
  extraction JSON, full-field UPSERT + content-hash dedup; reuses `ingest.content_hash`/`add_source`).
- `orkb/seed/shiu2024_primary_source.json` — the **extracted-facts artifact** for this paper (publications,
  datasets, model, experiment, 15 claims, 11 relationships; every record with exact source locations + hashes).
- `orkb/acceptance_shiu2024.py` — read-only runner for the 6 acceptance tests + the dependency trace.
- This document.

> NOT committed (per ORKB rule): the paper PDF/full text, the FlyWire parquet, DB dumps. We store stable URLs
> + content hashes + extracted facts. The open-access full text is re-fetchable from PMC11446845 (BioC-JSON,
> `content_hash sha256:2343b373401ee4c9`); `model.py` is pinned at `sha256:fc45837d7122c6ce` @ `91bdd1e`.

---

## The 10-step pipeline, as run

1. **Resolve + verify DOI / authors / version / canonical source.** Crossref on the canonical Nature DOI
   `10.1038/s41586-024-07763-9` → Nature 634:210–219 (2024), 27 authors (Shiu, Sterne, Spiller…), CC-BY-4.0.
   bioRxiv preprint `10.1101/2023.05.02.539144` confirmed `is-preprint-of` the Nature paper.
   **DATA-QUALITY DISCREPANCY FOUND + FIXED:** the pre-existing ORKB seed record
   `shiu2024-drosophila-brain-model` carried DOI `10.1101/2023.10.30.564738`, which Crossref resolves to an
   **unrelated kinetochore paper (Pleuger et al.)**. The ingester's full-field enrich UPSERT **corrected the
   DOI in place** (verified: `doi_now = 10.1038/s41586-024-07763-9`) without creating a duplicate.
2. **Obtain lawfully-accessible full text.** PMC11446845 open-access (CC-BY-4.0) fetched via the NCBI BioC API
   (215 passages: abstract, intro/results, **63 METHODS passages**, figures, refs). PMC/Nature/DOI all probed
   HTTP 200 — **no access blocker.** No paywalled source touched.
3. **Associated code / model / dataset metadata.** Author repo (MIT) indexed from the local clone `external/shiu`
   @ `91bdd1e` (`model.py`, `figures.ipynb`, FlyWire v630 parquet 86 MB / 14,687,178 edges / 127,401 neurons —
   **indexed, not copied**). Raw multi-GB model output indexed as the Edmond archive `10.17617/3.czodiw`.
4. **Preserve stable URLs / licenses / content hashes / provenance.** Stored on every record (see
   `_provenance` block of the JSON): PMC URL + BioC hash, repo commit + MIT license + `model.py` hash, parquet
   hash, FlyWire Codex data terms.
5. **Extract claims / equations / methods / results / limitations / NEGATIVE findings.** 15 claims extracted
   with explicit evidence_status; the full LIF model (3 ODEs + 11 parameters) stored as an `orkb.model` record.
6. **Link each to exact source locations.** Every claim carries ≥1 `source_ref` with a page/section anchor
   (`PMC11446845:<SECTION> off=<char-offset>`, figure/table numbers, or a repo path @ commit). 17 source_refs
   for the Shiu claims.
7. **Link publication ↔ datasets/repos/models AND ↔ OBRI experiments.** Edges to `EXP-WORM-WPC-SHIUREPRO`
   (new reproduction experiment, verdict positive), `EXP-WORM-RECEPTORSIGN` (running, no verdict),
   `EXP-CELEGANS01` (negative); datasets `connectome:Shiu630`, `10.17617/3.czodiw`; model
   `model:shiu2024-lif-brian2`.
8. **Discrepancies vs OBRI assumptions** — three first-class `CLM-DISCREP-*` claims (see below).
9. **Independently verify consequential interpretations** — flagged for review, not asserted (see "Verification
   & honesty").
10. **Ingest with evidence classifications + review_status + exact-source grounding.** `PRIMARY-SOURCE INGEST
    OK: {publications:6, datasets:2, models:1, experiments:1, claims:15, relationships:11}`. Re-run is
    **idempotent** (`dup_claims=0`).

---

## Extracted-claims summary (evidence status · polarity · key source)

| Claim | Evidence status | Pol. | Source anchor |
|---|---|---|---|
| CLM-SHIU-CORE-RESULT — connectivity+predicted-NT LIF predicts participation & necessity, many validated | MEASURED | + | PMC Abstract off=71; Intro off=4290 |
| CLM-SHIU-91PCT-164 — 91%/164 consistent (84% w/o opto panel); **classification, not dynamics** | MEASURED | + | PMC Discussion off=41391 (Suppl Tables 9/10) |
| CLM-SHIU-OPTO-SCREEN — SEZ split-GAL4: 10/11 predicted-positive extend; >90% accuracy | MEASURED | + | PMC Results off=17255; Fig 2 (Suppl Table 3) |
| CLM-SHIU-IR94E-AVERSIVE — model predicted + opto-confirmed Ir94e inhibits PER | MEASURED | + | PMC Results off=21032; Fig 3c–e |
| CLM-SHIU-SHUFFLE-CONNECTOME — correct wiring 100% vs shuffled 1/100; **no shuffled-sign control** | MODEL-PREDICTED | + | PMC Intro off=10220 (Suppl Table 1d) |
| CLM-SHIU-SINGLE-WSYN — one global free param Wsyn=0.275 mV; no per-edge fit, no behaviour training | MEASURED | ? | PMC Methods off=43802/44379; model.py @91bdd1e |
| CLM-SHIU-SIGN-PREDICTED-NT — per-edge sign = predicted presyn NT (Eckstein); mono-polar; NOT measured | MODEL-PREDICTED | ? | PMC Methods off=46380/44892 |
| CLM-SHIU-GLUT-INHIB-ASSUMPTION — glutamate=inhibitory **brainwide assumption**; flip → FP 1%→16% | LITERATURE-INTERPRETED | mixed | PMC Methods off=50150 |
| CLM-SHIU-BASAL-ZERO-BREAKS-INHIB — basal 0 Hz ⇒ inhibition onto silent neuron inert ⇒ breaks inhib circuits | MEASURED | − | PMC Methods off=51105; Results off=13577 |
| CLM-SHIU-LIMITATIONS — ignores morphology/receptors/gap-junctions/non-spiking/neuropeptides; abs rates inaccurate | LITERATURE-INTERPRETED | − | PMC Methods off=51105; Disc off=41391 |
| CLM-SHIU-L1-NOT-L2 — scored endpoint = participation classification, not L2 dynamics / not L3 emulation | LITERATURE-INTERPRETED | ? | PMC Results off=10949; prior-art doc |
| CLM-SHIU-OBRI-REPRO — OBRI re-ran B0-SHIU: Jaccard 0.921, MN9 68.9 vs 67.0 Hz (code agreement, not biology) | MEASURED | + | SHIU_REPRODUCTION_REPORT.md §4 @766e036 |

**Model record** `model:shiu2024-lif-brian2`: α-synapse LIF, `dv/dt=(v_0−v+g)/t_mbr`, `dg/dt=−g/τ`, spike at
`v>−45 mV`, reset `−52 mV`; `w_j,i = synapse_count × (±1 predicted-NT) × Wsyn`; Wsyn=0.275 mV the sole free
parameter (calibrated to sugar@100 Hz → ~80% max MN9). Robustness: ±30% Wsyn / ±50% I:E ratio leave 88–96% of
the 164 predictions unchanged.

---

## Discrepancies: Shiu's published findings vs OBRI's current assumptions

1. **Sign model (`CLM-DISCREP-SIGN-VS-OBRI`).** Shiu = predicted **presynaptic**-NT sign + zero-baseline
   (breaks inhibitory predictions). OBRI worm = receptor-grounded **postsynaptic** sign (CeNGEN × Fenyves
   NT+R; glutamate→GluCl inhibitory vs glutamate→GLR excitatory) — measurement-grounded, strictly better.
   **Owner-binding: do NOT port the fly scheme to the worm.** Edge: `contradicts CLM-SHIU-SIGN-PREDICTED-NT`;
   `depends_on EXP-WORM-RECEPTORSIGN` (the controlled quantity in the held-out attribution test).
2. **Weight scale (`CLM-DISCREP-SCALE-VS-OBRI`).** Shiu = one global Wsyn, no per-edge weights (not a weight
   reconstruction). OBRI worm fits per-edge graded weights. Consistent with OBRI's finding that count-based
   connectome weight alone is insufficient for dynamics (the binding gap).
3. **91% framing (`CLM-DISCREP-91-IS-CLASSIFICATION`).** Shiu's 91% is classification consistency inflated by
   true negatives (84% without the all-negative panel) — must **not** be compared head-to-head with OBRI's L2
   amp-Spearman (worm amplitude) nor with the reproduction's Jaccard 0.921 (code agreement): three different
   quantities. Edge: `contradicts EXP-CELEGANS01` (different endpoint).

---

## Dependency trace — measured-fact vs inherited-assumption (owner's key capability)

Tracing Shiu's per-edge **SIGN** backward through `claim_relationship depends_on` edges bottoms out at **two
different evidentiary kinds**, which the graph keeps distinguishable:

- `CLM-SHIU-CORE-RESULT` **depends_on** `CLM-SHIU-SIGN-PREDICTED-NT` — the predictive result rests on the sign
  assignment, **an inherited assumption, not measured per-edge signs**.
- `CLM-SHIU-SIGN-PREDICTED-NT` **depends_on** `pub 10.1016/j.cell.2024.03.016` (**MODEL-PREDICTED**: Eckstein
  et al. 2024 EM NT-classifier — per-synapse NT identity is a *classifier prediction*, not Shiu's measurement).
- `CLM-SHIU-GLUT-INHIB-ASSUMPTION` **depends_on** `pub 10.1073/pnas.1220560110` (**MEASURED**: Liu & Wilson
  2013 measured glutamate-inhibition in the Drosophila **olfactory** system) — which Shiu **inherits and
  generalizes brainwide as an assumption** ("not feasible to predict per-connection at a brainwide scale").

**Worked example an agent can state:** "Shiu's inhibitory glutamate sign is an *inherited assumption*. The only
*measurement* under it (Liu & Wilson 2013) was made in the olfactory system and generalized brainwide; the
per-synapse NT identity it is applied to is itself a *model prediction* (Eckstein 2024). Nothing here is a
per-edge functional measurement of sign by Shiu." → measured-fact vs inherited-assumption cleanly separated.

---

## Acceptance tests — all 6 PASS (captured output: `orkb/acceptance_shiu2024.py`)

- **(a) exact methods + original evidence** — returns the `model:shiu2024-lif-brian2` equations/params +
  method claims, each with PMC-offset and `model.py`@commit sources. **PASS.**
- **(b) demonstrated vs inferred** — groups the publication's claims by evidence_status: **7 MEASURED**
  (opto/calcium/behaviour-validated + reproduction) vs **2 MODEL-PREDICTED** vs **7 LITERATURE-INTERPRETED**.
  **PASS.**
- **(c) assumptions + limitations** — returns basal-0 / glutamate-inhibitory-assumption / L1≠L2 / the verbatim
  limitations list with sources. **PASS.**
- **(d) associated code + datasets** — returns `connectome:Shiu630` (locally_verified, hashed) + the Edmond
  archive + the 5 linked code/method/data provenance publications (Eckstein, Liu&Wilson, Brian2, FlyWire).
  **PASS.**
- **(e) compare vs OBRI experiments** — returns the discrepancy + reproduction edges and the three linked OBRI
  experiments with their verdicts (`EXP-WORM-WPC-SHIUREPRO` positive; `EXP-WORM-RECEPTORSIGN` running/no-verdict;
  `EXP-CELEGANS01` negative). **PASS.**
- **(f) cite the underlying source accurately** — returns exact page/section/table anchors per claim (e.g.
  91%/164 → `PMC11446845 Discussion off=41391 (Suppl Tables 9/10)`; shuffle → `Intro off=10220 (Suppl Table
  1d)`). **PASS.**

---

## Verification & honesty (step 9)

- Nothing promoted beyond its evidence status. Shiu literature claims are `review_status` not_reviewed/in_review
  (they are literature-interpreted, not OBRI-reviewed). The reproduction claim is `awaiting_review`/preliminary
  (the WP-C report itself states it does not meet the mandatory-adversarial-review bar — engineering, not a new
  biological positive).
- The 91% is recorded as **classification consistency** with the true-negative caveat; the reproduction Jaccard
  0.921 is recorded as **code-vs-reference agreement**, explicitly **not** model-vs-biology and **not** L2.
- The DB honesty invariants held throughout (every claim has ≥1 source_ref; no claim marked
  independently_reviewed without a review row).
- DOI correction is a genuine data-quality fix verified against Crossref (not an assertion).

## Reproduce
```bash
# on .20 (ORKB venv), repo code synced to ${ORKB_DATA_DIR}/app:
ORKB_PRIMARY_SRC=seed/shiu2024_primary_source.json python ingest_shiu2024.py   # idempotent UPSERT
python acceptance_shiu2024.py                                                   # 6 tests + dependency trace
```

## GO / NO-GO to scale (Randi 2023 + Creamer + rest of P0)
**GO.** The pipeline is paper-agnostic (`ingest_shiu2024.py` consumes any `*_primary_source.json`), concurrency-
safe (content-hash UPSERT, proven idempotent, coexists with the a277d60d full-corpus run), honesty-invariant
clean, and demonstrated end-to-end on the hardest case (a full-model methods paper with a code repo, a
connectome dataset, OBRI reproduction, and a multi-hop dependency trace). The one manual step is the
hand-verified extraction JSON per paper; the DOI-correction finding shows that step also repairs stale records.
Next wave: Randi/Leifer 2023 (DANDI:001075, already OBRI-linked), Creamer, and the remaining P0 list — one
`*_primary_source.json` each, same ingester.

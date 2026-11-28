# ORKB Primary-Source Ingestion — Ripoll-Sánchez et al. 2023, *The neuropeptidergic connectome of C. elegans* (Wave 4, P0 #4 paper)

**Status:** DONE — the Shiu/Randi/Creamer-proven 10-step primary-source pipeline reused verbatim on the
primary source for OBRI's **F2** biofidelity row (extrasynaptic / neuropeptide / "wireless" signaling,
currently **ABSENT** in the matrix). **Date:** 2026-11-25 · **Resource:** CPU/web only; DB writes to the
live ORKB on `.20` (localhost PostgreSQL `:5432`, user-local). All writes UPSERT-by-canonical-id +
content-hash deduped (concurrency-safe against the running corpus). **No paywall bypass (the paper is open
access CC-BY-4.0); licenses respected; metadata + extracted facts only — the ~31k inferred network edges,
the Figshare data, and the GitHub code are indexed as METADATA only and were NOT bulk-ingested.**

**Target.** Ripoll-Sánchez L., Watteyne J., Sun H., Fernandez R., Taylor S. R., Weinreb A., Bentley B. L.,
Hammarlund M., Miller D. M., Hobert O., **Beets I.**, Vértes P. E., Schafer W. R. *The neuropeptidergic
connectome of C. elegans.* **Neuron 111(22):3570–3589.e5 (2023).** doi **10.1016/j.neuron.2023.09.043**
(**open access, PMID 37935195, PMC7615469, CC-BY-4.0**). Full text fetched + parsed from the Europe PMC
`fullTextXML` endpoint (isOpenAccess=Y, inPMC=Y). Code: `github.com/LidiaRipollSanchez/Neuropeptide-Connectome`
(metadata only). Data: Figshare `doi:10.6084/m9.figshare.c.6895870.v1` (metadata only).

**Two measured substrates the connectome rests on (both ingested / linked):**
- **Beets et al. 2023** — *System-wide mapping of peptide-GPCR interactions in C. elegans*, **Cell Reports
  42(9):113058**, doi **10.1016/j.celrep.2023.113058** (CC-BY-NC-ND-4.0). The **MEASURED** in-vitro
  reverse-pharmacology deorphanization screen (Ripoll's ref 66).
- **Taylor et al. 2021 (CeNGEN)** — *Molecular topography of an entire nervous system*, **Cell 184**, doi
  **10.1016/j.cell.2021.06.023**. The single-neuron expression source (binarized at CeNGEN threshold 4).

## Deliverables (committed)
- `orkb/ingest_neuropeptide2023.py` — thin Wave-4 driver that reuses the paper-agnostic Wave-1 ingester
  (`orkb/ingest_shiu2024.py`) **verbatim** (same UPSERT + content-hash-gated enrich + honesty-safe order),
  pointed at the neuropeptide extraction JSON so the waves cannot drift.
- `orkb/seed/neuropeptide2023_primary_source.json` — the **extracted-facts artifact** (3 publications,
  2 datasets [both ENRICHED in place], 1 model, 11 claims, 20 relationships; every record with exact
  source locations).
- `orkb/acceptance_neuropeptide2023.py` — read-only runner for the 6 acceptance tests + the
  measured-vs-predicted dependency trace.
- This document.

> NOT committed (per ORKB rule): the Figshare network data, the GitHub code clone, the paper PDF, DB dumps.
> We store stable URLs + ids + extracted facts. The open-access full text is re-fetchable from PMC7615469
> (Europe PMC refetch path recorded in the seed `_provenance`; not snapshot-hashed this wave — recorded
> honestly as `null`, not faked, same stance as Randi/Creamer).

---

## The 10-step pipeline, as run

1. **Resolve + verify DOI / authors / version / canonical source.** Crossref on
   `10.1016/j.neuron.2023.09.043` → **Neuron 111(22):3570–3589.e5 (2023)**, 13 authors, license list
   includes CC-BY-4.0. Europe PMC confirms **PMID 37935195 / PMC7615469, isOpenAccess=Y, inPMC=Y, license
   cc-by**. The companion deorphanization paper (Beets, Cell Reports 42(9):113058, CC-BY-NC-ND-4.0) and the
   CeNGEN source (Taylor 2021, Cell 184, `10.1016/j.cell.2021.06.023`) resolved via Crossref.
2. **Obtain lawfully-accessible full text.** The paper is **open access (CC-BY-4.0)** — fetched + parsed
   from the Europe PMC `fullTextXML` for **PMC7615469** (271 KB; section titles, Results, and STAR Methods
   verified). **No paywall/access-control touched.** The bioRxiv preprint (`10.1101/2022.10.30.514396`) is
   also open; the Beets companion is open (CC-BY-NC-ND).
3. **Associated code / model / dataset metadata.** Model `model:ripoll2023-neuropeptide-connectome`
   captures the construction equation. Datasets indexed as **metadata only**: the stub
   `RESOURCE:neuropeptide_connectome` **enriched in place** (GitHub repo URL, Figshare access, CC-BY-4.0,
   primary_pub_doi, 31,417-short-range-edge modality) and `RESOURCE:cengen` **enriched** with its CeNGEN
   `primary_pub_doi` (Taylor 2021) + license. No bulk data fetched.
4. **Preserve stable URLs / licenses / content hashes / provenance.** Stored on every record (see
   `_provenance`): PMC/PMID/PMCID, Europe-PMC XML URL, Beets DOI, CeNGEN DOI, Figshare collection DOI, the
   GitHub repo, and the cect reader path. Never invented.
5. **Extract claims / methods / results / limitations / NEGATIVE findings.** 11 claims with explicit
   evidence status; the construction method stored as an `orkb.model` record. Negatives/limitations are
   first-class (the DRAFT/predicted nature; threshold sensitivity; the convergent EXP-CELEGANS02 negative;
   the D4 measurement gap).
6. **Link each to exact source locations.** Every claim carries ≥1 `source_ref` — a PMC section anchor
   (`PMC7615469 <SECTION>`, e.g. Results "Construction of the neuropeptidergic connectome", STAR Methods
   "Neuropeptide network construction") and/or an OBRI doc path + section/line.
7. **Link publication ↔ dataset/repos/models AND ↔ OBRI experiments.** Edges to `EXP-CELEGANS02` (the
   reviewed extrasynaptic negative), `EXP-WORM` (the biofidelity program / F2), `EXP-WORM-RECEPTORSIGN`
   (running, gated); datasets `RESOURCE:neuropeptide_connectome` + `RESOURCE:cengen`; model
   `model:ripoll2023-neuropeptide-connectome`; provenance pubs Beets, CeNGEN, Fenyves.
8. **Discrepancies vs OBRI assumptions** — see below (`CLM-DISCREP-NPCONN-*` + `CLM-NPCONN-F2-FILLS`).
9. **Independently verify consequential interpretations** — the **55,384 tested / 461 activated pairs /
   92 couples at EC50 ≤ 500 nM / 51 deorphanized GPCRs**, the **A_N(i,j)=NPP×GPCR at CeNGEN threshold 4**
   construction, the **three short/mid/long-range diffusion models**, the **31,417 short-range edges**, and
   the **0.3427 overall density + 156-neuron rich club (density 0.6834)** were verified **against the PMC
   primary source** (Europe PMC fullTextXML), not only OBRI's secondhand docs.
10. **Ingest with evidence classifications + exact-source grounding.** `PRIMARY-SOURCE INGEST OK:
    {publications:3, datasets:2, models:1, experiments:0, claims:11, relationships:20}`. **LIVE on `.20`:**
    claims 196→207 (+11), publications 127→130 (+3), models 3→4 (+1), relationships 57→77 (+20),
    source_refs 1387→1413 (+26); datasets 36→36 (both **enriched in place**, non-destructive). **Re-run
    idempotent** (counts unchanged on the second run).

---

## The measured-vs-predicted receptor-ligand trace (the key F2 ask)

The connectome is assembled from two **MEASURED** substrates, and everything above them is **INFERRED**:

| Layer | Status | What it is | Source anchor |
|---|---|---|---|
| Neuropeptide–GPCR activation pairs | **MEASURED** | Beets 2023 in-vitro reverse pharmacology: >55,384 interactions tested → **461** concentration-dependent activating pairs (EC₅₀ 0.1 pM–22 mM), 55 NPP + 56 GPCR genes, 148 gene–gene; at EC₅₀ ≤ 500 nM → **92 couples, 51 GPCRs deorphanized** | `PMC7615469` Results "Construction…"; Beets `10.1016/j.celrep.2023.113058` |
| Single-neuron NPP/GPCR expression | **MEASURED** | CeNGEN scRNA-seq presence/absence, binarized at **threshold 4** | `PMC7615469` STAR Methods; Taylor 2021 `10.1016/j.cell.2021.06.023` |
| Network **edges** | **INFERRED** | `A_N(i,j)=NPP_N(i,j)×GPCR_N(i,j)`, summed over pairs, then **spatially thresholded** by a diffusion model (short/mid/long) | `PMC7615469` STAR Methods "Neuropeptide network construction" |
| Topology (density, rich club, hubs, communities) | **INFERRED** | graph analysis **of** the inferred network (31,417 short-range edges; density 0.3427; 156-neuron rich club) | `PMC7615469` Results |

**Worked example an agent can state:** *"That FLP-x can activate GPCR-y is **measured** in vitro (Beets).
That neuron A expresses FLP-x and neuron B expresses GPCR-y is **measured** (CeNGEN). That **A → B is a real
in-vivo neuropeptide connection** is **inferred** — a co-expression product under a diffusion-range
assumption, not an observed signaling event."* A deorphanized receptor–ligand pair is biochemistry; a
connectome edge is a computational prediction built on top of it. (Dependency-trace via
`CLM-NPCONN-CORE → CLM-NPCONN-DEORPHAN-MEASURED [MEASURED]` and `→ CLM-NPCONN-EDGES-INFERRED [INFERRED]`.)

---

## Extracted-claims summary (evidence status · polarity · key source)

| Claim | Status | Pol. | Source anchor |
|---|---|---|---|
| CLM-NPCONN-CORE — draft wireless connectome integrating biochem + expression + anatomy; connects all neurons, dense, decentralized | INFERRED | + | PMC7615469 Summary + Results "Mapping…" |
| CLM-NPCONN-DEORPHAN-MEASURED — Beets reverse pharmacology: >55,384 tested → 461 pairs; 92 couples / 51 GPCRs at EC₅₀≤500 nM | MEASURED | + | PMC7615469 Results "Construction…"; Beets celrep |
| CLM-NPCONN-EDGES-INFERRED — edges = `NPP×GPCR` (CeNGEN thr 4) under a diffusion model; 31,417 short-range edges; density 0.3427; **not measured signaling** | INFERRED | ± | PMC7615469 STAR Methods "Neuropeptide network construction" |
| CLM-NPCONN-SPATIAL-MODELS — short/mid/long-range (+ contact) diffusion models; 27 process bundles; range is a parameter; EC₅₀ 500 vs 100 nM sensitivity | INFERRED | ± | PMC7615469 "Assessment of the spatial scale…" + STAR Methods |
| CLM-NPCONN-DECENTRALIZED — decentralized topology; rich club 156 neurons (density 0.6834 vs 0.3427); 3 communities; hubs are little-studied neurons | INFERRED | + | PMC7615469 Results (rich club / hubs) |
| CLM-NPCONN-MEASURED-VS-PREDICTED — the dependency-trace summary (measured substrates vs predicted edges/topology) | LITERATURE-INTERPRETED | ? | PMC7615469 Results; biofidelity_registry F2 |
| CLM-NPCONN-LIMITATIONS — draft; in-vitro heterologous; EC₅₀/CeNGEN/diffusion thresholds; no sign/kinetics/concentration; no per-edge unc-31 gating | LITERATURE-INTERPRETED | − | PMC7615469 Results + STAR Methods; D2 §2.1 |
| CLM-NPCONN-F2-FILLS — primary source for F2 (ABSENT); cect exposes 31,417 edges, the A3 loop loads NONE | LITERATURE-INTERPRETED | − | biofidelity_registry F2; D2 §2.1 |
| CLM-DISCREP-NPCONN-CELEGANS02 — OBRI EXP-CELEGANS02 added expression-predicted extrasynaptic edges → reviewed NEGATIVE (fit to w=0; worsens the objective); convergent | MEASURED | − | EXP-CELEGANS02_REVIEW/findings.json; biofidelity F2 |
| CLM-DISCREP-NPCONN-D4-MEASUREMENT-GAP — Ripoll gives inferred structure only; OBRI's D4 ranks MEASURED per-edge extrasynaptic strengths as the #1 missing measurement | LITERATURE-INTERPRETED | − | biofidelity_registry F2; D2 §2.1 |
| CLM-NPCONN-RECEPTOR-SIGN-LINK — shares the CeNGEN + receptor-pharmacology substrate with OBRI's receptor-sign table, but wireless/metabotropic vs wired/ionotropic; carries no sign | LITERATURE-INTERPRETED | ± | build_receptor_sign_table.py; CELEGANS_ATLAS.md §2.1 |

---

## Discrepancies: the neuropeptide connectome vs OBRI's current assumptions

1. **F2 is ABSENT in OBRI (`CLM-NPCONN-F2-FILLS`).** OBRI's running sim has only wired chemical + electrical
   coupling; it loads **none** of the ~31k wireless edges (grep-confirmed; A3 exports only Cook chem/gap).
   cect exposes the short-range (31,417 edges) and long-range networks, but the A3 loop ingests neither.
   This source moves F2's anchor from a bare citation to a provenance-carrying, measured-vs-inferred record.
2. **Convergent honest negative (`CLM-DISCREP-NPCONN-CELEGANS02`).** OBRI's **EXP-CELEGANS02** added an
   expression-predicted extrasynaptic connectome (Bentley 2016 monoamine+neuropeptide) as a 2nd structural
   prior to the linear twin. **Reviewed NEGATIVE (retired):** the extrasynaptic weights fit to exactly
   **w=0**; independently reproduced, the layers are genuinely wired in and turning them on **monotonically
   worsens** the training objective; held-identity amp-ρ 0.074 < stimulus-only 0.129. Scoped to that linear,
   **unsigned, single-global-scalar** model + DANDI:001075 held set — **not** evidence extrasynaptic signaling
   is unimportant; it localizes the hypothesis. It empirically grounds `CLM-NPCONN-EDGES-INFERRED`:
   expression-predicted edges are a prediction layer, and that instantiation added no held-out value.
3. **Measurement gap (`CLM-DISCREP-NPCONN-D4-MEASUREMENT-GAP`).** Ripoll supplies **inferred structure only**
   — no per-edge measured neuropeptide-signaling strength co-registered to a stimulus/response assay, which
   is exactly what OBRI's **D4** ranks as the **#1 missing measurement**. So this fills F2's *structural*
   anchor but **not** its *measurement* gap; adopting 31,417 unconstrained edges adds large unidentifiability.
4. **Complementary to receptor-sign, not interchangeable (`CLM-NPCONN-RECEPTOR-SIGN-LINK`).** Both the
   neuropeptide connectome and OBRI's receptor-sign table read the same two measured substrates (CeNGEN
   expression + receptor pharmacology), and both are **INFERRED** + DANDI-leakage-safe. But the neuropeptide
   network is **slow metabotropic wireless structure carrying no sign**, while the receptor-sign table is
   **fast ionotropic sign on the wired graph** — complementary layers, not substitutes.

---

## Acceptance tests — all 6 PASS (runner: `orkb/acceptance_neuropeptide2023.py`, captured live on `.20` 2026-11-25)

- **(a) exact construction method + original evidence** — returns `model:ripoll2023-neuropeptide-connectome`
  (the `A_N=NPP×GPCR` construction + measured/inferred param provenance) and the core + deorphanization
  claims, each with a PMC section anchor. **PASS.**
- **(b) measured vs inferred** — groups the two papers' claims by provenance: **2 MEASURED**
  (deorphanization + the CELEGANS02 held-out negative), **4 INFERRED** (core, edges, spatial models,
  topology), **5 LITERATURE-INTERPRETED** (the trace + limitations + F2 + D4 gap + receptor-sign link). **PASS.**
- **(c) assumptions + limitations** — returns the edges-inferred, spatial-models, limitations, and
  measured-vs-predicted claims with sources. **PASS.**
- **(d) associated code + datasets** — returns `RESOURCE:neuropeptide_connectome` (GitHub + Figshare,
  CC-BY-4.0, primary_pub Ripoll) and `RESOURCE:cengen` (primary_pub Taylor 2021) + the 4 provenance
  publications (Ripoll, Beets, CeNGEN, Fenyves). **PASS.**
- **(e) compare vs OBRI experiments** — returns the discrepancy + F2 + receptor-sign edges and the 3 linked
  OBRI experiments (`EXP-CELEGANS02`, `EXP-WORM`, `EXP-WORM-RECEPTORSIGN`), all with **no overclaimed
  verdict**. **PASS.**
- **(f) cite the underlying source accurately** — returns exact section anchors per claim (e.g.
  deorphanization numbers → `PMC7615469 Results "Construction…"`; the construction equation → STAR Methods
  "Neuropeptide network construction"; rich club → Results). **PASS.**

Plus the **measured-vs-predicted dependency trace** prints end-to-end (MEASURED Beets+CeNGEN substrate →
INFERRED edges/topology → NOT-MEASURED in-vivo signaling event).

---

## Verification & honesty (step 9)

- Nothing promoted beyond its evidence status. The connectome is rendered as a **DRAFT, expression-INFERRED**
  network; the only MEASURED facts are the Beets in-vitro deorphanization and CeNGEN expression. The
  EXP-CELEGANS02 convergence is recorded as a **scoped negative** (w=0 on a linear/unsigned/single-scalar
  model), explicitly **not** "extrasynaptic signaling is unimportant."
- No claim is marked `independently_reviewed` (no review rows asserted), so the DB's review invariant is not
  tripped; every claim has ≥1 `source_ref` (the claim-requires-source invariant held at COMMIT).
- The consequential interpretations (55,384/461/92/51; `A_N=NPP×GPCR` @ CeNGEN thr 4; the three diffusion
  models; 31,417 short-range edges; 0.3427 density + 156-neuron 0.6834 rich club) were verified against the
  **PMC primary source** (Europe PMC fullTextXML), not only OBRI's derived docs.
- **Held-out truth is untouched:** no DANDI:001075 raw ingested; the running receptor-sign experiment + its
  held-out split were not unlocked; no Figshare/GitHub bulk data fetched (metadata only). The `.22`
  controller, `.20` forge-train, and the frozen receptor-sign run were not touched.

## Reproduce
```bash
# on .20 (ORKB venv), repo code synced to /tmp/orkb_ingest:
ORKB_PRIMARY_SRC=seed/neuropeptide2023_primary_source.json \
  ORKB_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb" python ingest_neuropeptide2023.py   # idempotent UPSERT
ORKB_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb" python acceptance_neuropeptide2023.py  # 6 tests + trace
```

## GO / NO-GO to continue to CeNGEN/NeuroPAL (#5)
**GO.** Wave 4 reused the Wave-1 ingester **verbatim** on the primary source for OBRI's **F2** (the
previously ABSENT extrasynaptic/neuropeptide row), coexisted with the live corpus, **enriched** two
pre-existing dataset stubs without destroying either, added 3 publications / 1 model / 11 claims /
20 relationships, proved **idempotent**, and passed all 6 acceptance tests + the **measured-vs-predicted
receptor-ligand dependency trace** the owner specifically asked for. The CeNGEN source (Taylor 2021) is
already seeded here as a provenance publication and the `RESOURCE:cengen` dataset is now linked — a natural
**#5 (CeNGEN/NeuroPAL)**, same ingester, one `*_primary_source.json`.

# ORKB Primary-Source Ingestion — Randi, Leifer et al. 2023 (Wave 2, P0 #2 paper)

**Status:** DONE — the Shiu-proven 10-step primary-source pipeline reused verbatim on the paper behind
OBRI's primary held-out dataset. **Date:** 2026-11-25 · **Resource:** CPU/web only; DB writes to the live
ORKB on `.20` (localhost PostgreSQL `:5432`, user-local). All writes UPSERT-by-canonical-id + content-hash
deduped (concurrency-safe against the running full-corpus ingestion). **No paywall bypass (the paper is open
access CC-BY-4.0); licenses respected; metadata + extracted facts only — the 4.07 TB DANDI:001075 raw is
OBRI's held-out truth and was NOT ingested.**

**Target.** Randi F., Sharma A. K., Dvali S., Leifer A. M. *Neural signal propagation atlas of Caenorhabditis
elegans.* **Nature 623(7986):406–414 (2023).** doi **10.1038/s41586-023-06683-4** (**open access,
PMID 37914938, PMC10632145, CC-BY-4.0, zero-day embargo**). Dataset deposition: **DANDI:001075** (version
`0.240930.1859`, 223 assets, 113 subjects, ~4.07 TB, `spdx:CC-BY-4.0`, `dandi:OpenAccess`, contact Leifer).
Processed companion code: `github.com/leiferlab/pumpprobe` (Funatlas / `ExponentialConvolution` kernels).
**This is the paper behind OBRI's PRIMARY held-out dataset** — EXP-SNSR-01/02, EXP-CAUSAL2HOP, EXP-CELEGANS01,
and the (gated) receptor-sign eval are all built on this atlas.

## Deliverables (committed)
- `orkb/ingest_randi2023.py` — thin Wave-2 driver that reuses the paper-agnostic Wave-1 ingester
  (`orkb/ingest_shiu2024.py`) **verbatim** (same UPSERT + content-hash-gated enrich + honesty-safe order),
  pointed at the Randi extraction JSON so the two waves cannot drift.
- `orkb/seed/randi2023_primary_source.json` — the **extracted-facts artifact** (5 publications, 1 dataset,
  1 model, 2 new experiment rows, 15 claims, 18 relationships; every record with exact source locations).
- `orkb/acceptance_randi2023.py` — read-only runner for the 6 acceptance tests + the dependency trace.
- This document.

> NOT committed (per ORKB rule): the DANDI:001075 raw (held-out), the paper PDF, DB dumps. We store stable
> URLs + ids + extracted facts. The open-access full text is re-fetchable from PMC10632145 (BioC refetch path
> recorded in the seed `_provenance`; not snapshot-hashed this wave — recorded honestly as `null`, not faked).

---

## The 10-step pipeline, as run

1. **Resolve + verify DOI / authors / version / canonical source.** Crossref on `10.1038/s41586-023-06683-4`
   → Nature **623(7986):406–414 (2023)**, CC-BY-4.0, authors Randi, Sharma, Dvali, Leifer. Europe PMC confirms
   **PMID 37914938 / PMC10632145, isOpenAccess=Y, license cc-by**. DANDI REST confirms dataset `001075`
   (v`0.240930.1859`, 223 assets, ~4.07 TB). **Dedup note:** the DB already carried two records — the canonical
   Nature-DOI publication (crossref) and a sibling `DANDI:001075` dandiset-type publication. UPSERT-by-canonical-
   DOI **enriched the Nature-DOI record in place** (full author list, venue/volume/pages, license, citing_files)
   and **left the `DANDI:001075` publication + dataset rows untouched** (non-destructive). All Randi claims
   attach to the canonical paper id.
2. **Obtain lawfully-accessible full text.** The paper is **open access (CC-BY-4.0)** — PMC10632145 full text
   reachable; no paywall/access-control touched. Methods/Results/Discussion read from the open PMC render;
   external metadata from the Crossref / Europe-PMC / DANDI public REST APIs. **No access blocker.**
3. **Associated code / model / dataset metadata.** Dataset `DANDI:001075` indexed as **metadata only**
   (held-out; 4.07 TB streamed per-file, never bulk-fetched). Processed companion `pumpprobe` recorded. The
   downstream connectome-constrained LDS (Creamer/Leifer/Pillow preprint) indexed as a provenance publication.
4. **Preserve stable URLs / licenses / content hashes / provenance.** Stored on every record (see `_provenance`):
   PMC/PMID/PMCID, DANDI version + license + asset/size counts, pumpprobe repo, the 5 provenance DOIs
   (all verified via Crossref — never invented).
5. **Extract claims / methods / results / limitations / NEGATIVE findings.** 15 claims with explicit
   evidence_status; the measured atlas + its kernel model stored as an `orkb.model` record. Negatives are
   first-class (anatomy-vs-function poor agreement; SNSR-02 beyond-first-hop negative; CELEGANS01 falsification).
6. **Link each to exact source locations.** Every claim carries ≥1 `source_ref` — a PMC section anchor
   (`PMC10632145 <SECTION>`) and/or an OBRI doc path + section/line (+ commit for frozen results).
7. **Link publication ↔ dataset/repos/models AND ↔ OBRI experiments.** Edges to `EXP-SNSR-01` (positive,
   first-hop), `EXP-SNSR-02` (negative, beyond-first-hop), `EXP-CELEGANS01` (negative), `EXP-CAUSAL2HOP`
   (proposal, no verdict), `EXP-WORM-RECEPTORSIGN` (running, no verdict, gated); dataset `DANDI:001075`;
   model `model:randi2023-kernel-atlas`.
8. **Discrepancies vs OBRI assumptions** — four `CLM-DISCREP-*` claims (see below).
9. **Independently verify consequential interpretations** — the opsin (**GUR-3/PRDX-2**), indicator
   (**nuclear GCaMP6s**), counts (**23,433 pairs / 113 animals / 186 of 188 head neurons**), the
   **anatomy-vs-function poor-agreement (R²<0)**, the **extrasynaptic lower bound**, and the **activation-only /
   no-silencing** limit were verified **against the PMC primary source**, not only OBRI's secondhand docs.
10. **Ingest with evidence classifications + exact-source grounding.** `PRIMARY-SOURCE INGEST OK:
    {publications:5, datasets:1, models:1, experiments:2, claims:15, relationships:18}`. Re-run **idempotent**
    (no duplicate claims/edges; the 2 other `…VS-OBRI` edges in the DB are the distinct Shiu-wave records).

---

## Extracted-claims summary (evidence status · polarity · key source)

| Claim | Evidence status | Pol. | Source anchor |
|---|---|---|---|
| CLM-RANDI-CORE-ATLAS — measured atlas: single-neuron 2P stim (GUR-3/PRDX-2) → whole-brain GCaMP6s; 23,433 pairs / 113 animals / 186-of-188 head neurons | MEASURED | + | PMC10632145 Results "Signal propagation map" + Methods "Transgenics" |
| CLM-RANDI-ANATOMY-FUNCTION-POOR — "fairly poor agreement between anatomy-based model predictions and our measurements" (R²<0) | MEASURED | − | PMC10632145 Results "Functional measurements differ from anatomy" |
| CLM-RANDI-EXTRASYNAPTIC — unc-31 DCV/neuropeptide signalling; 53 purely-extrasynaptic pairs; atlas is a **lower bound** on functional connections | MEASURED | + | PMC10632145 Results "Extrasynaptic signalling…" |
| CLM-RANDI-KERNELS — temporal response kernels (convolutions of decaying exponentials) FIT on measured ΔF/F; predict spontaneous activity better than anatomy | MODEL-PREDICTED | + | PMC10632145 Methods "Fitting kernels"; pumpprobe |
| CLM-RANDI-STIM-ONLY-NO-SILENCING — **the W3 wall:** activation-only, one-at-a-time, no silencing ⇒ A→C cannot be decomposed into direct vs 2-hop | MEASURED | − | PMC10632145 Discussion; OPEN_DATA_EXPERIMENT_SEARCH.md 36-38; PROPOSAL.md §1 |
| CLM-RANDI-MEASURED-VS-INFERRED — MEASURED (stim id, NeuroPAL id, ΔF/F) vs INFERRED (weights/kernels, mono-vs-poly, sign, causal route) | LITERATURE-INTERPRETED | ? | EXP-SNSR-01_RESULT.md L5; CELEGANS_ASSESSMENT.md §(a) |
| CLM-RANDI-IMMOBILIZED-CALCIUM — W1/W2: calcium (not spikes, ~1–1.7 s); immobilized; across-animal pooling by identity ≠ individual | MEASURED | − | PMC10632145 Results "Population imaging…"; OPEN_DATA 31-35 |
| CLM-RANDI-CREAMER-LDS — connectome-constrained latent LDS (Creamer/Leifer/Pillow, **preprint, NOT peer-reviewed**) on this atlas; OBRI reproduced (STAM 0.81 vs 0.92; AVER held-neuron 0.9203) | MODEL-PREDICTED | + | SNSR_PRIOR_ART.md §1A; CREAMER_LDS_REPRO.md §3 |
| CLM-RANDI-OBRI-SNSR01 — first worm twin to beat stimulus-only on withheld IDs (0.1515 vs 0.1291, Δ+0.0225, CI [0.0050,0.0405], n=29); **first-hop only** | MEASURED | + | EXP-SNSR-01_RESULT.md @`358de19` |
| CLM-RANDI-OBRI-SNSR02 — no wiring-specific advantage **beyond** the first hop (Δ_DEEP +0.0095, CI includes 0; explicit-2-hop β=0) | MEASURED | − | EXP-SNSR-02_RESULT.md @`1bb77ab` |
| CLM-RANDI-OBRI-CELEGANS01 — linear anatomy twin `(I−αA)⁻¹−I` falsified (held-identity 0.074 < stim-only 0.129; reproduces Randi anatomy↔function ρ≈0.039) | MEASURED | − | CELEGANS_ASSESSMENT.md; ledger EXP-CELEGANS01 |

**Model record** `model:randi2023-kernel-atlas`: a MEASURED pairwise functional-connectivity map (stim A →
calcium response B) **plus** a model-derived kernel layer `k(t)=Σ_m c_m·(θe^{−γ_{m,0}t})∗(θe^{−γ_{m,1}t})∗…`
fit per pair on the measured ΔF/F. The kernel model and the downstream Creamer LDS are **inference layers, not
measurements**; the atlas is a **lower bound** on functional connections.

---

## Discrepancies: Randi's atlas vs OBRI's current assumptions

1. **Silencing / causal decomposition (`CLM-DISCREP-SILENCING-VS-OBRI`).** Randi measured stimulation-only
   (the W3 wall). OBRI's `EXP-CAUSAL2HOP` **proposes** to break W3 by adding a soma-targeted inhibitory opsin
   (**stGtACR2**, Mahn et al. 2018 `10.1038/s41467-018-06511-8`) to silence an intermediate node — a
   **not-yet-demonstrated capability behind a hard efficacy+sign pilot gate** (GtACR Cl⁻ reversal is unresolved
   in small graded neurons and could invert sign). No new data, no outreach, **no verdict**.
2. **Per-edge sign (`CLM-DISCREP-SIGN-VS-OBRI-RANDI`).** The atlas measures ΔF/F **magnitude**; it assigns **no
   per-edge sign** (sign/mono-vs-poly are W3-walled). OBRI adds a receptor-grounded **postsynaptic** sign
   (Fenyves 2020 `10.1371/journal.pcbi.1007974` × CeNGEN), flipping 429/3709 edges (11.57%), dominated by
   glutamate→GluCl inhibition a crude presynaptic hack cannot represent. That sign is **INFERRED** (expression +
   rule), not measured, and is the controlled quantity in the running (gated) `EXP-WORM-RECEPTORSIGN`.
3. **Held-out hygiene (`CLM-DISCREP-HELDOUT-HYGIENE`).** Randi holds nothing (measured atlas); Creamer holds
   whole **animals**; OBRI holds stimulated **identities** + hop-stratifies. Three different generalization axes
   — scores are **not** head-to-head comparable.
4. **Decoding ≠ reconstruction ≠ memory (`CLM-DISCREP-DECODE-NOT-MEMORY`, binding owner distinction).**
   Predicting held-out calcium from the atlas/twin is decoding — **not** recovery of biological wiring /
   single-synapse weights / memory / identity. Calcium ≠ spikes; pooling-by-identity ≠ same individual.

---

## Dependency trace — measured-fact vs inferred-layer (owner's key capability)

Tracing the Randi atlas through `claim_relationship depends_on` edges cleanly separates **what Randi MEASURED
from the model-derived layers above it**, and bottoms out the one thing that is **not** measured:

- `CLM-RANDI-CORE-ATLAS` **[MEASURED]** — the pairwise stim→calcium responses (23,433 pairs; GUR-3/PRDX-2 stim,
  GCaMP6s readout; NeuroPAL identity, which itself **depends_on** Yemini 2021 `10.1016/j.cell.2020.12.012`).
- `CLM-RANDI-KERNELS` **[MODEL-PREDICTED]** **depends_on** `CLM-RANDI-CORE-ATLAS` — the kernel "signal
  propagation" model is *fit on* the measured ΔF/F, an inference layer.
- `CLM-RANDI-CREAMER-LDS` **[MODEL-PREDICTED]** **depends_on** `CLM-RANDI-CORE-ATLAS` — a further downstream
  inference layer (a *preprint*, not Randi's, **not peer-reviewed** → marked preliminary).
- `CLM-RANDI-CORE-ATLAS` **depends_on** `CLM-RANDI-STIM-ONLY-NO-SILENCING` — the causal **route** of any A→C
  response (direct vs 2-hop A→B→C) is **NOT MEASURED**; the activation-only/no-silencing design (W3) cannot
  decompose it. OBRI's `EXP-CAUSAL2HOP` proposes the gated silencing arm to break exactly this.

**Worked example an agent can state:** "Randi *measured* 23,433 pairwise stim→calcium responses. The kernel
'propagation' model and the Creamer LDS are *inference layers fit on top of* those measurements, not additional
measurements. The causal **route** (monosynaptic vs polysynaptic A→B→C) is **not measured** — single-neuron
activation with no silencing cannot decompose it (W3), which is why every atlas-derived positive (incl.
SNSR-01) is bounded to a first-hop prediction and why SNSR-02 finds no advantage beyond the first hop."

---

## Acceptance tests — all 6 PASS (runner: `orkb/acceptance_randi2023.py`, captured 2026-11-25)

- **(a) exact methods + original evidence** — returns `model:randi2023-kernel-atlas` (atlas + kernel equation
  + param provenance) and the core/method claims, each with a PMC section anchor + OBRI doc source. **PASS.**
- **(b) demonstrated vs inferred** — groups the paper's claims by evidence_status: **8 MEASURED** (atlas,
  anatomy-vs-function, extrasynaptic, calcium-scope, no-silencing + the 3 OBRI held-out results) vs **1
  MODEL-PREDICTED** (kernels) vs **5 LITERATURE-INTERPRETED** (measured-vs-inferred framing + 4 discrepancies);
  CLM-RANDI-CREAMER-LDS groups under the Creamer preprint. **PASS.**
- **(c) assumptions + limitations** — returns the no-silencing/W3, calcium/W1+pooling/W2, anatomy-vs-function,
  and measured-vs-inferred claims with sources. **PASS.**
- **(d) associated code + datasets** — returns `DANDI:001075` (locally_verified, CC-BY-4.0, hashed) linked by
  `primary_pub_doi` + the 4 provenance publications (Creamer LDS, NeuroPAL, stGtACR2, Fenyves). **PASS.**
- **(e) compare vs OBRI experiments** — returns the discrepancy + SNSR/CELEGANS/CAUSAL2HOP edges and the 5
  linked OBRI experiments with verdicts (`EXP-SNSR-01` positive; `EXP-SNSR-02` negative; `EXP-CELEGANS01`
  negative; `EXP-CAUSAL2HOP` no-verdict; `EXP-WORM-RECEPTORSIGN` running/no-verdict). **PASS.**
- **(f) cite the underlying source accurately** — returns exact section anchors per claim (e.g. counts →
  `PMC10632145 Results "Signal propagation map"`; lower bound → `Results "Extrasynaptic signalling…"`). **PASS.**

---

## Verification & honesty (step 9)

- Nothing promoted beyond its evidence status. The Creamer LDS claim is explicitly a **non-peer-reviewed
  preprint** (`maturity=preliminary`). The SNSR-01 positive is recorded **first-hop only** (not deep
  propagation); SNSR-02 is a **first-class negative** (Δ_DEEP CI includes 0, β=0). The proposed silencing arm
  is **not-yet-demonstrated** (gated), not an OBRI capability.
- No claim is marked `independently_reviewed` (no review rows were asserted), so the DB's review invariant is
  not tripped; every claim has ≥1 `source_ref` (the claim-requires-source invariant held at COMMIT).
- The consequential interpretations (opsin GUR-3/PRDX-2, GCaMP6s, 23,433/113/186-of-188, anatomy-vs-function
  R²<0, extrasynaptic lower bound, no-silencing) were verified against the **PMC primary source**.
- The **held-out truth is untouched:** DANDI:001075 raw was never ingested (metadata only); the running
  receptor-sign experiment and its held-out split were not unlocked.

## Reproduce
```bash
# on .20 (ORKB venv), repo code synced to ${ORKB_DATA_DIR}/app:
ORKB_PRIMARY_SRC=seed/randi2023_primary_source.json python ingest_randi2023.py   # idempotent UPSERT
python acceptance_randi2023.py                                                    # 6 tests + dependency trace
```

## GO / NO-GO to continue to Creamer (#3)
**GO.** Wave 2 reused the Wave-1 ingester verbatim on the highest-value worm paper (OBRI's primary held-out
dataset), coexisted with the concurrent full-corpus run, UPSERT-deduped against two pre-existing records
without destroying either, proved idempotent, and passed the 6 acceptance tests + the measured-vs-inferred
dependency trace end-to-end — including the W3 single-neuron-stim/no-silencing trace the owner specifically
asked for. Next: **Creamer dynamics** (the `10.1101/2024.09.22.614271` LDS already seeded here as a provenance
publication — a natural #3), then the neuropeptidergic connectome and the rest of the P0 list, one
`*_primary_source.json` each, same ingester.

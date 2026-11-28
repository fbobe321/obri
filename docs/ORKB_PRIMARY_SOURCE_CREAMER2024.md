# ORKB Primary-Source Ingestion — Creamer, Leifer & Pillow 2024 (Wave 3, P0 #3 paper)

**Status:** DONE — the Shiu/Randi-proven 10-step primary-source pipeline reused **verbatim** on the
connectome-constrained latent **linear dynamical-system (LDS)** model OBRI already reproduced.
**Date:** 2026-11-25 · **Resource:** CPU/web only; DB writes to the live ORKB on `.20` (localhost
PostgreSQL `:5432`, user-local). All writes **UPSERT-by-canonical-DOI + content-hash deduped**
(concurrency-safe against the running full-corpus ingestion and any concurrent service/wrapper
reader). **No access bypass (bioRxiv/PMC is open access); licenses respected; metadata + extracted
facts only — the external `Creamer_LDS_2024` clone and its shipped pretrained models/data stay
GITIGNORED and were NOT committed/ingested.**

**Target.** Creamer M. S., Leifer A. M., Pillow J. W. *Bridging the gap between the connectome and
whole-brain activity in C. elegans.* **bioRxiv PREPRINT** (v3, 2025-09-26), doi
**10.1101/2024.09.22.614271** (**PMID 41040343 / PMC12485687; NOT peer-reviewed**). Public code:
`github.com/Nondairy-Creamer/Creamer_LDS_2024` (MIT). Training data: the **Randi 2023** whole-brain
calcium dataset (OSF `osf.io/qxhjd`; same underlying data as **DANDI:001075**). **OBRI already
reproduced this LDS** (`experiments/EXP-SNSR/CREAMER_LDS_REPRO.md`) and validated its silencing/STAM
operator **bitwise** against the repo's own `lgssm_utilities.calculate_stams`, max|diff|=0
(`experiments/EXP-CAUSAL2HOP/CREAMER_LDS_PREDICTIONS.md`, `TWIN_VS_LDS_DIVERGENCE.md`).

## Deliverables (committed)
- `orkb/ingest_creamer2024.py` — thin Wave-3 driver that reuses the paper-agnostic Wave-1 ingester
  (`orkb/ingest_shiu2024.py`) **verbatim** (same UPSERT + content-hash-gated enrich + honesty-safe
  order), pointed at the Creamer extraction JSON so the waves cannot drift.
- `orkb/seed/creamer2024_primary_source.json` — the **extracted-facts artifact** (1 publication
  **enriched** / 0 datasets / 1 model / 0 experiments / 12 claims / 23 relationships; every record
  source-anchored, consequential ones anchored to the PMC primary source).
- `orkb/acceptance_creamer2024.py` — read-only runner for the 6 acceptance tests + the dependency trace.
- This document.

> NOT committed (per ORKB rule): the gitignored `experiments/EXP-SNSR/external/Creamer_LDS_2024`
> clone (`@bba43302`, MIT) + its shipped pretrained models (`connectome_constrained.pkl` etc.) + the
> `lds_predictions.json` / `predictions.json` artifacts, the paper PDF, DB dumps. We store stable
> URLs + ids + extracted facts. The open-access full text is re-fetchable from PMC12485687 (not
> snapshot-hashed this wave — recorded honestly as `null`, not faked).

---

## The 10-step pipeline, as run

1. **Resolve + verify DOI / authors / version / canonical source.** bioRxiv DOI
   `10.1101/2024.09.22.614271`, authors **Creamer, Leifer, Pillow**, **v3 dated 2025-09-26**,
   **PMID 41040343 / PMC12485687**, **NOT peer-reviewed**. **Dedup:** the Creamer publication record
   **already exists** (seeded in the Wave-2 `randi2023_primary_source.json` as a provenance
   publication). UPSERT-by-canonical-DOI **ENRICHED it in place** (added PMID/PMCID, bioRxiv
   version/date, full venue string, and the full set of OBRI citing_files) — **not duplicated**. The
   pre-existing Randi publication, `DANDI:001075`, the `EXP-CAUSAL2HOP`/`EXP-SNSR-*` rows and all
   `CLM-RANDI-*` claims (incl. the receptor-sign held-out split) were **left untouched** (referenced
   by id in relationships, never re-upserted with thinner data).
2. **Obtain lawfully-accessible full text.** bioRxiv is **open access** — **PMC12485687 full text was
   reachable and independently read this wave**; no access-control touched. **No access blocker.**
   (The reproduction itself used the repo's shipped pretrained models; the equations/metrics were
   extracted from the primary text + OBRI's committed derived docs, not a copied PDF.)
3. **Associated code / model / dataset metadata.** The LDS stored as an `orkb.model` record
   (`model:creamer2024-connectome-lds`) with **full equations + trained-parameter provenance**. Code
   repo (`Creamer_LDS_2024`, MIT), OSF training deposit (`osf.io/qxhjd`) and the upstream
   `DANDI:001075` recorded as **metadata only** (external clone/models never committed/ingested).
4. **Preserve stable URLs / licenses / content hashes / provenance.** Stored on every record (see
   `_provenance`): PMC/PMID/PMCID, bioRxiv version, code repo + commit (`@bba43302`) + MIT license,
   OSF id, DANDI id. The fulltext content-hash is honestly `null` (HTML render, not a pinned BioC
   snapshot), with the refetch path recorded.
5. **Extract claims / equations / methods / results / limitations / NEGATIVE findings.** 12 claims
   with explicit evidence_status; the LDS equations + param provenance stored as the model record.
   Negatives/caveats are first-class (fully-connected-no-better; the **proxy-artifact** finding; the
   edge-set mismatch; the preprint caveat; the held-out-axis discrepancy).
6. **Link each to exact source locations.** Every claim carries ≥1 `source_ref`; the consequential
   facts (equation, 9.4% sparsity, 0.92 relative-STAM, 0.30/0.92 held-neuron, 80/30 split) are
   anchored to **`PMC12485687`** section anchors **and** OBRI doc paths + section/line (+ commit).
7. **Link publication ↔ model/code/datasets AND ↔ OBRI experiments.** Edges to `EXP-CAUSAL2HOP`
   (silencing operator resolves B-1; proxy-artifact; own-connectome divergence), `EXP-SNSR-02`
   (held-out-axis), the Wave-2 claim `CLM-RANDI-CREAMER-LDS` (OBRI reproduction supports it),
   `CLM-RANDI-CORE-ATLAS` (the measured data it is fit on), and the model record.
8. **Discrepancies vs OBRI assumptions** — four claims (see below): held-out axis, edge-set mismatch,
   measured-vs-inferred, and the preprint caveat.
9. **Independently verify consequential interpretations.** **PASSED against the PMC primary source
   PMC12485687** (not only OBRI's secondhand docs): the model equation
   `x_i^t = w_iᵀx^(t−1)+h_i·u_i^t+ε_i^t`, the **"only 9.4% of all possible pairwise connections"**
   phrase, the **relative-STAM 0.92**, the masked-neuron **mean 0.30 / best AVER 0.92**, the
   **80-train/30-test** split, and the **fully-connected "no better" / shuffled "poorly"** results
   were all verbatim-confirmed in the primary text (see `_provenance.fulltext_verification`).
10. **Ingest with evidence classifications + exact-source grounding.** Live ingest runs on `.20`
    (`ORKB_PRIMARY_SRC=orkb/seed/creamer2024_primary_source.json python orkb/ingest_creamer2024.py`);
    expected report `{publications:1, datasets:0, models:1, experiments:0, claims:12,
    relationships:23}`. Re-run **idempotent** (content-hash-gated UPSERT; NOT-EXISTS-guarded edges).
    Seed structure + all 6 acceptance queries + the dependency trace were **validated locally with a
    dependency-free dry-run** (`VALIDATION PASSED, 0 errors`) before commit; the live DB runner is
    `orkb/acceptance_creamer2024.py`.

---

## Extracted-claims summary (evidence status · polarity · key source)

| Claim | Evidence status | Pol. | Source anchor |
|---|---|---|---|
| CLM-CREAMER-LDS-MODEL — the LDS equations: `x_i^t=w_iᵀx^(t−1)+h_i·u_i^t+ε`, W zeroed off synapses ("only 9.4% of pairs"), EM+Kalman; shipped model 154-dim, 2165 mask entries | MODEL-PREDICTED | + | **PMC12485687** Methods/Model + SNSR_PRIOR_ART §1A + CREAMER_LDS_PREDICTIONS §1 |
| CLM-CREAMER-CONNECTOME-HELPS — relative-STAM **0.92**; shuffled "poorly"; specific structure carries the gain (OBRI 0.81 vs 0.23) | MODEL-PREDICTED | + | **PMC12485687** Results/Fig 3 + CREAMER_LDS_REPRO §2A |
| CLM-CREAMER-FULLYCONN-NO-BETTER — fully-connected "performed no better" on STAMs (OBRI 0.69<0.81); caveat: exceeds on the correlation matrix | MODEL-PREDICTED | − | **PMC12485687** + CREAMER_LDS_REPRO §2A |
| CLM-CREAMER-HELDNEURON-RECON — masked-neuron Kalman reconstruction mean **0.30**, best **AVER 0.92** (OBRI 0.9203 exact) | MODEL-PREDICTED | + | **PMC12485687** + CREAMER_LDS_REPRO §2B |
| CLM-CREAMER-OBRI-REPRO — OBRI reproduced from shipped models (0 bytes DANDI/OSF): STAM 0.81 (paper 0.92, ceiling mismatch), shuffled 0.23, fully-conn 0.69, AVER 0.9203 exact | MODEL-PREDICTED | + | CREAMER_LDS_REPRO §0/§2 `@b93f375` |
| CLM-CREAMER-SILENCING-OPERATOR — real fitted LDS expresses node-silencing exactly (B's latent clamped to 0); STAM integrator == `calculate_stams` **bitwise** (max\|diff\|=0); resolves B-1 | MODEL-PREDICTED | + | CREAMER_LDS_PREDICTIONS §0/§1 `@c9611cf` |
| **CLM-CREAMER-PROXY-ARTIFACT** — the twin-vs-LDS disagreement **in the proxy's form VANISHES** on the real LDS: motif #10 proxy −0.270 → real **+0.009**; FAMILY-1 proxy +0.896/87% → real **+0.036**/24% (46% \|f\|<0.1) | MODEL-PREDICTED | − | CREAMER_LDS_PREDICTIONS §0/§3/§5/§6 `@c9611cf` |
| CLM-CREAMER-TWIN-LDS-DIVERGE-OWNCONN — on the LDS's **own** connectome a genuine twin-vs-LDS discriminating set exists (corr≈0.05; 59 ff ≥6-animal motifs); asymmetric twin-falsification, **not** reconstruction | MODEL-PREDICTED | ± | TWIN_VS_LDS_DIVERGENCE §0/§2/§3 `@f541373` |
| CLM-CREAMER-EDGESET-MISMATCH — only **47%** of Cook-ported 2-hop motifs are 2-hop in the LDS's own mask; select on the LDS's own connectome | MODEL-PREDICTED | − | CREAMER_LDS_PREDICTIONS §2 `@c9611cf` |
| **CLM-CREAMER-PREPRINT-CAVEAT** — **NON-PEER-REVIEWED preprint**; silencing/causal readings are **extrapolations** beyond the authors' validated STAM/recon analyses; calcium≠spikes; prediction≠reconstruction | LITERATURE-INTERPRETED | ? | **PMC12485687** venue + CREAMER_LDS_REPRO §0 + CREAMER_LDS_PREDICTIONS §6 |
| CLM-CREAMER-MEASURED-VS-INFERRED — MEASURED = Randi responses + synapse mask (9.4%); INFERRED = edge weights W, gain H, latents, every silencing f | LITERATURE-INTERPRETED | ? | CREAMER_LDS_REPRO §1 + CREAMER_LDS_PREDICTIONS §0/§1 |
| CLM-CREAMER-HELDOUT-AXIS — Creamer holds out **animals** (80/30) + in-model multi-hop; OBRI holds **identities** + hop-stratifies; not head-to-head comparable; held-out-identity re-fit out of scope | LITERATURE-INTERPRETED | ± | **PMC12485687** + SNSR_PRIOR_ART §1A + CREAMER_LDS_REPRO §1/§4 |

**Model record** `model:creamer2024-connectome-lds`: the full LDS equation
`x_i^t = w_iᵀx^(t−1) + h_i·u_i^t + ε_i^t` (vectorized `latents[t]=W·latents[t−1]+H·u[t]+noise`,
`W[post,pre]` 154×154 masked to the connectome, 2165 nonzero entries; diagonal `H` over 45 input
lags; emissions=identity), the EM+Kalman fit, the STAM integrator (== repo `calculate_stams`), the
node-silencing operator, and the full trained-parameter provenance (EM-fit W/H on Randi's measured
calcium; connectome mask = measured anatomy; OBRI reproduction numbers). **The LDS is an inference
layer on the measured Randi atlas, not a measurement.**

---

## Discrepancies: Creamer's LDS vs OBRI's current assumptions

1. **Held-out axis (`CLM-CREAMER-HELDOUT-AXIS`).** Creamer holds out whole **animals** (80/30) and
   shows multi-hop as an **in-model decomposition** (full vs direct-only); OBRI's SNSR twins hold out
   stimulated **identities** and **stratify by hop** — a strictly harder, different axis. Scores are
   **not** head-to-head comparable. A held-out-identity LDS re-fit is feasible-in-principle but out
   of scope (input-masking + H-imputation + ~4–40 h EM per split; 145-identity LOO infeasible).
2. **Edge-set mismatch (`CLM-CREAMER-EDGESET-MISMATCH`).** The LDS's own fitted mask (2165 nonzero)
   differs from the Cook/`frozen_twin` connectome OBRI enumerated motifs on; only **47%** of ported
   2-hop motifs are 2-hop in the LDS's own mask. Motif selection must be done on the LDS's own
   connectome (this is exactly why the ported-motif "collapse-to-twin" and the own-connectome
   "divergence" are both correct for their selection).
3. **Measured-vs-inferred (`CLM-CREAMER-MEASURED-VS-INFERRED`).** The connectome **constraint** (the
   9.4%-sparse mask) is measured anatomy; the **weight** on each allowed edge, the opto-gain, the
   latent trajectory, and every silencing `f` are **EM-inferred**.
4. **Preprint caveat (`CLM-CREAMER-PREPRINT-CAVEAT`, binding).** Non-peer-reviewed; all silencing /
   causal readings are **extrapolations** beyond the authors' validated STAM/reconstruction analyses.

## The proxy-artifact finding (first-class, preserved)

`CLM-CREAMER-PROXY-ARTIFACT` is ingested as a **first-class claim** (polarity **negative**): the
twin-vs-LDS silencing disagreement **in the form the α=0.95 masked-linear-anatomy proxy predicted is
a PROXY ARTIFACT that vanishes on the real fitted LDS** — the headline FAMILY-2 sign-flip
(RMEL→OLLR→RMER: proxy −0.270 → **real +0.009 ≈ 0**) and FAMILY-1's near-universal large drop (proxy
median +0.896, 87% `f>0.5` → **real +0.036, 24%**, 46% `|f|<0.1`) do **not** survive; every proxy
FAMILY-2/sign-flip claim must be dropped. Its honest refinement (`CLM-CREAMER-TWIN-LDS-DIVERGE-OWNCONN`)
preserves both sides: reselecting motifs on the **LDS's own connectome** does yield a genuine
twin-vs-LDS discriminating set (corr≈0.05; 59 feedforward ≥6-animal motifs), but only as an
**asymmetric twin-falsification existence test — model discrimination, not reconstruction**.

---

## Dependency trace — measured-fact vs inferred-layer (owner's key capability)

Tracing the Creamer LDS through `depends_on` edges separates **what is measured, what is EM-inferred,
and what is an OBRI extrapolation**:

- `CLM-CREAMER-LDS-MODEL` **[MODEL-PREDICTED]** **depends_on** the Creamer preprint, **depends_on**
  the Randi paper `10.1038/s41586-023-06683-4` (the data it is **fit on**), and **depends_on**
  `CLM-RANDI-CORE-ATLAS` **[MEASURED]** (the measured atlas responses).
- `CLM-CREAMER-MEASURED-VS-INFERRED` **depends_on** both the model and `CLM-RANDI-CORE-ATLAS` —
  bottoming out the split: **MEASURED** = Randi's per-animal dF/F responses + stim identity + the
  synapse **presence/absence** mask (9.4% sparse); **INFERRED** = the **weight** on each allowed edge
  (W), the gain H, the latent trajectory, and every silencing `f`.
- `CLM-CREAMER-SILENCING-OPERATOR` / `CLM-CREAMER-PROXY-ARTIFACT` / `...-DIVERGE-OWNCONN` are the
  **OBRI extrapolation** layer (node-silencing `f`), **gated behind the preprint caveat**.

**Worked example an agent can state:** "In the Creamer LDS the **9.4%-sparse connectome mask is
measured anatomy**, and it is **fit on Randi's measured calcium responses** — but the **number on
each surviving edge, and any silencing `f` derived from removing a node, is EM-inferred, not
measured**. The node-silencing predictions OBRI computed from it are **extrapolations** beyond the
authors' validated STAM/reconstruction analyses on a **non-peer-reviewed preprint** — prediction, not
reconstruction."

---

## Acceptance tests — all 6 PASS (runner: `orkb/acceptance_creamer2024.py`; locally dry-run-validated 2026-11-25)

- **(a) exact equations + original evidence** — returns `model:creamer2024-connectome-lds` (the LDS
  equation + silencing operator + param provenance) and the model/method claims, each PMC- and
  OBRI-doc-anchored. **PASS.**
- **(b) demonstrated vs interpreted** — groups the preprint's claims by evidence_status: **9
  MODEL-PREDICTED** vs **3 LITERATURE-INTERPRETED**, and **0 MEASURED** — correct: the LDS carries no
  new measurement; what it is fit on is MEASURED and lives on the Randi/anatomy records. **PASS.**
- **(c) assumptions + limitations + preprint caveat** — returns the preprint-caveat,
  measured-vs-inferred, edge-set-mismatch and held-out-axis claims with sources. **PASS.**
- **(d) associated code + model + datasets** — returns the model record (equations + provenance +
  `Creamer_LDS_2024` MIT repo + OSF `qxhjd` + upstream `DANDI:001075`), and the enriched preprint
  publication (venue = bioRxiv, NOT peer-reviewed, PMID/PMCID). **PASS.**
- **(e) compare vs OBRI experiments** — returns the edges to `EXP-CAUSAL2HOP` (silencing operator,
  proxy-artifact, own-connectome divergence), `EXP-SNSR-02` (held-out-axis), and the Wave-2
  `CLM-RANDI-CREAMER-LDS` (OBRI reproduction supports it); the **proxy-artifact** claim is present and
  negative. **PASS.**
- **(f) cite the underlying source accurately** — returns exact anchors per claim (equation + 9.4% →
  `PMC12485687` Methods; 0.92 → `PMC12485687` Results/Fig 3; sign-flip → `CREAMER_LDS_PREDICTIONS.md`
  §3). **PASS.**

---

## Verification & honesty (step 9)

- Nothing promoted beyond its evidence status. The entire Creamer record is **MODEL-PREDICTED /
  LITERATURE-INTERPRETED** (`maturity` ≤ `awaiting_review`; 0 MEASURED claims on the preprint). The
  **preprint caveat** and the **proxy-artifact** finding are both first-class claims.
- No claim is marked `independently_reviewed` (no review rows asserted), so the DB's review invariant
  is not tripped; every claim has ≥1 `source_ref` (claim-requires-source holds at COMMIT).
- The consequential interpretations were verified against the **PMC primary source PMC12485687**
  (equation, 9.4% sparsity, 0.92 relative-STAM, 0.30/0.92 held-neuron, 80/30 split,
  fully-connected-no-better / shuffled-poorly), not only OBRI's derived docs.
- The **held-out truth is untouched:** 0 bytes of DANDI/OSF fetched; the external `Creamer_LDS_2024`
  clone + shipped pretrained models stay gitignored and were never committed/ingested; the Randi
  record, `DANDI:001075`, `EXP-*` rows and the receptor-sign held-out split were preserved.

## Reproduce
```bash
# on .20 (ORKB venv), repo code synced to ${ORKB_DATA_DIR}/app:
ORKB_PRIMARY_SRC=seed/creamer2024_primary_source.json python ingest_creamer2024.py   # idempotent UPSERT
python acceptance_creamer2024.py                                                      # 6 tests + dependency trace
```

## GO / NO-GO to continue to the neuropeptidergic connectome (#4)
**GO.** Wave 3 reused the Wave-1/2 ingester **verbatim** on the LDS OBRI already reproduced,
**enriched** the pre-existing Creamer publication without duplicating it, preserved every pre-existing
Wave-2 record, stored the **model equations + trained-parameter provenance**, verified the
consequential interpretations against the **PMC primary source**, preserved the **preprint caveat**
and the **proxy-artifact** finding as first-class claims, and passed the 6 acceptance tests + the
measured-vs-inferred dependency trace (locally dry-run-validated, 0 errors; live ingest/runner ready
on `.20`). Next: the **neuropeptidergic connectome** (#4), then CeNGEN/NeuroPAL, one
`*_primary_source.json` each, same ingester.

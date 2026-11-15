# DAVIDSON_HANDLER_DATA_SEARCH — targeted public-data re-verification (PRD v2.1 §5, P0)

**Date:** 2026-11-13 · **Owner:** data-discovery agent · **Scope:** exhaustive public-channel
re-verification for the two highest-value fly-plasticity recordings — Davidson, Kaushik & Hige
2023 (*eNeuro*) and Handler et al. 2019 (*Cell*). **Mandate:** re-verify, do **not** inherit the
prior audit's verdict (`FLY_PLASTICITY_DATA.md`, commit 12b151c). No messages sent; no network
contact attempted; drafts remain drafts.

> **Headline (re-verified, honest):** Both datasets remain **request-only / NOT publicly
> retrievable** as of 2026-11-13. Exhaustive re-search of journal source-data, PMC/EuropePMC
> supplementary, Dryad, Zenodo, figshare, GEO, OSF, BioStudies, DataCite (incl. related-identifier
> and author queries), UNC CDR, the Hige and Ruta lab sites, and Google Dataset Search found **no
> raw/source deposit for either paper**. The prior audit's conclusion is **confirmed, not
> inherited** — with two new, materially useful facts: (1) the **Handler Lead Contact is named**
> (Vanessa Ruta, ruta@rockefeller.edu — resolves a README gap), and (2) the **Hige lab now
> publishes per-figure raw data on Zenodo for a *newer* paper**, so a direct request to Hige for
> Davidson 2023 has a demonstrated-willing recipient.

Verification tooling: `WebSearch`/`WebFetch` for journal + lab pages; `.venv/bin/python`
(urllib) against Dryad, Zenodo, figshare, GEO (NCBI eutils), BioStudies (EBI), OSF, DataCite, and
EuropePMC REST APIs. Nothing downloaded in bulk.

---

## 1. Davidson, Kaushik & Hige 2023 — *eNeuro* (PMC10616905; doi 10.1523/ENEURO.0275-23.2023)

**Verdict: NOT public — request-only. CONFIRMED by re-verification.**

Data-availability statement (verbatim, from eNeuro page + PMC10616905):
*"All data generated in this work will be shared on reasonable request to the corresponding
author."* The paper explicitly notes the raw imaging data are too large to post as supplementary.
Corresponding author: **Toshihide Hige**, Dept. of Biology, UNC Chapel Hill.

### Per-channel search record
| Channel | URL / API | Result | Date |
|---|---|---|---|
| eNeuro article | eneuro.org/content/10/10/ENEURO.0275-23.2023 | On-request statement; Extended Data = 3 EPS **plot** files (Fig 2-1, 5-1, 6-1); no source tables | 2026-11-13 |
| PMC full text | pmc.ncbi.nlm.nih.gov/articles/PMC10616905 | Confirms statement; Extended Data Figs 2-1 (4.6 MB), 5-1 (2 MB), 6-1 (3 MB) all **EPS**; no code-accessibility; no accession/DOI | 2026-11-13 |
| EuropePMC dataLinks | ebi.ac.uk/europepmc REST PMC10616905/datalinks | Only **Altmetric** + **FlyBase** categories — **no** data-repository link | 2026-11-13 |
| Dryad | api/v2/search (`Davidson Hige bouton`, `Hige mushroom body calcium`) | **0 results** | 2026-11-13 |
| Zenodo | api/records (`Davidson Hige bouton calcium`) | No matching deposit (only generic bouton-modeling records) | 2026-11-13 |
| figshare | api/v2/articles/search (`Davidson Hige mushroom body`, `Hige bouton calcium plasticity`) | **0 results** | 2026-11-13 |
| GEO | eutils esearch db=gds (`Davidson Hige Drosophila bouton`) | **count 0** | 2026-11-13 |
| OSF | api.osf.io nodes title-filter | **total 0** | 2026-11-13 |
| BioStudies | ebi.ac.uk/biostudies (`Davidson Hige mushroom body bouton`) | No independent dataset (hits are unrelated PMC auto-imports) | 2026-11-13 |
| DataCite — related-ID | api.datacite.org `relatedIdentifier:"10.1523/ENEURO.0275-23.2023"` | **total 0** (no dataset cites the article DOI) | 2026-11-13 |
| DataCite — author | api.datacite.org `creators.name:Hige AND Drosophila` | 8 records; **none for Davidson 2023**. *Notable:* Hige-lab **per-figure raw data on Zenodo** exists for a *newer* pumilio paper (10.5281/zenodo.18836684/…685) — lab does deposit raw data now | 2026-11-13 |
| Hige lab site | higelab.org | Lists the paper with a DOI link only; **no** data/resources page, GitHub, Zenodo, Dryad, or OSF link | 2026-11-13 |
| Google Dataset Search (via web) | web search for source data / Zenodo / figshare / OSF | No public deposit; search surfaces only the article itself | 2026-11-13 |

### Can it distinguish our mechanism? (PL13 — is synaptic weight the SAME quantity as the sign-setting magnitude?)
**Yes — if obtained raw.** Davidson's design is the natural PL13 decider: individual γ5 (and β′2)
boutons are **partitioned by initial response strength**, and that magnitude **sets the sign**
(strong → depress, weak → potentiate), while **Ca²⁺ ≠ ACh release** (measured with separate
sensors). The decisive raw object is a **per-bouton table pairing, for the same bouton: (i) the
baseline/initial response amplitude (the candidate "weight"), (ii) the ACh3.0 release magnitude
(the actual synaptic-output weight), and (iii) the signed plasticity outcome** across the paired /
odor-only / reversal / genetic-control conditions (N≈263 paired, 222 odor-only boutons). If the
sign-setting variable co-varies bouton-by-bouton with the release-weight, weight and
sign-magnitude are one quantity (PL13 collapses to a single state variable); if the sign tracks
Ca²⁺ while release diverges, they are **distinct** quantities — which is exactly what the public
figures *suggest* but cannot establish at the single-bouton level.
- **Available conditions:** paired, odor-only, reversal, genetic control; compartments γ5, β′2
  (controls γ4/γ2/γ1pedc). DANs PAM (VT-006202-LexA), PPL1 (VT-45661-LexA).
- **Remaining access requirement:** direct request to **T. Hige** for the per-bouton Ca²⁺ + ACh3.0
  time series / summary-per-bouton table. Public figures give only the population scatter (summary,
  §13-risky to use as a held-out target).

---

## 2. Handler et al. 2019 — *Cell* 178(1):60–75.e19 (PMC9012144; PMID 31230716)

**Verdict: NOT public — request-only to the Lead Contact. CONFIRMED by re-verification.**

Data/Code statement (prior-audit verbatim; wording not independently re-confirmable because the
exact Resource-Availability sentence sits past the free HTML section, but the two load-bearing
facts below are confirmed): *"Customized MATLAB and Python scripts, C software, CAD files, and data
in this paper are available upon request to the Lead Contact."*
**Lead Contact — RESOLVED:** **Vanessa Ruta** (ruta@rockefeller.edu), The Rockefeller University —
confirmed verbatim from the STAR Methods "Contact for Reagent and Resource Sharing" via PMC9012144.

### Per-channel search record
| Channel | URL / API | Result | Date |
|---|---|---|---|
| PMC (NIH author ms) | pmc.ncbi.nlm.nih.gov/articles/PMC9012144 | Free HTML (NIHMS1739428); Lead Contact = **Vanessa Ruta (ruta@rockefeller.edu)**; no repository/accession in the visible text | 2026-11-13 |
| Public supplementary | BioStudies S-EPMC9012144 file list | **8 supplemental figure PDFs + 3 .mov videos only** (NIHMS supplement) — **no source-data tables, no raw timing/delay curves** | 2026-11-13 |
| EuropePMC dataLinks | REST PMC9012144/datalinks | Categories: Nucleotide Sequences, RRID, Altmetric, **BioStudies (= the paper's own supplemental PDFs/videos auto-import)**, FlyBase — **no** independent data deposit | 2026-11-13 |
| EuropePMC fullTextXML | REST PMC9012144/fullTextXML | **404** (paywalled; not open full text) | 2026-11-13 |
| Dryad | api/v2/search (`Handler dopamine mushroom body`, `Ruta mushroom body plasticity`) | **0 results** | 2026-11-13 |
| Zenodo | api/records (`Handler Ruta dopamine mushroom body`) | No matching deposit | 2026-11-13 |
| figshare | api/v2/articles/search (`Handler Ruta dopamine temporal`) | **0 results**. (A web hit linking figshare 13573475 / GitHub `qnano/smFISHlearning` belongs to a **different** paper — "Selective dendritic localization of mRNA in MBONs" — **not** Handler 2019; verified via the figshare title) | 2026-11-13 |
| GEO | eutils esearch db=gds (`Handler Ruta Drosophila mushroom body`) | **count 0** | 2026-11-13 |
| OSF | api.osf.io nodes title-filter | **total 0** | 2026-11-13 |
| BioStudies (independent) | api/v1/search | Top hit S-EPMC9012144 is the **EuropePMC auto-import of the article itself**, not a data deposit | 2026-11-13 |
| DataCite — related-ID | `relatedIdentifier:"10.1016/j.cell.2019.05.040"` | **total 0** | 2026-11-13 |
| DataCite — author | `creators.name:Ruta AND dopamine` | 2 records, both an unrelated figshare schizophrenia collection — **none** for Handler 2019 | 2026-11-13 |
| Ruta lab | web search / Simons Foundation profile | No public data portal / repository for the 2019 recordings | 2026-11-13 |

### Can it distinguish our mechanism? (PL10 E1 — STDP single kernel vs differential two-pathway)
**Yes — if obtained raw.** The decisive raw object is the **plasticity-sign-vs-(odor→DA delay)
curve recorded in DopR1 (dumb / dDA1) and DopR2 (Dop2R) mutant / knockdown backgrounds, each vs
wild-type** (the per-genotype per-delay imaging traces, not the summary dissociation). This is
exactly the E1 decider: a single-receptor loss that **abolishes one lobe** (curve goes monophasic
— DopR1-KO → potentiation only; DopR2-KO → depression only) ⇒ **two-pathway**; a loss that
**scales/flips the whole antisymmetric curve with both lobes intact** ⇒ **STDP single kernel**.
Handler et al. already manipulated DopR1/DopR2, so these raw per-genotype curves plausibly exist
in the lab's records.
- **Also valuable (E2/E3):** fine delay sampling near zero + graded receptor manipulation
  (hypomorph allelic series / graded RNAi) + DAN optogenetic-intensity sweeps — to test fwd:rev
  ratio invariance vs migration and crossing-shift vs DA amplitude.
- **Remaining access requirement:** request to **Lead Contact Vanessa Ruta** for the per-delay,
  per-genotype raw recordings. Public record = summary figures + 8 supplemental PDFs/3 videos only.

---

## Bottom line
Both targets are **request-only**; neither has a public raw/source deposit on any channel searched.
The prior audit is confirmed by independent re-verification (not inherited). Actionable upgrades
delivered to the correspondence: Handler Lead Contact resolved (Ruta); Yamada 2024 corresponding
author resolved (Hige — same as Davidson); Davidson/Handler draft asks sharpened to the exact
PL13 / PL10-E1 objects. No manifest added (no dataset found).

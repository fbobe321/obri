# OBRI scientific correspondence — DRAFT data-request letters

> **STATUS: DRAFTS ONLY — NOTHING HAS BEEN SENT.** These are draft letters prepared for the user
> to review, edit, and send personally. OBRI/this agent has no email or network capability and has
> not contacted, and must not contact, anyone. Replace the `[Name / affiliation]` signature
> placeholder before sending; do not place any email address in a header or payload.

**Date:** 2026-11-13 · **Basis:** `docs/research/FLY_PLASTICITY_DATA.md` (data-availability audit,
commit 12b151c), `PL03_YAMADA_PREDICTION.md`, `PL08_TIMING_SIGN.md`, `PL09_UNIFIED_RULE.md`,
`docs/PRD_v2.1_PLASTICITY.md`.

**Purpose:** request the specific RAW recordings OBRI needs to upgrade its currently
**summary-level** (figure/scalar-based) plasticity results to genuine raw-trace held-out tests.
Per the audit, **no raw/source data is publicly retrievable for any of the four papers.**

## Letters

| File | Recipient | Paper | Specific raw-data ask | Open question it would settle |
|---|---|---|---|---|
| `letter_davidson_hige.md` | Dr. Toshihide Hige (UNC) | Davidson, Kaushik & Hige 2023, *eNeuro* | **Per-bouton table** pairing, per bouton: initial response amplitude (candidate weight) + ACh3.0 release magnitude + signed plasticity outcome, γ5/β′2 (paired/odor-only/reversal/control; N≈263/222 boutons) | **PL13:** whether the sign-setting magnitude and the synaptic weight are the *same quantity* (sign co-varies with release-weight) or *distinct* (sign tracks Ca²⁺ while ACh release diverges) — resolvable only at single-bouton level |
| `letter_stahl_tomchik.md` | Dr. Seth M. Tomchik | Stahl et al. 2022, *eLife* | The per-compartment GRAB-ACh CS+:CS− release time series (appetitive/aversive/Caᵥ2.1-perturbation; N≈27/27/12) — **via releasing the non-public Dryad deposit** | Whether the rule reproduces the full γ1→γ5 sign gradient + appetitive↔aversive reversal, not just compartment means |
| `letter_handler.md` | Dr. Annie Handler + Lead Contact **Dr. Vanessa Ruta** (Rockefeller; ruta@rockefeller.edu) | Handler et al. 2019, *Cell* | Raw plasticity-sign-vs-(odor→DA delay) curves **per genotype**: DopR1 LOF (*dumb*/*dDA1*), DopR2 LOF (*Dop2R*), and WT; plus fine near-zero delay sampling + DAN opto-intensity sweeps | Discriminate **single STDP kernel** (receptor loss scales/flips whole antisymmetric curve, both lobes together) vs **differential two-pathway** (single-receptor loss abolishes exactly one lobe → monophasic) — the PL10 E1 decider; indistinguishable at summary level |
| `letter_yamada.md` | **Dr. Toshihide Hige** (corresponding author, UNC) + Dr. Daichi Yamada (first author) | Yamada et al. 2024, *J Physiol* | Per-cell whole-cell voltage-clamp EPSC + PPR recordings for each condition (DA+KC, forskolin+KC, BAY 41-2272+KC, cyclase-alone / KC-alone controls; N=5–7) | Upgrade the summary-level held-out LTP-PPR-direction prediction to a per-cell raw test; verify cyclase-alone leaves EPSC/PPR flat |

## Published data-sharing statements (as noted in each letter)
- **Davidson/Hige 2023:** "All data generated in this work will be shared on reasonable request to
  the corresponding author."
- **Stahl 2022:** advertises a Dryad deposit (**doi:10.5061/dryad.dfn2z353h**) that is **currently
  NOT public** (DOI/landing 404, download 401, zero published versions). The letter therefore asks
  the author/Dryad curator to **release/unlock the deposit** or share the data directly.
- **Handler 2019:** scripts and data "available upon request to the Lead Contact."
- **Yamada 2024:** "All original data generated in this work are fully available to be shared upon
  reasonable request to the corresponding author."

## Honesty guardrails applied to every letter
- OBRI's results are described as **summary-level / figure- or scalar-derived**, explicitly **not**
  raw-trace validated.
- No overstated claims: the Yamada LTP *sign* is noted as encoded biological input, not predicted
  de novo (only the held-out PPR *direction* is the genuine prediction); Stahl is framed as a target
  not yet tested (data blocked); Handler is framed as two mechanisms OBRI cannot yet distinguish.
- Collaborative, credit-respecting tone; co-authorship/acknowledgment offered.

## Open gaps / placeholders to resolve before sending
- **Handler Lead Contact name — RESOLVED (2026-11-13):** **Dr. Vanessa Ruta**, The Rockefeller
  University, **ruta@rockefeller.edu** — confirmed verbatim from the Handler 2019 STAR Methods
  "Contact for Reagent and Resource Sharing" via PMC9012144. Letter updated.
- **Yamada corresponding author — RESOLVED (2026-11-13):** the corresponding author of
  Yamada, Davidson & Hige 2024 is **Dr. Toshihide Hige** (UNC Chapel Hill) — the *same*
  corresponding author as Davidson, Kaushik & Hige 2023, confirmed via the Hige lab site and the
  J Physiol / UNC CDR records. Letter updated (addressed to Hige + first author Yamada).
- **Signature:** every letter ends with a `[Name / affiliation]` placeholder for the user to fill.

## Re-verification note (2026-11-13, PRD v2.1 §5 P0 data-discovery)
A targeted public-channel re-search (`docs/research/DAVIDSON_HANDLER_DATA_SEARCH.md`) **confirms**
that Davidson 2023 and Handler 2019 remain **request-only** — no raw/source deposit on Dryad,
Zenodo, figshare, GEO, OSF, BioStudies, DataCite (related-ID + author), UNC CDR, or the Hige/Ruta
lab sites. Handler's only public supplementary is 8 figure PDFs + 3 videos (no source data);
Davidson's Extended Data is 3 EPS plot files. A web result associating figshare 13573475 /
GitHub `qnano/smFISHlearning` with "Handler 2019" is a **mis-match** — those belong to a different
paper ("Selective dendritic localization of mRNA in MBONs"), not the 2019 Cell timing study.
*Encouraging signal:* the Hige lab now publishes per-figure raw data on Zenodo for a newer paper,
so a direct request to Hige for Davidson 2023 has a demonstrated-willing recipient.

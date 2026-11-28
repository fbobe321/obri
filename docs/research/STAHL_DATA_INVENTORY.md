# STAHL 2022 DATA INVENTORY — exhaustive public-availability audit (EXP-STAHL)

**Paper:** Stahl, Noyes, Boto, Botero, Broyles, Jing, Zeng, King, Li, Davis & Tomchik (2022),
"Associative learning drives longitudinally graded presynaptic plasticity of neurotransmitter
release along axonal compartments." *eLife* 11:e76712 · DOI 10.7554/eLife.76712 · PMID 35285796 ·
PMC8956283 · bioRxiv 2021.06.08.447536.
**Audit:** OBRI PRD v2.1 P0 data-acquisition · **Date:** 2026-11-14 (UTC) · **Owner:** data-acquisition agent (EXP-STAHL).
**Method:** direct API/HTTP probes via `.venv/bin/python` (urllib; bounded, streamed, **nothing downloaded**) + WebSearch/WebFetch. Reproducible: `experiments/EXP-STAHL/probe_channels.py` → `experiments/EXP-STAHL/stahl2022_inventory.json` (timestamped, machine-readable).

---

## VERDICT (honest bound)

> **No public raw or processed quantitative data exists for this paper on ANY channel.**
> The advertised Dryad deposit `doi:10.5061/dryad.dfn2z353h` is **registered-but-UNPUBLISHED**:
> Dryad shows **0 versions** and "Identifier cannot be viewed"; the DOI is **not findable at
> DataCite** and **404s at doi.org**; download is **401**. eLife attaches **zero per-figure
> source-data** files and **zero supplements** (only figure images + a transparent-reporting
> `.docx`). Zenodo / figshare / OSF / BioStudies / OpenAIRE / GEO / the Tomchik-lab site /
> GitHub: **no deposit**. EuropePMC does not even index the Dryad DOI as a data citation.
>
> **A biological-validation pipeline cannot ingest anything real for Stahl 2022 from the public
> record.** Plasticity/PL03 work stays **summary-blocked**: only compartment-mean ± SEM values
> *digitized from the published eLife figures* (article is CC-BY-4.0) are usable, and only as
> **summary-level targets** per PRD v2.1 §3. A genuine single-recording held-out test requires a
> successful data request to the corresponding author or Dryad curator.

This is a **valid, required deliverable**: it bounds exactly what Stahl 2022 can and cannot
support, and it refutes the paper's own "Raw data have been deposited to Dryad" statement with
primary evidence (the director's pre-check, independently confirmed).

---

## Per-channel results

| Channel | Probe | HTTP | Result |
|---|---|---|---|
| **Dryad** dataset | `/api/v2/datasets/<doi>` | 200 | `"Identifier cannot be viewed..."` (internal id **82163**) |
| **Dryad** versions | `/versions` | 200 | **count 0, total 0** — zero published versions |
| **Dryad** download | `/download` | 401 | `Unauthorized, must have current bearer token` |
| **Dryad** search | `?q=dfn2z353h` / title | 200 | 0 hits (not discoverable) |
| **Dryad** landing | `/stash/dataset/<doi>` | 404 | no human landing page |
| **DataCite** | `/dois/10.5061/dryad.dfn2z353h` | 404 | DOI **not registered/findable**; `?query=` → 0 |
| **doi.org** | resolve | 404 | DOI Not Found (handle unregistered) |
| **eLife API** | `articles/76712` | 200 | data-availability → **only the dead Dryad DOI**; **0 sourceData**, **0 supplements**; only `transrepform1-v2.docx` |
| **EuropePMC** | `MED/35285796/datalinks` | 200 | only funder DOIs + RRID + Altmetric/FlyBase — **no dataset**, Dryad DOI not indexed |
| **EBI BioStudies** | `S-EPMC8956283` / search | 404 / 200 | no record; search → unrelated literature mirrors |
| **Zenodo** | title search | 200 | no matching deposit |
| **figshare** | articles/search | 200 | `[]` |
| **OSF** | nodes filter[title] | 200 | `data:[]`, total 0 |
| **OpenAIRE** | datasets?doi / title | 200 | total 0 (aggregate: DataCite/Zenodo/repos) |
| **NCBI GEO** | esearch `35285796[PMID]` | 200 | none (out of scope for functional imaging; checked for completeness) |
| **Tomchik lab** | `tomchik.lab.uiowa.edu/publications` | — | PubMed/eLife links only; **no data/code/Dryad/GitHub** |
| **GitHub / Google Dataset Search** | WebSearch | — | no lab repo; discovery negative |

> ⚠️ A general web-search assistant asserted "the dataset is publicly available through Dryad."
> That is the assistant **parroting the paper's statement**, not a verified fact — the direct
> probes above (Dryad 0-versions, DataCite 404, doi.org 404) **refute it**. This is precisely the
> "don't assume raw recordings exist because the paper describes them" trap.

Full timestamped responses: `experiments/EXP-STAHL/stahl2022_inventory.json`.

---

## What the deposit *would* contain (from the paper — NOT available)

GRAB-ACh3.0 imaging of learning-induced **CS+:CS− acetylcholine-release** change across MB
longitudinal axonal compartments **γ1→γ5**. Appetitive conditioning: ~linear proximal→distal
gradient (potentiation γ1–γ3 → depression toward γ5); aversive conditioning **reverses the sign**
in mid compartments; potentiation requires the Caᵥ2.1 subunit **cacophony**; release changes
correlate with downstream **MBON** output. Approx N: appetitive ~27 flies, aversive ~27,
molecular/perturbation ~12.

## Exact measurements OBRI needs and cannot get (→ "unresolved measurements" deliverable)

1. Per-compartment GRAB-ACh **CS+:CS− release time series, γ1→γ5, appetitive** (per-fly, N~27).
2. Same for **aversive** (N~27) — to test the valence **sign-reversal**.
3. **cacophony / Caᵥ2.1** perturbation per-compartment release (N~12) — potentiation dependence.
4. Per-fly **MB-compartment ↔ MBON** output pairing (the action-selection link).

Only figure-level compartment **means ± SEM** are obtainable (digitization, CC-BY) — **summary
fidelity, not single recordings**.

## Retrieval path (if pursued)

- Email corresponding author **S.M. Tomchik** (`seth-tomchik@uiowa.edu`) for the deposit/raw traces (letter in `docs/correspondence/`, owned by the discovery agent).
- Query the **Dryad curator** about internal id **82163** (why 0 versions — stuck curation / withdrawn / embargo).
- If granted: raw data → gitignored `data/raw/stahl2022/` (**never committed**), record checksums + license, then build `projectv/living/stahl_loader.py`. **Not built now — no data to load.**

## Files (this deliverable)

- `experiments/EXP-STAHL/probe_channels.py` — reproducible multi-channel probe.
- `experiments/EXP-STAHL/stahl2022_inventory.json` — machine-readable, timestamped per-channel responses.
- `data-manifests/stahl2022_availability.yaml` — provenance manifest (verdict + per-channel evidence).
- `docs/research/STAHL_DATA_INVENTORY.md` — this document.
- `projectv/living/stahl_loader.py` — **intentionally not created** (no public data).

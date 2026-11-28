# NEURALINK AUDIT — Public-Research, Software & Data-Rights

**OBRI PRD v2.3 · Program A §3.2 (Neuralink-compatible functional reconstruction), priority #3.**
**Agent:** OBRI Agent A · **Date:** 2026-11-17 · **Type:** LITERATURE + SOFTWARE + DATA-RIGHTS audit.
**Evidence class:** `data_characterization` / rights-verification. **NOT modeling, NOT a download, NOT outreach.**

> **Honesty boundary (load-bearing).** This is an audit only. **No Neuralink collaboration or endorsement is
> implied.** **No dataset was downloaded, acquired, or committed. No access restriction was bypassed.** Where a
> downloadable community copy exists, its mere fetchability is treated as **NOT** conferring any right. Specific
> quantitative results from third-party papers are marked **PENDING** rather than fabricated.

---

## TL;DR verdicts

1. **Neuralink Compression Challenge dataset — NOT USABLE by OBRI. Hard blocker.**
   - The **official source is OFFLINE**: `content.neuralink.com/compression-challenge/{data.zip,README.html}`
     now returns **HTTP 404 (AmazonS3 NoSuchKey)**, verified 2026-11-17. It was live through ~Aug/Sep 2025
     (last Wayback 200: data.zip 2025-08-04, README 2025-09-01).
   - **No license. Redistribution prohibited.** The data carried **no license file and no data-use terms**; as a
     `content.neuralink.com` asset it falls under the **Neuralink Website Terms of Use** — proprietary,
     copyright-protected, *personal non-commercial use only*, with reproduction/distribution/republishing
     **expressly forbidden**. Community mirrors (DovRine `data.zip`, Kaggle "Unknown" license, etc.) are
     **unauthorized**.
   - **Metadata cannot support biological interpretation.** The released artifact is a bag of **UUID-named,
     single-channel, ~5 s WAV snippets** with **no channel identity, geometry, timestamps, behavioral labels,
     or spike-sorting** — a compression benchmark, not a functional-reconstruction dataset.
2. **Neuralink Datarepo — software only (Apache-2.0), contains NO neural data. Potentially useful to OBRI for
   dataset ORGANIZATION; evaluate, don't rush to adopt.**
3. **Decoder/BCI methods literature — rich and directly relevant to OBRI NL01–NL03**, especially cross-session
   **latent-alignment** methods that target the exact failure OBRI measured (week-apart decoder transfer going
   negative). Citations below are **verified** (arXiv Atom / Crossref); numbers are **PENDING** full-text.

---

## 1. Neuralink Compression Challenge — provenance + rights verdict

### 1.1 What it is (verified)
Neuralink launched a public **lossless-compression** challenge (~Apr/May 2024). To seed it, they released **"one
hour of raw electrode recordings from a Neuralink implant"** — an **N1 implant in the motor cortex of a
non-human primate (monkey), recorded while playing a video game.** The README states the implant produces
**~200 Mbps from 1024 electrodes @ 20 kHz, 10-bit**, transmits ~1 Mbps wirelessly, hence the **>200×** real-time
(<1 ms), low-power (<10 mW) compression target. The ask: build `./encode`/`./decode` that pass `eval.sh`; email
`compression@neuralink.com`. *(README text verified verbatim; reproduced in the DovRine mirror's `readme.md` and
consistent across independent community sources.)*

> **The "~1024-channel, 20 kHz, ~1 hr" lead — VERIFIED but with a critical caveat.** That is the **implant/source
> spec** as stated in the README. The **distributed artifact is different**: **uncompressed MONOCHANNEL WAV
> files, ~5 s each, ~193 KB/file, UUID filenames, ~143 MB uncompressed** (zip ~48–65 MB). The 1024-channel array
> structure, channel identity, and electrode geometry are **not preserved** in the released files.

### 1.2 Is the ORIGINAL dataset still accessible, and from what official source?
**No.** Official source `https://content.neuralink.com/compression-challenge/data.zip` (and `README.html`) return
**HTTP 404 — NoSuchKey** (AmazonS3 via CloudFront), verified today by HEAD/text fetch (no download). Wayback CDX
shows it was live from 2024-05 through at least 2025-08/09, then removed. **There is no longer an authoritative
origin** from which to acquire the data or to verify any copy's authenticity.

### 1.3 Do third-party mirrors contain authentic data?
Mirrors **do contain data**, but authenticity is **unverifiable** and redistribution is **unauthorized**:
- **`github.com/DovRine/neuralink-compression-challenge`** — **default branch `main`** (this resolves the earlier
  OBRI 404-on-`master`: there is **no `master` branch**). Root contains a committed **`data.zip` (65,414,611
  bytes)** plus Go solution code. **No LICENSE** (GitHub `license: null`). Pushed 2024-05-29.
- **Kaggle** `kepler296b/neuralink-compression-challenge` — license listed **"Unknown."**
- Other repos (efwoods, nikolaydubina, neurotech-berkeley, …) host or reference the data, or **decline to publish
  it citing uncertain licensing.**

These copies are **plausibly faithful** to the official `data.zip`, but with the official reference offline there
is **no checksum to verify against**, and **we did not download any mirror** (rights discipline). Treat all as
**unverified and unauthorized**.

### 1.4 License + redistribution permissions — THE KEY QUESTION
- **Dataset license: NONE.** No license file; the README grants **no data license** (it solicits algorithms).
- **Governing terms: Neuralink Website Terms of Use** (`neuralink.com/terms-of-use/`, fetched): *"The Website and
  its entire contents … are owned by Neuralink … protected by … copyright …"*; *"personal, non-commercial use
  only"*; *"You must not reproduce, publish, distribute, modify, create derivative works of … republish,
  download, store or transmit any of the material …"* except one personal copy; *"must not … use for any
  commercial purposes."*
- **Redistribution permission: NOT GRANTED / PROHIBITED.** OBRI has **no right** to redistribute, host, or
  incorporate this data into a public artifact.

### 1.5 Do the metadata permit biological interpretation?
**No.** The artifact has **no channel/electrode identity, no array geometry, no absolute timestamps, no
behavioral/kinematic labels, no task alignment, no spike-sorting ground truth, no subject metadata.** It cannot
support multi-session/longitudinal analysis (NL03), channel-structured reconstruction (NL02), or behavior-linked
representation (NL01). It is a **compression corpus**, not a functional dataset.

### 1.6 Blocker record (per PRD rights discipline — recorded, NOT worked around)
**BLOCKER.** (a) No redistribution license + restrictive proprietary ToU; (b) authoritative source **offline**
(404) → cannot re-acquire from origin nor verify mirror authenticity; (c) metadata stripped → no biological or
decoding interpretation; (d) purpose-built for compression benchmarking. **Do not acquire or use.** OBRI already
holds a **superior, authorized** substrate for Program A (see §4).

---

## 2. Neuralink Datarepo — software assessment

**Repo:** `github.com/neuralinkcorp/datarepo` · **License: Apache-2.0** (`LICENSE.md`: "Copyright 2025 Neuralink
Corp. Licensed under the Apache License, Version 2.0"; GitHub shows `NOASSERTION` only due to the prepended
copyright header) · **Python** · 208★ · created 2025-05-22 · actively maintained (pushed 2026-11-03).

**What it is:** an open-source **data-catalog** library — declarative **"catalog-as-code"** that federates
disparate data sources behind **one query interface**, generating a **web UI**, a **stateless API server**, and a
**Python SDK**. Built on **Rust-native** libraries (**Polars, Apache DataFusion, Delta-rs**). Neuralink uses the
catalog in production and open-sourced it to help the data-engineering/biotech community.

**Does it contain neural recordings? NO** (confirmed, per PRD caution). It is explicitly "a tool for users to
manage **their own** data and **not a release of any Neuralink data**." The repo tree is `src/`, `docs/`,
`test/` — code only.

**Useful for ORGANIZING OBRI's datasets?** **Potentially yes.** Apache-2.0 permits OBRI use/modification.
Catalog-as-code + a uniform query layer over heterogeneous sources (**MICrONS, BrainGate/Dryad, Zenodo NHP,
DANDI, OpenNeuro**) matches OBRI's provenance-tracking needs (the PRD §"Data acquisition & provenance" per-dataset
record). **Caveat:** it adds a Rust-backed dependency stack versus OBRI's current lightweight per-dataset **YAML
manifests** (e.g. `data-manifests/odoherty_makin_nhp.yaml`). **Recommendation: evaluate, don't rush to adopt** —
justified only if OBRI's dataset count/heterogeneity grows enough to outweigh the added dependency weight.

---

## 3. Decoder / BCI methods review (verified citations; numbers PENDING)

All citations verified via **arXiv Atom API** and **Crossref** (titles/venues/authors/years). Per the no-fabrication
rule, **specific numerical results are marked PENDING** full-text extraction; methods are summarized from
abstracts/titles.

| # | Work | ID (verified) | Theme | OBRI link |
|---|------|---------------|-------|-----------|
| 1 | **POYO** — Azabou et al., *A Unified, Scalable Framework for Neural Population Decoding*, NeurIPS 2023 | arXiv **2310.16046** | per-spike tokenized transformer; multi-session/subject pretraining; variable channel sets | NL01/NL02/NL03 |
| 2 | **NDT** — Ye & Pandarinath, *Representation learning … Neural Data Transformers*, 2021 | arXiv **2108.01210** | self-supervised masked spike modeling | NL01 |
| 3 | **NDT2** — Ye, Collinger, Wehbe, Gaunt, *Multi-context Pretraining for Neural Spiking*, NeurIPS 2023 | bioRxiv **10.1101/2023.09.18.558113** · code `joel99/context_general_bci` | multi-context (session/subject/task) pretraining | NL02/NL03 |
| 4 | **LFADS** — Pandarinath et al., Nat Methods 2018 | DOI **10.1038/s41592-018-0109-9** | sequential VAE latent dynamics | NL01 |
| 5 | **Degenhart et al.**, *Stabilization of a BCI via alignment of low-D spaces*, Nat Biomed Eng 2020 | DOI **10.1038/s41551-020-0542-9** | unsupervised latent-subspace alignment across days | **NL03 (direct)** |
| 6 | **NoMAD** — Karpowicz et al., *Stabilizing BCIs through alignment of latent dynamics*, Nat Commun 2025 | DOI **10.1038/s41467-025-59652-y** (bioRxiv 10.1101/2022.04.06.487388) | nonlinear manifold alignment of latent dynamics | **NL03 (direct)** |
| 7 | **Jude et al.**, *Robust alignment of cross-session recordings … via unsupervised domain adaptation*, 2022 | arXiv **2202.06159** | behaviour-conditioned adversarial domain adaptation | NL03 |
| 8 | **Jude et al.**, *… consistent neuron ensembles*, 2022 | arXiv **2205.09829** | self-supervised stable-ensemble identification | NL01/NL03 |
| 9 | **Gilja et al.** (ReFIT-KF), Nat Neurosci 2012 | DOI **10.1038/nn.3265** | robust closed-loop cursor decoder | NL01/NL03 baseline |
| 10 | **Willett et al.**, handwriting BCI, Nature 2021 | DOI **10.1038/s41586-021-03506-2** | high-perf intracortical decode; public-data practice | NL01 |
| 11 | **Willett et al.**, speech neuroprosthesis, Nature 2023 | DOI **10.1038/s41586-023-06377-x** | longitudinal decode + drift handling | NL03 |
| 12 | **Musk/Neuralink**, *Integrated BMI Platform With Thousands of Channels*, JMIR 2019 | DOI **10.2196/16194** | N1 platform spec / on-chip compression | provenance context |
| 13 | **SSCDL** — Wei et al., 2026 | arXiv **2607.24023** | self-supervised teacher-student drift-invariance | NL03 |
| 14 | **Tang et al.**, *Pretraining for Sample-Efficient Neural Interfaces*, 2026 | arXiv **2609.13507** | pretraining to cut per-session calibration | NL01/NL04 |
| 15 | **Fang et al.** (RPNT), 2026 | arXiv **2601.17641** | robust pretrained transformer for motor decode | NL02/NL03 |

**Most reproducible + directly relevant (top picks for OBRI to actually reuse):**
- **Latent-alignment family (Degenhart 2020 #5, NoMAD #6, Jude #7).** These **align low-dimensional latent
  spaces across days without new labels** to restore a fixed decoder — precisely the mechanism OBRI's NL03 lacks.
  NoMAD and NDT2 have **public code**; Degenhart's method is simple distribution-matching on factor spaces.
- **Tokenized/masked pretraining (POYO #1, NDT/NDT2 #2/#3).** These handle **variable/missing channel sets
  natively** (unit tokenization, masked reconstruction) — a principled upgrade path for NL02, and a cross-session
  representation for NL03. NDT2 ships runnable code.

---

## 4. Scientific overlap with OBRI (NL01–NL03)

OBRI's own `docs/research/NL01_NL02_NL03_RESULTS.md` already produced the honest, unflattering numbers these
papers target — on an **authorized, metadata-rich** substrate (**O'Doherty–Makin NHP reach, Zenodo
`10.5281/zenodo.583331`, CC-BY-4.0**), which is the right replacement for the unusable Neuralink data:

- **NL03 drift (the key overlap).** OBRI measured within-day decode **R²≈0.455**, adjacent-day **0.331**
  (retention 0.73), **week-apart −0.315 (naive transfer fails)**, with **subspace overlap tracking decoder
  transfer at r=0.95**. This is **exactly** the problem **Degenhart 2020 (#5), NoMAD (#6), Jude (#7), SSCDL
  (#13)** solve via **latent-space alignment** without recalibration. **Direct NL04 program:** test whether these
  alignment methods convert OBRI's negative week-apart transfer back to positive on the same NHP sessions. OBRI's
  r=0.95 "subspace-overlap ⇄ decoder-drift" finding is a quantitative hook these methods predict.
- **NL02 missing-channel.** OBRI found slow firing-rate structure is cross-channel reconstructable (FA
  **R²≈0.184**) but fine 50 ms spike detail is not (**R²≈0.05**). **POYO (#1)/NDT2 (#3)** unit-tokenization +
  masked modeling are the natural stronger models for channel-wise reconstruction/accommodation, and provide a
  principled test of whether a pretrained prior beats OBRI's FA/ridge baselines.
- **NL01 representation.** OBRI's "population is high-dimensional; no small latent is lossless" (10-D keeps ~65%
  of decodable signal, 26% variance) is the empirical counterpart to **LFADS (#4)/NDT (#2)** latent-dynamics
  modeling; a useful discriminating test is whether learned dynamics beat linear PCA/FA at equal budget.

**Ceiling preserved (unchanged):** all of this is **decoding / motor-state estimation** — **NOT** memory,
personality, identity, or mind-upload. Electrode/unit reconstruction **≠** neuron reconstruction; latent dims
**≠** literal neurons. No Neuralink data is used; the Neuralink methods are **literature references only.**

---

## 5. Blockers & honest framing (summary)

- **BLOCKER:** Neuralink Compression Challenge data — no redistribution rights (proprietary ToU, no license),
  **official source offline (404)**, metadata insufficient for biology. **Recorded, not worked around.** OBRI
  uses the authorized CC-BY NHP substrate instead.
- **No blocker:** Datarepo is Apache-2.0 software (no data) — usable; evaluate for dataset organization.
- **Methods:** citations verified; **numbers PENDING** full-text (no fabrication).
- **Framing:** audit only; **no Neuralink collaboration or endorsement implied; no data downloaded, acquired, or
  committed; no access restriction bypassed.**

---

### Verification appendix
- Official source 404: direct `HEAD` on `data.zip` + text fetch of `README.html` (2026-11-17) → S3 `NoSuchKey`.
  Historical liveness: Wayback CDX (`content.neuralink.com/compression-challenge*`).
- DovRine metadata (default branch `main`, `license: null`, `data.zip` size, file tree) + Datarepo metadata
  (Apache-2.0, Python, stars, dates, `src/docs/test` tree): GitHub REST API (no clone, no data fetch).
- README text: verbatim via DovRine `readme.md` (mirror of the official README) + cross-checked community sources.
- Neuralink ToU: `neuralink.com/terms-of-use/` (fetched).
- Papers: arXiv Atom API (IDs → titles/authors/dates) + Crossref (DOIs → titles/venues/years). NDT2 via
  bioRxiv/NeurIPS 2023 record.

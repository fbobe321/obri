# EXP-FLYIND30 · R1 Dataset Eligibility Report

**PRD:** `docs/Project_V_30_Day_Prototype_PRD.md` (30-day individual-fly prototype).
**Requirement R1:** verify a public dataset with **same-individual** neural + behavioral odor-**choice**
measurements and a **meaningful held-out unit**, by inspecting the actual files.
**Status:** 🟢 **COMPLETE — VERDICT: GO at Level L1 (+ partial L2-neural); NOT full mechanism→behavior reconstruction.** Download md5-verified, files inspected (2026-11-21).

## R1 VERDICT (2026-11-21)

**GO — the dataset qualifies for a genuine individual held-out test**, with the honest claim level
fixed by what the files contain:

- **Download integrity:** full 5,746,411,394 B, **md5 `b6015b767e8accc3e6337154af40a10d` verified** ✅. CC-BY-4.0. On `.22` `.research_data/odor_individuality/` (gitignored).
- **Per-individual neural↔behavior JOIN confirmed at file level:** each imaged fly dir
  `ORNvsPN_analysis_ALLDATA/pn_alldata/<date>_fly<N>_<L|R>_<run>/` holds BOTH `fly<N>_behavior.mat`
  AND `clusterResponses_Volumes.mat` (per-glomerulus calcium). Explicit fly identity; L/R hemisphere + run 1/2 ⇒ **repeated neural runs per fly** (neural test–retest).
- **Usable N (reduced per-fly tables, `r2_latent_inference/data/`):** **~69 flies** paired PN-calcium PC2 ↔ OCT-MCH (odor-vs-odor) preference (`PN_PC2_interp_scores.csv`, 69 data rows); **~53 flies** ORN-Brp ↔ preference; raw per-fly **65-dim odor×glomerulus** response vectors (`gh146flyaverage.txt`=PN, `orcoflyaverage.txt`=ORN). Modest but **supports a proper leave-fly-out held-out test with fly-level uncertainty — NOT "exploratory-only."**
- **Behavioral readout = CONTINUOUS preference index** (OCT-MCH score, z-scored), **not binary trial choices** ⇒ PRD primary endpoint takes the *continuous/count-aware* path (predict preference magnitude), not trial-level log-loss. Narrow the claim to **individual preference prediction**.
- **Test–retest EXISTS:** `OCT-MCH_behavior_persistence.csv` (hour 0 vs hour 3, ~51 flies) ⇒ the **behavioral-reliability ceiling** on how much any model can predict (bounds r²); the authors' own `r2_latent_inference/*.py` already estimates this latent ceiling. We adopt it as the honest denominator.
- **L2 reconstruction substrate present:** `OLOI_AL_model/` = 3,062-neuron ORN→PN antennal-lobe model + hemibrain connectome + DoOR odor-response matrices + per-individual Brp structural scores.

### What claim the data supports (the decisive axis — owner directive)
- **L1 individual-behavior PREDICTION — SUPPORTED.** Leave-fly-out prediction of an individual's
  OCT-MCH preference from its neural features, vs population mean AND a **mismatched-fly** control.
  Reproduces the paper's Fig 1M/2C logic, blinded. This is the floor and it is solid.
- **L2 individual-MECHANISM RECONSTRUCTION — PARTIAL / limited.** Reachable in ONE form only:
  **held-out-ODOR neural-fingerprint generalization** — does an individual model fit on some odors
  predict that individual's glomerular responses to *held-out odors* (the 65-dim odor×glomerulus
  data makes this possible), optionally anchored to the AL generative model. BUT **behavior is a
  single preference index measured BEFORE imaging**, with **no per-odor behavioral choices and no
  causal perturbation**, so we CANNOT show the reconstructed circuit *causes* the behavior. 
  **Owner caveat vindicated by the data:** this dataset supports modeling a stable individual
  behavioral trait from neural correlates (L1) + reconstructing the individual neural response
  fingerprint across odors (L2-neural), but NOT identifying the causal circuitry that produces the
  behavior. We will label exactly this and not overclaim.

### Primary-endpoint consequence (feeds R2)
Primary endpoint = **leave-one-fly-out predicted vs measured OCT-MCH preference**, scored continuously
(e.g. paired Δ in predictive r²/MSE), with the **mismatched-fly control** as the individual-specificity
test and the **persistence r² as the reliability ceiling**. Secondary (L2-neural): held-out-odor
glomerular-response reconstruction, individual vs population vs mismatched. Report fly-level uncertainty.



## Candidate dataset (primary)

| Field | Value |
|---|---|
| Title | *Data for: A neural correlate of individual odor preference in Drosophila* |
| Paper | Churgin, Lavrentovich, Smith, Gao, Boyden, de Bivort — **eLife 90511** (2024); bioRxiv 2021.12.24.474127 |
| Data DOI | **10.5281/zenodo.14252278** (concept DOI 10.5281/zenodo.8092971; version index 2, is_last) |
| License | **CC-BY-4.0** (open access) ✅ |
| Files | single `odor-loci-of-individuality.zip`, **5,746,411,394 B (5.75 GB)**, md5 `b6015b767e8accc3e6337154af40a10d` |
| Published | 2024-12-01 |

## Why it matches R1 (design level — VERIFIED from abstract + paper)

- **Same-individual paired measurement.** Individual flies' **PN dendrite calcium responses** (and ORN-terminal Bruchpilot densities) are measured in the *same flies* whose **behavioral odor preference** was measured — "idiosyncratic calcium responses … correlate with individual preferences **in a choice between two aversive odorants**."
- **Behavioral endpoint is a CHOICE** (odor-vs-odor, two aversive odorants) → supports a choice-prediction endpoint (R2). A second assay in the paper is odor-vs-air (ORN-linked).
- **Held-out unit = the individual fly.** The scientific claim is individual-specific (idiosyncratic neural → idiosyncratic preference), so a leave-fly-out held-out split with a **mismatched-fly control** (R3) is exactly the paper's logic, blinded.
- **Acquisition order:** behavior measured in an untethered assay **first**, then head-fixed 2-photon imaging — i.e. we predict an individual's **already-expressed stable preference** from its neural state. Honest framing: this is "does the individual's neural state carry information about that individual's preference," **not** forecasting a future choice. To be stated plainly in R2/R6.

## R1 checklist (fills in after file inspection)

- [ ] Source/license/version/checksums — *license+DOI+size+md5 done; md5 verify on download*
- [ ] Fly IDs + neural↔behavior linkage per individual (the critical join key)
- [ ] Acquisition order / sessions / conditions (odors used, concentrations, assay details)
- [ ] Usable counts: # independent flies with BOTH neural + behavioral; # odors; trials/blocks per fly
- [ ] File formats (MATLAB .mat / CSV / TIFF?), how calcium features are provided (raw traces vs ΔF/F summaries vs per-glomerulus responses)
- [ ] Exclusions documented (flies missing one modality, QC-failed imaging, etc.)
- [ ] Minimum usable N for a fly-level paired test (very small N ⇒ exploratory only, per PRD)

## Claim-level axis: PREDICTION vs RECONSTRUCTION (owner directive, 2026-11-21) — DECISIVE

The owner's core caveat: **do not assume individual odor preferences (or neural correlates of them)
provide enough information to reconstruct the individual neural mechanism.** The data may support
modeling stable *behavioral* differences without uniquely identifying the *circuitry* that causes
them. This distinction decides whether EXP-FLYIND30 is a genuine biological-reconstruction
experiment or "only" an individual-behavior prediction model. We state the level honestly and never
claim the higher one without the evidence.

- **L1 — Individual-behavior PREDICTION (floor, likely supportable).** Individual neural features
  predict that individual's held-out choice better than (a) population/stimulus and (b) a
  **mismatched-fly** control. Demonstrates individual neural measurements carry individual-behavior
  information. Valuable, but the neural data may be a *fingerprint/correlate*, not a reconstructed
  mechanism.
- **L2 — Individual-MECHANISM RECONSTRUCTION (the mission-relevant claim; data-dependent).** An
  individual-specific *generative* circuit model whose identified parameters ARE the mechanism (cf.
  the paper's 3,062-neuron ORN→PN antennal-lobe model + Bruchpilot densities as the locus of
  individuality), validated such that it is (i) **individual-specific** (wrong-individual parameters
  → wrong behavior) AND (ii) **generalizes beyond the fitted condition** — the key discriminator.

**File-inspection checks that decide L1 vs L2 (add to the scheduled R1 inspection):**
- [ ] **# odors / conditions per fly** → is a **held-out-ODOR generalization** test possible (fit the
  individual model on some odors, predict the individual's neural response + behavior on a *held-out
  odor*)? Predicting a held-out odor from an identified individual model is far closer to
  reconstruction than correlating one odor's response with preference (which is a fingerprint).
- [ ] **Per-individual circuit-level measurements present?** per-glomerulus/PN responses AND
  ORN-terminal Bruchpilot densities *per individual* (the mechanism variables the paper models) — vs
  only a scalar preference index + a reduced neural summary.
- [ ] **Repeated observations per fly** (test–retest) → separates a stable identifiable individual
  signal from measurement noise; required to claim the fingerprint/mechanism is real, not a fit to
  noise.
- [ ] **Is the ORN→PN model / its parameters provided or reconstructable** from the released files
  (code + per-individual inputs), enabling a generative individual-specific reconstruction rather
  than a black-box decoder?

**Default:** report L1 unless the inspection confirms the L2 ingredients. Pursue L2 where the data
allows; otherwise the honest deliverable is an L1 individual-behavior-prediction result PLUS a
precise statement of what additional measurements (per-individual circuit parameters, held-out-odor
neural responses, repeats, or causal perturbations) a reconstruction claim would require — which
also sharpens the sponsored-study ask.

## Risks / open questions to resolve on inspection

1. **N is likely small** (tens of flies). The PRD explicitly says very small samples support *exploratory* findings only, and the individual-signal call needs fly-level uncertainty. Must count usable paired flies precisely.
2. **Feature granularity.** Need to confirm the calcium data is per-individual, per-odor glomerulus/PN responses usable as decoder inputs — not only summary statistics already reduced to the published correlation.
3. **Choice vs continuous preference.** The behavioral readout may be a continuous preference index rather than discrete binary trial choices → the PRD's "count-aware / block-level preference" path (R2) may apply instead of trial-level log-loss.
4. **Odor-vs-odor (PN) is the preference-CHOICE arm** (two aversive odorants); odor-vs-air (ORN) is the other. Primary endpoint should track the odor-vs-odor/PN arm (the genuine choice).

## Provenance

- Zenodo API: `https://zenodo.org/api/records/14252278` (metadata), `/files` (file list) — captured 2026-11-21.
- Download target: `.research_data/odor_individuality/odor-loci-of-individuality.zip` (gitignored; never committed).
- Sources: eLife 90511 · Zenodo 10.5281/zenodo.14252278 · bioRxiv 10.1101/2021.12.24.474127.

# EXP-FLYIND30 — Data Audit & Leakage/Unit Structure

**Dataset:** de Bivort / Honegger et al., *"Odor loci of individuality"* (eLife 90511),
CC-BY-4.0. Downloaded + md5-verified zip at
`.research_data/odor_individuality/odor-loci-of-individuality.zip`.
Working extract (gitignored): `.research_data/odor_individuality/extracted/`.

**Scope of this document:** establish *what the data contains* and the
leakage/unit structure for a leave-one-fly-out held-out prediction of behaviour
from neural responses. **No predictive model, no neural→behaviour prediction, no
cross-fly PCA/regression, and no held-out scoring were run.** This supports a
pre-registration that must be frozen *before* any held-out prediction.

**Reproduce:** `.venv/bin/python
experiments/EXP-FLYIND30/data_loader.py` → writes
`fly_table.csv`, `recording_table.csv`, `feature_order_{PN,ORN}.csv` to
`.research_data/odor_individuality/derived/` (all gitignored). Deterministic;
no RNG.

---

## 0. Pipeline provenance (how the join was learned)

The exact join and feature construction were read off the paper's MATLAB (not
run): `ORNvsPN_analysis_ALLDATA/plotRandomSubsetPNandORN.m` (builds the
65-dim fly-average + behaviour), `predictIndividualFromNeuralResponses.m`
(identity decoding), and `PN_analysis/evaluate_allData.m` (behaviour-prediction
subset). The Python port is **verified** against the shipped reduced files:

| arm | my fly-average | shipped file | max&#124;diff&#124; | corr |
|-----|----------------|--------------|------------|------|
| ORN | 65 × 65  | `orcoflyaverage.txt`  | **4.9e-15 (exact)** | **1.000000** |
| PN  | 65 × 122 | `gh146flyaverage.txt` | 0.408 | **0.999802** |

ORN reproduces bit-exactly. The PN residual (mean&#124;diff&#124;=5e-4) is confined to the
paper's hard-coded "failed-solenoid" odor blanking (odors 2,6,9,10,12 and MCH on
181108, imputed from a hard-coded column range `1:88` / `89:end`); fly ordering
matches. The blanking is ported verbatim in `data_loader._blank_failed_odors`.

---

## (a) Experimental unit = fly; count with BOTH neural AND behaviour

The experimental unit is **one fly (animal)**. The two arms are **disjoint sets
of animals** (different genotypes: PN = `GH146-GAL4>GCaMP`, ORN =
`Orco-GAL4>GCaMP`), so a PN fly and an ORN fly are never the same animal.

In the **shipped** `ORNvsPN_analysis_ALLDATA` tree, **every** fly carries a
behavioural preference value, so neural⇔behaviour coverage is complete:

| arm | flies (neural) | flies with behaviour (occ−preocc) | recordings |
|-----|----------------|-----------------------------------|------------|
| PN  | **122** | **122** (100%) | 409 |
| ORN | **65**  | **65** (100%)  | 208 |
| **total** | **187** | **187** | **617** |

All 122 PN and 65 ORN preference values are **distinct** (no placeholder/default
values), and 0 flies have missing behaviour.

**Important caveat for pre-registration — the paper's analysis n is smaller.**
The published behaviour-prediction figures use **n = 69 PN flies**
(`PN_PC2_interp_scores.csv`, 69 rows) and **n = 53 ORN flies** for the ORN
Brp-Short arm (`ORN_Brp_scores.csv`, 53 rows). Those scripts
(`PN_analysis/evaluate_allData.m`, `ORN_analysis/evaluate_allORNData.m`) read
**different directories** — `PN_analysis/alldata` and `ORN_analysis/ornflies` —
**which are NOT shipped in this package** (only `ORNvsPN_analysis_ALLDATA/*` and
a separate `PN_analysis_oct_vs_air_choice/alldata` exist). Consequences:

- The 69/53 inclusion membership **cannot be re-derived from the shipped raw
  data alone**; it is only recoverable from the shipped *reduced* CSVs. The
  53-ORN figure is moreover the **Brp-Short IHC** arm, a different modality than
  the ORN *calcium* arm (65 flies) relevant to a calcium→behaviour experiment.
- Pre-registration must **decide and freeze** the target population: either
  (i) the full shipped calcium set (122 PN / 65 ORN, each with behaviour), or
  (ii) the paper's curated 69-PN subset frozen *by fly identity* from
  `PN_PC2_interp_scores.csv`. The two are not interchangeable and the choice
  must be fixed before any split is drawn. **Flagged as a join ambiguity.**

---

## (b) Repeated-measure structure & aggregation to one vector per fly

Each fly is imaged in up to 2 antennal-lobe **hemispheres** (`l`,`r`) × up to 2
**runs**, giving multiple recordings per fly (folder `<date>_fly<N>_<l|r>_<run>`):

| arm | recs/fly (min/mean/max) | distribution | both hemispheres | single hemisphere | multi-run |
|-----|-------------------------|--------------|------------------|-------------------|-----------|
| PN  | 2 / 3.35 / 4 | 4→75, 2→32, 3→15 flies | 95 | 27 | 118 |
| ORN | 1 / 3.20 / 4 | 4→37, 2→18, 3→7, 1→3 flies | 49 | 16 | 58 |

**Aggregation to one feature vector per fly** (as in the paper): per recording →
baseline-subtracted peak dF/F per glomerulus×odor (507-vector, feature index =
`glom*13 + odor`); then `nanmean` across **all** of a fly's recordings (both
hemispheres and both runs pooled) after reducing to the 65 high-coverage
glomerulus×odor features (5 glomeruli — DC2, DL5, DM1, DM2, DM3 — × 13 odors).
Per-recording rows are preserved in `recording_table.csv` (617 rows) so
hemisphere/run structure remains explicit for leakage reasoning.

**Behaviour is per-fly, not per-recording:** `occ`/`preocc` are identical across
all of a fly's recording folders (verified: within-fly preference variance = 0;
`behavior_consistent_across_recordings = True` for all 187 flies). There is **one
preference scalar per animal**, replicated onto its recording folders.

---

## (c) LEAKAGE risks & leave-one-fly-out requirements

1. **Hemisphere/run pseudo-replication (primary risk).** A fly contributes 1–4
   neural recordings and the *same* behaviour scalar. Splitting at the recording
   level would place a fly's left lobe in train and right lobe in test with an
   identical label → gross leakage. **Requirement: the split unit is the fly;
   all of a fly's recordings (both hemispheres, all runs) must be in the same
   fold.** (`recording_folders` / `fly_index` in the tables make folds auditable.)

2. **Imaging-date / batch structure.** Flies are heavily clustered by imaging
   day: PN 35 dates, **30 with >1 fly** (up to 7 flies/day); ORN 16 dates, **15
   with >1 fly** (up to 7/day). Same-day flies share rig/solenoid/staining batch
   and the failed-solenoid blanking is applied per-day — so **batch can leak**
   through shared acquisition artefacts even under leave-one-fly-out. Recommend
   pre-registering a **leave-one-DATE-out** (grouped) sensitivity analysis
   alongside leave-one-fly-out; `imaging_date` is in the table as the group key.

3. **Shared normalization / imputation that must be re-fit per fold (flag for
   the model layer — NOT done here):**
   - The published fly-average applies **cross-fly per-feature mean imputation**:
     every fly is missing some of the 65 features (no recording segmented that
     glomerulus). Reliance is non-trivial — PN mean **8.3/65** features imputed
     (max 52/65), ORN mean **13.4/65** (max 52/65). If the fill mean is computed
     over all flies it leaks test→train. **Per-fold imputation is mandatory.**
   - The identity/PCA scripts additionally divide by the column mean (`g=g./mean(g)`)
     and run **PCA across all flies**. Any standardization, mean-fill, PCA, or
     the failed-solenoid blanking must be **fit on the training fold only** and
     applied to the held-out fly. **(All deferred to the model layer; this data
     layer stores raw + documents the requirement.)**

4. **Low-coverage flies (candidate exclusions).** Flies with ≥50% of features
   cross-fly-imputed: **5 PN, 12 ORN** (≥32/65 features filled); ≥1 of 5
   glomeruli fully missing (frac≥0.2): 53 PN, 33 ORN. These are the most
   imputation-dependent joins — flag for a pre-registered QC cutoff.

---

## (d) Within-protocol behavioural reliability — **UNKNOWN**

`fly<N>_behavior.mat` contains only **scalars** `occ`, `preocc` (and, for 49 of
122 PN flies, baseline-shifted duplicates `occ_zeroed`/`preocc_zeroed` — derived
transforms of the same single measurement, **not** an independent retest). There
is **no trial-level or repeated preference measurement** within the imaging-day
assay. Therefore a **within-protocol test–retest reliability of the behavioural
preference (same assay, same timescale as the neural correlation) is NOT
recoverable and is UNKNOWN** from these files.

Per the experiment's rigor rule, we do **not** substitute the 0h→3h persistence:
`OCT-MCH_behavior_persistence.csv` (51 flies, columns "OCT-MCH hour 0" / "hour 3")
is a **separate cohort measured on a different 3-hour timescale** and does not
bound the within-imaging-protocol reliability. The ceiling on any
neural→behaviour prediction R² (set by behavioural noise within the assay) is
therefore **unquantified** and must be stated as a limitation in the
pre-registration.

---

## (e) Sign / scale / units

**Behavioural preference** `behavioral_preference = occ − preocc`
(exactly `behaviorOcc` in every analysis script). `occ` = odor-tunnel occupancy
toward the OCT side *after* exposure; `preocc` = pre-exposure baseline
occupancy. Difference of occupancy **fractions**, dimensionless, range ≈[−1,1]:
- Observed PN: n=122, mean **−0.168**, sd 0.197, range [−0.585, +0.274].
- Observed ORN: n=65, mean **−0.197**, sd 0.238, range [−0.854, +0.268].
- **Sign convention:** matches the paper's "OCT−MCH preference" axis — **more
  negative = more MCH-preferring**, more positive = more OCT-preferring. The
  dataset mean is mildly negative (MCH-biased). The reduced
  `PN_PC2_interp_scores.csv` "OCT-MCH behavior scores" column is the **z-scored**
  version of this same quantity (range ≈[−2.5, +2.0]); raw `occ−preocc` is stored
  here unstandardized.

**Neural features** = baseline-subtracted **peak calcium ΔF/F**: for each
glomerulus×odor, `max over odortimes 6:9 of (ΔF/F − median(ΔF/F, frames 1:5))`.
Dimensionless fluorescence ratio, mostly ≥0 (small negatives from baseline
noise). 65 features = 5 glomeruli × 13 odors; order documented per arm in
`feature_order_{PN,ORN}.csv` (feature index = glom-block × 13 + odor, odor
fastest). Air is odor index 0.

---

## Deliverable files

| file | location | git |
|------|----------|-----|
| loader | `experiments/EXP-FLYIND30/data_loader.py` | committed |
| this audit | `experiments/EXP-FLYIND30/DATA_AUDIT.md` | committed |
| per-fly table (187 × [20 meta + 65 feat]) | `.research_data/odor_individuality/derived/fly_table.csv` | gitignored |
| per-recording table (617 rows) | `.research_data/odor_individuality/derived/recording_table.csv` | gitignored |
| feature order (per arm) | `.research_data/odor_individuality/derived/feature_order_{PN,ORN}.csv` | gitignored |

**Verification gate:** `data_loader.verify_against_published()` must report
ORN corr = 1.000000 (exact) and PN corr ≥ 0.9998 before these features are used.

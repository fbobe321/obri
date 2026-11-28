# EXP-INDIV-FUNC — PILOT_AND_READINESS (Track D, 2026-11-22)

**What this is.** Two jobs that advance `EXP-INDIV-FUNC/DESIGN.md` (the pre-registered
scale-invariant individual-FUNCTION signature experiment) to a data-readiness decision,
**CPU-only, ≤2 threads, deterministic, no GPU, no escalation, data gitignored**:

- **JOB 1 — PIPELINE-VALIDATION PILOT** of the DESIGN method on the only within-individual
  repeat structure already on disk (de Bivort fly L/R-hemisphere × run1/2 repeats).
  **Mechanics check, NOT the mission result.**
- **JOB 2 — Allen Visual Behavior 2P E1/E2 readiness** from the public CC/open metadata
  tables (no movie download), with the Marks & Goard CC0 fallback assessed.

**Code:** `pilot_pipeline.py` (this dir). **Results:** `pilot_result.json` (regenerable,
deterministic). **Allen metadata:** `.research_data/allen_vb2p_meta/` (gitignored).
**Env:** `.venv/bin/python` (numpy 1.26, scipy 1.11, pandas 2.3, boto3 1.44).

---

## TL;DR VERDICT

| | Verdict |
|---|---|
| **JOB 1 pipeline validation** | **PASS.** The method recovers the positive control, the expression-proxy covariate + amplitude-removal behave exactly as designed, and re-identification + 10 k animal-cluster bootstrap run deterministically end-to-end (identical SHA-256 across two full runs). **No method problem found**; it faithfully reproduces the known BIOREC expression-dominance pattern. |
| **JOB 2 · E2** (within-day animal multiplicity ≥3; same-cell across ≥3 days) | **GO on Allen.** 76 calendar days have ≥3 distinct mice (max 7; 283 sessions on such days); **20,387** `cell_specimen_id`s are tracked across **≥3 distinct days** (max 11); 324/326 FOV containers span ≥3 session-days. |
| **JOB 2 · E1** (shared stimulus basis ≥ ~40 conditions) | **BLOCKED on Allen VB 2P.** The change-detection task uses **8 natural images per image-set** (sets A/B/G/H, 8 each). A single session's shared stimulus basis = **8 conditions** — far below the pre-registered ≥~40 needed for a held-out-stimulus split and a stable per-unit held-out RDM. |
| **Mission run GO/NO-GO** | **NOT ready to freeze+run on Allen VB 2P as the DESIGN stands — E1-blocked.** E2 and all other gates pass; the **stimulus-basis gate (E1) is the single blocker.** → **needs-fallback / needs-E1-resolution.** |

---

## JOB 1 — PIPELINE-VALIDATION PILOT (mechanics only)

### Method implemented (faithful to DESIGN.md §3)
Per-recording, per-glomerulus **z-score across TRAIN odors only**, applied to the **disjoint
held-out odors** (kills the per-(unit,session) multiplicative+additive amplitude/expression
scale; a pure amplitude scale cannot transfer to held-out-stimulus relational structure).
Signature = the z-scored held-out-odor tuning vector over the 5 canonical glomeruli. Similarity
= Pearson over pairwise-finite entries. **Expression-proxy covariate** = per-glom
`clusterInfoU.Area` (ROI size) + baseline-F (pre-stim ΔF/F offset), the exact
`EXP-BIOREC-DESIGN/EXPRESSION_CONTROL.md` variables, extracted from raw `.mat`. **Single-swap
within-batch null** = re-identify a probe recording against **same-imaging-date** competitor
flies. **Uncertainty** = cluster bootstrap with the **fly (animal) as the resampling unit**,
10 k resamples, seed 20261122. Pre-registered held-out split: TRAIN odors = even indices (7,
incl. air), HELD-OUT = odd (6).

**Pilot↔DESIGN mapping:** fly = "individual"; (hemisphere,run) recording = "session"; glomerulus
= "unit/channel"; odor = "stimulus"; **"held-out day" = held-out RECORDING of the same fly.**

### Results (both arms; PN = 409 recs/122 flies, ORN = 208 recs/65 flies)

| quantity (same-day/within-batch null; chance = 0.5) | PN | ORN |
|---|---|---|
| **(a) Positive control** — within-fly vs between-fly similarity (z-scored held-out) | within 0.737 > between 0.587, **AUC 0.686** | within 0.748 > between 0.651, **AUC 0.616** |
| (a) same, raw (amplitude-retained) held-out | within 0.732 > 0.509, AUC 0.741 | 0.739 > 0.608, AUC 0.642 |
| global-panel re-ident balanced accuracy [95% CI] | 0.767 [0.732, 0.801] | 0.632 [0.576, 0.687] |
| **neural** (z-scored held-out) same-day re-ident [95% CI] | 0.570 [0.518, 0.621] | 0.604 [0.538, 0.669] |
| raw-amplitude same-day re-ident [95% CI] | 0.728 [0.682, 0.772] | 0.647 [0.580, 0.711] |
| **proxy** (ROI-size+baseline-F) same-day re-ident [95% CI] | 0.731 [0.683, 0.776] | 0.706 [0.653, 0.756] |
| **(b) Δ = neural − proxy** [95% CI] | **−0.166 [−0.234, −0.097]** | **−0.100 [−0.181, −0.024]** |
| **(b) amplitude-removal:** corr(raw-sig sim, proxy sim) → corr(z-sig sim, proxy sim) | 0.251 → **0.038** | 0.169 → **−0.014** |
| **(c) determinism** (two full 10 k-bootstrap runs) | identical SHA-256 `104b5e84…` | (same run) |

### What the pilot confirms (the three JOB-1 goals)
- **(a) Positive control RECOVERED.** A fly's repeat recordings match each other better than they
  match other flies — on both the z-scored held-out signature (AUC 0.69/0.62) and the raw signature
  — and the true fly beats 77 %/63 % of all other flies globally. The re-identification machinery works.
- **(b) Expression-proxy + amplitude-removal behave exactly as designed.** (i) The ROI-size+baseline-F
  **proxy alone re-identifies flies within-batch as well as the raw amplitude** (0.73 vs 0.73 PN; 0.71
  vs 0.65 ORN), reproducing `EXPRESSION_CONTROL.md` (the "fingerprint" ≈ measurement/expression scale).
  (ii) **z-scoring removes that amplitude:** the coupling between signature-similarity and proxy-similarity
  collapses from 0.25→0.04 (PN) and 0.17→−0.01 (ORN). The covariate is a real, strong confound and the
  normalization neutralizes it — precisely the two behaviors the DESIGN relies on.
- **(c) Re-identification + cluster bootstrap run deterministically end-to-end** (byte-identical results
  across two independent full runs; ~90 s each, single process, ≤2 threads).

### Honest reading of Δ (NOT a mission result)
On **both** arms the z-scored neural held-out signature does **not** beat the expression proxy
within-batch (Δ < 0, CI excludes 0). This is the **expected** sign — it reproduces BIOREC's finding
that genuine neural odor-**pattern** individuality is ≈0 while expression amplitude dominates. **This
is a demonstration that the margin machinery produces the pre-committed sign, not a mission finding**:
the fly set has **no across-day and no held-out-stimulus acquisition structure**, so the "held-out day"
here is merely the other hemisphere/run of the *same animal on the same day*. The pilot validates
**mechanics only**; it cannot and does not test the mission claim. **No method problem is revealed** —
if anything, correctly recovering the BIOREC pattern is positive evidence the pipeline is sound.

---

## JOB 2 — Allen Visual Behavior 2P readiness (metadata only)

Source: `s3://visual-behavior-ophys-data/visual-behavior-ophys/project_metadata/` (anonymous S3,
boto3 UNSIGNED). Four tables pulled (≈7 MB total; **no 2P movies**): `ophys_session_table.csv`
(703 sessions), `ophys_experiment_table.csv` (1,936), `ophys_cells_table.csv` (133,066 ROI rows),
`behavior_session_table.csv`. 107 mice, 326 FOV containers, 50,476 matched cells.
License = **Allen Institute Terms of Use** (open for research; not a standard CC license — flag to
owner, no blocker for internal analysis).

### E2 — within-day animal multiplicity + same-cell tracking: **PASS**
- **≥3 distinct mice share a calendar day on 76 of 372 acquisition days** (max 7 mice/day; 283 of 703
  sessions fall on such days). The single-swap within-batch null is **populated** (same-day competitor
  animals exist in quantity).
- **Same-cell tracking:** 20,387 `cell_specimen_id`s are tracked across **≥3 distinct days** (max 11
  days); 324/326 containers span ≥3 session-days (median 6). The per-unit across-day test–retest the
  DESIGN needs is abundantly present.
- **Per-unit expression proxies extractable:** the data model exposes per-cell `cell_roi_id`/ROI masks
  (→ ROI area) and dF/F traces (→ baseline-F) inside each `behavior_ophys_experiment` file (the
  processed experiment NWBs, **not** the raw movies). Confirmed from the schema; per-value extraction
  requires opening those experiment files (hundreds of MB each), not downloaded here.

### E1 — shared stimulus basis ≥ ~40 conditions: **FAIL (the blocker)**
- `image_set ∈ {images_A, images_B, images_G, images_H}`, **8 natural images each**; `session_type`
  is the change-detection task (OPHYS_1…6). A single session's **shared standardized stimulus basis =
  8 image identities** (plus image-change/omission events, which are task/temporal context, not a
  standardized stimulus vocabulary).
- The DESIGN pre-registers **≥ ~40 distinct stimulus conditions** "to split train/held-out stimuli and
  estimate a stable per-unit relational signature." **8 ≪ 40.** A held-out-stimulus split of 8 images
  yields a ≤2–3-image held-out tuning vector / a trivial held-out RDM — the **anti-expression-scale
  clincher (DESIGN §3a.3), the single load-bearing move of the whole design, would be underpowered.**
- Expanding the count by crossing image × behavioral/temporal context would **confound function with
  behavior/state** (violating DESIGN §7's claim boundary) and is not a "standardized stimulus basis."

**→ Allen VB 2P passes every gate except E1. E1 is a hard blocker for the DESIGN as written.**

### Fallback — Marks & Goard 2021 (Dryad `10.25349/D9M606`, **CC0, ~14.5 GB**)
- **Across-day structure (the thing the fly lacks and Allen VB has): present** — same V1 cells tracked
  over **5–7 weeks** under passive visual stimuli; CC0, fully scriptable. This supplies the genuine
  held-out-**day** test–retest and avoids the task/behavior confound.
- **E1 suitability: PLAUSIBLE BUT UNVERIFIED.** The paper's stimulus battery (drifting gratings +
  naturalistic movies) *could* yield ≥40 conditions (grating orientations/directions, or binned movie
  frames), but a handful of grating directions alone would not. **I did not resolve this** — it requires
  the Dryad metadata/first file, which I did not download (14.5 GB set; metadata-only pull not available
  via a simple API as for Allen S3). **E1 for Marks & Goard must be verified from its own metadata before it can replace Allen.**
- **E2 analogue:** chronic single-animal design → the within-batch null would be **same-day OTHER-UNIT**
  (neighbor cells), not other animals — which is exactly the DESIGN's *primary* unit-level same-day panel
  (§3b), so this is design-compatible.

---

## Exact access path + subset size for the mission run

```python
# metadata (what I used; ~7 MB, no movies):
import boto3; from botocore import UNSIGNED; from botocore.config import Config
s3 = boto3.client('s3', config=Config(signature_version=UNSIGNED))
B='visual-behavior-ophys-data'; P='visual-behavior-ophys/project_metadata/'
# ophys_session_table.csv / ophys_experiment_table.csv / ophys_cells_table.csv
# (or: pip install allensdk; VisualBehaviorOphysProjectCache.from_s3_cache(...))
```
- **Mission subset (if E1 were satisfiable):** the ~20–40 FOV containers that fall on the 76
  E2-satisfying (≥3-mice) days and span ≥3 tracked days — **processed experiment files only** (dF/F +
  ROI masks + stimulus table), **tens of GB, never the raw movies.** All compute (per-unit z-scoring,
  tuning/RDM, nearest-signature re-identification, 10 k animal-cluster bootstrap) is CPU seconds-minutes.
- **Marks & Goard subset:** the full CC0 Dryad set is ~14.5 GB; a metadata/first-NWB pull is the next
  verification step to settle E1.

---

## RECOMMENDATION — is the mission ready to pre-register + freeze + review + run?

**Not yet. One gate (E1) blocks, and it blocks the design's load-bearing move.** Everything else is ready:
the **pipeline is validated and deterministic (JOB 1)**, and **Allen E2 + same-cell-across-days + per-unit
expression proxies are confirmed present (JOB 2)**. The decision reduces to the **stimulus-basis gate**:

1. **Preferred — verify the Marks & Goard CC0 metadata for E1** (resolve its stimulus-condition count
   from the Dryad metadata/first file). If its naturalistic-movie/grating battery yields ≥~40 held-out-able
   conditions with same-cell-across-weeks tracking, it satisfies **E1 + E2(unit-level, same-day neighbor
   null) + across-day held-out** together → **then freeze + review + run** (this is the cleanest GO path,
   CC0, no task/behavior confound). *Status: the one remaining verification, ~metadata pull.*
2. **Alternative — run on Allen VB 2P only by amending the pre-registration's E1** to the achievable
   8-image basis. **Not recommended as-is:** an 8-image held-out split makes the held-out-stimulus
   anti-expression clincher thin and risks repeating the R2 underpowered near-miss — the exact failure the
   DESIGN's ≥40 threshold exists to prevent. Would require a fresh power analysis before any freeze.
3. **Do not** expand Allen's condition count via behavioral/temporal context (confounds function with
   behavior, violating the claim boundary).

**Crisp status:** JOB 1 = pipeline VALIDATED (deterministic, no method problem). JOB 2 = Allen **E2 GO /
E1 BLOCKED** → mission is **needs-fallback**; the next concrete step is a **Marks & Goard metadata pull to
settle E1**, after which the experiment can be pre-registered, frozen, reviewed, and run. No new large
download, no GPU, no escalation was needed for this readiness assessment.

---

### Honest boundaries
- The JOB-1 pilot is **mechanics validation only** (no across-day, no held-out-stimulus in the fly set);
  its Δ<0 reproduces BIOREC and is **not** a mission negative.
- E1/E2 here are **metadata facts**, not an executed mission analysis; per-value ROI/dF/F extraction and
  the actual re-identification await the gated subset download.
- Allen VB "behavior" is task performance, not a stable trait; this experiment sits on the **function**
  axis only (DESIGN §7): function identity ≠ neural reconstruction; re-identification ≠ causal checkpoint.

```
git add experiments/EXP-INDIV-FUNC/pilot_pipeline.py
git add experiments/EXP-INDIV-FUNC/PILOT_AND_READINESS.md
```
*(Data and derived caches — `.research_data/odor_individuality/derived/pilot_proxy.npz`,
`.research_data/allen_vb2p_meta/*` — stay gitignored. `pilot_result.json` is a deterministic,
regenerable artifact: `python pilot_pipeline.py`.)*

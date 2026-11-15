# CX_DATA_DISCOVERY — Track-C verified data sweep for the NEWDATA01 across-fly unblock + new CX/MB data

**Date:** 2026-11-14 · **PRD:** v2.2 supplemental P0 (Track A unblock + Track C new data) · **Owner:** Track-C discovery agent
**Mandate:** find the specific public data that would (1) UNBLOCK NEWDATA01's across-fly absolute-phase
test and (2) open new validation of still-blocked questions. **Verify ACTUAL retrievability** (retrieve a
header/file/manifest), not availability statements. Do NOT re-audit the known datasets
(000727/001869/000289/000023/001336/001850) or the four request-only plasticity papers
(Stahl/Davidson/Handler/Yamada). Companion to `NEW_DATA_DISCOVERY.md` (prior sweep — not repeated here).

---

## HEADLINE (highest priority: the across-fly unblock)

> **The authors' 000289 analysis code was FOUND and READ — and it establishes that the across-fly
> absolute-phase test CANNOT be unblocked, for a deeper reason than "a registration file is missing."**
> The Basnak/Wilson pipeline (`github.com/mbasnak/analysis_code`, linked from the dandiset as
> `dcite:IsSupplementTo`) contains **no cross-fly PB-glomerulus→EPG-wedge ordering and no stored per-fly
> handedness**. Every quantity it reports is the **within-fly bump–heading OFFSET**
> (`circ_dist(bump_pos, heading)`), and the PB midline that defines the ROI axis is **hand-drawn per fly**
> (`drawpolyline`), with an arbitrary origin and direction. Moreover the bump↔cue offset is a
> **biologically arbitrary per-fly quantity** (set anew each session by plastic ER→EPG synapses — the
> same Wilson-lab result, Fisher et al. 2019, *"Sensorimotor experience **remaps** visual input to a
> heading-direction network"*). So a fixed feedforward connectome model **cannot** predict absolute
> cue-azimuth→bump-phase across flies even with perfect ROI registration. **NEWDATA01's within-fly test
> (its §3b) is the correct ceiling; its honest across-fly NEGATIVE should stand as biology, not a data
> gap awaiting a file.** This is a *verified* resolution, not a manufactured experiment.

---

## 1. PRIMARY — 000289 companion analysis code (the across-fly unblock target)

| field | value (VERIFIED) |
|---|---|
| Artifact | **`https://github.com/mbasnak/analysis_code`** (MATLAB/R, 9.06 MB, default branch `main`, pushed 2023-08-07) |
| Provenance | Linked from DANDI:000289 metadata as `relatedResource` → `{"relation":"dcite:IsSupplementTo","name":"Analysis code"}`. Authors: Basnak, Melanie Ailin; Wilson, Rachel. Desc: *"code to analyze all of my thesis experiments."* |
| Which dataset | 000289 = the **`cue_brightness_experiment/`** subtree (`convert_to_nwb.m` session_description = *"fly presented with visual cues of varying contrast"*, subject_id = `strcat('Fly',num2str(fly))`, imaging_rate 9.18 Hz, PB, GCaMP7f — exact match to the public NWB). |
| Access class | **accessible-code (public, retrievable)** — fetched raw files over HTTPS (proof below). |
| License | **NONE** — no LICENSE file (GitHub `/license` → 404; README empty). All-rights-reserved by default: **readable for understanding, not granted for redistribution.** OBRI reads the *spec*, does not copy the code. |
| Retrieval proof | `GET raw.githubusercontent.com/mbasnak/analysis_code/main/cue_brightness_experiment/{convert_to_nwb.m, continuous_PB_data_analysis.m, ROI_selector.m, open_loop_analysis.m}` → 200, contents read in full. |

**What the code actually does (verified by reading it):**
- **ROI axis = a hand-drawn PB midline.** `ROI_selector.m` draws the midline with `drawpolyline(ax)` (and `imfreehand`); a `glomerulus_number` UI field exists but is **commented out and unused**. There is no per-glomerulus label and no canonical start/direction.
- **NWB `RoiResponseSeries` ROIs = ordered segments of that polyline.** `convert_to_nwb.m`: the ~31–37 ROI masks are `midline_segment_mask{1..n}` built segment-by-segment along `roi(roi_mid).xi/.yi` (the clicked midline points). **ROI index = arc-length position along the hand-drawn midline, in click order.** → confirms the NEWDATA01 diagnosis that ROI index is an ordered spatial axis with a **per-session arbitrary origin and L/R direction**.
- **Bump phase = `fitVonMises(midline_distances, dff)` → `bump_pos`**, i.e. the phase along that same arbitrary midline arc-length (NEWDATA01's k-harmonic phase is the same object).
- **No cross-fly registration anywhere.** Every downstream analysis (`open_loop_analysis.m`, group analyses) uses only the **within-fly offset** `circ_dist(bump_pos, panel_angle/heading)` and its circular variance/precision. The one `flip(dff_matrix)` call is an **`imagesc` display convention** ("flip the matrix to match the fly's heading"), computed per-figure, **not stored**, and not an absolute glomerulus→azimuth map. The y-label "PB glomerulus" is a display label on the midline-segment index.

**Verdict for the across-fly unblock: NOT UNBLOCKED (and not unblockable from these artifacts).**
Two independent gauges block an absolute cue-azimuth→bump-phase comparison across flies:
1. **ROI gauge (data processing):** midline origin + L/R direction — *not standardized* in the authors' code (hand-drawn; glomerulus labeling disabled). Could in principle be re-derived from PB anatomy, but the authors stored nothing to pin it.
2. **Bump↔world offset (biology):** set **anew each session** by plastic ER→EPG synapses, so it is **not a fixed anatomical constant** (Fisher et al. 2019; Kim et al. 2019). A fixed feedforward connectome model predicts a *universal* cue→wedge map that biology does not honor.

→ The across-fly absolute test is **both** gauge-blocked **and** biologically ill-posed under the
fixed-anchor assumption. This *explains* NEWDATA01's observations (per-fly offset resultant length ≈0,
handedness ~2:1, raw cue not beaten). **The honest NEGATIVE stands; the within-fly test is the ceiling.**
Precise ROI-construction spec captured for a follow-up at
`experiments/EXP-NEWDATA01-UNBLOCK/roi_ordering_spec.md` (+ `roi_spec.py`), with the biological caveat
stated — **no model built, no experiment manufactured.**

---

## 2. SECONDARY — ER (ring-neuron) visual receptive fields

Goal: replace NEWDATA01's topographic ER-anchor assumption with *measured* ER visual tuning.

| source | status (VERIFIED) |
|---|---|
| Seelig & Jayaraman 2013 (*Nature*, feature detection / orientation tuning of ring neurons) | Canonical ER-RF paper. **No public raw-data deposit** found (predates DANDI norms; code/figures only). **request-required / unavailable-public.** |
| Fisher, Lu, D'Alessandro, Wilson 2019 (*Nature* s41586-019-1772-4, ER remapping) | Wilson lab (same lab as 000289). 2019 *Nature* → raw calcium is **request-norm**; no DANDI/Zenodo accession surfaced. **request-required.** Note: this paper's result (*experience **remaps** visual input*) is **why the across-fly anchor is not fixed** — see Headline. |
| DANDI / Zenodo sweeps for deposited ER/EB RF calcium | Searched DANDI (exhaustive Drosophila enumeration, §4) and Zenodo API; **no deposited raw ER-receptive-field calcium dataset** found. |

**Verdict:** ER visual receptive fields are **public-data-blocked (request-required / not deposited).**
Even if obtained, they would **only refine the within-fly forward model's anchor** — they would **not**
unblock the across-fly absolute test (the offset is per-fly plastic, per §1). Honest gap.

---

## 3. OTHER central-complex / EPG / ring-attractor FUNCTIONAL datasets (held-out targets for Track A)

Verified via exhaustive DANDI enumeration (§4) + targeted web search.

- **000289 remains the only public, segmented, stimulus-labeled CX functional calcium dataset.** No
  new public EPG/ring-attractor calcium with stimulus + heading surfaced.
- **Seelig & Jayaraman 2015** (*Nature*, EPG heading dynamics), **Turner-Evans 2017/2020**, **Fisher
  2019**, **Kim 2017/2019**: foundational CX functional-imaging papers, but **no public raw-calcium
  repository deposit** found for any (Janelia/HHMI + *Nature/eLife* of that era = code-or-request, not
  DANDI). Classified **request-required / unavailable-public**; not held-out-ready.
- DANDI `000296` (optic-lobe Mi1, 745 GB) and `001205` (Mi1 sparsity) remain **accessible-raw but
  not analysis-ready** (no in-file ROI/stim) — re-confirmed in NEW_DATA_DISCOVERY; optic lobe, off the
  CX/MB focus.

**Verdict:** no NEW CX functional held-out target beyond 000289. Track A's additional-target search on
the *public* CX side is exhausted.

---

## 4. Still-blocked questions — new MB-learning / DopR / retention data (BV01 / PL10 / PL13)

**Exhaustive DANDI enumeration** (search terms `Drosophila`/`fly`/`melanogaster`, full pagination →
**28 unique dandisets**, every Drosophila-named set inspected for assets):

| dandiset | name | status |
|---|---|---|
| 000560 | Calcium imaging of odor responses in the fruit fly **mushroom body** | **EMPTY (0 assets)** — re-confirmed |
| 001369 | Circuit dynamics of the olfactory pathway during **olfactory learning** | **EMPTY (0 assets)** — re-confirmed |
| 000227 | protein hunger neurons | **EMPTY (0 assets)** |
| 002019 | Drosophila oviduct muscle (Suppl. Table 1 only) | **EMPTY (0 assets)** |
| 000212 / 000250 | Drosophila egg-laying **tracking** | behavior tracking, no neural |
| 000247 | Calcium imaging of **egg-laying** related neurons (oviDN) | action-linked, not sensory-evoked / not MB — re-confirmed |
| 001609 | thermosensory projection neuron **anatomy** | anatomy, not functional |
| 001871 | fly navigational responses to odor plume cues | **behavioral navigation**, no MB calcium |
| 002012 | Developmental assembly of presynaptic machinery, olfactory system | **anatomy/development**, not learning-functional |

Web search (DopR1/DopR2 perturbation functional data; repeated-learning/retention calcium; 2024–2026):
**no new public raw/processed dataset.** The MB-plasticity literature continues to deposit **code**, not
raw calcium/ephys; the four decisive papers remain **request-only** (not re-audited).

**Verdict (unchanged, re-verified): BV01 / PL10 / PL13 / DopR stay public-data-blocked.** No new public
data manufactures these. Honest gap — a valid deliverable per §8/§10.1.

---

## 5. Prioritized VERIFIED inventory (one line each)

| # | item | access class | enables which OBRI question | retrieval proof |
|---|---|---|---|---|
| 1 | `mbasnak/analysis_code` (000289 pipeline) | **accessible-code, no license** | FLY11/FLY12 across-fly test → **resolves it as NOT unblockable** (ROI gauge absent + per-fly offset) | raw.githubusercontent GET 200 on 4 files; DANDI `relatedResource` |
| 2 | ER (ring-neuron) visual receptive fields | **request-required / not deposited** | would refine FLY12 within-fly anchor only (not across-fly) | DANDI+Zenodo sweeps negative; 2013/2019 Nature request-norm |
| 3 | Other CX functional calcium (Seelig2015, Turner-Evans, Fisher2019, Kim) | **request-required / unavailable-public** | would add FLY11/FLY12 held-out targets | DANDI enum: none public beyond 000289 |
| 4 | New MB-learning / DopR / retention calcium | **unavailable-public (empty/placeholder or request-only)** | BV01 / PL10 / PL13 | DANDI enum (28 sets): 000560/001369 empty; rest off-target |

---

## 6. Bottom line

- **The across-fly unblock does not exist** — and reading the authors' own code shows *why*: there is no
  cross-fly ROI registration, and the bump↔cue offset is biologically per-fly. **NEWDATA01's within-fly
  ceiling and honest across-fly NEGATIVE are correct and should be preserved.** The precise ROI spec is
  captured so a follow-up can, if desired, attempt a **handedness-marginalized** within-constraints
  analysis — but the absolute test should not be forced positive.
- **ER receptive fields, additional CX functional targets, and all MB-learning/DopR data remain
  public-data-blocked** (request-required or not deposited). Reported as honest, verified gaps.
- **Net new actionable data for Track A/C: none beyond 000289** — but the primary deliverable (a verified
  resolution of the across-fly blocker) is delivered.
</content>

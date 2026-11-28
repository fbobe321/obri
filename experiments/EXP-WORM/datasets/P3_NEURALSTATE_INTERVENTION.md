# P3 — Neural-State + Causal-Intervention Dataset Intelligence

**Agent:** OBRI Dataset-Intelligence Agent P3 (CPU-only, read-only, network-permitting)
**Directive:** Director Directive 2026-11-25 — parallel dataset-intelligence workstream (a201d1c8)
**Date:** 2026-11-25 · **Type:** inspection only (no experiment, no bulk download, no account/login, nothing else touched)
**Sources:** (A) DANDI 000776 Atanas/Flavell brain-wide behavior; (B) Leifer high-throughput optogenetic
perturbations, IEEE DataPort DOI `10.21227/t6b0-bc36`.

Access checks performed live this run: DANDI REST API (metadata + asset list) for A; DOI resolution + IEEE
DataPort landing-page read for B. No raw data downloaded; no account created; no login performed.

---

## Source A — DANDI 000776 (Atanas/Flavell 2023 *Cell*) → **DUPLICATE** (dataset); one design **EXHAUSTED NO-GO**

### 1. Dedup vs OBRI registry — **already registered and deep-verified**
000776 is extensively present in the OBRI registry. It is NOT a new source:
- `docs/ri/DATASET_REGISTRY.json` — entry `DANDI:000776` (Atanas et al. 2023 Cell), CC-BY, repo URL present.
- `experiments/EXP-INDIV-FUNC/FLAVELL_000776_READINESS.md` — full live metadata + streaming structure
  verification (2026-11-22), verdict **Y (MODIFY-scoped)**.
- `experiments/EXP-INDIV-FUNC/FLAVELL_DESIGN.md`, `FLAVELL_POWER.md`, `FLAVELL_POWER_V2.md`,
  `flavell_harness.py` — the **EXP-INDIV-FUNC / Track-D#4·#4b** individual-function design.
- `docs/ri/D3_PRIOR_ART_AUDIT.md`, `D4_REQUIREMENTS_MATRIX.md`, `D7_PROJECT_V_ROADMAP.md`,
  `D9_DIRECTOR_EXECUTIVE_REPORT.md`, `MODEL_DISCRIMINATION_MAP.md`,
  `experiments/EXP-WORM/OPEN_DATA_EXPERIMENT_SEARCH.md` row — all cite it.

**Prior result on the obvious question (do NOT repeat):** the own-vs-foreign individual-function estimand is
**UNDERPOWERED + CONFOUNDED NO-GO** (`FLAVELL_POWER_V2.md`): corrected-estimand MDE 0.075 > 0.05 bar; a
**neural-geometry floor** (shared-map surrogate returns Δ=0.061, CI excl 0) cannot be separated from
individual function at N=38; key finding Δ_pop = R²_own−R²_pop = −0.029 ≤ 0 → a worm's own decoder does **not**
beat the pooled population code. The design was **NOT RUN on real held-out** (pre-committed under-power stop).
Converges with R2/BIOREC. **This individual-function line is exhausted on open data.**

### 2. Access + actual contents — **reachable, streamable (verified live)**
- DANDI API `GET /dandisets/000776/` → `embargo_status: OPEN`, contact Flavell; most-recent published
  version `0.241009.1509` (2024-10-09), `asset_count: 38`, `size: 1,011,743,300,552 bytes ≈ 1.01 TB`.
- Asset list (live): 38 NWB, one per worm, path `sub-<YYYY-MM-DD-idx>-SWF702/..._behavior+image+ophys.nwb`,
  **~26.3–27.0 GB each** (dominated by raw image stacks). Example assets:
  `sub-2022-06-14-13-SWF702/...nwb` (26.94 GB), `sub-2022-06-28-01-SWF702/...nwb` (26.96 GB).
- Analysis-ready per-worm payload (per readiness doc, byte-range streamed): `SignalCalciumImResponseSeries`
  (1600×134 f64 ≈ 1.7 MB) + raw-fluor (~1.7 MB) + ~9 behavior series (1600 f64 ≈ 0.12 MB) + neuron
  IDs/labels/coords. **≈ 3–4 MB real data/worm → usable 38-worm subset well under ~1 GB via remfile/h5py.**
  Streaming access confirmed working in this environment in prior verification; this pass re-confirmed the
  REST metadata + asset manifest only (no re-stream needed — dedup-primary).

### 3. STRUCTURE / PHYSIOLOGY / INTERVENTION / BEHAVIOR
- **PHYSIOLOGY** (whole-brain single-neuron GCaMP, 1600 vol @ 1.667 Hz ≈ 16 min/worm) **+ BEHAVIOR**
  (simultaneous NIR brightfield → velocity signed, angular velocity, body/head curvature, pumping, reversal
  events, forwardness, feedingness, dorsalness — co-sampled on the neural clock) **+ STRUCTURE** (NeuroPAL
  named-neuron identity per worm). **No INTERVENTION** — purely observational / freely-moving.

### 4. Individual-identity + batch metadata
- 38 worms, single strain **SWF702** (genetically identical → variation is developmental/state, not
  genotype). Per-worm NeuroPAL named identities in a common C. elegans name space (AVAL, ASEL, RIM, …);
  ~67–97 identified neurons/worm; cross-worm shared identified set ~45–62. Subject IDs are date-stamped
  (`2022-06-14-13`, `2022-06-28-01`, …) → acquisition batch recoverable from the IDs. **ONE recording per
  worm** (no multi-session/longitudinal axis).

### 5. New hypothesis it enables (distinct from the exhausted line)
The exhausted estimand was *between-individual* (own vs foreign decoder). A genuinely different, still-open
question maps to Biological-Fidelity-Matrix **F5 (Internal state / learning / plasticity — currently
`absent`)**, specifically the *state-dependent modulation* sub-row (not learning — see §8):
**Does identified whole-brain neural state add held-out predictive power over a behavior's own recent history,
and does that lift concentrate at the slow (state/roaming-dwelling, minutes) vs fast (seconds) timescale?**
i.e. a **within-individual, timescale-resolved, state-conditioned neural→behavior decode scored against a
behavior-autoregressive null** — the "does the model need an internal-state variable?" question, not the
"is the map individual-specific?" question.

### 6. Size / processing / feasibility
- Runs **without** the 1 TB raw stacks: stream only the ~3–4 MB processed arrays/worm (< 1 GB total),
  CPU-only ridge/GLM decoders + AR-null baselines. Fully feasible in this environment.

### 7. Small read-only samples — none newly pulled (dedup-primary; prior run already streamed worms 0/1/10).

### 8. Held-out hygiene — **FLAG: in OBRI's touched lineage; no trained-model contamination**
- 000776 **is** in OBRI's touched set (metadata + 3 worms' processed arrays streamed; design + power computed).
  **However no OBRI model was ever trained/tested on it** — EXP-INDIV-FUNC was NOT RUN (under-power stop), so
  there is no frozen test set to contaminate. Risk is **duplication/known-negative**, not leakage.
- The dataset is the **Atanas/Flavell lineage** cited across Track-D/D3/D7 — any new use must (a) be a
  genuinely different estimand from the exhausted own-vs-foreign design, (b) go through the standing
  freeze + adversarial-review gate before any real run, (c) **not** be scored vs 0 (geometry-floor lesson:
  score vs a behavior-AR / shared-map surrogate null), (d) keep inference cluster-robust over the 38 worms,
  (e) carry NeuroPAL ID-confidence as a covariate/filter.
- **Cannot** reach F5's *learning/plasticity* sub-row: one 16-min session/worm, no longitudinal/across-day
  structure → no habituation/associative-learning axis. Caps the claim to *state modulation*, not plasticity.

**Source A verdict: DUPLICATE** (dataset registered + deep-verified; individual-function design exhausted
NO-GO). Still streamable and usable for a **new** state/timescale estimand that the prior work did not test.

---

## Source B — Leifer high-throughput optogenetics, IEEE DataPort `10.21227/t6b0-bc36` → **BLOCKED** (login wall) + weak fit

### 1. Dedup vs OBRI registry — **new to the registry** (not previously catalogued)
No registry hit for `t6b0`, `bc36`, `21227`, or this title anywhere except the FLEET_DASHBOARD line that
describes *this* P3 task. The incumbent causal worm set is **DANDI 001075** (Randi/Leifer single-neuron
optogenetic→whole-brain atlas, in use as the C1–C4 / SNSR-01 testbed) and **DANDI 001623** (Dunn 2025
closed-loop targeted optogenetics) — both already in `OPEN_DATA_EXPERIMENT_SEARCH.md`. This DataPort set is
**different** from both and was not previously inventoried.

### 2. Access + actual contents — **DOI resolves; landing reachable; FILE DOWNLOAD REQUIRES LOGIN → BLOCKED**
- `https://doi.org/10.21227/t6b0-bc36` → 302 → IEEE DataPort page
  *"Closed-Loop Targeted Optogenetic Stimulation of C. elegans Populations Dataset."*
- **Full title:** "Data for a high-throughput method to deliver targeted optogenetic stimulation to moving
  C. elegans populations." **Authors:** Mochi Liu, Sandeep Kumar, Anuj Sharma, Andrew Leifer (Princeton).
  (The Liu et al. 2022 closed-loop-instrument methods paper.) **License:** CC-BY-4.0.
- **Files:** `liu-closed-loop-dataset.tar` (**285.37 GB**) + Readme (3.54 KB) + figure-generation instructions
  (1.13 KB). Per-experiment folders hold: `CameraFrames.mkv`, `labview_parameters.csv`,
  `labview_tracks.mat`, `timestamps.mat`, `ConvertedProjectorFrames/`, `tags.txt`, camera/projector
  distortion PNGs.
- **ACCESS BARRIER (named):** despite the "Open Access" label, IEEE DataPort states *"Open Access dataset
  files are accessible to all logged in users"* — download **requires a free IEEE account + login**. Per hard
  constraint (no account creation / no login anywhere), **the files cannot be retrieved by this agent.**
  Landing/metadata only. → **BLOCKED.**

### 3. STRUCTURE / PHYSIOLOGY / INTERVENTION / BEHAVIOR
- **INTERVENTION + BEHAVIOR**, no neural readout. Closed-loop targeted **excitatory** optogenetic stimulation
  of the mechanosensory touch circuit in freely-moving populations, with camera-tracked behavior (LabVIEW
  tracks, timestamps, projector-target frames). **No whole-brain imaging; no silencing; no physiology.**

### 4. Individual-identity + batch metadata
- Per-experiment folders = population tracking sessions (multiple animals/frame); `labview_tracks.mat` +
  `tags.txt` + `timestamps.mat` encode per-track identity and stimulus timing within a session. Cross-session
  individual identity not expected (freely-moving populations, no NeuroPAL). Full batch structure not
  inspectable without the (login-gated) tar.

### 5. New hypothesis it would enable (if access existed)
Large-scale **causal sensorimotor prediction**: predict the behavioral response (reversal/turn probability,
velocity change) to a timed, body-region-targeted touch-circuit stimulus delivered relative to ongoing
behavior — a big biological *intervention* benchmark for a sensorimotor forward model.

### 6. Size / processing / feasibility
- 285 GB single tar; behavioral-video + tracks. Even with access, a first pass would need the README to
  locate the extracted per-event tracks (MB-scale) rather than the MKV video. Not runnable now (login wall).

### 7. Small read-only samples — **none obtainable** (download gated behind account login; constraint-barred).

### 8. Held-out hygiene — no overlap with OBRI held sets (never ingested); distinct from 001075/001623.

**Source B verdict: BLOCKED** — metadata/landing reachable and newly catalogued, but file access requires a
free IEEE account + login that this agent is barred from creating. Additionally a **weak fit** for the primary
causal need: it is **behavioral-only excitatory targeted stim** (matches the W3 "stimulation-only, no
silencing" wall; `OPEN_DATA_EXPERIMENT_SEARCH.md`), not same-animal whole-brain and not the two-hop silencing
contrast B1 seeks. Owner-side: if the owner logs in and exports the tar (CC-BY), it becomes a candidate
causal-sensorimotor behavior benchmark.

---

## Recommended ONE executable experiment across the two

**EXP-WORM-STATE01 — Within-individual, timescale-resolved neural-state sufficiency for behavior (DANDI 000776).**
Source B is unavailable (login wall) and behavioral-only, so the single executable item sits on Source A, but
deliberately on the **F5 internal-state** estimand the prior Flavell work did **not** test (not the exhausted
own-vs-foreign individuality line).

- **Question / estimand.** Per worm, held-out in time: does identified whole-brain neural state add predictive
  R² for each behavior series **over a behavior-autoregressive baseline**, and is the lift larger at slow
  (state/roaming-dwelling, minutes) than fast (seconds) timescales? Report
  Δ = R²(neural+behaviorAR) − R²(behaviorAR), per timescale band, per behavior (velocity, reversal,
  curvature, feedingness).
- **H0 (honest prior).** On minutes-scale calcium a worm's behavior is largely predictable from its own
  recent behavior; neural state adds a *modest* slow-timescale lift at most. A null/small Δ is a valid,
  publishable internal-state-fidelity result and is reported sign-agnostically (converges with the F5 `absent`
  status and the geometry-floor lesson).
- **Held-out protocol.** Within-worm **held-out-time** blocks (contiguous forward-chaining splits; no
  shuffling across the split) **and** leave-one-worm-out for the pooled identified-neuron model.
  Cluster-robust inference over the 38 worms. Scored vs the **behavior-AR null** (never vs 0). NeuroPAL
  ID-confidence as covariate/filter. CPU-only ridge/GLM on the streamed ~3–4 MB/worm arrays (< 1 GB total).
- **Leakage safety.** (1) No OBRI model was ever trained on 000776 → no prior-test contamination. (2) Distinct
  estimand from the exhausted EXP-INDIV-FUNC design (sufficiency-over-AR, timescale-resolved — not
  individual-specificity). (3) Standing **freeze + adversarial-review gate before any real run**; power
  pre-registration first (reuse the EXP-INDIV-FUNC lesson that N=38 is marginal between-worm but adequate for
  within-worm continuous decode at unit level). (4) Observational data → claim is *state-modulation
  sufficiency*, **not** causal and **not** learning/plasticity (no longitudinal axis in 000776).
- **Why not Source B.** Login-gated (constraint-barred) and behavioral-only excitatory stim (W3 wall); not the
  two-hop silencing B1 needs. Re-evaluate only if the owner exports the CC-BY tar.

---

### ≤8-line summary
1. **A — DANDI 000776 (Atanas/Flavell):** DANDI API reachable; 38 NWB, ~27 GB each, 1.01 TB; processed
   arrays streamable (~3–4 MB/worm, <1 GB usable). PHYSIOLOGY+BEHAVIOR+NeuroPAL identity, no intervention.
2. **A verdict = DUPLICATE** — already registered + deep-verified; the own-vs-foreign individual-function
   design is an EXHAUSTED underpowered+confounded NO-GO (do not repeat).
3. **B — Leifer t6b0-bc36 (IEEE DataPort):** DOI resolves, landing reachable; Liu/Leifer closed-loop targeted
   optogenetics; one 285 GB tar + README; INTERVENTION+BEHAVIOR, excitatory, no neural readout.
4. **B verdict = BLOCKED** — "Open Access" but file download requires a free IEEE account + login (barred by
   no-account constraint); also behavioral-only, not the two-hop silencing B1 seeks (W3 wall).
5. **Best experiment:** EXP-WORM-STATE01 on 000776 — within-individual, timescale-resolved neural-state
   *sufficiency over a behavior-AR null*, held-out-time + leave-one-worm-out, cluster-robust, CPU-only.
6. **New vs duplicate:** A = DUPLICATE dataset but a NEW (F5 internal-state) estimand distinct from the
   exhausted line; B = NEW to the registry but BLOCKED/weak-fit. No new causal silencing data found.
7. **Held-out hygiene:** A is in OBRI's touched lineage but never trained on (no leakage; dedup risk only);
   B never ingested. Score vs AR/surrogate null, never vs 0; freeze+review before any run.
8. Inspection only — read-only; no download, no account/login, no experiment, B1/receptor-sign untouched.

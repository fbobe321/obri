# LEARN02 — INDEPENDENT REVIEW (OBRI PRD v2.3 §7/§9/§11)

**Reviewer:** OBRI Independent Reviewer (did NOT implement EXP-LEARN02) · **Date:** 2026-11-17 ·
**Target:** EXP-LEARN02 — a stronger biological learning target (single-trial task-EVOKED 44-region
dF/F maps + movement kinematics, DANDI 001425 BraiDyn-BC). **This is a GATE-FAIL / preserved negative:
no positive claim; STEP 2 was NOT run.** · **Verdict reviewed:** "GATE FAILED (condition c) → STOP;
STEP 2 not run; honest *sharper* negative — the obstacle is the drift-confounded across-day axis, not a
weak target." · **Director status:** PENDING REVIEW.

## Bottom line
**The GATE-FAIL is SOUND and the "sharper negative" framing is HONEST — with two qualifications, no
BLOCKER, no MAJOR that flips the verdict.** The load-bearing call — gate (c) FAIL because the only
across-day neural change that tracks behaviour (evoked-map **amplitude**, r=0.68 with sr_gain) is **not
separable from the UV-isosbestic across-day channel** — is correctly computed, and it **survives a
stronger control than the one the experiment implemented**: regressing the UV across-day trajectory out
of the blue trajectory (the very rescue the RESULTS doc names as future work) collapses the blue↔behaviour
association to a partial correlation of **0.22 (< the 0.3 bar)**. So the FAIL is if anything **more robust**
than the magnitude-only control shows. The "stronger-target, real-signal" half of the story is genuine
(split-half r=0.96, held-out single-trial decode R²>0, persistence r=0.88, 6× subject identifiability) and
materially better than LEARN01 (all R²≤0). The decision to STOP rather than run STEP 2 is **justified**:
STEP 2's learned-state correction is built on exactly the across-day forelimb-map quantity shown to be
drift-confounded, so it could only have reproduced a confounded-negative — confirmatory, not informative.

**Qualifications (both MINOR):** (1) the mechanistic label **"photobleaching"** is over-specified — blue
and UV across-day slopes are **anti-correlated** (r=−0.70; learners: blue↑/UV↓), which is **not** the
co-directional monotone decay of true bleaching; the honest label is "an isosbestic-captured, behaviour-
aligned *non-neural* across-day confound," which the doc's paired "/ hemodynamic drift" partly covers.
(2) This is a **feasibility GATE-FAIL** (STEP 2 never executed), a *different kind* of negative from
LEARN01's ran-and-failed experiment; "sharper/more informative negative" is true **as a diagnosis of where
the obstacle sits**, and the doc keeps that distinction, but it must not be read as a tested-and-failed
learned-state checkpoint. **Plus one consistency nit:** the RESULTS headline split-half reliability
(**0.977 / "0.98"**) does not match the committed JSON (**0.9639**); every other narrative number matches
the JSON exactly — cite the committed 0.964.

Evidence-ceiling honesty is **OK** (no memory/weights/engram/mind-upload creep; mesoscale ≠ single-neuron
explicit). Provenance **OK** (3 tracked files, no large data, CC-BY, mouse = no PII). **`pytest -q` → 13
passed.**

---

## Check 1 — Gate (a) SIGNAL: is it real, or leakage? **OK**
- **Evoked-map reliability.** Split-half map r = **0.9639** (committed JSON), region-shuffle null **0.0115**
  → reliable by a huge margin. (The RESULTS doc cites 0.977/0.98 — a narrative/artifact mismatch, see
  Consistency nit; the conclusion is unaffected.)
- **Held-out-TRIAL single-trial decode, not leakage.** Interleaved 2-fold **within each session** (no trial
  appears in both train and test), ridge standardised on **train** mu/sd only (`ridge_fit` `:169`), pooled;
  label-shuffle null built by permuting **train** labels. RT R²=**0.0471** vs shuffle **−0.103**; peak-lever
  R²=**0.0332** vs shuffle **−0.113** (`result:144–157`, recomputed, match). The evoked window `[0,1]s`
  post-pull and baseline `[−1,−0.3]s` are **fixed relative to `pull_onset`, independent of the decoded
  kinematic**, so the map is not constructed from the label — this is genuine movement-related cortical
  signal, not circularity. **Materially better than LEARN01** (all absolute R²≤0). The improvement claim is
  real. **Verified.**
- *Nuance (not a defect):* decoding RT/lever from a movement-evoked cortical map is "movement from movement-
  related activity" — real signal but **not a memory/learned-state signal**; the doc does not claim it is.

## Check 2 — Gate (c) FAIL: is the STOP justified? (the load-bearing call) **SOUND**
This is the highest-risk check. Verdict: **the FAIL honestly follows, the UV control is fair and applied
as in the reviewed LEARN01 pipeline, the rescues are fair, and the STOP is the right call.**
- **What tracks behaviour fails the drift control.** The only across-day neural change correlating with the
  behavioural curve is the **amplitude** metric: blue forelimb-amplitude slope vs sr_gain r=**0.681**
  (learners mean +0.0229 vs non-learners −0.0166, correct direction). But `blue_mean_abs_slope`=**0.0205** <
  `uv_mean_abs_slope`=**0.0335** → `blue_exceeds_uv_drift = False`. The experiment **explicitly refuses to
  credit** this amplitude metric (`:524` "bleaching-prone … NOT load-bearing") — the correct lesson from
  LEARN01. **Verified, recomputed exactly.**
- **Drift-robust rescues also fail, fairly.** (i) amplitude-normalised PATTERN change: blue 0.01363 < UV
  0.01604 (`blue_exceeds_uv=False`), and its behaviour-tracking is weak/negative (r=−0.35). (ii) scale-
  invariant DECODABILITY change tracks only r=0.228 (<0.3). Gate (c) PASS requires `robust_tracks AND
  robust_beats_uv`; `robust_beats_uv=False` → **FAIL** regardless of the (ambiguous, |−0.35|) pattern-track
  term. **Recomputed → False, matches JSON.** The UV surrogate is built by the **same pipeline** (same
  baseline-subtracted peri-pull map on `dFF_V`, same per-session forelimb norm), i.e. the same fair same-
  pipeline control the LEARN01 review accepted. **Verified.**
- **I ran the stronger control the doc names as future work.** "regress the per-region UV across-day
  trajectory out of blue, then test the residual." Subject-level analog (n=8 amplitude slopes): blue↔UV are
  **anti-correlated r=−0.70**; after removing UV, blue↔sr_gain drops from 0.68 to **partial r = 0.219 /
  residual r = 0.112 — below the 0.3 bar.** So the stronger control **does not rescue (c); it confirms the
  FAIL.** The across-day blue signal is not independent of the isosbestic across-day factor. **This is a
  point IN FAVOUR of the experiment — its conclusion is more robust than its own (magnitude-only) control
  demonstrates.**
- **Is the STOP right, or could STEP 2 have been informative?** The hard-gate rule (ANY fail → stop) is
  pre-declared in the experiment docstring (`:11–22`). STEP 2's "learned-state correction" is fit on the
  subject's across-day forelimb evoked map — **the exact quantity gate (c) just showed is drift-confounded**
  — and carries its own UV surrogate, which would then match it → a `STEP2 NEGATIVE/CONFOUNDED` echoing
  LEARN01. Running it would be **confirmatory, not informative**, and invites over-reading a pre-control
  "helps" number. **Stopping is the correct, cleaner call.**
- **Mechanistic-label caveat (MINOR, see Framing):** because blue↑/UV↓ for learners (anti-correlated), the
  confound is **not** classic photobleaching (which is co-directional); call it an "isosbestic-captured
  behaviour-aligned non-neural across-day confound." The gate conclusion is unaffected.

## Check 3 — Gate (e) PERSISTENCE / subject identifiability (0.75 vs 0.125): is it sound? **OK (one caveat)**
- **Correctly computed.** Within-subject across-day map r=**0.881**; identifiability = leave-one-session-out,
  nearest **subject-template** (mean of that subject's *other* sessions) by map correlation → **0.75**
  (30/40), chance 1/8=**0.125**, **6×** (`:581–593`, recomputed, match). The template excludes the held-out
  session, so **session identity is not leaking trivially**; different days are compared. **Sound.**
- **Real sub-finding, correctly scoped.** It genuinely shows a reproducible, subject-specific *persistent*
  cortical representation, and the doc does **not** equate it with learning/memory/engram.
- **Caveat (MINOR):** `cross_subject_map_r`=**0.756** is high — the evoked map is largely a **shared,
  stereotyped forelimb/motor map**; the subject-specific increment is a **modest 0.125 correlation gap**
  (0.881 vs 0.756). 6× identifiability is real but rides on that modest increment plus plausibly **stable
  anatomy / ROI-alignment / expression** signatures per mouse — i.e. identifiability could be partly
  *technical/anatomical identity*, not a functional memory trace. The doc's "persistent subject-specific
  representation" survives this; it should simply avoid any drift toward reading it as a learned/memory
  state (it currently does).

## Check 4 — Leakage / held-out integrity. **OK**
- **Held-out trials:** interleaved within session, no trial in both folds; ridge mu/sd from **train** only
  (`:169`, `:325`); label-shuffle permutes **train** labels. **Verified.**
- **Held-out sessions:** train a subject's earlier days → predict the **LATEST** day (`:366–391`); genuinely
  future session. Best cross-session R²=**+0.0078** — **razor-thin** (MINOR: gate (b) PASS leans on a value
  at the noise floor; LOSO is negative, RT −0.097 / lever −0.119). The doc is candid ("marginal-to-absent").
  Because (c) fails and halts the gate, (b)'s marginality does not change the outcome; if anything the near-
  absent cross-session generalisation **reinforces** the overall negative. **Verified / MINOR candor point.**
- **Leave-subject-out:** whole subject held out of train (`:404–405`). **Verified.**
- **Nulls:** region-shuffle (reliability) and label-shuffle (decode) correct; UV-isosbestic surrogate = same
  pipeline. **Verified.**
- **Fits inside folds; no fake-session splits:** splits are by trial-fold, by day, and by subject — never a
  single recording cut into fake sessions (PRD §11). **Verified.**
- **Determinism:** single seeded `rng`, sessions **sorted before iteration** (`:273`) so network completion
  order cannot perturb CV splits. **Verified.**

## Check 5 — Framing honesty: is "sharper negative — drift not weak target" supported? **OK (qualify)**
- **Supported, and understated.** "Not a weak target": split-half 0.96, decode R²>0, persistence 0.88,
  identifiability 6× — all real and > LEARN01. "Obstacle is drift": the isosbestic tracks behaviour at
  r=**−0.86** (stronger than blue's +0.68) and the partial correlation kills the blue signal (0.22). The
  diagnosis that the across-day axis — not target weakness — is the obstacle is **well evidenced**.
- **Qualification 1 (gate-fail ≠ ran-and-failed):** LEARN02 **stopped at the gate**; STEP 2 never ran. It is
  a **feasibility-ceiling** negative (the *precondition* — a drift-separable across-day learning signal — is
  absent), not a tested-and-failed learned-state checkpoint. "Sharper/more informative than LEARN01's
  negative" is legitimate **as a localisation of the obstacle**, and the doc scopes it to "the *learning-
  related across-day component* remains drift-confounded" (honest), but the director should keep this
  gate-fail-vs-experiment distinction crisp so "sharper negative" is not misread as a stronger *disproof*.
- **Qualification 2 (mechanistic label):** "photobleaching" (RESULTS `:50`, `:20`, `:52`) over-specifies;
  see Check 2. MINOR.
- **"Evidence gap → skip" is the honest characterisation** of a hard-gate stop (no manufactured STEP-2
  numbers), given STEP 2 could only confirm the confound.
- **Evidence-ceiling honesty OK:** `not_claimed` = {causal, individual-memory-state, single-neuron/synaptic,
  engram, mind-upload}; mesoscale≠single-neuron, decoding≠memory, "evoked map is a functional response, not a
  stored weight" all explicit. No creep.

## Check 6 — Provenance / data safety. **OK**
- `git ls-files` under the experiment = exactly **3 tracked files** (`exp_learn02.py`, `result_learn02.json`,
  `tests/test_learn02.py`). **No `.nwb/.h5/.hdf5` committed.** (Two `.npz` in the repo belong to other
  experiments — EXP-BM-FLY-ACTIVITY / EXP-BM-HUMAN-CALCIUM — not LEARN02.) Streamed **1.5 GB** (< the test's
  4 GB ceiling; raw ~18 GB stacks never materialised, per `streaming_note`). CC-BY-4.0, token-free
  OpenAccess, subject = mouse → no PII. The derived per-trial cache is `/tmp` only (not committed).
  **Verified.**

---

## What I verified myself (log)
1. `.venv/bin/python -m pytest tests/test_learn02.py -q` → **13 passed, 0 failed.**
2. Recomputed from committed JSON: gate (a) split-half 0.9639 / null 0.0115; RT decode 0.0471 vs −0.103;
   lever 0.0332 vs −0.113. Gate (c): blue mean-abs 0.0205 < UV 0.0335; blue-amp↔sr_gain **r=0.6815**
   (matches JSON); pattern blue 0.01363 < UV 0.01604; dec-track 0.228; reconstructed `robust_tracks=True,
   robust_beats_uv=False → gate_c PASS=False` (matches). Gate (e): within 0.881, cross-subj 0.756, ident
   0.75/0.125=6.0. **All internal numbers reconcile.**
3. **Found the discrepancy:** RESULTS split-half **0.977/0.98** vs committed JSON **0.9639**; all other
   narrative numbers match the JSON exactly.
4. **Ran the stronger control myself:** blue↔UV amplitude slopes **r=−0.70** (anti-correlated); UV↔sr_gain
   **r=−0.86**; partial corr blue↔sr_gain | UV = **0.219**; residualised blue↔sr_gain = **0.112** → the
   UV-residualisation rescue the doc names **confirms the FAIL**, it does not flip it.
5. Read `exp_learn02.py` end-to-end: confirmed train-only standardisation, interleaved within-session folds,
   train-earlier→predict-latest cross-session, LOSO, same-pipeline UV surrogate, deterministic sorted
   iteration, no raw-stack reads, hard-gate short-circuit before STEP 2.
6. `git ls-files` + repo-wide large-file grep → 3 tracked LEARN02 files, no committed data; targets clean vs
   HEAD; **I did not re-run the streaming experiment** (no result drift to restore).

## Corrections handed to the director (I did NOT edit the experiment — independence)
- **MINOR (consistency):** reconcile the split-half reliability — RESULTS says 0.977/"0.98", committed JSON
  says **0.9639**; cite the committed value.
- **MINOR (mechanistic label):** replace "photobleaching" with "isosbestic-captured behaviour-aligned
  non-neural across-day confound" — blue/UV across-day slopes are **anti-correlated**, inconsistent with
  simple co-directional bleaching. Gate conclusion unchanged.
- **MINOR / STRENGTHEN (recommended, confirms not flips):** add the **UV-residualisation / partial-
  correlation** result (blue↔sr_gain | UV = 0.22 < 0.3) to the RESULTS and JSON — it makes the gate-(c)
  control airtight and pre-empts the "magnitude-only control is too conservative" critique.
- **MINOR (candor):** state explicitly that gate (b) PASSES only on a **razor-thin +0.008** cross-session
  R² (LOSO negative) — near-absent cross-session generalisation; this reinforces, not undermines, the
  negative.
- **MINOR (framing):** keep the **gate-fail (feasibility ceiling) vs ran-and-failed-experiment** distinction
  crisp around "sharper negative," and note the gate-(e) identifiability increment is **modest** (within
  0.881 vs cross-subject 0.756) and may partly reflect stable anatomy/alignment, not a functional trace.

## Verdict
**GATE-FAIL: SOUND. Sharper-negative framing: HONEST (understated), needs only the two MINOR
qualifications above. Gate-(c) justification (highest-risk): the STOP is JUSTIFIED and the FAIL is robust
to a stronger control I ran myself. 0 BLOCKER, 0 MAJOR, 5 MINOR. No mind-upload / engram / synaptic creep.**

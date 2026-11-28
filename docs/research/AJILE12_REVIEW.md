# EXP-AJILE12 — Independent Review (OBRI PRD v2.3 §7/§11)

**Reviewer:** OBRI Independent Reviewer (did NOT implement EXP-AJILE12). **Date:** 2026-11-17.
**Targets:** `experiments/EXP-AJILE12/exp_ajile12.py`, `experiments/EXP-AJILE12/result_ajile12.json`,
`tests/test_ajile12.py`, `docs/research/AJILE12_RESULTS.md`, `data-manifests/ajile12_dandi000055.yaml`.
**Verdict:** the **preserved-negative, UNDERPOWERED** result **STANDS as an honest finding.** No BLOCKER,
no MAJOR. Four MINOR self-description / statistics inaccuracies (corrections for the director below); none
changes a number or the conclusion. Evidence-ceiling honesty: **PASS**.

> Note: the task brief referenced `result_ajile12.json` at repo root; the committed artifact is at
> `experiments/EXP-AJILE12/result_ajile12.json` (no root copy exists). Reviewed the committed one.

## Severity rollup
- **BLOCKER: 0**
- **MAJOR: 0**
- **MINOR: 4** (decoder self-mislabel in result JSON; permutation null is window-level not reach-grouped as
  the doc states; bootstrap CI resamples windows not reach-pairs; no permutation p on the within-day gate)
- **OK:** all remaining checks (leakage, session integrity, subject separation, zero-shot integrity,
  NaN/decoder handling, provenance, evidence ceiling).

## What I verified myself (log)
1. **Re-ran `pytest tests/test_ajile12.py -q` → 17 passed.** (Doc's "17/17" matches.)
2. **Recomputed all three aggregate AUC means from per-subject values** (`.venv/bin/python`, read the
   committed JSON): within-day 0.6123, zero-shot 0.5405, small-calib 0.5266 — exact match to the reported
   `summary_within_subject_cross_session` means (Δ < 1e-9). Per-subject: within-day 0.688/0.528/0.622,
   zero-shot 0.561/0.524/0.536, small-calib 0.543/0.516/0.521 — all match RESULTS.md.
3. **Read the permutation code** (`exp_ajile12.py:296-304`): `rng.permutation(y)` shuffles individual
   window labels → window-level, NOT reach-grouped.
4. **Confirmed DANDI provenance independently** via the DANDI API (`/dandisets/000055/versions/draft/info/`):
   name = "AJILE12: Long-term naturalistic human intracranial neural recordings and pose", license =
   `spdx:CC-BY-4.0`. Matches manifest and result JSON.
5. **Confirmed no raw data committed:** `find experiments/EXP-AJILE12 -name '*.nwb'/-'*.h5'/'*.hdf5'` → none;
   dir holds only `exp_ajile12.py`, `result_ajile12.json`, `__pycache__`. `mb_streamed` per session
   235–288 MB vs 13–16 GB full files (<2% of file).
6. **Checked evidence-ceiling text** for decode→memory/upload/synapse creep: only disclaimer occurrences.
7. **Confirmed targets are committed & clean** (`git diff HEAD` empty; last commit `d330bef`). No cosmetic
   result drift to restore. I did NOT re-stream the NWB files (optional/slow); metrics verified from the
   committed JSON, which fully determines every reported number.

## Per-check findings

### 1. Is the negative INTERPRETABLE or an artifact? — **OK (honestly qualified)**
The negative is honestly framed as *underpowered*, not as proof transfer is impossible. RESULTS.md:44-46
states explicitly: "the within-day ceiling is itself only weakly above chance (0.61 mean; sub-02 at 0.53),
so the competent-baseline gate is marginal… this is therefore 'no evidence for zero-shot transfer at this
scale,' NOT evidence that transfer is impossible." The marginal within-day gate is reported honestly
(sub-02 within-day AUC 0.528, CI [0.358, 0.689] straddles chance). Zero-shot perm p-values (0.224 / 0.375 /
0.347) are reported as non-significant. No over-reading found. **The competent-baseline gate is correctly
labeled MARGINAL.**

### 2. Leakage / session integrity — **OK**
Cross-session splits are genuine different days: day-0 `ses-3` asset ≠ held-out `ses-4` asset
(`exp_ajile12.py:66-73`, distinct asset UUIDs per subject); `session_id` "3" ≠ "4" in every subject's result;
hard assert `ma["session_id"] != mb["session_id"]` (`:321`) and test `test_genuine_different_day_sessions`.
Never a single-recording split. CAL (`Xb[:32]`) vs EVAL (`Xb[32:]`) disjoint by construction, plus a
runtime set-overlap assert on rounded feature tuples (`:368-369`). No train/test window overlap.

### 3. Subject separation — **OK**
Within-subject cross-session only; the aggregate is a mean of 3 per-subject AUCs, subjects never pooled.
`same_subject_same_channels` asserted (`:322`); each subject's train/test carry the same `subject` id.
Cross-subject transfer explicitly **data-blocked** ("NOT attempted — per-subject montages differ", not
faked). Note: the good-channel subset is index `[1..20]` for all three subjects — this is coincidence of
"first 20 good indices," not pooling; the montages are physically distinct, which is exactly why
cross-subject is blocked. Not a defect.

### 4. Zero-shot integrity — **OK**
Zero-shot uses the frozen day-0 norm + day-0 ridge weights, no refit (`:349-350`); `w0` built on day-0 only
(`:326-327`), `zeroshot_decoder_is_day0_frozen` asserts `array_equal(checkpoint["w"], w0)` AND finite
(`:375-376`). Small-calibration is a **separate column** (`cross_session_smallcalib`), never blended into the
zero-shot number; it re-estimates per-feature norm from the UNLABELED CAL block (`standardize_params(Xcal)`,
`ycal` ignored, `:358`) and re-uses the frozen day-0 weights. CAL/EVAL disjoint. Confirmed separate keys with
distinct values in every subject.

### 5. NaN-handling + decoder — **OK**
NaN-window rejection is sound and minimal: any window with non-finite ECoG is dropped
(`:177-179`); logged counts are 1/0/0/0/0/0 across the six streamed sessions — negligible, not biasing.
Decoder is ridge on ±1 labels via closed-form `np.linalg.solve(XᵀX + λI, Xᵀy)` (`:213-217`) — deterministic,
no divergence. λ selected by **day-0** grouped CV only (`select_lambda(Xa, ya)`, `:326`); within-day ceiling
selects its own λ on CAL only (`:342`); held-out EVAL never touches λ selection. Legitimate.

### 6. Baseline / statistics honesty — **OK, with MINOR caveats (findings C2–C4)**
Bootstrap CIs on every regime; reach-grouped 5-fold CV (`grouped_cv_auc`, `:224-238`) groups each
(move,rest) pair so no reach leaks across folds — used for λ/`day0_cv_auc`. N and power limits flagged
(N≈40 events, 20 ch, 3 subjects). Caveats: the **reported permutation null is window-level, not
reach-grouped** (finding C2); **bootstrap CIs resample individual windows, not reach-pairs** (C3); **no
permutation p on the marginal within-day gate** (C4). All MINOR and conclusion-neutral.

### 7. No bulk download / provenance — **OK**
`mb_streamed` 235–288 MB per session vs 13–16 GB full files; `duration_s` 86400 s (24 h) confirms these are
the real long recordings, not clips. No `.nwb`/`.h5`/`.hdf5` committed; largest committed artifact is the
23 KB script. Manifest records DANDI 000055, CC-BY-4.0, de-identified subject labels only,
`bulk_download: false`, `raw_data_committed: false` — all independently confirmed (verification log #4).

### 8. Evidence-ceiling honesty (the big one) — **PASS**
No decoding→memory/identity/weights/upload creep anywhere. The ceiling is stated in the script docstring
(`:33-39`), the result JSON `evidence_ceiling`, and RESULTS.md:7-10, each explicitly: "NOT memory, identity,
personality, synaptic weights, or mind-upload. ECoG channels / band-power features / decoder params are NOT
neurons or synapses." Evidence class = `held_out → cross_session_biological_generalization` of movement
state, consistent with PRD v2.3 §10. Every memory/upload/synapse mention is a disclaimer. No mind-upload
claim.

## MINOR findings — exact corrections for the director (reviewer does NOT edit the experiment)

- **C1 — result JSON mislabels its own decoder.** `result_ajile12.json` `task.decoder` =
  "L2 logistic regression (numpy, deterministic GD)", `task.baseline` = "within-day band-power logistic",
  and `design.frozen_checkpoint` = "logistic weights serialized". The code and the reported numbers are
  from **ridge/LDA** (closed-form `fit_ridge`), as RESULTS.md:24 correctly states ("replaced an unstable GD
  logistic"). The committed result's self-description is **stale** — it names the replaced method. Numbers
  are unaffected (they are the ridge run). *Correction:* in `exp_ajile12.py:main()` set
  `task.decoder` → "ridge/LDA (closed-form, day-0-CV-selected λ)", `task.baseline` → "…within-day
  band-power ridge…", and `design.frozen_checkpoint` → "…ridge weights serialized…", then re-emit the JSON.

- **C2 — permutation null is window-level, not "reach-grouped."** `perm_null_auc` (`:296-304`) does
  `rng.permutation(y)` over all EVAL window labels. RESULTS.md:25 & :39 call it a "reach-grouped permutation
  null." Window-level shuffling breaks the move/rest pairing and is, if anything, anti-conservative (easier
  to reach significance) — yet the result is still non-significant, so the negative conclusion is robust.
  *Correction:* either reword RESULTS.md to "label-shuffle permutation null (window-level)", or permute at
  the reach-pair level (swap whole (move,rest) pairs) to match the stated method.

- **C3 — bootstrap CIs resample windows, not reach-pairs.** `boot_ci` (`:283-293`) resamples individual
  EVAL windows i.i.d., ignoring that each reach contributes a correlated (move,rest) pair; this mildly
  understates CI width. Immaterial — CIs already span chance. *Correction:* reach-pair cluster bootstrap for
  a fully honest interval.

- **C4 — no permutation p on the within-day gate.** Only `cross_session_zeroshot` carries `perm_p_value`.
  The within-day ceiling is the "competent-baseline gate" and is marginal (sub-02 AUC 0.528); a permutation
  p there would substantiate the "marginal" label the doc already uses. *Correction (optional):* add
  `perm_null_auc` to `within_day_ceiling`.

## Bottom line
**The underpowered-negative verdict STANDS as an honest result.** The experiment correctly establishes:
genuine different-day cross-session design, strict zero-shot (no-refit, frozen finite day-0 weights),
small-calibration kept in a separate unsupervised column, within-subject-only separation with cross-subject
honestly data-blocked, bounded streaming with no raw data committed, and a disciplined evidence ceiling with
no memory/upload creep. The negative (zero-shot AUC ≈ 0.54) is correctly qualified as *no signal to transfer
at this scale* because the within-day ceiling (≈ 0.61, sub-02 at chance) is itself marginal — NOT as
evidence that transfer is impossible. The four MINOR items are self-description / statistics-reporting
polish for the director; none alters a number or the conclusion.

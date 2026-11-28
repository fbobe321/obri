# EXP-IBL01 — Independent Adversarial Review (PRD v2.3 §9)

**Reviewer:** OBRI Independent Reviewer (did NOT implement EXP-IBL01). **Date:** 2026-11-17.
**Targets reviewed:** `experiments/EXP-IBL01/exp_ibl01.py`, `experiments/EXP-IBL01/result_ibl01.json`,
`tests/test_ibl01.py`, `docs/research/IBL01_RESULTS.md`, `data-manifests/ibl_bwm_repeated_site.yaml`,
`docs/research/IBL00_ACCESS.md`.
**Evidence class under review:** `cross_session_biological_generalization` (a DECODING / state-estimation result).
**Method:** code read + `pytest tests/test_ibl01.py -q` (15/15 pass) + independent recomputation of every headline
number from the committed JSON. I did NOT edit the experiment. Corrections below are for the director.

## Bottom line
- **(a) Within-session stimulus-side positive (LP AUC 0.751, PO 0.662; 100% beat pseudo-null): STANDS.** Well controlled.
- **(b) Cross-animal FROZEN-decoder transfer negative (LP 0.485, PO 0.407; 0% beat null): STANDS, needs qualification.**
  The common space is a *relative* (per-animal min–max) depth normalization, not absolute-depth-anchored; the negative is
  established *for a relative-depth-binned frozen readout*. The honest "not proven under any alignment" caveat is present.
- **(c) Individual-specificity conclusion (gap +0.245/+0.297 full, +0.105/+0.197 matched): STANDS at matched resolution,
  needs qualification.** The matched-depth-bin gap is a fair apples-to-apples comparison, but "individual-specific neural
  **state**" overreaches: the gap mixes biological individuality with recording/sampling idiosyncrasy.
- **Highest-risk verdicts: null-correctness = CORRECT (and conservative); transfer-fairness = FAIR at matched resolution,
  but the "anatomically anchored/aligned" language overstates a relative-depth normalization.**
- **0 BLOCKER · 2 MAJOR (qualify) · 5 MINOR · rest OK.** No mind-upload / memory / synapse creep found.

---

## Per-check findings

### 1. Pseudo-session NULL correctness — **OK** (highest-risk; verified in depth)
- The within-session null **refits the full CV ridge decoder on surrogate labels** (`exp_ibl01.py:333`,
  `null.append(cv_decode(C, ps, ...))`), where `ps` is redrawn from the per-trial block prior
  (`pseudo_sides`, lines 161–166: `(u >= prob_left)` ⇒ `P(side==right)=1−probabilityLeft`). This is the correct IBL
  construction: same neural data, surrogate labels that **preserve block autocorrelation** (the real `probabilityLeft`
  sequence is reused), and the decoder is retrained so the null absorbs both the block confound AND decoder flexibility.
- **Why the null sits >0.5 is correct and verified.** Recomputed null means per region: VISa [0.506–0.606],
  CA1 [0.497–0.595], DG [0.495–0.565], LP [0.550–0.570], PO [0.534–0.584]. The inflation is real: block-prior-correlated
  activity induces above-chance decoding of block-drawn surrogate labels; this is exactly the confound the null must
  absorb. A naive 0.5 floor would be too weak; this null is appropriately **harder**, so it does **not** inflate the
  positive.
- **"Real beats the null's 95th pct" is honestly computed.** For every animal flagged `beats_null`, I verified
  `auc_within > null_p95` (all regions True). Borderline example that is correctly NOT flagged: VISa/UCLA037
  auc 0.6277 < null_p95 0.6281, p 0.0597 (`result_ibl01.json:84–88`).
- **Minor imprecision (non-inflationary):** the p-value is two-sided over `|null−0.5|` (`exp_ibl01.py:336`) against a null
  centred ABOVE 0.5. Because almost all null draws are >0.5, `|null−0.5|≥|real−0.5| ⇔ null≥real`, plus a few extra
  counts from the rare `null<1−real` tail ⇒ the two-sided p is **≥** the clean one-sided `P(null≥real)`. So the test is
  marginally **conservative**, not lenient. Correction (optional): report one-sided `P(null≥auc_within)`.
- **Variant note (defensible):** this conditions on the *observed* block sequence rather than regenerating block
  boundaries (full generative pseudo-session). That is a legitimate, conservative conditional null. **No defect.**

### 2. Leakage / session integrity — **OK** (one MINOR)
- Within-session CV standardizes and fits on TRAIN folds only (`cv_decode`, lines 143–158: `zscore_fit(X[tr])`,
  `ridge_fit` on train, test scored by frozen fold model). No train/test leak. The offline tests
  `test_cv_decode_*` and `test_cv_decode_no_train_test_leak` (shuffled labels → chance) pass.
- Leave-ONE-animal-out is genuine: `tr_subj = [subjects != hs]`, held-out animal never in the train pool
  (`exp_ibl01.py:364–373`); `assert len(subjects)==len(set(subjects))` (line 308); one insertion per animal enforced by
  `seen_subjects` (lines 289, 299). Verified: 8 distinct subjects.
- No recording is split into fake sessions — only labels are surrogate (`pseudo_sides`); `test_pseudo_sides_*` confirms
  same trial count.
- Region labels come from the Allen CCF atlas (`br.id2acronym(..., mapping="Beryl")`, line 206) via
  `channels.brainLocationIds_ccf_2017`, not from activity.
- **MINOR:** the matched-depth-bin within-animal ceiling uses `feats[hs]`, whose per-unit z-score is fit over ALL of the
  animal's trials (`depth_feature`, line 259) including held-out CV trials. This is a **label-free / unsupervised**
  normalization leak (standard and generally negligible), but it slightly inflates the within-animal depth-bin ceiling
  and hence the matched gap. Correction: fit the per-unit z inside the CV train fold for a fully clean ceiling.

### 3. Cross-animal transfer negative — fairness — **MAJOR (qualify)**
- **The matched-resolution comparison IS apples-to-apples.** Both the within-animal depth-bin ceiling
  (`cv_decode(feats[hs], labs[hs])`, line 389) and the cross-animal transfer (frozen decoder applied to `feats[hs]`,
  lines 373–376) operate on the **same 8-dim depth-bin feature space of the held-out animal**. The only difference is
  the weight source (own-animal CV vs other-animals frozen). So `individual_gap_depthbin = ceil_db − transfer`
  (LP +0.105, PO +0.197) legitimately isolates individual-vs-shared and is **not** a within-vs-cross feature-space
  artifact. This is the right control and it defends the negative.
- **But the "anatomically anchored / aligned" claim overstates the common space.** Depth is normalized **per animal,
  per region** by min–max (`exp_ibl01.py:234`, `dn=(d−d.min())/(d.max()−d.min())`). This rescales each animal's own
  sampled unit extent to [0,1]; it is a **relative** ordering, NOT an absolute-depth landmark alignment. Two animals with
  different unit depth coverage map to misaligned bins despite "the same coordinate." `clusters.depths` (absolute µm
  along an identically-targeted probe) was available and discarded. So part of the transfer failure *could* be
  relative-normalization misalignment rather than pure individual-specificity.
- **Net:** the negative STANDS as reported (the matched within-ceiling control shows the same relative space decodes
  within-animal at 0.590 while transfer is 0.485, so the feature space carries decodable info and the weights simply do
  not transfer), and the required caveat is present (`IBL01_RESULTS.md:92` — "does not prove no shared representation
  exists under any alignment"). **Correction for director:** soften "anatomically anchored/aligned" → "relative
  within-region depth ordering"; add a robustness run with **shared absolute-depth bin edges (µm)** as a stronger
  anchored common space before treating "shared transferable component ≈ 0" as settled.

### 4. Shared-vs-individual decomposition — **OK**
- Three quantities are computed and reported as **distinct**: reproducible effect
  (`frac_animals_beating_pseudo_null`, within-session), transferable decoder
  (`frac_held_out_animals_transfer_beats_null` / `reproducible_across_animals`), and the individual gap
  (`individual_specific_gap_*`). `IBL01_RESULTS.md:73–77` states the dissociation explicitly: *"Cross-animal
  reproducibility of the effect ≠ transferability of a frozen decoder ≠ preservation of an individual's state."*
- Definitional consistency verified for all regions: `individual_specific_gap_full_units ==
  within_animal_full_ceiling_mean − cross_animal_transfer_mean` (|Δ|<1e-6). `shared = transfer_mean − 0.5` verified.
- "Cross-animal reproducibility != individual-state preservation" is present in `honesty.shared_not_individual` and the
  per-region `shared_vs_individual.note`.

### 5. Statistics / power — **MAJOR (qualify)**
- Fractions and frac-beats-null are computed correctly (independently reproduced: LP within 1.000/transfer 0.000;
  PO within 1.000/transfer 0.000; VISa 0.333/0.333; CA1 0.143/0.143; DG 0.286/0.143).
- **No confidence intervals anywhere.** Despite IBL00 pre-registering "CIs from session/animal bootstrap"
  (`IBL00_ACCESS.md:49`), the experiment reports only point estimates, medians, means and fractions. The headline gap
  (+0.245/+0.105) and the transfer means (0.485/0.407) carry **no uncertainty**. The per-animal pseudo-null p-values are
  the only inferential statistic; the cross-animal transfer mean has none.
- **PO is severely underpowered:** N=3 animals ⇒ LOAO trains on **2** animals (`result_ibl01.json` per_held_out
  `n_train_animals:2`). The PO transfer negative (mean 0.407) rests on 3 held-out points. "100% beat null" within-session
  is likewise only 3 animals. N is flagged (`IBL01_RESULTS.md:90`) but the PO claims should be labelled exploratory.
- **Correction:** add animal-bootstrap CIs on within-AUC, transfer mean, and the gap; down-weight/flag PO (N=3) as
  underpowered; keep LP (N=5) as the primary quantitative claim.

### 6. Frozen transfer — no-refit — **OK**
- Genuine no-refit: the checkpoint serializes `w,b,mu,sd` and reloads them, recomputing scores with **no refit and no
  held-out labels** (`exp_ibl01.py:397–409`); asserts the held-out subject is not in `train_animals` (lines 402–403).
  `live_auc == frozen_auc` bit-identically in all five regions (verified from JSON). Offline
  `test_frozen_ridge_reload_bitexact` passes.
- **MINOR:** the reload is in-process (`np.load` on a temp blob) rather than a fresh subprocess; numerically exact, so
  not a concern, but a subprocess reload would be a stronger "fresh namespace" demonstration. The scratch `_ckpt_ibl01.npz`
  is removed at the end (line 462) and is **not** committed (verified: no `.npz` in the experiment dir).

### 7. Evidence-ceiling honesty — **OK** (one MINOR interpretive)
- Ceiling = `cross_session_biological_generalization`; `honesty.not_claimed` lists causal, individual-memory-state,
  synaptic-weight, same-neuron cross-day (DATA-BLOCKED), depth-bin≠neuron, decoder≠individual-state, mind-upload. The
  verdict ends "NOT memory/synapse/identity." No creep into causal/memory/weights. Same-neuron cross-day is correctly
  marked data-blocked (consistent with IBL00's acute-recording finding). `test_evidence_class_and_honesty` enforces the
  disclaimers.
- **MINOR (interpretive):** labelling the transfer gap "individual-specific **neural state**" over-reaches. The gap also
  absorbs **recording/sampling idiosyncrasy** — which units were isolated, probe placement jitter, unit-count
  differences, spike-sorting variation — not only biological individuality. Recommend qualifying as
  "individual-**and-recording**-specific" and noting the decoder gap is not isolated to biological individual state. (The
  honesty section already says "decoder == individual state" is not claimed, which mitigates this.)

### 8. Provenance — **OK**
- `bulk_download=false`, `raw_apcbin=false`, `video=false`, license `CC-BY-4.0`; streamed spike tables + trials +
  cluster/channel metadata + wheel only; cache outside the repo; mouse nicknames = animal IDs ⇒ no human PII. Verified:
  **no files >500 KB** in the experiment dir, no `.cbin/.nwb/.npy/.npz`; `test_no_bulk_data_and_license` enforces
  <2 MB and no binary blobs. Access via documented public openalyx credentials (not a bypass), consistent with IBL00.

---

## Minor / cosmetic
- **MINOR:** wheel-only baseline is non-trivial for some animals (e.g. LP/ZFM-02368 wheel AUC 0.690,
  `result_ibl01.json:642`), though within-session (0.766) exceeds it. The region **median** wheel (0.553) understates
  per-animal movement decodability; the stimulus-side positive survives, but say "within exceeds wheel per animal"
  rather than leaning on the median.
- **Cosmetic:** `IBL01_RESULTS.md:8` says "Runtime ~3.5 min" while `result_ibl01.json` `runtime_sec=63.9` (~1 min; cold
  vs warm cache). Headline mixes **median** within-AUC (0.751) with a **mean**-based gap (+0.245); state both are
  mean-based or both median-based for internal consistency.

## What I verified myself (log)
1. `pytest tests/test_ibl01.py -q` → **15/15 pass** (offline numeric safeguards + committed-JSON assertions).
2. Recomputed from `result_ibl01.json`, all regions: within-session median & mean AUC; `frac_animals_beating_pseudo_null`;
   that every `beats_null`-flagged animal has `auc_within > null_p95`; null-mean ranges (all ≥~0.5, confirming block
   inflation); cross-animal transfer mean; `frac_held_out_animals_transfer_beats_null`; `shared = transfer−0.5`;
   `individual_gap_depthbin`; `individual_gap_full`. **Every number matched the JSON** (see findings.json `recomputed`).
3. Verified definitional identity `gap_full == within_full_ceiling_mean − transfer_mean` (|Δ|<1e-6) in all 5 regions.
4. Verified frozen `live_auc == frozen_auc` bit-identically in all 5 regions; reload asserts held-out ∉ train.
5. Confirmed 8 distinct subjects (no animal appears twice); LOAO `n_train_animals` ≥ 2 everywhere (PO = 2).
6. Read `cv_decode` / `pseudo_sides` / `depth_feature` / cross-animal transfer code paths line-by-line for the
   train-only-standardization, label-free-feature, no-refit, and null-refit properties stated above.
7. Confirmed no large/binary artifacts committed in `experiments/EXP-IBL01/`; scratch ckpt removed; working tree clean.

## Verdict
**Claims STAND with qualification.** The within-session positive is robust and honestly controlled (CORRECT, conservative
pseudo-null). The cross-animal-transfer negative and the individual-specificity conclusion stand at matched resolution
(FAIR comparison) but require: (i) softening "anatomically anchored/aligned" to "relative within-region depth," (ii) an
absolute-depth-bin robustness run, (iii) animal-bootstrap CIs, (iv) flagging PO (N=3) as exploratory, and (v) qualifying
"individual-specific neural state" as "individual-and-recording-specific." **No BLOCKER; 2 MAJOR (qualify), not defects.**
No causal/memory/synapse/mind-upload overclaim. I did not modify the experiment.

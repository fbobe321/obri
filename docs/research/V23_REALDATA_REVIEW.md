# V2.3 Real-Data Independent Review — NL01/02/03 (Program A) + ANAT01/02 (Program C)

**Reviewer:** OBRI Independent Reviewer (Agent F, PRD v2.3 §7/§11). **Date:** 2026-11-17.
**Mandate:** adversarial scrutiny of the first REAL-DATA experiments. I did NOT implement them.
I read the PRD (§10/§11, evidence classification), the two RESULTS docs, the experiment
scripts + shared loader, the two test files, the manifests, re-ran the tests read-only, and
recomputed/cross-checked the headline numbers against the committed result JSONs. No experiment
files were edited (independence); corrections below are for the director to apply.

**Bottom line.** No BLOCKER. No defect that invalidates a claim. One MAJOR statistical-honesty
issue (ANAT01 pseudoreplicated p-value) and a handful of MINORs/qualifications. **Evidence-ceiling
honesty: PASS — no decoding→memory creep anywhere; evidence classes kept distinct; no electrode→neuron
or latent→neuron conflation; no mind-upload claim.** Every verdict below states what I did to look.

Severity key: **BLOCKER** (invalidates / must fix before any claim) · **MAJOR** (claim needs
correction/qualification) · **MINOR** (cosmetic / immaterial-to-claim) · **OK** (checked, sound).

---

## What I verified myself (log)

- **Tests re-run (read-only):** `.venv/bin/python -m pytest tests/test_nl.py tests/test_anat01_anat02.py -q`
  → **16 passed**. The NL03 determinism test actually executes (raw `.mat` present locally): it
  re-ran `exp_nl03.py` and asserted the committed headline reproduces to <1e-9. The only file drift
  was `result_nl03.json` `runtime_s` 1.56→1.59; I `git restore`d it (committed nothing).
- **Headline numbers recomputed from the committed JSONs** and matched to the RESULTS docs:
  NL01 full-rate decode 0.483 vs single-unit 0.028; NL01 PCA cum-var monotone 0.109→0.534, best
  latent decode 0.36 < 0.483. NL02 FA unseen w5 R²=0.184 [0.158,0.210], channel-mean −0.008,
  linear 0.157; seen 0.209 ≥ unseen 0.184. NL03 within 0.455, cross adjacent 0.331 (ret 0.73),
  week-apart −0.315, overlap 0.453, overlap↔transfer r=0.952. ANAT01 R1 −0.206 [−0.260,−0.159],
  R2 +0.022 [+0.014,+0.032], R3 raw +0.113 / partial −0.005 [−0.045,+0.041]; synth like +0.43
  (CI excl 0) / adp-only +0.008 (CI incl 0). ANAT02 real glob −0.011/area 0.075/anat 0.101/adv
  +0.026 [−0.004,+0.048]; synth CASE A real 0.850 beats ADP 0.828 & degree 0.742 (Δ CI [+0.021,+0.024]);
  CASE B real 0.784 < ADP 0.809 (Δ CI [−0.027,−0.024]). **All match.**
- **Provenance probed at the file level.** `data/raw/odoherty_makin_nhp/` holds 4 `.mat`; sizes
  (83,957,398 / 107,724,602 / 138,726,375 / 107,002,013) **exactly match the manifest**; SHA-256 of
  `indy_20161005_06.mat` recomputed = `4b023e66…ff8eac` = manifest. **These are 4 distinct recordings
  of different sizes/hashes — genuinely different days, not splits of one file.**
- **Leakage paths probed by reading code:** NL02 channel folds (`exp_nl02.py:99` excludes targets from
  predictors), within-block smoothing applied separately to train/test (`:91`), train/test gap; NL01/03
  PCA/FA fit on train slice only; ANAT02 held-out-stimulus λ fit on train bins only, zero-diagonal graphs.
- **Bulk-data guard:** `git ls-files` finds **no** `.mat`, no `data/raw/*`, no `.anat_data/*`; only the
  tiny `data-manifests/odoherty_makin_nhp.yaml` is tracked. `.anat_data/` cache on disk is all <11 MB
  (cap 20 MB), readout slice 391 KB (<2 MB). `data/raw/` and `.anat_data/` are gitignored. All 5 result
  JSONs <10 KB. No `synapses_pni_2.csv` / `responses.npy` / full `readout_weights.npy` present.

---

## Program A — NL01 / NL02 / NL03 (O'Doherty–Makin NHP, Zenodo 583331, CC-BY-4.0)

### EXP-NL01 — representation & information retention
- **1 Leakage — OK.** PCA fit on `Rsqrt[tr]` only (`exp_nl01.py:81`), held-out reconstruction/decode on a
  future block with a 2-bin gap; `SMOOTH_W=3` (half-width 1) < gap 2, so the within-sequence boxcar
  cannot pull train bins into the test window. **MINOR:** `decode_velocity` z-scores the feature matrix
  using mean/std computed over train+**test** combined (`:54`, `zscore(...)` with `mu=None`). This is
  predictor-only normalization leakage (the target `vel` is never involved); immaterial to the R² ranking
  but technically imperfect. *Correction:* fit z-score stats on `tr` only.
- **2 Subject — OK.** Single session, single subject; "latent dims are not neurons" asserted and tested.
- **3 Baseline — OK.** Full-rate 0.483 vs single-best-unit 0.028 and a mean-velocity floor (~0); honest
  monotone information loss under compression (10-D keeps ~65%).
- **4 Architecture leakage — OK.** Decodes cursor velocity from spikes; nothing unavailable at acquisition.
- **5 Evidence ceiling — OK.** `data_characterization + held_out_biological_prediction`; "NOT memory".
- **7 Statistics — MINOR.** The headline velocity-decode R²s are point estimates with **no CI** (unlike
  NL02/NL03 which bootstrap). *Correction:* add a block/bootstrap CI on the decode R².
- **Verdict: claims STAND.**

### EXP-NL02 — missing-channel reconstruction (core)
- **1 Leakage — OK, with a MINOR reporting bug.** Channel folds remove held-out units as predictors
  (`:99`); smoothing is applied **within each block separately** (`smooth_block(R[tr])`, `smooth_block(R[te])`
  at `:91`) so train/test never mix; `TIME_GAP=3` bins exceeds the w=5 half-width (2) — satisfies §11.
  `seen 0.209 ≥ unseen 0.184` empirically confirms no optimistic leakage. **MINOR BUG:**
  `result_nl02.json.leakage_safeguards.temporal_gap_between_train_and_test = 2` is **hardcoded**
  (`exp_nl02.py:253`) while the real gap is `TIME_GAP=3` (`:36`, echoed in `config.time_gap_bins=3`).
  The self-reported number is wrong and *understates* the actual (safer) gap. *Correction:* report `TIME_GAP`.
- **3 Baseline — OK.** channel-mean, linear ridge, FA, reduced-rank, temporal hold-last, two-edged interior
  interpolation — all present and run. FA 0.184 beats channel-mean (−0.008) **and** the linear floor (0.157);
  cross-channel beats temporal interp in both regimes (future-block and interior gaps). Competent, not strawmen.
- **5 Evidence ceiling — OK.** "Reproducing a held-out ELECTRODE/sorted-unit signal … does NOT establish
  reconstruction of a specific missing NEURON" in both JSON and doc; test enforces it.
- **7 Statistics — OK.** Bootstrap CIs over channels present. Preserved negatives genuinely surfaced:
  fine 50 ms detail ≈0.05 (not reconstructable); reduced-rank (0.089) < linear (0.157), reported as-is.
- **Verdict: claims STAND** (fix the mis-reported gap field).

### EXP-NL03 — cross-day stability
- **1 Leakage — OK.** Cross-day decoder trained on full day *i*, tested on full day *j* (disjoint recordings);
  within-day uses a future-time split (gap 3). Per-session z-normalization uses each session's own stats —
  for the cross-day headline that is **not** leakage (the two sessions are independent, and normalizing the
  test session by its own stats is realistic). *(MINOR: the within-day reference number normalizes over the
  full session incl. its test block — same mild predictor-only issue as NL01; does not affect the cross-day claim.)*
- **2 Subject/session — OK (verified strongest).** 4 genuinely different calendar-day files, confirmed by
  distinct sizes + SHA-256 matching the manifest — **not splits of one recording.** Per-electrode multiunit
  (96 matched channels) is the honest cross-day feature; sorted-unit identity correctly **not** claimed as
  matched. Single subject; N not inflated; asserted and tested.
- **3 Baseline — OK.** Within-day vs cross-day vs chance; the unflattering week-apart number is kept.
- **7 Statistics — MAJOR→qualification.** The **week-apart ≥5-day bin is driven entirely by ONE later
  session** (indy_20161013): all ≥5-day pairs involve 1013 vs {1005,1006,1007}. So "by ~1 week an
  un-recalibrated decoder is worse than chance (−0.315)" rests on a **single far session**, not on
  independent week-apart replicates. The direction (drift grows with gap) is corroborated by the
  subspace-overlap↔transfer correlation (r=0.95), but the magnitude/breakpoint is n=1-session evidence.
  *Correction:* state "based on one week-apart session (1013); not an independent-replicate week-apart estimate."
  Cross-day R²s are also point estimates without CIs (MINOR; add bootstrap).
- **Verdict: claims STAND with ONE qualification** (week-apart failure = single far session, not replicated).

---

## Program C — ANAT01 / ANAT02 (MICrONS token-free, CC-BY-4.0)

### EXP-ANAT01 — like-to-like wiring rule (token-free tier)
- **1 Leakage — OK.** Real part is a retrospective correlation (no train/test split to leak); the deliverable
  estimator is a partial (rank) correlation controlling soma-distance, with a neuron **cluster** bootstrap
  (`:209-222`) that correctly respects pair dependence.
- **2 Subject — OK.** 190 coregistered neurons, single animal/volume; not treated as cross-animal.
- **3/4 ADP control + GT handling — OK.** Synthetic positive/negative controls validate the estimator:
  like-to-like partial +0.43 (CI excludes 0) detects beyond ADP; pure-ADP partial +0.008 (CI includes 0)
  correctly nulls — the wrong-model test does not manufacture a false signal. Contact count and synaptic
  weight are generated as **distinct** variables (`:273-274`); never mapped one to the other.
- **5 Evidence ceiling — OK.** Real = `retrospective_biological_fit`; synthetic = `synthetic_demonstration`,
  in separate JSON keys; the synapse-count rule is honestly `DATA-BLOCKED (not fabricated)`; soma-distance
  is labeled a PROXY, explicitly "NOT the paper's ADP control." No held-out/causal/memory over-claim.
- **6 EM contacts ≠ weight — OK.** Enforced in code and `hard_rule_enforced` string.
- **7 Statistics — MAJOR.** The R2 row reports **`MWU p≈2e−52`** computed over **17,955 pairs from 190
  neurons** — a textbook pseudoreplication: pairs are not independent, so the p-value is wildly inflated for a
  **tiny** effect (+0.022 cosine). The *correct* inference (neuron cluster-bootstrap CI [+0.014,+0.032]) is
  reported alongside and is what the reading leans on, which mitigates it — but the 2e−52 as written would
  mislead a reader about robustness. *Correction:* **drop the pair-level MWU p** (or replace with a
  neuron-level/permutation test that respects clustering); keep the cluster-bootstrap CI as the headline.
  The preserved negative (R3 partial ≈ 0, CI spans 0) and the area/distance collinearity caveat are honestly stated.
- **8 Provenance — OK.** Token-free anonymous S3; ranged `.npy` rows only (<0.4 MB of a 213 MB object);
  20 MB file cap enforced structurally (`MAX_FILE_BYTES`); cache gitignored; CC-BY recorded; no redistribution.
- **Verdict: claims STAND** once the pseudoreplicated p-value is removed/relabeled.

### EXP-ANAT02 — connectivity-vs-nulls (PILOT, token-free tier)
- **1 Leakage — OK.** Real anatomy→function is 5-fold over **held-out NEURONS** (`:163-180`). Synthetic
  harness uses **held-out STIMULUS** columns (interleaved even/odd time, `:250`); stimuli are i.i.d. normal
  per time (`:216`) so interleaving carries no autocorrelation leak. The connectivity λ is fit on train bins
  only; graphs are zero-diagonal (no self-prediction). Held-out-stimulus (not merely held-out-trial) is genuine.
- **2 Subject — OK.** Single animal; `NOT cross-session` stated and tested.
- **3 Baseline — OK.** Degree-preserving **and** ADP nulls both run; connectome is **required to beat ADP**,
  not a floor — CASE B is a genuine preserved negative where real connectivity loses to the ADP null. Equal
  budget (per-neuron tuning + one connectivity scalar) across candidates.
- **4 Architecture / "shared non-stimulus component" fix — OK (sound, not invalidating), with a qualification.**
  The fix (each neuron has a private non-stimulus source η borrowed through the graph, `:245-248`) is the
  legitimate reason connectivity has marginal value beyond a per-neuron stimulus model — without it a purely
  stimulus-linear mixing would be absorbed and connectivity would be (correctly) invisible. It is **not**
  circular in the invalidating sense: the negative control (CASE B) shows the true graph can LOSE, so the
  construction does not guarantee the connectome wins. **Qualification:** in CASE A the "real" candidate is the
  *exact* generative graph `W_real`, so this demonstrates the test statistic's **power + specificity given the
  ground-truth graph** — an upper bound. Real measured connectomes are noisy/partial, so the pilot shows the
  test is well-posed, NOT that a measured connectome will beat ADP. The doc already says "no real verdict is
  possible"; keep that framing explicit.
- **5 Evidence ceiling — OK, with a MINOR label qualification.** Real = `held_out_biological_prediction`,
  synthetic = `synthetic_demonstration`, kept distinct. **MINOR:** the real "function" target is the **top-5
  PCs of the digital-twin READOUT EMBEDDING** — a model-derived functional fingerprint (the twin is fit to real
  2P responses), not raw measured activity. "anatomy→function" is really "anatomy→digital-twin functional
  embedding." *Correction:* add one clause saying the target is a model-derived embedding (a proxy for measured
  tuning), so no one reads it as anatomy predicting raw spikes. Note the real result is itself effectively a
  **preserved negative** (soma-anatomy advantage CI [−0.004,+0.048] includes 0) — honestly surfaced.
- **6 EM contacts ≠ weight — OK.** Connectivity is a normalized graph; never an inferred weight.
- **7 Statistics — OK.** Real advantage CI includes 0 (preserved negative); "~0 connected pairs, underpowered
  by construction" explicitly flagged with a power note. Synthetic Δ-CIs present for both cases.
- **8 Provenance — OK.** Same token-free ranged-slice discipline; cache <20 MB; gitignored.
- **Verdict: claims STAND as scoped** (add the two one-line qualifications: real target = model-derived
  embedding; synthetic "real" candidate = ground-truth graph / upper bound).

---

## Evidence-ceiling-honesty verdict (the big one)
**PASS. No decoding→memory creep found.** Every occurrence of "memory / upload / consciousness / personality /
identity" in both RESULTS docs and all five result JSONs is an explicit **disclaimer** (grep-verified:
NL doc lines 119–121; ANAT doc lines 70, 120, 133). NL = cursor-velocity motor-state decoding, never memory.
Electrode/unit reconstruction is explicitly separated from neuron reconstruction; latent dims explicitly ≠
neurons; EM contacts explicitly ≠ synaptic weight. Evidence classes (`retrospective_biological_fit` /
`held_out_biological_prediction` / `cross_session_biological_generalization` / `synthetic_demonstration`) are
kept in distinct keys and **never mixed**; data-blocked items are labeled `DATA-BLOCKED (not fabricated)`.

## Severity roll-up
- **BLOCKER:** none.
- **MAJOR (2):** (a) ANAT01 pseudoreplicated `MWU p≈2e−52` over 17,955 non-independent pairs — drop/relabel,
  keep the neuron cluster-bootstrap CI. (b) NL03 week-apart failure (−0.315) rests on a single far session
  (1013) — qualify as non-replicated. *(Both mitigated: the honest CI / corroborating r=0.95 are present.)*
- **MINOR (5):** NL02 mis-reported gap field (2 vs actual 3); NL01/NL03 feature z-score fit over train+test;
  NL01/NL03 decode R² lack CIs; ANAT02 real target is a model-derived embedding (label it); ANAT02 synthetic
  "real" candidate is the ground-truth graph (state the upper-bound scope).
- **Experiments whose claims STAND:** NL01, NL02, ANAT01, ANAT02 (with the stated one-line qualifications/fixes).
- **Experiments needing qualification:** NL03 (week-apart = single-session evidence).

## Corrections for the director (no experiment files were edited by me)
1. **ANAT01 `exp_anat01.py:240` / ANAT doc R2 row:** remove the `mann_whitney_p` (pair-level) or replace with a
   neuron-clustered/permutation p; present the cluster-bootstrap CI [+0.014,+0.032] as the sole inference.
2. **NL03 RESULTS.md + `result_nl03.json`:** annotate the week-apart (≥5-day) transfer as derived from one
   later session (1013); do not imply replicated week-apart sampling.
3. **NL02 `exp_nl02.py:253`:** report `temporal_gap_between_train_and_test = TIME_GAP` (3), not the hardcoded 2.
4. **NL01 `exp_nl01.py:54` (and NL03 `prep_session`):** fit z-score mean/std on train only.
5. **NL01/NL03:** add bootstrap/block CIs to the decode-R² headlines.
6. **ANAT02 RESULTS.md:** add one clause that the real target is the digital-twin readout embedding (model-derived
   proxy), and that the synthetic CASE-A "real" candidate is the ground-truth graph (power/specificity upper bound).

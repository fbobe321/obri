# EXP-SNSR-01 — REPAIR NOTE (clears the 4 MAJORs of the adversarial review) — 2026-11-22

Repairs applied to the FROZEN-CANDIDATE EXP-SNSR-01 (leakage-safe functional-connectivity twin,
DANDI 001075) in response to `EXP-SNSR-01_REVIEW.md` (verdict **CHANGES-REQUIRED**, BLOCKER 0 ·
MAJOR 4 · MINOR 5). **Dev/synthetic only — the real held-out eval was NOT run; `run_eval` still
refuses `source="real"`.** No positive was tuned toward; the honest bounded-negative prior and
all controls are preserved (and strengthened). **No git commit** (director commits after re-review).

Touched files (working tree, uncommitted):
`snsr01_twin.py`, `tests/test_snsr01_leakage.py`, `EXP-SNSR-01_PREREG.md`, `EXP-SNSR-01_BUILD.md`,
this note. Leakage/harness suite: **16/16 pass** (the 8 original leakage fixtures + 8 harness/repair
fixtures), deterministic.

---

## MAJOR-1 — frozen `run_eval` computed only 1 of 5 baselines → **FIXED**
The complete decision procedure is now frozen **inside** `run_eval` (`snsr01_twin.py`), computed
end-to-end on every call:
- **All five pre-registered baselines** (§4): (1) `stimulus_only`, (2) `empirical_library`
  (Cook out-connectivity cosine match → copy that train stim's responses), (3) `cell_class`
  (per `(class(s), r)` train mean), (4) `fitted_statistical` (magnitude regression on generic
  node features — degrees, log synapse-in), (5) the **≥60-draw degree-null ENSEMBLE**
  (`_degree_null_ensemble`) with a **full g/propagation refit of the twin per shuffle** on a
  degree-preserving double-edge-swapped anatomy backbone, reporting the twin vs the null
  **distribution** (not a single shuffle).
- **Incumbent** linear-anatomy twin (`LinearAnatomyIncumbent`, the CELEGANS01 model class; EXACT
  `(alpha, w_gj)` grid) with a **paired bootstrap** `twin − incumbent`.
- **§6 GO rule** (`_apply_go_rule`) computed from the above — POSITIVE / FALSIFIED(bounded-negative)
  / MODEL-CLASS-IMPROVEMENT are all decidable from frozen code; nothing in §6 is deferred to
  post-freeze code.
Test: `test_all_five_baselines_computed` (asserts 4 point baselines finite + incumbent + a
computable ≥60 non-degenerate ensemble + every GO-rule clause present). The false BUILD/PREREG
"no change to baselines" framing is corrected (the claim is now true *because* the baselines are
frozen in `run_eval`).

## MAJOR-2 — subject cluster bootstrap / animal control not computable from the data abstraction → **FIXED (remedy a: re-plumb)**
`MeasuredFunctional` now retains **per-(pair, animal)** values alongside the identity-pooled mean
(model channel stays identity-pooled and audited; a new unaudited `per_animal` / `pooled_over_animals`
scoring channel exposes subject structure).
- `_subject_cluster_bootstrap`: resamples **ANIMALS** with replacement, re-pools each held
  identity's responses over the resampled multiset, re-scores the **FROZEN** model → leakage-safe;
  returns `twin − stimulus_only` mean + CI + `excludes_0_positive`.
- `_within_across_animal_control`: splits each held identity's responses by whether the response
  animal also contributed a TRAIN pair; reported straight (across-animal subset is often sparse
  under identity-pooling → NaN when empty, not hidden).
Tests: `test_cluster_bootstrap_over_subjects_computable`, `test_cluster_bootstrap_resamples_subjects_directly`.
**Real-run dependency (documented in PREREG §5):** the real `measured` must be built with the
per-animal channel populated from `trials.npz` — the CELEGANS01 `load_pooled` mean-collapse is
NOT reused for this channel. The GO rule now references only computable statistics.

## MAJOR-3 — α/g selected on a regime that does not match the held regime (collapse toward anatomy) → **FIXED**
α (and the g used to score it) are now selected by **leave-one-TRAIN-identity-out, held-regime-matched**
(`_select_alpha_loo`): for each train identity `t`, fit g on the OTHER train identities, **g-impute
`t`'s row (withhold its measured edges from W, exactly as a held row)**, propagate, and score `t`'s
measured responses; pick the α maximizing the **mean g-imputed-row amplitude-Spearman** over
left-out train identities. Held identities never enter. Pre-registered in PREREG §2(ii-a).
Test: `test_loo_alpha_does_not_collapse_to_shallow_anatomy` (decisive).

### The α/g regime finding (investigating the prior note: "the overwrite-with-measured construction is self-consistent only at shallow α for most generators")
The note is explained and confirmed. In the old selection, W's **train rows are overwritten with the
measured answer**, so for a train row `i`, `W[i,r] = ys` and `P[i,r] ≈ (α/sr)·ys + O(α²)`. The train
objective is therefore maximized by **copying the answer** at the **shallowest** α — and this bias is
**generator-independent** (it is a property of the overwrite, not of the biology). Measured:

| selection objective | gen: shallow 2-hop (β) | gen: genuine deep propagation (ALPHA_TRUE=0.9) | α chosen |
|---|---|---|---|
| OLD copy-the-answer (TRAIN) | 0.887 / 0.548 / −0.05 | ~same shallow-biased shape | **0.3 (shallowest), every seed/generator** |
| **NEW LOO (held-regime)** | 0.527 / 0.44 / −0.13 → still 0.3 but the margin collapses 0.34→0.09 | **0.697 / 0.726 / 0.534 → 0.6 (deeper)** | regime-honest |

Interpretation: removing the overwrite for the **scored** row (LOO g-imputes it) makes α selection
*informative about genuine propagation depth*. LOO rewards **deeper** α **iff** the truth carries
downstream structure (deep-propagation generator → α=0.6) and correctly **stays shallow** when the
signal is first-hop-dominated (it is not tuned toward depth for its own sake). Under the deep
generator the frozen held-row operator becomes **less** anatomy-dominated after the fix:
`Spearman(|P_frozen[held,·]|, |g(anatomy)[held,·]|)` drops **0.826 → 0.709** (seed 1; same direction
all seeds), i.e. the twin is no longer collapsing toward the falsified reweighted-anatomy class for
a non-biological (mis-tuning) reason. The DOF are pinned and enumerated: α ∈ a fixed 3-point grid,
g = 6 least-squares coefficients over `FROZEN_FEATURE_SPEC`, plus the spectral-radius scalar and the
(secondary, non-discriminative) sign threshold.

**Synthetic-fixture note (why a test was failing on recovery):** the crashed agent's signal generator
was a *truncated* 2-hop expansion (`Dn + β·Dn²`, β=0.6) too shallow to exhibit the phenomenon its own
docstring claimed (and it left `ALPHA_TRUE` defined-but-unused), so the LOO demonstration test could
not pass. The generator is now the **faithful** full multi-hop propagation
`(I − ALPHA_TRUE·Dn)^{-1} − I` with `ALPHA_TRUE=0.9` — a genuine downstream signal that only deeper
propagation recovers. This changes *synthetic demonstration fidelity only*; it does not touch the
twin, the metric, the leakage design, or anything on the real-data path.

## MAJOR-4 — model/scoring researcher-DOF unpinned at freeze → **FIXED**
- **Feature set frozen**: `FROZEN_FEATURE_SPEC` = exactly six features in fixed order
  (`chem, gap, log1p_chem, same_class, gaba_pre, bias`). `gaba` is **in** (a KNOWN molecular
  feature); optional Bentley 2016 extrasynaptic layers are **excluded** — `extra_layers` is
  accepted for API compatibility but **ignored** by the frozen feature matrices (no live
  post-freeze feature DOF). Test: `test_frozen_feature_spec_is_pinned_and_extra_layers_ignored`.
- **Eligibility pinned to CELEGANS01**: `MIN_RESP_PER_STIM = 5` (was an inconsistent `<3`),
  Cook-named (in twin index), exclude the stimulated neuron / same-identity ROI (`r != s`),
  NeuroPAL CONF ≥ 0.75 applied upstream and documented. Test: `test_eligibility_filter_matches_prereg`.

## MINORs
- **MINOR-1** (guard overclaim): the structural guard is now **multi-mode** — corrupts held rows by
  `mult (×1e6) / sign-flip / permutation / zeroing` across seeds and asserts the frozen operator is
  bit-identical under all. A **sign-only** leak that would pass a pure multiplicative corruption is now
  caught (sign-flip mode). **CORRECTION (re-review 2026-11-22):** a **support/presence-only** leak is NOT
  caught by these modes — mult/sign/perm/zero all preserve the response-key SET, so a twin reading only
  `measured.has(held_s, r)` would still pass the structural guard. This is a guard-generality gap, NOT a
  leakage hole in this artifact: the AUDIT guard proves the frozen operator's reads ⊆ TRAIN identities, so
  it never reads a held row's support. "support-only leak is now caught" was an overclaim and is corrected
  here and in the code docstring; a support-auditing corruption mode is deferred as optional strengthening.
  "evasion-proof" wording softened to "strong structural guard." Tests:
  `test_sign_only_leak_caught_by_multimode_guard`, `test_held_independence_all_corruption_modes`.
- **MINOR-2** (split multiple-use): acknowledged in PREREG §8 (garden-of-forking-paths disclosure;
  fresh-split robustness check noted as desirable, non-gating).
- **MINOR-3** (threshold mismatch): folded into MAJOR-4 (pinned to ≥5).
- **MINOR-4** (ensemble degeneracy): the shuffle perturbs g's **inputs** (anatomy backbone) and the
  twin is refit per draw; `degenerate_null_flag` fires if the null distribution has zero spread
  (asserted non-degenerate in `test_all_five_baselines_computed`).
- **MINOR-5** (sign accuracy): kept secondary, non-discriminative; never used to rescue a null
  amplitude result.

---

## Leakage safety — preserved (not regressed)
The held identity's measured **row** still never enters g-fit / W-overwrite / spectral-radius /
α-LOO-selection / sign-threshold — the LOO selection touches **TRAIN identities only** (a left-out
train identity is TRAIN, not held). Verified: `test_held_responses_never_touch_any_fit_statistic`,
`test_held_independence_all_corruption_modes`, `test_audit_channel_fit_disjoint_from_held_for_safe_twin`,
plus the direct-Funatlas leakage-trap is still rejected by both guards
(`test_leakage_trap_rejected_by_pipeline_guard`, `test_leakage_trap_flagged_by_audit_channel`).
The subject cluster bootstrap and within/across controls resample/score only on the FINAL-SCORING
channel against the FROZEN model → no new leakage surface.

## Status
- MAJOR-1 ✅ · MAJOR-2 ✅ (remedy a, with a documented real-run per-animal plumbing dependency) ·
  MAJOR-3 ✅ · MAJOR-4 ✅ · MINOR-1..5 ✅.
- Leakage + harness suite: **16/16 pass**, deterministic, CPU, seconds.
- `run_eval` still **refuses `source="real"`** (director-gated); the real held-out accuracy was
  never computed or viewed.
- **Ready for confirmatory re-review.** On re-review PASS + freeze, the director-gated real run only
  substitutes the committed split + on-disk cache (per-animal channel populated) for the synthetic
  fixtures — no new evaluation/baseline/metric/selection code after freeze.

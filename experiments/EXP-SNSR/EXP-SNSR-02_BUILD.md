# EXP-SNSR-02 — BUILD NOTE — 2026-11-22

What was built for the **frozen-candidate** EXP-SNSR-02 pipeline (hop-stratified,
beyond-first-hop held-out causal-response prediction on DANDI 001075), the three
post-review fixes applied to finish the build, and the synthetic/fixture validation
results. **The real DANDI-001075 ≥2-hop held-out evaluation was NOT run** (see §6); no
held-identity deep accuracy was computed or viewed; no commit (director commits).

Scope ceiling (unchanged from SNSR-01): **predictive/engineering test on real biological
data — behavioral/response PREDICTION, not neural reconstruction.** A fitted propagation
model ≠ recovered wiring ≠ single-synapse weights ≠ memory/identity. calcium ≠ spikes;
across-animal pooling by identity ≠ same individual; Cook 2019 = generic cross-individual
LABELED reference. **[MEASURED]:** connectome topology, NeuroPAL identity, ΔF/F, stim
identity, graph hop-distance (derived from [MEASURED] anatomy). **[INFERRED]:** functional
edge weights/kernels, the polysynaptic contribution. The harness is built to make a FALSE
DEEP-POSITIVE **harder**, not easier.

## 1. Deliverables

| File | What |
|---|---|
| `EXP-SNSR-02_DESIGN.md` | The design-first spec (pre-existing): hop-stratified scoring, the capacity-pinned M0–M3 ladder, the deep-scramble null, hop-stratified split-conformal uncertainty, the §9 GO rule, and the honest beyond-first-hop prior. Implemented exactly. |
| `snsr02_hopstrat.py` | The EXP-SNSR-02 harness. **Extends** the frozen `snsr01_twin.py` (imported as `T`) and reuses it verbatim. Adds ONLY: BFS hop-distance stratification, `M1FirstHopOnly`, `M3Explicit2Hop`, the interior-only `deep_scramble` + null ensemble, hop-stratified split-conformal intervals, stratified scoring + DEEP cluster bootstrap, and `run_eval_v2(...)` (director-gated against real labels). |
| `tests/test_snsr02_leakage.py` | SYNTHETIC-fixture pytest suite (18 tests, all pass): the four new leakage surfaces with teeth, ladder/DOF pinning, M2-is-frozen-twin, deep-scramble freeze/refit, conformal train-only widths, detection-vs-bounding, GO rule end-to-end, scope gate. |
| `EXP-SNSR-02_BUILD.md` | This note. |

## 2. What is REUSED UNCHANGED vs what is NEW

**Reused verbatim from the frozen `snsr01_twin.py` (no edits to that file):**
`FunctionalConnectivityTwin` (= **M2**, the propagation twin), the `amp_spearman` metric,
the audited `MeasuredFunctional` channel (`items_for_stim(s)`/`items_for_stims`/`lookup`
audited; `raw`/`per_animal`/`pooled_over_animals` final-scoring only), `_fit_g`,
`_impute_matrix`, `_assemble_W`, `_train_sr`, `_propagate`, `_select_alpha_loo`,
`stimulus_only_predictor` (= **M0**), `_eligible_resps`, `_score_models`, `_mean_finite`,
`_paired_boot`, both leakage guards (`assert_frozen_independent_of_held` structural
multi-mode + `assert_no_held_in_audit`), `freeze_bytes`/`load_bytes`, and the
`corrupted_copy_of_held` test harness. The SNSR-01 leakage suite still passes unchanged (§3).

**New in `snsr02_hopstrat.py` (only these):**
1. `hop_distances(names, chem, gap)` — directed BFS on the **binarized Cook graph** (chem
   directed `pre→post`, gap symmetric). Anatomy-only labels (`FIRST`=d1, `DEEP`=d≥2, plus
   fine `D2`/`D3PLUS`); never reads a measured response.
2. `M1FirstHopOnly` — the α→0 first-hop-only baseline: `g(features(s→r))` with **no
   propagation**, fit with the **same** `_fit_g` as M2 (so `M1.coef` is bit-identical to
   `M2.coef`); off the first hop (chem=gap=log1p=0) it collapses to `c₃·same_class +
   c₄·gaba_pre + c₅·bias` — zero polysynaptic capacity by construction.
3. `M3Explicit2Hop` — `g(s→r) + β·Σ_m g(s→m)·w_meas(m→r)` over TRAIN interior neurons `m`;
   shared 6-coef `g`, single β selected by **leave-one-TRAIN-identity-out against the DEEP
   objective** (grid includes 0.0 so M3 honestly collapses to M1 with no 2-hop signal).
4. `deep_scramble` + `_deep_scramble_null_ensemble` — freezes every scored stimulus's entire
   monosynaptic out-row (chem out-rows + all gap edges touching a scored stim) and
   degree-preservingly double-edge-swaps **only the interior/downstream** edges, permuting
   their weights among themselves; full g/propagation refit on TRAIN per draw; scores the
   twin's DEEP-stratum amp-Spearman against the null distribution (≥60 draws; degenerate-
   spread flag + `p_approx` retained).
5. `conformal_widths_train_only` + `conformal_held_uncertainty` + `_winkler_score` —
   split-conformal half-widths `q_{H,δ}` from **TRAIN LOO g-imputed-row residuals only**,
   stratified by hop; held gets stratum-matched intervals; reports coverage / sharpness /
   Winkler, overall + per stratum; `_stim_only_conformal_widths` provides the M0 baseline.
6. `_score_models_stratified`, `_deep_cluster_bootstrap`, `_apply_go_rule_v2`,
   `_uncertainty_gate`, and `run_eval_v2(...)` wiring the §9 decision procedure end-to-end.

## 3. The three post-review fixes applied to finish the build

A prior build pass stopped mid-way on three issues; each is now fixed and covered:

1. **Test-call bug — `measured` passed in the `names` slot.** All fixture call sites now pass
   the arguments in signature order (`hop_distances(names, chem, gap)`,
   `run_eval_v2(names, chem, gap, measured, …)`, `_deep_scramble_null_ensemble(names, chem,
   gap, gaba, measured, …)`, `conformal_held_uncertainty(predict_abs, measured, …)`). A
   `measured` object in the `names` slot would raise (it has no index-build semantics), so no
   such call can pass silently — verified none remain.

2. **Over-strong detection assertion.** `test_deep_signal_twin_beats_first_hop_only_on_deep`
   now asserts ONLY the **capacity-pinned primary contrast** — `mean(twin) > mean(M1)` and
   `Δ_DEEP[M1] > 0` (point estimate) — **not** that the twin beats stimulus-only on DEEP and
   **not** CI-separation. This matches the design: beating stimulus-only is a *separate,
   harder* §9 bar. On the signal fixture the twin genuinely does **not** beat stimulus-only on
   DEEP (Δ_DEEP[stim] = −0.112), so the stronger assertion would have **failed** on a correct
   harness. The relaxed test still has teeth: it falsifies a harness that cannot isolate the
   M2-vs-M1 beyond-first-hop signal (observed Δ_DEEP[M1] = +0.229, CI [0.041, 0.412]).

3. **Wrong premise in the M1-capacity test.** The correct fact is that **`g` is GLOBALLY
   refit whenever the anatomy changes** (every first-hop training pair's features shift, so the
   fitted `c₃…c₅` shift). `test_m1_has_zero_polysynaptic_capacity_off_first_hop` therefore
   makes **no anatomy-invariance claim**; it only checks the decomposition identity
   `M1(s,r) = c₃·same_class + c₄·gaba_pre + c₅·bias` for the *actually-fitted* `g` on every
   DEEP pair (where chem=gap=log1p=0). The same fact is stated in the `deep_scramble` design
   ("first-hop predictions change only through the globally-refit `g`, never through
   scrambling its own edges"), keeping the null's logic consistent.

## 4. Fixture results (synthetic only; deterministic, seeded, CPU)

`.venv/bin/python -m pytest experiments/EXP-SNSR/tests/test_snsr02_leakage.py -q` →
**18 passed** (≈84 s). `…/test_snsr01_leakage.py -q` → **16 passed** (SNSR-01 leakage suite
re-run, still green — the frozen harness is untouched).

| Surface (teeth) | Fixture | Result |
|---|---|---|
| **(a) hop strata anatomy-only** | corrupt every held response ×1e6 / sign / zero / perm / noise × seeds | hop-distance matrix AND every held stratum label **bit-identical** |
| **(b) deep-scramble freezes first-hop** | `deep_scramble` on signal fixture | scored-stim chem out-rows + gap rows/cols **bit-identical**; interior edges actually changed; chem/gap edge counts preserved |
| **(b) deep-scramble refits + non-degenerate** | ≥60-draw ensemble | ≥60 finite draws, non-zero null spread, not a degenerate tie |
| **(b) deep-scramble held-independent** | corrupt held, re-run null | null mean/std/`nulls_ge_twin` **bit-identical** |
| **(c) conformal widths train-only** | corrupt held (all modes/seeds) | frozen `q_{H,δ}` **bit-identical**; FIRST & DEEP calibration counts > 0 |
| **(d) scoring subset keeps audit clean** | full `run_eval_v2` + fresh fits | `audit ∩ held = ∅`, `audit ⊆ train` |
| **M2 = frozen SNSR-01 twin** | compare to plain frozen twin on same inputs | α, `coef`, `sr`, and operator `P_frozen()` **bit-identical** (no re-tune, no deep-objective α re-selection) |
| **DOF pinned / g shared** | M0/M1/M2/M3 | `len(coef)=6` each; `M1.coef == M2.coef == M3.coef`; `α∈ALPHA_GRID`, `β∈BETA_GRID` |
| **M1 zero deep capacity** | every DEEP held pair | `M1 = c₃·same_class + c₄·gaba_pre + c₅·bias` to 1e-12 |
| **structural guard passes M1/M2/M3; rejects trap** | multi-mode corruption | all three pass; `DirectFunatlasTwin` leak-trap → `LeakageError` |
| **DETECTION (signal)** | genuine multi-hop generator | DEEP twin **0.334** > M1 **0.118**, Δ **+0.229**, CI **[0.041, 0.412]** excludes 0 |
| **BOUNDING (firsthop)** | first-hop-only generator | DEEP twin−M1 Δ **−0.017**, CI **includes 0**; GO primary **False**, bounded-negative **True**; M3 β selected **0.0** |
| **GO rule end-to-end** | signal, ≥60 null | all §9 keys present (strata, null, DEEP cluster bootstrap, uncertainty gate, decomposition, DOF) computed inside frozen `run_eval_v2` |
| **scope gate** | `source="real"` | refuses (even with token, without approval flag) — `RuntimeError` |

(Fixtures use a **class-structured** synthetic connectome so `same_class` varies across
response neurons — M1 is non-degenerate off the first hop and all four strata are exercised.
`signal` = genuine `(I−α·Dₙ)⁻¹−I` propagation; `firsthop` = the first-hop map `Dₙ` directly,
no propagation — the honest-prior bounded-negative world. Tests are hermetic; no DANDI/Cook
fetch.)

## 5. Model-ladder DOF accounting (capacity-pinned)

| model | prediction | free DOF | polysynaptic capacity | leakage |
|---|---|---|---|---|
| **M0** stimulus-only | per-`r` TRAIN grand mean | **0** (identity-independent) | none | none (identity-independent) |
| **M1** first-hop-only | `g(features(s→r))`, no propagation | **6** (g) | **none** (collapses to class/gaba/bias off hop-1) | `g` fit on TRAIN only (audited) |
| **M2** propagation twin *(primary richer class; = FROZEN SNSR-01 twin, reused unchanged)* | `(I−αA)⁻¹−I` through the measured-functional TRAIN graph | **7** = 6 (g) + 1 (α∈{0.3,0.6,0.9}) | **all-orders** multi-hop | α LOO-on-TRAIN; held never read |
| **M3** explicit-2-hop *(confirmatory richer class)* | `g(s→r)+β·Σ_m g(s→m)·w_meas(m→r)` | **7** = 6 (g, **shared** with M1/M2) + 1 (β∈{0,0.25,0.5,1.0}) | **exactly 2-hop** | β LOO-on-TRAIN, DEEP objective |

**Primary contrast = M2 vs M1 on the DEEP stratum** — richer vs shallow class differing by
**exactly one DOF (α)**. M3 is confirmatory only; its β grid includes 0.0, so there is **no
DOF search to rescue a positive** (the grid is frozen before the run). M2's +1 DOF (α) and
M3's +1 DOF (β) are selected by **leave-one-TRAIN-identity-out against the DEEP objective** —
the richer class gets its best honest chance at the deep target with **zero held leakage**.

## 6. M2 is the frozen SNSR-01 twin, UNCHANGED — explicit confirmation

- `run_eval_v2` builds M2 as `T.FunctionalConnectivityTwin(names, chem, gap, gaba,
  extra_layers)`, fits it exactly as EXP-SNSR-01 does (aggregate-LOO α selection), freezes →
  reloads with **no refit**, and uses it as the "twin" predictor.
- `test_m2_reuses_the_frozen_snsr01_twin_unchanged` asserts bit-identical `α`, `coef`, `sr`,
  and `P_frozen()` versus a plainly-constructed frozen SNSR-01 twin on the same inputs — **no
  re-tuning and no deep-objective α re-selection for M2**. The DEEP objective is used only to
  select M3's β and (per design) does not alter M2.
- `snsr01_twin.py` was **not edited**. The SNSR-01 leakage suite re-runs green (§4).

## 7. Explicit scope statement — the real ≥2-hop held-out eval was NOT run

- **No real held-out evaluation was executed.** `run_eval_v2` was called with
  `source="synthetic"` only. It **refuses** `source="real"` in this build (verified by
  `test_run_eval_v2_refuses_real_source`) unless the director-gate token **and**
  `allow_real_eval=True` are both supplied — they are not supplied here.
- **The real held-identity deep accuracy was never computed or viewed.** No real twin/ladder
  was fit on the DANDI cache; no real DEEP amplitude-Spearman on the 29 held identities exists
  in this work. The §7 feasibility numbers quoted in the design touched anatomy + counts only.
- **No data fetched (0 bytes).** The pipeline reuses the pre-existing gitignored
  `EXP-CELEGANS01/cache/trials.npz`, the Cook loader, and the committed CELEGANS01 split,
  read-only.
- **No git commit.** Code + markdown + tests only; result JSON stays gitignored under
  `experiments/EXP-SNSR/cache/`. The director commits.

## 8. Ready for independent adversarial review

The frozen candidate (`EXP-SNSR-02_DESIGN.md` + `snsr02_hopstrat.py` +
`tests/test_snsr02_leakage.py`) is **ready for independent adversarial (R2-level) review**.
All 18 new fixtures + the 16 reused SNSR-01 leakage fixtures pass. The complete §9 decision
procedure (BFS strata, M0–M3 ladder, FIRST-vs-DEEP decomposition, ≥60-draw deep-scramble null,
DEEP cluster bootstrap, hop-stratified conformal uncertainty, GO rule) is frozen **inside**
`run_eval_v2` — nothing is left to post-freeze code. On approval + freeze, the director-gated
real run wires the committed EXP-CELEGANS01 split + on-disk `trials.npz` into
`run_eval_v2(..., source="real", allow_real_eval=True, director_gate_token=...)` with **no
change** to the ladder, metric, nulls, strata, or the leakage constraints.

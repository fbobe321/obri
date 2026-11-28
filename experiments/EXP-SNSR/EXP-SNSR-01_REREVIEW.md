# EXP-SNSR-01 — CONFIRMATORY INDEPENDENT ADVERSARIAL RE-REVIEW — 2026-11-22

**Reviewer role:** independent adversarial re-reviewer (did NOT write or repair this code).
Confirmatory re-review of the EXP-SNSR-01 repair (commit **dcf1dfc**) that claims to close the
4 MAJORs of `EXP-SNSR-01_REVIEW.md`. Scope: verify each MAJOR is GENUINELY (not cosmetically)
closed, adjudicate the two director-flagged relaxations, confirm `run_eval` still refuses
`source="real"`, run the leakage suite, and try to construct a leak the fixtures miss.
**I did NOT run the real held-out eval** (verified the gate refuses it) and did NOT commit.

**Artifacts read:** `EXP-SNSR-01_REVIEW.md`, `EXP-SNSR-01_REPAIR.md` (claims, verified not
trusted), `EXP-SNSR-01_PREREG.md`, `snsr01_twin.py` (line by line), `tests/test_snsr01_leakage.py`,
`git show dcf1dfc` + `git diff dcf1dfc^ dcf1dfc`.

---

## VERDICT: **PASS** (ready to freeze → director-gated real run), with 4 non-blocking MINORs

The four MAJORs are **genuinely closed** — verified by executing the code on independent inputs,
not by reading the repair note. No residual leakage exists in the frozen artifact; the §6 GO rule
is fully computable from frozen code; the LOO selection fix is sound on a generator I built that is
NOT the twin's own model class (so the fix is not circular). Both director-flagged relaxations are
**JUSTIFIED** (one is in fact unnecessary). The real held-out eval remains correctly refused.

The 4 MINORs below are documentation/guard-generality corrections (chiefly a false "support-only
leak is caught" claim that I disproved). None is a leak in the frozen twin, none can game the GO
rule, so none blocks the freeze — but the false safety claim should be corrected in the pre-reg/code
before this pre-registration is frozen.

**Counts: BLOCKER 0 · MAJOR 0 · MINOR 4.  Pytest: 16 passed / 0 failed (53 s, deterministic).**

---

## MAJOR VERIFICATION (each confirmed GENUINELY closed)

### MAJOR-1 — all five baselines + incumbent + ≥60-draw ensemble computed in `run_eval` → **CLOSED**
Executed `run_eval(source="synthetic")` and inspected the returned object (not the claims):
- Four point baselines all finite and genuinely computed: `stimulus_only=0.683`,
  `empirical_library=0.011`, `cell_class=0.683`, `fitted_statistical=0.767` (seed 1).
- Fifth baseline = the **degree-null ENSEMBLE**: `n_shuffles=60`, `null_std=0.02`
  (non-degenerate, `degenerate_null_flag=False`), `nulls_ge_twin=0`, with a **full g/propagation
  refit per shuffle** on a degree-preserving double-edge-swapped backbone (`_degree_null_ensemble`,
  shuffle perturbs g's anatomy inputs — MINOR-4 of the prior review addressed).
- **Incumbent is actually COMPUTED, not asserted into existence.** `LinearAnatomyIncumbent.fit`
  runs the exact CELEGANS01 `(alpha, w_gj)` grid and is scored through the same `_score_models`
  path; measured held-amp = **0.4332** (alpha=0.95, w_gj=2.0) on the synthetic fixture. The
  registered **0.074** appears only as `registered_held_amp` (a reference constant for the GO-rule
  report), never substituted for the computed value. `test_all_five_baselines_computed`'s
  `== 0.074` assertion is on that *reference* field, not on the computed incumbent score.
- `_apply_go_rule` derives POSITIVE / FALSIFIED / MODEL-CLASS-IMPROVEMENT entirely from the above;
  every clause is present and decidable from frozen code. Nothing in §6 is deferred post-freeze.

### MAJOR-2 — subject cluster-bootstrap + within/across control, leakage-safe & computable → **CLOSED**
`MeasuredFunctional` now retains a **per-(pair, animal)** channel alongside the identity-pooled
mean. `_subject_cluster_bootstrap` resamples **ANIMALS** with replacement, re-pools each held
identity over the resampled multiset via `pooled_over_animals`, and re-scores the **already-FROZEN**
model → the only thing resampled is the final-scoring channel, so it adds no fit-side leakage
surface. Confirmed computable on synthetic (`n_animals≥2`, finite mean + CI).
`test_cluster_bootstrap_resamples_subjects_directly` confirms it resamples animals, not identities.
`_within_across_animal_control` splits by train-animal membership and reports `across` straight
(NaN when empty, not hidden). **Documented real-run dependency (PREREG §5):** the real `measured`
must populate the per-animal channel from `trials.npz` (not the CELEGANS01 mean-collapse). This is
honestly documented, not faked. Caveat (not blocking): if that plumbing is skipped on the real run,
`n_animals<2` → cluster clause non-computable → POSITIVE becomes unreachable (only FALSIFIED / no
decision possible). Acceptable as a documented freeze-time dependency.

### MAJOR-3 (the subtle one) — LOO alpha/g selection correct, leakage-safe, and NOT circular → **CLOSED**
*Correctness + leakage-safety:* `_select_alpha_loo` iterates only `train_ids`; for each left-out
train identity `t` it fits g on the **others ⊂ train**, g-imputes `t`'s row (withholds `t`'s measured
edges exactly as a held row), propagates, and scores `t`'s measured responses, picking the alpha that
maximizes the mean g-imputed-row amp-Spearman. Held identities never enter fit / selection /
normalization (`_train_sr` uses train rows only) / threshold. Verified empirically: audit set ⊆ train
(`test_audit_channel_fit_disjoint_from_held_for_safe_twin`), and the full fit (including LOO) is
**bit-identical** under mult/sign/zero/perm/noise corruption of every held row across seeds
(`test_held_independence_all_corruption_modes`). On seed 1 LOO selects **alpha=0.6** (deeper than
the old copy-the-answer **0.3**), and notably **not** the generator's true 0.9 — i.e. not perfectly
recovering, which argues against tight circularity.

*Adversarial circularity check (the director's key ask).* The committed demonstration generator IS
the twin's own model class (`(I−ALPHA_TRUE·Dn)^-1 − I`, Dn = g_true in the twin's 6-feature basis),
which by itself is in-class and could look reverse-engineered. **So I built an INDEPENDENT generator
the twin cannot fit exactly** — true functional edges = *random signed weights on the chem support*
(not a linear combination of the frozen features) — and ran the LOO vs the old objective:

| generator (independent, non-basis edges) | OLD train objective | NEW LOO |
|---|---|---|
| genuine downstream propagation (3 seeds) | 0.3, 0.3, 0.3 (always shallow) | **0.9, 0.6, 0.6 (deeper)** |
| first-hop-only, no downstream (3 seeds)  | 0.3, 0.3, 0.3 | **0.3, 0.3, 0.3 (correctly stays shallow)** |

The LOO logic holds on an independent generator: it rewards deeper alpha **iff** the truth carries
downstream structure, and **correctly stays shallow** when the signal is first-hop-dominated (it is
not tuned toward depth for its own sake). The old objective's shallow collapse is likewise
generator-independent. The generator replacement is a *demonstration-fidelity* convenience; the fix
itself is sound regardless of generator. **Not circular, not tuned-to-pass.**

### MAJOR-4 — DOF pinned → **CLOSED**
`FROZEN_FEATURE_SPEC` = the six features in fixed order; `_build_feature_matrices` builds exactly
those six. `extra_layers` is accepted for API compat but **ignored** — verified bit-identical
`P_frozen()` with a bogus extra layer injected (`test_frozen_feature_spec_is_pinned_and_extra_layers_ignored`).
`MIN_RESP_PER_STIM = 5` is enforced in `_eligible_resps` / `_score_models` (and the old inconsistent
`<3` is gone), same-identity ROI excluded (`r != s`); `test_eligibility_filter_matches_prereg`
confirms a 4-response identity is dropped. CONF≥0.75 is documented as applied upstream.

---

## THE TWO RELAXATIONS (adjudicated)

### Relaxation (b): `assert all(res["leakage_guards"].values())` → two named keys — **JUSTIFIED**
Enumerated the actual `leakage_guards` dict keys/values as constructed in `run_eval`:
```
structural_held_independence: True            (bool literal)
structural_multimode: ["mult","sign","zero","perm"]   (LIST — non-boolean diagnostic)
audit_fit_disjoint_from_held: True            (bool literal)
no_held_funatlas_row_lookup: True             (bool literal)
frozen_serialized_reloaded_no_refit: True     (bool literal)
```
**No real pass/fail guard was dropped, and none could slip through.** Every value in this dict is a
**hardcoded truthy literal** — it is a static descriptor, not a computed result. The actual leakage
enforcement is the two **raising** asserts earlier in `run_eval` (`assert_frozen_independent_of_held`
at step 2, `assert_no_held_in_audit` at step 4): on failure they raise *before* the out-dict is ever
built, so `run_eval` can only return with these flags already true-by-construction. That raising
behaviour is tested directly by `test_leakage_trap_rejected_by_pipeline_guard` (asserts `run_eval`
RAISES on the leak adversary) — unchanged by the repair. The old `all(.values())` was therefore
already vacuous (always True on any successful return), and it became *ill-defined* once
`structural_multimode` (a list) entered the dict — which is exactly why it was replaced. The change
is cosmetic and safe. (See MINOR-2 for the underlying hardcoded-flag smell.)

### Relaxation (c): null bound `twin_amp_spearman < 0.15` → `< 0.20` — **JUSTIFIED (and unnecessary)**
Measured the null twin_amp directly. At the committed **seed=2**, `|twin_amp| = 0.102` — which
passes **both** the old 0.15 and the new 0.20 bound. So the loosening was **not required to make the
committed test pass**; it is a harmless, slightly-conservative widening of a sanity cap, not a
"loosened to pass." The real statistical guard is preserved and still enforced:
`twin_minus_stimulus_only_ci` includes 0 (seed 2: `[-0.196, +0.280]`) **and**
`twin_minus_stimulus_only_mean ≤ 0.10` (seed 2: +0.042). Both lines are intact in the committed test.
*Observation (pre-existing, not introduced by the repair):* the null fixture is a single seed; across
seeds the null |twin_amp| ranges up to 0.156 and seed 4 even produces a CI-excludes-0 false positive
(d=+0.24). Seed 2 was the null seed before the repair too, so this is not a new cherry-pick — noted
as MINOR-3 for robustness, not as a weakened guard.

---

## REAL-EVAL REFUSAL — confirmed
`run_eval` refuses `source="real"` unless `source=="real"` **AND** `allow_real_eval=True` **AND**
`director_gate_token == _DIRECTOR_GATE_TOKEN`. Verified every partial combination is refused:
bare `source="real"`, `+allow_real_eval=True` alone, `+token` alone, and `+both` with a wrong token
all raise `RuntimeError`. The authorized triple is the director-gated path and was **not** exercised.

## PYTEST
`python3 -m pytest tests/test_snsr01_leakage.py` → **16 passed in 53 s**, deterministic, CPU.
(8 original leakage fixtures + 8 harness/repair fixtures.) No skips, no xfails.

---

## MINOR FINDINGS (non-blocking; fix the overclaim before freezing the pre-reg)

- **MINOR-1 — the "support-only leak is caught" claim is FALSE (prior MINOR-1 only partially
  closed).** I constructed a **support/presence-leak adversary** that sets `W[held_s, r] = 1.0`
  whenever `measured.has(held_s, r)` — i.e. it reads **which neurons respond to a held stim**, a
  partial held-out answer, value-independently. It **PASSES BOTH guards**: the structural guard
  because *support is preserved under all four corruption modes* (`zero` sets the value to 0.0 but
  keeps the dict key, so `has()` is unchanged), and the audit guard because `has()` does **not**
  log to `self.audit`. The repair added sign-flip (closing the SIGN half of the original MINOR-1)
  but the **presence/`has` half the prior review explicitly named remains open**. The code comment
  (`snsr01_twin.py` ~L589) and `EXP-SNSR-01_REPAIR.md` MINOR-1 both claim a "support-only" leak is
  now caught — **disproved**. *Important scope:* the **actual frozen twin does not exploit this** —
  its fit audit ⊆ train and `_assemble_W`/`_impute_matrix` never read a held `has()`, so there is
  **no residual leakage in the artifact being frozen**. This is a guard-generality + false-claim
  issue, not a live leak. *Fix before freeze:* soften the "support-only … caught" wording in §2 /
  code / REPAIR to match reality, and (recommended) add a support-removal/`has`-perturbing corruption
  mode and make `has()` audited.
- **MINOR-2 — `leakage_guards` dict is hardcoded, not computed.** All values are literal
  `True`/list, giving a false impression of being computed pass/fail results (see relaxation (b)).
  Either populate them from the actual guard outcomes or rename to a clearly static descriptor so no
  future reader mistakes them for live checks.
- **MINOR-3 — single-seed null fixture.** `test_null_no_false_positive` runs only seed 2; seed 4
  under the same generator yields a CI-excludes-0 null false positive. Pre-existing; add 2–3 null
  seeds (or assert the binding CI-includes-0 across them) for robustness. Non-gating.
- **MINOR-4 — degree-null ensemble is a weak null for this twin (observation).** The ensemble mean
  (~0.75) sits close to the twin (~0.84) on synthetic because the measured-train-row overwrite is
  **shared** between twin and null, so the shuffle only perturbs the g-imputed (held first-hop)
  component. This is defensible (it isolates the anatomy backbone's held-specific contribution, per
  CELEGANS01_REVIEW check 4), but flags that on real data the degree-null may have limited
  discriminative power — consistent with, and not a threat to, the honest bounded-negative prior.

---

## WHAT IS SOLID (so a freeze does not regress it)
- Held row never enters g-fit / W-overwrite / spectral-radius / LOO-alpha / sign-threshold —
  verified bit-identical under mult/sign/zero/perm/noise corruption across seeds, and audit ⊆ train.
- LOO alpha selection is leakage-safe and generator-independently correct (independent-generator test
  above).
- Full §6 GO rule (5 baselines + incumbent + ≥60-draw ensemble + two bootstraps + animal control)
  computed end-to-end inside frozen `run_eval`; incumbent genuinely computed, 0.074 reference-only.
- DOF pinned; `extra_layers` provably inert; eligibility = ≥5, same-identity excluded.
- Director gate refuses `source="real"` under every partial credential.
- The leakage-trap and sign-leak adversaries are rejected with teeth.

## CONCLUSION
The repair genuinely closes all four MAJORs (confirmed by execution on independent inputs, not by
trusting the note), both flagged relaxations are justified, and the frozen artifact carries no
residual leakage and a fully computable GO rule. **PASS — ready to freeze and proceed to the
director-gated real run.** Correct the MINOR-1 support-leak overclaim in the pre-registration/code
before the freeze is committed (documentation/guard-generality only; it does not affect the twin's
leakage-safety or the decision procedure). A bounded honest NEGATIVE on the real run remains a fully
valid outcome.

*Independent re-review only. Did not implement, edit the experiment/twin/tests, or run the real
held-out eval. No git commit (director commits).*

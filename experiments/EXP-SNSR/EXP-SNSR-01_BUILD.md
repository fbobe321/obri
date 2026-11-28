# EXP-SNSR-01 — BUILD NOTE — 2026-11-22

What was built for the **frozen-candidate** EXP-SNSR-01 pipeline (leakage-safe
functional-connectivity twin for held-out-IDENTITY optogenetic perturbation prediction),
and the synthetic/fixture validation results. **The real DANDI-001075 held-out evaluation
was NOT run** (see §4).

## 1. Deliverables

| File | What |
|---|---|
| `EXP-SNSR-01_PREREG.md` | Frozen-candidate pre-registration: the FOUR leakage constraints verbatim, primary metric (amplitude-Spearman, reused), the five pre-registered baselines, incumbent-to-beat (linear-anatomy twin held-amp 0.074 vs stimulus-only 0.129), controls, the GO rule, and the honest bounded-negative prior. |
| `snsr01_twin.py` | The leakage-safe functional-connectivity twin (construction A) + `MeasuredFunctional` audited data wrapper + both leakage guards + `run_eval(...)` (director-gated against real labels). |
| `tests/test_snsr01_leakage.py` | SYNTHETIC-fixture pytest suite (8 tests, all pass): leakage-trap, true-signal, null, held-independence, audit, scope-gate. |
| `EXP-SNSR-01_BUILD.md` | This note. |

## 2. The twin (construction A), as built

`FunctionalConnectivityTwin` (in `snsr01_twin.py`):
- **Features from KNOWN anatomy only** (allowed for held identities — the experimenter knows
  which neuron is stimulated; EXP-CELEGANS01_REVIEW check 1): Cook chem synapse count, gap
  junction, log1p(chem), same-cell-class, GABA/NT presynaptic sign, and optional
  extrasynaptic NT layers.
- **g = signed least-squares** mapping those features → measured signed response, **fit on
  TRAINING-identity stims only** (audited channel; held never read).
- **W_func** = g-imputed everywhere (incl. all held rows, from known anatomy), then
  **overwritten with MEASURED functional edges for TRAINING identities only** (the
  "measured-functional graph of training identities").
- **Normalization** = spectral radius of the **TRAIN-only submatrix** (held rows excluded) —
  constraint (ii).
- **α** (propagation depth) selected by **LEAVE-ONE-TRAIN-IDENTITY-OUT, held-regime-matched**
  (MAJOR-3 repair): each left-out train identity's row is g-imputed exactly as a held row and
  α maximizes the mean g-imputed-row amplitude-Spearman over left-out train identities — NOT
  the old copy-the-answer TRAIN objective. **Sign threshold** fit on TRAIN (secondary).
- **Freeze → pickle → reload-no-refit** before any prediction — constraint (iii).

> **POST-REVIEW REPAIR (2026-11-22):** this build note predates the independent adversarial
> review (`EXP-SNSR-01_REVIEW.md`, 4 MAJORs). See `EXP-SNSR-01_REPAIR.md` for how each MAJOR
> was cleared. The frozen `run_eval` now computes the COMPLETE decision procedure (all five
> baselines + incumbent + ≥60-draw ensemble + subject cluster bootstrap + within/across-animal
> control + GO rule), α/g are LOO-selected, the feature set/eligibility are pinned, and the
> leakage guard is multi-mode. The §5 claim below ("no change to baselines") is now accurate
> **only because** those baselines are frozen INSIDE `run_eval`; it was the flagged inaccuracy
> at original freeze.

**Leakage guards with teeth:**
- `assert_frozen_independent_of_held` (**primary, evasion-proof**): rebuild after a 1e6
  corruption of every held identity's responses → frozen operator must be bit-identical.
- `assert_no_held_in_audit` (**secondary**): the fit audit of model-internal measured reads
  must be disjoint from the held set.
- `run_eval(..., source=...)` **refuses `source="real"`** unless the director-gate token AND
  `allow_real_eval=True` are both supplied — they are not supplied in this build.

## 3. Fixture results (synthetic only; deterministic, seeded, CPU)

`.venv/bin/python -m pytest experiments/EXP-SNSR/tests/test_snsr01_leakage.py -q` →
**8 passed.**

| Fixture | Result | Meaning |
|---|---|---|
| **(a) LEAKAGE-TRAP** | direct-Funatlas twin held amp = **1.0000** uncaught; pipeline guard **raises `LeakageError`** (structural + audit) | The trap is a real, near-perfect leak; the guard REJECTS it (teeth). |
| **(b) TRUE-SIGNAL** | leakage-safe twin held amp **0.458**, stimulus-only **−0.022**, paired diff **+0.480** (95% CI **[0.338, 0.620]**, n=12); all leakage guards pass | A genuine structure→function signal IS detected by the leakage-safe twin, with no leakage. |
| **(c) NULL** | twin held amp **0.021**, paired diff **+0.040** (95% CI **[−0.169, 0.257]** includes 0) | No structure→function signal → no false positive; twin does not credibly beat stimulus-only. |
| **(d) HELD-INDEPENDENCE** | corrupt held responses ×1e6 → frozen `coef`, `W_func`, α, `sr`, and operator **bit-identical** | Held identities never touch any fit statistic. |

(Fixtures use a small synthetic connectome + an injected structure→function generator; the
twin is parameterised so no DANDI/Cook fetch is needed — tests are hermetic and fast.)

## 4. Explicit scope statement — the real held-out eval was NOT run

- **No real held-out evaluation was executed.** `run_eval` was called with
  `source="synthetic"` only. It **refuses** `source="real"` in this build (verified by
  `test_run_eval_refuses_real_source`).
- **The real held-identity prediction accuracy was never computed or viewed.** No real twin
  was fit on the DANDI cache; no real amplitude-Spearman on the 29 held identities exists in
  this work.
- **No data fetched.** Only the pre-existing gitignored `EXP-CELEGANS01/cache/` was inspected
  (read-only, for the committed split and dataset stats quoted in the pre-reg). No 4 TB
  download; no bounded re-extraction performed.
- **No git commit.** Code + markdown + tests only; caches gitignored.

## 5. Ready for adversarial review

The frozen candidate (`EXP-SNSR-01_PREREG.md` + `snsr01_twin.py` +
`tests/test_snsr01_leakage.py`) is **ready for independent adversarial (R2-level) review**.
On approval + freeze, the director-gated real run wires the committed EXP-CELEGANS01 split +
on-disk `trials.npz` into `run_eval(..., source="real", allow_real_eval=True,
director_gate_token=...)` with **no change** to the twin, metric, baselines, or the four
leakage constraints.

# EXP-SNSR-01 — INDEPENDENT ADVERSARIAL REVIEW (pre-freeze) — 2026-11-22

**Reviewer role:** independent adversarial (R2-level) review of the FROZEN-CANDIDATE
pre-registration + code for OBRI **EXP-SNSR-01** (held-out-IDENTITY optogenetic
perturbation-response prediction with a leakage-safe functional-connectivity twin,
DANDI 001075). Read-only. I ran the committed synthetic leakage pytest (8 passed) and
synthetic/structural probes only. **I did NOT run the real held-out eval** (`run_eval`
refuses `source="real"` without the director token; I did not attempt to bypass it).

**Artifacts reviewed:** `EXP-SNSR-01_PREREG.md`, `snsr01_twin.py` (line by line),
`tests/test_snsr01_leakage.py`, `EXP-SNSR-01_BUILD.md`, `EXP-SNSR-01_READINESS.md`,
`SNSR_ASSESSMENT.md`, and the reused pipeline `EXP-CELEGANS01` (+ `_REVIEW/findings.json`),
`EXP-CELEGANS02` (+ `_REVIEW/findings.json`), `result_celegans01.json`.

---

## BOTTOM LINE

- **Residual held-out-response LEAKAGE: none found.** The twin's `fit` reads MEASURED
  responses only for TRAIN stim identities; the held identity's own row never enters g's
  regression, the W_func overwrite, the spectral-radius normalization, the α grid, or the
  sign threshold. The structural guard (`assert_frozen_independent_of_held`) genuinely has
  teeth against a direct-Funatlas-lookup adversary and I verified the safe twin is
  bit-identical under a 1e6 corruption of every held row. **The design is leakage-safe for
  magnitude leakage.** (Guard generality caveat → MINOR-1.)
- **BUT the frozen artifact is NOT freeze-ready as a *decision procedure*.** The frozen
  `run_eval` computes only **1 of the 5 pre-registered baselines** and **none** of the
  degree-null ENSEMBLE, incumbent comparison, cluster-bootstrap-over-subjects, or
  within/across-animal control that the §6 GO rule explicitly requires — so the
  pre-registered GO rule **cannot be evaluated by the code being frozen**, and two of those
  statistics **cannot even be computed** from the frozen data abstraction. The BUILD/PREREG
  claim that the real run wires in "with **no change** to the … baselines" is false.
- **The estimator is mis-tuned for the regime it is used in** (MAJOR-3): α (and implicitly
  g) are selected on a TRAIN objective whose optimum is "copy the measured answer," which is
  structurally unavailable for held rows — biasing selection toward shallow propagation that
  *suppresses the twin's only claimed advantage* (downstream) and collapsing the held-row
  prediction toward a reweighted-anatomy predictor (numerically demonstrated below).

**VERDICT: CHANGES-REQUIRED.** Not BLOCK (no residual leakage; the design is salvageable and
a leakage-safe, non-vacuous test *is* achievable here). Not PASS (the frozen code cannot run
its own GO rule, the estimator is mis-tuned, and several researcher-DOF are unpinned). Fix the
MAJORs, re-freeze the *complete* evaluation harness with tests, then this can proceed.

Counts: **BLOCKER 0 · MAJOR 4 · MINOR 5.**

---

## IS A LEAKAGE-SAFE + NON-VACUOUS TEST ACHIEVABLE HERE?

**Yes, on both counts — but only after the MAJOR fixes.**

- **Leakage-safe:** achievable and essentially already achieved. The held-out quantity is the
  *response to stimulation of the held identity* (its W_func **row**). That row is never read
  on the fit channel; held identities enter only final scoring, exactly as
  CELEGANS01_REVIEW check 1 permits. A held identity appearing as a *response neuron* (column)
  inside a TRAIN stim's row is legitimately measured training data, not the held-out answer.
  The structural independence guard is a real, reproducible teeth-test.
- **Non-vacuous:** achievable *in principle* — a bounded negative is genuinely informative
  (it tests a *different model class* than the falsified linear-anatomy twin, with a learned
  signed structure→function correction g and a measured downstream graph), and a GO is
  logically reachable. **However, as currently parameterized the test is biased toward the
  null** (MAJOR-3): the train-tuned α actively down-weights downstream propagation, so the
  frozen held prediction is largely a monotone function of g(anatomy) — i.e., close to the
  already-falsified reweighted-anatomy class. Fixing α/g selection to match the held regime
  restores a *fair* non-vacuous test; without it, a negative would be partly an artifact of
  mis-tuning rather than biology, and would be low-information.

---

## MAJOR FINDINGS

### MAJOR-1 — The frozen `run_eval` cannot evaluate the pre-registered GO rule (freeze-blocking)
**Failure.** §4 pre-registers **5 baselines** (stimulus-only, empirical-library, cell-class,
fitted-statistical, degree-null **ensemble ≥60 draws**) + the **incumbent linear-anatomy twin
(0.074)**. §6's GO rule requires the twin to beat stimulus-only **AND** the ≥60-draw
degree-null ensemble (0/≥60 ≥ twin), with the incumbent paired comparison for the
"model-class improvement" credit. The frozen `run_eval` (snsr01_twin.py:352-436) computes
**only `stimulus_only` vs the twin** plus a held-identity bootstrap. There is **no**
cell-class / fitted-statistical / empirical-library baseline, **no** degree-null ensemble
(and no per-shuffle g/propagation refit on a degree-preserving-shuffled backbone — that code
does not exist anywhere in the module), and **no** incumbent load/compare. CELEGANS01's own
harness implemented all of these (`result_celegans01.json` → `scores`, `decisive_comparisons`,
`null_ensemble` with 60 draws). The BUILD §5 / PREREG §9 assertion that the real run wires in
"with **no change** to … baselines" is therefore incorrect: a substantial, **unfrozen,
untested** evaluation layer must be written *after* the freeze — precisely the surface a
pre-registration exists to close, and where post-hoc DOF (ensemble size, shuffle seeds,
refit objective, incumbent grid) can re-enter.
**Remedy.** Port CELEGANS01's full comparator + decisive-diff + 60-draw degree-null-ensemble
machinery (with the twin's g/propagation refit per shuffle) and the incumbent paired
comparison **into the frozen module**, add synthetic tests that exercise each, and re-freeze.
Nothing in §6 should depend on code written after freeze.

### MAJOR-2 — The §6 cluster-bootstrap-over-subjects (and within/across-animal control) is not computable from the frozen data abstraction
**Failure.** §5/§6 require a **cluster bootstrap over subjects** ("paired bootstrap over held
identities **AND** cluster bootstrap over subjects both exclude 0") and a within- vs
across-animal control. But `MeasuredFunctional` stores `dict[(stim,resp)] -> single scalar`,
and the upstream `load_pooled` (exp_celegans01.py:37-59) **collapses all per-animal values to
one mean per pair** (`n_animals` kept only as a count). Per-subject responses are discarded,
so **no subject-level resampling is possible** downstream. Note CELEGANS01 **also never
implemented** a subject cluster bootstrap (its `boot_ci` resamples held identities only) — so
this "reused control" was aspirational in the parent too. As frozen, a required clause of the
GO rule references a statistic the pipeline **cannot produce**.
**Remedy.** Either (a) re-plumb the data to retain per-(pair,animal) values and implement the
cluster bootstrap + within/across-animal split for real, with tests; or (b) explicitly strike
the subject cluster bootstrap and the animal control from the §6 decision rule and §5 controls
(pre-freeze), and justify relying on the held-identity bootstrap + degree-null ensemble alone
(as CELEGANS01 in fact did). Do not freeze a GO rule you cannot compute.

### MAJOR-3 — α (and g) are selected on a train regime that does NOT match the held regime, biasing the twin toward collapsing to anatomy
**Failure.** In `fit`, W_func's TRAIN rows are **overwritten with the measured responses**
(snsr01_twin.py:247-250), then α is chosen to maximize `amp_spearman(P[si,ri], ys)` over
those same TRAIN pairs (lines 263-272). For a train row i, `W[i,r] = ys` exactly, so
`P[i,r] ≈ (α/sr)·ys + O(α²)` and the train objective is maximized by **copying the measured
answer** — i.e., by **shallow** propagation. But for a **held** row the first hop is
g-imputed anatomy, *not* the measured answer, so the regime α is tuned on is the opposite of
the regime α is used in. The only mechanism that could help held rows — downstream
propagation through measured train neurons — is exactly what the train objective **penalizes**.
Measured on the signal fixture (seed 1):

| α | TRAIN amp-Spearman (selection objective) |
|---|---|
| 0.3 | **0.700** ← selected (shallow) |
| 0.6 | 0.233 |
| 0.9 | −0.339 |

With the selected α=0.3 (α²=0.09), the held-row operator is dominated by the first hop:
**Spearman(|P_frozen[held,·]|, |g(anatomy)[held,·]|) = 0.65.** I.e., the frozen twin's
held-out prediction is largely a monotone reweighting of anatomy — structurally close to the
already-FALSIFIED linear-anatomy class (CELEGANS01: held-amp 0.074 < 0.129). This does not
*leak*, but it (i) makes the test weaker/closer-to-vacuous than §1 claims and (ii) biases the
result toward the null for a non-biological reason (mis-tuned α), so a resulting negative
would be partly an artifact.
**Remedy.** Select α and fit g under a protocol that **matches the held regime**:
leave-one-train-identity-out, where the left-out identity's own measured row is **g-imputed
(withheld from W)** exactly as a held row is, and α maximizes held-style prediction of that
identity. Pre-register this selection protocol explicitly. (This also makes the α choice
honest rather than a copy-the-answer artifact.)

### MAJOR-4 — Researcher-DOF upstream of `run_eval` are unpinned at freeze
**Failure.** The frozen module leaves several model/scoring choices to the (post-freeze) real
run: the GABA sign set (`gaba=None` default), the **optional** Bentley extrasynaptic NT layers
(`extra_layers=None`; §1 says "(optionally)"), the exact feature vector, and the entire
observation-model/eligibility filter (CONF ≥ 0.75, exclude stimulated neuron & same-identity
ROIs, Cook-named, ≥5 response neurons) — all applied **upstream** when building `measured`,
none in the frozen module or tests. "Optional" features = a live post-freeze DOF that can move
the result. The scoring eligibility in `run_eval` (`len(resps) < 3`, lines 396-397) also does
not match CELEGANS01's ≥5-Cook-response-neuron eligibility, so "apples-to-apples with the
incumbent" is not guaranteed.
**Remedy.** Freeze the **exact** feature set (gaba in/out, which extra layers, in a fixed
deterministic order), and freeze the eligibility/observation-model filter identical to
CELEGANS01's, with a test asserting the frozen scored-identity set reproduces the committed
29-held eligibility. Make "optional" choices non-optional before freeze.

---

## MINOR FINDINGS

- **MINOR-1 — "evasion-proof" structural guard overclaims.** The corruption is *multiplicative*
  ×1e6 (lines 110-113, 321), which preserves **sign and support** of held entries. A twin that
  leaked only the *sign* or the *presence* (`has`) of a held response would pass the guard
  bit-identically. The actual twin does neither, but the "evasion-proof" wording (PREREG §2,
  BUILD §2) is too strong. *Remedy:* also corrupt with sign-flips, permutation, and zeroing of
  held rows across several seeds; assert independence under all.
- **MINOR-2 — split multiple-use.** The 29-held set has already been scored by CELEGANS01 (and
  is being reused read-only, which is correct for an incumbent comparison), but the researcher
  has seen CELEGANS01's held-level outcomes. Low risk given pre-registration + an anatomy-only
  twin whose held responses are never viewed, but a second model class on the *same* held set
  carries a mild garden-of-forking-paths risk. *Remedy:* acknowledge explicitly in §8; ideally
  confirm on a fresh independent identity split as a robustness check.
- **MINOR-3 — scoring-set threshold mismatch** (see MAJOR-4): `len(resps) < 3` vs CELEGANS01's
  ≥5. Pin to the parent's eligibility.
- **MINOR-4 — degree-null-ensemble degeneracy risk.** When MAJOR-1's ensemble is built, ensure
  the degree-preserving shuffle actually perturbs g's **inputs** (the anatomy backbone fed to
  the feature matrices) and that the per-shuffle refit is not a degenerate tie (the failure
  mode CELEGANS02_REVIEW flagged for the extrasynaptic null). Report twin vs the null
  *distribution*, per CELEGANS01_REVIEW check 4.
- **MINOR-5 — sign accuracy correctly de-weighted** (constant "no-response" ~0.79). Kept as
  secondary; no action, but ensure it is never silently used to rescue a null amplitude result.

---

## WHAT IS SOLID (so the fixes don't regress it)

- Held row never enters g-fit / W overwrite / normalization / α / threshold (verified by
  reading `fit` and by the bit-identical 1e6-corruption test — 8/8 pytest pass).
- Spectral radius from the **TRAIN-only submatrix** (held rows zeroed, lines 253-259) — note
  this is now a *train-measured-dependent* scalar (unlike CELEGANS01's fixed-anatomy sr), but
  it remains held-independent, which is what matters.
- Pooling-by-identity in `MeasuredFunctional` **matches** CELEGANS01's `load_pooled`, so the
  amplitude-Spearman metric is genuinely apples-to-apples with the incumbent.
- Director gate (`source="real"` refused without token + flag) works (verified).
- The honest bounded-negative framing (§1, §8) and the scoping of the incumbent are faithful
  to CELEGANS01/02 and their reviews.

---

## REQUIRED CHANGES (checklist before re-freeze)

1. **[MAJOR-1]** Freeze the *complete* evaluation harness: all 5 baselines + incumbent paired
   comparison + ≥60-draw degree-null ENSEMBLE (with per-shuffle g/propagation refit), with
   synthetic tests. Delete the false "no change to baselines" claim.
2. **[MAJOR-2]** Either implement a real subject cluster bootstrap + within/across-animal
   control on re-plumbed per-animal data, or strike them from the §6 GO rule and §5 controls.
   The GO rule must reference only computable statistics.
3. **[MAJOR-3]** Replace the copy-the-answer train α/g selection with a leave-one-train-
   identity-out, g-imputed-row protocol that matches the held regime; pre-register it.
4. **[MAJOR-4]** Pin the exact feature set and the CELEGANS01-identical eligibility/observation
   filter in the frozen module, with a test reproducing the committed held set.
5. **[MINOR-1..5]** Strengthen the structural guard (sign/support/permutation corruptions);
   soften "evasion-proof"; acknowledge split multiple-use; align scoring threshold; guard the
   ensemble against degenerate ties.

---

## FINAL VERDICT

**CHANGES-REQUIRED.** No residual held-out-response leakage was found and the core
leakage-safety design is sound and well-guarded; a leakage-safe **and** non-vacuous test is
achievable here. But the frozen candidate is **not** freeze-ready: the committed `run_eval`
cannot compute its own pre-registered §6 GO rule (MAJOR-1/-2), the estimator is selected on a
regime it is never applied in and consequently collapses toward the already-falsified anatomy
class (MAJOR-3), and material model/scoring DOF remain unpinned (MAJOR-4). Address the four
MAJORs (and the MINORs), re-freeze the complete harness with tests, and submit for a
confirmatory re-review before the director-gated real run.

*Independent review only. Did not implement, edit the experiment/twin/tests, or run the real
held-out eval. No git commit.*

```
git add experiments/EXP-SNSR/EXP-SNSR-01_REVIEW.md
```

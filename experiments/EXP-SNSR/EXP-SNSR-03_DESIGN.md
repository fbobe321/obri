# EXP-SNSR-03 / H1 — DESIGN (design-first, NOT frozen, NOT run) — 2026-11-23

**The owner's "stronger controls, beyond first-hop" milestone — the DECISIVE closure.
Does the frozen functional-connectivity twin capture IDENTITY-SPECIFIC POLYSYNAPTIC (≥2-hop)
C. elegans responses ABOVE the stimulus-only per-response marginal — under the STRONGEST null —
or is the beyond-first-hop advantage definitively bounded to ~0 on open data?**

Status: **DESIGN + LEAKAGE-SAFE BUILD SPEC ONLY.** No real held-out eval was run. No frozen code
written. No commit. This document is the input to: independent adversarial review → (if approved)
director commit → freeze (`snsr03_deepnull.py` extending the frozen SNSR-02 harness) → gated real
run. **Freeze/run stays GATED on independent review (SNSR discipline). The director commits.**

> **Scope ceiling (unchanged from SNSR-01/02).** Engineering/predictive test on real DANDI-001075
> data. **PREDICTION, not reconstruction.** A fitted propagation model ≠ recovered wiring ≠
> single-synapse weights ≠ memory/identity. calcium ≠ spikes; across-animal pooling by identity ≠
> same individual; Cook 2019 = generic cross-individual LABELED reference.
> **[MEASURED]:** connectome topology (Cook), NeuroPAL identity, ΔF/F, stim identity, graph
> hop-distance (derived from [MEASURED] anatomy). **[INFERRED]:** functional edge weights/kernels,
> the polysynaptic contribution.

---

## 0. HONEST RECONCILIATION — what SNSR-02 ALREADY did, and therefore what SNSR-03 must NOT re-claim

A design-first integrity check **before** stating novelty. The Track-E backlog line (E-NEXT-2) and
the milestone sketch describe SNSR-03 as "a deep-scramble null (freeze monosynaptic fan-out, permute
interior ≥2-hop edges) + ≥2-hop responses scored in isolation." **Taken literally, that is what
EXP-SNSR-02 already shipped and ran** (`snsr02_hopstrat.py`: `deep_scramble` freezes every scored
stimulus's monosynaptic out-row and degree-preservingly double-edge-swaps + weight-permutes only the
interior edges; `_deep_scramble_null_ensemble` scores the twin's DEEP amp-Spearman against ≥60 such
draws; `_score_models_stratified(which=DEEP)` scores the ≥2-hop stratum in isolation; a DEEP animal
cluster-bootstrap and hop-stratified split-conformal are already wired). **Re-running that would be
intra-OBRI duplication, not progress.** SNSR-03 is justified ONLY by the two specific, documented
weaknesses that SNSR-02's own RESULT exposed — and it fixes exactly those, with **no new model**:

1. **SNSR-02's deep-scramble null was not the binding control; it "collapsed."** SNSR-02 found the
   twin *does* beat the fan-out-preserving deep-scramble null on DEEP (0/60, +0.004) and beats M1
   first-hop-only (+0.115) — **"but only because those collapse on deep; the twin's deep skill is
   almost entirely the stimulus-only grand mean"** (RESULT §Headline). The actual binding bar was
   **stimulus-only**, which the twin **tied** (Δ_DEEP[stim] = +0.0095, CI includes 0). The null was
   scored on **raw** DEEP amp-Spearman, so "beats null" conflated *identity-independent per-response
   grand-mean skill* (which the scramble destroys, hence collapses) with *specific polysynaptic
   routing skill* (the thing under test). A null the twin beats only because the null loses the
   grand mean does **not** isolate polysynaptic wiring.
2. **SNSR-02's deep result was INCONCLUSIVE, not a decisive bound.** Δ_DEEP[stim] = +0.0095, CI
   **[−0.0074, +0.0279]** includes **both 0 and +0.028** (≈ the first-hop effect size), and flips to
   **−0.0083 at d≥3**. It neither detected a deep effect nor bounded one — it is a wide, two-sided
   open interval, not a closure.

**SNSR-03's genuine, honest increment (a controls/analysis refinement ONLY, reusing the frozen
twin/ladder):**
- **(a) stimulus-only-RESIDUALIZED isolated ≥2-hop scoring** — remove the per-response-neuron
  TRAIN grand mean `m0(r)` from BOTH prediction and target before the DEEP rank test, so the
  estimand is *identity-specific polysynaptic skill above the stimulus-only marginal* — precisely
  the component that tied stim-only in SNSR-02 and that the SNSR-02 null could not isolate.
- **(b) a STRICTLY STRONGER, residual-scored, strength-preserving deep-scramble null** — the same
  fan-out-freeze + degree-preserving interior swap as SNSR-02, **plus** node-local (per-presynaptic-
  node) weight permutation that preserves each interior node's weighted throughput, **scored on the
  residualized metric** so it retains the grand mean and therefore **does not collapse**. Beating
  THIS null is equivalent to specific-wiring skill above the marginal — the SNSR-02 confound is gone.
- **(c) a pre-registered two-sided DETECT-or-EQUIVALENCE (TOST) decision**, sign-aware, animal-
  cluster-robust, with **d=2 and d≥3 as co-primary strata** (SNSR-02 flagged the d≥3 sign flip) and
  hop-stratified split-conformal as a gate — converting SNSR-02's *inconclusive* wide CI into a
  *definitive* closure (detect ≥ MDE, OR equivalence-bound below an MDE-scale margin).

Everything else — the frozen M2 twin (= SNSR-01 twin, reused bit-identically), M0/M1/M3 ladder, BFS
hop-distance on Cook, the committed held-out-IDENTITY split, both leakage guards, the conformal
machinery — is **reused verbatim**. The only new things are the residualization, the stronger null,
and the decisive rule. **No new model-complexity search.**

---

## 1. Hypothesis + pre-registered GO rule (stated BEFORE any run)

### 1.1 Primary estimand (new in SNSR-03 — the residualized DEEP skill)

Let `m0(r)` = the stimulus-only predictor = the **per-response-neuron TRAIN grand mean** of
`|ΔF/F|` (the frozen `T.stimulus_only_predictor(measured, train_ids)`; **TRAIN-only, leakage-safe**).
For a held stimulus `s` and its DEEP-stratum (`d(s,r) ≥ 2`) eligible responses `r`:

- residual target:      `y_res(s,r)  = |ΔF/F_meas(s,r)| − m0(r)`
- residual prediction:  `p_res_M(s,r) = |pred_M(s,r)|    − m0(r)`   for model `M ∈ {twin, M1, null-draw}`

Per-held-identity residualized DEEP skill: `ρ_res^M(s) = Spearman( p_res_M(s,·), y_res(s,·) )` over
that identity's DEEP responses (require `≥ MIN_RESP_PER_STIM = 5` within the stratum, as SNSR-02).
Because `m0(r)` varies **across r**, subtracting it changes the within-`s` ranking — it removes the
component rankable by "which neuron responds large on average," leaving only identity-specific
deviation. **By construction the stimulus-only model M0 has residual prediction ≡ 0 ⇒ zero
residualized skill** — so "the twin beats stimulus-only on DEEP" becomes the clean, single statement
**`Δ_res ≔ mean_s ρ_res^twin(s) > 0`**. This is the primary estimand. (SNSR-02's raw paired
`Δ_DEEP = twin−stim` is retained as a SECONDARY continuity metric, reported for bit-comparability.)

### 1.2 Pre-registered power thresholds (frozen before the run)

- **MDE (detection floor):** `≈ 0.018` — the SNSR-02 DEEP per-identity paired-bootstrap half-width at
  n=29 held identities; corroborated by the tighter animal-cluster half-width `≈ 0.012`.
- **δ_equiv (equivalence margin):** `0.02`. Justification, pre-registered: a residual polysynaptic
  effect **< 0.02** is (i) below the detection floor, and (ii) smaller than the **first-hop** effect
  the twin genuinely has (+0.019 raw) — i.e. any beyond-first-hop skill below δ_equiv is, by the
  mission's own standard, *not of consequential size*. (Honesty, stated up front: SNSR-02's cluster
  CI upper bound was +0.0234 on the raw paired estimand; see §4 — the equivalence branch is powered
  but **borderline** against that spread, and the MDE verdict in §4 says so plainly.)

### 1.3 The GO rule (sign-aware, cluster-robust, hop-stratified; 90% CIs)

All CIs are **90%** (two one-sided 0.05 for TOST), animal-cluster-robust (bootstrap over the 104
animals, the primary CI — it was tighter and is the artifact-controlling inference in SNSR-02),
corroborated by the paired-over-held-identities CI. Decision is on **amplitude-Spearman**; sign
accuracy remains non-discriminative (reported only).

- **GO — "captures identity-specific polysynaptic (≥2-hop) interactions" (H1 confirmed):** ALL of —
  1. `Δ_res > 0`, 90% **cluster-over-animals** CI lower bound **> 0** AND paired-held-id CI lower
     bound **> 0** (detection: residual skill above the per-r marginal);
  2. point estimate `Δ_res ≥ MDE (0.018)` (the effect is of **consequential** size, not a sliver);
  3. `Δ_res^{twin} − Δ_res^{M1}` > 0, paired-held-id CI excludes 0 (the richer class beats the
     first-hop-only class **on the residual** — M1's residual skill is near-0 by construction, so
     this guards against a g-class/bias artifact);
  4. twin beats the **residual-scored strength-preserving deep-scramble null** (0 / ≥200 draws ≥
     twin on the residualized DEEP metric; `degenerate_null_flag` False);
  5. **co-primary strata agree in sign:** `Δ_res(d=2) > 0` AND `Δ_res(d≥3) ≥ 0` (a d=2-only positive
     with a d≥3 sign flip is **not** GO — it is reported as depth-decaying, PARTIAL);
  6. uncertainty gate (reused): DEEP empirical coverage within ±0.10 of nominal AND twin Winkler
     score ≤ stimulus-only at matched coverage.
  → **License (prediction, not reconstruction):** *"On held-out C. elegans optogenetic data, the
  biologically-constrained functional-connectivity twin predicts identity-specific polysynaptic
  (≥2-hop) response structure beyond the stimulus-only marginal and beyond a first-hop-only model,
  with specific interior wiring (strength-preserving deep-scramble null) and calibrated uncertainty —
  a test no published or prior OBRI work performs."*

- **BOUNDED-NEGATIVE-DECISIVE — equivalence closure (the honest-prior EXPECTED outcome, the primary
  deliverable):** `Δ_res`'s 90% cluster-over-animals CI **upper bound < δ_equiv (0.02)** AND the twin
  lies **within** the residual-scored null distribution (`nulls_ge_twin ≥ 1`). This establishes the
  beyond-first-hop residual advantage is **smaller than the MDE-scale margin and smaller than the
  first-hop effect** — a definitive statistical closure: *"no consequential identity-specific
  polysynaptic advantage exists over the stimulus-only marginal in open DANDI-001075 data."*

- **INCONCLUSIVE (pre-registered failure-to-close branch, reported straight):** the 90% CI straddles
  both 0 and δ_equiv. Pre-registered reading: *at n=29 held identities the OPEN-DATA ceiling, not the
  model, is binding; the beyond-first-hop question cannot be closed on 001075 and requires the
  owner-gated causal-2-hop dataset (B1_ACQUISITION_PLAN).* No post-hoc DOF/stratum/null change to
  rescue a decision.

- **Always reported regardless of branch:** the residualized AND raw first-hop-vs-deep decomposition;
  d=2 vs d≥3 co-primary; full calibration curve + per-stratum coverage; the raw SNSR-02 contrast
  recomputed (continuity); the residual-null spread + `p_approx`; a fresh-independent-split
  confirmatory (8 seeds, non-gating).

No post-hoc metric, stratum boundary, model, null, grid, MDE, or δ_equiv change after freeze.

---

## 2. The model ladder (reused verbatim; the ONLY new object is the null)

| model | prediction | free DOF | polysynaptic capacity | role in SNSR-03 |
|---|---|---|---|---|
| **M0** stimulus-only | per-`r` TRAIN grand mean `m0(r)` | 0 | none | the residualization reference (≡ residual 0) |
| **M1** first-hop-only | `g(features(s→r))`, NO propagation | 6 (g) | none (collapses to class/gaba/bias off hop-1) | residual-skill guard (clause 3) |
| **M2** propagation twin **(= FROZEN SNSR-01 twin, reused UNCHANGED)** | `(I−αA)^{-1}−I` through the measured-functional TRAIN graph | 7 = 6(g)+1(α) | all-orders multi-hop | the model under test |
| **M3** explicit-2-hop | `g(s→r)+β·Σ_m g(s→m)·w_meas(m→r)` | 7 = 6(g shared)+1(β) | exactly 2-hop | confirmatory only (β grid incl 0.0) |
| **N (deep-scramble null)** | twin refit on fan-out-frozen, strength-preserving interior-scrambled anatomy | — | *specific* interior routing destroyed, degree+strength+fan-out preserved | **the new, stronger, residual-scored null** |

**Primary contrast = M2 (residualized) vs the residual-scored deep-scramble null N on DEEP**, with
M0 (reference 0) and M1 (residual guard) as the two baselines. M2 is **not re-tuned**: the harness
builds it via `T.FunctionalConnectivityTwin(...).fit(...) → freeze_bytes → load_bytes` (no refit),
bit-identical to the frozen SNSR-01 twin (α, coef, sr, operator) — enforced by a reused fixture.

### The deep-scramble null — EXACT construction (what is frozen vs permuted; leakage-safety)

Extends SNSR-02's `deep_scramble`. Per null draw, on the binarized Cook graph:

**FROZEN (never touched):**
- Every **scored stimulus identity's** entire monosynaptic out-row — chem edges `s→·` (topology +
  weight) and every gap edge touching `s` — is kept **bit-identical** (SNSR-02's fan-out freeze).
  ⇒ each scored stimulus's **first-hop fan-out is unchanged**, so first-hop predictions move only
  through the globally-refit `g`, never through scrambling a scored stimulus's own edges.
- **No held measured response** is read anywhere in null construction (anatomy-only).

**PERMUTED (interior/downstream only):**
- The **complement** edge set (edges whose presynaptic node is **not** a scored stimulus) is
  **degree-preservingly double-edge-swapped** (directed chem; symmetric gap), exactly as SNSR-02.
- **NEW (strictly stronger):** interior edge weights are permuted **node-locally** — within each
  presynaptic node's own interior out-edge set — rather than globally, so **each interior node
  retains its total weighted throughput** (degree AND strength preserved, not just degree). This is a
  strictly more conservative null: it removes only *which specific downstream targets a given
  interior node routes to*, holding each node's fan-out magnitude fixed.
- **NEW (diagnostic / rejection filter):** record each draw's interior ≥2-hop pair-count and reject
  (redraw) any draw that shifts the global DEEP-pair count by > 5% — so the null preserves the
  **hop-distance budget**, not just local degree. Reported with the ensemble.

**SCORING (the key fix):** the null's DEEP skill is scored on the **residualized** metric
`ρ_res` (§1.1) — `m0(r)` subtracted from both the null-draw prediction and the target — so the null
**retains the stimulus-only grand mean and does NOT collapse**. The twin can beat this null ONLY via
identity-specific interior routing skill *above* the marginal. **Ensemble size raised to ≥200 draws**
(from SNSR-02's ≥60) for a tight `p_approx` on the decisive clause. Full `g`+propagation refit on
TRAIN per draw (as SNSR-02). `degenerate_null_flag` (`std < 1e-9`) retained.

**Leakage-safety of the new pieces:** `m0(r)` is TRAIN-only; the node-local weight permutation and
the hop-budget filter read **only anatomy**; the null refits on TRAIN ids; held responses enter only
on the FINAL-SCORING channel (`measured.raw`), exactly as SNSR-02. ⇒ corrupting every held response
leaves the strata labels, `m0(r)`, the null mean/std/`nulls_ge_twin`, and the conformal widths all
**bit-identical** (fixtures, §3).

---

## 3. Leakage-safe build spec (reuse the SNSR-02 harness; the director freezes AFTER review)

**New module `snsr03_deepnull.py`** — `import snsr02_hopstrat as H2` (which itself imports the frozen
`snsr01_twin as T`). **Reused verbatim, no edits to `snsr01_twin.py` or `snsr02_hopstrat.py`:** the
frozen twin (M2), `M1FirstHopOnly`, `M3Explicit2Hop`, `hop_distances`/`stratum_of`/`_in_stratum`,
`T.stimulus_only_predictor` (= `m0`), `T._eligible_resps`/`T.amp_spearman`, the committed
EXP-CELEGANS01 29-held/145-train split, both leakage guards
(`assert_frozen_independent_of_held` multi-mode + `assert_no_held_in_audit`),
`freeze_bytes`/`load_bytes`, `conformal_widths_train_only`/`conformal_held_uncertainty`/
`_uncertainty_gate`, `_deep_cluster_bootstrap`, `T._paired_boot`. **New (only these):**

1. `residualize(pred_abs, m0, s, r) → pred_abs(s,r) − m0(r)` and a residualized scorer
   `_score_models_stratified_resid(...)` (wraps `H2._score_models_stratified`, subtracting `m0(r)`
   from both prediction and target before `amp_spearman`).
2. `deep_scramble_strength_preserving(chem, gap, frozen_idx, rng)` — extends `H2.deep_scramble` with
   node-local weight permutation + the hop-budget rejection filter.
3. `_deep_scramble_null_ensemble_resid(...)` — ≥200 draws, scores on `ρ_res`, returns the same
   ensemble dict shape (null mean/std/max, `nulls_ge_twin`, `p_approx`, `degenerate_null_flag`).
4. `_apply_go_rule_v3(...)` — the §1.3 DETECT-or-EQUIVALENCE (TOST) rule, co-primary d=2/d≥3,
   sign-aware, cluster-primary.
5. `run_eval_v3(...)` — wires it end-to-end; **reuses SNSR-02's scope gate verbatim**: refuses
   `source != "synthetic"` unless `allow_real_eval=True` AND a director token
   (`EXP-SNSR-03-REAL-RUN-APPROVED-AFTER-FREEZE-AND-INDEPENDENT-ADVERSARIAL-REVIEW`) are both set —
   neither is set in the build; the real ≥2-hop held-out accuracy is **never computed here**.

**`tests/test_snsr03_leakage.py` — the pytest leakage fixtures that MUST pass (synthetic only):**
- **trap → `LeakageError`:** a `DirectFunatlasTwin`-style support/response-leak trap routed through
  `run_eval_v3` raises (reuses `T.assert_frozen_independent_of_held`).
- **corrupt-held → bit-identical:** corrupt every held response (×1e6 / sign / zero / perm / noise ×
  seeds); assert **bit-identical** (i) hop strata labels, (ii) `m0(r)` TRAIN grand means, (iii) the
  residual-scored null mean/std/`nulls_ge_twin`, (iv) conformal widths `q_{H,δ}`. (Held only ever
  enters `ρ_res` via `measured.raw` on the final-scoring channel.)
- **`run_eval_v3` refuses real:** `source="real"` without the token+flag → `RuntimeError`; with the
  token but `allow_real_eval=False` → still refuses. (Mirrors SNSR-02's `test_run_eval_v2_refuses_real`.)
- **null freezes fan-out:** every scored-stim chem out-row + gap row/col **bit-identical** after
  `deep_scramble_strength_preserving`; interior edges changed; **per-node interior weighted degree
  preserved** (new assertion); chem/gap edge counts preserved; hop-budget within 5%.
- **residualization removes the marginal:** on a first-hop-only synthetic generator, raw DEEP twin
  skill is positive (carries `m0`) but **residual** DEEP twin skill ≈ 0 and does **not** beat the
  residual-scored null → `BOUNDED-NEGATIVE-DECISIVE` or `INCONCLUSIVE`, never GO (teeth: the fix
  actually isolates the marginal).
- **DETECTION fixture drives GO=True:** a genuine multi-hop generator whose residual DEEP effect ≥
  MDE, d=2 and d≥3 both ≥0, beats the residual-scored null 0/≥200 → `PRIMARY_GO=True` end-to-end
  (guards against a GO-unreachable bug biasing every real result to negative — SNSR-02 MINOR-4).
- **EQUIVALENCE fixture:** a near-zero-deep generator whose 90% cluster CI upper bound < δ_equiv →
  `BOUNDED-NEGATIVE-DECISIVE=True`.
- **M2 = frozen SNSR-01 twin:** reused `test_m2_reuses_the_frozen_snsr01_twin_unchanged` (α/coef/sr/
  operator bit-identical). `snsr01_twin.py` + `snsr02_hopstrat.py` git-clean at their frozen commits.
- **audit clean:** full `run_eval_v3` synthetic run ⇒ `audit ∩ held = ∅`, `audit ⊆ train`.

All SNSR-02 (18) + SNSR-01 (16) fixtures must continue to pass unchanged (the frozen modules are
untouched). Data never committed; result JSON stays gitignored under `experiments/EXP-SNSR/cache/`.

---

## 4. Power / feasibility on DANDI 001075 (0 bytes new download) — the MDE verdict

Reuses the on-disk `EXP-CELEGANS01/cache/trials.npz` (98,340 trials, 222 identities, 104 animals),
the Cook loader, the committed split. **0 bytes fetched.** CPU; minutes (≥200 null draws × full
TRAIN refit dominates; SNSR-02's ≥60-draw run was minutes).

- **≥2-hop is ABUNDANT (not the binding constraint).** From SNSR-02 §7 (anatomy + counts only, no
  fit): **3,534 held ≥2-hop instances (91.1%)**; **all 29/29 held identities have ≥45 deep
  responses** → `ρ_res` is computable for every held identity; d=2 (1,800) and d≥3 (1,734) are each
  well-powered as co-primary strata. TRAIN: 15,227 deep instances, 145/145 ids ≥5 → the residual
  null refit and LOO are well-powered.
- **Animal-clustering design effect.** The decisive CI is the **cluster-over-104-animals**
  bootstrap (the artifact-controlling inference). In SNSR-02 the cluster CI was **tighter** than the
  per-identity CI (raw paired half-width ≈ 0.012 vs ≈ 0.018) — the design effect from 104 animals is
  favorable, not punitive. SNSR-03 keys the equivalence decision on it (corroborated by the
  per-identity CI), as pre-registered.
- **MDE verdict — decisive at the ~0.02 scale, HONEST about the limit.** With n=29 held identities /
  104 animals and the SNSR-02 per-identity spread, SNSR-03 can **decisively DETECT** a residual deep
  effect **≥ ~0.018–0.02**, OR **equivalence-BOUND** it **below ~0.02–0.025**. It is **NOT** powered
  to bound below ~0.01. Concretely: SNSR-02's raw cluster upper bound was **+0.0234**; residualizing
  removes the grand-mean component but does not shrink n, so a δ_equiv of **0.02 makes the
  equivalence branch BORDERLINE** — if the residual upper bound lands in [0.02, 0.025] the
  pre-registered outcome is **INCONCLUSIVE**, reported straight (the open-data ceiling binds, → B1).
  **So: SNSR-03 is decisive two-sided for a *consequential* (≥ first-hop-scale, ≥0.018) effect — it
  will either detect one or bound it below the MDE scale — but it CANNOT resolve a sub-MDE (<0.01)
  sliver, and the design says so rather than over-promising a closure it cannot deliver.**

---

## 5. Honest prior (stated UP FRONT) — a clean negative is the goal-either-way outcome

**Given SNSR-02 (Δ_DEEP[stim] +0.0095, CI includes 0; flips −0.0083 at d≥3; explicit-2-hop β = 0;
twin deep skill ≈ the stim-only grand mean), the most likely SNSR-03 outcome is
BOUNDED-NEGATIVE-DECISIVE** — the residualized deep effect's cluster CI upper bound falls below the
MDE-scale margin, establishing **no consequential identity-specific polysynaptic advantage over the
stimulus-only marginal on open data**. **This is the VALUABLE result, not a disappointment:**

- It is the **owner's "stronger controls, beyond first-hop" milestone, answered definitively** under
  the strongest null OBRI can build on 001075 — closing the beyond-first-hop question on open data.
- It **strengthens the data-limited working hypothesis** (the binding constraint is better-controlled
  *measured* data — co-registered synaptic + extrasynaptic weights — **not** a richer model class on
  existing data), converging with the three CAUSAL-TWIN negatives, Randi 2023 ("anatomy predicts
  function poorly"), and the D4/D5 measurement-not-model conclusion.
- It **directly motivates the ranked-#1 owner-gated experiment** (B1_ACQUISITION_PLAN's causal-2-hop
  dissection — the smallest dataset that separates SNSR-twin vs Creamer-LDS vs anatomy-null on the
  exact ≥2-hop stratum where they tie today).

The harness is built to make a **false deep positive HARDER** (residualization + the non-collapsing
stronger null + the consequential-size clause), not to manufacture one. **The design is NOT steered
toward a positive**; GO and BOUNDED-NEGATIVE-DECISIVE are symmetric, pre-registered branches, and a
clean negative under the strongest null is the goal-either-way deliverable. If a real identity-
specific polysynaptic signal of consequential size exists, SNSR-03 will detect it; if not, it bounds
it — both are closures.

---

## 6. Prior-art note — genuine novelty confirmed (vs Creamer LDS / Bridging-the-gap / Randi 2023, AND vs SNSR-02)

Per `SNSR_PRIOR_ART.md` (verified primary sources, 2026-11-22) and `CREAMER_LDS_REPRO.md`:

- **Creamer–Leifer–Pillow, "Bridging the gap…" (bioRxiv PREPRINT, DOI 10.1101/2024.09.22.614271,
  PMC12485687):** connectome-constrained latent LDS on the same DANDI-001075 data. Establishes (i)
  the specific connectome structure helps (0.92 relative / reproduced 0.81; shuffled poor;
  fully-connected no better) and (ii) in-model multi-hop contribution (direct-STA vs full-STA
  **decomposition**). But it **holds out whole ANIMALS, not stimulated identities**; does **not**
  stratify held-out accuracy by hop distance; uses **no stimulus-only and no first-hop-only
  baseline**; its multi-hop evidence is an **in-model decomposition, not a held-out generalization
  test**; and its null is an **identity-shuffle / fully-connected** comparison — **not** a
  fan-out-preserving, strength-preserving, residual-scored deep-scramble. (A held-out-identity LDS
  re-fit is out of scope: 145-identity LOO EM is infeasible and `trials.npz` cannot feed an LDS —
  `CREAMER_LDS_REPRO.md`. SNSR-03 makes **no** claim of superiority in Creamer's regime.)
- **Randi et al. 2023 (Nature, peer-reviewed, DOI 10.1038/s41586-023-06683-4):** the measured atlas
  SNSR uses; finds **anatomy predicts function poorly** + extrasynaptic signaling — prior support for
  the honest beyond-first-hop negative. Not a held-out multi-hop prediction test.
- **Sale & Richardson 2026 / connectome-propagation nulls (`SALE_RICHARDSON.md`):** occupy the f≈1
  camp; near-tautological to the structural null (corr 0.991); presence-validated, not held-out
  amplitude. Not this test.
- **No peer-reviewed work performs SNSR-02's held-out-IDENTITY + hop-stratified test** — and **no
  work, published OR internal to OBRI, performs SNSR-03's exact test:** stimulus-only-**residualized**
  isolated ≥2-hop held-out-**identity** scoring, against a **strength-preserving, residual-scored,
  fan-out-frozen deep-scramble null that does not collapse**, under a **pre-registered
  detect-or-equivalence (TOST) decisive rule** with sign-aware d=2/d≥3 co-primary strata.

**Genuine-novelty statement (one sentence):** *SNSR-03 is the first test — in the literature or in
OBRI — to ask whether a connectome-constrained twin predicts identity-specific polysynaptic C.
elegans responses ABOVE the stimulus-only per-response marginal, under a strength-preserving
deep-scramble null that retains that marginal (so beating it isolates specific interior routing), with
a pre-registered two-sided detect-or-equivalence rule that DEFINITIVELY closes the beyond-first-hop
question on open data rather than leaving it, as SNSR-02 did, inconclusive.*

---

*Design + leakage-safe build spec only. No real held-out eval was run; no held-identity deep accuracy
was computed or viewed; no frozen code; no git commit (the director commits the md). Next: INDEPENDENT
ADVERSARIAL REVIEW → (if approved) freeze → gated real run. CPU; 0 bytes new download.*

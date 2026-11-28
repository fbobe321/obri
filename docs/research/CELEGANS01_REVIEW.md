# CELEGANS01 — Independent Review

**Experiment reviewed:** EXP-CELEGANS01 — C. elegans held-out-INTERVENTION causal twin (DANDI 001075, Randi/Leifer 2023)
**Reviewer role:** OBRI Independent Reviewer (CAUSAL-TWIN §Scientific-Gates + PRD v2.3 §9). Did NOT implement; adversarial scrutiny; did not edit the experiment.
**Date:** 2026-11-18 · **Env:** `.`, `.venv/bin/python`
**Inputs read:** `docs/PRD_CAUSAL_TWIN.md`, `docs/research/CELEGANS00_QUAL.md`, `experiments/EXP-CELEGANS01/{exp_celegans01.py, celegans_extract.py, celegans_connectome.py, result_celegans01.json}`, `tests/test_celegans01.py`, `docs/research/CELEGANS01_RESULTS.md`, `data-manifests/dandi001075_celegans.yaml`.

## Bottom line

**The honest NEGATIVE STANDS, and the "connectome adds a little" sub-claim STANDS — and is in fact better-supported than the committed writeup shows.** The connectome-constrained linear-propagation twin does not beat the trivial stimulus-only baseline on amplitude-rank, and that result is robust to the two fairness concerns a reviewer would raise against a negative (grid truncation and a mixed selection objective). The twin does carry a small, robust amount of connectome-specific amplitude-rank information: it beats not just one degree-preserving shuffle but an entire 60-shuffle null ensemble.

**One required re-scoping (MINOR), no BLOCKER, no MAJOR.** The negative must be scoped as *"this linear connectome-propagation model fails to beat stimulus-only,"* **not** *"the connectome has no predictive value."* The RESULTS doc already largely says this; the scope correction is about keeping that framing crisp.

| Check | Severity | One-line |
|---|---|---|
| 1 Intervention leakage (#1 risk) | **OK** | No leakage path; split disjointness + frozen no-refit reload verified independently. |
| 2 Real negative vs weak-model | **OK (scope note)** | Negative is robust; a wide-grid amp-only retune reaches only 0.083 vs stim-only 0.129. |
| 3 Stimulus-only baseline fair | **OK** | Legitimate per-response-neuron training mean; no held-out info. |
| 4 Degree-null fair | **MINOR** | Shuffle correct; committed single-draw understates robustness — 60-shuffle ensemble confirms the win. |
| 5 Atlas reproduction (Gate 4) | **OK** | 0.039 anatomy↔function; connected pairs respond more; matches Randi 2023. |
| 6 Metric / stats | **MINOR** | Correct; sign-acc rightly non-discriminative; flag n=29 power + mixed objective. |
| 7 Evidence-ceiling honesty | **MINOR** | Honest, no overclaim; de-emphasize the near-vacuous "beats library." |

---

## Check 1 — Intervention leakage (highest risk): OK

The held-out unit is a **whole stimulated-neuron IDENTITY**. I traced every path by which a withheld identity's *response* data could touch the fit or model selection, and found none:

- **Training pairs** (`exp_celegans01.py:240-241`) are built only from `train_ids = set(eligible) − held`; held identities are excluded by construction.
- **Twin fit** (`ConnectomeTwin.fit`, grid over α∈{0.3..0.95}, w_gj∈{0..2}) receives only `train_pairs`. The sign threshold is fit inside the grid on training pairs (`fit_sign_threshold`).
- **Normalization**: the propagation operator divides the signed weight matrix by its spectral radius (`celegans_connectome.py:55`). This is a property of the *fixed Cook connectome*, not of any held response — no leakage.
- **Baselines**: stimulus-only, cell-class, empirical-library, and fitted-statistical are all computed from `train_pairs` only (`:256-307`); each baseline's sign threshold is fit on training scores only (`:341-345`). The empirical-library explicitly excludes self-match (`lib_match`, `st == s` skip).
- **Freeze/reload**: the twin is pickled and reloaded via `ConnectomeTwin.load` with **no refit** before predicting held identities (`:246-247`).

**Design clarification (not leakage):** the connectome *does* encode the held neuron's anatomical wiring. This is correct — the experimenter knows which neuron is being stimulated; what is withheld is the biological *response*. The held response vector enters only final scoring (`score_identity`).

**Independently verified by me:**
- Rebuilt the exact seeded split from the local cache: `eligible=174, eligible≥2-animals=144, train=145, held=29`; **held ∩ train = ∅**; held set byte-identical to `result_celegans01.json`.
- `pytest tests/test_celegans01.py -q` → **11 passed**, including `test_leakage_held_identities_absent_from_training_pairs` (the strong computational check), which ran because the gitignored local cache is present.
- Reloaded the committed frozen pickle and reproduced the held amplitude Spearman = **0.0737** (matches JSON).

*Caveat on the test suite:* the strong leakage test **skips** when `cache/trials.npz` is absent (bounded CI). On a clean checkout the computational disjointness check does not run; only the structural flags are asserted. This is acceptable but the director should note that CI alone does not exercise the strongest guard.

## Check 2 — Real negative, or weak-model artifact? OK, with correct scope

This is the key interpretive call. The committed model selection landed on **α=0.95, w_gj=2.0 — both at the maximum of their grids** (`frozen_model` in JSON). Grid-boundary selection is a red flag: the optimum may be truncated, and the selection objective is `0.5·sign_acc + 0.5·amp_rho`, half of which (sign_acc) is non-discriminative. Either could unfairly handicap the twin and turn a model limitation into a false "connectome has no value" conclusion.

I tested this directly. I re-selected the twin on a **wider grid** (α ∈ {0.1…0.99}, w_gj ∈ {0…8}) using an **amplitude-rank-only** training objective:

| model | held amplitude Spearman |
|---|---|
| committed frozen twin (α=0.95, w_gj=2.0, mixed objective) | 0.0737 |
| reviewer wide-grid, amp-only (α=0.99, w_gj=8.0) | **0.0827** |
| stimulus-only (trivial baseline) | **0.1291** |

Fixing *both* concerns moves the twin from 0.074 to 0.083 — a tiny gain that **does not close the gap** to stimulus-only (0.129). The wide-grid optimum *still* pushes to the boundary (α=0.99, w_gj=8), i.e. the linear operator keeps wanting more-diffuse propagation and heavier gap weighting, but held performance plateaus around 0.08.

**Scope verdict:** the negative is **real and robust to model-tuning fairness**, but it is a statement about **this model class**: *the linear connectome-propagation model `(I−αA)⁻¹−I` fails to beat stimulus-only.* It is **not** evidence that the connectome has no predictive value — because the same model beats the degree-null ensemble decisively (Check 4). The connectome carries a little causal amplitude-rank information; a *linear propagation* instantiation is too weak to convert that into beating the stim-independent mean. A richer instantiation (nonlinear dynamics, extrasynaptic/neuropeptide channels — the registered follow-up) is the open question, not "the connectome is useless." The RESULTS doc's framing is consistent with this; keep it crisp.

## Check 3 — Stimulus-only baseline fair? OK

`stimulus_only[r]` is the mean DF/F of response neuron *r* over **training** pairs, independent of stim identity (`:256-262`). For a held identity it predicts the same vector for every stim, so the within-identity Spearman measures only "are intrinsically-responsive neurons more responsive." The held (s,r) response is never in that mean. This is a legitimate, *non-leaking* trivial baseline — exactly the right bar. The twin-loses-to-stimulus-only conclusion is sound: response *magnitude* is dominated by which neuron is recording, not which is stimulated.

## Check 4 — Degree-null fair? MINOR (claim stands, evidence upgraded)

The degree-preserving double-edge-swap (`degree_preserving_shuffle`) correctly preserves binarized in/out degree (chemical, directed) and degree (gap, symmetric), then permutes weights. The shuffled null is refit on training pairs — correct.

**The weakness:** the committed +0.048 win rests on a **single shuffle realization** (`SEED+1`); the bootstrap CI is over held identities, not over shuffle draws. A single unlucky draw could overstate the win.

**Independently verified by me — 60-shuffle null ensemble** (best amp-grid per shuffle):

| quantity | value |
|---|---|
| null ensemble mean | 0.0264 |
| null p95 | 0.0545 |
| **null max** | **0.0664** |
| committed frozen twin | **0.0737** |
| wide-grid twin | 0.0827 |
| **fraction of nulls ≥ twin** | **0 / 60** |

The twin exceeds the **entire** null ensemble, including its maximum (empirical p ≲ 0.017). So the "connectome adds info over degree" claim is not a single-shuffle fluke — it is **more** robust than the committed test shows. **Correction for director:** replace the single shuffle with a ≥50-shuffle ensemble in the writeup; the conclusion strengthens.

## Check 5 — Atlas reproduction (Gate 4): OK

From the segmentation NWBs: anatomy↔function Spearman **0.0387** (20,542 Cook pairs), P(response | anatomically connected) **0.257** > P(response | unconnected) **0.205**, median |DF/F| 0.043 (sparse, heavy-tailed). This reproduces the central Randi/Leifer 2023 qualitative result — a direct synapse raises response probability, but anatomy explains very little functional variance. `reproduces_randi_weak_anatomy=true` is justified. Numbers match the committed JSON.

## Check 6 — Metric / stats: MINOR

- **Amplitude Spearman** per held identity + **bootstrap over 29 withheld identities** is the correct decisive metric and is computed correctly (`score_identity`, `boot_ci`, `paired_diff`).
- **Sign accuracy is correctly flagged non-discriminative.** I recomputed from `cache/trials.npz`: 26,419 pooled pairs, median |DF/F|=0.0433, **79.4% of pairs below the 0.10 response threshold**. A constant "no-response" predictor scores ~0.79, which is exactly where every model (including the null) lands (0.78–0.80). Sign cannot separate models here.
- **Internal consistency checked:** `falsified = not(beats_lib and beats_stim) = not(True and False) = True` ✓; `connectome_adds = beats_null = True` ✓; Δ(twin−stim)=0.074−0.129=−0.055 matches `twin_vs_stimulus_only_amp` ✓; Δ(twin−lib)=+0.096 ✓.

**Minors:** (a) the selection objective mixes a non-discriminative sign term (clean it up — amp-only; I confirmed it changes nothing material). (b) `randomized_null` n_scored=28 (one NaN rho) vs 29 for others — immaterial asymmetry. (c) **n=29 is small**; `twin_vs_stimulus_only_amp` CI is [−0.116, +0.006] — the twin is *nearly significantly worse* than stimulus-only, not merely tied. State the power limit explicitly.

## Check 7 — Evidence-ceiling honesty: MINOR

No overclaim. The honesty block and caveats are complete: not mind-upload, not memory/identity recovery, not single-synapse-weight recovery, "a fitted model ≠ recovered wiring"; calcium≠spikes; across-animal≠same individual; Cook 2019 = labeled cross-individual substitution; stim may co-activate neighbors; no neuromodulatory state recorded. The negative is reported straight.

**Minor:** the "twin BEATS empirical-library (+0.096)" headline is **near-vacuous** — the empirical-library baseline *failed* (held amp = −0.022, anti-correlated). The verdict correctly does **not** rest on it (falsification is driven by losing to stimulus-only; the positive sub-claim rests on the degree-null). Recommend de-emphasizing "beats library" so a reader does not mistake it for connectome support.

---

## Corrections for the director (none block the verdict)

1. **Re-scope** the negative as "linear connectome-propagation model fails to beat stimulus-only," not "connectome has no value."
2. **Ensemble null**: replace the single degree-shuffle with ≥50 shuffles (claim stands, evidence strengthens — I verified 0/60 nulls beat the twin).
3. **Selection objective**: drop the non-discriminative sign term; select α/w_gj on amplitude-rank alone (verified immaterial to the verdict: 0.074→0.083).
4. **De-emphasize "beats empirical-library"** (that baseline failed outright).
5. **State the n=29 power limit** explicitly and note the twin is near-significantly *worse* than stimulus-only.

## What I verified myself (log)

- `pytest tests/test_celegans01.py -q` → **11 passed** (incl. the strong computational leakage test; local cache present).
- Rebuilt the seeded split independently: eligible=174, train=145, held=29, **held ⊥ train**, held set identical to committed JSON.
- Reloaded the committed frozen pickle (no refit) → held amp Spearman **0.0737** reproduced.
- **Check 2:** wide-grid (α 0.1–0.99, w_gj 0–8), amp-rank-only re-selection → held amp **0.0827** (α=0.99, w_gj=8), still ≪ stimulus-only **0.1291**.
- **Check 4:** 60-shuffle degree-preserving **null ensemble** → max 0.0664 < twin 0.0737; **0/60** nulls beat the twin.
- Recomputed pooled stats from `cache/trials.npz`: 26,419 pairs, 222 stim / 283 response identities, 104 animals, median |DF/F| 0.0433, 79.4% below the 0.10 threshold → sign-accuracy non-discriminative confirmed.
- Confirmed `experiments/EXP-CELEGANS01/cache/` is gitignored and no large data / no git drift to any experiment, test, or results file.

**Verdict: the honest NEGATIVE and the "connectome adds a little" sub-claim STAND. Scope the negative to the linear-propagation model class (MINOR). No BLOCKER, no MAJOR.**

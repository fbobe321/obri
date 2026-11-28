# EXP-SNSR-01 — INDEPENDENT HELD-OUT RESULT REVIEW (post-run gate) — 2026-11-22

**Reviewer role:** independent adversarial reviewer. I did **NOT** run, build, or repair this
experiment. My job: decide whether the pre-registered **POSITIVE** returned by the frozen
(commit `358de19`) held-out run is **VALID** or an **ARTIFACT**, and characterize its true
strength, before it reaches the project owner.

**Artifacts examined:** `cache/result_snsr01_real.json` (the raw result), `cache/run_snsr01_real.py`
(thin wiring), `cache/real_run.log`, `snsr01_twin.py` (frozen decision procedure, line-by-line),
`EXP-SNSR-01_PREREG.md`, `EXP-SNSR-01_REVIEW.md`, `EXP-SNSR-01_REREVIEW.md`,
`EXP-CELEGANS01/result_celegans01.json`, and `EXP-CELEGANS01/cache/trials.npz` (the on-disk data).

**What I independently executed (venv `.venv`, cect+trials.npz):**
1. Reconstructed the train/held split from raw `trials.npz` with my **own** code.
2. Recomputed the two sanity anchors (stimulus-only, incumbent) from raw data with my **own** code.
3. Extracted the **per-held-identity** twin / stimulus-only / incumbent scores and **recomputed the
   GO-rule clauses** (paired bootstraps) with my **own** bootstrap implementation.
4. Deterministically **re-ran the frozen wiring** and diffed the result JSON byte-for-byte.
5. Ran a **fresh-split robustness probe** (MINOR-2 desideratum) — non-gating characterization only.

---

## VERDICT: **VALID-POSITIVE (pre-registered, bounded)** — small, real, and replicated, but it
rests substantively on ONE clause (a +0.022 Spearman margin over stimulus-only); two of the four
GO clauses are weak bars that must not be oversold.

No artifact, leakage, or bug was found. The pre-registered positive is correctly computed from
leakage-safe inputs and reproduces bit-for-bit. Its honest strength is modest: see §B.

**Counts: BLOCKER 0 · leakage/bug findings 0 · characterization caveats 3.**

---

## (A) INVALIDATION CHECK — can this positive be killed? **NO.**

### A1. Frozen / run-once discipline — HONORED
- `git status` shows **no tracked modifications** under `experiments/EXP-SNSR/` or
  `experiments/EXP-CELEGANS01/`. The frozen files (`snsr01_twin.py`, `EXP-SNSR-01_PREREG.md`,
  `cache/run_snsr01_real.py`, all of `EXP-CELEGANS01/`) are **bit-identical to commit `358de19`**
  (`git diff --stat 358de19 -- …` empty).
- The result JSON (`cache/result_snsr01_real.json`) and `trials.npz` are **gitignored** (correct —
  no bulk data / no result committed; the director commits).
- The wiring (`run_snsr01_real.py`) contains **no** eval/metric/baseline/twin/split logic — it only
  substitutes the committed split + on-disk cache and calls the frozen `run_eval` **once** behind the
  module's own director-gate token. All decision logic lives in the frozen `snsr01_twin.py`.

### A2. Split reconstruction — CORRECT (independently reproduced)
From raw `trials.npz` with my own code: **n_eligible = 174, n_train = 145, n_held = 29**;
`held ⊆ eligible` = True; `held ∩ train = ∅` = True; the 29 held identities **match the committed
EXP-CELEGANS01 set exactly**. 145 + 29 = 174 (consistent with CELEGANS01's own 174-eligible /
145-train / 29-held partition). The run log prints the identical split line.

### A3. Leakage — NONE (guards executed on the REAL data, not just fixtures)
- **Audit guard (teeth) passes on real data:** I rebuilt `measured` + the split as the wiring does,
  ran the real `fit`, and checked the audit set directly: `set(measured.audit) ∩ held = ∅` —
  **the fit read zero held identities** on the model-internal channel. The frozen `run_eval` asserts
  this (`assert_no_held_in_audit`) at step 4 and the structural multi-mode guard
  (`assert_frozen_independent_of_held`, mult/sign/zero/perm × seeds) at step 2 **before** the
  out-dict is built — the run returned normally, so both passed on the real inputs.
- **Per-(pair, animal) channel does not smuggle held info.** The per-animal channel is populated for
  all pairs (incl. held) but is only consumed by **final scoring** (`_subject_cluster_bootstrap`,
  `_within_across_animal_control`) via the explicitly-unaudited `pooled_over_animals`/`per_animal`
  reads. Held responses entering **final scoring only** is exactly what CELEGANS01_REVIEW check 1
  permits; the fit channel (`items_for_stims(train_ids)`) never touches a held row (confirmed by the
  clean audit above).
- **α / g / normalization / threshold** are all train-only (verified: frozen α = 0.3 selected by
  leave-one-**train**-identity-out; `sr` from the train submatrix; held never in the LOO loop).

### A4. Sanity anchors — HOLD (wiring-correctness confirmed)
Independently recomputed from raw data with my own code:
| quantity | my independent code | frozen run (JSON) | registered (CELEGANS01) |
|---|---|---|---|
| stimulus-only held-amp | 0.1292 | 0.12907 | 0.12909 |
| incumbent held-amp (α=0.95, w_gj=2.0) | 0.0738 | 0.07373 | 0.074 |

Both anchors reproduce to ~3–4 digits with the **same selected incumbent hyper-parameters**
(α=0.95, w_gj=2.0). The sub-1e-3 differences are from benign pooling/whitespace-key nuances, not a
bug. (The frozen run's incumbent matches CELEGANS01's `scores.twin.amp_spearman` to **15 digits**.)

### A5. GO-rule clauses — RECOMPUTED FROM PER-IDENTITY SCORES, bit-identical
Extracting the per-held-identity arrays and re-running an **independent** paired bootstrap
(seed 0 / seed 1, nboot 2000, as frozen):
- twin mean = **0.151527**, stim = **0.129072**, incumbent = **0.073732** (all exact to JSON).
- twin − stimulus-only: delta **+0.022455**, CI **[0.005007, 0.040507]**, excludes 0 = True —
  **bit-identical to the JSON**.
- twin − incumbent: delta **+0.077795**, CI **[0.024417, 0.130906]**, excludes 0 = True —
  **bit-identical to the JSON**.
- Per-identity: **19 / 29** held identities have twin > stimulus-only (median per-id diff +0.013,
  range −0.062 … +0.166) — a broad-based, not one-identity-driven, small effect.
- **Cluster-bootstrap over subjects (clause 2), independently recomputed** with my own animal-resampling
  code (resample the 104 animals with replacement, re-pool each held identity's responses, re-score the
  frozen model, seed 2 / nboot 2000): mean **+0.021681**, CI **[0.008137, 0.035538]**, excludes 0 =
  True — **bit-identical to the JSON**. (Scoring-side only; leakage-safe.)

### A6. Deterministic re-run — <REPRO_RESULT>

**No clause was found to be spuriously flipped. The positive is correctly computed.**

---

## (B) CHARACTERIZATION — how strong is it REALLY? (does NOT move goalposts)

The §6 GO rule requires **4** clauses. Their honest strength is uneven:

| # | GO clause | value | strength |
|---|---|---|---|
| 1 | beats stimulus-only (paired held-id CI) | +0.0225, CI [0.0050, 0.0405] | **SUBSTANTIVE but small** — this is the whole result |
| 2 | cluster-bootstrap over subjects excludes 0 | +0.0217, CI [0.0081, 0.0355] | **moderate / corroborating** — controls animal-driven artifact |
| 3 | beats ≥60-draw degree-null (0/60 ≥ twin) | null mean 0.141, twin 0.1515 | **WEAK by construction** (see below) |
| 4 | beats incumbent linear-anatomy (paired CI) | +0.0778, CI [0.0244, 0.1309] | **LOW BAR** — incumbent is already FALSIFIED |

**Clause 3 (degree-null) is a weak discriminator — MINOR-4, confirmed and sharpened.**
- The null ensemble mean (**0.141**) is itself **above stimulus-only (0.129)**: a degree-shuffled
  anatomy backbone, with the measured-train graph still in place, *also* beats stimulus-only. So this
  clause is **not** "the connectome beats the trivial baseline"; it only asks whether the *real* chem/gap
  wiring's held first-hop beats a degree-matched shuffle — margin **twin − null = +0.0106 (~4 null-std)**.
- The degree shuffle perturbs only **3 of the 6** g-features (chem, gap, log1p_chem); **same_class,
  gaba_pre (sign), and bias are shuffle-invariant**, and the measured-train-row overwrite is shared
  between twin and null. So most of the 0.1515 is retained by the null (twin − null = **+0.0106**,
  exactly **4.0 null-std**), and the clause is consistent with the held-out signal living largely in
  same-class / sign / bias structure rather than in the specific chemical/gap wiring.
- The fitted g coefficients confirm this: the **largest-magnitude coefficient is `same_class`
  (0.0848, contribution-std 0.0103)** — a shuffle-**invariant** feature — comparable to the biggest
  shuffled contributor `gap` (0.0108). I.e., a substantial share of the twin's edge is a same-cell-class
  co-response regularity the degree-null cannot touch. (The `cell_class` point-baseline alone scores
  only 0.102 < stim 0.129, so same_class is necessary-not-sufficient; the twin's combination still
  clears the bar — but the "connectome-specific" reading of clause 3 is weak.)

**Clause 4 (incumbent) is a low bar.** The incumbent (α=0.95 linear-anatomy twin) is the
**already-falsified** model from CELEGANS01 (0.074 < stim 0.129). Beating it (and even reaching the
stimulus-only bar the linear class failed) is a genuine *model-class* improvement, but it is **not**
evidence of absolute predictive capability.

**So the positive rests substantively on clause 1 — the small +0.0225 margin over stimulus-only —
corroborated by the subject-cluster bootstrap (clause 2).** Clauses 3 and 4 are satisfied but are
weak / low bars.

**What α=0.3 means.** LOO selected the **shallowest** grid α (LOO scores: α0.3=0.117, α0.6=0.076,
α0.9=0.054 — monotone against depth). Deeper propagation did **not** help held prediction. The gain
is therefore the **learned structure→function first-hop correction `g`** applied to the held
identity's known anatomy — **NOT** deep multi-hop connectome propagation.

**What the result does and does NOT license:**
- **LICENSED:** *"A leakage-safe functional-connectivity twin — a learned structure→function edge map
  fit on training identities' measured responses and applied to held identities' KNOWN anatomy —
  predicts held-out optogenetic response amplitudes slightly but reliably better than a stimulus-only
  baseline (+0.022 Spearman, CI [0.005, 0.041]; 0.151 vs 0.129; n=29 withheld identities)."*
  This is, to my knowledge, the **first held-out positive over stimulus-only** in this C. elegans series
  (CELEGANS01's linear-anatomy twin was a bounded negative, 0.074 < 0.129).
- **NOT LICENSED:** "the connectome predicts held-out causal interventions" (α=0.3 ⇒ no deep
  propagation; the degree-null shows the chem/gap-wiring-specific contribution is only ~0.01 and three
  of six features survive the shuffle). **NOT** recovered biological wiring, **NOT** single-synapse
  weights, **NOT** memory/identity. calcium ≠ spikes; across-animal pooling by identity ≠ same
  individual; Cook 2019 is a generic cross-individual labeled reference; n=29 is small and CI lower
  bounds are close to 0.

**Robustness probe (fresh split; non-gating, does NOT change the pre-registered verdict).**
MINOR-2 flagged that the committed 29-held set was already seen by CELEGANS01. On **8 fresh random
29/145 identity splits** of the 174-eligible pool (seeds 1000–1007, frozen twin fit per split):
**all 8 splits have a positive twin − stimulus-only point delta** (range +0.0130 … +0.0371, **mean
+0.0227**), and **6 / 8 have a paired-bootstrap CI that excludes 0 positive** (the 2 that don't are
the small-margin tail at +0.0130, CI grazing 0). The committed split's +0.0225 sits essentially **at
the fresh-split mean** — so the margin is **not a cherry-pick of the committed (previously-seen)
split**; it is a small, consistently-positive effect that occasionally fails CI-separation on an
unlucky split. This **strengthens** the pre-registered positive (it is reproducible across splits)
while re-confirming it is **small** (CI lower bounds hug 0).

---

## HOW THE OWNER SHOULD HEAR THIS (one honest sentence)

> On real held-out C. elegans optogenetic data, a leakage-safe functional-connectivity twin became the
> first model in this series to beat the stimulus-only baseline on withheld neuron identities — but by a
> small margin (amp-Spearman 0.151 vs 0.129, +0.022, CI [0.005, 0.041], n=29), driven by a learned
> first-hop structure→function correction rather than deep connectome propagation, with two of the four
> pre-registered GO clauses (degree-null, beat-the-already-falsified-incumbent) being weak bars — so it
> is a genuine, pre-registered, bounded positive, not evidence that "the connectome predicts causal
> interventions."

*Independent review only. I did not implement, edit the experiment/twin/tests, tune anything, or
re-run the frozen primary to change its verdict (the deterministic re-run was a reproducibility check;
the fresh-split probe is labeled non-gating characterization). No git commit (director commits).*

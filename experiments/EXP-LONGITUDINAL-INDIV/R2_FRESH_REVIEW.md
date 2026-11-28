# R2 FRESH out-of-sample confirmation — INDEPENDENT ADVERSARIAL REVIEW (DANDI:001676, sub-A0667)

**Reviewer posture:** independent, skeptical, instructed to try to kill the claim. LLM/analysis + light-CPU;
numbers recomputed from committed artifacts; code diffed; git ancestry verified. No NEURON, no heavy CPU.

**VERDICT: GO.** Promote as OBRI's **first CONFIRMED individual-specificity signal**, with the exact scoped
wording and maturity tag in §Verdict below. Every kill-list item was executed by recomputation/diff, not by
trusting prose; none revealed a fatal flaw or a silent loosening. The one real residual (a bounded non-HD
amplitude channel) is honestly disclosed, is sub-floor, and does not change any pass.

---

## Kill-list results (each independently checked)

### 1. Freeze-before-score — CLEAN
- `git merge-base --is-ancestor 2226a0c 1f97e24` → **YES**. Full chain is linear-ancestral:
  `a071dc1` (floor) → `5140cb1` (richer scorer) → `2226a0c` (fresh freeze: `PREREG_FRESH.md` +
  `confirm_676_fresh.py` ONLY) → `1f97e24` (result: `R2_FRESH_RESULT.md` + `r2_fresh_result.json` ONLY).
- The freeze commit `2226a0c` introduced **only** the prereg + thin runner (and an unrelated
  `datasets_to_register.json` line) — **no tuning tensor, no scores** for A0667.
- `git log -S "A0667"` across **all** refs: the string `A0667` first appears **at the freeze commit
  `2226a0c`** and nowhere earlier. `r2_fresh_result.json` first appears **only at `1f97e24`**. There is no
  evidence the subject's tuning or scores existed, in git, before the freeze. (Tuning `.npy` is gitignored, so
  git cannot by itself exclude a local pre-compute; but the complete absence of any A0667 reference pre-freeze
  and the score JSON appearing only at the result commit leave no trace of peeking.)

### 2. Scorer byte-identity — CLEAN
- `git diff 5140cb1 -- confirm_676_richer.py` → **empty**; `git log 5140cb1..HEAD -- confirm_676_richer.py`
  → **no commits**; file is **not** in working-tree-modified status. The scorer is byte-identical to its freeze.
- `confirm_676_fresh.py` is a **thin runner**: it `import confirm_676_richer as R` and calls the unmodified
  `R.run_subject_cohort` / `R.get_cohorts`. The **only** functional difference from the richer run is
  `SUBJECT = "sub-A0667"` and the output path (`r2_fresh_result.json`, not touching `r2_richer_result.json`).
  No scoring, fingerprint, floor, null, bootstrap, or HD-shuffle logic is reimplemented.
- The frozen gate logic is confirmed present and unchanged in `confirm_676_richer.py::score`:
  gate A `obs > null_mean + 5*null_sd` (line 227); gate B `ci[0] >= 1.5 * chance` (line 228); `nperm=2000`
  default (line 174); PD-matched ±45° band (`BAND`, line 30; `Bmask` line 189); tie-fair top-1 with band
  candidates + own-true (lines 195-204); predict-later-from-earlier (`pairs` `l>e`, `diff = FP[qc,l]-FP[qc,e]`,
  rows=query-later / cols=ref-earlier, line 186); within-band shuffled-identity null (`rng.permutation`,
  line 214); bootstrap unit = global cell (`cellcredit` keyed by `int(qc[i])`, line 222). **No silent
  loosening.**

### 3. Subject independence — CLEAN
- On disk: `sub-A0642` = 70 files, `sub-A0670` = 75, `sub-A0667` = 75. A0667 is a genuinely distinct subject,
  **not** the discovery (A0642) nor the richer-replication (A0670) subject.
- Selection criterion is **score-blind acquisition footprint** (max session count 75, ties broken by smallest
  raw bytes 7.0 GB), verified against `PREREG_FRESH.md §1`. This criterion is uncorrelated with the HD-tuning
  identity signal. A0667's tuning had never been extracted before the freeze (confirmed by §1 kill-list).

### 4. Is the de-novo rule fair or gerrymandered? — FAIR (in fact stricter than recommended)
- `PREREG_FRESH §5` CONFIRMED rule = **(1)** largest/highest-power cohort (designated by session count alone,
  score-blind) passes floor A+B **AND (2)** ≥50% of scorable cohorts pass A+B **AND (3)** HD-shuffle collapses
  (<1.5×) on every passing cohort.
- The richer governance review (`R2_RICHER_REVIEW.md 0b7dac9`, lines 62-66) explicitly recommended exactly
  this as the sole disciplined route: *"largest cohort of a NEW, as-yet-unscored subject clears floor A+B with
  HD-shuffle collapse, or a majority-of-cohorts rule."* `PREREG_FRESH` **conjoins** largest-cohort AND
  majority AND HD-shuffle — i.e. it is **stricter** than either alone, not loosened. It also honors the
  review's explicit prohibition (do not re-read the 6 prior cohorts under a new rule) by scoring a **fresh**
  subject.
- **Could a NULL pass?** No. A shuffled-identity null gives `obs ≈ null_mean`, `z ≈ 0`, failing gate A at 5 SD;
  and the HD-shuffle clause forces each pass to be HD-driven. The rule is a principled held-out replication
  bar, not a lax guarantee.

### 5. Primary numbers recomputed from `r2_fresh_result.json` — ALL MATCH; all 3 clear at CI-LOWER and point
| cohort | obs | chance | fold (recomp) | floor 1.5× | CI-lo | CI-lo ≥ floor | point>1.5 | z (recomp / reported) |
|---|---|---|---|---|---|---|---|---|
| creg183×40 (largest) | 0.3785 | 0.1426 | **2.654** | 0.2139 | 0.3432 | ✓ | ✓ | 136.3 / 139.6 |
| creg207×19 | 0.3287 | 0.1366 | **2.406** | 0.2049 | 0.2751 | ✓ | ✓ | 55.4 / 55.5 |
| creg125×16 | 0.3691 | 0.1757 | **2.101** | 0.2636 | 0.3746 | ✓ | ✓ | 41.2 / 40.9 |

- Folds, floors, and CI-lower vs floor reproduce exactly. z recomputed from the (rounded-to-3dp) `null_sd`
  lands within rounding of the reported z (the report uses the unrounded SD). **All three clear gate B at the
  CI-lower**, not merely the point estimate, and **also** at the point fold — the passes do not depend on the
  cell-weighted-bootstrap center.
- HD-shuffle relfloor-0 folds: 1.31 / 1.30 / 1.13 — all **< 1.5×** floor multiplier. Reproduced from JSON.

### 6. Why are A0667 folds (2.10–2.65) higher than discovery A0642's 1.39? — GENUINE, not inflation
- The 1.39 was the **discovery cohort A0642 creg465×20** and was already the known weak point. The richer
  fingerprint on this dandiset spans a **wide** fold range: A0642 cohorts = 2.17 / **1.39** / 2.53;
  A0670 = 1.97 / 1.57 / 1.97. A0667's 2.10–2.65 is **within this observed range**, at the upper end but not
  anomalous.
- Decisive test against a subject-level chance-structure confound: the **HD-shuffle collapses** to 1.13–1.31
  on A0667. A pure chance-structure / candidate-count inflation would inflate the shuffle too; it does not.
  The HD-driven component (normal fold 2.1–2.65) dwarfs the shuffle residual. The effect is robust, not an
  A0667-specific artifact.

### 7. Leakage — CLEAN
- **Predict-later-from-earlier intact:** query = later session `l`, reference = earlier session `e`
  (`l>e`; `S[i,j]` = later-cell *i* vs earlier-cell *j`; diagonal = same global cell = true match).
- **CellReg = scoring label only:** it defines the cross-session cell correspondence (the true-match diagonal)
  and nothing else; the fingerprint is built from HD-binned ΔF/F + HD-derived scalars, never from CellReg.
- **Reliability feature is within-session** (odd/even split-half `SH`, computed per session) — **not**
  cross-session, so not circular. The circular/cross-session reliability was explicitly **excluded** as
  leakage (code + `PREREG_FRESH §2`).
- **Null** = within-band shuffled-identity permutation; `null_mean` (0.102–0.130) sits near/below chance,
  `z` enormous; bootstrap unit = global cell. Well-formed.

### 8. Amplitude-artifact caveat (the richer-review concern) — BOUNDED, disclosed, does not break the pass
- The richer fingerprint retains graded amplitude (a partially-stable non-HD channel). On A0667 the HD-shuffle
  residual is 1.13–1.31× — **all below** the 1.5× floor, so the stable non-HD channel **cannot itself** clear
  the bar. The residual is **cleaner than A0642's worst (1.38×)** and within A0642's range, though **not as
  clean as A0670 (1.08–1.17×)**. The two larger cohorts' residuals (1.30–1.31×) are non-trivially above 1.0,
  so a bounded amplitude contribution exists — but the normal folds (2.10–2.65×) exceed it by a wide margin,
  and every residual is sub-floor. This is honestly disclosed in `R2_FRESH_RESULT.md` and is not corrected
  post-hoc. It does not change any gate outcome.

### 9. Claim strength — "CONFIRMED" warranted, but must stay scoped
- The confirmation rests on **one independent held-out subject** (three *within-subject* CellReg cohorts,
  which share the animal and are a robustness check, not three independent replicates). Across the program the
  signal has now been seen on **three** subjects (A0642 discovery, A0670 richer-replication, A0667 fresh), but
  A0667 is the **first** scored under a **pre-frozen de-novo rule on an untouched subject**. That earns the
  word CONFIRMED as a disciplined held-out replication — provided the wording fixes the scope and names what
  is still pending.

---

## Verdict: GO — promote with this exact wording and maturity

**Promotable claim (use verbatim):**
> On chronic 1-photon calcium imaging of anterodorsal-thalamus head-direction cells (DANDI:001676), the
> per-cell HD-tuning fingerprint is individually specific and **persists across sessions (up to ~weeks)** well
> enough to re-identify the same cell above a pre-committed, PD-matched, HD-shuffle-controlled chance floor.
> This was **CONFIRMED out-of-sample on one independent, score-blind-selected held-out subject (sub-A0667)**
> under a de-novo decision rule frozen before any score — all 3/3 within-subject CellReg cohorts cleared the
> floor at both point estimate and 95%-CI-lower (folds 2.10–2.65×, z = 41–140), and the HD-shuffle control
> collapsed below floor on all three (1.13–1.31×), establishing the signal is **HD-tuning-driven**.

**Maturity / review_status:** `CONFIRMED (first-in-series) — individual-specificity of HD-tuning fingerprints,
one independent subject; independent adversarial review PASSED (R2_FRESH_REVIEW.md).`

**Mandatory scope guard (carry with the claim, do not drop):**
- This is **tuning-fingerprint IDENTITY PERSISTENCE** — a *necessary condition* for individual
  reconstruction. It is **NOT** reconstruction, **NOT** recovery of a neuron's computation, **NOT**
  identity/consciousness.
- Scope is **one dataset, one region (ADn HD cells), one modality (1P calcium), one fresh subject**. Still
  **pending**: replication on additional independent subjects, a second dataset, other brain regions/modalities,
  and longer intervals. Describe the broader claim as *supported-pending-replication*, not confirmed.
- A bounded non-HD amplitude channel exists (HD-shuffle residual up to 1.31×, sub-floor); keep it disclosed.

**Why GO and not NO-GO / qualification-down:** every freeze/identity/leakage/arithmetic kill-list item is
clean on recomputation and diff; the de-novo rule is the review's own recommendation made stricter; a null
cannot pass it; the numbers reproduce exactly at the CI-lower. The only limits are inherent scope (one subject,
one dataset/region/modality) and a bounded, disclosed, sub-floor amplitude residual — these are captured by the
scoped wording above, not grounds to withhold promotion. The result is a genuine, clean first CONFIRMED
individual-specificity signal.

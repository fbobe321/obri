# EXP-BV01 — Independent adversarial review

**Reviewer:** Scientific-reviewer agent (independent) · **Date:** 2026-11-13 · **PRD:** v2.1 (P0) §6
**Target under review:** EXP-BV01 (committed `c9214eb`) — headline claim that the **FROZEN** unified
plasticity rule **FAILS** to predict Stahl 2022's γ1→γ5 appetitive gradient zero-shot, summary-level.
**Mode:** read-only (no BV01/shared-code edits); scripts re-run on `.venv/bin/python`,
`torch.set_num_threads(1)`. **Compute reproduced** the committed result byte-for-byte (only `runtime_s`
differs; restored the file).

## Verdict: **CONFIRMED** — the negative is REAL, not a bug or a mis-digitized target.

The frozen unified rule genuinely fails Stahl's appetitive proximal→distal gradient zero-shot at
summary level (slope **+0.0347**, target requires **negative**; non-monotone). All five invalidators
were tested and none fires. The result is **trustworthy to keep on the scoreboard**.

---

## Per-check findings

### 1. TARGET CORRECTNESS — **FAITHFUL** (the decisive check)
Verified the encoded `stahl_summary_target.json` qualitative pattern against the primary source
(Stahl et al. 2022, eLife 11:e76712 / PMC8956283) and the independent in-repo inventory.
- **Paper abstract (quoted):** learning-induced plasticity "varies **linearly across proximal to
  distal compartments** following appetitive conditioning"; γ1 shows CS+ **potentiation**, γ5 shows
  CS+ **depression**; aversive conditioning produces a **sign reversal in γ2–γ3**.
- Encoded appetitive `release_change_sign=[1,1,0,-1,-1]`, `slope_sign=-1`,
  `monotone_decreasing=true` → **matches** the paper's direction (proximal potentiation → distal
  depression, negative linear slope). Encoded aversive `[1,-1,-1,-1,-1]`, `reversal_region=[γ2,γ3]`
  → **matches** the paper's localized mid-axis reversal.
- Three independent sources concur on the direction (paper abstract, PMC body text, repo
  STAHL_DATA_INVENTORY.md). The orientation is correct: `axis_pos` 1=proximal(pedunculus)→5=distal,
  model `AXIS` aligns positionally (γ1pedc=proximal). A negative slope = proximal-potentiation →
  distal-depression. No sign-flip / axis-reversal error.
- **Load-bearing content (negative slope + localized reversal) is faithful.** The only approximation
  is the exact zero-crossing compartment (target puts the crossing at γ3→γ4; paper's γ2/γ3 carry
  mixed CS+/CS− components). This is explicitly flagged "wide uncertainty / summary-level" in the
  JSON and is **not** what Q3 scores — Q3 hinges on the *slope sign*, which is correct. **The FAIL
  is scored against the right target.**

### 2. NOT-A-BUG — **REAL property of the frozen rule**
- **Reproduced:** rerun gives slope `+0.03471`, grad `[0.454,0.321,0.391,0.531,0.523]`, all seven
  verdicts identical to the committed JSON (diff = `runtime_s` only).
- **Slope recomputed by hand** from the gradient: `0.34709/10 = 0.03471`. Correct. `_slope` uses
  `polyfit(axis_pos,·)`; `axis_pos` is the 1–5 compartment ordering (not a biological magnitude), so
  no target value enters the model slope.
- **Independent corroboration:** PL07 (different code path `run_pl07.py`, different rule
  `magnitude_dependent`) finds slope **+0.0455**, same positive sign + same non-monotone shape
  (dip at γ2, peak at γ4). Two independent paths agreeing the slope is positive ⇒ the negative is a
  genuine property, not a pipeline artifact. **Root cause** is shared and understood: non-monotone
  Shiu-630 bouton medians `[4,2,4,8,4]` (γ4 strongest) + column-normalization flattening cross-
  compartment magnitude.
- **Bootstrap** (12 odor draws) sane: all slopes positive, CI `[0.024,0.054]`, P(slope<0)=0.

### 3. FROZEN INTEGRITY — **genuine zero-shot, no leakage**
- `assert_frozen()` checks every headline parameter of `PlasticityParams` + `TimingParams` against
  committed defaults; the live defaults match (verified in source). A refit of η/θ/A± would abort
  loudly. (Params not asserted — `stdp_*`, `seed` — are not fit knobs for this result.)
- **No Stahl value leaks into the model:** the model gradient is computed from connectome boutons +
  frozen params + odor only; the target is touched **only by the scorer** (sign/slope comparison).
  `axis_pos` is ordinal.
- **Fitted separation held out:** `fitted_separation` computes **no** fit — it only *describes* what a
  fit would need, is labelled "NOT VALIDATION," and contributes no number to the headline. The
  headline is the pure zero-shot FAIL. Compliant with §8.

### 4. Q5 "ALL MODELS FAIL" — **not masking a broken scorer**
The gradient test (`slope_sign_matches AND monotone_decreasing`) **discriminates**, so it is not
trivially failing everything:
- `hebbian` and `three_factor` **pass** the `slope_sign_matches` sub-check (−1), proving the scorer
  can return True — they fail only `monotone_decreasing` (both non-monotone), for understandable
  reasons (hebbian potentiates everywhere; three_factor depresses everywhere, near-flat).
- `fixed` does nothing (slope 0, sign 0 ≠ −1) — genuine fail.
- The frozen unified rule is held to the **same** test and fails both sub-checks (slope +0.035
  positive, non-monotone) — the scorer is **not** biased to pass it. `TIE_ALL_FAIL` is honest.
- Q4's localized-reversal scorer is likewise satisfiable in principle (a γ2–γ3-only flip would pass);
  the model fails it because its aversive sign is a global encoded scalar. Real limitation, not a bug.

### 5. STAT VALIDITY — **valid, with one honest caveat**
- No fabricated target error bars; uncertainty is explicitly **model-side only** (odor draws),
  because the summary target has no retrievable per-fly distribution. Honest.
- Target N (27/27/12 flies) reported from the paper; summary-level qualifier applied pervasively.
- **Caveat (not verdict-changing):** the bootstrap N=12 is small, so the 95% CI is coarse (quantiles
  of 12 points). The *qualitative* conclusion (all 12 draws positive ⇒ P(slope<0)=0) is robust and
  not over-claimed; I'd only flag that "95% CI" on N=12 should be read as indicative, not precise.

---

## Attempts to break it (all failed to invalidate)
- Checked for a reversed/mis-oriented target axis → correct.
- Checked whether the target direction could be the opposite (depression-proximal) → paper rules it
  out (γ1 potentiation, γ5 depression).
- Checked whether the scorer is hardwired to FAIL → no (two baselines pass the slope-sign sub-check).
- Checked whether a Stahl magnitude leaks into the model drive → no (target used for scoring only).
- Checked PL07 independent path → agrees in sign and shape.

## Bottom line
**CONFIRMED.** "The frozen rule genuinely fails Stahl's gradient zero-shot at summary level" survives
adversarial scrutiny. The target is faithful on its load-bearing content (negative slope + γ2–γ3
reversal), the FAIL reproduces exactly and is independently corroborated by PL07, the frozen integrity
and zero-shot guarantees hold with no leakage, Q5's tie-all-fail reflects a discriminating scorer, and
the statistics are honestly (if modestly) represented. This is a valid, informative negative that
localizes a real wrong assumption (contacts→Ca ≡ contacts→w0). **Keep it on the scoreboard.**

*Reviewed read-only; no EXP-BV01 or shared-code file was modified (re-run result file restored to
committed state).*

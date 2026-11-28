# EXP-SYNPHYS01 — Independent Adversarial Review

**Reviewer:** OBRI Independent Reviewer (did NOT run the experiment). **Date:** 2026-11-19.
**Commit under review:** `8d503ea`. **Scope:** Flagship C / hypothesis H1.
**Files reviewed:** `experiments/EXP-SYNPHYS01/{exp_synphys01.py,result_synphys01.json}`,
`tests/test_synphys01.py`, `docs/research/SYNPHYS01_RESULTS.md`, `data-manifests/allen_synphys.yaml`.

## Top-line verdict

**MIXED RESULT STANDS.** The Structure/Function dissociation is **real**, the
**measured-beats-proxy-on-rank** claim is **robust and leakage-free**, and the
**~92%-residual framing is honest** (with minor wording refinements recommended).

**0 BLOCKER · 0 MAJOR · 4 MINOR.** No defect changes the verdict.

I ran the tests myself (**12 passed**) and reproduced every headline number directly from the
local DB at seed 0 to full float precision.

## 1. Tests — reproduced

`.venv/bin/python -m pytest tests/test_synphys01.py -q` → **12 passed** (reviewer-run; matches the
"12 passed" in RESULTS.md). The suite is substantive, not cosmetic: it checks the estimator
primitives (ridge recovers signal and beats the mean; R²/Spearman bounds; AUC on known cases;
`grouped_kfold` leak-free; the train-only encoder excludes unseen labels) **and** the committed
result (suitability counts, experiment-level split, bootstrap CIs present, measured-vs-proxy
present, psp labeled aggregate-not-single-synapse, persistent-state flagged NOT addressable, no
`.sqlite` committed).

## 2. Headline numbers — reproduced from the DB

Importing the module and re-running `run_function`/`run_structure` against
`.research_data/synphys/synphys_r2.1_small.sqlite` (writing nowhere) reproduced **everything** to
float precision:

| quantity | committed | reviewer |
|---|---|---|
| B1 cell-type-pair-mean held-out R² | 0.0750 | **0.0750** ✓ |
| M1 Spearman (vs B2 0.3240) | 0.5716 | **0.5716** ✓ |
| M1−B2 Spearman +0.247, CI [0.216, 0.282], separated | yes | **yes** ✓ |
| M1−B2 R² +0.067, CI includes 0 | not separated | **not separated** ✓ |
| M1_psc_ref − B2 R² +0.041, CI [0.019, 0.071], separated | yes | **yes** ✓ |
| Structure connection-prob AUC | 0.7089 (CI 0.694–0.723) | **0.7089** ✓ |
| AUC distance-only / cell-type-pair-only | 0.651 / 0.708 | **0.651 / 0.708** ✓ |

Deterministic (seed 0). **Confirmed, no corrections.**

## 3. Leakage audit — clean

**Split is genuinely experiment-grouped.** `grouped_kfold` assigns whole `experiment_id`s to folds;
both `run_function` and `run_structure` assert train/test group-disjointness and the asserts pass on
the real data. No experiment appears in both train and test.

**All fitting is train-fold-only.** Per fold a fresh `Encoder` is fit on TRAIN rows: one-hot
vocabularies, numeric impute means + std (scaler), B1 cell-type-pair means, and the grand mean are
all train-computed. Ridge α is picked by an **inner** 3-fold grouped CV on TRAIN only, refitting the
encoder inside each inner fold. Unseen test-only `cre_type` labels collapse to all-zero one-hots.

**Do the M1 "measured physiology" features circularly leak psp? No.** This was the key adversarial
concern, and the data clear it. The M1 features correlate with `log|psp|` in **rank** but not in
**magnitude** — the fingerprint of genuine biology, not arithmetic re-derivation:

| M1 feature | Spearman vs log\|psp\| | Pearson vs log\|psp\| |
|---|---|---|
| `paired_pulse_ratio_50hz` | **+0.454** | +0.047 |
| `stp_induction_50hz` | **−0.525** | −0.358 |
| `latency` | −0.190 | −0.141 |

High rank + weak linear coupling is exactly what a real release-probability relationship looks like
(stronger connections depress, weaker facilitate) — it is **not** a re-measure of amplitude. If these
features were derived from the same psp fit, they would inflate held-out **R²** (linear); instead
they lift only **rank** (Spearman), which is precisely the reported result. The genuinely redundant
re-measure is `psc_amplitude` (Spearman **+0.734** with `log|psp|`; same synapse in voltage- vs
current-clamp) — and the agent **correctly excluded it from M1**, quarantining it as `M1_psc_ref`, an
explicit upper-reference whose small CI-separated R² gain is **not** advanced as evidence of distinct
functional information.

**Conclusion:** the measured-beats-proxy-on-**rank** result (M1−B2 Spearman +0.247 CI-separated;
M1−B1 +0.266 CI-separated) is **robust and leakage-free**.

## 4. Is the ~92% residual overstated? — honest, wording could be crisper (MINOR)

The 92.5% figure = `1 − B1 R²` on held-out `log|psp|`: the variance the strongest proxy does **not**
capture. The verdict wording ("NOT captured by proxies") is literally correct; the JSON note frames
it as an **"upper bound"** on the unexplained/measured-function component; and the Spearman gain is
cited as evidence that **some** of the residual is real structured signal. That is the honest reading.

What is not spelled out in plain language: the residual also contains **measurement noise +
biological trial-to-trial variability**, so the recoverable individual/connection-specific signal is
**strictly less than 92%**. The note's phrase "irreducible measured-function component" is slightly
loose (the residual bounds recoverable info from above; it is not an estimate of it). **MINOR** —
recommend one clarifying sentence and softening "irreducible".

## 5. Negative held-out R² with positive Spearman — real, honest, not load-bearing (MINOR)

Near-zero/negative held-out R² (M1 −0.017, B2 −0.087) alongside strongly positive Spearman
(M1 0.572) is the textbook "ranks well, magnitude miscalibrated" signature, and it is honestly
reported in the "How to read the magnitude vs. rank split" section. Crucially it is **not** used to
rescue any positive magnitude claim — the magnitude conclusion is a cautious negative.

One half of the agent's explanation is **well supported**: B2 is additive-in-type and cannot
represent the full `pre×post` interaction that the B1 cell-type-pair *lookup* captures, which is why
the simple B1 mean is the best magnitude model (+0.075) while additive B2 goes negative. The other
half — "slice/condition batch effects shift the absolute scale across experiments" — is **plausible
but not demonstrated**: a reviewer diagnostic (within-experiment demeaning of the OOF predictions)
does **not** recover positive R² (M1 → −0.18), so the miscalibration is not purely between-experiment
offsets. This does **not** undercut the magnitude **conclusion**, which holds regardless of cause:
the best proxy explains only ~7.5% of magnitude variance, richer models do not help, and measured
physiology adds no CI-separated magnitude gain. **MINOR** — demonstrate the batch-effect claim or
soften it to the robust statement ("predictions rank strength but do not reduce squared magnitude
error").

## 6. Structure/Function dissociation — real, but a cross-metric comparison (MINOR)

The dissociation is genuine and well-evidenced: proxies predict **who** connects moderately well
(connection-prob AUC 0.709, CI 0.694–0.723, clearly above 0.5), and predict **how strong** poorly
(B1 R² 0.075). The one caveat: the headline sets an **AUC** (binary connectivity) beside an **R²**
(continuous strength) — different metrics on non-common scales. Each is the natural metric for its
task, so the qualitative claim ("proxies know who connects better than how strong") holds, but the
magnitude of the gap is qualitative, not a like-for-like number. **MINOR** — keep the one-line
metric caveat.

## 7. Honesty boundary — intact

All owner-mandated boundaries are present and consistent across the code honesty block, result JSON
(`design` + `NOT_ADDRESSABLE`), RESULTS.md, and the manifest, and two are test-enforced:
- `psp_amplitude` = **AGGREGATE** paired-connection strength (possibly multi-contact), explicitly
  **NOT** a single-synapse weight.
- Mouse + human cortical **SLICE** mechanism result — not whole-individual reconstruction, not
  memory/identity.
- **Persistent individual state across time** explicitly **NOT addressable** (test-enforced).

Negatives are preserved as the finding; no overstatement or identity creep observed. (Cosmetic:
`B2_residual_frac = 1.087 > 1` appears because B2's R² is negative; harmless, and the verdict
correctly uses the best proxy B1 for the headline residual.)

## Provenance

The `.sqlite` is gitignored (`.research_data/synphys/`) and untracked; the result JSON declares
`committed_to_git=false`; the manifest records source, sha256, CC-BY license, and citations. Commit
`8d503ea` is self-contained (5 files, no data blob). The experiment is **not yet on**
`docs/SCOREBOARD.md`.

## Corrections for the director (none block)

1. State the ~92% residual is an **upper bound** on unexplained variance (includes measurement +
   trial-to-trial noise); recoverable connection-specific signal is `< 92%`. Soften "irreducible".
2. Demonstrate, or soften, the "cross-experiment batch-effect offset" half of the negative-R²
   explanation; the B1-interaction-vs-B2-additive half is well supported.
3. Note explicitly that STRUCTURE (AUC) and FUNCTION (R²) use different metrics → the dissociation
   is qualitative.
4. Add SYNPHYS01 to `docs/SCOREBOARD.md` as reviewed: mixed result STANDS, dissociation real,
   rank-improvement robust and leakage-free, framing honest; 0 BLOCKER / 0 MAJOR.

# R2 CROSS-DATASET — INDEPENDENT ADVERSARIAL REVIEW (DANDI:001431)

**Reviewer:** independent adversarial reviewer (separate agent; not the experiment agent).
**Mandate:** try to kill the CONFIRMED-GENERAL upgrade; promote nothing by lowering a bar.
**Method:** recompute from committed artifacts, diff code, verify git, and RE-RUN the light
identification analysis with harder (rate-matched) controls. Single-thread CPU
(`.venv`, `OMP_NUM_THREADS=1`). NO NEURON. Tensors small.

**VERDICT: NO-GO — DOWNGRADE.** The specific claim that earns the cross-dataset upgrade —
*individual units re-identify by rate-normalized tuning-**SHAPE** fingerprint, beyond the
mean-rate channel* — **does NOT survive the decisive rate-matched-distractor control**, which is
the direct analog of the PD-matched hard distractor that earned the 001676 confirmation. The
headline 4.16× fold was inflated by a weak (non-rate-matched) same-animal distractor set. Under
rate-matched distractors the rate-normalized SHAPE fingerprint **fails frozen gate B** (bootstrap
CI-lower ≥ 1.5× within-band chance) at every band width tested. This maps to the prereg's own
**NEGATIVE / rate-carried** branch: on ephys/V1/orientation, cross-day individual identity is
carried substantially by **mean firing rate**, with tuning-shape adding only residual,
sub-confirmation-threshold discrimination.

---

## 1. Integrity checks — ALL PASS (these are not where it dies)

**Freeze-before-score + ancestry.** `6ece5c0` (freeze) **is an ancestor** of `f0905e2` (result)
— `git merge-base --is-ancestor` → YES. `git log -S "crossdataset_result"` over the experiment dir
returns **only** `f0905e2`: no score string exists before the result commit. The freeze commit
`6ece5c0` contains **only** `PREREG_CROSSDATASET.md` (127 lines) — no scoring code, no artifacts.

- **Process caveat (noted, not fatal):** the scoring script `crossdataset_001431.py` was **not**
  frozen at `6ece5c0`; it was added **with** the result in `f0905e2`. The *prereg* was frozen and is
  detailed enough to pin the method; the script was verified to faithfully implement it (below). For
  future upgrades, freeze the code alongside the prereg.

**Gate logic diff vs `confirm_676.py` — identical, NOT relaxed.**
- Gate A: `obs > null_mean + 5*null_SD` — identical in both.
- Gate B: `boot_ci_lower >= 1.5 * chance` — identical in both.
- nperm: 676 null default = 1000; 431 null = **2000** (stricter, not relaxed). Bootstrap = 2000 both.
- Floor value `1.5 * within-band chance` — identical construction.
- Artifact control present (condition-label shuffle), collapses as designed.

**Reproduction.** Re-ran the committed pipeline from the raw tensor (1204,15,50,16; present
cell-sessions 13,201). Pooled SHAPE reproduced **exactly**: obs 0.1432, chance 0.0344, fold **4.158×**,
CI [0.078, 0.1037] (JSON: 0.1432 / 4.158 / [0.0778, 0.1035]). Per-animal 5/5 as reported. **gate B is
the binding constraint** (gate A passes trivially everywhere — see §4).

**Leakage / predict-later / label-use.** Query = later day `l`, reference = earlier day `e`, `l>e`
(verified in `score`). Reliability = within-day odd/even split-half Pearson, label-free (verified).
Identity (`attendance`/`myMatrix`/`whichAnimalPerUnit`) used only to restrict the candidate set and as
the scoring diagonal — **never a feature** (verified). No leakage found.

---

## 2. THE DECISIVE TEST — rate-matched hard distractors (RE-RUN)

**Why.** 001676's confirmed claim is "SHAPE beyond **PD**" — shape discriminates cells even among
**PD-matched** distractors (±45°). The fair cross-dataset analog is "SHAPE beyond **rate**" — shape
must discriminate units even among **rate-matched** distractors. The frozen 001431 run used a
**same-animal** candidate set (~38 units, NOT matched on rate). Since **RATEONLY alone scores 5.26×**
chance (JSON), mean rate is a strong *separable* identifier, so the same-animal band is a weak
distractor that lets rate-correlated structure inflate the "shape" fold.

**Re-run** (`indreview_ratematch_431.py`, `indreview_decile`): candidate set restricted to units
MATCHED on mean log firing rate within animal (the 676 PD-band analog), tie-fair top-1 on
rate-normalized SHAPE, within-band shuffled-identity null (nperm 2000), bootstrap CI (2000). RATEONLY
re-run in the SAME bands as a positive control that the band truly neutralizes the rate channel.

| distractor set | mean band | SHAPE obs | chance | **SHAPE fold** | **SHAPE CI-lo** | floor=1.5×chance | **gate B** |
|---|---|---|---|---|---|---|---|
| same-animal (original, not rate-matched) | 38.4 | 0.1432 | 0.0344 | **4.16×** | 0.0778 | 0.0517 | PASS |
| ±0.5 log-rate | 10.4 | 0.3459 | 0.1708 | **2.03×** | 0.2428 | 0.2562 | **FAIL** |
| ±0.25 log-rate | 5.8 | 0.4748 | 0.2877 | **1.65×** | 0.3546 | 0.4315 | **FAIL** |
| nearest-rate-decile | 4.1 | 0.5300 | 0.3349 | **1.58×** | 0.3795 | 0.5023 | **FAIL** |

RATEONLY within the SAME bands collapses: fold **1.11× / 0.74× / 0.77×** (±0.5 / ±0.25 / decile) —
confirming the band genuinely removes the mean-rate channel, so the SHAPE result above is a clean
"beyond-rate" test, not a band artifact.

**Reading.** Three independent rate-matching definitions ALL fail gate B. The fold decays
**monotonically** 4.16 → 2.03 → 1.65 → 1.58 as rate-matching tightens: the apparent cross-day "shape"
identity is progressively explained by rate. SHAPE does retain *some* residual identity (fold ~1.6–2.0,
significantly > chance, gate A passes) — it is not zero — but it **does not clear the confirmation
floor** (gate B) that defines the 001676-standard claim and that decision-rule #1 of the frozen prereg
requires ("rate-normalized SHAPE passes A+B"). Per the kill-list rule — *"If it collapses, the SHAPE
beyond rate claim fails and this is NOT confirmed-general (downgrade)"* — this downgrades.

This is **not** goalpost-moving: it applies the *exact* nuisance-matched-distractor logic that earned
the 676 confirmation. 676 matched its dominant nuisance (PD) and shape still won; 431 matched its
dominant nuisance (rate) and shape fails the floor. The asymmetry is the result.

---

## 3. Rate-normalization integrity — z-scoring removes the mean, but rate↔shape leaks

Per-curve z-scoring (`zscore_rows`) genuinely removes the per-curve mean and scale, so the mean-rate
**channel is absent from the fingerprint vector itself**. But rate is **correlated with shape**:
`corr(log mean-rate, shape-peakiness) = -0.414` (higher-rate units have flatter/broader z-scored
tuning; low-rate units are peakier). So two units at similar rate tend to share tuning sharpness, and
against an all-rate distractor pool the true (same-rate) match stands out partly *because* of
rate-correlated shape. The rate-matched re-run (§2) is the explicit fix, and it shows the "beyond-rate"
residual is sub-threshold. RATEONLY's own 5.26× standalone fold (unmatched) is the same story from the
other side: much of 001431's cross-day identity is a **mean-rate** phenomenon.

---

## 4. Null calibration & gate B as the true constraint

null_sd ≈ 0.0015–0.0027 everywhere → **z=66 (and z=95–117 in the rate-matched runs) is not meaningful
on its own**: the shuffled-identity null is extremely tight, so gate A (z>5) is passed trivially by any
above-chance effect, *including the rate-matched SHAPE runs that we are downgrading*. The verdict must
rest on **effect size = gate B (CI-lower ≥ 1.5× chance)**, exactly as in the 676 standard. Gate B
clears with margin for the weak same-animal distractor and **fails for every rate-matched distractor**.
Confirmed: gate B is the binding constraint and it does not hold for the confirmation-grade claim.

---

## 5. Tracking co-dependence (direction)

Re-identification partially re-tests the authors' own spike-sorting/tracking stability (the `attendance`
label is their tracking output, used here as the scoring diagonal). Imperfect tracking (one physical
neuron split across two ids, or two merged) sends the "true" label to the wrong fingerprint and
**deflates** true-match credit — conservative for a *positive*, so it does not rescue the already-failing
rate-matched SHAPE result; if anything the true shape-beyond-rate effect could be marginally larger than
measured. But it also means a passing result is **not fully independent** of the authors' tracking. Caveat
to attach to any surviving claim, not a lever that changes this verdict.

---

## 6. Claim-strength adjudication (the key output)

**Do NOT upgrade to CONFIRMED-GENERAL or CONFIRMED_cross_dataset on the tuning-SHAPE fingerprint.**
The frozen CONFIRMED-GENERAL rule required rate-normalized SHAPE to pass gates A+B; it passes only
against a non-rate-matched distractor. Against the fair, nuisance-matched distractor (the 676-analog
standard) it fails gate B. The confirmation's defining ingredient — **shape beyond the dominant
nuisance** — does not replicate on 001431.

**What IS supported (honest, bounded):**
- **Cross-day individual *identifiability* generalizes to 001431** (ephys / V1 / orientation): units
  re-identify across 15 days far above chance (RATEINC 7.5×, RATEONLY 5.26×, SHAPE-unmatched 4.16×).
  But on this dataset that identity is **carried predominantly by mean firing rate**, not by
  rate-independent tuning shape.
- This is a genuine second dataset for the *weaker* "individual neurons remain individually
  identifiable across days" statement — but it does **not** extend the *specific* confirmed-676 claim
  (graded tuning-**shape** fingerprint surviving a nuisance control).

**Recommended maturity / wording:**
- Keep `CLM-INDIV-SPECIFICITY` (the shape-beyond-nuisance claim) at its **current within-dataset
  (001676) maturity. Do NOT mark it cross-dataset confirmed.**
- Record 001431 as **PARTIAL / rate-carried** cross-dataset evidence: *"Cross-day individual
  identifiability replicates on a second dataset (ephys/V1/orientation), but is carried mainly by mean
  firing rate; rate-normalized tuning-shape adds residual (~1.6–2.0× fold) identity that does **not**
  meet the confirmation floor under rate-matched distractors. Shape-beyond-nuisance is so far confirmed
  only on 001676 (1P calcium / ADn / head-direction)."*
- Do NOT allow blanket "general."

---

## 7. Hand-back summary

- **GO / NO-GO:** **NO-GO (downgrade).** Not CONFIRMED-GENERAL; not CONFIRMED_cross_dataset for the
  tuning-shape fingerprint. Record 001431 as PARTIAL / rate-carried cross-dataset evidence for the
  weaker identifiability claim only.
- **Rate-matched-distractor re-run (decisive):** SHAPE gate B FAILS at ±0.5 log (fold 2.03×, CI-lo
  0.2428 < floor 0.2562), ±0.25 log (1.65×, 0.3546 < 0.4315), and nearest-rate-decile (1.58×, 0.3795 <
  0.5023). RATEONLY collapses to 0.74–1.11× in the same bands (band validated).
- **Does SHAPE survive beyond the separable mean-rate channel?** **No — not to confirmation grade.** It
  retains a small, significant residual (fold ~1.6–2.0×, gate A passes) but fails gate B under every
  rate-matched distractor; `corr(rate, shape-sharpness) = -0.414` and RATEONLY's 5.26× standalone fold
  show the unmatched 4.16× conflated rate with shape.
- **Integrity:** freeze ancestry, no-pre-freeze-score, gate parity, and exact reproduction all PASS.
  Minor process note: freeze the scoring code next time, not just the prereg.

*Re-run scripts used by this review live in the working tree
(`indreview_ratematch_431.py`; `artifacts431/indreview_ratematch.json`,
`artifacts431/indreview_decile.json`); per mandate only this review `.md` is committed.*

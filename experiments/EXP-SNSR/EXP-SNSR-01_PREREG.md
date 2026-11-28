# EXP-SNSR-01 — FROZEN-CANDIDATE PRE-REGISTRATION — 2026-11-22

**Held-out-IDENTITY optogenetic perturbation-response prediction with a leakage-safe
FUNCTIONAL-CONNECTIVITY twin (DANDI 001075, Randi/Sharma/Dvali/Leifer 2023, *Nature*).**

Status: **FROZEN CANDIDATE — pre-registered BEFORE the real held-out run.** The real
held-out evaluation is **DIRECTOR-GATED**: it runs only AFTER (1) independent adversarial
(R2-level) review of this pre-registration and the twin code, and (2) a freeze. **This
document and the accompanying code/tests were produced WITHOUT running the real held-out
eval and WITHOUT computing or viewing the real held-identity prediction accuracy.** Only
synthetic/leakage fixtures were executed.

Parents (reused, reviewer-verified leakage-clean): EXP-CELEGANS00 (qualification),
EXP-CELEGANS01 (the FALSIFIED linear-anatomy causal twin + its committed split/baselines/
metric/controls), EXP-CELEGANS02 (the "reuse committed split read-only" + null-ensemble
pattern), and their `_REVIEW/findings.json`. Readiness verdict: `EXP-SNSR-01_READINESS.md`
(**GREEN — ready to pre-register**, conditional on encoding the four leakage constraints below).

---

## 1. Hypothesis, model class, and what is NEW

**Open question is MODEL-CLASS, not data.** EXP-CELEGANS01 already **FALSIFIED** the
*linear-anatomy* twin `P=(I-αA)^{-1}-I` on raw Cook synapse counts: held-out amplitude
Spearman **0.074 < stimulus-only 0.129** (n=29). EXP-CELEGANS01_REVIEW scoped this as "the
LINEAR connectome-propagation model fails to beat stimulus-only" (the connectome still beats
a 60-draw degree-null ensemble). EXP-SNSR-01 tests a **different model class**: a
**functional-connectivity twin** whose edge **sign/strength are FIT to MEASURED responses**
(not raw anatomy), then propagated through the **measured-functional graph of training
identities**. We do **NOT** re-run the falsified linear-anatomy twin.

**NEW = only the twin's weight construction.** Everything else (split, baselines, metric,
observation model, controls, null ensemble) is REUSED verbatim from CELEGANS01/02.

**The leakage-safe construction (construction A, pre-registered).**
1. A parametric structure→function edge model **g(edge_features) → signed functional
   weight**, where `edge_features` come from **KNOWN anatomy/molecular profile only**:
   Cook chemical synapse count, gap-junction count, same-cell-class, GABA/NT presynaptic
   sign, and (optionally) Bentley 2016 monoamine/neuropeptide NT layers.
2. **g is fit ONLY on TRAINING-identity stimulations' measured (i→j) responses.**
3. For a held identity **s\***, its outgoing functional weights are obtained as
   `g(features of s*→j)` from s\*'s **KNOWN anatomy only** — never a Funatlas/measured
   lookup of s\*'s own row — and then **propagated through the measured-functional graph
   of training identities**. s\*'s measured (Funatlas) row touches nothing but FINAL SCORING.

**Honest prior (pre-registered).** Because s\*'s *own* outgoing functional output is
**unmeasured by construction** (the only way to measure neuron i's outgoing functional
edges in 001075 is to stimulate i, and held identities are never stimulated in training),
the twin's **first hop from s\*** is **no better informed than anatomy** (it falls back to
`g`-imputed weights). Any advantage over the linear-anatomy twin can come **only** from
(i) a learned structure→function correction `g` of anatomy's sign/strength errors and
(ii) better-characterised **downstream** propagation among trained neurons. This **bounds**
the expected gain. **A bounded, informative NEGATIVE is a fully valid, publishable outcome**,
consistent with CELEGANS01/02 and Randi 2023 ("predictive signal lives in measured
functional, not anatomical, connectivity").

---

## 2. THE FOUR LEAKAGE CONSTRAINTS (verbatim — frozen, enforced in code)

**(i) PROHIBIT any direct Funatlas/response-matrix lookup of a held identity s\*'s row.**
The Randi/Leifer **Funatlas IS the measured response matrix** (entry (i→j) = response of j
to stim of i) and the **published pumpprobe Funatlas is built from ALL identities** → a
direct lookup `W_func[s*, r]` (or any functional weight fit using s\*'s own stimulations)
is **reading off the held-out answer = pure intervention-response leakage**. Any construction
that indexes the pre-built atlas at the held row, or fits functional edges on the held
identity's own stims, is **INVALID**. pumpprobe kernels are usable **ONLY as per-pair
measured responses split into train/held**, never as a pre-built model.

**(ii) Held identities are excluded from ALL fitting / selection / normalization /
threshold estimation.** `g`'s regression, the propagation-depth (α) selection, the
spectral-radius **normalization scalar** (computed from the **TRAIN-only submatrix**), and
the sign threshold are all estimated on **training identities only**.

**(ii-a) α/g SELECTION PROTOCOL — LEAVE-ONE-TRAIN-IDENTITY-OUT, held-regime-matched
(pre-registered; MAJOR-3 repair).** α (and the g fit used to score it) are **NOT** selected on
a TRAIN objective that overwrites each train row with its own measured response — that
objective's optimum is "copy the measured answer" (shallow propagation), a regime that is
structurally *unavailable* for a held row (whose first hop is g-imputed, not measured), so it
mis-tunes α toward anatomy. Instead: for each TRAIN identity `t` in turn, fit g on the OTHER
train identities, **g-impute `t`'s outgoing row (withhold its measured edges from W, exactly
as a held row)**, propagate, and score `t`'s measured responses; select the α on the fixed
grid `(0.3, 0.6, 0.9)` that maximizes the **mean over left-out train identities** of this
g-imputed-row amplitude-Spearman. This matches the regime α is *used* in (held rows are
g-imputed). Held identities never enter the selection. α is a 1-of-3 grid DOF; g is the
6-coefficient least-squares fit over `FROZEN_FEATURE_SPEC`; the spectral-radius scalar and
sign threshold are the only other fitted scalars — the model's degrees of freedom are pinned
and enumerated in code (`snsr01_twin.py`).

**(iii) Freeze → serialize → reload with NO refit.** The fitted twin is serialized and
reloaded with no refit before any held-out prediction.

**(iv) Reuse the COMMITTED EXP-CELEGANS01 split read-only.** The committed
**144-identity (≥2-animal eligible pool) / 29-held / 145-train** split from
`result_celegans01.json["holdout"]["held_identities"]` is read **read-only and NOT redrawn**
(the CELEGANS02 pattern). Hard asserts: held ⊆ eligible, held ∩ train = ∅.

The committed held set (29) is frozen:
`ADLL, AIYL, ALA, AVDR, AVER, AVHR, AWAR, AWBR, BAGR, CEPDL, I3, IL1DR, MCL, PHCR, PLMR,
PQR, RIGR, RIMR, RIVL, RMDDR, RMDR, RMDVL, SAADL, SABD, SMDVL, URADL, URBL, URXL, VB1`.

**Two code-enforced guards with teeth** (`snsr01_twin.py`, validated in
`tests/test_snsr01_leakage.py`):
- **STRUCTURAL (primary, strong guard — not literally "evasion-proof"):** the frozen operator is
  provably INDEPENDENT of held identities' measured response VALUES — corrupting every held identity's
  responses (×1e6 / sign-flip / permutation / zeroing) leaves the frozen weight matrix/operator
  **bit-identical** (`assert_frozen_independent_of_held`). A direct-Funatlas-lookup twin fails this and
  is rejected. **Scope (re-review 2026-11-22):** these modes preserve the response-key SET, so this guard
  does not by itself catch a support/presence-only leak; the AUDIT guard (reads ⊆ train) is what rules that
  out for this artifact.
- **AUDIT (secondary):** every model-internal read of a measured cell is logged by stim
  identity; the fit audit must be **disjoint from the held set** (`assert_no_held_in_audit`).
  Final scoring uses a separate, explicitly-labelled unaudited channel (held responses are
  allowed to enter FINAL SCORING and nothing else — EXP-CELEGANS01_REVIEW check 1).

---

## 3. Primary metric (reuse)

**Per-withheld-identity amplitude Spearman** = Spearman(|predicted score|, |measured ΔF/F|)
over that identity's eligible response neurons; **mean over the 29 held identities** with a
**bootstrap over held identities** (and a **cluster bootstrap over subjects**, §5). This is
EXP-CELEGANS01's exact primary metric (apples-to-apples with the incumbent).

Secondary (flagged NON-discriminative, do not rest conclusions on it): 3-class response-sign
accuracy with a single train-fit |score| threshold. EXP-CELEGANS01_REVIEW confirmed a constant
"no-response" predictor scores ~0.79, matching every model → **sign accuracy carries no
discriminative weight**; reported but not decisive.

---

## 4. Pre-registered baselines (reuse — all TRAIN-only calibrated)

1. **stimulus-only** — per response-neuron grand mean over TRAINING pairs (stim-identity-
   independent; the bar the linear twin failed to clear: 0.129).
2. **empirical response-library** — match a withheld s\* to its most anatomically-similar
   TRAIN stim (Cook out-connectivity cosine) and copy that stim's responses. (De-emphasised:
   CELEGANS01 this baseline FAILED outright, held amp −0.022.)
3. **cell-class** — per (class(s), r) training mean.
4. **fitted-statistical** — magnitude regression on generic node features (degrees,
   log synapse-in), no specific wiring.
5. **degree-null ENSEMBLE (≥60 draws)** — degree-preserving double-edge-swap of the
   structural backbone; the twin's `g`/propagation refit on TRAIN per draw; report the twin
   vs the **null distribution** (not a single shuffle), per EXP-CELEGANS01_REVIEW check 4.

**Incumbent-to-beat:** the **falsified linear-anatomy twin** (`frozen_twin.pkl`, held amp
**0.074**, wide-grid 0.083) — the functional class must improve on it; **stimulus-only
(0.129)** is the bar the whole class must clear to be a non-negative result.

**All of the above — the five baselines, the incumbent paired comparison, the ≥60-draw
degree-null ensemble (with per-shuffle g/propagation refit), the held-identity bootstrap AND
the subject cluster bootstrap, the within/across-animal control, and the §6 GO rule — are
computed END-TO-END inside the FROZEN `run_eval` (`snsr01_twin.py`).** NOTHING in the §6 GO
rule is left to code written after the freeze; the real-run wiring (§9) only substitutes the
committed split + on-disk cache for the synthetic fixtures. (This closes MAJOR-1/-2: the prior
frozen candidate computed only stimulus-only and could not evaluate its own GO rule.)

---

## 5. Controls (reuse)

- **Within- vs across-animal hold-out** (animal identity / batch control).
- **Cluster bootstrap over subjects** (104 animals present) in addition to the held-identity
  bootstrap — to prevent a few animals driving the result. **Computable by construction
  (MAJOR-2 repair):** `MeasuredFunctional` now retains **per-(pair, animal)** values (not only
  the identity-pooled mean), so the subject cluster bootstrap resamples ANIMALS with
  replacement, re-pools each held identity's responses over the resampled multiset, and
  re-scores the FROZEN model (scoring-side only → leakage-safe). The **real run must build
  `measured` with the per-animal channel populated** from `trials.npz` (the CELEGANS01
  `load_pooled` mean-collapse is NOT reused for this channel); if per-animal values are
  unavailable for a pair it degrades gracefully to the pooled value. The within/across-animal
  control is likewise computed from this per-animal abstraction (honestly reported as sparse
  under identity-pooling; NaN when an across-animal subset is empty).
- **Observation model:** ΔF/F windows (baseline 10 s / response 20 s), **NeuroPAL
  CONF ≥ 0.75** for both stim and response identity, **exclude the stimulated neuron and
  same-identity ROIs**, discard unlabeled/low-confidence ROIs (never imputed). calcium ≠
  spikes; stim may co-activate neighbours (flagged).
- **Degree-null ensemble** (§4.5) as the connectome-specificity control.
- **Leakage controls:** the four constraints of §2, both code guards, reused committed split.

---

## 6. Registered falsification + GO rule (stated BEFORE the run)

Let `twin_amp` = held-out amplitude Spearman of the leakage-safe functional twin.

- **The functional class is a POSITIVE result** iff it **beats stimulus-only** on held-out
  amplitude Spearman with a **CI-separated paired advantage** (paired bootstrap over held
  identities AND cluster bootstrap over subjects both exclude 0 on the positive side), AND it
  **beats the ≥60-draw degree-null ensemble** (0/≥60 nulls ≥ twin, per the CELEGANS01_REVIEW
  standard). Beating only the degree-null but not stimulus-only = **the connectome carries a
  little structure-specific info but the class still does not predict held interventions** —
  scoped exactly as CELEGANS01.
- **The functional class is FALSIFIED (bounded negative)** iff it does **not** beat
  stimulus-only (CI-separated). Per the honest prior (§1), this is an **expected, valid,
  publishable** outcome and is reported straight, not spun.
- **Model-class improvement** is additionally credited iff `twin_amp` **exceeds the
  incumbent linear-anatomy twin (0.074 / wide-grid 0.083)** with the paired advantage
  CI-separated — even if it still loses to stimulus-only (a partial, scoped positive:
  "functional fitting improves on linear anatomy but does not reach the trivial baseline").

Decision is on the **primary amplitude-Spearman metric**; sign accuracy is non-decisive (§3).
No post-hoc metric or grid changes after freeze.

---

## 7. Compute, data, footprint

CPU, deterministic (fixed seeds), seconds–minutes (CELEGANS01 ran in 16.5 s; a ≥60-draw
null ensemble in minutes). **Phase-1 (amplitude + sign + coarse onset): 0 bytes fetched** —
everything needed is the on-disk `experiments/EXP-CELEGANS01/cache/trials.npz` (98,340
trials, 222 identities, 104 animals, 26,419 identity-pairs; gitignored). Optional
temporal-kernel extension = a bounded ~1–2 GB partial re-stream (NOT the 4 TB raw). New
cache (if any) under `experiments/EXP-SNSR/cache/` is gitignored. Only code + this
pre-registration + the build note + tests are tracked.

---

## 8. Honesty / evidence ceiling

Evidence ceiling = **held-out CAUSAL biological prediction of calcium responses to stims of
WITHHELD neuron identities**. This is **NOT** mind-upload, **NOT** memory/identity recovery,
**NOT** single-synapse-weight recovery, **NOT** recovered biological wiring (a fitted model
≠ biological wiring). Caveats: calcium ≠ spikes (GCaMP; fine timing blurred); across-animal
pooling by identity ≠ same individual; Cook 2019 (+ optional Bentley 2016) are generic
cross-individual LABELED references; **n=29 held identities is small** (CELEGANS01's
twin-vs-stimulus-only CI nearly excluded 0 on the WORSE side — power is limited). Negatives
are preserved and reported straight.

**Split multiple-use (MINOR-2, acknowledged).** The committed 29-held identity set has already
been scored by the incumbent linear-anatomy twin (EXP-CELEGANS01), so the researcher has seen
that model class's held-level outcomes. The functional twin's held responses are never viewed
in fit/selection (leakage-safe), and the split is reused read-only for an apples-to-apples
incumbent comparison, but a *second* model class evaluated on the *same* held set carries a
mild garden-of-forking-paths risk. This is disclosed; a confirmatory robustness check on a
fresh independent identity split is noted as desirable (not gating).

---

## 9. Pre-registration freeze statement

This pre-registration, `snsr01_twin.py`, and `tests/test_snsr01_leakage.py` are the
**frozen candidate** for independent adversarial re-review (post MAJOR-1..4 repair). **No real
held-out evaluation was run; the real held-identity accuracy was not computed or viewed.** The
**complete** decision procedure — all five baselines, the incumbent paired comparison, the
≥60-draw degree-null ensemble, the held-identity bootstrap, the subject cluster bootstrap, the
within/across-animal control, and the §6 GO rule — is frozen **inside** `run_eval`. On approval
+ freeze, the director-gated run only substitutes the committed EXP-CELEGANS01 split +
on-disk `trials.npz` (with the per-animal channel populated) for the synthetic fixtures;
**no new evaluation, baseline, metric, or selection code is written after the freeze.**
`run_eval` continues to **refuse `source="real"`** unless the director gate token AND
`allow_real_eval=True` are both supplied.

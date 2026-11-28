# EXP-MAMM-NEURON01 — INDEPENDENT ADVERSARIAL DESIGN REVIEW of `M3_PREREGISTRATION.md`

**Date:** 2026-11-23 · **Reviewer role:** OBRI independent adversarial design reviewer (CPU, read/analyze
only — no build, fit, run, commit). **Did NOT author the prereg.** **Review target:** `M3_PREREGISTRATION.md`
(committed a2b11a7), against `M2_REANCHOR.md`, `DESIGN.md`, `PRIOR_ART.md`, and the reused NI02/03/04 + SNSR
machinery. Director commits this file; reviewer does not commit.

---

## VERDICT: **CHANGES-REQUIRED** (worth authorizing a run **only if restructured around E2**; E1 as the
headline GO gate is **not** worth a run).

The prereg is methodologically careful and honest about its narrowing — leakage discipline is strong, the
negatives (F1/F2/F3) are genuinely pre-registered, the scope is honestly timing-only, and the reused
machinery is real. But the two risks flagged as most important both land:

- **E1's headline ("M3 beats LIF/AdEx on timing, CI-separated") is a low bar whose own "not-a-straw-baseline"
  defense is based on an irrelevant number**, and the decisive axis is powered only at the single-cell /
  across-sweep level (pseudoreplication), not at the generalization level the claim implies.
- **With leave-out-cell data-blocked (3 cells), E1's novelty over Nandi 2022 collapses** to "leakage-
  controlled, single-cell, cross-protocol-class timing curve" — and Nandi already reports within-cell
  step→noise timing generalization and that `time_to_first_spike` is "captured particularly well."

**E2 (calibrated per-conductance identifiability from the timing observables, naming the resolving
measurement) is the real, non-duplicative value, and it can stand alone.** The authorizable experiment is
**E2-primary, E1 demoted to supporting context** — with four concrete fixes below. If E1 cannot be
strengthened and the owner's bar requires a clearly-novel *positive*, the honest fallback is **NO-GO / P1
pause**, recording the M2-ceiling (`M2_REANCHOR.md`) + this prereg as the closure.

---

## WHAT I VERIFIED (machinery exists as cited)

| Cited artifact | Status |
|---|---|
| `EXP-NI02/exp_ni02_measurement_requirements.py` — `dprime()`, `BIO_COUNT_CV = 0.014` | VERIFIED (lines 55, 78–79) |
| `EXP-NI04/exp_ni04_calcium_identifiability.py` + `ca_sk_neuron.py` — refit-nuisance / `min_wrong > 3.0` rule | VERIFIED (threshold-3 rule at line 181; `residual_dprime` reported) |
| `EXP-NI03/exp_ni03_conductance_vc.py` + `conductance_neuron.py` — `vc_slow_relaxation`, `_dprime_counts` | VERIFIED (conductance_neuron.py:241; exp_ni03:60,83,104) |
| `EXP-SNSR/snsr01_twin.py` — `run_eval` refuses `source="real"` w/o token, `assert_frozen_independent_of_held`, `assert_no_held_in_audit` | VERIFIED (guards + director-gate confirmed in SNSR-01 REVIEW/REPAIR) |
| Split-conformal precedent | VERIFIED pattern exists (`EXP-SNSR/snsr02_hopstrat.py`, `tests/test_snsr02_leakage.py`) |

The leakage-safe harness this prereg inherits is genuinely implemented and was itself independently reviewed
(SNSR-01). The freeze→reload-no-refit, FIT-split-only normalization, structural/audit guards, and token-gated
real eval are real and transfer cleanly in principle. **This is the strongest part of the design.**

---

## FINDINGS

### BLOCKER-1 — E1's "B1 is not a straw baseline" defense rests on an irrelevant number; the timing bar is low and may be unwinnable *or* trivial (RISK #1, most important)

The prereg justifies B1 (LIF/AdEx) as a *fair* competitor three times (§1 E1, §3 table, §4) with:
> "EXP-NI01 showed LIF-vs-AdEx are current-clamp-distinguishable at d′ 8–18 — not a straw baseline."

Inspecting `experiments/EXP-NI01/exp_ni01_model_identifiability.py`: that d′ is
`dprime(c1, c2)` computed on **spike *counts*** as **RMS count difference / biological count noise**, between
**two models each set to its own parameters** (`PART A — discriminability d'`, lines 131–141, 196–197). It
measures whether a protocol can tell LIF *apart from* AdEx when both are at truth. It says **nothing** about:
(a) **timing** (it is a count metric, not latency/van Rossum), nor (b) whether a **LIF/AdEx *fitted to the
cell's timing*** is a hard baseline to beat. The defense is a category error: "LIF and AdEx diverge from each
other on counts" ⇏ "a fitted AdEx is a strong timing baseline." (I could not statically verify the literal
"8–18" magnitude — it is a prior run's stdout, not in source — but the *kind* of quantity is wrong regardless.)

The substantive adversarial point the prereg never confronts: **LIF/AdEx are the class of models built
specifically to reproduce spike timing / f–I.** A reduced spiking model fit directly to first-spike latency
and the f–I curve matches somatic `time_to_first_spike` well — this is exactly the regime of the Teeter 2018
GLIF catalog on *this same Allen dataset* (cited as context in `PRIOR_ART.md` §1A/§4). So on the one feature
class in scope, there is little headroom for a single-compartment HH model to separate from a fitted AdEx on
**somatic** timing specifically (amplitude/shape, where biophysics actually shows, is out of scope — §0).

Two quantitative facts from `M2_REANCHOR.md` make the bar worse, not better:
1. **σ_rec for `time_to_first_spike` ≈ 28.4 ms** (§2 z-table), "inflated by near-rheobase jitter." The
   latency |z| endpoint therefore clears < 2 SD *trivially* for **any** reasonable spiking model (B1, M2, M3
   alike) — so latency |z| **cannot discriminate M3 from B1**. All discriminating weight falls on van Rossum,
   where a fitted AdEx is hardest to beat.
2. **M2 — the full all-active biophysical gold standard — itself under-fires by ~40%** and reaches only
   z ≈ 0.9 on timing (§0, §3). If the detailed biophysical model does not win cleanly on spike *structure*, a
   single-compartment reduction (M3) has no principled reason to beat a fitted AdEx on *somatic timing*.

**Consequence:** the most likely E1 outcome is **F3 (baseline-tie)** — the prereg's own pre-registered honest
negative. If M3 *does* beat B1, it is an expected, low-value win on the one feature Nandi already calls
"captured particularly well." Either way, **E1 as a headline GO gate is hollow.** This is a BLOCKER for E1-as-
headline, not for the experiment: the fix is to demote E1 and/or make B1 a genuinely strong baseline (an AdEx
**fit directly to the timing observables**, not a nominal reduced model) so a win, if any, is meaningful.

### MAJOR-2 — With leave-out-cell data-blocked, E1's novelty over Nandi 2022 collapses (RISK #2 / #3)

`PRIOR_ART.md` §1C + §4 of the prereg: the verified all-active pool is **3 V1 Cux2 cells**
(483101699 / 486239338 / 486262299), and **one of them (486239338) is the M2 anchor cell**. The prereg's own
<5-cell gate (§4) therefore fires: **leave-out-cell is exploratory and cannot carry or sink E1.** The GO rule
rests on **leave-out-protocol-class on a single cell.**

But "fit on steps → predict ramp/noise, within one cell" is **what Nandi 2022 already did** (within-cell
step→noise generalization; `PRIOR_ART.md` §1A, Q3), and Nandi explicitly reports `time_to_first_spike` is
"captured particularly well" (prereg §6 concedes "a bare timing fit is not novel"). What E1 adds over Nandi is
then only: (i) explicit leakage control, (ii) the *ramp* class and a curve, (iii) the LIF/AdEx floor
comparison. That is **methodological hygiene, not a scientific advance** — and the one axis that *would* exceed
Nandi (cross-cell generalization of the timing fit) is **data-blocked at n=3**. E1's generalization claim is,
honestly, **data-blocked**. This is the core of RISK #2: amplitude/shape out of scope (M2 ceiling) + cross-
cell out of reach (3 cells) ⇒ the E1 timing claim is too narrow to justify a GA-fit run on its own.

### MAJOR-3 — Unit-of-analysis / pseudoreplication in the "decisively-powered" axis (RISK #5)

§4 calls leave-out-protocol-class "decisively testable" and §1 E1 defines the GO CI as a "**paired bootstrap
over held units**" = held **sweeps**. On the single decisive cell, bootstrapping over that cell's sweeps
treats repeated measurements of **one** cell as independent replicates. The resulting CI answers "does M3 beat
B1 on **this cell's** held sweeps," and is **anticonservative** for any claim about the cell *type*. The
scientific estimand a "generalization curve" implies is cell-level; the valid cell-level n on the decisive
axis is **1**. So the "CI-separated" headline is a within-one-cell, across-sweep statement — which compounds
BLOCKER-1 (the thing it can detect is also the low-bar thing). **Fix:** state the estimand explicitly as
single-cell/sweep-level, drop any "generalizes across cells of this type" language from E1, and treat the
cross-cell axis as what it is — data-blocked, not merely "exploratory."

### MAJOR-4 — E2 identifiability: the imported noise floor is a *count* CV, not a *timing* noise floor (RISK #4)

E2 is the experiment's real value, but the transfer has a validity bug. §1 E2 (OED bullet) imports
`BIO_COUNT_CV = 0.014` as the noise floor for a **timing-divergence** d′ search, and §1 E2 (identifiability
bullet) reuses the NI04 `residual d′ ≥ 3` rule. In NI02/NI04 the `0.014` is a **long-square spike-*count* CV**
(`exp_ni02…py:55`, `exp_ni04…py:55`), and `dprime()` divides by a *count* sigma (`exp_ni02…py:79`). The E2
observables are **timing** (`time_to_first_spike`, van Rossum). The correct biological noise floor for a
timing d′ is the **measured timing repeat σ** — which `M2_REANCHOR.md` shows is **σ_rec ≈ 28.4 ms** for
latency, computed on the FIT split only. Using a 1.4% count CV as the denominator for a timing divergence
would **vastly inflate** every timing d′ and spuriously declare conductances *identifiable*. The d′≥3 rule and
the NI04 "unidentifiable at residual d′≈1.1" precedent are sound **only** once the denominator is the timing
σ. **Fix (must pre-commit before freeze):** the E2 timing-d′ noise floor is the FIT-split timing repeat σ, not
`BIO_COUNT_CV`. State it explicitly; do not inherit `0.014` into the timing path.

Two secondary E2 points:
- **MINOR-4a (conformal under distribution shift).** The §1/§2 "split-conformal on the FIT split" gives a
  coverage *guarantee* only under exchangeability of calibration and test draws. Leave-out-protocol-class
  (step→ramp/noise) is a deliberate **distribution shift**, so the [0.85, 0.95] check is an **empirical**
  coverage test, not a conformal guarantee. The prereg mostly frames it as empirical coverage (OK), but the
  "split-conformal" label overstates it under the protocol-class axis. Relabel as "empirical held-out
  coverage of the equivalent-set interval"; keep conformal only for within-class (same-protocol held sweeps).
- **MINOR-4b (F2 is nearly untriggerable → E2 pass can also be low-bar).** F2 ("confidently-wrong" =
  *tight* interval, coverage ≪ nominal) is hard to hit precisely because σ_rec ≈ 28 ms forces **wide**
  intervals; wide, appropriately-uncertain intervals hit [0.85, 0.95] easily. So "E2 calibrated" risks being a
  near-foregone pass. This does **not** void E2 — the *per-conductance identifiable/degenerate verdict + the
  named resolving measurement (VC isolation, with its d′ advantage via NI03)* remains a genuine, citable
  measurement-spec result even in the all-degenerate case, which is exactly what Nandi's uncalibrated HOF does
  not provide. But the prereg should not sell "coverage passed" as the headline; the verdict + resolving-
  measurement map is the deliverable.

### MINOR-5 — GO-rule clause (b) "not worse than M2 on timing" is nearly free (RISK #5)

M2 was *selected* on timing (it reproduces nothing else — `M2_REANCHOR.md`), reaches only z ≈ 0.9, under-
fires ~40%, and carries a 28 ms latency noise band. "M3 not worse than M2 on timing" against a reference this
loose is almost automatic; the GO rule's only teeth are clause (a) (beat B1 CI-separated), which BLOCKER-1 and
MAJOR-3 already undercut. Not circular in the leakage sense (M2 is an external published reference, not
selected on the held split), so MINOR — but the "competitive with the published reference" framing should be
stated as the weak bar it is. Multiple-comparison exposure (van Rossum AND latency |z|, SPIKE-distance sign-
agreement, two held classes) is acceptable because the rule is a **conjunction** (conservative) with a pre-
committed primary metric; no correction needed, but note that latency |z| contributes ~nothing (BLOCKER-1).

### MINOR-6 — Citation path error for the leakage test

§2 and §7 (and `DESIGN.md` §10) cite `tests/test_snsr01_leakage.py`; the file is at
`experiments/EXP-SNSR/tests/test_snsr01_leakage.py`. Fix the path so the reused-fixture provenance resolves.

---

## IS E2-ALONE THE REAL VALUE? — YES

- **E1** (beat LIF/AdEx on held timing): low bar (BLOCKER-1), single-cell/sweep estimand (MAJOR-3), and
  near-duplicative of Nandi once cross-cell is data-blocked (MAJOR-2). Its most likely outcome is the
  pre-registered tie (F3). **Drop as a GO gate; keep B0/B1/M2 only as context for E2.**
- **E2** (calibrated per-conductance identifiability from timing + named resolving measurement, preserve-
  uncertainty equivalent set): **genuinely non-duplicative** vs Nandi's uncalibrated HOF (`PRIOR_ART.md` §1A
  "no per-conductance identifiability verdict"; Q3), cheap (reuses NI02/03/04 wholesale), and valid in the
  all-degenerate outcome. It does depend on a fitted M3 and the held-out timing responses, so it reuses the
  same (sound) leakage harness — but it **does not need E1's beat-the-baseline claim** to be the deliverable.
  With the MAJOR-4 noise-floor fix, E2 stands alone as the authorizable contribution.

---

## WORTH AUTHORIZING THE RUN? — recommendation

**CHANGES-REQUIRED, restructure to E2-primary.** Specifically, before any owner-gated run:

1. **Demote E1** from GO gate to supporting context; remove "M3 beats LIF/AdEx on timing" as a headline
   claim. If E1 is kept at all, make **B1 an AdEx fit *directly to the timing observables*** (the genuinely
   strong timing baseline), and state the estimand as single-cell/sweep-level (MAJOR-3). Fix the NI01
   "not-a-straw-baseline" justification — it cites a count-divergence number irrelevant to timing (BLOCKER-1).
2. **Promote E2 to the primary endpoint**, with the deliverable = the per-conductance identifiable/degenerate
   verdict + named resolving measurement, not "coverage passed."
3. **Fix the E2 timing-d′ noise floor**: use the FIT-split measured timing σ (≈28 ms for latency), **not**
   `BIO_COUNT_CV = 0.014` (MAJOR-4). Relabel the protocol-class coverage check as empirical, not conformal
   (MINOR-4a).
4. **Own the data-block**: leave-out-cell is not merely "exploratory," it is data-blocked at n=3 (one cell is
   the anchor); say so, and scope the generalization language accordingly (MAJOR-2/3). Fix the leakage-test
   path (MINOR-6).

**Fallback = NO-GO / P1 pause.** If the owner's bar for authorizing a NEURON GA-fit run is "a clearly-novel
*positive*," then even E2-primary is a thin, likely-"all-degenerate-but-calibrated" measurement-spec result on
a single cell with amplitude/shape out of scope and cross-cell data-blocked — in which case the disciplined
call is to **record the M2 somatic-amplitude/shape ceiling (`M2_REANCHOR.md`) plus this prereg as the honest
closure of the mammalian single-neuron leg, keep C3 alive as a persistent small track, and escalate to the
owner** the §5 question, now answered by this review: *the timing-only claim is too thin and the baseline too
weak to justify the run as headline E1; E2 is the only non-duplicative piece, and it is a narrow,
mostly-foregone identifiability verdict.* The §5 "single honest question" should be surfaced to the owner with
that recommendation attached — the prereg correctly refuses to pre-judge it, and this review supplies the
evidence to decide it.

**Do NOT rubber-stamp:** the #1 weak-LIF-baseline risk is confirmed and rooted in a misapplied NI01 metric;
the #2 thin-novelty risk is confirmed and compounded by the 3-cell data block. The experiment is only worth a
run if it is explicitly rebuilt around E2 with the noise-floor fix.

---

## PROVENANCE / HONESTY FOOTER

Review/analysis ONLY. **CPU. No build, no fit, no NEURON run, no scoring, no git commit** (director commits
this .md). All cited NI02/03/04 + SNSR modules were read and confirmed to exist with the cited functions /
constants; the EXP-NI01 d′ was inspected in source and found to be a count-based model-vs-model divergence
(the basis of BLOCKER-1). The "d′ 8–18" magnitude and the NI04 "residual d′≈1.1" value are prior-run stdout
not present in source and were not re-run (CPU/no-run rule); the *rules* behind them (`dprime`, `min_wrong >
3.0`) were verified in source. No numbers in this review were fabricated; where a claim could not be verified
statically it is marked as such.

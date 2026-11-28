# V-038 — Biological Synapse Identifiability vs Measurement Precision

**Date:** 2026-11-07 · **PRD:** v1.3 · **Evidence:** `biological_recording` (human)
**Data:** Allen Synaptic Physiology **medium** DB (10.36 GB) — single-trial per-pulse
amplitudes, 57 human temporal-cortex synapses, ~10–64 trials/freq, 12-pulse
trains at 10/20/50/100/200 Hz. (The small DB had only n≈5 summary stats.)

**Experiment:** `experiments/biological_neuron/exp_vf038_identifiability.py` —
train on {10, 20, 50} Hz induction (estimated from n subsampled trials), predict
HELD-OUT 100 Hz induction (ground truth = all-trial estimate). Models
fixed / single-TM / two-pool, unweighted vs SEM-weighted.

## 1 & 4 — held-out prediction vs #trials, and simpler-vs-chemical

| n trials/cond | fixed | single-TM | two-pool | winner |
|---|---|---|---|---|
| 2 | 0.397 | 0.304 | 0.311 | single-TM |
| 4 | 0.397 | 0.250 | 0.254 | single-TM |
| 8 | 0.397 | 0.229 | 0.236 | single-TM |
| 16 | 0.397 | **0.213** | 0.213 | single-TM |
| 32 | 0.397 | 0.246 | 0.246 | single-TM |

- **Chemistry beats the fixed baseline at every trial count** when the held-out
  condition is a *higher* frequency (100 Hz, strong depression) — the TM
  frequency-scaling is genuinely predictive there. This **refines EXP-VF01c**
  (which averaged over held-out frequencies *including* low ones where "predict
  no change" wins): **whether chemistry helps is held-out-condition-dependent**,
  and for extrapolating to stronger-driving conditions it clearly helps.
- **More trials improve prediction up to ~16, then plateau** (0.30 → 0.21). The
  plateau is a **residual model-error floor (~0.21)**, not pure measurement
  noise — i.e. *noise does not explain all the failure*; the single-timescale TM
  is an incomplete description.
- **Two-pool ≈ single-TM** throughout — the extra mechanism is still not justified.

## 2 — measurement-noise-aware (SEM-weighted) fitting

SEM-weighted single-TM held-out error: 0.308 / 0.253 / 0.231 / 0.206 / 0.224
(n = 2/4/8/16/32) — essentially the same as unweighted (0.304…0.246). **Noise-
aware weighting gave only a marginal benefit** here (the training conditions have
comparable precision, so reweighting changes little).

## 3 — parameter identifiability

Bootstrap single-TM fits, cross-synapse CV of fitted parameters:

| parameter | CV at n=4 | CV at n=32 | identifiable? |
|---|---|---|---|
| U (release probability) | 0.96 | **0.51** | yes — tightens with trials |
| τ_d (depression recovery) | 1.16 | 1.05 | **no — stays poorly constrained** |

**Release probability U is identifiable from multi-frequency induction; the
recovery timescale τ_d is NOT** — even at 32 trials it remains ambiguous, because
induction at 10–100 Hz does not strongly probe recovery. Identifying τ_d requires
**recovery-interval measurements** (variable inter-train delays), a different
protocol — not simply more trials or more frequencies.

## 5 — distinguishing biologically different synapses

Of synapse pairs with **similar** 50 Hz induction (|Δ| < 0.05), **70 / 112
(62.5%)** become **separable at 100 Hz** (|Δ| > 0.15). So **repeated recording
under an additional stimulation condition distinguishes synapses that a single
condition cannot** — a direct, measured demonstration of the identifiability
principle.

## What this means for reconstructing a synaptic state (the uploading question)

Identifying a biologically faithful synapse requires a **protocol**, not just
"a recording":

1. **Multiple stimulation frequencies** — to constrain the frequency-scaling and
   release probability U, and to distinguish synapses that look alike at one
   frequency (62.5% separable with a 2nd frequency).
2. **Recovery-interval measurements** — τ_d (depression recovery) is *not*
   identifiable from induction alone at any trial count; it needs variable
   post-train delays.
3. **~8–16 trials per condition** — precision improves identification up to a
   plateau; beyond ~16 trials the limit is model error, not noise.
4. **Acknowledge a residual model-error floor (~0.21)** — the single-timescale TM
   cannot be driven to zero held-out error by more data; some synaptic behaviour
   is unexplained by this model class (a target for richer, but justified,
   mechanism — not more parameters, since two-pool didn't help).

**Non-destructive caveat (precise).** Every requirement above is met *today*
only by invasive paired patch-clamp in slices. This establishes that **existing
non-destructive technologies cannot provide the comprehensive individual-synapse
characterization our *current* reconstruction approach requires** — it does
**not** establish that such measurement is *fundamentally* impossible
non-destructively. That distinction is an open long-term research question for
Project V, not a settled limit.

Caveats: 57 human synapses, all temporal cortex; induction-based metric;
deconvolved amplitudes (measured, not raw traces). `biological_recording`.

## V-039 — recovery-interval measurements identify τ_d (held-out)

V-038 left τ_d unidentified from induction. V-039
(`experiments/biological_neuron/exp_vf039_recovery_tau.py`) tests whether
recovery-interval data fixes that, against a **withheld** recovery delay —
188 → 180 human synapses with measured recovery at ≥3 delays (0.25–4 s @ 50 Hz).
Hold out the longest delay; fit TM with vs without the other recovery delays.

| fit | held-out recovery-delay error | τ_d cross-synapse CV |
|---|---|---|
| induction-only | 0.096 | 2.44 |
| **+ recovery-interval** | **0.074** | **1.25** |

**Finding:** recovery-interval observations **identify τ_d** — they roughly halve
its cross-synapse uncertainty (2.44 → 1.25) and improve held-out recovery
prediction (0.096 → 0.074). So the protocol τ_d needs is *variable post-train
delays*, not more frequencies/trials — confirming V-038's parameter-specific
diagnosis. (τ_d is still not *fully* pinned — CV 1.25 — so recovery data helps
but residual synapse heterogeneity remains.)

## V-040 — the residual floor is STRUCTURED, not noise

Before adding mechanism, diagnose the ~0.21 held-out floor
(`experiments/biological_neuron/exp_vf040_residual_diagnostics.py`, 57 human
synapses; fit {10,20,50} Hz, predict held-out 100 Hz):

| metric | value |
|---|---|
| median |residual| @100 Hz | 0.237 |
| signed bias (pred − meas) | +0.010 (no uniform bias) |
| |residual| by presynaptic type | ex 0.235 ≈ in 0.237 (type not the driver) |
| |residual| facilitating vs depressing | 0.238 vs 0.193 (facilitating harder) |
| corr(residual, measured depression) | **−0.31** |
| strongly-depressing synapses under-predicted | **77%** |

**Diagnosis:** the residual is **structured, not noise** — the single-timescale
TM **systematically under-predicts strong depression at high frequency** (it
doesn't deplete enough), and does worse on facilitating synapses. This
implicates a *specific, biologically-justified* mechanism gap — **release-site
saturation / finite vesicle pool / a fast-depression component** — rather than
arbitrary added parameters (two-pool, which only adds a slow timescale, did not
help — V-038). This is a concrete, hypothesis-driven lead for V-041, and it
confirms **noise does not explain all the failure**.

## V-041 — testing candidate mechanisms for V-040's structured residual

V-040 found the single-TM under-predicts strong high-frequency depression. V-041
(`experiments/biological_neuron/exp_vf041_saturating_release.py`) tested two
mechanisms against held-out human measurements, with controlled parameter
budgets + bootstrap uncertainty, and — crucially — whether each *explains* the
structured residual (removes it), not merely fits better.

**Correction (important):** the "saturating-release" model amp = 1−exp(−r/k) is
**compressive** — it pushes amplitudes toward a ceiling, making the amplitude
*ratio* **less** depressed, the OPPOSITE direction from the missing depression.
So it serves as a directional *control*. The depression-*increasing* candidate is
**activity-dependent receptor desensitization** (release × D, D decrements per
release and recovers with τ_des; nested, +2 params).

| model | params | held-out 100 Hz [95% CI] | corr(resid, depression) | in-sample strong under-pred |
|---|---|---|---|---|
| single-TM | 3 | 0.237 [0.14, 0.31] | −0.31 | 0.93 |
| saturating (control) | 4 | 0.227 [0.14, 0.29] | −0.32 | **0.97** (worse) |
| two-pool | 5 | 0.229 [0.13, 0.27] | −0.28 | — |
| **desensitizing** | 5 | **0.218 [0.14, 0.30]** | −0.29 | **0.83** (better) |

**Verdicts (honest):**
1. **Saturation — ELIMINATED and understood.** Compressive (wrong direction); its
   parameter k is driven to the no-effect boundary (median ~5.0), and in-sample it
   makes the strong-depression under-prediction *worse* (0.93 → 0.97). It cannot
   be the missing mechanism.
2. **Desensitization — directionally correct but INSUFFICIENT.** It reduces the
   in-sample under-prediction (0.93 → 0.83) and has the lowest held-out median,
   **but** the held-out 95% CIs fully overlap single-TM (not significant) and it
   only *partially* removes the structure (corr −0.31 → −0.29; still 83%
   under-predicted in-sample). It does **not fully explain** the gap.

**Scientific outcome:** one plausible mechanism eliminated (saturation, wrong
direction); one identified as the right direction but incomplete
(desensitization). The structured under-prediction of strong high-frequency
depression **remains largely unexplained**. Next (V-042): (a) a stronger /
better-identified depression-increasing mechanism, or combined release+
desensitization fit with more constraining data; (b) rule out a **high-frequency
measurement/deconvolution artifact** at 100 Hz (overlapping PSPs) as a
contributor before adding more biology — do not assume the gap is purely
mechanistic.

**Framing (preserved):** identifying — or rejecting — a parameter/mechanism from
these electrical measurements establishes identifiability *within the tested
model and conditions*. It does **not** establish recovery of the synapse's exact
molecular state. For mind uploading, "we can/can't constrain mechanism X from
protocol Y" is the result — not "we have/haven't captured the real synapse."

## V-042(a) — the 100 Hz under-prediction is NOT a measurement artifact

Before adding more biology, V-042 part (a)
(`experiments/biological_neuron/exp_vf042_measurement_check.py`) rules out a
high-frequency **deconvolution/overlap artifact** as the cause of V-040's 100 Hz
under-prediction. Hypothesis: at 100 Hz the PSPs overlap, so the deconvolution
that yields the primary per-pulse amplitude (`dec_amp`) might over-report
late-pulse depression — masquerading as extra "depression" the model can't fit.

The medium DB stores a **second, methodologically independent** per-pulse
amplitude: `fit_amp` (aisynphys template-fitted PSP). The artifact makes a sharp
prediction: if deconvolution inflates depression, the template fit should show
**less** depression, and the gap should **grow** with frequency. Tested on
matched same-(pulse,trial) samples (removes survivorship bias), induction ratio
mean(pulses 5–8)/pulse 1:

| clamp | 50 Hz dec / fit | 100 Hz dec / fit | matched paired gap (fit−dec) @100 Hz |
|---|---|---|---|
| **ic** (the mode V-040 fits) | 0.853 / 0.766 | 0.603 / **0.431** | **+0.010** (negligible, wrong sign for artifact) |

- At 100 Hz the **independent template fit shows at least as much depression**
  (0.431 ≤ 0.603) as deconvolution — if anything deconvolution *under*-reports
  it. The matched paired gap is ≈ +0.01, ~20× smaller than the ~0.21 residual and
  not robustly in the artifact direction.
- **QC sensitivity:** restricting to `qc_pass` sweeps at 100 Hz makes depression
  *deeper* (0.741 → 0.406), not shallower — opposite to artifact removal (n=5
  caveat).
- Mechanistically, `dec_amp` deconvolves with the synapse's own decay τ — it is
  the overlap-*correction* step, so the hypothesis is partly backwards.

**Verdict: artifact REJECTED (ic clamp).** Two independent estimators agree on
100 Hz depression magnitude; the structured residual is a **real feature of the
measured depression**, i.e. **mechanistic** (missing biology — e.g. V-041's
desensitization direction), not a deconvolution artifact.

*Caveat (preserved):* both estimators ultimately run on the same overlapping raw
traces, so a *common* bias shared by deconvolution AND template-fitting cannot be
excluded by this data alone — but a shared bias is far less likely than one
method being wrong, and the two agreeing is positive evidence the depression is
real. 200 Hz ic (dec pulse-0 missing) and vc high-freq are underpowered (n ≤ 12).

So V-042(b) — a better-constrained / combined depression-increasing mechanism —
is justified to treat the gap as mechanistic. The framing is unchanged:
constraining or rejecting mechanism X from protocol Y is the result, not recovery
of the synapse's molecular state.

## V-042(b) — combined release-depletion + desensitization is STILL insufficient

V-042(a) confirmed the 100 Hz residual is mechanistic. V-042(b)
(`experiments/biological_neuron/exp_vf042b_combined.py`) tests whether a
**combined / better-constrained** depression-increasing mechanism explains it.
Two new nested models (`projectv/synapses/stp_models.py`):
`rel_combined` (5p — TM release × a desensitization factor D driven down *in
proportion to transmitter released*, D ← D·(1−d·r), recovering with τ_des) and
`rel_combined_tied` (4p — τ_des tied to τ_d, removing the redundancy low-freq data
can't resolve). Both reduce to single-TM at d→0. Held-out 100 Hz (fit {10,20,50}
Hz; 57 human synapses; median |err| [95% CI]):

| model | params | held-out 100 Hz | paired Δ vs single-TM | corr(resid,depr) | explains? |
|---|---|---|---|---|---|
| single_tm | 3 | 0.237 [0.14,0.31] | — | −0.31 | — |
| desensitizing | 5 | 0.220 | −0.017 [−0.063,+0.052] | −0.29 | no |
| **combined_tied** | 4 | 0.238 | +0.001 [−0.017,+0.060] | −0.30 | **no** |
| **combined** | 5 | 0.239 | +0.001 [−0.040,+0.072] | −0.31 | **no** |
| two_pool | 5 | 0.229 | — | −0.28 | no |

**Verdict — rejected (within the tested family):** no candidate improves held-out
prediction (all paired CIs include 0) or removes the structure (corr-with-depression
barely moves; strong-depression under-prediction stays 0.73 vs the unbiased 0.5).
The **in-sample control is decisive**: fit *including* 100 Hz, single-TM still
under-predicts strong depression 93% of the time, combined 90% — i.e. the model
**form**, not just low-frequency identifiability, cannot represent the observed
strong depression. The coupling parameter d is poorly identified (CV ≈ 0.85–1.02).

**So both V-041 (fixed-fraction) and V-042(b) (release-dependent / jointly-tied)
desensitization formulations are insufficient.** The next candidate is a different
mechanism class — use-dependent release-probability dynamics, a multi-pool /
Ca-dependent recovery beyond this coupling. Framing unchanged: this establishes
identifiability (here, rejection) *within the tested models and conditions*, not
recovery of the synapse's molecular state.

## V-045 — fast-refractory & use-dependent-Pr mechanisms also insufficient

V-045 (`experiments/biological_neuron/exp_vf045_fast_depression.py`) tests two
mechanism classes *different* from desensitization, since the residual is that
amplitudes don't drop enough at HIGH frequency. New nested models
(`projectv/synapses/stp_models.py`): `rel_fast_refractory` (a FAST multiplicative
release-site refractoriness y, τ_r ≈ 10–50 ms — distinct from two_pool's additive
SLOW timescale; bites when ISI < τ_r) and `rel_use_dependent` (release probability
U itself declines with use, recovering with τ_u). Both reduce to single-TM at the
zero-limit (+unit tests; 14/14 synapse tests pass).

| model | params | held-out 100 Hz | paired Δ vs single-TM | in-sample strong under-pred |
|---|---|---|---|---|
| single_tm | 3 | 0.237 | — | 0.933 |
| fast_refractory | 5 | 0.243 | +0.006 [−0.049,+0.077] | **0.733** (best) |
| use_dependent | 5 | 0.232 | −0.005 [−0.070,+0.072] | 0.933 |
| desensitizing | 5 | 0.220 | −0.017 [−0.063,+0.062] | 0.833 |

**Verdict — both rejected on held-out** (paired CIs include 0; structure intact,
corr-with-depression −0.31 → −0.29). BUT **fast_refractory is the only model whose
*form* materially represents the strong high-frequency depression** — the in-sample
control (fit *including* 100 Hz) drops from 0.933 to **0.733** under-prediction (vs
~0.93 for the others). It is the most biophysically promising direction (τ_r median
≈ 20 ms), yet (a) it is **turned off by low-frequency data** (f fits to ~0 under the
{10,20,50} Hz fit → unidentifiable from low freq) and (b) it **still under-predicts
73% even in-sample** → insufficient.

**Consolidated synapse conclusion (V-040→V-045):** the structured high-frequency
depression residual is **not explained by any tested single-synapse mechanism** —
release-site saturation (wrong direction), slow two-pool, fixed/ release-dependent/
jointly-tied desensitization, fast refractoriness, or use-dependent release
probability. The limit is the **single-synapse model FORM shared across all these
families**, not low-frequency identifiability alone. fast_refractory is the best
partial representation and the most defensible next lead, but reaching the measured
strong depression likely needs either a mechanism outside this family (e.g.
Ca-dependent recovery dynamics) or data that identifies the fast component
(high-frequency-rich fitting). Framing unchanged: this constrains/rejects mechanisms
within the tested models + conditions, not recovery of molecular state.

## V-048 — calcium-dependent recovery (Dittman-Regehr) also rejected

V-048 (`experiments/biological_neuron/exp_vf048_calcium_recovery.py`) tests
calcium-dependent recovery as a *testable hypothesis*, not an assumed solution.
Two nested Dittman-Regehr-Stevens models (`rel_dittman`, `rel_dittman_slowed`;
recovery rate k_recov modulated by a Ca signal that builds with activity; reduce
to single-TM at ρ=0): the **standard** DRS form has Ca *accelerate* recovery →
*less* high-freq depression (the WRONG direction for the residual, included as a
directional control); the **slowed** counter-variant has Ca *slow* recovery → more
high-freq depression (the right direction).

| model | params | held-out 100 Hz | paired Δ vs single-TM | in-sample strong under-pred |
|---|---|---|---|---|
| single_tm | 3 | 0.237 | — | 0.933 |
| dittman (accelerate) | 5 | 0.237 | −0.001 [−0.073,+0.094] | 0.833 |
| dittman_slowed (slow) | 5 | 0.238 | +0.000 [−0.045,+0.072] | 0.867 |

**Verdict — rejected.** Neither variant is CI-separated from single-TM on held-out,
neither removes the structure (dittman_slowed corr −0.31→−0.30), and even in-sample
the form still under-predicts strong depression >83%. (The accelerating variant's
corr flips to +0.04 by *over*-correcting / sign-flipping, not by matching — not a
structure removal; it is not CI-separated.) The Ca parameters are **not identifiable
from low-frequency induction** (ρ CV 0.68–0.86, τ_ca CV 1.5–2.1, ρ medians near the
bound). Extends V-040→V-045: the single-synapse model **form** is the ceiling.

## Reproduce
```bash
.venv/bin/python experiments/biological_neuron/exp_vf038_identifiability.py
.venv/bin/python experiments/biological_neuron/exp_vf039_recovery_tau.py
.venv/bin/python experiments/biological_neuron/exp_vf040_residual_diagnostics.py
.venv/bin/python experiments/biological_neuron/exp_vf041_saturating_release.py
.venv/bin/python experiments/biological_neuron/exp_vf042_measurement_check.py
.venv/bin/python experiments/biological_neuron/exp_vf042b_combined.py
.venv/bin/python experiments/biological_neuron/exp_vf045_fast_depression.py
.venv/bin/python experiments/biological_neuron/exp_vf048_calcium_recovery.py
```

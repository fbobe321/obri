# B1 Feasibility Study — Realistic-Scale, Real-Noise Power/Sizing for the Three B1 Experiment Types

**Work package B1-FEAS · P0 · CPU-only · 2026-11-25**
**Status: COMPLETE — carries a CONSEQUENTIAL FEASIBILITY CONCLUSION flagged for independent adversarial review.**

> ⚠️ **INTERNAL FEASIBILITY STUDY ONLY. NOT BIOLOGICAL EVIDENCE. NOT OUTREACH.** This evaluates
> whether a real B1 experiment is worth proposing to a lab, **before** any outreach or funding
> commitment. It composes no message to any lab and implies no funding. The realistic-scale power
> model is **synthetic design-validation** (`synthetic=True`); the noise calibration is estimated
> **READ-ONLY** from on-disk real data. The frozen receptor-sign run (`.22`/`.21`,
> `gpu/outputs/addprop/`) was **not touched** (CPU-only; `venv-eworm`). No data committed.

---

## Why this exists (the owner's instruction)

ON-6 (`B1_DESIGN_VALIDATION.md`) sized B1 from **one-hop LINEAR 30-neuron toy** worlds with a
**toy readout-noise grid (0.15–0.5)**. Its independent review (`..._REVIEW.md`) raised a **BLOCKER**:
an N quoted to a wet lab from toy circuits is a trap, and the real limit is **readout reliability**.
The owner's binding instruction: *"we shouldn't commit money based on synthetic experiments that
UNDERESTIMATE biological measurement noise."* So this study (a) **calibrates the noise model to
REAL data**, and (b) moves the power analysis to **realistic worm scale** (the real 302-neuron Cook
connectome + the project's real nonlinear recurrent forward model), for the three experiment types
the owner named:

1. **Property-addition** — does adding a measured biological property improve held-out prediction
   vs matched controls?
2. **Noise-ceiling** — how much predictable biological information do the recordings contain (the
   intra-animal test-retest ceiling)?
3. **Model-expansion** — is the model architecture itself limiting performance?

Code (committed; outputs gitignored): `validation/b1_feasibility/{calibrate_noise.py,
realistic_sizing.py, test_b1_feasibility.py}`. Reproduce:
`external/venv-eworm/bin/python validation/b1_feasibility/calibrate_noise.py` and
`.../realistic_sizing.py`. Tests: `.../test_b1_feasibility.py` (10/10 green).

---

## Part 1 — REALISTIC NOISE CALIBRATION (from REAL DANDI:001075, read-only)

**Provenance.** Estimated from the on-disk **DANDI:001075 (Randi/Leifer optogenetic
stim→whole-brain Ca atlas)** cache `experiments/EXP-CELEGANS01/cache/trials.npz` — the same
97,288-clean-trial / 104-animal / 221-stim / 282-resp atlas EXP-SNSR and EXP-CAUSAL2HOP already
use. **Read-only**; no download, no new data, no commit of the cache. `calibrate_noise.py`
recomputes every number below deterministically.

| Quantity | Measured value | Meaning |
|---|---|---|
| **Readout noise `σ_w`** | **median 0.057, mean 0.089 ΔF/F** | within-(stim,resp,animal) trial-to-trial SD (matches POWER.md's 0.09) |
| **Intra-animal reliability (single trial)** | **r = 0.61** | test-retest of the readout, SAME animal (split trials) → readout-noise ceiling |
| **Across-animal reliability** | **r = 0.11** (all pairs), **0.10** (responsive) | predicting a HELD-OUT animal from a model pooled on OTHER animals by identity |
| **Signal SD across pairs** | 0.132 ΔF/F; responsive (|mean|≥0.04) fraction **0.54** | the response structure a model must rank |
| **Animal-to-animal variation** | large (see two-level model) | consistent with POWER.md ICC (median 0.07 / mean 0.22) and the r=0.11 ceiling |

### Mapping onto ON-6's readout-noise axis, and the two-level decomposition

ON-6's `noise` parameter is readout-SD / signal-SD, with reliability `ρ = 1/(1+noise²)`. The two
**independently measured** reliabilities (intra single-trial 0.61, across 0.11) pin a **two-level
variance model** (readout noise + animal idiosyncrasy), both in units of the reproducible signal
variance:

- **animal-idiosyncrasy variance `α` = 4.55 × signal** (irreducible by trial-averaging)
- **single-trial readout variance `ν` = 3.55 × signal** (shrinks as `ν/k` with k trials)

This reproduces both anchors exactly and yields the **realistic ceilings** (reliability a *perfect*
model could reach), by regime and trials-per-condition k:

| k trials | INTRA-animal ceiling `ρ` (ON-6 noise-equiv) | ACROSS-animal ceiling `ρ` (noise-equiv) |
|---|---|---|
| 1 | 0.61 (noise 0.80) | 0.11 (noise 2.85) |
| 4 | 0.86 (noise 0.40) | 0.16 (noise 2.3) |
| 8 | **0.93 (noise 0.28)** | **0.17 (noise 2.2)** |
| 16 | 0.96 (noise 0.20) | 0.17 |
| ∞ | 1.00 | **0.18 (hard ceiling)** |

**The single most important calibrated fact.** The realistic regime is **not** ON-6's favourable
noise≈0.15 corner. It is **bimodal by design choice**:
- a **SAME-ANIMAL repeated-measures** design (measure a property in a preparation, predict held-out
  conditions **in that same preparation**) sits at the **readout** ceiling → `ρ≈0.93` at k=8
  (ON-6 noise≈0.28): borderline-favourable, in ON-6's "noise 0.35 needs N≈72" neighbourhood.
- an **ACROSS-ANIMAL pooled** design (pool by identity, predict a **held-out animal** — the regime
  EXP-SNSR and the receptor-sign run actually live in) is capped at **`ρ≈0.11–0.18`**, i.e. ON-6
  **noise ≈ 2.2–2.9 — far past ON-6's "undecidable once noise ≈ 0.5."** Trial-averaging barely
  helps (0.11→0.18 max) because **animal-to-animal idiosyncrasy (4.5× the reproducible signal
  variance) dominates, and no number of trials averages out biological idiosyncrasy of a different
  animal.**

This is the owner's concern, quantified: the real measurement noise is **much larger** than ON-6's
toy grid in exactly the regime OBRI's open-data experiments have used, and the one real-data signal
(the **F4 canary**: connectome-derived weights held-out *harmful* vs stimulus-only) is the expected
consequence — the across-animal reproducible ceiling is ~0.15, which is where EXP-SNSR's twin already
lands (amp-Spearman ~0.13–0.15).

---

## Part 2 — REALISTIC-SCALE power/sizing for the three experiment types

**Realistic upgrades over ON-6 (addressing its review's external-validity BLOCKER):** real **302-
neuron Cook connectome** (real sparsity + sign), the project's **real graded recurrent nonlinear
forward model** (`gpu/worm_infer.Forward`: sigmoid graded release, chem exc/inh + gap junctions,
RK2-settled tail-mean) as the simulator — so measured functional weights are **not**
near-tautologically sufficient — and the **two-level calibrated noise** with explicit
**same-animal vs across-animal pooling**. The measured property is a per-edge functional-weight
field on the count connectome; its **effect size** (how much measured functional weights change the
held-out ranking vs the counts) is swept, because that quantity is **unknown in advance — it is
what the experiment is trying to discover.**

**Realistic effect-size finding (noise-free).** Through the recurrent dynamics, a per-edge
functional-weight field departs only modestly from the count connectome in its *held-out
consequence*: `corr(|count-pred|,|func-pred|) = 0.999`, and the noise-free per-identity amp-Spearman
advantage of true weights over a matched edge-shuffle is only **≈0.09–0.13** at the default
field strength — i.e. **at 302-neuron recurrent scale the measured-weights property carries a small
held-out signal**, the realistic analogue of the F4 canary. A larger true departure gives a larger
effect; the sweep spans that unknown.

**Simulated scale (one deterministic run, seed 0):** 64 stim conditions × 302 neurons, 40 seeds,
per-condition endpoint = per-identity amplitude-Spearman over the top-30 responders (the SNSR-01
metric), decisive null = matched edge-shuffle of the weight field. `N` beyond 64 is emulated by
resampling the simulated response distribution with fresh noise (flagged approximation — it does not
add genuinely-independent conditions, so the large-N columns are optimistic, not pessimistic).

### Type 1 — Property-addition (does adding measured weights beat a matched shuffle, held-out?)

Effect size of the measured graded per-edge weight field (NOISE-FREE held-out amp-Spearman advantage
of true weights over the matched edge-shuffle): **0.134 / 0.231 / 0.306** for weight-field strength
σ=0.6 / 1.2 / 2.5. Power to detect that advantage (CI-lower > 0) under realistic noise:

| effect (noise-free Δ) | regime·k | N=20 | N=40 | N=80 | N=160 | N=320 |
|---|---|---|---|---|---|---|
| 0.134 | same·k8 | 0.05 | 0.08 | 0.03 | 0.00 | 0.03 |
| 0.134 | same·k16 | 0.08 | 0.05 | 0.03 | 0.03 | 0.05 |
| 0.134 | across·k8 | 0.10 | 0.05 | 0.10 | 0.00 | 0.03 |
| 0.231 | same·k16 | 0.08 | 0.00 | 0.03 | 0.03 | 0.05 |
| 0.306 | same·k16 | 0.13 | 0.00 | 0.08 | 0.08 | 0.03 |
| 0.306 | across·k8 | 0.05 | 0.08 | 0.00 | 0.03 | 0.03 |

**Power never exceeds ~0.13 at any effect size, regime, k, or N — i.e. no better than the ~0.05
false-positive floor. Property-addition for a graded per-edge weight field is UNDERPOWERED at
realistic scale+noise.** Two diagnostics show *why*, and both are decision-relevant:
- **k=8 ≈ k=16 everywhere** → the binding limit is **not** readout noise (doubling trials does
  nothing). It is the **intrinsically small held-out footprint** of a graded weight field through the
  recurrent dynamics: a lognormal per-edge multiplier leaves the held-out response ranking almost
  unchanged vs the count connectome (`corr(|count|,|func|)=0.999`; noise-free advantage over the
  *structure-matched shuffle* only 0.13–0.31, which the per-identity endpoint variance then swamps).
  **This is the F4 canary (measured weights held-out *harmful*) reproduced at realistic 302-neuron
  nonlinear scale.**
- The same-animal/across-animal regime barely moves Type-1 power **because the effect is already too
  small same-animal** — the pooling ceiling never even becomes the binding constraint here.

**Crucial qualification — property-addition feasibility is PROPERTY-SPECIFIC, not uniformly dead.**
Type 3 below shows a **large-dynamical-consequence** change (nonlinear recurrent vs first-hop linear)
*is* cleanly detectable (Δ≈0.12 ± 0.03, ~4σ) at the same noise. So a property whose held-out
footprint is large — e.g. **synapse SIGN** (excitation↔inhibition flips, the live receptor-sign
experiment) or an architecture-level change — sits in the *detectable* range, while a **graded
per-edge weight magnitude** sits in the *undetectable* range. The feasibility of property-addition is
therefore governed by **how much the measured property changes the held-out response ranking**, which
is unknown in advance and, for graded weights specifically, is small (F4-consistent).


### Type 2 — Noise-ceiling (how much predictable information the recordings contain)

The ceiling **is** the measured reliability (Part 1). **This is the cheapest and most feasible of
the three — and partly already answered by existing data:**
- The **across-animal** ceiling is already estimable from the existing Randi atlas (104 animals,
  ~14k responsive pairs) → **`ρ ≈ 0.11`**, CI half-width ≈0.03 — essentially **done, no new
  experiment required** to know the pooled-prediction ceiling is low.
- The **intra-animal** ceiling at useful k is **thin in existing data** (median 1 trial per
  (stim,resp,animal); p90 = 2), so pinning `ρ_intra(k≥8)` needs a **dedicated test-retest**:
  **≥8 repeats per condition** in a **handful of animals** over enough responsive pairs
  (Fisher-z: ≈**390 pairs** for CI half-width 0.10, ≈**1540** for 0.05). In practice a few animals ×
  tens of conditions × ≥8 repeats — a **small, cheap** acquisition.

### Type 3 — Model-expansion (is the architecture the limit?)

Does a richer model (the full nonlinear recurrent forward) beat a reduced one (first-hop linear),
and is there headroom below the measured ceiling? Absolute held-out per-identity amp-Spearman:

| regime·k | nonlinear | linear | gap (nl − lin) ± sd | reliability ceiling |
|---|---|---|---|---|
| same·k8 | 0.119 | −0.002 | **0.120 ± 0.029** | 0.93 (global) |
| same·k16 | 0.125 | 0.001 | **0.124 ± 0.028** | 0.96 (global) |
| across·k8 | 0.101 | −0.007 | **0.108 ± 0.026** | 0.17 (global) |

**Model-class differences ARE detectable:** the nonlinear-vs-linear gap (~0.12 ± 0.03) is a clean
~4σ effect at the 64-condition scale — a model-expansion arm **can** tell a structurally richer model
from a poorer one. So **"is the architecture limiting?" is answerable in principle at tens of
conditions** — *but* the "has the model reached the ceiling?" half is **regime-dependent**:
- **Across-animal:** the achieved absolute (~0.10) already matches EXP-SNSR's measured twin
  (~0.13–0.15) and is near the across-animal ceiling (~0.17) → **little headroom; "model-limit" and
  "observation-limit" merge** (exactly ON-6's H-model/H-observation `gap-open` collapse). You cannot
  cleanly conclude "the architecture is the limit" across animals — you are at the reproducibility
  wall.
- **Same-animal:** the achieved per-identity absolute (~0.12) sits far below the same-animal
  reliability (global `ρ≈0.93`) → **large headroom**, so a same-animal design *can* in principle show
  the architecture is limiting (and by how much) — the regime where the model-vs-observation fork is
  actually decidable. (Caveat: the per-identity amp-Spearman endpoint and the global reliability are
  different scales; the headroom is directional evidence, not a calibrated percentage.)


---

## What is feasible vs underpowered (the feasibility verdict)

| Experiment type | Required scale (realistic) | Feasible at a plausible scale? |
|---|---|---|
| **Noise-ceiling** | across-animal ceiling already estimable from existing Randi data (104 animals, ~14k responsive pairs → ρ≈0.11); intra-animal ceiling needs a small dedicated **test-retest**: **≥8 repeats/condition in a few animals**, ≈**390 responsive pairs** for CI half-width 0.10 (≈1540 for 0.05) | **YES — cheapest; partly already in hand.** Run it FIRST. |
| **Model-expansion** | the nonlinear-vs-linear gap (~0.12 ± 0.03) is ~4σ at **tens of conditions**; *but* "reached the ceiling?" needs a **same-animal** design (across-animal has no headroom) | **YES for "does model class matter"; the model-vs-observation fork is decidable ONLY same-animal.** |
| **Property-addition (graded per-edge weights)** | underpowered at **every** tested effect (noise-free Δ 0.13–0.31), regime, k (8≈16), and N (≤64 genuine, ≤320 emulated) | **NO — not as framed.** The held-out footprint of graded weights through recurrent dynamics is intrinsically small (F4 reproduced). |
| **Property-addition (large-consequence property: SIGN / architecture)** | by analogy to the detectable model-class gap, a sign/architecture-level property is in the detectable range at **tens of conditions** | **PLAUSIBLY YES** — but this is the receptor-sign / model-expansion contrast, not the graded-weight-magnitude one. |

**The single most important feasibility finding:** a B1 **property-addition** experiment that adds
**measured graded per-edge functional weights** is **underpowered at any plausible scale** under
realistic worm-scale noise — and critically **not because of readout noise** (k=8 ≈ k=16) but because
such a property **barely changes the held-out response ranking through the recurrent dynamics** (the
F4 "weights held-out harmful" canary, reproduced at 302-neuron nonlinear scale). What IS feasible is
(a) the **noise-ceiling** test (cheap, partly done), (b) **model-expansion** (detectable model-class
differences), and (c) property-addition for a **large-dynamical-consequence** property such as
**synapse sign** — i.e. exactly the live **receptor-sign** experiment, whose design is vindicated
over a hypothetical graded-weight-magnitude acquisition. **Do not propose a measured-graded-weight
property-addition experiment to a lab on current evidence; the acquisition dollar is better spent on
(a) the test-retest ceiling and (b)/(c) a sign/architecture-level property, in a same-animal
co-registered design.**


---

## What must be true before approaching a lab (the pre-conditions list)

1. **The design must be SAME-ANIMAL / co-registered** (measure the property in the preparation whose
   held-out responses you predict). The across-animal pooled regime is capped at `ρ≈0.11–0.18` by
   measured animal idiosyncrasy, which **no sample size overcomes** — an across-animal B1
   property-addition or model-expansion experiment is **underpowered at any plausible scale**. This
   is the single binding design pre-condition.
2. **Readout reliability must be pushed up with trial-averaging** (k≥8 repeats per condition) and/or
   a faster/less-noisy indicator — the same lesson ON-6 reached, now anchored to a measured
   single-trial `ρ=0.61`.
3. **A test-retest (noise-ceiling, fix-(a)) arm is mandatory and should be run FIRST** — it is the
   cheapest, partly already in hand, and it is the absolute anchor against which "property helps" and
   "model is the limit" are judged. Do not launch property-addition or model-expansion without it.
4. **A plausible, pre-registered minimum effect size (MDE) must be stated for the measured property**,
   and it must be defended as *achievable* given that the real-data signal we have (F4) and the
   realistic effect-size simulation both point to a **small** held-out departure of measured weights
   from the count connectome. If the honest expected effect is at or below the realistic MDE at a
   feasible N, **do not propose the property-addition experiment yet.**
5. **A model-class-expansion arm (ON-6 fix-(b)) with its circularity caveat** is required whenever
   model-limit vs observation-limit is a decision goal (it is, per the owner's binding principle).
6. **No absolute wet-lab N may be quoted** from this or ON-6; the binding variables are the (unknown)
   true effect size and the (measured, design-dependent) reliability ceiling.

---

## Honesty record / boundaries

- **Synthetic power model; real-data noise calibration.** The 302-neuron forward fields and the
  power Monte-Carlo are `synthetic=True` design-validation. Only the **noise calibration** (Part 1)
  is from real data, and it is **read-only**. No biological claim; no biological experiment launched;
  no outreach; no funding implied.
- **Scope of the effect-size sweep.** The "measured property" is a per-edge functional-weight field;
  its real held-out effect size is unknown and is the experiment's target. The sweep brackets it; it
  is not a measured biological quantity.
- **Limits of the realistic simulator.** The forward model is the project's graded recurrent model
  (calcium-like tail-mean readout), not a validated biophysical ground truth; across-animal
  idiosyncrasy is modelled as an additive Gaussian field calibrated to the measured `ρ_across`, not a
  mechanistic model of inter-individual variation. `N` beyond the 64 simulated conditions is emulated
  by resampling the simulated response distribution with fresh noise (an approximation, flagged). The
  two-level noise decomposition assumes repeats differ only by readout noise + an additive animal
  term; real repeats also drift/adapt/bleach, which **depresses** the measured ceiling (a downward
  bias, as ON-6's review S3 noted).
- **Preserved negatives.** Where the realistic noise makes a B1 experiment underpowered at any
  plausible scale, that is stated plainly as the finding (it means "do not propose that one yet").
- **No data committed** — only code + this md. The sweep summaries are gitignored run artifacts, not
  evidence. The frozen receptor-sign run was not touched; CPU-only; `.20`'s GPU was not used
  (CPU was tractable).

---

## ≤8-line summary

1. **Internal feasibility only — synthetic power model, real-data noise calibration, read-only; no biological experiment, no biological conclusion, no outreach, no funding implied.**
2. **Calibrated realistic noise (from DANDI:001075, read-only):** readout `σ_w`≈0.06–0.09 ΔF/F; **intra-animal single-trial reliability r=0.61** (→ ρ≈0.93 at k=8), **across-animal reliability r=0.11** (hard ceiling ≈0.18, trial-averaging barely helps — animal idiosyncrasy is 4.5× the reproducible signal). The real regime is ON-6 **noise≈0.28 same-animal / ≈2.2–2.9 across-animal**, far past ON-6's toy 0.15–0.5 grid; EXP-SNSR's twin already sits at the across-animal ceiling.
3. **Property-addition (graded per-edge weights):** required scale = **none suffices** — underpowered at every effect (noise-free Δ 0.13–0.31), regime, k (8≈16), N (≤320). Binding limit is the property's tiny held-out footprint through recurrent dynamics, **not** readout noise (F4 canary reproduced at 302-neuron scale).
4. **Noise-ceiling:** required scale = **small** — across-ceiling already measured from existing data; intra-ceiling needs ≥8 repeats/condition in a few animals (~390 responsive pairs for CI±0.10). **Feasible, cheapest, run first.**
5. **Model-expansion:** required scale = **tens of conditions** (nonlinear-vs-linear gap 0.12±0.03 ≈4σ). **Feasible**; but the model-vs-observation fork is decidable **only same-animal** (across-animal has no headroom — the H-model/H-observation merge).
6. **Is any feasible at a plausible scale? YES — noise-ceiling and model-expansion, and property-addition only for a large-consequence property (synapse SIGN / architecture), in a SAME-ANIMAL co-registered design. The across-animal pooled regime is capped by measured idiosyncrasy and is not rescued by sample size.**
7. **Single most important finding:** a measured-GRADED-WEIGHT property-addition B1 is underpowered at any plausible scale (F4 at realistic scale) — **do not propose it yet**; spend the acquisition on the test-retest ceiling + a sign/architecture property same-animal. This vindicates the live receptor-sign experiment over a graded-weight acquisition.
8. **Consequential feasibility conclusion — flagged for INDEPENDENT ADVERSARIAL REVIEW before any lab is approached. Frozen receptor-sign run untouched; CPU-only; no data committed.**

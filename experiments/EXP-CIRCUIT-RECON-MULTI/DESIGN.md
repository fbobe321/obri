# EXP-CIRCUIT-RECON-MULTI — Defined Multi-Neuron Circuit Reconstruction (DESIGN)

**Workstream B3 (defined multi-neuron circuit reconstruction), the next reconstruction SCALE beyond
B1 single-neuron (`EXP-NEURON-RECON`) and B2 two-neuron synaptic transmission (`EXP-CIRCUIT-RECON`).**
Date: 2026-11-27.
**Status: DESIGN ONLY.** No model built, no fit run, no held-out error computed, no bulk download
(the 8.34 MB analyzed tables are already held + gitignored under `data/raw/stg_pyloric/`). Design →
independent DESIGN review → fit-script → script review → run. Director/owner-gated per the standing
consequential-result discipline.

**Governing docs:** `docs/RECON_DATA_SCOUT_2026-11-27.md` (why this dataset; the test it enables, honesty
invariants), `experiments/EXP-NEURON-RECON/` (B1 — the operating-point confound lesson),
`experiments/EXP-CIRCUIT-RECON/` (B2 — the near-tautology / genuine-extrapolation lesson),
`experiments/EXP-CIRCUIT-SUFFICIENCY/` (F2 — the SYNTHETIC connectome-sufficiency-for-function question
that this experiment makes BIOLOGICAL).

---

## 0. One-line thesis

> Take a **real, complete small circuit** — the crab (*Cancer borealis*) pyloric CPG — with simultaneously
> recorded identified-neuron spike timing (PD/LP/PY) across modulatory conditions, **withhold one neuron**,
> and test whether the **TEXTBOOK-FIXED pyloric wiring diagram** plus the *observed* state of the remaining
> neurons reconstructs the withheld neuron's phase/timing — **better than the stereotyped canonical rhythm
> (a population/condition-mean phase baseline) and a shuffled-connectome null**, within the circuit's own
> trial-to-trial reliability ceiling.

The endpoint is **held-out COLLECTIVE-DYNAMICS reconstruction** — does a complete, undisputed connectome
reconstruct the *prep- and condition-specific deviations* of a small circuit's collective rhythm, not just
its average? This is the **biological version of F2** (synthetic connectome-sufficiency-for-function), in a
system where the connectome is **not** the uncertainty (textbook-fixed) and the readout is identified
multi-neuron spike timing, not population calcium.

---

## 1. DISTINCTNESS (vs B1, B2, F2) — explicit

| | subject | "circuit"? | connectome role | readout |
|---|---|---|---|---|
| **B1 EXP-NEURON-RECON** | 1 neuron, intrinsic ephys | no | n/a | within-cell held-out-input Vm/spikes |
| **B2 EXP-CIRCUIT-RECON** | 1 synapse (pre→post) | one hop | n/a (single edge STP) | held-out-regime PSP train shape |
| **F2 EXP-CIRCUIT-SUFFICIENCY** | **synthetic** CPG/RNN | yes | **measured-fraction sweep** on SYNTHETIC truth | functional endpoints on synthetic circuits |
| **B3 (this)** | **real** 3-neuron pyloric CPG | **yes, complete small circuit** | **textbook-FIXED, population-canonical** | **held-out identified-neuron phase/timing** |

**Verdict: GENUINELY DISTINCT.** B1 = single-cell excitability; B2 = isolated-pair synaptic amplitude;
neither tests whether a *whole wiring diagram* reconstructs *multi-neuron collective dynamics*. F2 asked the
connectome-sufficiency question but on **synthetic** circuits with a measurement-budget sweep; B3 asks the
**real-biology** form where the wiring is textbook-certain and the only question is whether that fixed
diagram reconstructs the measured circuit's rhythm deviations. This is the first in-reach test of
"does the species-standard connectome reconstruct this animal's collective rhythm."

---

## 2. DATA INSPECTION (real counts — held tables, inspected 2026-11-27)

Source: Schneider, Cronin, Daur, Bucher, Nadim (2024) *eNeuro* 11(9) ENEURO.0167-24.2024, Zenodo
10.5281/zenodo.23765467, **CC-BY-4.0**. Held pilot = `Schneider2024_analyzed.zip` (8.34 MB, gitignored).
Primary table inspected with the project venv (`.venv/bin/python3`, pandas 2.3.3 / openpyxl 3.1.5):

**`data/analyzed/NetworkVariability_subset_fixedFrqs_20230221.xlsx`** — **336 rows × 29 columns**, one row
per **preparation × modulatory condition** at steady state.
- **Measured neurons: 3** — **PD, LP, PY** (extracellular, from `pdn`/`lvn`/`pyn` nerves). Per neuron, 8
  features: `bDuration, dutyCycle, latencyOn, latencyOff, phaseOn, phaseOff, spkPerBrst, spkfrqPerBrst`.
  Plus `CyclePeriod_s_`, `CycleFrq_Hz_`, `condi`, `set`.
- **Preparations: 53 base preps** (60 counting `_A/_B` within-prep replicate recordings), across **3 sets**
  (set1 n=128 rows, set2 n=58, set3 n=150) and **19 modulatory conditions** (`condi`).
- **Conditions per prep:** 25 preps recorded under 6 conditions, 18 under 3, 8 under 9, 2 under 2.
- **Phase convention (load-bearing):** **`phaseOn_PD ≡ 0` for every row** — PD burst onset is the phase
  reference (the AB/PD pacemaker defines phase 0). `phaseOff_PD` varies (0.127 ± 0.050). Phases are cycle
  fractions in ~[0, 1.2]. NaN fraction on phase columns is low: LP 5.4 %, PD 3.0 %, PY 3.9 %.
- **Canonical (grand-mean ± SD) phases** confirm the stereotyped triphasic order PD(0) → LP → PY:
  LP `phaseOn` 0.385 ± 0.107, LP `phaseOff` 0.605 ± 0.160, PY `phaseOn` 0.579 ± 0.155, PY `phaseOff`
  0.986 ± 0.076.

**Richest cohort — `set3`: 25 preps × 6 conditions = 150 rows**, a near-complete prep × condition matrix:
`n_intact, o_dec(entralized), p_Proc(tolin), q_Proc+CCAP, r_Proc+CCAP+RPCH, s_wash`. Only the `dec`
condition has scattered missing cells; intact/Proc/Proc+CCAP/Proc+CCAP+RPCH/wash are present for ~all 25
preps. **This is the PRIMARY cohort** (a true held-out-condition AND held-out-prep design). set1 (letters
`a–i`, a `10⁻⁸ Proc` series) and set2 (`j–m`, a `10⁻⁶ Proc` series) are pre-registered secondary tiers.

**Also present (not required for the phase test):** `spike_times_set3/` (12 prep folders, `.mat`+`.xlsx`
raw spike times — optional, for latency refinement only), `LP_SingleCellVariability_*.xlsx` (B1-adjacent,
excluded), `ExamplesInFigs.xlsx`. **Feasibility: YES on the 8.3 MB analyzed tables alone — no raw traces,
no GPU, no download.**

---

## 3. THE #1 DESIGN RISK — the pyloric rhythm is HIGHLY STEREOTYPED → avoid the canonical-phase tautology

The pyloric triphasic rhythm (PD→LP→PY) is textbook and its *mean* phase relationships are near-constant
(§2). A naive "predict PY phase from PD/LP phase + connectome" is **near-tautological**: the canonical phases
alone already pin the answer to ±0.1 cycle. This is the exact failure mode that turned **B1 into a scoped
negative** (the "own beats template" advantage was an *operating-point/excitability* artifact, not
reconstructed timing — `EXP-NEURON-RECON/CONTROL_RESULT.md`) and forced the **B2 rev2 redesign** (the
interpolation split was "maximally guaranteed"; only genuine **extrapolation beyond the connection's own
nearest raw measurement** was falsifiable — `EXP-CIRCUIT-RECON/DESIGN.md §REV2`). B3 must earn its claim
against the stereotyped mean, not reproduce it.

### 3a. Is there any non-trivial signal at all? (variance decomposition, measured)
For the target `phaseOn_PY` on set3 (N=140 complete rows), decomposing variance around the grand (canonical)
mean: **condition means explain 22 %**, **prep means explain 32 %** of the total variance. So **~a third to a
half of the phase variance is genuine prep/condition DEVIATION** from the canonical mean — real signal exists
to be reconstructed (the rhythm does shift with neuromodulator and across animals). A test that only recovers
the grand mean captures none of it.

### 3b. But is the deviation reconstructable from the *other neurons + wiring*? (cross-validated probe)
Leave-one-PREP-out cross-validated **linear** prediction of a withheld neuron's phase **from the OTHER
neurons' observed phases only** (set3), RMSE in cycle fraction:

| target | canonical GRAND-mean | canonical CONDITION-mean | from other neurons (LOPO-CV) |
|---|---|---|---|
| PY `phaseOn` | 0.162 | 0.142 | **0.108** |
| PY `phaseOff` | 0.099 | 0.088 | **0.082** |
| LP `phaseOn` | 0.119 | 0.103 | **0.074** |
| LP `phaseOff` | 0.163 | 0.126 | **0.095** |

So **information about the withheld neuron's deviation DOES live in the co-recorded neurons' phases** — an
unconstrained regression beats both canonical baselines. **This is simultaneously the opportunity and the
trap:** that regression is *not a connectome model*, it just reads the triphasic coupling. The design must
therefore make the connectome **earn** this margin specifically.

### 3c. The reliability ceiling makes the margin TIGHT (the honest problem)
Within-`(prep, condition)` repeat SD for `phaseOn_PY` ≈ **0.131** (55 cells with ≥2 recordings). The
best achievable CV RMSE above (0.108) is **already at/below the per-measurement reliability floor** → the
canonical→coupling margin (~0.03–0.05 cycle) sits **near the MDE**. Any claim must be pre-registered against
this floor; margins below it are **below detection**, not positives.

### 3d. How the design avoids the tautology (binding)
1. **Canonical-phase baselines are the primary bars** (grand-mean AND condition-mean of the withheld
   neuron). The connectome model must beat **both**, CI-separated and beyond the per-target MDE.
2. **Shuffled/static-connectome null is the decisive structural bar.** The textbook wiring must beat a
   phase model with the **same number of couplings but shuffled topology/signs** (and a random-permuted
   connectome). If the real diagram does not beat shuffled, the "reconstruction" is generic coupling, not
   *this connectome* — the direct analog of B1's population-template and B2's own-nearest-measurement bars.
3. **Unconstrained regression is the CEILING** (not a bar to beat): it bounds how much deviation is linearly
   recoverable at all; the connectome model is scored as the *fraction of that ceiling* the fixed wiring
   captures.
4. **The split targets DEVIATIONS, not the mean:** held-out **modulatory condition** and held-out
   **preparation** (§4) — the model must reconstruct how the withheld neuron re-phases under an unseen
   neuromodulator / in an unseen animal, which is exactly the prep/condition variance of §3a.

---

## 4. THE HELD-OUT TEST

### 4a. Target (withheld neuron)
Withhold one of **{LP, PY}** and reconstruct its `phaseOn` and `phaseOff` from the observed phases of the
remaining two neurons + the fixed wiring. (**PD is excluded as a primary withheld target**: `phaseOn_PD ≡ 0`
is the phase reference, so "predicting" it is degenerate; `phaseOff_PD` / PD duty cycle is a labeled
secondary target only.) Report **per withheld neuron, per phase feature** — holdout-per-claim, no aggregate
that hides a failing target.

### 4b. The fixed wiring (textbook pyloric connectome, population-canonical — FIXED, never fit)
- **AB⇄PD** electrical (gap-junction) pacemaker kernel → defines phase 0.
- **AB/PD → LP, PY** (and IC, VD) glutamatergic/cholinergic **inhibition**.
- **LP → PD, IC, VD** inhibition; **PY → LP** inhibition.
- IC and VD are **unmeasured** in this dataset → carried as **latent/unobserved** nodes (an explicit,
  flagged incompleteness of the readout, never silently absorbed).

### 4c. Splits (leakage-safe, pre-registered, frozen before any fit)
- **PRIMARY — held-out MODULATORY CONDITION (set3).** Leave-one-condition-out: train on 5 conditions
  (e.g. intact, dec, Proc, Proc+CCAP, wash), **predict the withheld neuron's phase under the 6th**
  (e.g. `Proc+CCAP+RPCH`); rotate the held-out condition. Tests reconstruction of the rhythm's shift under
  an **unseen neuromodulator combination**.
- **CO-PRIMARY — held-out PREPARATION (set3).** Leave-one-prep-out: train on 24 preps, predict the 25th
  across its conditions. Tests reconstruction of an **unseen animal's** rhythm.
- **HARDEST (secondary) — held-out prep × held-out condition** jointly.
- **Freeze:** explicit prep IDs, condition assignments, target neuron/feature, the fixed wiring adjacency +
  signs, and all normalization constants → `frozen_manifest.json` **before any fit**. The held
  condition/prep enters nothing in fitting, coupling-weight selection, normalization, or MDE calibration.

### 4d. Model class — what is FIXED vs what is FIT (honest, binding)
- **Connectome-constrained phase model (primary):** a phase-coupled relational model (Kuramoto-/phase-
  response-style, or a linear phase-consistency model) in which the **coupling TOPOLOGY and SIGNS are FIXED
  by the textbook wiring** (§4b). The only free parameters are a **small number of SHARED scalar coupling
  weights / phase-lags**, fit **across the training preps/conditions** — **NOT per-prep, NOT per-condition**
  (population-canonical, matching the connectome's own status). Given the observed phases of the remaining
  neurons under a held-out condition/prep, predict the withheld neuron's `phaseOn`/`phaseOff`.
  - **FIXED:** adjacency, synapse signs, gap-junction topology (the connectome); phase reference = PD.
  - **FIT (shared, few params):** coupling strengths / phase offsets, cycle-period scaling.
- **Honest framing:** the model is **given the rest of the circuit's observed state** → this is a
  *collective-consistency / state-completion* reconstruction ("given the circuit's state and its wiring,
  reconstruct the missing node"), **NOT ab-initio rhythm generation from wiring alone** (that needs measured
  intrinsic conductances + synaptic strengths, absent here). State this sharply in any result — it bounds
  the claim and is exactly where the Prinz/Marder degeneracy bites.
- **Secondary model (flagged):** a connectome-constrained minimal dynamical/relaxation-oscillator variant,
  reported only as context, never the headline; model class frozen a priori.

### 4e. Baselines / nulls (mandatory; scored on the identical held-out target, same pipeline/budget)
1. **Canonical GRAND-mean phase** — predict the training-set grand-mean phase of the withheld neuron. The
   "stereotyped rhythm only" floor.
2. **Canonical CONDITION-mean phase** — predict the training condition's mean phase (captures the average
   neuromodulatory shift but no prep/collective structure). **The decisive canonical bar.**
3. **★ Shuffled/static-connectome null** — the same phase model with **shuffled topology/signs** (and a
   permuted-adjacency variant). Isolates whether the **real** wiring, not generic coupling, carries payoff.
4. **Unconstrained linear regression from the other neurons' phases** — the **CEILING** (how much deviation
   is linearly recoverable at all; §3b). Reported as ceiling, not a bar.
- **Pre-registered success bar:** connectome-constrained model beats **(1) grand-mean, (2) condition-mean,
  AND (3) shuffled-connectome null**, CI-separated and beyond MDE, and is reported as a fraction of the (4)
  ceiling. Beating only (1) is NOT sufficient (that is the tautology).

### 4f. Metric
- **Primary:** RMSE (cycle fraction) of the withheld neuron's `phaseOn` and `phaseOff`, per target, with
  wrap-aware handling for `phaseOff_PY` (near 1.0). Report Pearson *r* of predicted-vs-measured across
  preps/conditions as secondary.
- **Secondary features (reported, not optimized):** burst duration, duty cycle, latency, cycle period.

### 4g. Pre-registered per-target MDE / power (computed BEFORE any model score is read)
- **Reliability ceiling / MDE** from the within-`(prep, condition)` **repeat structure** (the `_A/_B` and
  `I/II` replicate recordings; `phaseOn_PY` repeat SD ≈ 0.131, §3c): bootstrap the within-condition
  reliability of each phase target to set (i) the **prediction ceiling** (no model beats the circuit's own
  trial-to-trial reliability) and (ii) the **minimum detectable RMSE gap** vs each baseline.
  **Below-detection** (|RMSE_connectome − RMSE_baseline| < MDE) is a **distinct pre-registered bin**, not
  "no effect."
- **Cross-unit power:** aggregate the per-(prep,condition) paired Δ with a **prep-grouped cluster bootstrap**
  95 % CI (group by prep, not by row, to respect `_A/_B` co-recording). set3's 25 preps × 6 conditions give
  a real paired test; the tight reliability floor (§3c) means **power is the binding constraint** — pre-
  register that an underpowered/below-MDE outcome is reported as such.

---

## 5. PRIOR-ART GATE — REPRODUCE-FIRST (oscillator method) + MODIFY (connectome-sufficiency framing)

- **Pyloric phase/oscillator modeling is textbook** — Marder & Bucher reviews; **Prinz, Bucher & Marder 2004**
  (*Nat Neurosci*, **degeneracy**: many conductance/synaptic configurations → the same rhythm); phase-coupled
  / relational models of the pyloric rhythm (Hooper; Mamiya & Nadim; Soto-Treviño et al.). Fitting a
  phase-coupled oscillator to pyloric phases is **REPRODUCE** (claim no method novelty).
- **Schneider et al. 2024 itself** analyzes **this dataset's** phase variability under neuropeptide
  comodulation. The prior-art step **must confirm** (before build) that Schneider 2024 does **not** already
  frame a held-out **connectome-sufficiency reconstruction** with a **shuffled-connectome null** and
  canonical-phase bars — it characterizes variability; B3's distinct claim is the *held-out reconstruction
  test of that variability from the fixed wiring*.
- **Distinct (MODIFY) contribution:** **connectome-sufficiency for held-out COLLECTIVE-DYNAMICS
  reconstruction beyond the canonical rhythm** — does the fixed, shared textbook wiring reconstruct
  prep/condition-specific phase deviations better than canonical and a shuffled null, within the reliability
  ceiling. This is the **biological F2** (F2 asked it on synthetic circuits).
- **Verdict:** **REPRODUCE-FIRST** (phase-oscillator method) **+ MODIFY** (connectome-sufficiency-vs-canonical
  held-out framing). Not GO (bare phase-fit duplicates the literature), not BLOCK (angle new, data open +
  held), not DATA-REQUIRED (tables in hand). **Mandatory ORKB prior-art pass must re-confirm before build.**

### Honest prior (what we expect, pre-committed — grounded in §3 numbers + Prinz/Marder + OBRI convergence)
**LIKELY BOUNDED-TO-NEGATIVE for connectome-sufficiency.** The canonical rhythm (the triphasic *mean*) is
trivially reconstructable (textbook). Real prep/condition deviation signal exists (§3a, ~⅓–½ of variance)
and is partly linearly recoverable from co-phases (§3b), **but**: (i) that margin sits **near the reliability
floor** (§3c) → tight MDE; (ii) a **shared, population-canonical** wiring with no per-prep parameters likely
cannot set the *individual* deviation — which, per **Prinz/Marder degeneracy**, requires measured intrinsic
conductances + synaptic strengths that the diagram does **not** contain. So the fixed connectome is expected
to **reconstruct the canonical rhythm but tie the condition-mean baseline and/or fail to beat the shuffled
null on the prep/condition deviations** — the biological restatement of OBRI's convergent **anatomy→function
binding gap** (CAUSAL-TWIN, digital-worm, EXP-WORM negatives; F2). **A bounded positive** (the textbook
coupling propagates the observed circuit state to the withheld node beyond canonical + shuffled, within MDE)
**is also pre-registered and would be a genuine, scoped result.** Both outcomes are informative.

---

## 6. HONEST SCOPE (binding)

- **Phase/TIMING of 3 identified extracellular neurons (PD/LP/PY)** — **not** full intracellular voltage of
  every cell, and IC/VD (in the wiring) are **unmeasured latents**. The "circuit" readout is the 3 measured
  neurons' spike timing/phase.
- **Population-canonical textbook wiring**, shared across preps — **not** per-animal measured connectivity →
  **individual-specific wiring stays at the scoreboard's 0 %**; B3 tests "does the species-standard diagram
  reconstruct this animal's rhythm," never individual connectome identification.
- **The model is given the remaining circuit's observed state** → a **collective-consistency / missing-node
  reconstruction**, NOT ab-initio rhythm generation from wiring alone (which needs measured intrinsics).
- **Crustacean STG only** — no transfer to C. elegans or mammal (per the whole-body standing caveat).
- **Reconstruction ≠ function ≠ whole-system ≠ identity/consciousness.** `[bio-measured]` phase targets vs
  model-derived predictions; graded [ESTABLISHED]/[SUGGESTED]/[HYPOTHESIZED]; no simulation promoted to
  reconstruction; **no "proved"; preserve the scoped negative.**
- **Resource:** CPU-only, light — phase-model fit over ≤150 rows × a few shared params is seconds of
  `scipy.optimize`; table read is trivial. **No GPU, no bulk download, no agents, bounded ≈30–35 min.**

---

## 7. WHAT MUST PASS INDEPENDENT DESIGN REVIEW BEFORE BUILD

1. **Non-triviality sign-off:** the canonical GRAND-mean **and** CONDITION-mean baselines **and** the
   **shuffled-connectome null** are all mandatory bars; beating the grand mean alone is explicitly
   insufficient (the §3 tautology). The split targets DEVIATIONS (held-out condition/prep), not the mean.
2. **Model honesty:** confirm the connectome fixes topology+signs and fits only a **few shared** coupling
   params (not per-prep); confirm the "given the rest of the circuit's state" framing is stated as
   collective-consistency, not ab-initio generation; PD-as-reference handled (PD excluded as primary target).
3. **Leakage + holdout-per-claim frozen:** per-target frozen manifest (prep IDs, condition assignment,
   wiring adjacency/signs, normalization) committed **before** any fit; held condition/prep touches nothing
   in fit/selection/normalization/MDE.
4. **MDE provenance:** per-target MDE + reliability ceiling computed from within-(prep,condition) repeats
   **before** any model score is read; below-detection is a distinct bin; cross-unit CI is **prep-grouped**
   cluster bootstrap. Reviewer confirms the margin is plausibly above MDE for at least the strongest target,
   or the experiment is pre-labeled power-limited.
5. **Prior-art re-confirmation:** ORKB pass confirms Schneider 2024 + Prinz/Marder + pyloric phase-model
   literature do not already report this held-out connectome-sufficiency test with a shuffled null; downgrade
   to pure REPRODUCE and re-scope if they do.
6. **Scope boundaries stated; the scoped negative pre-registered** (§5 honest prior, §6).
7. **Distinctness sign-off:** reviewer confirms B3 is genuinely distinct from B1 (single-cell), B2
   (single-edge), and F2 (synthetic) — real multi-neuron collective-dynamics reconstruction from a fixed
   biological connectome.

On GO: build the fit script → independent **script** review → run → adversarial result review before any
ORKB claim or promotion.

---

## 8. Provenance / honesty footer

Design only. **No model built, no fit run, no held-out error computed, no bulk download, no promotion.**
Data counts in §2–§3 were computed **2026-11-27** on the held `Schneider2024_analyzed.zip`
(`NetworkVariability_subset_fixedFrqs_20230221.xlsx`, 336 rows) with the project venv (pandas 2.3.3,
openpyxl 3.1.5); the data remain gitignored (`data/raw/`). Boundaries held: reconstruction ≠ function ≠
whole-system ≠ identity/consciousness; phase/timing of 3 identified neurons only; population-canonical
(not individual) wiring; IC/VD carried as unobserved latents; `[bio-measured]` targets vs model-derived
predictions; preserve negatives; distinguish REPRODUCE (phase-oscillator method) from the MODIFY
contribution (connectome-sufficiency-vs-canonical held-out reconstruction — the biological F2). A **bounded
or scoped-negative result is a valid, pre-registered outcome** and the pre-committed expectation (§5).

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

## REV2 (2026-11-27) — design review GO + required pre-registration fix (no method/data change)
Independent review verified every design number reproduces on the real set3 data (cond-means 22.3% / prep-means 31.8% of phaseOn_PY variance; §3b LOPO-CV table ±0.001). Non-triviality logic SOUND (shuffled-connectome null = decisive structural bar; condition-mean guards the canonical rhythm; unconstrained regression correctly demoted to CEILING). Model honesty/leakage SOUND. ONE required fix:
- **FLAW:** the named PRIMARY split leave-one-CONDITION-out CANNOT run its decisive bar — with the held-out condition absent from training, condition-mean collapses onto grand-mean (verified: both RMSE=0.170 under LOCO vs ceiling 0.108). So the "beat condition-mean" guard does not exist there; the test degrades to beat-grand-mean+shuffled (weaker, more tautology-prone). The conjunction guard is intact ONLY on leave-one-PREP-out.
- **FIX (pre-registration, binding):** (1) **leave-one-PREP-out is the PRIMARY split** for the "beat condition-mean AND shuffled-null" claim (condition-mean well-defined; cluster-bootstrap shows CI-separable headroom: phaseOn_PY ceiling−condmean Δ+0.041 CI[+0.021,+0.065], phaseOn_LP +0.034, phaseOff_LP +0.037). (2) **leave-one-CONDITION-out = SECONDARY "unseen-neuromodulator generalization" probe**, judged vs grand-mean + shuffled-null ONLY (explicitly note condition-mean≡grand-mean there; 6 folds coarse). (3) Freeze the **inconclusive band = aggregate prep-grouped cluster-bootstrap CI (~±0.02)**; any positive is **aggregate-only, below per-(prep,condition) detection** (B2-style). (4) **Pre-label phaseOff_PY UNDERPOWERED** (Δ+0.009 CI crosses 0); **phaseOn_PY = strongest/clearest primary target**. (5) The reliability floor (≈0.131) is a **set1-derived proxy** (set2/set3 have ZERO within-(prep,condition) repeats) — label as such.
- Logged non-blocking concern: with only 3 measured nodes, the shuffled-null's discriminability is limited (small shuffle space → "real beats shuffled" may partly re-confirm textbook order) — mitigated by the condition-mean conjunction (another reason the prep-out-primary fix matters).
**Status: GO to build the fit script with this frozen pre-registration → script review → run → adversarial result review. Mandatory prior-art re-confirm (Schneider 2024 doesn't report this held-out test) before promotion.**

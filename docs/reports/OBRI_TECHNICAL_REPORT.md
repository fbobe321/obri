# OBRI: What Connectome Structure Does and Does Not Buy — A Falsifiable Characterization, with Methods, Benchmarks, and Preserved Negatives

**Preprint-style internal technical report** · OBRI (Open Brain Reconstruction Initiative), "Project V" ·
**PRD:** v2.2 Program C (P0), milestone M3 · **Date:** 2026-11-15 (updated)

> **Status and standing.** This is an internal, preprint-style technical report prepared as the
> §12 approval-package technical-report component. **It is a local preparation deliverable: nothing
> here is published, submitted, or peer-reviewed, and it awaits user review before any launch.**
> This version (2026-11-15) was **updated to incorporate the synthetic-science "EPG arc" and the
> cross-cutting "what-wiring-buys" thesis** (`docs/research/META_WHAT_WIRING_BUYS.md`) that postdate
> the first draft (committed 42d8f55); the thesis is now the headline framing. Every quantitative
> claim below is traced to a committed experiment artifact (experiment ID + file); the authoritative
> living record is [`docs/SCOREBOARD.md`](../SCOREBOARD.md). Where this report and the scoreboard
> differ, the scoreboard governs. **The prior public-claim review predates these changes; a fresh
> public-claim review is required before any external release.**

> **What OBRI does not claim.** OBRI has **not** reconstructed a brain, achieved mind uploading,
> preserved consciousness, reconstructed any individual's memories, cognition or identity, nor
> emulated a complete brain, and it makes **no** such claim. It has not "solved learning." It does
> **not** claim that the connectome predicts neural activity better than simple baselines — it
> repeatedly does **not** (§2, §4). All mechanistic (E3) results in this report are **synthetic**
> (known-truth models); all biological results are held-out **prediction** — frequently
> summary-level — not mechanistic validation. Negative results are reported as prominently as
> positive ones; they are often the point. The central thesis (§2) is stated as a **falsifiable
> hypothesis with explicit generality limits, not an established law.**

---

## 1. Abstract

**Motivation.** A central, testable question in computational neuroscience is what a measured
*connectome* actually buys you: given a circuit's wiring diagram, which aspects of its function are
determined, and how do we tell a genuine wiring-derived prediction apart from one a generic model of
the same architecture class could have made? OBRI pursues this on the *Drosophila* connectome and on
biologically-grounded synaptic plasticity, with an explicit discipline of separating what the
**specific** wiring contributes from what the **architecture class** or a simple baseline already
provides.

**Architecture and datasets.** We reproduce a published whole-brain *Drosophila* leaky-integrate-
and-fire (LIF) simulation (Shiu et al. 2024; 127,400 neurons, 14.69 M edges) and build spiking
mushroom-body (MB) and central-complex (CX) sub-circuits on the real FlyWire/Shiu wiring. On the MB,
a single **unified, local, dopamine-gated three-factor plasticity rule** changes the circuit's own
synapses with no global backpropagation. Reference plasticity biology is drawn from four published
studies (Davidson 2023, Stahl 2022, Handler 2019, Yamada 2024); for all four, raw/source data are
publicly non-retrievable, so every biological-plasticity claim here is **summary-level**. Independent
held-out biological data come from public DANDI recordings (fly EPG calcium 000289; fly calcium
000727 / 001869; human Patch-seq 000023; human organoid 001850).

**Evaluation methods.** All tasks are scored on three independent levels that are **never collapsed**
into one number — **E1 output / E2 functional / E3 mechanistic** — with null predictors, simple
baselines, uncertainty (multiple seeds/conditions, bootstrap CIs), and a five-level evidence taxonomy
(§5.4). Crucially, the default null is not only a **scramble** of the wiring but, wherever a fair one
exists, a **competent generic model of the matched architecture class** (§2). The OBRI Reconstruction
Challenge (OBRI-RC) packages these as a versioned benchmark with a downloadable local evaluator (no
hosted blind leaderboard). Independent adversarial review is applied to the load-bearing results.

**Principal finding (the headline).** OBRI's central, falsifiable contribution is a **three-axis
characterization of what the connectome buys** (§2): the specific wiring determines a circuit's
(A) **anatomical routing/localization** and (B) **architecture class / dynamical regime** — in both,
the real wiring beats structure-destroying scrambles (FLY12; NSE02/04). But on axis (C) — the
**predictive or capacity value of the *specific* wiring over a competent generic of the matched
class** — across **every** OBRI test where a fair competent generic was actually run, the specific
wiring confers **no advantage and is sometimes worse**: **8 SUPPORTS, 0 counters**. A generic leaky
integrator beats the FlyWire ring attractor at path integration by **+40°** (SYNTH-EPG3); a generic
low-pass of the cue beats connectome routing on real EPG data (NEWDATA02) and in silico
(SYNTH-EPG/EPG2); a competent matched-class MB generic **ties** the real MB wiring on every
wiring-using plasticity phenomenon (PL18). This is a **working hypothesis bounded to fly CX+MB,
synthetic-heavy, not a law.**

**Supporting results.** (i) The unified local rule reproduces several published *summary-level*
dopamine-dependent plasticity effects (Davidson split, Yamada held-out PPR direction, Handler
across-zero timing reversal) composed in one rule without regression — but PL03/PL08/PL09 are
**single-synapse** tests (no network wiring), so their biology-looking content is a property of the
**synapse model + rule + an encoded sign**, not a connectome prediction (PL18). (ii) On real MB
wiring the circuit **acquires and retains** an odor association via its own local rule, with no
intrinsic forgetting (PL04) — and a competent generic ties it (PL18). (iii) The **real-data
validation fails**: the *frozen* rule does **not** reproduce Stahl's compartment-graded ACh-release
gradient zero-shot — an **independently confirmed genuine negative** (BV01). (iv) The connectome
reproduces unfitted structural signatures (the EPG ring attractor; sensory-entry routing) and sets
the firing regime by structure not size (NSE02/04) — all axis-A/B results, not activity prediction.

**Critical limitations.** No mechanistic (E3) result is biological; the decisive MB-plasticity
measurements remain public-data-blocked; there is **no reliable held-out prediction of real fly-brain
activity at whole-network scale, and no case where the specific wiring out-predicts a competent
generic on held-out biology**; the thesis rests on ~2 fly circuit families and several in-silico
constructs; and a specific modeling conflation (EM contact count sets *both* the readout weight *and*
the plasticity-sign proxy) is the diagnosed root cause of the real-data failure (BV01/PL13/PL14).

---

## 2. What connectome structure does and does not buy (OBRI's central thesis)

This section states OBRI's load-bearing scientific claim as a **precise, falsifiable hypothesis**. It
is a cross-cutting synthesis over committed artifacts (`docs/research/META_WHAT_WIRING_BUYS.md`); it
introduces no new experiment and is itself **meta-analysis / hypothesis generation, not an
established result or a law.**

### 2.1 The thesis (precise and falsifiable)

> **OBRI "what-wiring-buys" thesis.** Connectome structure determines a circuit's **computational
> architecture class** (axis B) and its **anatomical routing / localization** (axis A). But the
> **specific** synaptic wiring does **not** — in OBRI's tests to date — confer **predictive or
> capacity value for activity over a *competent generic model of the matched architecture class***
> (axis C). Where a generic member of the correct class is available and competent, it **equals or
> beats** the specific connectome instantiation; sometimes the specific wiring is strictly **worse**
> (it adds geometric/structural distortion).

### 2.2 The three axes (conflating them is the error to avoid)

| axis | question | the relevant null / alternative | OBRI verdict |
|---|---|---|---|
| **A — routing / localization** | *Where* does signal go? which region/compartment? | a **scramble** of the wiring (destroys topology) | **specific wiring MATTERS** (FLY12) |
| **B — architecture class / regime** | *Which class* of dynamics does the circuit implement (ring attractor? near-critical ignition? sparse-coding memory)? | a **degree + E/I-preserving summary-stat scramble** | **higher-order structure MATTERS** (NSE02/04) |
| **C — predictive value of the SPECIFIC wiring over a competent generic of the matched class** | Given the right class, does *this* wiring beat a *generic competent* member of that class? | a **competent generic of the matched class** (low-pass; uniform integrator; ideal-uniform code; matched-class MB) — **NOT a scramble** | **specific wiring adds NO value, sometimes worse** |

**The crucial distinction.** "Beats a **scramble / degree null**" is an **axis-A/B** statement (the
real wiring carries more than random placement — true all over OBRI). "Beats a **competent generic of
the matched class**" is the **axis-C** statement (and is the one that repeatedly **fails**). Most OBRI
circuits **beat scrambles but lose to competent generics.** That gap *is* the thesis. A
"connectome beats scramble" result (FLY12, NSE04, NEWDATA01) is an axis-A/B claim and **must not** be
written as "the connectome predicts activity."

### 2.3 The falsifier

> The axis-C claim **breaks** if, on a **held-out biological activity or capacity** measurement, the
> **specific** connectome wiring **beats a competent generic model of the correct architecture class**
> (not merely a scramble/degree null), with a paired CI excluding 0, on a task where the generic is a
> fair competitor. **No OBRI result currently does this.** Conversely, a pre-registered competent-
> generic null that **ties-or-loses** to the real wiring further confirms the axis-C claim.

### 2.4 Per-result classification (axis C: 8 SUPPORTS, 0 counters)

Classification is **relative to axis C** unless the result is an axis-A/B boundary stone.

| result | the decisive number | axis | verdict |
|---|---|---|---|
| **SYNTH-EPG3** (path integration, in-silico) | generic leaky integrator **4.6°** vs connectome ring attractor **44.6°** darkness MAE (connectome−generic **+40.0°** CI[32.3, 48.6]); specific layout **worse than a shuffle of its own gains** (scrambled 25° < real 44.6°) | C | **SUPPORTS (strong)** |
| **NEWDATA02** (recurrent cue-tracking, real data) | real recurrent **84.2°** ties feedforward **84.3°** (+0.2) & scrambled-recurrence **84.9°** (+0.7); loses to raw cue **67.2°** (−16.9 [−27.3, −6.6]) and generic low-pass **60.4°** | C | **SUPPORTS** |
| **SYNTH-EPG2** (routing fidelity, in-silico) | faithfully-extracted connectome **62°** (full 360° compass) still loses to generic low-pass **19°** in its own world; "no regime where connectome routing out-predicts temporal smoothing of the cue" | C | **SUPPORTS** |
| **SYNTH-EPG** (capability L0, in-silico) | the L0 "win" (connectome +56–63 vs cue baselines) was **propped up by a compressed extraction artifact** and **dissolved** once EPG2 fixed the extraction; against a faithful compass connectome **76.2** loses to raw **63.8**, low-pass **19.2** | C | **SUPPORTS** (its apparent win was an artifact — see §4.5) |
| **NSE03** (memory capacity) | connectome-structured code **1.77×** (sub-linear) vs **ideal-uniform 4.49×** (~linear); pure replication **1.00×** — specific code-overlap geometry caps capacity **below** the generic ideal | C | **SUPPORTS (strong)** |
| **NEWDATA01** (held-out EPG calcium, within-fly) | real connectome **70.2** beats scrambled-ER **77.7** (+7.4) & shuffled-cue (+10.0) — **but loses to raw cue 58.1** (~12 worse); edge is MAE-only | A **and** C | **MIXED:** real-beats-scramble (axis A: routing carries real azimuth info) but **SUPPORTS axis C** (adds nothing beyond "a topographic cue exists"; generic raw cue wins) |
| **BV01** (Stahl gradient, frozen rule) | specific Shiu-630 boutons → slope **+0.035**, bootstrap P(slope<0)=**0.00**; required gradient is **NEGATIVE** → FAIL; no contact-derived mapping can even represent it (PL14) | C | **SUPPORTS (sharp):** the specific wiring gives the **wrong** answer; its predictive value for this gradient is negative |
| **Plasticity PL18** (real MB wiring vs competent matched-class generic) | competent generic **ties** real on PL02-split (+0.014 [−0.020, +0.049]), PL04 acquisition (+3.7 [−2.3, +9.7]) & specificity (+5.5 [−6.3, +17.2]), PL11 interference (both exactly 0) | C | **SUPPORTS:** specific MB wiring adds no functional value over the matched class + rule + valence |
| **FLY12** (sensory-entry routing) | gustatory **+5.29** vs scrambled **+0.58**, degree **+1.34**; gustatory−olfactory dissociation **+5.90** (disjoint CIs) | **A** | **BOUNDARY (loud):** correct localization **REQUIRES** the specific wiring. This is axis A — the thesis's own boundary, not a counter. *Caveat: held-out ANATOMY, not activity.* |
| **NSE04 / NSE02** (emergent dynamics / regime) | real connectome separates from degree+E/I null on 10–13/14 signatures (near-critical σ 0.66 vs −0.01); no matched null ever ignites; replication scale-invariant while Chung-Lu goes silent | **B** | **BOUNDARY:** establishes axis B (structure sets the class). The null is a summary-stat **scramble**, not a competent generic — so it **does not test** axis C. |

**Tally (axis C, where the thesis is falsifiable): 8 SUPPORTS, 0 counters.** The apparent
counterexamples (FLY12 axis A; NSE02/04 axis B) live on **different axes** — which is exactly why the
three-axis split is load-bearing. Classifying NSE04 or FLY12 as an axis-C counter would be the exact
conflation the thesis warns against.

### 2.5 The methodological warning: the generic must be competent

PL18 demonstrated, and preserved, a **false counter**: a naive *incompetent* generic MB null (drawing
boutons from the **global** MB marginal rather than per-compartment) **falsely showed the connectome
winning** — it mis-set the rule's crossover for the atypical γ1pedc compartment (in-degree ≈ 2100 vs
median ≈ 440) and learned the **wrong sign** on 7/16 odors. Matched **per-compartment**, the generic
became competent (0/16 wrong-sign) and tied the real wiring. **The axis-C null must be a *competent*
member of the class; an under-matched null can manufacture a spurious connectome "win."** This is the
central methodological discipline the report adopts everywhere.

### 2.6 Generality — honest limits (a hypothesis, not a law)

- **n is small and clustered.** The axis-C support is essentially **two fly circuit families** — the
  **central complex** (EPG/PEN ring attractor: NEWDATA01/02, SYNTH-EPG/EPG2/EPG3) and the **mushroom
  body** (NSE03 capacity, PL18 plasticity, BV01) — plus synthetic scaling. That is ~2 real circuits,
  **one species (*Drosophila*)**, several in-silico constructs.
- **Synthetic-heavy.** SYNTH-EPG/EPG2/EPG3 and NSE03 are **in-silico** (`synthetic_validation`); the
  two **biological** axis-C datapoints (NEWDATA01/02) are **data-limited** (noisy ER→EPG routing,
  non-public ER receptive fields) and could flip if better measurements arrive.
- **Direction-of-selection caveat.** The EPG cue-tracking tasks are structurally cue-like, which
  *favors* generic cue baselines. EPG3's path-integration task was built precisely to remove that bias
  (target diverges from the cue) — and the generic *still* won — which is the strongest single piece of
  support, but it is one synthetic task.
- **Therefore:** a **well-supported working hypothesis within fly CX+MB**, recurring across every case
  where the competent-generic comparison was actually made. **Not** a cross-species law.

### 2.7 The single decisive confirm/refute experiment

The thesis's own falsifier defines it: find or construct a circuit + task where the **specific** wiring
is *theoretically predicted* to beat the generic class, give the generic a **fair competent**
instantiation, and score on **held-out biological** activity/capacity. The plasticity axis-C gap the
meta-analysis flagged has now been **closed by PL18** (the real MB wiring ties a competent generic).
The remaining most-decisive, data-blocked test is to **promote FLY12 from held-out anatomy to held-out
activity** — a stimulus-locked, taste-evoked GCaMP recording with evoked SNR, scoring the specific
sensory-entry wiring against a competent generic "correct-sensory-entry + diffusion" model. If the
specific wiring beats that competent generic on held-out activity (paired CI excludes 0), **axis C is
falsified** and OBRI's framing must change; if it ties, the thesis extends to activity. This is blocked
on a public stimulus-locked fly recording with evoked SNR (the standing FLY08c/FLY10 external gap).

---

## 3. Methods

### 3.1 Fly connectome and reference simulation
The structural substrate is the FlyWire FAFB v783 *Drosophila* connectome as packaged in the Shiu
et al. (2024, *Nature*) "630" computational brain model: **127,400 neurons, 14.69 M edges,
52.79 M synaptic contacts** (8.80 M excitatory / 5.89 M inhibitory), with LIF parameters and a
Brian2 reference implementation (EXP-FLY01). The Shiu model is MIT-licensed and **not bundled**;
its clone is pinned by revision in `data-manifests/`. We reproduced the published sugar-pathway
activation (~416 k spikes / 30-trial vs the paper's >400 k; 394 neurons fired) (EXP-FLY02), with
**byte-identical spike counts across three independent backends** (cython / cpp / numpy) and across
two hosts, and across a torch-CUDA path (127,045/127,400 deterministic; bit-identical EPSP)
(EXP-FLY03/FLY04b). Evidence level: *reproduced reference*.

### 3.2 Spiking neuron and intracellular-state models
Neurons are simulated as LIF (reference parity) and, where adaptation matters, as adaptive
exponential integrate-and-fire (AdEx; Brette & Gerstner 2005). On real human Patch-seq neurons
(DANDI 000023) AdEx generalizes out-of-distribution where LIF does not (spike-count MAE 3.5 vs
26.5; voltage nRMSE favors AdEx 4/4 cells out-of-range) (HUM02/HUM02b), and the AdEx spike-
frequency-adaptation advantage survives inside an MB circuit across 8 drives (not fit; parameters
transferred, not re-fit) (FLY21). Intracellular calcium dynamics are modeled with an added slow
Ca/SK state; a key synthetic identifiability result is that the calcium time constant τ_Ca is
**unidentifiable from current-clamp** but recoverable from optical calcium (NI04), echoed on a real
human organoid (τ_Ca ≈ 1.06 s, CV 0.10; n=1, qualified) (HUM08). These are **mechanism-class**
findings (which neuron model generalizes), orthogonal to the wiring axes of §2.

### 3.3 Synaptic dynamics and the unified local plasticity rule
Plasticity acts on a per-synapse **gain** `g` multiplying a baseline KC→MBON efficacy
`w0 = col_normalise(contacts)` (efficacy `= g·w0`, naive `g=1`, `g ∈ [0,2]`). The unified local
rule composes three factors in **one** update (EXP-PL09, `unified_rule.py`):

```
Δg_ij = η · T_ij · rec_j · [ s_pos_ij (g_max − g_ij) − s_neg_ij (g_ij − g_min) ]
              │        │     └───────────── magnitude (Davidson strong-depress / weak-potentiate)
              │        └── receptor hook rec_j (Yamada cAMP→LTD / cGMP→LTP) — ENCODED biology
              └── STDP-style pre/post timing kernel T_ij = A₊·x_pre·da − A₋·pre·y_da (DA-gated)
```

Every update is an outer product of synapse-local vectors — **no global error signal, no
backprop** (verified: silencing a KC leaves its entire synapse row at baseline; the plastic state
is pure NumPy with `requires_grad=False`) (PL04). Dopamine is a **gating/instructive** third
factor, **not** universal positive reward: under the *same* dopamine the rule depresses some
synapses and potentiates others (Davidson split). Stability is enforced by a valence-aware local
soft bound that self-limits at `g_min`/`g_max` for both appetitive and aversive signs (PL12).

### 3.4 Parameter estimation; offline inference vs in-circuit learning
Offline-calibrated quantities (APL gain, PN→KC scale, plasticity τ/θ defaults, a shared learning
rate η, and a *separate* passive-recovery consolidation τ) are set once and kept **distinct** from
the in-circuit learning of `g`, which changes **only** through the local rule (PL01/PL04). KC
sparseness calibrated to the published 5–10 % band via the free APL gain is reported as a
**consistency check, not an independent prediction** (PL01). No human→fly parameter transfer is
used for fly plasticity.

### 3.5 The OBRI-RC benchmark and the competent-generic discipline
The OBRI Reconstruction Challenge (`docs/OBRI_RC_SPEC.md`, `obri_rc/`) is a versioned open
benchmark scoring reconstruction on three independent levels, with per-task null predictors,
baselines, a defensible ceiling (or raw performance + uncertainty), required uncertainty, and a
leakage test. Its most valuable discipline — generalized from the OBRI-RC-FLY-ACTIVITY task — is to
**credit a connectome model only for beating a competent generic baseline (raw-cue AND low-pass),
not merely a connectivity scramble**; this is the operational form of §2's axis-C standard. It ships
a **downloadable local evaluator only** — there is **no hosted blind leaderboard** (building one
requires sandboxed execution; we do not fake one). Benchmark families span synthetic reconstruction,
human-neuron electrical, fly structural reproduction, fly MB learning, human organoid calcium, fly
plasticity, the reproduced BV01 Stahl negative, and the open held-out EPG-activity challenge.

### 3.6 Independent-review procedure
Load-bearing results undergo independent adversarial review by a separate reviewer agent, read-
only, re-running committed code and testing explicit invalidators (target faithfulness, bug vs
real property, frozen/leakage integrity, scorer bias, statistical validity). The BV01 negative was
reviewed and **confirmed** (`BV01_REVIEW.md`).

---

## 4. Results

Each finding carries its evidence level (§5.4). No result is a claim of biological mechanistic
reconstruction; all E3 results are synthetic. Results are organized around the three axes of §2.

### 4.1 Plasticity: one unified local rule reproduces summary-level effects — but these are single-synapse
The unified rule produces **bidirectional, magnitude-dependent** plasticity on the real MB circuit
— strong boutons depress, weak boutons potentiate under the same dopamine (e.g. 619 up / 94 down
at x1.0), where fixed, pure-Hebbian, pure-STDP and the unidirectional FLY16 rule cannot (PL02).
Composing without regression (PL09, `one_rule_captures_all_without_regression = True`): it matches
Davidson's within-bouton split (17 potentiate / 33 depress), reproduces Handler's **across-zero
timing→sign reversal** (forward +, reverse −, flip near delay 0), and reproduces the Yamada cAMP/LTD
fit. A genuinely non-circular **held-out** prediction exists at summary level: fitting the rule's
release coupling **only** on Yamada's cAMP/LTD arm, it predicts the held-out cGMP/**LTP** arm's
paired-pulse-ratio *direction* (observed **−25 %** inside the pre-registered band **[−87 %, −12 %]**)
(PL03).

**Essential honest reframe (PL18): PL03, PL08 and PL09 are SINGLE-SYNAPSE tests** (`W0 = [[1.0]]`;
confirmed by reading the frozen harnesses). They use **no** KC→MBON network, **no** PN→KC code, and
**no** compartment wiring. Their held-out, biology-looking content is therefore a property of the
**one-variable release-probability model + the frozen rule + an ENCODED receptor sign** — **not** a
connectome prediction. They are **NEUTRAL for axis C** (there is no wiring to credit), and must not be
presented as "the connectome predicts biology." The plasticity **sign** (valence; second-messenger
direction; timing-direction convention) is **ENCODED** via the receptor hook throughout, not recovered
de novo. A mechanistic-falsification pass (PL05) identifies which mechanisms are necessary
(potentiation branch, receptor sign hook, DA-gating, eligibility) versus not — notably, real anatomy
is **not** needed for the within-synapse split. *Evidence: synthetic_validation; biological
comparisons summary-level; single-synapse — NEUTRAL for axis C* (PL02/PL03/PL05/PL08/PL09/PL18,
`docs/research/PL18_AXIS_C_PLASTICITY.md`).

### 4.2 Learning and retention on real wiring — tied by a competent generic (PL04, PL18)
On the real γ1pedc compartment (PPL1-γ1pedc DAN → MBON-γ1pedc/MVP2, GABAergic), the circuit
**acquires** an aversive CS+ association via its own local rule (CS+ depression −70.5 % unidirectional
/ −7.3 % bidirectional), with **specificity** CS+ ≫ CS− (6.4–9.7×) and **held-out generalization**
to a novel odor in proportion to KC-code overlap. The memory trace is confined to CS+-active KCs
(change on every other synapse exactly 0). **Honest negatives, preserved:** the local rule has **no
intrinsic forgetting** (100 % retained; a graded forgetting curve requires a *separate* passive-
recovery model); there is **no extinction** (the extracted compartment has no reward-omission DAN).

**The axis-C null on real wiring (PL18).** A **competent** matched-class generic MB — fresh random
KC→MBON matched to per-MBON convergence and the per-compartment bouton distribution, with the same
frozen rule and the **real** PAM/PPL1 valence labels — **ties** the real FlyWire wiring on **every**
wiring-using phenomenon: the Davidson split gap (+0.014 [−0.020, +0.049]), PL04 acquisition
(+3.7 [−2.3, +9.7]) and specificity (+5.5 [−6.3, +17.2]), and PL11 cross-compartment interference
(both exactly 0 — an **architectural** consequence of DA-gated per-column storage, not a wiring
property). Every paired CI includes 0. **The specific KC→MBON wiring adds no functional value over the
matched class + rule + valence.** (The false-counter from an incompetent generic is described in §2.5.)
*Evidence: synthetic_validation; e3_biological not_evaluable* (`docs/research/PL04_LEARNING_RETENTION.md`,
`docs/research/PL18_AXIS_C_PLASTICITY.md`).

### 4.3 Mechanistic ambiguity and validated discriminating statistics (PL10, PL16, PL17)
The unified STDP-style single-kernel mechanism (PL09) and a differential **two-pathway** mechanism
(PL08) are, written out, the **same single-synapse Δg equation** under two receptor→gate maps; at
baseline they are provably degenerate (`max|Δcurve| = 0.0`), which is why raw data are needed. The
robust structural discriminator is a **DA-receptor knockout timing curve** (PL10). PL16 pre-registers
a second discriminator for the Davidson per-bouton datum: a partial Spearman ρ(sign, axis | weight)
separating "conflated" from "decoupled" weight–sign.

**PL17 (statistic validation, in-silico): the discriminating statistics recover the truth, with
specified blind spots.** On labeled synthetic draws with both truths fed, (a) the PL16 partial-
correlation recovers decoupling with **power 1.00 at Davidson N≈263** and a correctly-calibrated ~5 %
FPR — **but a ≳20 % per-bouton weight-measurement error doubles the FPR and ≳40 % destroys the test
(FPR 0.3–0.7), mimicking decoupling**; and (b) the PL10 receptor-KO discriminator recovers the truth
**only under the strict complementary-lobe rule** (the lenient "any monophasic KO" reading has an
unusable ≥0.10 FPR floor rising to 0.77), with power bottlenecked by the **weak DopR2-KO depression
lobe**. These **sharpen the two data requests** (measure per-bouton weight accurately or supply its
error; use the strict rule with adequate N on the DopR2 arm) rather than weaken them. **No claim is
made that either mechanism is biologically correct.** *Evidence: synthetic_validation (method
validation)* (`docs/research/PL17_DISCRIMINATION_VALIDATION.md`, PL10/PL16).

### 4.4 Real-data validation FAILURE — the headline negative (BV01), independently confirmed
Asked, **with no refitting** (`assert_frozen()` guard), to reproduce Stahl et al. (2022)'s
compartment-graded GRAB-ACh release gradient zero-shot, the **frozen unified rule FAILS**. Of the
seven preregistered questions, Q1 (direction) and Q2 (magnitude) fail; **Q3 (spatial gradient) is a
decisive failure** — model slope ≈ **+0.035** where Stahl requires a **negative, monotone-
decreasing** slope, bootstrap **P(slope < 0) = 0.00**; Q4 fails; Q5 is a tie (all models fail,
**not inflated to a win**); only Q7 (numerical stability) passes. The failure **localizes a wrong
assumption**: the same uncalibrated EM-contact count sets *both* the readout weight `w0` *and* the
magnitude-sign Ca proxy, and the Shiu-630 KC→MBON bouton medians are **non-monotone** along the γ
axis ([4,2,4,8,4]).

This negative was subjected to independent adversarial review and **CONFIRMED**: the encoded target
is faithful to the paper's load-bearing content, the failure reproduces byte-for-byte and is
corroborated by a **separate code path** (PL07 slope +0.0455), frozen/zero-shot integrity holds with
no leakage, and the scorer discriminates. In the thesis frame, BV01 is an **axis-C SUPPORTS**: the
specific wiring gives the **wrong** answer, and PL14 shows **no** contact- or connectivity-derived
sign-source can even *represent* Stahl's negative gradient zero-shot — only decoupling the sign from
contacts *and* adding an **independent monotone axial field** (≥1 added DOF) can, which is **capacity,
not biological support** (no axial slope is fit). The single adjudicating datum is a **Davidson-style
paired per-bouton** measurement (PL13/PL14). *Evidence: synthetic_validation;
held_out_biological_prediction (SUMMARY-LEVEL) at best; e3 not_evaluable*
(`docs/research/BV01_STAHL_VALIDATION.md`, `BV01_REVIEW.md`, `PL13_VALENCE_READOUT.md`,
`PL14_STRUCTURAL_FUNCTIONAL.md`).

### 4.5 Fly activity — the EPG arc: routing/regime carried by structure, activity carried by generics
Every earlier attempt to predict real fly calcium from the connectome was an **honest negative**
(sugar-sim vs walking ρ = −0.34; behavior-matched differential ρ = −0.19, nulls not beaten; loom with
no reproducible evoked signal) (FLY08b/09/10). **FLY11** diagnoses these: registration is **not** the
binding constraint; the drive was **mis-specified** (through descending command *output*, not sensory
*entry*); and the observed free-behavior signal is a diffuse brain-wide arousal/gain change a silent-
baseline feedforward LIF **structurally cannot** produce. The gap attribution (~20/40/40 %) is a
**qualitative isolation read-out, not a fitted variance partition** (`FLY_PREDICTION_DIAGNOSIS.md`).

**FLY12 (sensory-entry, preregistered) — axis-A POSITIVE at the held-out ANATOMICAL level.** Driving
the connectome through anatomically-correct gustatory sensory-entry neurons yields SEZ log2-enrichment
**+5.29**, beating command-output drive, a scrambled-connectivity null (+0.58), a degree-preserving
null (+1.34), and a drive-blind baseline (+1.37). The hub-artifact-free contrast is gustatory **+5.28**
vs olfactory **−0.62** (disjoint CIs; olfactory correctly routes to the antennal lobe), dissociation
**+5.90**. **Honest limit: this is held-out ANATOMY (SEZ membership the model never sees), not held-out
ACTIVITY.** This is a clean **axis-A** result (routing requires the specific wiring), *not* an activity
prediction (`FLY12_SENSORY_ENTRY.md`).

**NEWDATA01 (DANDI 000289, EPG compass) — first held-out ACTIVITY test; QUALIFIED/PARTIAL.** With
**zero parameters fit to the calcium**, the FlyWire central-complex connectome's real ER→EPG routing
predicts held-out (within-fly) EPG bump phase above a scrambled-ER null (MAE 70.2 vs 77.7; +7.4°) and a
shuffled-cue null (+10.0°) — **but does NOT beat the trivial raw cue** (58.1; ~12° better), and the
edge is MAE-only. So it is axis-A (routing carries real azimuth) while **supporting axis C** (adds
nothing beyond "a topographic cue exists"). The **primary preregistered across-fly absolute-phase test
is NEGATIVE** — and is **biologically ill-posed, not a missing file**: the public NWB's PB-ROI frame is
a hand-drawn per-session midline with no cross-fly registration, and the cue→bump offset is set anew
per fly by **plastic** ER→EPG synapses (Fisher/Wilson 2019) — a **fixed connectome cannot** predict
absolute cue→bump across individuals. The **clean unfitted bonus** is that the connectome reproduces
the EPG **ring attractor** (Mexican-hat coupling, zero fitting) — an axis-B structural validation
(`NEWDATA01_EPG_PREDICTION.md`).

**NEWDATA02 (recurrent cue-tracking, real data) — NEGATIVE, cleanly diagnosed.** The recurrent
connectome ring attractor (MAE 84.2) **loses** to the raw cue (67.2; −16.9 [−27.3, −6.6]) and to a
generic low-pass of the cue (60.4), and **ties** feedforward-only (84.3) and scrambled-recurrence
(84.9) — **recurrence adds nothing**. The dynamics hypothesis is real but **connectome-free**: the bump
lags the cue ~381 ms (generic inertia/indicator kinetics), and a generic low-pass beats the raw cue —
**not** ring-attractor computation. Diagnosis: **drive-limited** (the connectome cue→EPG encoder is
~15–17° noisier than the raw cue; real ER receptive fields are non-public). **Epistemic scope
(preserved):** this is a failure of the *tested* connectome-drive approach to beat *simple sensory
baselines on this dataset* — it does **not** establish that connectome reconstruction is fundamentally
incapable (`NEWDATA02_RECURRENT_DYNAMICS.md`).

**The in-silico EPG arc (SYNTH-EPG → EPG2 → EPG3): capability, compression artifact, path integration.**
Three in-silico experiments with known ground truth, through the frozen pipeline:
- **SYNTH-EPG (capability).** At L0 full-knowledge *within the connectome channel* (partially
  circular, an upper bound), the connectome beat cue baselines (+56–63°) — establishing the pipeline is
  **not** broken and the real-data failure is data-limited **in that regime**. **But this apparent
  "win" must NOT be presented as a connectome win:** against a *faithful full-circle* compass the
  connectome **loses even at L0** (76.2° vs raw 63.8°, low-pass 19.2°), and EPG2 then showed the L0 win
  was propped up by a **compressed extraction artifact** — so **the capability "win" dissolved**
  (`SYNTH_EPG_CAPABILITY.md`, scoreboard flag "CORRECTED by SYNTH-EPG2").
- **SYNTH-EPG2 (routing fidelity).** The ~100° compression was substantially an **extraction artifact**
  (the frozen anchor summed sub-threshold noise synapses); the standard ≥5-synapse reliability
  threshold restores a **full 360° compass** (distortion floor ~60° → ~16°) — the connectome **CAN**
  express a faithful compass. **Yet the verdict does not flip:** the faithfully-extracted connectome
  (62°) still **loses decisively to the generic low-pass (19°)** in its own world — converging with
  NEWDATA02 (`SYNTH_EPG2_ROUTING_FIDELITY.md`).
- **SYNTH-EPG3 (path integration — the arc capstone).** In darkness (target *diverges* from the cue —
  the one regime a ring attractor *should* earn its keep), the connectome integrates self-motion
  (44.6°) and **beats** the cue baselines (~69°, +24°) — the first connectome-value regime in the arc.
  **But the load-bearing null wins: a generic leaky integrator (4.6°) beats the connectome by +40.0°
  [32.3, 48.6].** The specific FlyWire PEN wiring integrates *coherently* but with a heading-dependent
  gain (~45× swing) that distorts the integral — even **worse than a shuffle of its own gains**
  (scrambled 25° < real 44.6°). **The value is the integrator ARCHITECTURE CLASS (any ring attractor),
  NOT the specific wiring** (`SYNTH_EPG3_PATH_INTEGRATION.md`). *Evidence for the arc:
  synthetic_validation / in-silico (NOT biological), except NEWDATA01/02 which are held-out biological.*

### 4.6 OBRI-RC benchmark findings and neural scaling
On synthetic reconstruction with known ground truth, **output/functional equivalence ≠ internal
equivalence**: pooled measurement yields near-perfect held-out output (0.97 ± 0.01) yet weak internal
recovery (connectivity W 0.41 ± 0.10; τ_Ca 45 % ± 50 % error) (TC03b); a **wrong model family fakes
stationary equivalence but misses the mechanism**, exposed only by a learning/perturbation probe
(TC04/TC06). On matched statistical nulls, the real connectome's firing regime is **set by structure,
not size**, and degree/E-I-preserving nulls never ignite (NSE02/NSE04) — an **axis-B** result. Memory
capacity scales with **code overlap, not neuron count**: a connectome-structured code reaches **1.77×**
(sub-linear) vs an **ideal-uniform 4.49×** and pure replication **1.00×** (NSE03) — an **axis-C
SUPPORTS** (the specific code geometry caps capacity below the generic ideal). The benchmark now
includes the **reproduced BV01 Stahl negative as a scored model-failure challenge** and the open
**OBRI-RC-FLY-ACTIVITY** held-out EPG challenge, which encodes the axis-C standard as a scoring rule:
`connectome_beats_trivial_baselines = False` (connectome models lose to raw-cue/low-pass by ~17–21°).
*Evidence: synthetic_validation / exploratory_scaling / held_out_biological_prediction (unsolved).*

### 4.7 Whole-network limitation (stated plainly)
There is **no reliable held-out prediction of real fly-brain ACTIVITY at full scale, and no case where
the specific wiring out-predicts a competent generic on held-out biology.** The positive activity
signals obtained are circuit-specific (EPG ring attractor, within-fly, qualified) or held-out *anatomy*
(FLY12), not whole-brain activity. This is a principal open problem, not a solved one.

---

## 5. Discussion

### 5.1 What the results establish
OBRI establishes a **methodology** and a **falsifiable characterization** of what the connectome buys
(§2): a published fly connectome simulation reproduced to byte-identity; a three-axis discipline that
separates routing (A) and architecture class (B) — both genuinely carried by the specific wiring —
from the **predictive value of the specific wiring over a competent generic** (C), which across 8
fair tests the specific wiring does **not** provide. A single local, dopamine-gated rule reproduces
several published summary-level plasticity phenomena and composes them without regression; a circuit
learns and retains on its real wiring without backprop; and a benchmark demonstrably separates apparent
from genuine reconstruction and credits only wins over competent generics.

### 5.2 What the results do NOT establish
They do **not** establish that the connectome predicts neural activity better than simple baselines
(it repeatedly does not), nor recovery of any unique biological plasticity *mechanism* (all E3 is
synthetic; signs are encoded; PL03/08/09 are single-synapse), nor biological validation of the learning
rule (the decisive datasets are non-public), nor whole-network activity prediction, nor any held-out
biological case where the **specific** wiring beats a **competent generic**. The headline negative
(BV01) shows the *frozen* rule's structural-connectivity-only mapping is **insufficient** to reproduce
a real compartment-graded plasticity gradient.

### 5.3 Why the thesis holds together — and where it could break
Real-beats-scramble (FLY12, NSE02/04, NEWDATA01) says *structure is not random* (axes A/B, true).
Generic-beats-or-ties-real (SYNTH-EPG3, NEWDATA02, SYNTH-EPG2, NSE03, PL18, BV01) says *the specific
geometry adds no predictive value a competent generic of the same class lacks* (axis C, also true).
Both hold simultaneously. The thesis would **break** on a held-out biological activity/capacity task
where the specific wiring beats a competent generic (§2.3, §2.7) — currently unobserved. Its generality
is bounded to fly CX+MB and is synthetic-heavy (§2.6); it is a **working hypothesis, not a law.** A key
methodological lesson is that the generic null **must be competent**: an under-matched null (PL18 §2.5)
can manufacture a false counter.

### 5.4 Evidence-level taxonomy (used on every claim)
To prevent collapsing distinct kinds of evidence, each result is tagged at one of five levels,
increasing in biological strength:

1. **reproduction** (`reproduced reference`) — reproduces a published simulation/measurement
   (e.g. FLY01/02/03).
2. **synthetic** (`synthetic_validation`) — demonstrated on a model with known synthetic ground
   truth (real structure, *modeled* function); **not** a biological result (e.g. PL02/PL04/PL09/PL17/
   PL18, SYNTH-EPG/EPG2/EPG3, NSE03, TC03b, the EXP-REPRO-DEMO).
3. **retrospective-summary** (`retrospective-summary-comparison`) — compared against a *digitized/
   summary* biological target, not raw data; can show *representability*, not validation (e.g. PL14;
   and the summary qualifier on PL03/PL09/BV01).
4. **held-out-biological** (`held_out_biological_prediction`) — predicts independent biological
   measurements not used in fitting; here often summary-level and/or qualified (e.g. PL03 Yamada,
   HUM02, NEWDATA01 within-fly, NEWDATA02 (negative), FLY12 at the anatomical level).
5. **mechanistic** (`mechanistic biological validation`, E3-biological) — recovers an independently
   measured biological mechanism. **OBRI currently has no result at this level**; such E3 is reported
   `not_evaluable`, never 0 or 1.

### 5.5 What additional biological measurements would resolve the uncertainties
- **The per-bouton Davidson datum** (paired, same-compartment measurement of presynaptic release/Ca
  sign-magnitude *and* KC→MBON efficacy/weight), **with an accurate weight proxy or its measurement-
  error estimate** (PL17 blind spot): decides whether weight and plasticity-sign are the same variable
  (conflated) or decoupled — the single datum that would resolve BV01/PL13/PL14.
- **Receptor-KO timing curves** (Handler delay curves in DopR1 and DopR2 mutant backgrounds), analyzed
  with the **strict complementary-lobe rule** and **adequate N on the weak DopR2 (depression) arm**
  (PL17): decide STDP-single-kernel vs two-pathway (PL10).
- **A stimulus-locked, ROI-segmented, evoked-SNR fly calcium recording** with logged taste/odor onsets:
  would convert FLY12's held-out-anatomy positive into a held-out-**activity** test — and provides the
  single decisive axis-C experiment of §2.7 (specific sensory-entry wiring vs a competent generic).
- **Cross-fly PB ROI registration + ER visual receptive fields**: would upgrade NEWDATA01/02 from
  within-fly/data-limited to a strict across-fly held-out activity prediction (noting the across-fly
  task is biologically ill-posed under a *fixed* connectome because ER→EPG is plastic).

### 5.6 Next experiments
Pursue the four data requests above (Davidson/Hige; Handler/Rubin; a stimulus-locked segmented fly
recording; Wilson-lab PB registration + ER RFs); pre-register the §2.7 sensory-entry-driven
evoked-activity axis-C test against any newly-released segmented recording; and keep the frozen-model
auto-ingest pipelines ready to re-score at raw fidelity the moment real data land.

---

## 6. Reproducibility

- **Source of truth / living record:** [`docs/SCOREBOARD.md`](../SCOREBOARD.md) (every result with its
  evidence level, and the cross-cutting three-axis thesis header), with the thesis synthesis in
  [`docs/research/META_WHAT_WIRING_BUYS.md`](../research/META_WHAT_WIRING_BUYS.md), framing in
  [`README.md`](../../README.md), and the benchmark spec [`docs/OBRI_RC_SPEC.md`](../OBRI_RC_SPEC.md).
- **Committed code and per-experiment docs:** each experiment lives under `experiments/EXP-*/`
  (runner + results JSON + tests) with a companion write-up under `docs/research/`. Key documents:
  `META_WHAT_WIRING_BUYS.md`, `BV01_STAHL_VALIDATION.md` + `BV01_REVIEW.md`, `PL02`–`PL18`,
  `FLY_PREDICTION_DIAGNOSIS.md`, `FLY12_SENSORY_ENTRY.md`, `NEWDATA01_EPG_PREDICTION.md`,
  `NEWDATA02_RECURRENT_DYNAMICS.md`, `SYNTH_EPG_CAPABILITY.md`, `SYNTH_EPG2_ROUTING_FIDELITY.md`,
  `SYNTH_EPG3_PATH_INTEGRATION.md`, `NEW_DATA_DISCOVERY.md`.
- **Self-contained reproducible demo (EXP-REPRO-DEMO):** no data, no connectome, no GPU; reproduces
  the output≠internal dissociation in ~30–60 s with a PASS/FAIL verdict and a leakage guard
  (`experiments/EXP-REPRO-DEMO/run_demo.py`). Interpreter: `.venv/bin/python`.
- **Tests:** `python -m pytest -q` (data tests skip without data); per-experiment tests under `tests/`
  (e.g. `test_bv01.py`, `test_pl09.py`, `test_pl17.py`, `test_pl18.py`, `test_synth_epg3.py`).
- **Publicly-accessible data sources (DANDI IDs, streamed, nothing bulk-downloaded or committed):**
  000289 (EPG ring attractor, visual cue; CC-BY-4.0), 000023 (human Patch-seq; CC-BY-4.0), 001850
  (human organoid MEA + GCaMP8s), 000727 and 001869 (fly calcium). The four target fly-plasticity
  papers (Davidson 2023, Stahl 2022, Handler 2019, Yamada 2024) are **request-only / plot-only**,
  and the Stahl Dryad deposit (doi:10.5061/dryad.dfn2z353h) is **verified non-public**; all
  biological-plasticity claims are therefore summary-level, and pipelines auto-upgrade to raw
  fidelity if the data are released.
- **Evidence-level taxonomy:** §5.4, applied to every claim; `not_evaluable` is never reported as 0 or 1.
- **No hosted blind leaderboard** is implied or faked; the OBRI-RC evaluator is a local runner only.

---

## References

Primary and data sources (verify links before relying on them; cf. `docs/BIBLIOGRAPHY.md`):

1. Shiu, P.K. et al. (2024). *A Drosophila computational brain model reveals sensorimotor
   processing.* **Nature.** (Reference connectome model; MIT-licensed code.)
2. Dorkenwald, S., Schlegel, A. et al. / FlyWire (2024). *FlyWire FAFB v783 connectome.* (Structural
   substrate.)
3. Davidson, A.M. et al. (2023). Bouton-level heterogeneity of KC→MBON presynaptic Ca/ACh release.
   **eNeuro** 0275-23. (Bidirectional magnitude-dependent plasticity target.)
4. Stahl, A. et al. (2022). Compartment-graded ACh-release plasticity along MB γ compartments.
   **eLife** 11:e76712 (PMID 35285796). (BV01 target; Dryad deposit verified non-public.)
5. Handler, A. et al. (2019). Distinct dopamine-receptor pathways set timing-dependent plasticity
   sign. **Cell** (PMID 31230716). (Timing axis; DopR1/DopR2.)
6. Yamada, D. et al. (2024). cAMP/cGMP bidirectional presynaptic LTP/LTD at KC→MBON-γ1pedc.
   **J. Physiol.** (JP285745). (Held-out PPR-direction prediction.)
7. Aso, Y. et al. (2014). The mushroom body output neurons / compartmentalized valence. **eLife.**
8. Owald, D. et al. (2015). Approach-vs-avoidance MBON balance. (Opponent readout motivation.)
9. Aimon, S. et al. (2019). Brain-wide activity scales with movement in *Drosophila*. (Arousal/gain.)
10. Felsenberg, J. et al. (2018). Reward-omission / extinction DANs. (PL04 extinction limit.)
11. Brette, R. & Gerstner, W. (2005). Adaptive exponential integrate-and-fire model. **J.
    Neurophysiol.** (AdEx.)
12. Fisher, Y.E., Lu, J., D'Alessandro, I., Wilson, R.I. (2019). Sensorimotor experience remaps visual
    input to a heading-direction network. **Nature.** (Plastic ER→EPG; across-fly offset is ill-posed.)
13. Basnak, M. et al. / Wilson Lab. *Uncertainty and learning in a biological ring attractor.*
    **DANDI 000289** (CC-BY-4.0). (Held-out EPG activity; NEWDATA01/02.)
14. **DANDI 000023** (human Patch-seq, CC-BY-4.0); **DANDI 001850** (human organoid MEA + GCaMP8s);
    **DANDI 000727 / 001869** (fly calcium). (Independent held-out biological data.)

---

*Prepared as the PRD v2.2 Program C technical-report component (milestone M3), updated 2026-11-15 to
incorporate the EPG arc and the three-axis "what-wiring-buys" thesis. This is a local preparation
deliverable: a preprint-style internal technical report, **not** a peer-reviewed publication, **not**
published or submitted, awaiting user review before any launch. The prior public-claim review predates
these changes; a fresh public-claim review is required before any external release.*

# META — What the connectome *buys*: a falsifiable thesis on specific wiring vs the matched generic class

**Date:** 2026-11-15 · **Nature:** cross-cutting **synthesis** over committed OBRI artifacts.
No experiment was run, re-run, or edited; no baseline or scoreboard touched. Every classification
below traces to a committed result + number already on `docs/SCOREBOARD.md`.
**Evidence class of this document:** meta-analysis / hypothesis generation — **not** a new result,
**not** an established law. It reads the EPG arc's conclusion against the rest of OBRI adversarially,
hunting for the cases that break it.

---

## 1. The candidate thesis (precise + falsifiable)

> **OBRI "what-wiring-buys" thesis.** Connectome structure determines a circuit's **computational
> architecture class** (axis B) and its **anatomical routing / localization** (axis A). But the
> **specific** synaptic wiring does **not** — in OBRI's tests to date — confer **predictive or
> optimal value for activity/capacity over a *competent generic model of the matched architecture
> class*** (axis C). Where a generic member of the correct class is available and competent, it
> **equals or beats** the specific connectome instantiation; sometimes the specific wiring is
> strictly **worse** (it adds geometric/structural distortion).

**The three axes the thesis deliberately separates** (conflating them is the main error to avoid):

| axis | question | the relevant null/alternative | OBRI verdict |
|---|---|---|---|
| **A — routing / localization** | *where* does signal go? which region/compartment? | a **scramble** of the wiring (destroys topology) | **specific wiring MATTERS** (FLY12) |
| **B — architecture class / regime** | *which class* of dynamics does the circuit implement (ring attractor? near-critical ignition? sparse-coding memory)? | a **degree+E/I-preserving summary-stat null** | **higher-order structure MATTERS** (NSE02/04) |
| **C — predictive value of the SPECIFIC wiring for activity/capacity, over a competent generic of the matched class** | given the right class, does *this* wiring beat a *generic competent* member of that class? | a **generic competent model of the matched class** (low-pass; uniform integrator; ideal-uniform code) — **NOT a scramble** | **specific wiring adds NO value, sometimes worse** |

**Falsifiers (what would break the thesis — stated up front):**
- **Breaks axis-C claim** if: on a **held-out biological activity or capacity** measurement, the
  **specific** connectome wiring **beats a competent generic model of the correct architecture
  class** (not merely a scramble/degree null), with a paired CI excluding 0, on a task where the
  generic is a fair competitor. *No OBRI result currently does this.*
- **Confirms axis-C claim further** if: a pre-registered **generic-class null** (e.g. random MB
  wiring matched for sparsity/compartment statistics) ties-or-beats the real wiring on the
  plasticity predictions (PL03/PL08/PL09) — currently **untested** (§4).
- **The thesis is already explicitly NOT claimed for axes A and B** — FLY12 and NSE02/04 are its
  own boundary stones, not anomalies to explain away.

**Crucial distinction the thesis rests on.** "Beats a **scramble/degree null**" is an **axis-A/B**
statement (the real wiring carries more than random placement — true all over OBRI). "Beats a
**competent generic of the matched class**" is the **axis-C** statement (and is the one that
repeatedly **fails**). Most OBRI circuits **beat scrambles but lose to competent generics.** That
gap *is* the thesis.

---

## 2. Per-result classification (SUPPORTS / COUNTER / NEUTRAL, with the number)

Classification is **relative to axis C** (the predictive-value-over-generic claim) unless noted,
because that is the falsifiable core; axis-A/B results are marked as the **boundary** they define.

| result | the decisive number | axis | verdict (for thesis C) |
|---|---|---|---|
| **SYNTH-EPG3** (path integration) | generic leaky integrator **4.6°** vs connectome ring attractor **44.6°** darkness MAE (connectome−generic **+40.0°** CI[32.3,48.6]); specific layout **worse than a shuffle of its own gains** (scrambled 25° < real 44.6°) | C | **SUPPORTS (strong)** |
| **NEWDATA02** (recurrent cue-tracking, real data) | real_recurrent **84.2°** ties feedforward **84.3°** (+0.2) & scrambled-recurrence **84.9°** (+0.7); loses to raw cue **67.2°** and generic low-pass **60.4°** | C | **SUPPORTS** |
| **SYNTH-EPG2** (routing fidelity) | faithfully-extracted connectome **57°** loses to generic low-pass **22°** in its *own* world; "no regime where connectome routing out-predicts temporal smoothing of the cue" | C | **SUPPORTS** |
| **SYNTH-EPG** (capability L0) | the L0 "win" (connectome +55–62 vs low-pass) **dissolved** once EPG2 fixed the extraction artifact; against a faithful compass, connectome **76.2** loses to raw **63.8**, low-pass **19.2** | C | **SUPPORTS** (its apparent win was an artifact) |
| **NSE03** (memory capacity) | connectome-structured code **1.77×** (sub-linear) vs **ideal-uniform 4.49×** (~linear); pure replication **1.00×** | C | **SUPPORTS (strong)** — specific code-overlap geometry caps capacity **below** the generic ideal of the matched class |
| **NEWDATA01** (held-out EPG calcium, within-fly) | real connectome **70.2** beats scrambled-ER **77.7** (+7.4) & shuffled-cue **80.2** (+10.0) — **but loses to raw cue 58.1** (~12 worse); edge is MAE-only, not circular-corr | A **and** C | **MIXED:** COUNTER-of-scramble (axis A: routing carries real azimuth info) but **SUPPORTS axis C** (adds nothing beyond "a topographic cue exists"; generic raw cue wins) |
| **FLY12** (sensory-entry routing) | gustatory **+5.29** vs scrambled **+0.58**, degree **+1.34**, drive-blind **+1.37**; gustatory−olfactory dissociation **+5.90** (disjoint CIs; olfactory correctly SEZ-*depleted* → antennal lobe) | **A** | **COUNTER (clean, foregrounded):** correct anatomical localization **REQUIRES** the specific wiring; a scramble destroys it. This is axis A — the thesis's own boundary, **not** refuted by it, but it must be stated loudly. *Caveat: held-out ANATOMY, not activity.* |
| **NSE04** (emergent dynamics) | real connectome separates from degree+E/I null on **10–13/14** signatures (rate 6.4 vs 0.26 Hz, d=2.3; near-critical σ 0.66 vs −0.01); **no matched null ever ignites** (max 0.68 Hz anywhere) | **B** | **COUNTER for a naive "wiring never matters" law; NEUTRAL for thesis C** — the null is a **summary-stat scramble**, NOT a competent generic of the ignition/near-critical class. NSE04 establishes axis B; it **does not test** axis C (see §3). |
| **NSE02** (regime set by structure) | replication scale-invariant (0.10 Hz); Chung-Lu proportional (degree+E/I preserved) goes **SILENT** — edge *placement* sets the regime, not summary stats | **B** | **NEUTRAL for C; SUPPORTS axis B** (structure sets the class) |
| **BV01** (Stahl gradient, frozen rule) | specific Shiu-630 boutons → slope **+0.035**, bootstrap P(slope<0)=**0.00**; required gradient is **NEGATIVE** → FAIL. PL14: **no** contact-derived mapping can represent the negative gradient (all inherit non-monotone [4,2,4,8,4] boutons) | C | **SUPPORTS (sharp):** the specific wiring gives the **wrong** answer; its predictive value for this biological gradient is **negative**, and a generic axial field is needed to even represent it |
| **Plasticity PL02–PL09** (real MB wiring) | PL05 **anatomy-shuffle control**: bidirectional split survives shuffling KC→MBON (**658↑/55↓** shuffled vs **619↑/94↓** intact) — the computational phenomenon does **not** need real anatomy; but compartment-**localization** does | C (partial) / A | **SUPPORTS for the one phenomenon with a control (PL05 split);** otherwise **UNTESTED** — see §4 |

**Tally (axis C, where the thesis is falsifiable):** SUPPORTS — SYNTH-EPG3, NEWDATA02, SYNTH-EPG2,
SYNTH-EPG, NSE03, NEWDATA01, BV01, PL05-split (**8**). COUNTER — **0**. NEUTRAL/not-a-C-test —
NSE02, NSE04 (axis B), FLY12 (axis A). UNTESTED — the bulk of the plasticity value-add.
**No committed OBRI result counters the axis-C thesis.** The apparent counterexamples (FLY12, NSE04)
live on **different axes** — which is exactly why the 3-axis split is load-bearing.

---

## 3. The adversarial core: are FLY12 and NSE04 *really* not counterexamples?

This is where over-claiming would happen, so test it hardest.

**FLY12 — genuinely a counterexample, but for axis A, and that is honest.** It shows the specific
wiring is **required** for correct routing (taste→SEZ, odor→antennal-lobe), with a scramble at
+0.58 vs real +5.29. There is **no "generic model of the matched class" that preserves routing
without the wiring** — routing *is* the wiring. So FLY12 cannot be an axis-C test at all; it is the
cleanest demonstration of axis A. The thesis **predicts** FLY12 (it explicitly grants axis A). What
FLY12 forbids is the lazy over-generalization "the connectome never adds value" — that stronger
claim is **false**, and this doc does not make it. *Honest limit on FLY12 itself: held-out
ANATOMY, not held-out ACTIVITY; command-output is not a clean null (SEZ hub-dense); n=1 fly.*

**NSE04 — the subtle one; it does NOT secretly refute axis C.** NSE04 shows real wiring beats a
**degree+E/I-preserving scramble** on 10–13/14 dynamical signatures. That is an **axis-B** result:
higher-order *placement* sets the dynamical regime (ignition, near-criticality, low-dimensional
assemblies). But the NSE04 null is a **structure-destroying scramble**, not a **competent generic
model of the near-critical/ignition class**. NSE04 never asks "would a *generic* near-critical
recurrent network of matched class reproduce these dynamics as well as the real wiring?" — so it
**does not test axis C**. To make NSE04 an axis-C test one would need a generic competent null (e.g.
a maximum-entropy near-critical network matched on branching ratio and assembly count) and a
**biological** dynamical target to predict. Neither exists here. **Classifying NSE04 as COUNTER to
the axis-C thesis would be the exact conflation the thesis warns against.** (It *is* a legitimate
counter to the over-claim "summary statistics capture everything" — but nobody is claiming that.)

**Why the distinction is not a dodge.** The scramble/degree null and the competent-generic null
answer different questions. Real-beats-scramble (NSE04, NEWDATA01, FLY12) says *structure is not
random* (true). Generic-beats-or-ties-real (EPG3, NEWDATA02, NSE03, EPG2) says *the structure's
specific geometry adds no predictive value a competent generic of the same class lacks* (also true).
Both can hold simultaneously, and in OBRI they do.

---

## 4. UNTESTED — flagged honestly (the biggest gap)

The plasticity program (PL02–PL13, BV01) uses the **real** MB wiring throughout and produces
genuine results (bidirectional Davidson split, Yamada PPR held-out prediction PL03, Handler
timing composition PL09). **But the axis-C question — does the *specific* MB wiring confer
predictive value over a *generic competent* MB-class model? — was almost never run as a control.**

- **The one control that exists:** PL05's anatomy-shuffle shows the **bidirectional split** survives
  shuffling KC→MBON (658↑/55↓ vs 619↑/94↓) → that *phenomenon* does not need real anatomy
  (**SUPPORTS** axis C for that one statistic). PL05 also notes the **compartment-localization**
  claim *does* need anatomy (axis A).
- **What is UNTESTED:** whether the real wiring beats a generic-matched-class MB (random KC→MBON
  matched for sparsity + per-compartment convergence, real PAM/PPL1 valence labels) on the
  **held-out biological** predictions — **PL03 (Yamada PPR), PL08/PL09 (Handler timing).** These are
  the results most likely to *look* like "the connectome predicts biology," and the generic-class
  null that would isolate whether the **specific wiring** (vs the *class* + the rule) carries the
  prediction **has not been run.** Until it is, the plasticity program's axis-C status is **UNKNOWN,
  not SUPPORTS.** Flag this explicitly in any technical-report framing.
- **Also untested at axis C:** NSE04 (no competent-generic-class null, no biological target); the
  human-neuron results (HUM02/02b: AdEx>LIF is a *mechanism-class* finding, orthogonal to wiring).

---

## 5. Generality — honest limits (this is a hypothesis, not a law)

- **n is small and clustered.** The axis-C support is essentially **two circuit families**: the
  **central complex** (EPG/PEN ring attractor — NEWDATA01/02, SYNTH-EPG/EPG2/EPG3) and the
  **mushroom body** (NSE03 capacity, PL05 split, BV01). Plus synthetic scaling (NSE03). That is
  **~2 real circuits, one species (Drosophila), several in-silico constructs.** Calling this a
  general law would be unjustified.
- **Fly-centric.** Every axis-C datapoint is *Drosophila*. No mammalian/human circuit has an
  axis-C test (human results are single-neuron mechanism, not wiring-vs-generic).
- **Synthetic-heavy.** SYNTH-EPG/EPG2/EPG3 and NSE03 are **in-silico** (`synthetic_validation`),
  not biological. The two **biological** axis-C datapoints (NEWDATA01/02) are **data-limited**
  (noisy ER→EPG routing, non-public ER receptive fields) and could flip if better measurements
  arrive — NEWDATA02 itself preserves the epistemic scope "does NOT establish the connectome is
  fundamentally INCAPABLE."
- **Direction-of-selection caveat.** The EPG synthetic tasks are structurally cue-like
  (SYNTH-EPG2's "faithful" compass is near-identity to the cue), which *favors* generic cue
  baselines over *any* routing. EPG3's path-integration task was built precisely to remove that
  bias — and the generic *still* won — which is the strongest single piece of support, but it is
  one synthetic task.
- **Therefore:** this is a **well-supported working hypothesis within fly CX+MB**, an
  **observation** that recurs across every case where the right comparison (competent generic of
  the matched class) was actually run. It is **not** an established cross-species law, and the
  plasticity axis-C question is open.

---

## 6. The single decisive experiment

**The thesis's own falsifier defines it:** find (or construct) a circuit + task where the
**specific** wiring is *theoretically predicted* to beat the generic class, give the generic class
a fair competent instantiation, and score on **held-out biological** activity/capacity.

**Most decisive + most reachable within OBRI (fills the §4 gap directly):**

> **Run the generic-matched-class null on PL03 (Yamada held-out PPR prediction).** Build a
> **generic MB-class model** — random KC→MBON connectivity matched to the real wiring's **sparsity,
> per-compartment convergence, and E/I**, with the *same* frozen plasticity rule and real PAM/PPL1
> valence labels — and ask whether the **real FlyWire wiring** predicts the held-out cGMP/LTP PPR
> direction (observed −25%, band [−87,−12]%) **better than the generic class**.
> - If the real wiring **beats** the generic class (paired CI excludes 0) → **axis-C FALSIFIED** for
>   plasticity: the specific MB wiring *does* carry predictive value. OBRI's framing must change.
> - If it **ties** the generic class → **axis-C CONFIRMED** and generalized beyond CX: the prediction
>   comes from the *class* + the rule, not the specific wiring. (PL05's split-shuffle predicts this
>   outcome.)

This is decisive because PL03 is OBRI's **strongest "connectome predicts biology"-looking**
plasticity result, it is **already data-grounded** (Yamada summary), and the generic-class null is
**constructible from existing code** (the PL05 shuffle machinery + sparsity matching). It converts
the biggest UNTESTED claim into a SUPPORTS or a COUNTER.

*Secondary, higher-value but data-blocked:* promote **FLY12** from held-out anatomy to held-out
**activity** — a stimulus-locked taste-evoked GCaMP recording, specific wiring vs a generic
"correct-sensory-entry + diffusion" model. This tests whether axis A's routing advantage **survives
into activity prediction** against a competent generic. Blocked on a public stimulus-locked fly
recording with evoked SNR (the standing FLY08c/FLY10 external gap).

---

## 7. Implication for OBRI's scientific identity + the technical report

**OBRI's honest contribution is NOT "the connectome predicts activity better than simple baselines."**
It repeatedly does **not** (NEWDATA01/02, FLY08b/09, EPG arc). The honest contribution is sharper and
more defensible:

> **OBRI characterizes *which architecture class* a circuit implements (axis B) and *where its
> signals route* (axis A) from structure alone — and it is rigorous about *when the specific wiring
> adds predictive value over a competent generic of that class* (axis C), with its failures left
> visible.** Across fly CX and MB, the recurring finding is that the specific wiring buys the
> **class** and the **routing**, while a **generic competent model of the matched class equals or
> beats** the specific wiring for **activity and capacity** — sometimes the specific geometry is a
> handicap (EPG3's heading-gain distortion; NSE03's sub-ideal code; BV01's wrong-sign gradient).

**Framing rules this implies for the technical report:**
1. **Separate the three axes explicitly** whenever reporting a connectome result. A "connectome
   beats scramble" headline (FLY12, NSE04, NEWDATA01) is an **axis-A/B** claim and must not be
   written as "the connectome predicts activity."
2. **Report the competent-generic baseline, not just the scramble/degree null.** The scoreboard's
   most valuable discipline (OBRI-RC-FLY-ACTIVITY: credit only for beating raw-cue AND low-pass,
   not just the scramble) should be the **default** standard everywhere.
3. **State the axis-C question as open for plasticity** (§4) rather than implying the real MB wiring
   is doing the predicting.
4. **Lead with the capability/limit characterization, not a prediction win.** OBRI's credibility
   comes from EPG3-style load-bearing nulls and preserved negatives (BV01, FLY09, NEWDATA02), not
   from any claim that the connectome out-predicts simple baselines on biological activity.

**Bottom line:** the EPG arc's result **generalizes as a working hypothesis** across every OBRI case
where the competent-generic comparison was actually made (axis C: 8 SUPPORTS, 0 COUNTER) — while
**axes A and B show the specific wiring genuinely matters** (FLY12, NSE02/04). The thesis is
**precise, falsifiable, currently unfalsified on axis C, and bounded to ~2 fly circuit families**.
Its single most informative next test is the **PL03 generic-class null**, which would either
falsify axis C for plasticity or extend it beyond the central complex.

---

*Synthesis only. Sources: `docs/SCOREBOARD.md`; `docs/research/{SYNTH_EPG3_PATH_INTEGRATION,
SYNTH_EPG2_ROUTING_FIDELITY,SYNTH_EPG_CAPABILITY,NEWDATA01_EPG_PREDICTION,NEWDATA02_RECURRENT_DYNAMICS,
FLY12_SENSORY_ENTRY,SCALING_EMERGENCE,NEURAL_SCALING,FLY_PREDICTION_DIAGNOSIS,BV01_STAHL_VALIDATION}.md`;
plasticity docs PL02/PL05. No artifact, baseline, or scoreboard modified.*

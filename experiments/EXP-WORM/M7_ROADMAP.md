# EXP-WORM M7 — Evidence-Backed Fidelity Roadmap (2026-11-23)

> ## ⚠️ HONESTY CORRECTION (owner, 2026-11-23) — read first
> The campaign result is that the measured anatomical connectome is **NOT sufficient, in the tested models**, to
> reproduce the worm's function. This does **NOT** conclusively establish that **measured functional synaptic
> weights are the ONLY missing ingredient** — missing **sensory transduction, body mechanics, neuromodulation,
> model structure, and calibration** could also contribute. Functional weights are the **LEADING CANDIDATE, not a
> proven sole cause.** Wherever this doc (below) calls functional weights "THE binding gap," read it as "the leading
> candidate among several." The result strengthens the case for **obtaining functional measurements** over another
> enormous parameter search — and the next milestone is a **controlled test** that adding an independently-measured
> property improves prediction over connectome-only (with a placebo control), NOT an assumption that it will.

**Milestone M7:** what biological measurements/mechanisms most directly limit further digital-worm fidelity.
Director synthesis over the campaign's verified results + the prior OBRI mission findings. Honest separation of
**engineering capability** (what we built) from **biological fidelity** (what the measured connectome can support).

## What the campaign built (engineering capability — real, reproducible)
A biologically-grounded, closed-loop, GPU-accelerated digital *C. elegans*: the **measured** Cook-2019 connectome
(302 neurons, 3709 chem / 2196 gap / NMJ map) → graded-potential NS → 24-seg neuromechanical body → proprioceptive
feedback → NS (M1–M3, director-reproduced). A verified GPU-batched sim (owner's thesis confirmed: ~24× at B=1e4,
5e5 worms/kernel) enabling thousands-of-candidate inference. All params remain **[INFERRED]** — a running sim ≠ a
reconstructed worm.

## The decisive finding: a THREE-WAY CONVERGENCE on one binding gap
Three orthogonal methods, run this campaign + prior, independently reach the **same** conclusion — the
**count-based connectome lacks the measured FUNCTIONAL synaptic weights (sign/gain) needed to reproduce either
behavior or neural responses**:
1. **Embodied locomotion (M4):** fitting the tractable parameters (B-LOCO, 161,200 evals) AND adding the one
   evidence-justified body-side mechanism (B-MUSCLE, muscle-activation dynamics, 131,200 evals) → **0 coordinated
   crawls / ~292,000 evaluations**, max wave coherence 0.107, uncorrelated with every parameter. The connectome
   cannot self-organize a locomotor wave.
2. **Neural identifiability (M5):** GPU-batched ABC inference vs the real DANDI:001075 interventional atlas →
   held-out model **0.0889 < stim-only 0.1291** (worse), **significantly worse on the ≥2-hop stratum** (Δ−0.0586,
   CI excl 0). The posterior constrains one excitability ridge but the forward model mispredicts.
3. **Prior OBRI neural-prediction line:** SNSR-02 beyond-first-hop bounded-negative (Δ_DEEP CI incl 0); the three
   CAUSAL-TWIN negatives; the reproduced-Creamer-LDS / causal-2hop analysis. "Anatomy under-predicts function."

**This is not a model-complexity or compute limit, and not a missing *mechanism* for core locomotion** (the three
validated locomotion models crawl without neuropeptides/plasticity; D2). It is a **MEASUREMENT limit.**

## Ranked limiting factors (what most limits fidelity → next measurements)
| rank | missing measurement | evidence it's binding | how to obtain (owner-gated new data) |
|---|---|---|---|
| **1** | **Per-edge measured FUNCTIONAL synaptic weights** (sign + gain), not raw synapse counts | M4 (no crawl), M5 (underpredicts, ridge degeneracy), SNSR-02, causal-2hop | the **causal 2-hop dissection** (already prepared, `EXP-CAUSAL2HOP/OUTREACH_DRAFT.md`, owner-gated); + a co-registered functional-weight atlas |
| **2** | **Inhibitory (GABAergic) conductance class** — the single least-identifiable param (gsyn_inh std_ratio 0.60) | M5 posterior (gsyn_inh railed; only ~26 GABA neurons weakly informed) | **NT-class-specific GABAergic optogenetic perturbation** |
| **3** | **Gap-junction conductances** (to collapse the dominant gsyn_exc~ggap ridge, |r|≤0.97) | M5 posterior ridge | **gap-junction-blocker intervention** (+ electrical-coupling measurement) |
| **4** | **Per-cell / per-class electrophysiology** (uniform BlindGuess conductances today) | D2 (D-class); M2 amplitude ceiling (mammalian analogue) | conductance **voltage-clamp** (EXP-NI03, d′≈199) |

## What is NOT the limit (do not pursue)
Richer model on existing data · more compute/GPU · neuropeptide "wireless" layer for core locomotion (modulatory,
31k unidentifiable edges) · more parameter search (292k evals exhausted the tractable box) · another simulator.
Adding any of these without new measurement would be unsupported complexity.

## Convergence with the mission
The digital-worm campaign — a **complementary, open-data path** — independently arrives at the **same owner-gated
measurement** the neural-reconstruction track already identified: measured functional/causal connection strengths.
Both the worm's *behavior* and its *neural responses* are blocked by the same missing data. This strengthens the
case behind the standing, owner-gated causal-2hop proposal (DO-NOT-SEND) — the single highest-leverage measurement.

## Honest status
The worm is **built, reproducible, and diagnostic**: it demonstrates precisely what biology is missing rather than
faking a crawl or overclaiming a fit. That is the campaign's intended deliverable. Further fidelity is
**measurement-gated**, not engineering-gated.

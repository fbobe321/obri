# EXP-GN04 — Fitting the generative network to biological fMRI: results

**Date:** 2026-11-11 · **PRD:** v1.7 Workstream G4 · **Status:** first central result
(held-out; honest negative) · **Evidence:** `heldout_prediction`

> Can a biologically inspired recurrent population network be calibrated to NSD
> responses and then predict **withheld** images — and does the biological recurrence
> help versus simpler models? Scope is **trial-response** (NSD betas are GLM amplitude
> estimates, not a time-series), so the network's per-trial observable is its
> **fixed-point population activity** (Wilson-Cowan steady state). The target beta is
> never injected; held-out prediction is driven by stimulus features only.

## Setup
- subj01, nsdgeneral ROI: 3,739 images, 15,724 voxels (11,801 reliable, single-rep
  ceiling > 0.1). Held-out = 20% of images (747), disjoint by image.
- Stimulus features = 11 low-level/Gabor descriptors (reused from EXP-TB02, CPU).
- Voxels clustered into 8 populations (correlation k-means on train responses).
- Fitted, small & interpretable (PRD §8.2): a feature→drive linear map, a drive gain, a
  coupling gain G, a per-population affine readout. Neuron/network constants fixed at the
  EXP-GN02 operating point. Two network variants: **recurrent** (Wilson-Cowan steady
  state, c_EE=16, coupling G free) vs **no-recurrence** ablation (c_EE=0, G=0 → a single
  static E/I nonlinearity).

## Results (held-out)

**Population level** (mean correlation over 8 populations, 747 test images):

| model | held-out r | note |
|---|---|---|
| M0-mean | +0.000 | floor (no stimulus) |
| **M0-linear encoder** | **+0.239** | strong baseline |
| GEN-norecur (static nonlinearity) | +0.208 | slightly below linear |
| GEN-recurrent (fitted G=+0.176) | +0.111 | **worse than its own ablation** |

**Voxel level** (11,801 reliable voxels; single-rep noise ceiling mean 0.232):

| model | held-out r | % of ceiling |
|---|---|---|
| M0-linear encoder | 0.139 | 60% |
| GEN-recurrent | 0.087 | 37% |

## Interpretation — honest partial falsification of H2 at this scale

At **trial-response scale**, imposing biological recurrent dynamics (as parameterized
here) did **not** improve held-out prediction over a linear encoder, and in fact
**degraded** it relative to the static-nonlinearity ablation. **H2 (biological
organization improves prediction) is not supported here.** This is an acceptable,
informative negative (AC-5), and it is exactly the "fidelity must be earned" test the
PRD demands — a more biologically detailed model must justify its complexity (PRD §9).

## Failure analysis (PRD §8.6 — before adding any neurons/parameters)

Why recurrent < no-recurrence < linear? Candidate causes, ranked by likelihood:
1. **Saturating operating point.** The Wilson-Cowan steady state compresses toward its
   ~0.5 plateau, shrinking the dynamic range and discarding near-linear feature
   information that the betas mostly carry. The static sigmoid compresses less; a pure
   linear map not at all — consistent with the ordering observed.
2. **Coupling blurs population-specific signal.** Fitted G=0.176 mixes populations, and
   the population targets are fairly separable linearly, so mixing *removes* signal here.
3. **Trial-response data under-tests recurrence.** Recurrent dynamics express over
   **time**; a single scalar amplitude per trial cannot reward temporal structure. The
   fair test of recurrence needs **time-series** fMRI (deferred, per GN01/§5.2) — this
   result does **not** show biology is useless, only that steady-state recurrence adds no
   predictive value for scalar betas.
4. **Fit non-convexity.** The recurrent objective is more non-convex than the linear/
   static ones; some gap may be optimization, not model capacity.

**Not done (deliberately):** we did **not** add neurons, populations, or free parameters
to chase the linear baseline (PRD §8.6/§19). The productive next steps target the
*causes*, not the score.

## What this satisfies / next
- **AC-4** calibrated without injecting withheld targets ✓ · **AC-5** meaningful held-out
  evaluation (negative) ✓ · **AC-6** compared M0/linear/static/recurrent ✓.
- **EXP-GN05**: controlled architecture comparison with operating-point sensitivity
  (vary the WC working point off saturation; test whether recurrence ever helps scalar
  prediction) + add the M2 spiking steady-state as a point of comparison to M1.
- **EXP-GN06 + time-series dataset**: the decisive test of recurrence is temporal — novel
  stimuli, autonomous persistence, perturbation — which scalar betas cannot provide.
- **Headline (honest):** biological recurrence has **not yet** earned its place in fMRI
  prediction; at trial-response scale a linear encoder reaching 60% of the noise ceiling
  is the model to beat, and the generative network must beat it on a test it is actually
  suited to (temporal dynamics), not on scalar amplitudes.

## EXP-GN05 — architecture + operating-point sensitivity (diagnosing GN04)

Directly tests the §8.6 failure hypotheses on equal held-out biology (same cache; a
different random split, so the linear baseline here is +0.185 at population level).

**Q1 — was GN04's gap the saturating operating point?** Sweeping the sigmoid sharpness
a_E (softer = more linear transfer):

| static-gen a_E | held-out pop r |
|---|---|
| 1.3 (default) | +0.170 |
| 0.8 | +0.164 |
| 0.4 | +0.163 |
| **0.2 (soft)** | **+0.173** |
| *M0-linear* | *+0.185* |

At a soft operating point the static generative model reaches **+0.173 vs linear +0.185 —
a near-tie (−0.012)**. So EXP-GN04's large recurrent-vs-linear gap was **substantially the
saturating Wilson-Cowan operating point**, not a fundamental defect (hypothesis #1 largely
confirmed).

**Q2 — does recurrence ever beat the static model on scalar betas?** At the best operating
point (a_E=0.2):

| model | held-out pop r |
|---|---|
| static-gen | +0.173 |
| recurrent, no coupling (c_EE=16) | +0.165 |
| recurrent + coupling (fitted G=+2.59) | +0.166 |

**Recurrence adds nothing** (0.166 ≤ 0.173). This matches the theory: a monotone transform
of a linear feature map cannot exceed a linear encoder when the target is well-predicted
linearly, and coupling only mixes linearly-separable populations.

## Settled conclusion (EXP-GN04 + GN05)

On **trial-response (scalar-beta)** data the generative models are **capped by the linear
encoder (~60% of the noise ceiling)**; neither a better operating point nor recurrent
coupling exceeds it. This is not a defeat for the generative program — it is a precise
statement of **where scalar fMRI cannot discriminate architectures**. Biological recurrence
must be evaluated where it can pay off: **temporal dynamics, perturbation response, and
autonomous activity** (EXP-GN06), which require a **time-series fMRI dataset** (Track D).
The strongest justified next investment is therefore acquiring a bounded time-series
dataset, not scaling the spiking network. (Matching betas remains at most
`heldout_prediction`, never reconstructed cognition — PRD §16.)

## EXP-GN07 — biological TEMPORAL validation (Narratives pieman time-series)

The decisive test the arc pointed to: continuous BOLD, where recurrence *can* express.
Drive the generative network with the **speech envelope** of the "pieman" story →
population activity → HRF → predict a **held-out repeat** (fit sub-001 run-1, predict
run-2; identical stimulus, independent noise). 8,924 responsive voxels
(run1↔run2 reliability > 0.2), noise ceiling 0.306.

| model | held-out r | % of ceiling |
|---|---|---|
| M0-mean | 0.000 | 0% |
| LINEAR-HRF encoder (envelope⊛HRF +lags) | 0.030 | 10% |
| GEN-M1 (recurrent, fitted gain/G/a_E) | 0.035 | 11% |

**Honest reading — this is stimulus-limited, not dynamics-limited.** Both models predict
held-out narrative BOLD **poorly** (~10% of a reliable 0.306 ceiling). The 0.035-vs-0.030
difference is at the floor and **not meaningful**. The bottleneck is the **stimulus
representation**: the raw acoustic envelope captures loudness, but reliable narrative
responses are dominated by **linguistic/semantic** content the envelope does not carry
(and the responsive-voxel set spans higher-order language regions, not just early
auditory cortex). So EXP-GN07 **validates the end-to-end temporal pipeline**
(envelope → recurrent network → HRF → held-out BOLD) but **does not yet adjudicate
recurrence** — neither model has enough stimulus signal to separate them.

Also note (biophysics): at the BOLD/TR scale (1.5 s) the network settles within a TR, so
fast neural recurrence (ms) is largely washed out and the slow structure is hemodynamic —
further reason this envelope-driven test under-tests recurrence.

**Next (to actually test recurrence temporally):**
1. **Richer stimulus features** — word/semantic embeddings from the pieman transcript
   (the real driver of narrative BOLD), so the encoding models reach a useful fraction of
   the ceiling and the generative-vs-linear comparison becomes informative.
2. **Restrict to early auditory cortex** (where the envelope drives strongly) vs
   higher-order regions, to separate where a simple drive suffices.
3. **Slow-integration variant** — give the network second-scale time constants so recurrent
   temporal integration can leave a BOLD signature; compare to the instantaneous model.

## EXP-GN07b — richer acoustic stimulus confirms GN07 was stimulus-limited

Priority-2 follow-up: replace the broadband envelope with a **12-band cochleogram**
(tonotopic spectral envelope; no transcript needed). Same held-out design (fit sub-001
run-1, predict run-2), same responsive ROI, linear-HRF encoder:

| stimulus model | held-out r | % of ceiling |
|---|---|---|
| broadband envelope (GN07) | 0.024 | 8% |
| **12-band cochleogram** | **0.136** | **44%** |

A richer acoustic model lifts prediction **~6×** (+0.112), reaching **44% of the noise
ceiling** — confirming GN07's diagnosis that the *stimulus representation*, not the model
class, was the bottleneck. The remaining gap to ceiling is plausibly **lexical/semantic**
(the real driver of narrative BOLD) plus nonlinearity. **Lexical/semantic features are
data-blocked**: the Narratives word-level forced alignments (Gentle `align.json`) are not
in the public OpenNeuro/GitHub release (only on the authors' internal cluster), so they are
not fabricated here. With a 44%-of-ceiling stimulus signal now in hand, the
generative-vs-linear *recurrence* comparison can finally be run on a non-trivial signal
(future EXP-GN07c) — but **only** on genuine features, never by manufacturing slow dynamics
to favor recurrence (per directive §2).

## EXP-GN07c — recurrence vs linear on the cochleogram, with the right controls

With a 44%-of-ceiling stimulus (cochleogram), does recurrence finally beat linear? Two
controls were decisive: a **no-recurrence static-nonlinearity** model (to attribute any gain)
and a **held-out-STIMULUS** test (fit TRs 0–200, predict unseen TRs 201–299), alongside the
usual held-out-RUN (fit run-1, predict run-2 — *shared stimulus*).

| model | held-out RUN | held-out STIM |
|---|---|---|
| LINEAR-HRF | 0.328 | **−0.131** |
| GEN static (no recurrence) | 0.347 | −0.085 |
| GEN recurrent | 0.370 | −0.011 |

A naive first run (held-out RUN only) showed recurrent > linear by +0.15 and would have been
reported as "recurrence helps." **The controls overturn that:** on held-out STIMULUS **every
model scores ≤ 0** — none generalizes to unseen stimulus at this scale (1 subject, 300 TRs,
acoustic-only). Recurrence only makes the failure *less negative* (−0.13 → −0.01). The
held-out-RUN scores (~0.33–0.37) were **inflated by the shared stimulus across runs** — the
exact artifact the project lead warned about ("a nearly perfect fit could obscure substantial
ambiguity"). **Honest null: the recurrence question stays unresolved; and the standard
held-out-RUN metric substantially overstates generalization.** No slow dynamics were added to
favor recurrence (directive §2).

**Methodological lesson (now standing policy):** evaluate temporal fMRI models on held-out
**stimulus**, not merely a held-out repeat of the same stimulus.

## Settled headline across GN04/GN05/GN07
Across both scalar (NSD betas) and temporal (Narratives) biological tests, the generative
models **tie, and do not yet beat, strong linear baselines** — on scalar data because
architecture is unidentifiable from a scalar amplitude, and on this temporal data because
the acoustic-envelope stimulus model is too weak to drive any good prediction. Biological
recurrence has **not yet earned its place**; the productive levers are **stimulus
representation** and **where/at-what-timescale** the test is run — not scaling the network.
Every number is `heldout_prediction`; none is evidence of reconstructed cognition (§16).

## Reproduce
```bash
.venv/bin/python experiments/EXP-GN04/exp_gn04_fit_biological.py   # caches features on first run
.venv/bin/python experiments/EXP-GN05/exp_gn05_architecture_comparison.py   # reuses the cache
.venv/bin/python experiments/EXP-GN07/exp_gn07_temporal_validation.py   # Narratives time-series
```

# BWSI-04 — Static Biological Checkpoint Reconstruction (the minimum-measurement frontier)

**OBRI / BWSI Phase II experiment EXP-BWSI04 (P0, FLAGSHIP).** 2026-11-17.
**Evidence class:** `synthetic_validation` / in-silico (Question B — sufficiency of a *simulated
measurement process* for a MODELLED circuit). **e3_biological:** `not_evaluable` (no biological
preserved-tissue weight recovery; DATA-BLOCKED).
**Code:** `experiments/EXP-BWSI04/exp_bwsi04.py` · `result_bwsi04.json` · `tests/test_bwsi04.py`.
Builds on **BWSI-03** (the W2+ pre/post decomposition) and **BWSI-05** (the preservation matrix),
reusing CHKPT01 / PL01 / PL04 / PL18 / `plastic_synapse` **read-only**.

> **Honesty boundary (load-bearing — read first).** This is **in-silico only**. A successful
> synthetic reconstruction demonstrates **ONLY the properties of its SIMULATED measurement
> process**; it does **NOT** establish that real preserved tissue exposes the same information.
> Question A (where real memories live / what real tissue retains) stays **DATA-BLOCKED**. **No
> mind-upload / "read a brain's weights" / captured-a-memory claim.** The reconstruction agent
> receives **NO hidden parameters** — only simulated preserved-tissue measurements + their stated
> noise model, enforced per channel by a key-set barrier. The headline result is deliberately
> **anti-overclaim**: pure structure is insufficient, and even limited living calibration does not
> fully reconstruct the memory in this modelled process.

---

## The question
Can measurements **resembling what preserved tissue could reveal** recover the HIDDEN learned state
of a simulated circuit well enough to reconstruct its memories — **retention** of multiple stored
associations (incl. a **rarely-activated** one), responses to **unseen inputs**, and **continued
learning** — versus the full ground truth? Deliver a **minimum-measurement frontier**.

## Setup (ground truth, then freeze)
Ground-truth = the PL01 **gamma1pedc** MB compartment (REAL FlyWire structure: 263 PN → 4032 KC →
2 MBON, 2 DAN, 4214 KC→MBON edges) **and** an independent generic competent-matched KC→MBON
topology — **2 circuits × 5 seeds = 10 independent reconstruction instances**. Each is trained by
the frozen `plastic_synapse` LOCAL rule (PL04 protocol) on **two well-trained memories (A, B)** plus
a **rarely-activated memory (R)** (2 vs 8 trials), for **both** `three_factor` (primary) and the
bidirectional **`magnitude_dependent`** (Davidson) rule. The trained state is frozen. The
reconstruction runs in a **separate** sim and sees only simulated measurements.

### The hidden latent (per KC→MBON synapse), and why structure cannot read it (anchored in BWSI-05)
Extending BWSI-03's **W2** pre/post split with the BWSI-05 **release** row:
- **postsynaptic gain `g`** — the learned memory. Has a **noisy, fixation-biased structural
  correlate** (synapse size → receptor count → high-res receptor). *Recoverable in pattern,
  increasingly well S1→S3.*
- **structural baseline `w0`** — col-normalised contact efficacy (geometry). *Measurable.*
- **functional release probability `p_rel`** — scales the functional weight (`w_eff = g·w0·p_rel`)
  and (for the Davidson rule) sets the **plasticity SIGN**. It is driven by an **independent**
  active-zone feature **plus an irreducible random component**, and is **NOT a function of contact
  count**. Per **BWSI-05 Rows C/H**, release probability has **no demonstrated static structural
  correlate** (it is transient; AZ *size* is a capacity proxy whose link to functional release is a
  *living* correlation). *Not recoverable from pure structure.*

## The measurement ladder (simulated preserved-tissue observables)
| Channel | Observables | Biological assumption (BWSI-05) |
|---|---|---|
| **S0** anatomy only | connectivity + one population-average efficacy | connectome structure (Rows A) — **FLOOR** |
| **S1** synapse morphology | contact count + synapse **size** (noisy, fixation-biased POST proxy) | Row B; size↔weight is a living correlation never shown to survive fixation (Row H) |
| **S2** + molecular markers | + **receptor count** (strongest POST proxy) + AZ marker (capacity) | Row D (SDS-FRL); AZ marker ≠ functional release (Row C) |
| **S3** enhanced structural | + high-res receptor + AZ size + dendrite position | best POST estimate; still **no release probability** (Rows C/H) |
| **S4** + living calibration | + **K≈32 paired living recordings** anchoring structure→function | the BWSI-06 design target; the only route to the release factor |
| **S5** full model state | the ground-truth latent | **UPPER BOUND — inaccessible to the reconstruction** |

The forward map is **lossy, noisy and fixation-biased** (safeguard 2): size = `softplus(gain) ×
log-normal fixation + additive noise`. The reconstruction's **assumed inverse** (linear-in-log
residual + a processing-library gain prior; a supervised structure→release regression at S4) is a
**different generative family** (safeguard 3) — it **FITS**, it does not invert a known closed form.

---

## The minimum-measurement frontier (fidelity vs the full ground truth; mean [95% CI], n=10)

Fidelity = behavioural agreement with GT, normalized by the S0 floor (0 = floor, 1 = exact GT).

### `three_factor` (primary; depression-only, reads **no** presynaptic sign variable)
| Channel | retention | **rare** memory | unseen inputs | continued learning | GT-sign |
|---|---|---|---|---|---|
| S0 floor | 0.00 | 0.00 | 0.00 | 0.00 | 10/10 |
| S1 | 0.11 [0.04,0.18] | 0.11 | 0.09 | 0.12 | 10/10 |
| S2 | 0.25 [0.17,0.33] | 0.23 | 0.17 | 0.24 | 10/10 |
| **S3** | **0.76 [0.73,0.80]** | 0.66 | 0.70 | **0.77 [0.74,0.81]** | 10/10 |
| **S4** | 0.76 [0.72,0.79] | 0.66 | 0.69 | 0.77 [0.73,0.80] | 10/10 |
| S5 ceiling | 1.00 | 1.00 | 1.00 | 1.00 | 10/10 |

### `magnitude_dependent` (Davidson; bidirectional, SIGN set by the presynaptic release scale)
| Channel | retention | **rare** memory | unseen inputs | **continued learning** | GT-sign |
|---|---|---|---|---|---|
| S0 floor | 0.00 | 0.00 | 0.00 | 0.00 | **2/10** |
| S1 | 0.21 [0.09,0.32] | 0.38 | 0.29 | 0.78 [0.74,0.82] | 9/10 |
| S2 | 0.31 [0.18,0.44] | 0.46 | 0.29 | 0.80 [0.75,0.85] | 8/10 |
| S3 | 0.63 [0.50,0.76] | 0.60 | 0.60 | 0.88 [0.86,0.90] | 10/10 |
| **S4** | 0.77 [0.72,0.83] | 0.68 | 0.77 | **0.96 [0.94,0.97]** | 10/10 |
| S5 ceiling | 1.00 | 1.00 | 1.00 | 1.00 | 10/10 |

**Frontier (≥ 0.90 of GT, floor-normalized; continued also requires GT-sign on all 10 instances):**
| Rule | retention | rare | unseen | continued learning |
|---|---|---|---|---|
| `three_factor` | — (best S3/S4 0.76) | — | — | — (best S4 0.77) |
| `magnitude_dependent` | — (best S4 0.77) | — | — | **S4** |

---

## Headline
- **No pure-structure channel (S1–S3) suffices for any axis.** Structure recovers the memory
  **PATTERN** increasingly well — gain-pattern correlation rises S1→S3 (`three_factor` 0.20→**0.90**;
  `magnitude_dependent` 0.17→**0.74**) — but the **functional MAGNITUDE** (efficacy scale + release)
  is **not** structurally legible, so behavioural fidelity plateaus at **~0.5–0.76** and the 0.90
  bar is **never reached by structure alone**. (The directive warned: *if structure alone suffices,
  scrutinize for a leak.* It does **not** suffice here.)
- **The presynaptic/release factor is the bottleneck.** This is exactly BWSI-05's central finding
  (release probability has no demonstrated static correlate), and it is sharpest for the **Davidson
  rule**, whose plasticity SIGN is set by the release scale — precisely BWSI-03's dissociation.
- **S4 living-tissue calibration closes the CONTINUED-LEARNING axis for the Davidson rule — but
  this positive is CONTINGENT and FRAGILE (reviewer F02; see §F02 below).** At the default
  measurement-physics setting it reaches **0.96 [0.94, 0.97]** (GT-sign 10/10 → frontier = **S4**),
  but a sensitivity sweep shows this holds **only** when the release factor carries LOW unexplained
  variance / is structurally legible. Under a **BWSI-05-consistent regime** (substantial release
  variance with weak/absent static correlate) S4 **falls to ~0.82–0.88, below the bar** — the
  positive **evaporates**. It is reported as an assumption about measurement physics, **not** a
  demonstrated capability.
- **Retention / unseen / rare remain just below sufficiency even at S4 (~0.66–0.77).** A handful of
  paired recordings substantially but **incompletely** reconstructs the *absolute* functional
  weights (irreducible per-synapse release + post-gain estimation residual). **Only the inaccessible
  full state (S5) reaches 1.0.** We do **not** claim the memory was reconstructed.

## Retention-sufficiency ≠ continued-learning-sufficiency (the BWSI-03 lesson, preserved)
For the Davidson rule, **continued learning reaches sufficiency (S4) while absolute retention does
not** — the living-anchored release factor fixes the plasticity *sign/direction* (so new learning
lands where GT lands) even though the absolute stored readouts stay bounded. The two axes are kept
distinct and are **not** averaged together.

## §F02 — Release structural-legibility sweep (the S4 positive is contingent & fragile)
The S4 positive rides the assumed AZ→release coupling `p_rel = 0.72 + az_coef·(az−0.5) + N(0,rand_sd)`,
where `az` is exposed near-cleanly at S3/S4. The default (`az_coef=0.50, rand_sd=0.05`) lets one
structural feature explain ~89% of release variance — an **optimistic** assumption that **contradicts
BWSI-05** (release probability has NO demonstrated static correlate). We swept `az_coef ∈ {0.50, 0.25,
0.10, 0.0}` × `rand_sd ∈ {0.05, 0.15, 0.30}` and report S4 Davidson **continued-learning fidelity**:

| `az_coef` \ `rand_sd` | 0.05 | 0.15 | 0.30 |
|---|---|---|---|
| **0.50** | **0.95 ✓** (az expl. 89%) | 0.91 (sign 9/10) ✗ | 0.82 ✗ |
| **0.25** | **0.95 ✓** (68%) | 0.89 ✗ | 0.81 ✗ |
| **0.10** | **0.95 ✓** (25%) | 0.88 ✗ | 0.81 ✗ |
| **0.00** | **0.94 ✓** (0%, release near-constant) | 0.88 ✗ | 0.82 ✗ |

✓ = reaches 0.90 with GT-sign 10/10; ✗ = below the bar. **Where S4 breaks:** S4 reaches 0.90 **only
when `rand_sd=0.05`** (the irreducible release variance is tiny — including `az_coef=0`, where release
is near-constant so ignoring it is harmless). **As soon as release carries substantial UNEXPLAINED
variance (`rand_sd ≥ 0.15`) — the BWSI-05-consistent regime — S4 drops to ~0.82–0.88 for EVERY
coupling, including the favourable `az_coef=0.50`.** So the limiting quantity is the *unrecoverable*
release variance, not the coupling; and S4 then reverts toward the pure-structure S3 value (~0.88,
itself <0.90). **Conclusion:** the single positive result is **not robust** — under a realistic
weak/absent coupling with meaningful release variance, **even living-anchored structure does not
reliably recover the release factor**, consistent with BWSI-05. We keep the positive only as an
explicitly-contingent, optimistic-setting result.

## §F01 — Gain-prior robustness (disclosure + mismatch check)
**Disclosed:** `GAIN_PRIOR_SPREAD=0.19` numerically ~matches the `three_factor` TRUE trained-gain sd
(~0.195). It is used as a **reusable-processing-library population statistic** (the typical learned-gain
spread of the PL04 odor-association regime), not a per-instance secret. To show the **insufficiency
conclusion does not hinge on it**, we re-ran the structural channels (S3) with **mismatched** priors:

| gain prior sd | 0.10 | **0.19 (≈true)** | 0.35 |
|---|---|---|---|
| S3 retention, `three_factor` | 0.33 | 0.76 | 0.48 |
| S3 retention, `magnitude_dependent` | 0.47 | 0.62 | 0.51 |

**S3 retention stays < 0.90 for every prior and both rules** — pure structure is insufficient
regardless of the prior. (As expected, the matched 0.19 gives the *highest* structural fidelity, but
still bounded.) **Correction to earlier framing:** for `three_factor` the gain SCALE is therefore
**not** "biased until S4" (the matched prior already supplies a good scale); the bounding factor there
is the **noisy per-synapse gain PATTERN**, not a scale bias. Full grid in `result_bwsi04.json`
(`F01_gain_prior_robustness`, `F02_release_sensitivity_sweep`).

## Safeguard confirmations (director + independent reviewer will check)
- **No ground-truth leakage.** Per-channel key-set barrier + a stronger check that no structural
  channel carries a latent array (`g` / `p_rel` / `w0_true` / `bouton_true`) verbatim
  (`tests/test_bwsi04.py::test_no_ground_truth_leakage`). The reconstruction sees ONLY a channel's
  observables + stated noise.
- **Non-trivial inverse.** The softplus/log-normal forward map is a **different family** than the
  reconstruction's inverse; the structural reconstruction (S3) stays **strictly below** the S5
  ceiling in **10/10** instances (`test_nontrivial_inverse_structure_bounded_but_recovers_pattern`).
- **Adversarial decoy not exploited.** A morphological decoy **correlates** with the learned gain
  (r = 0.44 / 0.31) yet a **decoy-only reconstruction scores 0.0** on both retention and continued
  learning (correlation ≠ the functional information, echoing BWSI-02), and the credited
  `reconstruct()` **ignores** the decoy (identical output with it removed;
  `test_decoy_correlated_but_not_exploited`).
- **S0 floor fails; S5 ceiling exact** (`test_S0_floor_fails_and_S5_ceiling_exact`): the anatomy-only
  floor reproduces neither memory (fidelity 0; and fails the Davidson continued-learning SIGN on
  8/10 seeds), the full state reproduces the functional weights bit-exactly.

## Preserved negatives / honest caveats
- **`three_factor` reaches sufficiency on NO accessible channel** (best ~0.76): for the
  depression-only rule the limiting factor is the **noisy post-gain readout**, which neither more
  structure nor release calibration closes to 0.90. Reported, not hidden.
- **Even S4 does not reconstruct *retention* to sufficiency** for either rule. Living calibration is
  **necessary but not sufficient** for full reconstruction in this modelled process.
- The forward measurement model is a **modelling choice**; its parameters (noise levels, the
  AZ→release coupling, the fixation distortion) are documented defaults, **not** fit to biology.
- **This does NOT establish that real preserved tissue exposes the same information.** A lack of
  biological measurements is the standing limitation; Question A remains data-blocked.

## Relation to the program
Confirms the BWSI Q5 hypothesis **in silico**: pure static structure is bounded; the **release /
functional-efficacy** factor (BWSI-05's decisive, not-demonstrated row) is the reconstruction
bottleneck. **Limited living-tissue calibration** (the BWSI-06 design target) closes the
**continued-learning** axis for the Davidson rule **only under an OPTIMISTIC assumption that release
is structurally legible / low-variance (§F02)** — under the BWSI-05-consistent regime (release varies
with no static correlate) even living-anchored structure does **not** reliably recover it, and full
memory reconstruction remains out of reach of every *accessible* channel. Feeds BWSI-06 (the paired
recordings must target the release/functional factor **and** quantify its irreducible variance — the
quantity that decides whether S4 can close the gap at all) and BWSI-07/08 (which variables are needed
to *continue* learning vs merely *restore* a behaviour). **In silico only; a lack of biological
measurements remains an explicit limitation.**

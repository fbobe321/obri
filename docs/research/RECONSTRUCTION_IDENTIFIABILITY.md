# EXP-TC03 — Can we reconstruct the hidden network? Three-level equivalence

**Date:** 2026-11-11 · **PRD:** v1.7 §12 · **Status:** key synthetic result ·
**Evidence:** `synthetic_validation` (known ground truth; does NOT prove reconstruction of
a real human brain — §16)

> OBRI's real question is not "can we predict fMRI" but "can we recover the neural SYSTEM
> that generated it." We built a known reference network (4 populations, structured E/I
> connectivity, a hidden calcium/adaptation state with τ_Ca=600 ms), observed it through a
> ladder of degraded measurements, reconstructed the generator **blind to the true
> parameters**, and scored at three levels: **output**, **functional**, **internal-state**
> equivalence.

## The realism that matters
The fMRI-like observation **spatially pools** the 4 populations into **2 mixed, noisy,
HRF-blurred channels** (a voxel pools many populations) and downsamples to TR. This M<K
pooling is what makes internal reconstruction a genuine inverse problem — with clean
per-population observations the small network is trivially identifiable (an earlier,
over-generous version recovered everything and was discarded as uninformative). We also
fixed a methodological bug: the optimizer is initialized **blind** (random), never seeded
from the hidden truth.

## Results (blind reconstruction; 6 restarts)

| observation | OUTPUT | FUNC | PERT | W_corr | τ_Ca err | Ca-state r |
|---|---|---|---|---|---|---|
| full electrical (E+c) | 0.999 | 0.98 | 0.93 | 0.87 | 6% | 1.00 |
| population electrical (E) | 0.99 | 0.96 | 0.93 | 0.65 | 16% | 0.99 |
| **fMRI-like BOLD (2 pooled ch)** | **1.00** | **0.95** | **0.91** | **0.82** | **100%** | **0.93** |
| BOLD + structural connectivity | 1.00 | 0.97 | 0.94 | **0.95** | 75% | 0.96 |
| BOLD + sparse calcium (1 pop) | 1.00 | 0.99 | 0.94 | 0.81 | **4%** | 1.00 |
| BOLD + sparse electrode (1 pop) | 0.99 | 0.88 | 0.89 | 0.72 | 39% | 0.98 |

Non-identifiability (τ_Ca spread across restarts that fit the OUTPUT equally well):
**BOLD alone → recon 1199 ms, spread ±671 ms (ambiguous)**; **BOLD+calcium → 622 ms,
±86 ms (constrained)**. (W_corr carries ≈±0.1 optimization noise across restarts — read
it as a trend, not to 2 digits; the τ_Ca effect is far larger than that noise.)

## EXP-TC03b — robustness, HELD-OUT output, and uncertainty (supersedes the single-run numbers)

The single run above measured OUTPUT on the *training* stimuli and reported one
reconstruction. Re-run with **OUTPUT on held-out stimuli** and **uncertainty across 5
independent reference networks** (mean±std), the picture is more honest and the dissociation
is **stronger**:

| observation | OUT (held-out) | FUNC | W_corr | τ_Ca err | Ca-state r |
|---|---|---|---|---|---|
| full electrical | 0.92±0.06 | 0.91±0.04 | 0.83±0.08 | 6%±10% | 0.99 |
| **fMRI-like BOLD** | **0.97±0.01** | 0.71±0.08 | **0.41±0.10** | **45%±50%** | 0.88 |
| BOLD + structure | 0.99±0.01 | 0.89±0.13 | **0.96±0.03** | 28%±25% | 0.97 |
| BOLD + sparse calcium | 0.97±0.04 | 0.84±0.07 | 0.67±0.16 | **5%±3%** | 0.98 |

Corrected reading (the single-run W_corr≈0.82 was optimistic): from pooled BOLD, held-out
**OUTPUT is high and tight (0.97±0.01)** yet **connectivity recovery is poor and variable
(W_corr 0.41±0.10)** and the **hidden calcium timescale is not just biased but unreliable
(τ_Ca 45%±50%)** — a near-perfect output fit genuinely hides large internal ambiguity, as
the lead warned. Remedies are robust: **structure → W 0.41→0.96 (+0.54±0.13)**; **sparse
calcium → τ_Ca 45%→5%±3%**.

Sensitivity: BOLD τ_Ca error grows with noise (20%→46%→73% at noise 0.05/0.12/0.25) while
+calcium stays 10–19%; and it grows with pooling (W_corr 0.93 at 4 clean channels → 0.39 at
2 pooled channels) — confirming **spatial pooling is what destroys connectivity information**.
Evidence level unchanged: `synthetic_validation`, shared model family.

## Direct answers to the five questions

**1. How much of a known system can we reconstruct from fMRI-like observation alone?**
The **observable behaviour** — well: held-out OUTPUT r=0.97±0.01 and it **generalizes**
(functional 0.71±0.08, lower on held-out than the single run's 0.95). The **internals** —
poorly and unreliably: connectivity recovery is weak across networks (W_corr **0.41±0.10**
under 2-channel pooling) and the **hidden calcium timescale is unreliable** (τ_Ca
**45%±50%**, up to 100% in individual runs).

**2. Which internal parameters/states remain ambiguous?**
The **calcium time constant τ_Ca** is the clearest casualty — completely unidentifiable
from BOLD (trades off against other adaptation parameters; the SAME output is produced by
τ_Ca from ~500 to ~1900 ms). Connectivity **W** is partially ambiguous because spatial
pooling hides per-population activity. The calcium **state trajectory** c(t) is mostly
tracked (0.93) even though its **timescale parameter** is not — recovering a state is not
recovering its dynamics.

**3. How much do structure and extra modalities help?**
A lot, and **differently per modality**: **structural connectivity** (support + E/I sign,
i.e. a diffusion-MRI-like prior) lifts **W** recovery 0.82→**0.95**; a **sparse optical
calcium** measurement of one population collapses **τ_Ca** error 100%→**4%** (±671→±86 ms).
Structure fixes *wiring*; calcium fixes the *hidden chemical timescale*. One electrode
helped τ_Ca partially but not wiring. **No single added measurement fixes everything** —
the gains are complementary.

**4. Do reconstructed networks predict unseen functional behaviour?**
Yes — and this is the crucial dissociation: the BOLD-only reconstruction achieves
**functional equivalence (0.95 novel-stimulus, 0.91 perturbation) while being internally
wrong** (τ_Ca 100% off). **A network can behave like the original and still be the wrong
machine inside.**

**5. Implications for reconstructing an individual human brain?**
fMRI alone can yield a **functional shadow** — a system that reproduces and even
generalizes the measured activity — that is nonetheless **mechanistically incorrect**.
Faithful *internal* reconstruction requires **multimodal constraints**: structural
connectivity (dMRI) to pin wiring, plus **sparse high-resolution measurements** (e.g.
optical calcium imaging) to pin hidden chemical timescales. This is the network-scale echo
of **EXP-NI04** (at the single cell, τ_Ca was unidentifiable from current-clamp but
recoverable by optical calcium imaging). **"Fidelity before performance": output
equivalence is not fidelity**, and the measurement-requirements question — which extra
modality buys which piece of the generator — is answerable and now quantified in a model.

## EXP-TC05 — measurement-budget optimization (which add-on buys the most?)

Given pooled BOLD plus a budget of add-on measurements (each cost 1: **struct** =
structural connectivity prior; **calcium** = sparse optical calcium of one population;
**efys** = sparse electrode), composite internal-recovery score across 4 networks
(mean±std; components = W_corr, τ_Ca recovery, Ca-state):

| measurement set | cost | INTERNAL | W | τ_Ca | Ca |
|---|---|---|---|---|---|
| BOLD | 0 | 0.57±0.18 | 0.51 | 0.43 | 0.76 |
| BOLD + struct | 1 | 0.84±0.06 | 0.93 | 0.63 | 0.95 |
| BOLD + calcium | 1 | 0.83±0.01 | 0.62 | 0.92 | 0.93 |
| BOLD + efys | 1 | 0.70±0.11 | 0.52 | 0.68 | 0.90 |
| **BOLD + struct + calcium** | 2 | **0.96±0.04** | 0.92 | 0.96 | 0.99 |
| BOLD + calcium + efys | 2 | 0.76±0.08 | 0.47 | 0.87 | 0.92 |
| BOLD + struct + calcium + efys | 3 | 0.91±0.06 | 0.89 | 0.85 | 0.97 |

- **The two best single buys (struct +0.27, calcium +0.26) are nearly tied but recover
  DIFFERENT properties**: structure → wiring (W +0.42), calcium → hidden timescale
  (τ_Ca +0.49). *Which add-on is "best" depends on what you need to know.*
- **The optimal package is BOLD + structure + calcium (0.96)** — wiring *and* timescale.
- **More is not always better**: the full 3-add-on set (0.91) is **worse** than
  struct+calcium (0.96) — adding a single noisy electrode constraint slightly degraded the
  connectivity fit. **Measurement *selection* matters; indiscriminately stacking modalities
  can hurt.** (The efys result carries optimization noise; the robust message is that
  complementary, low-noise modalities win.)

This operationalizes the organizing principle — *which measurements recover information
fMRI fundamentally loses* — as a concrete budget allocation: **structural MRI (wiring) +
sparse optical calcium (hidden chemical timescale)** is the high-value pairing for this
system, echoing EXP-NI04 at network scale.

## Caveats (scope — this is a demonstration, NOT a proof)
Synthetic reference, **same model class** for truth and reconstruction (no model-family
mismatch yet), K=4, one pooling pattern, one noise level, and — in this first run — the
OUTPUT metric was measured on the training stimuli. So this **demonstrates the dissociation
and the multimodal remedy under these specific conditions**; it does **not** establish how
reliably they generalize to biological brains. Required follow-ups, now underway:
- **Held-out OUTPUT evaluation** (new stimuli / channels / perturbation) with **uncertainty
  across independent reconstructions** — a near-perfect training fit can hide ambiguity
  (EXP-TC03b).
- **Robustness sweeps**: seeds, connectivity patterns, noise, pooling ratios, network sizes.
- **Wrong-model reconstruction** (EXP-TC04): richer generator (spiking + plasticity)
  reconstructed with a simpler neural-mass model — the realistic case where we do not know
  the true model family.
- **Measurement optimization** (EXP-TC05): given a fixed budget, which modality/combination
  recovers the most about the generator.
Organizing principle for the next phase: **which additional measurements recover information
that fMRI _fundamentally_ loses** (not merely "do more measurements help").

## Reproduce
```bash
.venv/bin/python experiments/EXP-TC03/exp_tc03_reconstruction.py
```

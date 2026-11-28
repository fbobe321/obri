# BWSI-01 — The measurement-channel sufficiency ladder (B1) + activation-vs-stored-memory (B3)

**Milestones B1 + B3 of the OBRI Biological Weight & State Identification initiative.** 2026-11-16.
`experiments/EXP-BWSI01/`, 5 seeds, `three_factor` rule, deterministic. Reuses frozen CHKPT01 /
PL01 / PL04 / PL18 + `plastic_synapse` **read-only**.

> **Honesty up front.** This is **in-silico checkpoint-&-measurement SUFFICIENCY** for a **modelled**
> MB circuit (Question B). It does **NOT** establish where real biological memories are stored
> (Question A, data-blocked). No mind-upload / captured-a-mind / biological-reconstruction claim.
> `e3_biological` not evaluable.

## The question
Unlike CHKPT01–05, which read the ground-truth latent variables directly, BWSI-01 puts up an
**information barrier**: the reconstruction algorithm sees only what an experimental **technique would
OBSERVE**, and must **infer** the behaviour-carrying checkpoint from those observables. The
measurement apparatus `observe()` sees the latent learned gain `g_true`; each `infer_*()` sees only
its channel's observables + the known naive baseline `w0`, **never** `g_true` (a per-seed self-check,
`info_barrier_ghat_ne_gtrue`, confirms the inferred `g_hat` is not a copy of `g_true`). The question:
**which measurement channel first RETAINS the trained circuit's learned behaviour + unseen-input
generalization?**

## The ladder (B1)
Each rung feeds the inference only its observables, reconstructs in a separate sim, and is scored on
retained CS+/CS− discrimination and the **held-out unseen-odor** generalization gradient (disjoint
from the observed probe odors) vs the full ground-truth circuit. Sufficiency requires beating **both**
a no-observation prior and a random-reinit-`g` baseline, with ~0 wrong-sign.

| Rung | Observable | Retained CS+ vs full | Discrimination [CI] | Sufficient? |
|---|---|---|---|---|
| **L1** spikes only | MBON readout to the probe battery | 0.47 | −0.0006 [−0.0049, 0.0038] | **NO** (beats neither baseline) |
| **L2** spikes + KC code | + which KCs fired per odor | **0.94** | +0.0418 [0.0366, 0.0471] | **YES (lowest)** |
| **L3** paired stimulation | + drive single KCs, read MBON | 1.00 | +0.0443 [0.0387, 0.0499] | YES (exact) |
| **L4** + calcium/release proxy | + per-bouton release state | 1.00 | +0.0443 | YES (redundant for readout) |
| **L5** + structure | + matched-class connectivity prior | 1.00 | +0.0443 | YES (redundant) |

### Headline: **L2 (spikes + the KC code) is the lowest sufficient channel; spikes alone are not.**
- **Why L1 fails:** spikes-only observes the **per-compartment MBON readout**, not *which KCs fired*.
  The inference can recover an *effective per-compartment depression* but cannot **localize** it to the
  CS+-active KC→MBON synapses — it is forced toward a uniform column scaling that depresses CS+, CS−,
  and novel odors alike. The latent it cannot resolve is the **KC-specific structure of the change**
  (the design matrix — *which* synapses store the memory). So CS+/CS− discrimination and the
  overlap-graded generalization gradient are lost. This is the measurement-channel analogue of NI04
  ("τ_Ca unidentifiable from current-clamp"): **the memory is not identifiable from the output spikes
  alone.**
- **Why L2 suffices:** observing the KC **code** supplies the (linear) design matrix, so a
  minimum-norm fit of the observed readout change recovers a gain that reproduces CS+/CS−
  discrimination and the held-out generalization gradient (retained CS+ 0.94; exact by L3). This is the
  **paired pre/post** observation — biologically, knowing both *that the readout changed* and *which
  inputs were active*.
- **L4/L5 are redundant for the readout** (tie L3) but **conditional**: L4's calcium/release proxy
  recovers the pre/post **decomposition** (effective efficacy = postsynaptic gain × release·contacts;
  reconstruction error 0.0) — indispensable for **further learning** and for the SPU weight
  decomposition (B4), reported as a conditional exactly as CHKPT01 did for the plasticity traces.
- **Structure (L5) adds no marginal value over L2** for this readout (paired difference CI essentially
  at zero / −0.0006) — consistent with the axis-C result that a matched-class prior, not the specific
  wiring, is what matters.

## Activation vs stored memory (B3)
Two decisive arms on the trained circuit:
- **(a) keep the persistent synaptic state `g`, hide ALL dynamic activation** (reset NPU state to rest)
  → learned behaviour **RETAINED** (CS+ −70.45%, discrimination TIES full, exactly — the read protocol
  re-equilibrates). `behaviour_retained = True`.
- **(b) keep an activation snapshot, hide the persistent synaptic state `g`** (reset to naive) →
  learned behaviour **LOST** (discrimination → ~0). `behaviour_lost = True`.

**Conclusion:** the memory lives in the **silent-persistent synaptic state**, not the current
activation — the explicit, load-bearing form of CHKPT01's "NPU dynamic state discardable," and a direct
confirmation of the user's §5 insight: we do not need the precise voltage of every neuron to recreate
the learned association, but we **do** need the synaptic state that persists when the neuron is silent.

## What this buys, and the boundary
BWSI-01 converts "capture the circuit" into a **measurement-channel requirement**: for this MB memory,
the behaviour-carrying state is **recoverable from paired spike observations (readout + active-input
identity)** — you do not need intracellular access or calcium imaging *for the readout* (those become
necessary only for the pre/post decomposition and for continued learning). The barrier to biological
validity is unchanged: this is sufficiency for a **modelled** circuit; whether a real KC→MBON memory is
captured by `g` on this design matrix is **Question A**, data-blocked on the per-bouton physiology OBRI
has flagged (Davidson/Hige). Preserved negatives: L1's failure is reported, not smoothed; L4/L5
redundancy is stated as conditional, not inflated into independent wins.

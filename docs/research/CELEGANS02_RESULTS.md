# CELEGANS02 — Does an extrasynaptic connectome close the gap? (RESULTS)

**Experiment:** EXP-CELEGANS02 · **PRD:** `docs/PRD_CAUSAL_TWIN.md` (Flagship A follow-up) ·
**Parent:** EXP-CELEGANS01 · **Date:** 2026-11-18 · **Evidence class:** held-out CAUSAL biological prediction ·
**Seed:** 0 · **Reuses CELEGANS01's EXACT frozen held-out split** (same 29 withheld whole stim identities).
**Data:** DANDI 001075 (Randi/Leifer 2023, CC-BY); Cook 2019 synaptic connectome; **Bentley 2016 multilayer
extrasynaptic connectome** (PLoS Comput Biol 10.1371/journal.pcbi.1005283) via `cect`/ConnectomeToolbox (MIT).

> **Independent review (`98d2d41`): NEGATIVE STANDS — and it is stronger than a tie; no BLOCKER, 1 MAJOR (a committed-JSON bookkeeping flag) + MINORs, all applied.** The reviewer confirmed from the cache that the extrasynaptic layers are genuinely wired in (forcing w>0 changes the operator) and that **w=0 is the strict global training optimum** — extrasynaptic structure *actively worsens* the training objective (best objective using any extrasynaptic weight 0.40120 < 0.40676 at w=0), so the fit prices it to exactly zero rather than merely ignoring it. 12/12 tests reviewer-run. Corrections applied: `closes_gap_to_stimulus_only` and `augmented_reaches_or_exceeds_stimulus_only` set to **false** in the result JSON (the prior `true` fired on marginal-CI overlap despite the point estimate 0.074 ≪ 0.129 — now judged on the paired decisive difference); edge counts relabeled (raw edgelist rows vs unique directed pairs: MA 2626→1952, NP 8931→7078) with self-loop counts (MA 12 / NP 43) flagged for the signed/weighted follow-up.

**One-line verdict:** When the Bentley-2016 **expression-predicted** monoamine + neuropeptide layers are added to
the linear propagation twin and the layer weights are fit on training interventions, **the optimal fitted
extrasynaptic weights are exactly zero** (`w_ma = w_np = 0`). The "augmented" twin therefore collapses onto the
CELEGANS01 synaptic-only twin (amp-Spearman **0.074**, identical) and **still does not beat the stimulus-only
baseline** (0.129). **This is a negative for the tested MODEL and DATASET — not evidence that extrasynaptic
signaling is biologically unimportant.**

---

## Registered design (followed)
Augmented twin `A_total = A_syn(signed, w_gj) + w_ma·A_monoamine + w_np·A_neuropeptide`, propagation
`P = (I − α·A_total)⁻¹ − I`. Grid `α∈{0.3,0.5,0.7,0.85,0.95}`, `w_gj∈{0,0.5,1,2}`, **`w_ma,w_np∈{0,0.5,1,2}`**;
objective `(sign_acc + amp_Spearman)/2` on TRAINING pairs only — **identical** to CELEGANS01, so `w_ma=w_np=0`
reduces *exactly* to its twin (enabling a clean apples-to-apples comparison). Fit → FREEZE + serialize (2.9 MB)
→ reload with NO refit → predict the **same 29 withheld identities** as CELEGANS01. Held identities excluded
from training, layer-weight selection, normalization, and sign-threshold calibration.

## Extrasynaptic prior (qualification)
Bentley 2016, name-indexed to the **same** canonical C. elegans neuron names as Cook 2019 / DANDI NeuroPAL.
Monoamine layer: 2,626 directed edges, 237 nodes (all in Cook); neuropeptide layer: 8,931 edges, 239 nodes.
Held-out coverage: **28/29** withheld identities appear in at least one extrasynaptic layer (only URBL absent).
**Nature of the prior (honest):** EXPRESSION-PREDICTED "wireless" connectivity (receptor + ligand gene
coexpression) — a **labeled structural prior, NOT measured connectivity, NOT measured weights**. Signs are not
measured; treated as **unsigned positive modulatory magnitude** (an explicit default, see limitations).

## Result (29 withheld identities; amplitude-Spearman, primary)
| model | amp-Spearman [95% CI] | fitted extrasynaptic weights |
|---|---|---|
| **Augmented (syn + extrasynaptic) twin** | **0.074 [0.033, 0.111]** | **w_ma = 0, w_np = 0** |
| synaptic-only twin (CELEGANS01) | 0.074 [0.034, 0.112] | — |
| stimulus-only (strong baseline) | **0.129 [0.097, 0.160]** ← best | — |
| synaptic degree-null | 0.021 [−0.018, 0.057] | — |

- **augmented vs synaptic-only:** Δ = **0.000** [0.000, 0.000] — *identical by construction*, because the fit
  set both extrasynaptic weights to 0.
- **augmented vs stimulus-only:** Δ = −0.055 [−0.116, +0.006] — does **not** beat it (same as CELEGANS01;
  n = 29, CI grazes 0 → "fails to beat", not "proven worse").

## Verdicts (registered falsification applied straight)
- **Does the expression-predicted extrasynaptic prior ADD causal info over synaptic-only?** **NO** — the fitted
  layer weights are zero; it adds nothing within this model class.
- **Does it CLOSE the gap to stimulus-only?** **NO** — the augmented twin is identical to synaptic-only and
  still loses to stimulus-only.

## Why the extrasynaptic-null comparison is UNINFORMATIVE here (important)
The registered design included a degree-preserving **extrasynaptic-null ensemble** (50 shuffles of the
monoamine + neuropeptide layers, full `(α,w_gj,w_ma,w_np,thr)` refit per draw). It reports
`null_max = null_mean = augmented = 0.0737`, `nulls ≥ augmented = 50/50`, `p ≈ 1.0`. **This comparison carries
no information, by construction of the zero-weight result:**
1. At `w_ma = w_np = 0` the augmented twin **is** the synaptic-only twin — the extrasynaptic layers contribute a
   term multiplied by zero, so shuffling them cannot change any prediction.
2. The per-draw refit independently drives each shuffled model's extrasynaptic weights to 0 as well (shuffled
   extrasynaptic structure is no more useful to the training objective than the real layers were), so **every
   null collapses to the exact same synaptic-only twin** — hence the degenerate `null_max = null_mean =
   augmented` and `p = 1.0`.
So "augmented vs extrasynaptic-null" is a comparison of **identical models**; it tests nothing about
extrasynaptic structure. **The informative statement is simply that the fit assigns the extrasynaptic prior
zero weight** — the null ensemble must NOT be read as "extrasynaptic structure was tested against chance and
tied."

## Scope and interpretation (what this does and does NOT mean)
- **A negative for the tested model + dataset, NOT a biological claim.** This falsifies *this* instantiation:
  a **linear** propagation operator with a **single global, unsigned, non-negative** weight per extrasynaptic
  layer, searched on a `{0,0.5,1,2}` grid, using an **expression-predicted** extrasynaptic connectome on this
  calcium dataset. It is **NOT** evidence that extrasynaptic / neuromodulatory signaling is biologically
  unimportant — Randi/Leifer 2023 and the CELEGANS01 negative both point to extrasynaptic/intrinsic signaling
  as *where the missing causal variable likely lives*.
- **Plausible reasons the prior earned zero weight that are not "extrasynaptic doesn't matter":** the prior is
  expression-predicted rather than measured; its signs are unknown (forced unsigned-positive here); a single
  global scalar per layer cannot express receptor-specific / cell-pair-specific modulation; linear propagation
  cannot capture state-dependent or nonlinear neuromodulation; calcium ≠ spikes; across-animal pooling ≠ a
  single individual; n = 29 limits power.
- **Open follow-ups (biologically motivated):** signed / receptor-resolved extrasynaptic weights; per-edge or
  per-cell-type (not global-scalar) weighting; nonlinear / state-dependent neuromodulatory models; and
  **measured** (not expression-predicted) extrasynaptic connectivity when available.

## Honesty / evidence ceiling
Held-out CAUSAL biological prediction at most. **NOT** mind-upload, memory/identity recovery, single-synapse-
weight recovery, or recovered wiring (a fitted model ≠ biological wiring). calcium ≠ spikes; Cook 2019 + Bentley
2016 are generic cross-individual references (labeled substitution); Bentley 2016 is expression-predicted.
The negative is preserved and reported straight; it localizes, rather than dismisses, the extrasynaptic
hypothesis.

## Deliverables
`experiments/EXP-CELEGANS02/{exp_celegans02.py, celegans02_extrasyn.py, result_celegans02.json}` ·
`tests/test_celegans02.py` (12/12, director-run) · `docs/research/CELEGANS02_RESULTS.md` ·
`data-manifests/bentley2016_extrasynaptic.yaml`.

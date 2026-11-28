# OBRI / Project V — One-page briefing

**Date:** 2026-11-28 &middot; **Audience:** technical-but-non-specialist owner &middot;
**Grounding:** committed record only (see citations). Companion figures in this folder.

---

## The mission, in one sentence

Faithfully **reconstruct real neural systems** from measured data — and be rigorously
honest about where that is possible today and where it is not.

## The headline — the PLATFORM

> The deliverable is a **reproducible, agent-native research platform**: an agent can
> **clone the repo → read one entry document → discover the available tools → retrieve an
> evidence-backed claim → reproduce a small experiment**, end to end, with every verdict
> tied to a committed artifact and an independent review. The science below is the
> platform's *output* — and the platform's value is that those outputs are honestly scoped,
> re-runnable, and downgraded when a review says so.

What the platform has produced so far is **evidence of rigor, not a breakthrough**: a real,
reviewed, *bounded* individual-specific signal (R2, within-dataset) — alongside preserved
negatives and a generality claim the platform **tested and then downgraded itself** (below).
No claim about minds, selfhood, memory-content, or consciousness is made or implied.

## What the platform's outputs show so far (held-out, independently reviewed)

- **Stable functional fingerprints exist (R2, CONFIRMED — WITHIN-DATASET ONLY).** Head-direction
  tuning re-identifies the *same* tracked cells across weeks, above a frozen,
  shuffle-controlled floor, replicated across **5 subjects** in one dataset (DANDI:001676).
  This is identity **persistence** — a *necessary condition* for reconstruction, not
  reconstruction itself — and it is confined to **one dataset / region / modality**.
  **Cross-dataset generality was TESTED and did NOT confirm:** on DANDI:001431
  (ephys / V1 / orientation) cross-day identity is mainly **mean-firing-rate-carried**;
  under rate-matched distractors the tuning-SHAPE signal fails the confirmation floor
  (residual only ~1.6–2.0×). Recorded as **PARTIAL / rate-carried** — blanket "general" is
  **not** supported. (`CLM-INDIV-SPECIFICITY-R2-CONFIRMED`, commits 1187056 / db5210f;
  cross-dataset review NO-GO/DOWNGRADE c832614, claim updated 15011d8.)
- **A richer biophysical model class reconstructs single-neuron TYPE better (R1, CONFIRMED).**
  All-active vs reduced AdEx on held-out spike timing: +0.152 Γ (95% CI [+0.061, +0.263]).
  But it is **model-class** fidelity (individual-specificity 0%) and **protocol-specific** —
  it does *not* generalize across stimulation protocols (B2). (`CLM-NEURON-ALLACTIVE-RECON-
  CONFIRMED`, 9001986 / fab8b80; bound 34da21e.)
- **Measured per-connection efficacy enables bounded synapse reconstruction (R4a).** Where
  measured short-term plasticity is in hand, a withheld regime is reconstructable
  (aggregate-level, scoped). (`CLM-SYNPHYS-RECOVERY-RECON`, c39e943 / 78f5cf1.)

## What is shown NEGATIVE — and preserved as negative

- **Individual identity is NOT in intrinsic biophysics.** A neuron's own fit does not beat a
  within-type donor at its own held-out timing once the operating point is matched — negative
  at **both** the reduced-AdEx and the richer all-active levels; individual ephys =
  excitability + cell TYPE. (`CLM-NEURON-RECON-INDIV-NEGATIVE`, 0853a61 / 3caa50f.)
- **A shared connectome alone does not set circuit dynamics.** The textbook CPG wiring fails
  the shuffled-connectome null (47% of shuffles tie or beat it); the worm count-connectome is
  ≈ random on function. (`CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE`, 820a445 / 3971f34.)

## Why this is credible — the platform's review discipline (not positive counts)

This is the platform's core value: verdicts are earned, and reversed when they shouldn't
stand. Review *caught and corrected 5 errors* and *refused 2 back-fits* this campaign. R2
reached CONFIRMED only by the disciplined route: a fresh pre-registration with a de-novo rule
frozen *before* an unscored subject, then mandatory adversarial review; two earlier R2
confirmations were honored as NOT-CONFIRMED rather than relax the bar. Most tellingly, the
**cross-dataset R2 "general" result was self-downgraded**: it initially met its frozen rule,
was dispatched for mandatory independent review, and the review's rate-matched-distractor
control killed it — so the platform recorded a **NO-GO/DOWNGRADE** against its own prior
upgrade rather than ship an overclaim (c832614 / 15011d8). (Morning report §10.)

## Data in hand, and the walls

**14 datasets** are cataloged and staged for the knowledge base (the morning-report prose
cites 13; DANDI:001431 was added as the cross-dataset R2 substrate, for 14 in the committed
`datasets_to_register.json`). Open **mammalian longitudinal tracked-cell** data now exists in
hand — refuting the old "longitudinal = owner-gated" assumption. Two measurement walls remain:
**worm per-edge measured efficacy** (no open archive; the #1 binding-gap lever) and
**C. elegans single-cell longitudinal tracking**.

## What's next, and what gates it

- **Now feasible:** harden the within-dataset R2 result (001676) with stronger controls and
  uncertainty on the same substrate; UPSERT 5 reviewed claims + 14 datasets into ORKB
  (`register_orkb.py` on the .20 network). (Cross-dataset R2 on 001431 is **done — tested,
  did not generalize**; no longer an open "feasible-now" item.)
- **Feasible with more compute:** per-cell parameter-identifiability (~300–400 CPU-hr;
  CPU-bound, *not* GPU-bound — idle GPUs would not advance it).
- **Blocked by missing data:** worm per-edge efficacy; worm single-cell longitudinal.
- **Owner-gated decisions:** outreach / collaboration; the .20 ORKB upsert; any publication
  (default: none without approval).

---

*Sources: `docs/MORNING_REPORT_2026-11-28.md`, `docs/RECON_SCOREBOARD.md`,
`docs/DATA_SUFFICIENCY_MATRIX_2026-11-28.md`, `docs/ORKB_SYNC_2026-11-28.md`,
`experiments/data_acquisition/claims_to_register.json` (5 claims),
`experiments/data_acquisition/datasets_to_register.json` (14 datasets),
`experiments/research_queue.json`.*

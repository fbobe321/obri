# OBRI Publication-Opportunity Assessment — P2: Functional limits of connectome-only reconstruction (2026-11-26)

WP-E (PRD v1.0) kickoff. Internal assessment only — **no outreach, no preprint, no submission** (director-gated). Honest evaluation of whether OBRI's convergent connectome-insufficiency finding is a credible peer-reviewed publication candidate, and at what readiness level.

## The finding
Across **multiple independent endpoints and model classes**, the inferred, count-based *C. elegans* connectome (±inferred molecular properties) is **insufficient to predict held-out neural function** beyond non-structural baselines:
- receptor-sign (L2) · structure-only (L1) · SNSR optogenetic beyond-first-hop · amplitude / sign / measured-constrained adaptive searches · embodied digital worm · **now EXP-WORM-CHEMO** (stimulus-locked chemosensory evoked response, individual-residual, both-sexes) — connectome ≈ matched-random, worse than a sensory-only linear map, residual CI spans 0.
- Localizes the binding constraint to **measured per-edge functional synaptic efficacy** (M4/L3), which is unmeasured in worm data.

## Readiness level (per PRD §8.3)
**Current: R2–R3.** Internally reproduced with full provenance (R1 ✓); each consequential step independently adversarially reviewed (R2 ✓ for several components, incl. EXP-WORM-CHEMO design+script); multiple independent datasets + controls + matched-random/degree nulls support the stated conclusion (R3 partial). **Not R4** (manuscript candidate) yet — missing a comprehensive prior-art/novelty review and a single assembled reproducibility package.

## Honest novelty + significance
- **Significance: genuine but bounded.** "The wiring diagram is not enough; you need measured functional weights" is an important, decision-relevant message for connectomics/whole-brain-emulation. BUT it is a **negative/limiting result**, and the field already broadly suspects it — novelty is in the *rigor and convergence* (many endpoints, pre-registered, matched-random nulls, honest scope), not in overturning a prevailing belief.
- **Venue realism:** this is **not a Nature/Science headline result** as a negative. Credible targets: *eLife*, *PLoS Comp Biol*, *Nature Communications* (methods+negative), or *Cell Reports Methods*. A positive measured-weight reconstruction (the B1 path) would be the high-impact result; this negative is the rigorous foundation that motivates it.
- **Risk to novelty:** must prior-art-check 2024–2025 C. elegans functional-connectomics + bridging-model papers (e.g. PMC12485687) — some may already report overlapping negatives; our contribution is the multi-endpoint convergence + the individual-residual chemosensory test.

## What R4 would require (continuous prep, no outreach)
1. Comprehensive prior-art/novelty review via ORKB + literature (is the convergence genuinely new?).
2. One assembled reproducibility package: question · datasets (DANDI 001075/000776/000981) · code revisions · controls · all independent review reports · reproduction instructions · data/code availability.
3. A framing decision from the director: lead with the **negative** (limits of connectome-only) or hold it as the **motivation section of a future B1 positive**.

## Prior-art / novelty review (bounded web search, 2026-11-26) — DECISIVE
- **"Connectome poorly predicts function" is already published:** Randi et al. 2023 (*Nature*) — the DANDI:001075 optogenetic signal-propagation atlas (23,433 pairs) — established that direct synaptic connectivity poorly predicts functional responses. OBRI's negative **re-derives this**; it is confirmatory, not novel.
- **Connectome-constrained models that are FIT to function work:** "Bridging the gap..." (bioRxiv 2024, PMC12485687; already in OBRI's prior-art gate) — a connectome-constrained dynamical model fit to perturbation data captures many responses, and adding extra connections doesn't help. The complement of our negative is also published.
- **Weight/sign inference is an ACTIVE open frontier:** 2025–2026 synaptic-weight-optimization frameworks (e.g. bioRxiv 2025.07.21.665845 / Sci Rep 2026) jointly fit weights to locomotion + activity; "it remains unclear how best to infer the weights or signs of those connections" — **exactly OBRI's identified binding gap (measured per-edge efficacy), and still unsolved.**
- Individual-variability stability classes (stable/developmental/variable ~15/28/57%) already published — matches OBRI's Wave-2 partition.

**Implication:** a standalone P2 "connectome-only is insufficient" paper would be **confirmatory of Randi 2023 → below the novelty bar** for any serious venue. OBRI's genuinely-novel openings are narrower: (i) the **B1 measured-weight positive** — if OBRI constrains/recovers per-edge functional efficacy and improves held-out prediction, that addresses the *open* weight-inference frontier and WOULD be high-impact; (ii) **P5 agent-native neuroscience infrastructure** — a distinct methods/meta-science contribution, not a neuroscience-finding paper.

## Recommendation (revised after prior-art review)
**Do NOT pursue a standalone P2 limits paper** — it is confirmatory of Randi 2023 (*Nature*). **Hold the convergent negative as rigorous internal motivation for the B1 measured-weight positive** (the open, novel, high-impact frontier). Separately, **P5 (agent-native infra) is the one genuinely-novel standalone candidate** worth a future methods write-up. This also confirms OBRI's research *direction* (toward measured weights / B1) is aimed at the actual open problem, not duplicating published work.
**Track as an R2–R3 publication candidate in ORKB (P2); continue building the reproducibility package incrementally; do NOT draft for submission yet.** The highest-value next publication investment is actually the **prior-art/novelty review** (cheap, decides whether this clears the novelty bar) — not manuscript drafting. External release stays director-gated. A human author must own any eventual submission (PRD §8.5).

**Escalation for the director:** do you want OBRI to (a) develop this negative toward a standalone methods/limits paper, or (b) hold it as the foundation for a future B1 measured-weight positive and not pursue standalone publication now? This changes whether I invest in the prior-art review + reproducibility package next.

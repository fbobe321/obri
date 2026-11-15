# OBRI PRD v2.1 — Biological Plasticity & Reward-Driven Learning (P0)

**Date:** 2026-11-13 · **Parent:** v2.0 fly reconstruction (NOT replaced — runs alongside) ·
**Principle:** fidelity before performance; **learning fidelity before scaling**.

> **Central question:** can we reconstruct a connectome-constrained circuit that changes its OWN
> synapses through local activity + neuromodulation, and **predict the changes measured in living
> flies** under conditions we did NOT fit? The decisive result is NOT an SNN that learns an
> artificial task — it is a reconstructed circuit whose synapses change like a real fly's.

## Reference system & the gap we must close
Drosophila mushroom body: **KC → DAN → MBON**. We already have **EXP-FLY16** (DAN-gated KC→MBON
depression) + the **OBRI-RC-FLY-LEARN** benchmark — but FLY16 is (a) **unidirectional**
(depression + passive recovery only) and (b) **synthetic_validation** (never validated against real
plasticity measurements). v2.1 requires closing three specific gaps, each grounded in literature:

| gap | biology | paper |
|---|---|---|
| **Bidirectional, magnitude-dependent** | strong boutons DEPRESS, weak boutons POTENTIATE; ACh release drops; presynaptic Ca heterogeneous | Davidson 2023 (ENEURO.0275-23) |
| **Compartment-graded** | ACh-release plasticity graded along axonal compartments; bidirectional; reward vs aversive differ spatially | Stahl 2022 (PMID 35285796) |
| **Timing-dependent sign** | odor↔DA relative timing sets sign; distinct DA-receptor pathways → opposing plasticity | Handler 2019 (PMID 31230716) |
| **Molecular bidirectionality** | cAMP-dependent LTP *and* LTD at KC outputs; not simple reward→strengthen | Yamada 2024 (JP285745) |

**Data-access rule:** locate original measurements / supplementary data / repositories BEFORE
treating any plotted or summarized result as a quantitative target. If raw traces are unavailable,
reproduce only justifiable published summaries and record the limitation.

## Experiment ladder
- **PL01** fixed-weight baseline on a biologically-characterized MB compartment/subcircuit; stable,
  reproducible, compared to published baseline where data exist. Do NOT tune plasticity to fix a bad
  stimulus representation or observation model.
- **PL02** local three-factor rule `Δw_ij = η · e_ij(t) · M_ij(t)` (generic abstraction, NOT the final
  model); candidate receptor-dependent / compartment-specific potentiation+depression forms; test
  odor-alone / DA-alone / paired / odor→DA / DA→odor / activity levels / compartments. Demonstrates
  *computational* learning, not yet biological-mechanism reconstruction.
- **PL03** *(the pivotal one)*. **DATA-AUDIT OUTCOME (2026-11-13, commit 12b151c, see
  docs/research/FLY_PLASTICITY_DATA.md): NO raw/source data is publicly retrievable for ANY of the
  four papers** (Davidson/Handler/Yamada = on-request only, plot-only; Stahl Dryad deposit
  doi:10.5061/dryad.dfn2z353h advertised but VERIFIED NOT PUBLIC — 404/401). So PL03 is runnable now
  ONLY as a **summary-level** prediction test; every PL03 claim MUST carry a "summary-level, not
  raw-trace-validated" qualifier. A true raw held-out test requires unlocking the Stahl Dryad deposit
  or on-request data from the corresponding authors (Davidson→T. Hige UNC; Stahl→S.M. Tomchik).
  **PL03 target #1 (achievable now, cleanest): Yamada 2024 cAMP/cGMP bidirectionality** — FIT the
  local rule on the cAMP/LTD arm (DA+KC and forskolin+KC → ~−55/−61% EPSC, PPR ↑), then PREDICT on
  the held-out cGMP/LTP arm (BAY 41-2272 + KC) BOTH the SIGN (potentiation, ~+78% EPSC) AND the PPR
  DIRECTION (decrease, ~−25%) — a cross-second-messenger prediction not used in fitting; PPR is an
  independent presynaptic-locus check; the coincidence requirement (cyclase alone insufficient) is a
  falsifier. Precise scalars → no figure-digitization ambiguity. **Aspirational/pivotal but
  public-data-blocked:** Davidson bouton strong-depress/weak-potentiate + Ca≠ACh (keep as headline
  ambition, pursue via data request or at digitized-summary fidelity with the §13 caveat).
  Compare vs **fixed-weight / simple-Hebbian / STDP / generic-3-factor / compartment-receptor-aware**.
  Report held-out predictions + uncertainty + where models FAIL. No crediting signs/trends used to pick the rule.
- **PL04** learning + retention (acquisition / conditioned vs control / generalization / retention /
  extinction / reversal) via the circuit's OWN local rule — **no whole-network backprop per experience**;
  offline param-inference allowed but kept DISTINCT from in-circuit learning.
- **PL05** mechanistic falsification — ablate DA modulation / eligibility / Ca state / heterogeneity /
  compartment-specificity / depression / potentiation / randomize anatomy / swap in a simpler rule;
  a complex model wins only if evidence shows a meaningful advantage. Independent review mandatory.
- **PL06** stability & continual learning — repeated episodes, competing associations, interference,
  homeostasis, saturation, retention without reinforcement; local rules ± stabilization. Don't assume
  Hebb/STDP stay stable without regulation.

## Benchmark family — OBRI-RC-FLY-PLASTICITY
PL-B01 baseline response · PL-B02 odor–DA pairing · PL-B03 timing-dependent LTP/LTD ·
PL-B04 bouton-level Ca & release · PL-B05 learning+retention · PL-B06 ablation+generalization.
Score E1 output / E2 functional / E3 mechanistic (**not_evaluable** where biological ground truth is
unavailable); also stability, compute, uncertainty, cross-subject robustness. Three levels never collapsed.

## Safeguards (§13 — hard constraints)
dopamine ≠ universal positive reward; reward does NOT strengthen every participating synapse;
distinguish ACh-release / Ca / electrical / anatomy; efficacy change ≠ new structural synapse; NO
human→fly param transfer without evidence; keep offline fitting separate from in-circuit learning;
held-out stimulus+reinforcement; simple baselines + anatomical controls; preserve negatives + CIs;
never claim faithful biological learning from an artificial-RL win alone.

## Required status report (§16) — answer explicitly each cycle
1 which biological experiment · 2 raw data vs summaries only · 3 which identified neurons/synapses ·
4 which local plasticity rule · 5 which connections ↑/↓/unchanged after reinforcement · 6 predicts
unseen conditions? · 7 retains? · 8 which mechanisms necessary vs uncertain · 9 vs simpler algorithms ·
10 next experiment that could FALSIFY the strongest conclusion.

# EXP-PL10 — MODEL DISCRIMINATION: STDP single timing kernel vs differential two-pathway

**Date:** 2026-11-13 · **PRD:** v2.1 §6/§9/§13 (P2 per director) · **Milestone:** M10 ·
**Evidence level:** `synthetic_validation` (simulated divergence); **biological e3 =
`not_evaluable`** (Handler 2019 plot-only; audit 12b151c). **Summary-qualified on every
biological anchor. No human→fly transfer. No claim that either mechanism is biologically
correct — this DESIGNS the experiments that would decide.** `torch.set_num_threads(1)`.

> **The question (not a fit).** PL09 built a unified **STDP-style pre/post timing kernel**
> that reproduces Handler 2019's across-zero timing→sign reversal. PL08 proposed the
> **differential two-pathway** alternative (DopR1→depression / DopR2→potentiation with distinct
> temporal sensitivities). PL09's explicit caveat: the two **cannot be distinguished at summary
> level**. PL10 does **not** re-fit the published summaries. It asks: **in which protocol
> regimes do the two mechanisms make divergent, falsifiable predictions, and which measurement
> maximizes the divergence?**

## The key structural observation (why degenerate at summary, divergent under manipulation)

Written out, both mechanisms are the **same single-synapse Δg equation** — one
FORWARD/potentiation term and one REVERSE/depression term:

```
Δg = η·[ gate_F·A₊·x_pre·sat(da;km_F)·(g_max−g)      FORWARD  (odor→DA, potentiation)
       − gate_R·A₋·pre  ·y_da(km_R)   ·(g−g_min) ]    REVERSE  (DA→odor, depression)
   x_pre : odor (pre) trace, decays τ_F ;  y_da : dopamine trace, decays τ_R
   sat(d;km)=d/(km+d) if km>0 else d       (per-pathway DA affinity)
```

The two candidates are this **identical equation** under two different **receptor→gate maps**:

| | receptors | gate map | kinetics / affinity |
|---|---|---|---|
| **STDP single kernel** (PL09) | **ONE** | `gate_F = gate_R = rec` (one scalar) | **ONE** τ-pair, **ONE** km — both lobes are two halves of one antisymmetric kernel |
| **Two-pathway** (PL08) | **TWO** | `gate_F = DopR2`, `gate_R = DopR1` (independent) | **DISTINCT** τ_F≠τ_R and km_F≠km_R allowed (the "distinct temporal/pharmacological sensitivities") |

At **baseline** (both receptors intact, equal kinetics) the two are the *same equation* → the
*same curve*. The runner's **E0 degeneracy check gives `max|Δcurve| = 0.0` exactly** → provably
indistinguishable at summary level. They differ **only** in (i) the number of
independently-removable sign channels (1 vs 2) and (ii) whether the two lobes may carry distinct
kinetics/affinity. Everything else is held identical, so **any divergence is attributable to that
structural difference, not to a strawman.** (Anchors confirm this is faithful: the real PL09
`UnifiedPlasticityRule` reproduces our STDP arm — ratio 3.05, zero-crossing −0.71, reversal
YES; PL08's `TwoPathway` gives the forward-window flip with a silent reverse side, which is why
PL10's two-pathway arm instead gives each receptor its *own* forward/reverse term so BOTH
mechanisms reproduce the full reversal at baseline — the fair, summary-degenerate setup.)

## Ranked discriminating experiments

Protocol | STDP (single kernel) prediction | Two-pathway (DopR1/DopR2) prediction | Measurable | Feasibility | Robust?
---|---|---|---|---|---
**1. DA-receptor knockout timing curve** (record sign-vs-delay in a DopR1 mutant, a DopR2 mutant, each vs WT) | receptor removal **scales/flips the WHOLE curve**; **both lobes die or survive together**, never one alone; crossing invariant | **single KO abolishes exactly ONE lobe**: DopR1-KO → monophasic **potentiation** (reversal LOST); DopR2-KO → monophasic **depression** (reversal LOST) | presence/absence of each lobe; across-zero reversal retained? | **high** — *dumb/dumb², dDA1* (DopR1) & *Dop2R* mutants + RNAi exist; optogenetic DA timing standard | **YES — structural** (1 vs 2 removable sign channels; no STDP parameterization nulls one lobe alone)
**2. Graded receptor block (dose-response)** (titrate one receptor; antagonist / allelic series) | **fwd:rev amplitude ratio INVARIANT** across nonzero dose (whole curve scales); crossing **fixed** | ratio **shifts monotonically** (reverse lobe shrinks as DopR1↓); crossing **migrates** | fwd:rev peak ratio + crossing vs dose | **high** — antagonist titration / graded RNAi | **YES — direction structural** (STDP cannot change the lobe ratio by scaling one receptor)
**3. DA-amplitude dependence of the crossing** (vary DAN optogenetic intensity/duration) | crossing **invariant** to DA amplitude (single affinity scales both lobes together) | crossing **shifts** with DA amplitude (distinct DopR1/DopR2 affinities saturate at different DA → balance moves) | zero-crossing delay vs DA amplitude | **high** — opto intensity sweeps routine | **conditional** — needs distinct DopR1/DopR2 affinity (a biological premise); collapses if affinities equal
**4. Sub-threshold DA sign at a fixed (coincident) delay** (lower DA toward threshold at delay≈0) | **sign fixed by delay**, invariant to DA intensity (one affinity) | **sign can FLIP** as DA falls (high-affinity depression pathway outlasts low-affinity potentiation) | sign of Δg at fixed delay vs DA intensity | **medium** — threshold titration is noisy | **conditional** — needs distinct affinity
**5. Trial-number drift of fwd:rev ratio** (vary # training trials) | ratio ~stable (one τ → lobes co-accumulate) | ratio drifts (distinct τ_pot/τ_dep accumulate differently) | fwd:rev ratio vs trial number | high but **CONFOUNDED** | **NO** — ratio drifts in BOTH models (g-saturation + residual-trace confound); demoted (honest negative)
**6. Lobe-width asymmetry alone** (fine timing-curve shape) | symmetric if τ_F=τ_R; any asymmetry reproducible via τ_F≠τ_R | asymmetric via τ_pot≠τ_dep | fwd-lobe width vs rev-lobe width | — | **NO alone** — STDP mimics (tau-matched `max|Δcurve|`=0.02); informative **only combined with #1** (each receptor's removal abolishes the lobe of its characteristic width)

## Quantified divergences (synthetic_validation; from `results_pl10.json`)

- **E0 degeneracy:** `max|Δcurve| = 0.0`. Baseline curves identical; both reversal YES
  (forward peak +0.100, reverse −0.033, crossing −0.71).
- **E1 (headline, robust):** two-pathway **DopR1-KO** → forward peak **+0.069**, reverse **0.0**
  (potentiation only); **DopR2-KO** → forward **0.0**, reverse **−0.017** (depression only).
  STDP "receptor removed" → forward **0.0** AND reverse **0.0** (both die together). **No STDP
  setting produces one-lobe survival.**
- **E2 (robust):** STDP fwd:rev ratio = **3.0 at every nonzero dose** (spread 0.0), crossing
  **−0.71 fixed**. Two-pathway titrating DopR1 (dose 1.0→0.25): ratio **4.15 → 16.6**
  (spread 12.5), crossing **−0.82 → −0.95** (migrates).
- **E3 (conditional):** STDP crossing **−0.71 invariant** across DA amplitude 0.25–4 (shift 0.0).
  Two-pathway (distinct affinity): crossing **−0.88 → −0.74** (shift 0.14) as DA rises.
- **E4 (NOT reliable):** fwd:rev ratio drifts in **both** (STDP 0.77, two-pathway 0.61) —
  g-saturation (A₊>A₋) + residual-trace carryover move the ratio in the STDP kernel too.
  Honest negative; not a discriminator as implemented.
- **E6 (conditional):** at a fixed coincident delay, STDP stays **`+`** at all DA intensities
  (Δg +0.064→+0.013). Two-pathway (depression high-affinity, potentiation low-affinity)
  **flips sign**: `+0.010` at DA=2.0 → **`−`** at DA≤1.0. A magnitude×timing interaction STDP
  cannot produce.

**Robust vs parameter-dependent (swept):** the robust divergences are **E1** (structural:
follows from 1 vs 2 removable channels — survives all parameterizations) and **E2** (direction
structural; crossing-shift magnitude parameter-dependent). **E3/E6** are robust *in direction*
**only given** distinct DopR1/DopR2 DA affinity (collapse if affinities are equal — a biological
unknown). **E4/E5** are **not** reliable discriminators on their own (confounded / mimicable).

## Which specific raw recordings would settle it (for data requests)

These are the measurements that would turn the discrimination from synthetic to biological. All
are **on-request / not public** today (audit 12b151c) — hence feed the data-request correspondence:

1. **Handler 2019 timing curves at RECEPTOR-SPECIFIC resolution (TOP PRIORITY).** The raw
   plasticity-sign-vs-(odor→DA delay) curves recorded **in DopR1 (dumb/dDA1) and DopR2 (Dop2R)
   mutant/knockdown backgrounds**, each vs wild-type. This is the direct readout of **E1**: if a
   single-receptor loss **abolishes one lobe** (curve goes monophasic) → two-pathway; if it
   **scales/flips the whole antisymmetric curve with both lobes intact** → STDP single kernel.
   Handler et al. already manipulated DopR1/DopR2 — the raw per-genotype delay curves (not the
   summary dissociation) are the decisive data. *Request to Lead Contact (Handler/Rubin lab).*
2. **Handler timing curves at FINE delay resolution + varied DA drive.** Raw crossing location
   as a function of (a) delay (dense sampling near 0) and (b) **DAN optogenetic intensity** →
   tests **E3** (crossing invariant vs shifts with DA amplitude) and the lobe-width asymmetry
   needed for E5-with-E1.
3. **Graded receptor manipulation series.** Any dose-response (hypomorph allelic series or
   graded RNAi) of DopR1/DopR2 with the timing curve re-measured → **E2** (fwd:rev ratio
   invariant vs monotone shift). Even a two-point series (WT, heterozygote) is informative.
4. **Yamada 2024 PPR at varied odor↔DA timing.** Yamada's whole-cell KC→MBON-γ1pedc PPR is a
   clean presynaptic-locus readout; **PPR measured across a timing offset sweep** (not just the
   fixed coincident protocol) would show whether the forward and reverse lobes share one
   presynaptic mechanism (STDP) or recruit distinct ones (two-pathway), and feeds E3/E6 via the
   sub-threshold-DA sign test. *Request to corresponding author.*

## §16 status report

1. **Biological experiments** — Handler 2019 (odor↔DA timing sign; DopR1/DopR2); Yamada 2024
   (PPR presynaptic locus) as the discriminating-data targets. 2. **Raw vs summary** —
   summary/plot-only; the *receptor-specific raw delay curves* are exactly what is missing.
   3. **Neurons/synapses** — single abstract KC→MBON synapse. 4. **Local rule** — the SAME Δg
   equation under two receptor→gate maps (STDP single kernel vs two-pathway), reusing PL09
   `UnifiedPlasticityRule` and PL08 `TwoPathway` read-only as anchors. 5. **↑/↓/unchanged** — at
   baseline identical; under single-receptor KO the two diverge (one lobe lost vs whole curve
   scaled). 6. **Predicts unseen** — the *divergent* predictions of E1–E6 (not a fit). 7.
   **Retains** — reuses PL08/PL09 read-only; no regression. 8. **Necessary vs uncertain** — PL08/
   PL09 established a pre+post timing mechanism is *necessary*; PL10 shows *which* mechanism is
   **decidable by E1/E2** and lists the raw data that would decide it. 9. **vs simpler** — the
   models are equally complex at baseline (same equation); the discriminator is structural, not a
   complexity argument. 10. **Falsifier** — a DopR1/DopR2-specific raw Handler timing curve
   (E1): monophasic-under-KO falsifies STDP; whole-curve-scaling falsifies two-pathway.

## Honest bound / evidence level

`synthetic_validation` on the **simulated divergence**; **e3_biological = `not_evaluable`**
(no receptor-specific raw Handler curve). **No claim that either mechanism is biologically
correct** — the deliverable is the *design* that would decide between them. **No per-point
fitting**; the degeneracy and all divergences are structural/kernel properties. Robust
divergences (**E1, E2**) are separated from parameter-dependent ones (**E3, E6**) and from
non-discriminators (**E4, E5**), with the parameter sweeps that establish this in
`results_pl10.json`. **No human→fly transfer.** Dopamine is a gating/instructive factor, not
universal reward.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL10/run_pl10.py
.venv/bin/python -m pytest tests/test_pl10.py -q
```

Runner: `experiments/EXP-PL10/run_pl10.py` · results: `experiments/EXP-PL10/results_pl10.json`
· tests: `tests/test_pl10.py`. Reuses **read-only**: `experiments/EXP-PL09/unified_rule.py`
(PL09 STDP kernel anchor), `experiments/EXP-PL08/run_pl08.py` (PL08 two-pathway anchor),
`projectv/circuits/plastic_synapse.py` (base candidate). Runtime ≈ 0.75 s on CPU
(`torch.set_num_threads(1)`).

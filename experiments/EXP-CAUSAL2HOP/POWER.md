# EXP-CAUSAL2HOP — Power, feasibility & experimental specificity

**Date:** 2026-11-22 · **Status:** computation only (pilot estimates from on-disk DANDI-001075 `trials.npz`). **NO new data; NO outreach; NO commit.**
**Compute provenance:** `causal2hop_power.py` (reads `predictions.json` + `trials.npz`).
**Owner requirements addressed:** #3 (power accounting for clustering/variability/specificity/noise), #4 (DANDI-001075 as
pilot), pre-condition 1 (specificity), pre-condition 2 (is 10–20 × 5–15 enough).

---

## 1. Pilot noise/variability estimates (from DANDI-001075, measured)

Estimated directly from `trials.npz` (97,733 clean stim→resp trials, 222 stim identities, 104 animals):

| Quantity | Value | How |
|---|---|---|
| Within-animal trial-to-trial SD `σ_w` | **0.09 ΔF/F** (median; mean 0.12) | SD across repeats of a (stim,resp) pair within animal |
| Between-animal response SD `σ_b` | **~0.02** (median) … **0.045** (mean-ICC implied) | one-way random-effects ANOVA on pairs with ≥3 animals × ≥2 trials |
| **ICC** (between-animal / total) | **median 0.066, mean 0.216** (p75 0.39) | same; **used 0.15 as conservative mid-estimate** |
| Trials per pair (pilot) | median 2, p90 9 | — |
| Typical 2-hop response magnitude `R = |ΔF/F(A→C)|` | **median 0.034**; selected motifs **0.04–0.24** | pooled measured A→C |

**Clustering is real but moderate** (ICC ≈ 0.07–0.22), so repeated motifs within an animal incur a **design effect**
`DEFF = 1 + (M−1)·ρ` that the power model carries explicitly (ρ_motif ≈ 0.3 assumed for `f` across motifs within animal).

## 2. Power to DISTINGUISH the models (not merely detect a change)

Endpoint: fractional silencing `f`. Model contrast: **twin `f`≈0 vs LDS/null `f`≈1** (FAMILY 1). Per-(animal,motif)
paired-difference SD = measurement noise `√(2σ_w²/k)` (k trials/condition) ⊕ biological spread `√ICC·R`.

### 2a. Per-motif power is DRIVEN BY the response magnitude `R` (heterogeneous — key finding)

| Motif (FAMILY 1) | `R` | power N=10 | N=15 | N=20 | MDE₈₀ (N=15) |
|---|---|---|---|---|---|
| RMER→RMEV→RMEL | 0.118 | 1.00 | 1.00 | 1.00 | 0.046 |
| RMDVL→AUAL→AWBL | 0.071 | 0.99 | 1.00 | 1.00 | 0.038 |
| AVJR→AVHR→AWBL | 0.046 | 0.85 | 0.96 | 0.99 | 0.035 |
| RMDVR→URAVL→RMEL | 0.027 | 0.45 | 0.62 | 0.74 | 0.033 |
| RMER→IL2L→URXL (weak) | 0.017 | 0.21 | 0.30 | 0.38 | 0.033 |

→ Motifs with **`R ≥ ~0.05` are well-powered per-motif (≥0.85 at N=10–15)**; weak-response motifs (`R < 0.035`) are
individually **underpowered** even at N=20 (MDE₈₀ ≈ 0.033 ΔF/F — you cannot resolve a drop smaller than the noise floor).
**Selection must require a detectable `R`** — enforced in `PROPOSAL.md` §3 (`|ΔF/F| ≥ 0.04`). 463 motifs meet it.

### 2b. POOLED model discrimination (the actual test) is strongly powered

The pre-registered test pools M FAMILY-1 motifs × N animals (mixed model). Because the twin-vs-structural contrast is
the **full response** (Δ`f`≈1.0), the pooled SE on mean `f` is small even after the design effect:

| N animals | M motifs | DEFF | SE(mean `f`) | power to discriminate `f`=1 vs `f`=0 |
|---|---|---|---|---|
| 10 | 5 | 2.2 | 0.073 | **>0.999** |
| 10 | 10 | 3.7 | 0.067 | **>0.999** |
| 15 | 10 | 3.7 | 0.055 | **>0.999** |
| 20 | 15 | 5.2 | 0.046 | **>0.999** |

## 3. VERDICT — is **10–20 animals × 5–15 motifs** sufficient?

- **To distinguish TWIN from {LDS, NULL}** (the primary milestone — does the wired path carry causal signal): **YES,
  comfortably.** Even **N=10 × M=5** gives >0.99 pooled power, *provided* the motifs are chosen for detectable `R`
  (≥0.04–0.05). The binding constraint is **motif selection (response magnitude), not sample size.**
- **To distinguish LDS from NULL** (FAMILY 2, structural vs dynamical share): **HARDER and partially data-limited.** The
  highest-divergence LDS-vs-null motifs (the AVER convergence hub, #inter=11) have **near-zero pooled measured `R`≈0.00**
  — there is little A-evoked response to silence in the existing pooled data, so per-motif power is ~0.05. Usable
  FAMILY-2 motifs with detectable `R` exist (23 candidates, e.g. AVEL→AVAL→URYVR `R`=0.24, RMEL→OLLR→RMER `R`=0.094 with
  a **sign** disagreement) and reach power ≥0.95 at N=15, but they are fewer and the contrast (Δ`f`≈0.6–0.8) is smaller.
  **Recommend FAMILY 2 as a conditional second stage** (run only if FAMILY 1 is positive), at the **upper** end of the
  range: **N≈15–20 × M≈10–15**.

**Minimum viable experiment (MVE):** **~8–10 animals × 6 FAMILY-1 motifs** (5 distinct silencing targets, all `R≥0.07`:
PROPOSAL rows 1–6). Pooled power >0.99 for the twin-vs-structural contrast; the smallest honest experiment that
discriminates the top-divergence motifs.

**Expanded experiment (if FAMILY-1 ambiguous or to resolve LDS-vs-null):** **~15–20 animals × 12–15 motifs** spanning
both families incl. the sign-disagreement motif (#10) and a parallel-pathway pair; adds the non-intermediate control D
and multi-latency reads. This also absorbs attrition and raises the smallest resolvable per-motif `R` to ~0.03.

## 4. Experimental SPECIFICITY (owner pre-condition 1 — can silencing target B without altering neighbours?)

**Assessment (literature, verified 2026-11-22):**
- **Two-photon single-neuron targeting is demonstrated in C. elegans** on this exact platform — 2P excitation is spatially
  restricted in 3D to ≈one neuron soma; Randi 2023 photobleaches only the targeted neuron, not neighbours
  (`10.1038/s41586-023-06683-4`). The **stimulation** arm's specificity is established.
- **Soma-targeted inhibitory opsins reduce off-target silencing:** stGtACR2 concentrates current at the soma with high
  anion conductance and **reduced axonal excitation** (Mahn et al. 2018, `10.1038/s41467-018-06511-8`), the appropriate
  choice for single-cell silencing.
- **The named off-target risk:** when **multiple opsin-expressing neurons lie in close physical proximity**, 2P light can
  co-recruit a neighbour's opsin (reported for 2P optogenetics generally; mitigations: soma-targeting, holographic/Bayesian
  target optimisation — `biorxiv 2023.05.25.542307`). In worm, the densely-packed nerve ring is where B's immediate
  neighbours sit.

**How the design controls it (pre-committed, §4 of PROPOSAL):** (i) **sham + no-opsin** conditions bound light-only and
cross-talk effects; (ii) **NeuroPAL** read-out directly verifies that B's physical neighbours' activity is unchanged when
B is silenced; (iii) the **non-intermediate control D** (matched degree, off-path) isolates *pathway-specific* ΔC from
generic perturbation; (iv) use a **sparse/cell-specific opsin driver** for B so only B is opsin-positive in the local
neighbourhood, collapsing the proximity risk. Residual risk is **reported, not assumed away**.

## 5. Biggest threat to causal identifiability (honest)

**Parallel-pathway redundancy + network compensation producing a FALSE `f`≈0** (looks like "twin favoured" when the
signal simply re-routed), and its mirror, **off-target silencing of B's neighbours producing a spurious `f`>0**. Both are
why the result is framed as **model discrimination, not reconstruction**: a change on silencing B **supports** causal
involvement but does **not** prove the exact route or recover edge weights. The controls above (non-intermediate D,
tone-subtraction, parallel-pathway pairing, multi-latency, sham/NeuroPAL neighbour check) convert each threat into a
measured quantity rather than an assumption — but none makes the inference a full reconstruction. A secondary empirical
limit: the strongest LDS-vs-null motifs are **weakly responsive in the existing pooled data**, so that sub-question may
remain partly measurement-limited even with this experiment.

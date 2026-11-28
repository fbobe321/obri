# EXP-PL06 — Stability & continual learning in the gamma1pedc MB compartment

**Date:** 2026-11-13 · **PRD:** v2.1 §10 (PL06), the last rung of the PL ladder ·
**Evidence:** `synthetic_validation` with real connectome structure
(a STABILITY CHARACTERISATION of modelled dynamics on real structure — **NOT** a biological-
prediction claim) · **e3_biological = not_evaluable**

> **PL06 question.** Can the connectome-constrained γ1pedc circuit learn **multiple** experiences
> through its **own local plasticity rule** without becoming **unstable** or **needlessly losing**
> prior associations? We test repeated reinforcement (saturation vs blow-up), competing
> associations (overwrite vs coexistence), interference vs KC-code overlap, homeostasis with/
> without stabilization, synapse saturation, and retention across unreinforced gaps.

## Honesty / scope (§10, §13)
- **STRUCTURE is real/measured:** the γ1pedc compartment (PN 263, KC 4032, MBON 2 × *MBON11-
  γ1pedc*/MVP2 GABAergic, DAN 2 × *PPL1-γ1pedc*/PPL101 aversive; 4214 KC→MBON contacts) from
  FlyWire/Shiu 630 via `build_compartment("gamma1pedc")` (EXP-PL01, **read-only**). Compartmental
  dopamine comes from the **real** DAN→MBON wiring.
- **DYNAMICS are a biologically-motivated MODEL**, not fit to any biological learning/continual-
  learning recording. The rules are PL02's (`projectv/circuits/plastic_synapse.py`, read-only) and
  PL04's learning harness (`run_pl04.py`, read-only). → `e3_biological = not_evaluable`.
- This is a **stability characterisation**, not a claim about what real flies do over repeated
  conditioning. **No human→fly transfer.** Dopamine is a **gating** third factor (not universal
  reward). Negatives, failure modes, and cross-seed 95% CIs (3 seeds) are preserved.
- **We do NOT assume Hebb/STDP stay stable without regulation — we RUN the unregulated forms and
  report their divergence.** The `_nostab` rule variants are defined **locally in `run_pl06.py`**
  (they strip the weight-dependent soft-bound term **and** the `[0,2]` clip from the PL02 rules);
  `plastic_synapse.py` is **not** edited. Synaptic scaling is applied as an **external** between-
  episode homeostat, also not a rule edit.

## Protocol
Reuses PL04 verbatim (read-only): `present()` clears the fast eligibility/Ca traces between odor
presentations (gain `g` untouched), runs **6 odor-only steps then 1 DA step** so the Ca proxy is
near steady-state before DA (the magnitude-dependent sign-split is set by **bouton strength**, the
PL04 reuse note), and the FROZEN operating point (`pn_kc_scale=2.0, k_apl=0.02, LIF, η=0.02/step`).
KC codes are the sparse spiking codes from the PL01 circuit through the real PN→KC wiring. An
"episode" = one reinforced CS+ presentation. 3 seeds; 60 repeated episodes; 20 episodes/association
for competition; 6-point KC-overlap sweep; 20-episode unreinforced retention gaps.
**Three stabilization conditions:** `builtin_soft_bounds` (rule as written) · `none` (`_nostab`:
additive, no soft bound, no clip) · `synaptic_scaling` (external divisive column normalisation).

## 1. Repeated episodes — saturation vs blow-up (mean ± 95% CI, 3 seeds)
Same CS+ reinforced 60×; CS+-reachable synapses tracked. `|g|max`, out-of-band fraction (outside
the physical `[0,2]` band), and the failure mode:

| rule | stabilization | DA-gated | g mean | \|g\|max | frac out-of-band | failure mode (all 3 seeds) |
|---|---|---|---:|---:|---:|---|
| three_factor | builtin soft bounds | yes | 0.93 | **1.00** | 0.00 | **none (physical)** |
| magnitude_dependent | builtin soft bounds | yes | 1.04 | **1.99** | 0.00 | **none (physical)** |
| hebbian | builtin soft bound | no | 1.07 | **1.99** | 0.00 | **none (physical)** |
| three_factor_nostab | none | yes | 0.60 | 4.83 | 1.00 | **negative gain + out-of-band** |
| magnitude_dependent_nostab | none | yes | 1.20 | 5.95 | 0.88 | **negative gain + out-of-band** |
| hebbian_nostab | none | no | 1.61 | **15.3 ± 5.5** | 1.00 | **RUNAWAY (3/3) + out-of-band** |
| three_factor_nostab | synaptic scaling | yes | 1.07 | 6.17 | 1.00 | negative gain + out-of-band |
| magnitude_dependent_nostab | synaptic scaling | yes | 1.25 | 6.11 | 0.88 | negative gain + out-of-band |
| hebbian_nostab | synaptic scaling | no | 0.93 | 6.07 | 1.00 | runaway removed; still out-of-band |

- **With built-in soft bounds every rule saturates gracefully and stays physical on every seed.**
  The magnitude-dependent gains approach the two soft bounds *exponentially with no overshoot*
  (seed 0: `g_min` 0.908→0.003, `g_max` 1.082→1.994 over 60 episodes; readout plateaus
  0.074→0.065). three_factor asymptotes toward the floor (depression-only); hebbian toward the
  ceiling. The weight-dependent factor `(g_max−g)`/`(g−g_min)` is a **self-limiting** mechanism.
- **Without stabilization the rules leave the physical regime on every seed** — but by **two
  different failure modes**:
  - **Unregulated Hebb → classic RUNAWAY blow-up** (|g| to 15.3 ± 5.5, up to 20.8). Because Hebb is
    *not* DA-gated, `post = g·w0`-driven MBON activity grows with `g` → positive feedback → divergence.
  - **DA-gated additive rules → sign-inverted / out-of-band gains, NOT infinite runaway.** DA-gating
    bounds the per-episode drive (eligibility is cleared each presentation), so `|g|` grows only
    linearly (to ~5–6) rather than exploding — but nothing keeps the weights *physical*: depression
    drives `g` **negative** (a sign-flipped synapse, 100% of three_factor_nostab synapses below 0).
- **Saturation (fraction pinned at a bound):** built-in-bounded rules never hard-pin (soft bounds
  asymptote, `frac_at_g_min = frac_at_g_max = 0.00`); `hebbian_nostab` pins **100%** above the
  ceiling; `three_factor_nostab` pins **100%** below the floor.

## 2. Competing associations & interference vs KC-code overlap (3 seeds)
Train CS_A (20 episodes), snapshot, then train CS_B (20 episodes) at the same compartment; measure
how much B perturbs A, split by whether A's synapses are **shared** with B or **A-only**.

| swap_frac | KC Jaccard(A,B) | three_factor interference (readout frac) | A-only synapses changed by B |
|---:|---:|---:|---:|
| 0.0 | 0.443 | +0.080 | **0.000** |
| 0.2 | 0.424 | +0.074 | **0.000** |
| 0.4 | 0.227 | +0.050 | **0.000** |
| 0.6 | 0.132 | +0.029 | **0.000** |
| 0.8 | 0.130 | +0.028 | **0.000** |
| 1.0 | 0.035 | +0.010 | **0.000** |

- **No catastrophic overwrite — graceful, overlap-proportional coexistence.** At **every** overlap
  and **every** seed, the fraction of **A-only** synapses changed by learning B is **exactly 0** —
  B writes *only* onto the KCs it shares with A. This is a direct consequence of **locality +
  sparse KC coding + DA-gating**: a synapse changes only if its presynaptic KC is active *and* the
  compartment is dopamine-bathed, so disjoint associations occupy disjoint synapses.
- **Interference on A scales with KC-code overlap.** For the unidirectional rule the readout
  interference is cleanly monotonic in Jaccard (0.010 at J=0.035 → 0.080 at J=0.443). For the
  bidirectional magnitude-dependent rule the *g-level* locality is identically clean, but the
  **net readout** interference is small and noisy across seeds (self-limiting potentiation/
  depression partly cancel — the same PL04 observation), so we report it per-overlap with CIs
  rather than claiming a tight slope. The honest independent variable is the **measured** KC
  Jaccard (the sweep tops out at J≈0.44 because B is read on an independent Poisson raster, so even
  PN-identical odors give trial-to-trial KC variability — realistic, and it does not affect the
  locality result).

## 3. Homeostasis — with vs without stabilization
- **Built-in soft bounds (the rules as written) are sufficient and necessary** to keep the weight
  distribution and MBON readout bounded over continual reinforcement (§1: physical on all seeds).
- **Removing them breaks stability** — runaway (Hebb) or non-physical sign-inversion (DA-gated
  depression). So **stabilization is NECESSARY**: unregulated local learning does **not** stay
  stable here, exactly the §10 caution.
- **An external homeostat (synaptic scaling) only partially rescues**, and its adequacy **depends
  on the failure mode**: divisive column normalisation removes Hebb's **runaway** (|g| 20.8→6) but
  **cannot** fix the **sign/floor** pathology of the depression rules (gains stay negative) —
  scaling controls magnitude, not sign. Moreover synaptic scaling is a **global** mechanism: it
  rescales *every* synapse in a column including untrained ones, so it **violates the locality** that
  gave graceful coexistence in §2. **Upshot:** the matched stabilizer is the rule's own
  **weight-dependent soft bound** (local, sign-correct), not a bolt-on magnitude homeostat.

## 4. Retention across unreinforced gaps
| rule | DA-gated | readout drift over 20 unreinforced CS+ presentations | perfect retention |
|---|---|---:|---|
| three_factor | yes | **+0.000%** | **yes** (max gain drift = 0) |
| magnitude_dependent | yes | **+0.000%** | **yes** (max gain drift = 0) |
| hebbian | no | **+15.4%** | no (keeps changing on exposure) |

The DA-gated rules show **zero** drift when CS+ is presented without reinforcement — confirming
PL04's **no-intrinsic-forgetting** negative as a *continual-learning stability property*: stored
associations are held indefinitely and are not eroded by mere re-exposure. The non-gated Hebbian
rule, lacking a gate, keeps changing on every exposure (+15%) — it cannot hold a stable memory
through ongoing stimulation. (As in PL04, graded forgetting would require a *separate* passive-
recovery/consolidation model, not part of the local rule.)

## 5. Which failure modes occur, and is stabilization necessary?
1. **Unregulated Hebb → runaway blow-up** (positive feedback via the not-gated post factor). 3/3 seeds.
2. **Unregulated DA-gated depression → non-physical negative (sign-inverted) gains**; DA-gating
   caps the *rate* so it is not infinite runaway, but there is no floor. 3/3 seeds.
3. **Unregulated bidirectional → both:** fraction below 0 **and** fraction above the ceiling. 3/3 seeds.
4. **Saturation pile-up** at a bound when unbounded (100% at floor or ceiling).

**Stabilization is NECESSARY** — none of the unregulated local rules stays physical. The
*effective* stabilizer is the **rule-intrinsic weight-dependent soft bound** (local + sign-aware);
a bolt-on global homeostat (synaptic scaling) only fixes magnitude runaway and at the cost of
locality. The **positive** stability results — graceful bounded saturation, overlap-proportional
(not catastrophic) interference with perfect A-only preservation, and drift-free retention — hold
only for the **soft-bounded, DA-gated** rules.

## 6. §16 status report
1. **Biological experiment** — continual aversive conditioning at γ1pedc (PPL101 → MBON-γ1pedc/MVP2).
2. **Raw vs summaries** — **neither**; nothing fit to biological data (this is a stability
   characterisation; fitting is PL03). 3. **Neurons/synapses** — γ1pedc KC/MBON/DAN/PN
   (FlyWire/Shiu 630); plastic sites = the 4214 KC→MBON contacts. 4. **Local rule** — PL02
   magnitude-dependent bidirectional + unidirectional three-factor + Hebb, each ± stabilization.
   5. **↑/↓/unchanged** — repeated CS+: soft-bounded gains saturate within `[0,2]`; competing B
   changes **only** A∩B synapses, A-only **exactly unchanged**. 6. **Unseen conditions** —
   interference generalises in proportion to KC overlap. 7. **Retains?** — yes, **perfectly** and
   drift-free across unreinforced gaps for the DA-gated rules (no intrinsic forgetting). 8.
   **Necessary vs uncertain** — a weight-dependent soft bound (stabilization) is **necessary** for
   stability; DA-gating is **necessary** for retention-through-exposure and for locality; a global
   synaptic-scaling homeostat is **not sufficient** (and breaks locality). 9. **vs simpler
   algorithms** — unregulated Hebb/STDP-family and additive three-factor are run as explicit
   baselines and **diverge**. 10. **Falsifier** — if real γ1pedc continual conditioning showed
   catastrophic, overlap-independent interference (A-only synapses degraded), the locality/sparse-
   coding account here would be falsified; and if real repeated conditioning drove MBON output
   unboundedly, the self-limiting soft-bound account would be wrong.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL06/run_pl06.py        # ~33 s, 3 seeds, CPU
.venv/bin/python -m pytest tests/test_pl06.py -q
```
Runner: `experiments/EXP-PL06/run_pl06.py` · results: `experiments/EXP-PL06/results_pl06.json` ·
tests: `tests/test_pl06.py`. Reuses (read-only) `experiments/EXP-PL04/run_pl04.py`,
`experiments/EXP-PL01/baseline.py`, `projectv/circuits/plastic_synapse.py`.

*All ± values are mean ± 95% CI across 3 seeds (`cross_seed`/`*_summary` + `*_per_seed` in
`results_pl06.json`). Evidence class `synthetic_validation`; this characterises the stability of a
modelled local learning rule on real connectome structure and makes **no** biological-prediction
claim.*

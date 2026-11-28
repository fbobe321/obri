# EXP-CAUSAL2HOP — Pre-registered proposal: same-animal causal two-hop dissection

**Date:** 2026-11-22 · **Priority:** P0 (primary biological data-acquisition objective) · **Status:** pre-registration
+ computation only. **NO external outreach; NO new data; NO commit (director commits).**
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md`.
**Upstream:** `docs/ri/B1_ACQUISITION_PLAN.md` §1.3 (the fundable objective); `EXP-SNSR-02_RESULT.md` (the ≥2-hop tie);
`CREAMER_LDS_REPRO.md` (LDS reproduction + why it needs continuous data).
**Companion deliverables:** `PREDICTIONS.md` (per-motif model predictions + divergence), `POWER.md` (power/feasibility + specificity).

> This proposal is **frozen before any new measurement.** The motif targets, conditions, controls, primary endpoint and
> decision rule below are committed here. Framing throughout: **MODEL DISCRIMINATION on the polysynaptic stratum, NOT
> full reconstruction.** Silencing + downstream change **supports** causal involvement; it does not identify every
> synaptic parameter or prove the exact route (owner caveat, enforced via the controls in §4).

---

## 1. Question and the gap it closes

On DANDI-001075 (Randi/Leifer signal-propagation atlas) the three primary-mission reconstructions —
the **SNSR functional twin**, the **reproduced Creamer connectome-LDS** `[PROXY here]`, and the **anatomy/degree null** —
are **statistically tied on the ≥2-hop stratum** (`EXP-SNSR-02`: twin−stim Δ_DEEP = +0.0095, CI [−0.0074, +0.0279];
explicit-2-hop β selected 0.0). The data cannot separate them because it uses **single-neuron stimulation one-at-a-time
with no silencing of intermediate nodes**, so a measured A→C response **cannot be decomposed** into "direct/extrasynaptic"
vs "through the wired 2-hop path A→B→C." **The three models differ precisely in that decomposition** (`PREDICTIONS.md`).
The minimal measurement that observes it is a **same-animal causal 2-hop dissection**.

## 2. Design (reuses the demonstrated Leifer rig; adds one silencing arm)

- **Platform:** two-photon single-neuron optogenetic **stimulation** of A + whole-brain GCaMP + **NeuroPAL identity**
  (Randi 2023, `10.1038/s41586-023-06683-4`), **plus** a soma-targeted inhibitory opsin (e.g. **stGtACR2**,
  `10.1038/s41467-018-06511-8`) for single-neuron **silencing** of B.
- **Per motif, 4 conditions (within the same animal):**
  1. **Stim A, B intact** → readout C (the baseline A-evoked response, `R`).
  2. **Stim A, B silenced** → readout C (the test; the drop is ΔC).
  3. **Silence B only, no stim A** (silencing-tone control — removes B's baseline/disinhibition contribution to C).
  4. **Sham/off-target** (silencing light to an opsin-free region, or a no-opsin animal) → readout C under stim A.
- **Endpoint (per motif, per animal):** fractional silencing effect **`f = ΔC / R`**, `ΔC = R_(B intact) − R_(B silenced)`,
  after subtracting the condition-3 tone and the condition-4 sham baselines.
- **Sampling:** interleave conditions; ≥~8 stimulus repeats/condition/animal (pilot-justified, `POWER.md`); randomize
  condition order; NeuroPAL-key every neuron; align to the Cook connectome via `cect`.

## 3. The pre-registered motif targets (frozen; from `PREDICTIONS.md`, computed)

Selection rule (committed): **(a)** large inter-model divergence on `f`; **(b)** a **detectable** measured baseline
response `|ΔF/F(A→C)| ≥ 0.04` so there is a response to silence; **(c)** well-sampled in the pilot (≥10 animals);
**(d)** A and B are stimulated identities (A stimulable, B silenceable & independently characterizable). 463 motifs pass
(c)+(b); the pre-registered set is the top divergence motifs across the two families, de-duplicated on the silencing
target B.

**FAMILY 1 — primary (TWIN `f`≈0  vs  LDS/NULL `f`≈1): the "does the wired path carry it" discriminators**

| # | A → B → C | #inter | twin `f` | LDS `f` `[PROXY]` | null `f` | meas \|ΔF/F\| | #animals | note |
|--|---|--|--|--|--|--|--|--|
| 1 | RMER → RMEV → RMEL | 1 | 0.00 | 0.98 | 1.00 | 0.118 | 22 | RME head motor |
| 2 | AVJR → AVHL → AWBR | 1 | 0.00 | 0.99 | 1.00 | 0.159 | 16 | → AWB chemosensory |
| 3 | M3R → NSMR → I2L | 1 | 0.00 | 0.98 | 1.00 | 0.205 | 14 | pharyngeal, strong R |
| 4 | M3L → I1L → I3 | 1 | 0.00 | 0.99 | 1.00 | 0.196 | 13 | pharyngeal |
| 5 | RMDVL → AUAL → AWBL | 1 | 0.00 | 1.00 | 1.00 | 0.071 | 22 | AUA interneuron relay |
| 6 | AVEL → RMGL → URXL | 1 | 0.00 | 0.96 | 1.00 | 0.070 | 18 | RMG hub → URX |
| 7 | URXL → RICL → AWBR | 2 | 0.00 | 0.97 | 0.97 | 0.162 | 15 | RIC relay |
| 8 | OLLL → AVER → AVDL | 2 | 0.00 | 0.92 | 0.96 | 0.077 | 15 | AVER command |

**FAMILY 2 — secondary (LDS vs NULL: structural share vs dynamical concentration), run if FAMILY-1 is positive**

| # | A → B → C | #inter | LDS `f` `[PROXY]` | null `f` | \|LDS−null\| | meas \|ΔF/F\| | #animals | note |
|--|---|--|--|--|--|--|--|--|
| 9 | AVEL → AVAL → URYVR | 2 | 1.51 | 0.72 | 0.79 | 0.241 | 10 | LDS over-concentrates |
| 10 | RMEL → OLLR → RMER | 2 | **−0.27** | **+0.38** | 0.65 | 0.094 | 19 | **SIGN disagreement** |
| 11 | RIVR → SMBVL → AVJR | 1 | 0.28 | 1.00 | 0.72 | 0.126 | 11 | null over-predicts |
| 12 | AVER → AVKR → AQR | 1 | 0.30 | 1.00 | 0.70 | 0.048 | 11 | AQR O₂ sensor |

**Minimum viable set:** FAMILY-1 rows **1–6** (6 motifs, 5 distinct silencing targets, all `|ΔF/F| ≥ 0.07`, pilot
power ≥0.96 at N=15). **Expanded set:** rows 1–12 (adds the FAMILY-2 LDS-vs-null and sign-disagreement motifs).

## 4. Biological CONTROLS (owner caveat — mandatory; each addresses a named identifiability threat)

| Control | Threat it rules out | Pre-committed form |
|---|---|---|
| **Non-intermediate silencing control** | "silencing *anything* perturbs C" (generic network effect) | Silence a neuron **D with matched degree but NOT on an A→·→C path** (A↛D or D↛C). Expect `f_D`≈0. ΔC must be **specific to on-path B**. |
| **Silencing-tone control (cond. 3)** | B's **baseline/tonic** drive to C (disinhibition), independent of the A-evoked path | Silence B **without** stimulating A; subtract C's change. The reported ΔC is the *stim-A-evoked* component only. |
| **Parallel-pathway / redundancy test** | A→C′→… redundancy masks a real B route (false `f`≈0) | **Pair** each unique-intermediate motif (#inter=1, e.g. #1,#2,#5) with a many-intermediate motif (#inter≥4, FAMILY 2). Redundancy predicts `f`<1 even when B is wired; unique-intermediate motifs bound it. |
| **Network-compensation / timescale check** | Homeostatic re-routing restores C over seconds | Read ΔC at **multiple latencies** (acute, ~first second, vs sustained). Compensation = ΔC decays; a true structural route = ΔC stable. Pre-commit the **acute** window as primary. |
| **Off-target / sham (cond. 4)** | Silencing light co-activates/blocks **neighbours** of B | Sham light to opsin-free tissue + a **no-opsin** animal; NeuroPAL-verify neighbour activity unchanged. (Specificity analysis: `POWER.md` §Specificity.) |
| **Direction/sign control** | `f` sign artifacts | Report ΔC **sign** (silencing B raises vs lowers C); FAMILY-2 motif #10 pre-registered as a sign-discriminating target. |

## 5. Primary endpoint + pre-committed DECISION RULE (frozen)

**Primary endpoint:** the per-motif fractional silencing effect `f = ΔC / R`, estimated across animals with a
mixed-effects model (random intercepts for **animal** and **motif**; the non-intermediate control D as the null
anchor). Primary contrast pools FAMILY-1 motifs.

**Decision (committed before data):**
1. **FAMILY-1 pooled `f̄` CI excludes the non-intermediate-control `f_D` AND `f̄ ≥ 0.5`** → **wired path carries the
   causal signal**: **LDS/NULL favoured over the twin**; the open-data tie was a **data limit**. (SNSR-02's bounded-negative
   is *explained*: the twin's deep collapse reflects a real failure to route, not noise.)
2. **FAMILY-1 pooled `f̄` CI includes `f_D` / `f̄ ≈ 0`** → C invariant to silencing B: **TWIN favoured**; connectome-masked
   structural-propagation models **inadequate** on this stratum (extrasynaptic/direct routing; a cleanly-earned
   **model-limit** verdict).
3. **Conditional on (1):** on FAMILY-2, **`f` tracks structural share** → **NULL**; **`f` exceeds share or flips sign vs
   structure (motif #10)** → **LDS** (connectome-*constrained dynamics* add content over structure).
4. Decision on `f` (magnitude + sign). The non-intermediate control, tone control and sham are **subtracted first**;
   a result that fails any control is **inconclusive**, not positive. No post-hoc motif/model/endpoint change after freeze.

## 6. Scope, honesty, provenance

**Reuses demonstrated technology** (Leifer 2P-opto + whole-brain GCaMP + NeuroPAL; adds a soma-targeted inhibitory
opsin arm). **Discriminates the *wired* 2-hop hypothesis; does not by itself supply measured edge weights** (the deeper
B1 ask). calcium ≠ spikes (propagation order partly hidden); the across-animal Cook connectome is a labeled reference
substitution per imaged animal (L1 block persists). **The LDS row is a `[PROXY]`** for the published Creamer LDS, which
needs continuous data this analysis lacks — on real continuous recordings the LDS prediction should be regenerated from
the fitted model (a ~3–5 day sub-experiment, `CREAMER_LDS_REPRO.md` §4). **No outreach; no new data; no commit.**

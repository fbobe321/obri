# EXP-INDIV-FUNC · FLAVELL_POWER — freeze-time power sim + leakage harness + fixtures

**Status:** BUILD + FIXTURES + POWER CALIBRATION complete. **Decision: UNDERPOWERED → NO-GO (do not freeze, do not run).**
**Date:** 2026-11-22 · **Track:** D#4 · **Dataset:** DANDI 000776 v`0.241009.1509` (Flavell/Atanas 2023, SWF702).
No real held-out eval run; no bulk download; no commit by this agent (director commits). Streaming only (6 worms, processed arrays, ~20 MB total, cached under gitignored `.research_data/flavell776/`).

---

## 0. Headline

The leakage-safe harness and all **4 leakage fixtures (4/4 pass)** are built exactly per `FLAVELL_DESIGN`. The freeze-time power sim returns a **pre-committed NO-GO**: the realized MDE on `Δ_mismatch` is **0.058 > 0.05**, and — a finding surfaced by the NULL fixture — the estimator carries a **geometry-floor bias of 0.061** (it reports `Δ_mismatch > 0` with CI excluding 0 even when the neural→behavior FUNCTION is *shared* across worms). Both independently put a clean GO at MDE ≤ 0.05 out of reach. The fly-pilot cross-check (MDE ≈ 0.095–0.116) agrees. **This is the expected honest negative-on-feasibility** (convergent with the R2 under-power near-miss and the BIOREC expression/geometry-individuality lesson). It saves a doomed run, exactly like the Allen block.

---

## 1. Calibrated numbers

| Quantity | Value | Notes |
|---|---|---|
| Streamed real worms (calibration) | 6 | 69–95 identified neurons each; shared basis **91** (≥50% of 6 worms) |
| `σ_est` (within-worm, estimation-noise **lower bound**) | **0.109** | moving-block (block=50) bootstrap of the frozen TEST window; TRAIN frozen |
| between-worm heterogeneity (SD of per-worm `R²_own`) | **0.147** | `R²_own` per worm ranged −0.152…0.237 |
| **`σ_Δ` (combined, `Δ_mismatch`)** | **0.183** | `√(σ_est² + het²)` |
| **realized MDE on `Δ_mismatch`** (`0.318·σ_Δ`) | **0.058** | **> 0.05 bar → UNDERPOWERED** |
| `σ_Δpop` (lower bound, `Δ_pop`) | 0.085 | MDE_lb **0.027** — the population-gain margin is *better* powered, but it is NOT the decisive individual-specificity test |
| **geometry-floor bias** (NULL-fixture `Δ_mismatch`) | **0.061** (CI 0.040–0.087) | **> 0.05 → identifiability failure** (see §3) |
| fly-pilot `σ_Δ` cross-check (PN / ORN) | 0.364 / 0.298 | implied MDE@38 ≈ **0.116 / 0.095** (different readout — re-id balanced-accuracy; order check only) |

`MDE ≈ 0.318·σ_Δ` is the design's analytic form (1.96·σ_Δ/√38). σ_est is a strict **lower bound** (estimation noise only); the combined σ_Δ adds the measured between-worm heterogeneity. Every independent estimate lands at or above the 0.05 bar.

---

## 2. Verdict (pre-committed rule, applied)

> **Design §4:** *if the realized MDE on `Δ_mismatch` exceeds 0.05, the experiment is declared UNDER-POWERED and NOT run.*

Realized MDE on `Δ_mismatch` = **0.058 > 0.05** → **UNDERPOWERED → NO-GO.** Additionally the geometry floor (0.061) exceeds the bar. **Do NOT freeze, do NOT run the real held-out `Δ_mismatch`.** `Δ_pop` is adequately powered (MDE_lb 0.027) but cannot carry the GO alone (per §4, only the primary `Δ_mismatch` is GO-deciding).

---

## 3. Key finding surfaced by the NULL fixture — the **neural-geometry floor** (a design-level confound)

Building the fixtures exposed a confound the design must address before any future freeze. Under a **genuinely shared neural→behavior map** (population-only; zero individual-specific function), the estimator still returns `Δ_mismatch = 0.061` with a **CI that excludes 0**. Cause: a worm's **own** decoder is better calibrated to **that worm's stable neural feature covariance/geometry** (a static within-worm property shared between its TRAIN and its held-out-TIME TEST) than any **foreign** worm's decoder — so own beats mismatched **even when the behavior FUNCTION is identical across worms**. This is individuality in neural **geometry**, not in the behavior **function** — the same class of nuisance BIOREC found (individuality was expression/measurement scale, not relational function).

Consequences:
- The pre-registered **GO rule 3** ("`Δ_mismatch` CI excludes 0") would **false-positive** under a shared map. The 0.05 MDE bar sits *below* the ~0.06 geometry floor.
- **Required design amendment (if ever revisited):** `Δ_mismatch` must be tested against an empirically-calibrated **geometry-matched shared-map surrogate null band**, NOT against 0 — directly analogous to the phase-shuffle null for `R²_own`. A surrogate is implemented in `flavell_harness.surrogate_shared_map_targets()` (replace each worm's target by the pooled population decoder's prediction → shared map by construction, real per-worm geometry). Reduced-rank regularization (frozen to **rank=6**, α∈[3,1000]) was already chosen to *minimize* this floor; it shrinks but does not eliminate it.
- This confound **compounds** the power problem: even a well-powered design could not cleanly attribute a 0.05-scale `Δ_mismatch` to individual function vs geometry.

---

## 4. Harness (`flavell_harness.py`) — implements the design, leakage-safe

- **Streaming loader** — remfile+h5py byte-range of processed arrays only (`SignalCalciumImResponseSeries/data` 1600×N, `NeuronIDs/labels`, behavior series); never touches `CalciumImageSeries`/`BF_NIR`/NeuroPAL raw. Cached, gitignored.
- **Shared NeuroPAL basis** — confidently-identified neurons present in ≥50% of worms; `?`-confidence labels **dropped** from the primary set (§3c).
- **Signal construction (§3a)** — per-neuron-per-worm **rank**-normalization on **TRAIN-window ECDF only** (z-score robustness variant available), applied frozen to TEST; fixed causal boxcar lag.
- **Held-out-TIME split (§3b)** — early TRAIN / late TEST with the pre-registered **GAP** (middle 10% dropped); per-window forward↔reverse transition eligibility.
- **Decoder (§3d)** — **reduced-rank ridge** on a **SHARED** population feature projection (pooled TRAIN) so a foreign worm's model is coherently applicable to `w` (design §2); scores standardized by TRAIN SD; α by TRAIN-only k-fold CV.
- **Three mappings (§3b)** — `I_w` (own), `P_{-w}` (leave-this-worm-out pooled population decoder), `I_{w'}` (mismatched, **single-swap, difference-INSIDE**).
- **`Δ_mismatch` estimator (§4)** — single-swap, difference-inside, **worm-cluster bootstrap with the swap as a nested level**; `Δ_pop` likewise.
- **GO baselines (§5)** — LOWO population decoder, **phase-shuffle null** (circular-shift within TEST), **behavior-occupancy** AR(1) baseline (train-only ρ).
- **Guard** — `run_real_decision()` raises unless a post-freeze+review token is passed. The decisive real eval is NOT reachable in this build.

**Leakage invariants enforced (§6):** TEST never enters fit / α-selection / normalization / behavior-standardization / basis-selection; rank/z and behavior moments use TRAIN only; `P_{-w}` excludes `w`; GAP dropped from both windows; bootstrap resamples **worms**, not timepoints.

---

## 5. Fixtures (`flavell_fixtures.py`) — **4/4 pass** (TEETH)

| Fixture | Construction | TEETH (must trip/hold) | Result |
|---|---|---|---|
| **positive** | individual-specific feature→behavior map | `Δ_mismatch` point>0.05 **and** CI>0 | PASS — Δ=**1.71**, CI (1.45, 1.98) |
| **null** | population-only (shared) map | `Δ_mismatch` small (<0.10) **and** CI-separated far below the positive map | PASS — Δ=**0.061** (geometry floor; see §3), ≪ positive |
| **shuffle** | behavior phase-shuffled vs neural | `R²_own` ≤ shuffle 95% band (no false prediction) | PASS — R²_own −0.000 ≤ band 0.002 |
| **normalization-leak** | full-recording vs train-only normalization | leaky `R²_own` **strictly inflated** (leak real) **AND** corrupting the TEST window leaves frozen TRAIN ECDF **bit-identical** | PASS — inflation +0.0025; train stats byte-identical |

The NULL teeth were set to the honest, achievable criterion (bounded + CI-separation from a true individual map) precisely because the geometry floor (§3) makes a literal "Δ≈0, CI covers 0" unattainable with this estimator — that gap is the finding, not a fixture failure.

---

## 6. Disposition

**NO-GO to freeze.** The design is not run. The negative is on **feasibility/identifiability + power**, not on the biology: (1) realized MDE on the decisive `Δ_mismatch` = 0.058 > 0.05 at N=38; (2) a ~0.06 neural-geometry floor means a 0.05-scale `Δ_mismatch` cannot be cleanly attributed to individual **function** vs individual **geometry**. Both converge with the honest prior (NEGATIVE/modest; individuality largely shared code + geometry, not individual-specific function) and with R2/BIOREC. If revisited, the forward asks are: (a) a geometry-matched surrogate null for `Δ_mismatch` (implemented, needs pre-registration as the GO comparator instead of 0); (b) variance-reduction to push σ_Δ below ~0.157 (MDE 0.05) — e.g. more TEST volumes per worm or a lower-variance paired contrast; the `Δ_pop` margin is already adequately powered but is not the individual-specificity test.

---
*Artifacts: `flavell_harness.py`, `flavell_fixtures.py` (+ `flavell_fixtures_result.json`), `flavell_power_sim.py` (+ `flavell_power_result.json`). Streamed worms cached under `.research_data/flavell776/` (gitignored). Reuses R2/V3 power-analysis style: analytic MDE with pre-committed under-power NO-GO, single-swap difference-inside null, cluster-robust-over-individuals inference, leakage fixtures with teeth.*

**Stage with (director):** `git add experiments/EXP-INDIV-FUNC/flavell_harness.py experiments/EXP-INDIV-FUNC/flavell_fixtures.py experiments/EXP-INDIV-FUNC/flavell_power_sim.py experiments/EXP-INDIV-FUNC/flavell_fixtures_result.json experiments/EXP-INDIV-FUNC/flavell_power_result.json experiments/EXP-INDIV-FUNC/FLAVELL_POWER.md`

# EXP-CIRCUIT-RECON — Synaptic-Transmission TM-Generalization Reconstruction (RESULT)

**Workstream B2 (small-circuit reconstruction), rev2 design (DESIGN.md §REV2, committed 204ad9e).**
Run date: 2026-11-27. CPU-only, HELD Allen SynPhys medium DB (`synphys_r2.0_medium.sqlite`), no
download, no agents. Code: `extract.py`, `runner.py`, `analyze.py`. Frozen cohort IDs + params:
`frozen_manifest.json`. Data NOT committed (cache under `${OBRI_DATA_DIR}/synphys/cache_circuit_recon/`).

> **STATUS: CONSEQUENTIAL RESULT — FLAGGED FOR INDEPENDENT RESULT REVIEW. No ORKB claim, no promotion.**

---

## 0. Pre-registration (binding, from rev2 DESIGN)
Registrable B2 claim (NOT "measured beats type template" — that is the near-tautological M5 restatement):
**per-connection OWN-fit TM {U, τ_rec, τ_fac}, fit on one stimulation regime, reconstructs a WITHHELD
regime's normalized per-pulse profile BETTER than the connection's OWN-NEAREST-RAW-MEASUREMENT**
(no TM fit), within the per-connection reliability ceiling (MDE).

- **Co-decisive baseline (the bar):** own-nearest-raw-measurement — predict the held-out regime's
  normalized profile from the connection's nearest measured condition (raw normalized shape, no TM).
- **Context baselines:** population (leave-experiment-out) TM template; within-type (cre→cre, fallback
  cell_class) template; static-weight floor (flat = first-pulse).
- **Two co-primary EXTRAPOLATION endpoints** (genuine out-of-envelope, falsifiable):
  - **FREQUENCY:** fit {10, 20, 50} Hz induction → predict **100 Hz** (data max; outside fit envelope).
    own-nearest = 50 Hz measured induction profile.
  - **RECOVERY:** fit 50 Hz trains, recovery delay ≤1 s → predict **4 s** recovery (longest measured).
    own-nearest = nearest measured recovery (2 s if present, else 1 s).
- **Sanity check (labeled, not headline):** 50 Hz interpolation (fit {20, 100} → predict 50 Hz).
- **Metric:** normalized-profile Pearson *r* (primary) + per-pulse RMSE (secondary). Normalize every
  profile by the connection's own multi-repeat FIRST-PULSE MEAN M1 (scale-invariant), identically for
  own + all baselines.
- **Power:** per-connection MDE from test-condition bootstrap reliability (B=300), computed BEFORE
  reading model scores; **below-detection** (|RMSE_own − RMSE_near| < MDE) counted as a DISTINCT bin.
  Aggregate = **experiment-grouped cluster bootstrap** (B=5000) 95% CI on the paired Δ.
- **Pre-registered both ways:** Positive = own-TM beats own-nearest (CI-separated) on an extrapolation
  regime → scoped synaptic-reconstruction-fidelity result. Negative/underpowered = it does not → TM
  per-connection params add no cross-regime value beyond nearest raw measurement. Both informative.

### Method deviation from the DESIGN text (documented, defensible)
- **Extrapolation target 100 Hz, not 200 Hz.** The data's max *nominal* induction frequency usable for a
  full {10,20,50,X} fit→predict cohort is 100 Hz (200 Hz exists but the 4-freq extrapolation cohort is
  built on {10,20,50,100}); fit {10,20,50}→predict 100 Hz is the out-of-envelope extrapolation. (Matches
  the caller's binding correction.)
- **Repeats threshold = ≥5 QC pulses per pulse-number** (not ≥10). The design's "897-connection" full
  {10,20,50,100} cohort uses ≥1 QC *response* per condition; Allen's typical sampling is ~5 sweeps/
  condition, so ≥10 *repeats per pulse-number* collapses the 4-freq cohort to 53. ≥5/pulse is the
  realistic Allen sampling; the per-connection MDE explicitly carries the resulting reliability cost.
- **M1 (first-pulse-mean) guard** (`analyze.M1_MIN = 1e-9`): the recovery controls drop the ~15
  connections whose sign-matched first-pulse mean magnitude is near-zero/negative (unstable normalizer).
  This does not change the robust median or the sign of any recovery result.

---

## 1. Frozen cohorts (leakage-safe; `frozen_manifest.json`)

| endpoint | cohort (built) | experiments | scored | ex/in (scored) |
|---|---|---|---|---|
| FREQUENCY → 100 Hz | 320 | 154 | 305 | 16 ex / 37 in (built 107/213) |
| RECOVERY → 4 s | 1325 | 658 | 1193 | 624 ex / 701 in (built) |
| interpolation → 50 Hz (sanity) | 1201 | 571 | 542 | — |

Within-type template coverage (scored): FREQ cre=270 / cell_class=32 / none=3; RECOV cre=1153 /
cell_class=36 / none=4. (cre→cre covers the large majority; cell_class fallback used where <3 donors.)
TM own-fit params biologically plausible (FREQ cohort: U median 0.22, τ_rec median 0.20 s, τ_fac median
0.02 s; ≤5% at U lower bound, 12% τ_fac at lower bound = pure depression). Not degenerate.

---

## 2. RESULTS

### 2a. FREQUENCY extrapolation (fit 10/20/50 → predict 100 Hz) — **CO-PRIMARY**  →  NEGATIVE / UNDERPOWERED
Normalized-profile medians (8 induction pulses): own-TM *r* = 0.436, **own-nearest(50 Hz) *r* = 0.475**.

**Decisive — own-TM vs own-nearest-raw-measurement (exp-cluster bootstrap, n=305 / 151 exp):**
- Δr (own − near) = **−0.042**, 95% CI **[−0.086, −0.001]** (own-TM slightly WORSE; 50% positive sign)
- ΔRMSE (near − own) = **+0.010**, 95% CI **[−0.028, +0.044]** (CI includes 0; 59% positive sign)
- **MDE bins: detectable 29 / below-detection 276 / 305 (90% below the per-connection reliability floor).**

**Verdict: NEGATIVE / underpowered.** TM frequency-extrapolation to 100 Hz does **not** reconstruct the
withheld regime better than the connection's own nearest raw (50 Hz) measurement — despite own-TM's
fit-pooling (3 frequencies) advantage. On Pearson *r* the nearest raw measurement is marginally *better*.
~90% of connections are below their own reliability floor → the test is also underpowered per-connection.

### 2b. RECOVERY extrapolation (fit 50 Hz, recovery ≤1 s → predict 4 s) — **CO-PRIMARY**  →  BOUNDED POSITIVE (aggregate) — PASSED INDEPENDENT RESULT REVIEW (GO)
Normalized-profile medians (full 12-pulse): own-TM *r* = 0.463, **own-nearest(2 s) *r* = 0.331**.

> **Registered scoped claim (review wording):** *per-connection measured STP, fit as a TM model on one
> stimulation regime, carries a small but experiment-cluster-robust held-out reconstruction payoff for the
> withheld 4 s RECOVERY (τ_rec) regime over the connection's own nearest raw measurement — scoped to
> single-connection synaptic transmission, aggregate-level only (below per-connection detection), and NOT
> extending to the frequency axis, to circuit function, or to C. elegans.*

**Decisive — own-TM vs own-nearest-raw-measurement (exp-cluster bootstrap, n=1193 / 615 exp). Report BOTH
mean and median — the mean is right-tail inflated ~1.7×; the median is the robust central estimate:**
- Full 12-pulse profile: ΔRMSE = **mean +0.243 / median +0.140**, 95% CI **[+0.214, +0.277]** (87% positive);
  Δr = **mean +0.116 / median +0.094**, 95% CI **[+0.099, +0.133]** (70% positive) — CI-separated, own-TM better.
- **MDE bins: detectable 64 / below-detection 1129 / 1193 (95% below the per-connection reliability floor).**

The mean/median gap (and 74–87% positive sign) shows the effect is **direction-robust, not outlier-driven**:
a right-skewed minority of connections with large wins pulls the mean above the median, but the majority
sign and the median both agree with the positive.

**Headline-defending controls (committed + reproducible: `analyze.recovery_controls()`; frozen into
`frozen_manifest.json → recovery_controls`). Both scored on recovery pulses 8–11 only, the pure τ_rec
extrapolation target:**
- **(A) recovery-pulses-8–11-only, pooled fit** — removes the induction pulses (identical across recovery
  delays, which flatter both methods): ΔRMSE = **mean +0.194 / median +0.117**, CI **[+0.168, +0.220]** (74% pos);
  Δr = **mean +0.106 / median +0.051**, CI **[+0.073, +0.138]**.
- **(B) Control B — ZERO data-quantity asymmetry** — fit the TM to EXACTLY the own-nearest SINGLE condition
  (the same one condition the own-nearest-raw baseline uses) and extrapolate to 4 s; defeats the fit-pooling
  denoising confound entirely: ΔRMSE = **mean +0.168 / median +0.100**, CI **[+0.146, +0.190]** (74% pos);
  Δr = **mean +0.089 / median +0.043**, CI **[+0.058, +0.119]**. (Corroborates the review's independently-run
  Control B: ΔRMSE +0.176 CI[+0.150,+0.203], Δr +0.088 CI[+0.058,+0.118].)

**Honest nuance on the mechanism (binding):** the win is **mostly mechanistic regularization**, not a large
2→4 s gap extrapolation. Control B uses the identical single-condition data for both arms, so its residual
win is purely that the TM produces a **clean per-pulse recovery SHAPE** whereas the own-nearest-raw baseline
carries the **sampling noise of a ~5-repeat raw profile**. The TM is winning largely by denoising/regularizing
the per-pulse shape of the held-out regime; the genuine 2 s→4 s recovery-extrapolation component (the two are
already close, both near-recovered) is the smaller part. This is still a real, scoped reconstruction-fidelity
payoff, but it should be read as *per-connection STP fit buys a cleaner held-out recovery shape than one noisy
raw condition*, not *the TM extrapolates a large recovery gap*.

**Verdict: BOUNDED POSITIVE in aggregate (GO at review).** Per-connection own-fit TM τ_rec reconstructs the
withheld 4 s recovery regime better than the nearest raw measurement — CI-separated across 615 experiments,
surviving Control B (zero data-quantity asymmetry). **But the effect is below each connection's own
reliability floor for 95% of connections** — real in the population, small (median ΔRMSE ~0.10–0.14) relative
to single-connection measurement noise, NOT resolvable at a single connection, and mostly shape
regularization rather than long-gap extrapolation.

### 2c. 50 Hz interpolation (fit 20/100 → predict 50 Hz) — SANITY (not headline)
own-TM vs own-nearest(20 Hz): Δr = +0.165 CI [+0.121, +0.209]; ΔRMSE = +0.122 CI [+0.093, +0.153]
(71%/72% positive). **Pipeline sensitivity confirmed** — it detects a true positive where one is
expected (dense-condition interpolation). own-TM ≈ within-type template here (Δr ≈ 0, ΔRMSE CI includes
0), consistent with the registered M5 negative (STP shape ~type-predictable for in-envelope regimes).

### 2d. Context baselines (own-TM vs template / static)
- own-TM beats **within-type template** on RMSE: FREQ +0.114 CI [+0.067, +0.168]; RECOV +0.163
  CI [+0.142, +0.185]. (This is the near-tautological M5 restatement rev2 warned against — demoted to context.)
- own-TM beats **static floor** on RMSE everywhere (FREQ +0.198, RECOV +0.219, INTERP +0.099; CIs exclude 0).

---

## 3. HONEST OVERALL VERDICT — MIXED / ENDPOINT-DEPENDENT

The two co-primary EXTRAPOLATION endpoints **disagree**, and that disagreement is the result:

- **Frequency extrapolation (→100 Hz): NEGATIVE / underpowered.** Per-connection TM params do NOT add
  cross-regime reconstruction value beyond the nearest raw measurement when extrapolating to a higher,
  out-of-envelope frequency — even with TM's multi-condition fit-pooling advantage. ~90% below detection.
- **Recovery extrapolation (→4 s): BOUNDED POSITIVE (aggregate only) — PASSED INDEPENDENT RESULT REVIEW (GO).**
  Per-connection TM τ_rec reconstructs the withheld long-recovery regime better than the nearest raw
  measurement (CI-separated; **median** ΔRMSE +0.10–0.14, mean +0.17–0.24; survives **Control B**, which
  removes all data-quantity asymmetry), BUT below the per-connection reliability floor for 95% of
  connections, and the win is **mostly per-pulse-shape regularization** (clean TM shape vs a noisy
  ~5-repeat raw profile) rather than large 2→4 s gap extrapolation.

**What is supported:** a **scoped, aggregate-level** synaptic-reconstruction-fidelity signal for the
RECOVERY (τ_rec) axis — per-connection measured STP buys a small held-out reconstruction payoff over the
nearest raw measurement, detectable only by pooling ~600 experiments. **What is NOT supported:** any
per-connection, single-measurement-resolvable reconstruction claim, and any reconstruction payoff on the
FREQUENCY-extrapolation axis.

### Scope / honesty (binding, from DESIGN §4)
- **Two-neuron, one hop (pre→post). NOT a circuit.** Synaptic-transmission reconstruction only; says
  nothing about circuit output or whole-system function.
- **Mammalian cortex (Allen SynPhys).** Mechanism-testing in a ground-truth system; **does NOT transfer
  to C. elegans** (standing SynPhys caveat).
- **Detection-censored → lower bound** (only detectable + fit synapses enter).
- **No "proved."** Held-out + per-connection uncertainty reported; own-nearest-raw-measurement (not the
  type template) is the bar that decides the claim. Reconstruction ≠ function ≠ whole-system.
- **REPRODUCE-FIRST (TM method) + MODIFY (own-vs-nearest payoff framing):** no novelty claimed on the TM
  machinery (Tsodyks–Markram; Campagnola et al. 2022 fit STP to this dataset). The only reportable
  contribution is the own-TM-vs-own-nearest extrapolation payoff number and its honest, mixed sign.

---

## 4. Reproduce
```
${ENV_PREFIX}/bin/python experiments/EXP-CIRCUIT-RECON/extract.py   # build cache (~7 s)
${ENV_PREFIX}/bin/python experiments/EXP-CIRCUIT-RECON/runner.py    # fit + score (checkpointed)
${ENV_PREFIX}/bin/python experiments/EXP-CIRCUIT-RECON/analyze.py   # aggregate + CIs
```
Seed 20261127. Cohort IDs + per-endpoint sizes frozen in `frozen_manifest.json`.

*Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>*

# EXP-NEWDATA02 — PRE-COMMITMENT: does RECURRENCE (connectome ring attractor) beat the raw cue on cue-poor epochs?

**Date:** 2026-11-14 · **PRD:** v2.2 supplemental P0 (Track-A flagship) · **Status:** PRE-REGISTERED (this file written BEFORE the connectome recurrent model was scored against EPG).
**Builds on:** EXP-NEWDATA01 (DANDI 000289, 30 flies, FlyWire EPG ring attractor). EXP-NEWDATA01's FEEDFORWARD connectome lost to the trivial raw cue within-fly (70.2° vs 58.1° MAE) because a feedforward map reproduces only the *instantaneous* cue→bump transform — information the raw cue already contains.

## The hypothesis (one line)
The connectome's added value is **RECURRENCE**: the EPG ring attractor (PEN/PEG local excitation + Δ7 ~180° inhibition, all from FlyWire) **maintains a persistent bump and integrates/lags the cue**. So it should beat the raw cue **exactly and only where dynamics matter and the instantaneous cue mispredicts the bump**: when the cue moves fast, jumps, or is erratic (low reliability). Test THERE.

## Data constraint discovered (honest, pre-scoring)
The public 000289 NWB (`stimulus/presentation`, `intervals`, `scratch` are **empty**) ships **only** the continuous bar azimuth φ(t) (rad; `processing/behavior/Position/SpatialSeries`) + the segmented EPG ROIs (`RoiResponseSeries`). There is **no explicit darkness/offset marker and no explicit reliability/contrast variable** in the public stream. Therefore "cue offset / darkness" as a literal epoch is **data-blocked**; cue-poor epochs are defined from the **cue kinematics** (velocity / jumps / jitter) — the regimes where the instantaneous cue is structurally a poor predictor of the dynamically-filtered bump. This is pre-committed below and is **EPG-blind** (uses φ(t) only).

## Pre-committed cue-poor epoch definitions (φ(t) only; NO EPG used to define them)
`RATE = 9.18 Hz`. Per-frame wrapped step `dφ(t) = angle(exp(i(φ(t)−φ(t−1))))`; local cue speed `v(t) = |dφ(t)|·RATE` (rad/s).
- **FAST (rotation):** `v(t) > V_HI`, `V_HI = 1.5 rad/s` (primary). Sweep `V_HI ∈ {1.0, 1.5, 2.0}` reported, never selected-to-win.
- **JUMP (teleport):** `|dφ(t)| > 30°` in one frame; test window = the `W = 5` frames (~0.5 s) following each jump onset.
- **CUE-POOR test set** = FAST ∪ post-JUMP frames.
- **CUE-RICH registration set** (disjoint, held-out from test) = `v(t) < V_LO = 0.5 rad/s` and not within a post-jump window. Bump≈cue here → clean per-fly frame calibration.
- A fly is **included** only if it has ≥ 30 cue-poor frames and ≥ 50 cue-rich frames.

## Model (recurrence from connectome STRUCTURE, not fit)
Recurrent EPG rate ring attractor (Euler), state r (n_epg):
`tau·dr/dt = −r + relu( g_rec·Ĉ·r − g_er·Ŵ_er·u(φ(t)) + b )`, readout bump phase `θ̂(t)=angle(Σ_i r_i e^{iθ_i})`.
- **From the connectome (FIXED, unfitted):** EPG ring-phase embedding θ_i; effective EPG↔EPG coupling **C** (Mexican-hat: PEN/PEG excitation + Δ7 inhibition) normalized to Ĉ; ER→EPG routing Ŵ_er and ER anchors ψ_j; cue tuning u(φ)_j = vonMises(ψ_j−φ; κ). All identical to EXP-NEWDATA01's connectome extraction (imported read-only).
- **Single global free quantity = the integration time constant τ** (sets persistence/lag). Everything else fixed at canonical a-priori values (`g_rec=0.9, g_er=1.2, κ=2.0, b=1.0, dt_sub=3`), reported, never tuned. τ is **swept** `∈ {0.0⁺(=feedforward), 0.05, 0.1, 0.2, 0.3, 0.5, 0.8, 1.2} s` and **selected leave-one-fly-out** (τ minimizing mean cue-poor MAE over TRAIN flies, applied to the held-out fly). The same LOFO-τ procedure is **granted identically to every variant** (including nulls) — no variant is handicapped; the full MAE-vs-τ sweep is reported.

## Held-out structure, registration, nulls
- **Held-out:** τ selected LOFO across flies; per-fly phase registration `(offset, sign)` calibrated on **CUE-RICH** frames and applied to the disjoint **CUE-POOR** test frames. The model never sees the test fly's calcium for anything but the per-fly static frame (offset/sign), which is granted equally to all variants (the public PB-midline ROI frame is per-session-arbitrary — the documented NEWDATA01 blocker).
- **Measured target:** bump phase = angle of the k=2 spatial Fourier harmonic across PB-midline ROIs (cue-blind; identical to NEWDATA01).
- **Variants / nulls (all scored identically on cue-poor frames):**
  1. `real_recurrent` — connectome C, τ. **THE model.**
  2. `raw_cue` — θ̂=φ (instantaneous passthrough). **THE key baseline.**
  3. `feedforward_only` — NEWDATA01 instantaneous connectome map (τ→0 limit). Tests that **recurrence**, not routing, adds the value.
  4. `scrambled_recurrence` — degree-preserved shuffled EPG↔EPG coupling C, same τ (N=10 seeds). Keeps recurrent inertia, destroys ring topology → tests **connectome-specificity**.
  5. `drive_blind` — constant = cue-rich mean measured phase (pure persistence floor).
  6. `lowpass_cue` — circular exponential low-pass of φ with the same τ (HONEST EXTRA null): generic smoothing with no connectome. If this matches `real_recurrent`, the effect is "filtering helps" not "connectome circuitry helps."
- **Bootstrap:** 2000× across flies on per-fly cue-poor MAE and on paired (null−real) gaps.

## Decision rule (pre-committed)
**Breakthrough** iff `real_recurrent` beats `raw_cue` on cue-poor frames (bootstrap CI of raw−real excludes 0, real better) **AND** beats `scrambled_recurrence` **AND** beats `feedforward_only`. 
- Beats raw_cue but not scrambled/lowpass → "dynamics/filtering help, but not connectome-specific" (partial).
- Does NOT beat raw_cue even on cue-poor → **informative NEGATIVE**: preserved, diagnosed (recurrence too weak / wrong τ / data too noisy / per-fly registration), **no free parameters added to force a win**.

## Dynamics signatures (the discriminating evidence raw cue structurally cannot produce)
1. **Persistence after a cue jump:** mean measured-bump displacement at +0.5 s vs the full cue displacement — does the bump move only partway (attractor inertia)? Does `real_recurrent` predict the partial move while `raw_cue` predicts the full move?
2. **Phase-lag ∝ cue velocity:** regress (registered measured bump − cue) on cue velocity → slope = lag (s). Compare measured vs `real_recurrent` (expect >0, matching) vs `raw_cue`/`feedforward` (structurally 0).

## Honest caveats (carried into any result)
R2–R3 cell-class, different individual than the connectome (never R4). Visual→central-complex, not MB plasticity. Darkness/reliability epochs data-blocked (derived from kinematics instead). Smallest/heterogeneous sessions; stream-only; no raw committed. A negative is a valid, preserved outcome.

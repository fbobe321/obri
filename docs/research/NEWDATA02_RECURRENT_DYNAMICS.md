# EXP-NEWDATA02 — Does RECURRENCE (the connectome ring attractor) beat the raw cue on cue-poor epochs?

**Date:** 2026-11-14 · **PRD:** v2.2 supplemental P0 (Track-A flagship) · **Data:** DANDI 000289 (Wilson lab EPG ring attractor; CC-BY-4.0; streamed only). · **Builds on:** EXP-NEWDATA01.
**Pre-registration:** `experiments/EXP-NEWDATA02/SPEC.md` (design + metric + nulls + epoch definitions committed BEFORE the connectome recurrent model was scored against EPG). **Evidence:** `held_out_biological_prediction` — **NEGATIVE for the connectome-recurrence claim**, with a **real but connectome-FREE dynamics sub-finding**. Negative preserved, diagnosed; no free parameters added to force a win.

> **One-line result.** On held-out **cue-poor** epochs (fast cue rotation / jumps), the connectome recurrent ring attractor does **NOT** beat the raw cue — it sits near chance (**84.2°** MAE vs raw cue **67.2°**; raw−real **−16.9°**, 95% CI **[−27.3, −6.6]**). It also fails to beat feedforward-only (+0.2°) or scrambled-recurrence (+0.7°): the **ring topology adds no predictive value here**. **But the dynamics hypothesis is itself vindicated in a connectome-free form:** the measured bump **lags the instantaneous cue by ~381 ms** (velocity-proportional, slope −0.092 s), and a generic **low-pass of the cue beats the instantaneous raw cue by ~7°** (60.4° vs 67.2°) on exactly these epochs. So *dynamics matter where the instantaneous cue is uninformative* — but the predictive dynamics are **generic inertia / indicator kinetics, not the connectome's ring-attractor circuitry.** The bottleneck is diagnosed to the **drive**: the connectome ER→EPG routing is a uniformly ~15–17° noisier cue encoder than the raw cue, which recurrence cannot recover.

## 1. The hypothesis and why cue-poor epochs
EXP-NEWDATA01's **feedforward** connectome lost to the trivial raw cue within-fly (70.2° vs 58.1°) because a feedforward map reproduces only the *instantaneous* cue→bump transform — information the raw cue already contains. The connectome's claimed added value is **RECURRENCE**: the EPG ring attractor (PEN/PEG local excitation + Δ7 ~180° inhibition, all from FlyWire) should **maintain/integrate** the bump, beating the raw cue **where dynamics matter and the instantaneous cue mispredicts the bump** — fast rotation, jumps, low reliability. We tested THERE.

**Data constraint (honest).** The public 000289 NWB ships **only** continuous bar azimuth φ(t) + segmented EPG ROIs — `stimulus/presentation`, `intervals`, `scratch` are empty (verified by streaming). There is **no explicit darkness/offset or reliability variable**, so those literal epochs are **data-blocked**. Cue-poor epochs are therefore defined **from the cue kinematics** (EPG-blind, pre-committed): **FAST** `|cue angular velocity| > 1.5 rad/s` ∪ **post-JUMP** (5 frames after a >30°/frame teleport); **cue-rich** (registration) = `|v| < 0.5 rad/s`, disjoint. 14/30 flies have ≥30 cue-poor & ≥50 cue-rich frames (median **251** cue-poor frames/fly).

## 2. Model (recurrence from connectome STRUCTURE, single global free quantity = τ)
Divisive-normalized rate ring attractor over the 51 EPG units, state r: `τ·dr/dt = −r + relu(g_rec·Ĉ·r + g_er·D(φ) + b)`, with fixed-total-activity normalization (the Δ7 global-inhibition role — this is what makes the connectome attractor **cue-steerable** rather than frozen), readout bump phase `θ̂=angle(Σ r_i e^{iθ_i})`. **All structure from FlyWire** (imported read-only from EXP-NEWDATA01): EPG ring-phase embedding θ_i; effective EPG↔EPG Mexican-hat coupling **Ĉ** (validated: local +1921 / distal −163, self-consistently reinforces a bump at the drive phase); ER→EPG routing + ER anchors for the drive `D(φ)`. **Only free quantity = integration time-constant τ** (gains `g_rec=2.0, g_er=1.0, b=0.1, κ=2.0` fixed at an EPG-blind synthetic operating point and reported); τ swept `{0.1,0.2,0.3,0.5,0.8}s` and **selected leave-one-fly-out**, granted identically to every variant. **Nothing fit to calcium.**

## 3. Result — the breakthrough test (pre-committed, held-out, bootstrap across 14 flies)

### Cue-poor held-out MAE (deg; registered per-fly on cue-RICH, scored on disjoint cue-POOR; chance 90°)
| variant | MAE (95% CI) | gap vs real (null−real) |
|---|---|---|
| **real_recurrent** (connectome, τ) | **84.2 [78.2, 90.6]** | — |
| feedforward_only (NEWDATA01, τ→0) | 84.3 [79.5, 89.8] | +0.2 [−3.7, +5.3] |
| scrambled_recurrence (shuffled C, τ) | 84.9 [79.5, 90.9] | +0.7 [−0.8, +3.3] |
| **raw_cue** (instantaneous φ) | **67.2 [56.9, 76.8]** | **−16.9 [−27.3, −6.6]** (raw better) |
| **lowpass_cue** (generic smoothing, τ) | **60.4 [48.3, 71.7]** | **−23.8 [−35.3, −11.9]** (low-pass better) |
| drive_blind (constant) | 89.6 [82.7, 96.2] | +5.4 [+2.0, +8.4] → real better |

**Decision rule outcome (pre-committed):** breakthrough required real_recurrent to beat raw_cue AND scrambled AND feedforward. It beats **none** of them (only the trivial drive-blind floor). **The breakthrough FAILS.** τ selected LOFO = 0.8 s (max smoothing) for both real and low-pass.

## 4. But the DYNAMICS hypothesis is real — in a connectome-free form (pre-registered signatures)
- **Bump lags the cue:** on cue-poor frames the measured bump best matches the cue shifted by **4 frames (~381 ms)**; accounting for the lag improves MAE by **+8.7°**. **Velocity-lag slope −0.092 s**: the bump phase lags the cue proportional to cue speed — the signature of attractor/indicator inertia that the *instantaneous* raw cue structurally cannot produce.
- **Generic low-pass exploits it:** a connectome-free exponential low-pass of the cue (same τ) **beats the instantaneous raw cue by ~7°** on exactly the cue-poor epochs. So "dynamics matter where the instantaneous cue is uninformative" is **confirmed** — just not *by the connectome*.

## 5. Why the connectome recurrent model fails — diagnosed (no params added to force a win)
- **DRIVE-LIMITED, not recurrence-limited.** The connectome ER→EPG routing is a **uniformly ~15–17° noisier cue encoder than the raw cue at all speeds** (cue-rich: feedforward 69° vs raw 52°; cue-poor: 84° vs 67°; both degrade ~15° rich→poor). The recurrent readout **inherits this drive/readout noise floor** — feedforward_only and real_recurrent are identical (84.3 vs 84.2). The handicap traces to NEWDATA01's standing caveat: the ER azimuth anchor = connectome *target* phase (a topographic assumption; the public data lack ER visual receptive fields) and the ER anchors are concentrated, so the connectome's cue→phase map is a compressed, noisy encoder.
- **Ring topology adds nothing predictive here.** scrambled-recurrence (degree-preserved shuffled C) **ties** real (+0.7°, CI includes 0). At its cue-steerable operating point the attractor tracks near-instantaneously (small lag), so it doesn't even reproduce the measured 381 ms lag that a *generous* low-pass captures. Recurrence cannot recover a drive-limited signal.
- **Could a win be manufactured?** Yes — by fitting the ER→azimuth map and the attractor gains to the calcium. That was **declined**: the whole point is circuitry-not-params. A connectome-free low-pass already beats the raw cue, so any connectome "win" obtained by tuning would be indistinguishable from generic smoothing.

## 6. Interpretation (what this does and does not show)
- **Shows (positive sub-finding):** the measured EPG bump is a **temporally-filtered, lagging** readout of the cue (≈381 ms, velocity-proportional), so the instantaneous cue is a demonstrably suboptimal predictor on cue-poor epochs — a real, pre-registered dynamics effect. This is the regime FLY11/FLY12 pointed to, and it is genuinely present.
- **Does NOT show:** any **connectome-specific** recurrent advantage. The predictive dynamics are generic (inertia + GCaMP7f kinetics, both ~hundreds of ms at 9.18 Hz); the FlyWire ring topology, as instantiated here, neither reproduces the lag better than a scalar low-pass nor overcomes the drive handicap. The connectome's held-out *activity*-prediction value on this dataset remains **bounded by its noisy cue→EPG routing**, not unlocked by recurrence.

## 7. Honest caveats (all apply)
- **R2–R3 cell-class, different individual** than the connectome (never R4). **Visual → central complex, not MB plasticity.**
- **Darkness/reliability epochs data-blocked** → cue-poor derived from kinematics; the strongest dynamics regime available is fast-rotation lag (jumps are sparse: a few events/fly).
- **The 381 ms lag is partly indicator kinetics**, not purely circuit dynamics — which *strengthens* the "generic, not connectome-specific" reading.
- **14/30 flies** (those with enough fast-cue frames); smallest/heterogeneous sessions; **stream-only, no raw committed**; bounded compute (≤6000 frames/fly, 6 scramble seeds).
- **The NEGATIVE is preserved**, not massaged. The single global τ was swept and LOFO-selected, granted to every variant; the connectome recurrence lost on its own terms.

## 8. The exact blocker (for a future agent)
To give connectome recurrence a fair shot at a connectome-specific held-out activity win, two **external-data** prerequisites (not model changes): (i) **ER visual receptive fields** to replace the topographic ER-anchor assumption (fixes the ~15–17° drive handicap); (ii) **cross-fly PB-ROI registration** to enable the strict across-fly absolute test (the NEWDATA01 blocker). Absent these, the connectome→EPG channel is drive-limited and a connectome-free low-pass is the honest ceiling on cue-poor epochs.

## 9. Reproduce
```bash
cd <repo-root>
.venv/bin/python experiments/EXP-NEWDATA01/stream_flies.py      # cache ROI+cue -> /tmp (NEWDATA01)
.venv/bin/python experiments/EXP-NEWDATA02/run_recurrent.py     # -> experiments/EXP-NEWDATA02/results.json
# recurrent_model.py (connectome ring attractor + nulls), SPEC.md (pre-registration)
```
All numbers above are in `experiments/EXP-NEWDATA02/results.json` (committed; no raw data).

# OBRI-RC-FLY-ACTIVITY v0.1 — held-out EPG bump-phase prediction (an OPEN / UNSOLVED challenge)

**Experiment:** EXP-BM-FLY-ACTIVITY · **PRD:** v2.2 Track E · **Date:** 2026-11-14 ·
**Status:** packaged (local evaluator only; no hosted leaderboard) · **Evidence:**
`held_out_biological_prediction` — **CURRENTLY UNSOLVED by OBRI's connectome models** (an honest
open challenge, **not** a passing result). · **Data:** DANDI 000289 (Basnak/Wilson lab, EPG ring
attractor; CC-BY-4.0; **streamed only**). · **Builds on:** EXP-NEWDATA01, EXP-NEWDATA02.

> Packages the hard-won NEWDATA01/NEWDATA02 methodological lesson as a reproducible, versioned
> OBRI-RC task: **a reconstruction of a neural generating system must beat the TRIVIAL baselines
> (the raw cue, a low-pass of the cue) — not merely connectivity-scrambled nulls.** On this
> dataset OBRI's connectome models (the EXP-NEWDATA01 feedforward map and the EXP-NEWDATA02
> recurrent ring attractor, both derived from the FlyWire central-complex connectome with **zero**
> parameters fit to the calcium) clear the drive-blind and connectivity-scrambled nulls but do
> **NOT** beat the raw cue or a generic low-pass. The task encodes that failure as a **scoring
> rule**, so "beats the connectivity null" can never be sold as success. (BV01 precedent: a
> benchmark may honestly encode a negative result.)

Task module: `obri_rc/tasks_fly_activity.py` (no other `obri_rc/*.py` edited). Runner:
`experiments/EXP-BM-FLY-ACTIVITY/run_benchmark.py` → `scorecard.json`. Derived fixture:
`experiments/EXP-BM-FLY-ACTIVITY/fly_activity_prep.npz` (+ `fixture_manifest.json`). The
connectome extraction + fixed forward/recurrent models are reused **READ-ONLY** from
`experiments/EXP-NEWDATA01/` and `experiments/EXP-NEWDATA02/`; none is edited.

## Task design
Predict a held-out EPG compass-bump phase θ(t) — the angle of the k=2 PB-midline spatial Fourier
harmonic, fixed **cue-blind** (NEWDATA01) — from the visual-cue azimuth φ(t), **within-fly**
leave-out. The candidate sees **only the cue** φ(t); the measured phase θ(t) (both the
train-calibration frames and the held-out frames) is **PRIVATE**. A single global `(offset, sign)`
is fit on train frames by the evaluator, **identically for every predictor**, absorbing the
unregistered PB-midline frame — the only free quantities granted. Scoring uses a within-fly
2-fold split (calibrate on odd frames → score disjoint even frames, and vice versa; average);
metric = circular MAE in degrees (chance ≈ 90°), lower is better.

Three levels, **never collapsed** into one number:
- **E1 Output** — held-out bump-phase MAE vs the full baseline ladder (all frames).
- **E2 Functional** — cue-poor epochs (`|cue velocity| > 1.5 rad/s` ∪ post-jump), where the
  instantaneous cue mispredicts the bump and **dynamics** matter. A generic low-pass beats the
  instantaneous raw cue here (the real, pre-registered dynamics effect, NEWDATA02) — but the
  connectome recurrence does not.
- **E3 Mechanistic** — `not_evaluable`. No biological mechanism is recovered: the bump↔cue offset
  is set anew each session by **plastic ER→EPG synapses** (Fisher et al. 2019), so
  connectivity/mechanism is not identifiable from this observable. Not scored 0 — a genuine
  `not_evaluable`.

## The baseline-ladder scoring rule (the anti-gaming core)
The baseline **LADDER**, in order of stringency (held-out MAE, lower is a harder bar to clear):

```
drive-blind  <  connectivity-scrambled  <  RAW-CUE  ≈  LOW-PASS-CUE
```

A candidate earns `held_out_biological_prediction` credit **only** if it beats the **RAW-CUE AND
the LOW-PASS** baselines (paired per-fly bootstrap CI excluding 0) — **not** just the scrambled
null. This is the NEWDATA01/02 lesson made into a decision rule: beating the connectivity-
scrambled null alone is **not sufficient**. (Illustration from the committed slice: the raw-cue
predictor beats connectivity-scrambled by **+19.1°** — yet earns no credit, because a trivial
baseline cannot beat itself and the connectome rungs sit *above* the trivial bar.)

## Scorecard — OBRI currently FAILS (honest open challenge)
Committed-slice baseline ladder (n = 8 signal-bearing flies, within-fly held-out MAE, deg):

| ladder rung | all-frames MAE | cue-poor MAE | circ-corr |
|---|---|---|---|
| drive_blind (floor) | 84.66 | 88.83 | −0.001 |
| connectivity_scrambled (null) | 76.76 | 83.42 | +0.229 |
| **connectome_feedforward** (NEWDATA01) | **74.99** | **80.86** | +0.202 |
| **connectome_recurrent** (NEWDATA02, τ=0.8 s) | **77.75** | **84.41** | +0.226 |
| **raw_cue** (trivial) | **57.66** | **60.78** | +0.118 |
| **lowpass_cue** (trivial) | **56.38** | **58.25** | +0.111 |

`connectome_beats_trivial_baselines: false`. The two OBRI connectome models (74.99 / 77.75) are
**worse** than the raw cue (57.66) and the low-pass (56.38) by ~17–21°: they clear
drive-blind/scrambled but **lose to the trivial baselines**. On the cue-poor epochs (E2) the
low-pass (58.25) beats the instantaneous raw cue (60.78) — the real dynamics effect — while the
connectome recurrence (84.41) does not; the predictive dynamics are generic inertia / indicator
kinetics, **not** the ring attractor. Status carried into every scorecard: **OPEN / UNSOLVED**.

The scorecard also carries the frozen **full-cohort** reference CIs (authoritative; the committed
n≤8 slice is a self-contained demonstration that reproduces the same ordering): NEWDATA01 (n=30)
feedforward **70.2 [66.1, 74.0]** vs raw-cue **58.1 [50.3, 65.0]**, paired raw−real **−12.2
[−17.4, −7.5]**; NEWDATA02 cue-poor (n=14) recurrent **84.2 [78.2, 90.6]** vs raw-cue **67.2**,
low-pass **60.4**, paired raw−real **−16.9 [−27.3, −6.6]**, low-pass−real **−23.8 [−35.3, −11.9]**.
Both record `connectome_beats_raw_cue: false`.

## Across-fly variant — declared not_evaluable (biologically ill-posed)
The across-fly test is a **documented `not_evaluable`, NOT a hidden failure.** The public
PB-midline ROI frame is not co-registered across flies **and** the bump↔cue offset is per-fly
**plastic** (verified from the authors' own analysis code, `CX_DATA_DISCOVERY.md`), so a fixed
connectome map cannot predict absolute cue-azimuth→bump-phase across individuals even with perfect
registration. The **within-fly** test is the correct ceiling.

## Diagnosed reason (why OBRI fails) — DRIVE-LIMITED
The connectome ER→EPG routing is a **uniformly ~15–17° noisier cue encoder than the raw cue**
(the topographic ER-anchor assumption; the public data lack ER visual receptive fields).
Recurrence **cannot recover a drive-limited signal** — feedforward_only and real_recurrent are
near-identical, and degree-preserved scrambled recurrence **ties** the real connectome, so the
ring topology adds no predictive value here. A win could be manufactured only by fitting the
ER→azimuth map to the calcium, which was **declined** (circuitry-not-params; a connectome-free
low-pass already beats the raw cue, so any tuned "win" would be indistinguishable from generic
smoothing). The exact unblocker (NEWDATA02 §8): external **ER visual receptive fields** to replace
the topographic anchor, and **cross-fly PB-ROI registration** for the strict across-fly test.

## Leakage note + fixture + version manifest
- **Leakage discipline (`leakage_check` passes).** The private measured phase θ(t) — train-
  calibration or held-out — never appears in the public payload (candidate sees only `{"cue"}`);
  the connectome reference drive is a FIXED forward-model output carrying no measured phase
  (ff ≠ θ); the global `(offset, sign)` is fit on train frames by the evaluator, identically for
  all predictors. No cue-answer leaks into the drive; scoring is leave-one-fly-out.
- **Derived fixture, no raw committed.** `fly_activity_prep.npz` is **558 KB** (< 1 MB), float16
  phase vectors only (`phi, theta, ff, rec, scr` per fly; ~0.18° quantization, negligible vs ~60°
  MAE) — **no raw movie**. `fixture_manifest.json` documents full provenance (DANDI 000289
  streamed-only via the bounded EXP-NEWDATA01 ROI+cue cache, never committed; `no_raw_committed:
  true`), the signal-bearing selection (within-fly raw-cue MAE < 75°, first 8), τ=0.8 s, and the
  scramble seed.
- **Versioning.** benchmark `OBRI-RC-v0.1`, evaluator `eval-0.1.0`, scoring `score-0.1.0`, task
  `fly-activity-task-0.1.0`, fixture `fly-activity-fixture-0.1.0`. **Evaluator = local runner
  only; no hosted leaderboard** (OBRI_RC_SPEC §5).

## Honest scope / caveats (carried into every scorecard)
- **CURRENTLY UNSOLVED** by OBRI's connectome models — an open challenge, **not** a passing result
  and **not** connectivity recovery.
- **R2–R3 cell-class, a different individual** than the connectome (never R4). **Visual → central
  complex, not MB plasticity.** Biological ≠ synthetic ground truth. Stream-only; no raw committed.

## Reproduce
```bash
.venv/bin/python experiments/EXP-BM-FLY-ACTIVITY/run_benchmark.py
.venv/bin/python -m pytest tests/test_obri_rc_fly_activity.py -q
```
Light compute (CPU, `torch.set_num_threads(1)`): the runner reads the committed derived fixture
and scores the floor + two trivial baselines, always carrying the full connectome reference
ladder (feedforward + recurrent) — which does **not** clear the bar. Nothing is overclaimed.
(If the fixture is absent, `prep_fixture.py` rederives it from the bounded EXP-NEWDATA01 ROI+cue
cache; streaming only, nothing raw committed.)

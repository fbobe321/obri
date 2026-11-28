# SHDBENCH01 A2 — Set-point control: dynamic regulation vs a favorable firing-rate constraint?

**Scope.** Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠
biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating point. B4 =
firing-rate homeostasis (per-unit adaptive threshold), `near_mod` regime (r\*=0.18, β=0.10,
τ=20), **FROZEN**. 10 paired seeds (0–9); MECH and CTRL reused bit-exact from the committed B4
result (bit-exact guard passes). TEST touched once/arm/seed; the static gain is tuned on the
speaker-disjoint val only (to a B4-derived rate target) — no test-tuning.

## Question
B4 both (i) **operates at a lower mean firing rate** (~0.18 vs plain-B0 ~0.21) and (ii)
**dynamically regulates** each unit toward r\* within every sequence. Which half carries the
benefit — the dynamic feedback regulation, or simply operating at a lower/constrained rate?

## The control — StaticThreshold
A **constant, uniform multiplicative threshold gain g (>1)** on every hidden unit, applied every
step, with **no adaptation and no feedback** (`update()` is a strict no-op; θ never changes from
g). It plugs into the same `homeostasis` seam as B4, so the only difference from B4 is: static
constant gain vs B4's dynamic per-unit r_est→θ feedback. Zero trainable params; deterministic.
g is tuned on the speaker-disjoint val (mean val firing-rate over 2 seeds, closest to the
B4-derived target 0.181). Three-way paired comparison: **B4 / STATIC / CTRL**.

## Control-validity outcome (reported honestly)
The static gain is a **weak, noisy rate knob**: a global threshold offset only loosely pins the
post-training firing rate (the trained weights compensate), and the mean val-rate is non-monotone
in g. Selected **g\* = 1.4** (mean val-rate 0.184). The frozen STATIC arm then settled at **test
rate 0.204** — between B4 (0.181) and plain B0 (0.214), i.e. a modestly lower/sparser rate than
B0, but **not within the ±0.02 rate-match tolerance of B4** (gap 0.024). So A2 achieves an
*approximate*, not exact, rate match. **Caveat (selection fragility):** because the knob is noisy,
*which* g minimises the val-rate gap is itself sensitive to the tuning seeds, and STATIC's accuracy
is correspondingly sensitive — this limits the precision of the isolation (see Limitations).

## Results (10 paired seeds)

| Arm | mean test acc | 95% t-CI | mean test rate |
|---|---|---|---|
| MECH (B4) | **0.6304** | [0.6014, 0.6594] | 0.181 |
| STATIC (B0 + static threshold g=1.4) | 0.5988 | [0.5782, 0.6194] | 0.204 |
| CTRL (plain B0) | 0.5598 | [0.5320, 0.5877] | 0.214 |

| Contrast | paired Δ | 95% t-CI | excludes 0 | reads |
|---|---|---|---|---|
| **STATIC − CTRL** (rate constraint alone) | **+0.0389** | [0.0037, 0.0741] | ✅ | the lower/sparser rate **alone helps** |
| **B4 − STATIC** (regulation vs rate) | +0.0316 | [−0.0053, 0.0685] | ❌ | B4 **not distinguishable** from the static control |
| B4 − CTRL (anchor) | +0.0705 | [0.0274, 0.1137] | ✅ | the committed B4 positive |

## Verdict (deflationary, honest)
**The lower firing-rate OPERATING POINT is the leading IDENTIFIED contributor (~55% of the gain,
direction robust); the regulation-vs-rate split is OPEN at n=10 — regulation is neither demonstrated
nor excluded** (external-review wording: the rate-match FAILED, so this cannot cleanly isolate
regulation from rate). A non-feedback static threshold increase that merely lowers/sparsifies firing
(STATIC, rate 0.204) already recovers most of the gain over plain B0 (**+0.039, CI excludes 0**),
and at that operating point **B4 is not statistically distinguishable from the static control**
(B4 − STATIC +0.032, CI includes 0 at n=10). The picture is monotone in rate: plain B0 (0.214,
baseline) → static-threshold (0.204, +0.039) → B4 (0.181, +0.071) — **lower firing rate tracks
higher accuracy**, and B4 simply reaches the lowest rate.

So A2 does **not** establish that B4's *dynamic per-unit feedback* is necessary. Its point estimate
adds +0.032 over the (approximately) rate-matched static control, but this is a small, **non-
significant** increment — consistent with B4's further rate reduction (0.204 → 0.181) rather than
requiring a separate regulation mechanism. The honest reading: **B4's engineering benefit is
substantially, possibly entirely, an effect of operating at a lower/sparser firing rate**, which a
static threshold also delivers; dynamic regulation contributes at most a small, undetected-at-n=10
increment — and additionally **holds the rate lower and more stably** than a static knob can.

## Limitations
- **Rate-match is approximate** (STATIC 0.204 vs B4 0.181; outside the 0.02 tol). A perfectly
  rate-matched non-feedback control was not attainable: a single global threshold is a weak rate
  controller, and the trained weights compensate, so the equilibrium rate is only loosely set.
- **Selection fragility:** the gain whose mean val-rate best matches the target is sensitive to the
  tuning seeds (the knob is non-monotone in g); STATIC's accuracy is correspondingly sensitive, so
  the precise B4 − STATIC gap should be read as indicative, not definitive.
- The static control matches B4's *mean* rate only; it does not reproduce B4's per-unit rate
  *equalisation*. The clean separation of "dynamic feedback" from "per-unit operating-rate shaping"
  is not fully achievable with B4's design (θ is recomputed per sequence from spike history, so
  there is no fixed learned set-point vector to freeze).

## Reproduce
```
.venv/bin/python -m benchmark.run_shdbench01_a2_setpoint
.venv/bin/python -m pytest tests/test_shdbench01_a2_setpoint.py -q
```
Runner `benchmark/run_shdbench01_a2_setpoint.py`; result
`benchmark/result_shdbench01_a2_setpoint.json` (runtime 34.9 min, 4 threads). Data never
committed (`.research_data/` gitignored).

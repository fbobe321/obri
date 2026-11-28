# EXP-PL17 — MECHANISM-DISCRIMINATION VALIDATION: do the two preregistered statistics RECOVER the true mechanism?

**Date:** 2026-11-15 · **Track:** plasticity mechanism discrimination · **Milestone:** EXP-PL17 ·
**Evidence level:** `synthetic_validation` (METHOD validation). **e3_biological = `not_evaluable`.
No external data. No human→fly transfer.** `torch.set_num_threads(1)`.

> **What this is.** OBRI holds two *preregistered* statistics meant to discriminate plasticity
> mechanisms once biological data arrive: **PL10 E1** (receptor-knockout lobe-abolition →
> STDP-single-kernel vs two-pathway) and **PL16 primary** (partial Spearman
> ρ(sign, axis | weight) → conflated vs decoupled weight–sign). Before requesting the data we
> must know the **statistics themselves work**. PL17 generates **labeled** synthetic datasets from
> a **known** generator, applies each statistic **unchanged** (imported READ-ONLY from EXP-PL10 /
> EXP-PL16), and reports **recovery, power, and the false-positive rate** — feeding **both** truths,
> not just the one each statistic is "supposed" to flag. **The statistics are under test; nothing
> is re-tuned to pass.** Decision thresholds are fixed a priori.

---

## Headline verdicts

| statistic | recovers truth? | power @ biological N/noise | false-positive rate | verdict for the data request |
|---|---|---|---|---|
| **PL16 partial-corr** ρ(sign,axis\|weight) | **YES** | **1.00** at Davidson N≈263 (ref α=0.25, σ_axial=1.0) | **≈nominal 0.05** (0.02–0.04) **with a clean weight** | **STRENGTHENED** — but **QUALIFIED by a loud blind spot: the weight proxy must be measured accurately** (noisy weight → FPR inflates to 0.3–0.7, mimicking decoupling) |
| **PL10 E1 receptor-KO** | **YES, but only under the STRICT reading** | reliable only at **low per-fly noise** (σ≲0.01) or **N≳20** for σ=0.02 | **STRICT: ≈0** (excellent); **LENIENT: ≥0.10 floor, up to 0.77** | **QUALIFIED** — use the **strict complementary-lobe rule**; power is bottlenecked by the **weak DopR2-KO depression lobe**, so that KO arm needs extra N / clean imaging |

Both statistics **recover the true mechanism** on labeled synthetic draws. Neither is a "always
says decouple / two-pathway" artifact. But **each carries a specific blind spot that must be
stated in the data request**, reported loudly below.

---

## AXIS 1 — TIMING: PL10 E1 receptor-knockout lobe-abolition

**Generators (labeled, from the PL10 model read-only).** The odor↔DA timing curve has a forward
(potentiation, delay>0) lobe and a reverse (depression, delay<0) lobe.

- **STDP single kernel (truth):** ONE receptor. The experimental triplet {WT, DopR1-mutant,
  DopR2-mutant} is {bimodal, **flat** (the real receptor → whole kernel dies), **unchanged** (the
  irrelevant receptor)}. **No single KO is monophasic.**
- **Two-pathway (truth):** {WT, **DopR1-KO → monophasic potentiation** (forward survivor
  ≈ +0.038 window-mean), **DopR2-KO → monophasic depression** (reverse survivor ≈ **−0.0136**)}.

**Measurement model.** Each condition is recorded in N flies; each fly reports a per-lobe
window-mean = true lobe magnitude + 𝒩(0, σ) (per-fly biological+measurement noise). A lobe is
**"alive"** iff a two-sided one-sample t-test (df=N−1, **α=0.05, fixed a priori**) rejects zero.
This is PL10's qualitative "is the lobe present?" reading made statistical for finite N.

**Two decision readings tested.**
- **Lenient:** call *two-pathway* if **any** single KO looks monophasic.
- **Strict** (the actual E1 structural signature): call *two-pathway* **only if the two KOs
  abolish COMPLEMENTARY lobes** — one forward-only **and** the other reverse-only. STDP cannot
  produce two complementary monophasic KOs.

### Recovery / power / FPR (B=4000 draws/cell)

**STRICT reading — power** (P(call two-pathway | two-pathway truth)):

| N \ σ | 0.005 | 0.01 | 0.02 | 0.03 | 0.05 | 0.08 |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0.84 | 0.40 | 0.10 | 0.04 | 0.01 | 0.01 |
| 8 | 0.91 | 0.83 | 0.35 | 0.16 | 0.04 | 0.01 |
| 12 | 0.90 | 0.90 | 0.52 | 0.26 | 0.08 | 0.03 |
| 20 | 0.92 | 0.91 | 0.73 | 0.42 | 0.17 | 0.05 |
| 40 | 0.90 | 0.91 | 0.89 | 0.72 | 0.35 | 0.14 |

**STRICT reading — false-positive rate** (P(call two-pathway | STDP truth)): **≤ 0.035
everywhere, ≈0 at low noise.** The strict complementary rule is **highly specific** — an STDP
truth is essentially never mistaken for two-pathway, because STDP cannot yield two complementary
monophasic KOs even under noise.

**LENIENT reading — FALSE-POSITIVE RATE (loud failure):** **≥ 0.10 at *every* cell, rising to
0.77** at high noise. Even at σ=0.005 the lenient FPR is **0.10** — a *structural floor*: the
flat STDP-KO condition has two independent lobe tests, so P(exactly one spuriously significant)
≈ 2·0.05·0.95 ≈ 0.10. At higher noise the intact-KO's weak reverse lobe also drops out and it too
reads "monophasic." **⇒ The lenient "any monophasic KO" reading is unusable as a discriminator.**
PL10's E1 must be applied as the **strict complementary-lobe rule** — which it already specifies
structurally ("single KO abolishes exactly ONE lobe", *each* receptor its own lobe).

### Reliable vs failure regime (strict rule)

- **RELIABLE:** σ ≲ 0.01 (per-fly lobe noise ≲ 0.7× the weak depression lobe) with **N ≥ 6**
  → power 0.83–0.92, FPR ≈ 0; **or** σ = 0.02 with **N ≥ 20** (power 0.73) / N = 40 (0.89).
- **FAILS (under-powered):** σ ≥ 0.03 at N ≤ 12 (power ≤ 0.26), σ ≥ 0.05 at any N ≤ 20. FPR stays
  low here — the failure is **missed detections**, not false alarms.
- **Binding constraint = the weak DopR2-KO depression lobe (≈ −0.0136 window-mean, ~⅓ of the
  DopR1-KO forward survivor, ~1/7 of the WT forward peak).** Power is set by resolving *that small
  depression lobe*; the forward arm is easy. **This is the honest qualifier for the Handler
  request: the DopR2-mutant depression arm needs the most flies / cleanest imaging.**

### Is Handler's realistic N/noise in the reliable zone?

Handler-type 2-photon timing curves use ~5–15 flies/point with relatively clean imaging. **If
per-fly lobe noise is low (σ≈0.01, clean imaging), N≈8–12 gives power 0.83–0.90 → reliable.** If
the per-fly noise is σ≈0.02–0.03, N must rise to ≈20–40 **specifically for the DopR2-KO
(depression) arm**. **⇒ E1 is recoverable at realistic N, but the request should specify adequate
N on the weak-lobe (DopR2) knockout** rather than assume symmetric sampling.

---

## AXIS 2 — WEIGHT-SIGN: PL16 partial-correlation ρ(sign, axis | weight)

**Generators (labeled, PL16 `generate_population` read-only), on an anatomy-faithful synthetic
bouton pool** (5 compartments, real non-monotone contact medians [4,2,4,8,4]; reproduces PL16's
full-pool separation −0.03 / −0.69):

- **Conflate (truth):** `b = u·exp(ε)` (α=0) → sign is deterministic in weight; ρ should be 0.
- **Decouple (truth):** `b = u·exp(α·(a−3)+field+ε)` (α=0.25 ref) → independent axial sign field;
  ρ should be ≠0 (negative).

**Decision rule (preregistered, fixed):** reject conflation iff **|ρ̂| > τ**, τ = 0.975 quantile
of |ρ| under the conflate null at N (nominal two-sided FPR = 0.05 by construction *when the
calibration matches reality*).

### Recovery / power / FPR vs N (B=2000/label/cell, α=0.25, σ_axial=1.0, clean weight)

| N | τ | FPR (conflate truth) | power (decouple truth) |
|---:|---:|---:|---:|
| 100 | 0.235 | 0.024 | 1.000 |
| 200 | 0.169 | 0.021 | 1.000 |
| **263** | **0.138** | **0.040** | **1.000** |
| 500 | 0.111 | 0.020 | 1.000 |

**FPR holds at ≈ nominal 0.05 (0.02–0.04) and power = 1.00 at every N ≥ 100.** Davidson's N≈263
**amply recovers** the decoupling truth with a correctly-calibrated false-positive rate. This
confirms PL16's power claim on *labeled* draws.

### Power vs axial-field scatter at N=263 (the MDE regime)

| σ_axial | realized ρ | power | FPR |
|---:|---:|---:|---:|
| 0 → 2 | 0.86 → 0.55 | 1.000 | ~0.03 |
| 4 | 0.32 | 0.997 | 0.025 |
| 8 | 0.17 | 0.661 | 0.034 |
| 16 | 0.08 | 0.168 | 0.026 |
| 32 | 0.04 | 0.065 | 0.029 |

Power stays 1.0 while the realized |ρ| ≳ 0.3 and crosses 0.8 near |ρ| ≈ 0.17 — matching PL16's
analytic MDE (0.172). **FPR is well-controlled throughout.** The reference decoupling effect
(|ρ| ≈ 0.5–0.86) is far above the floor. **Only a very weak / heavily-scattered axial field
(|ρ| ≲ 0.17) is unresolvable at N=263** — consistent with PL16.

### 🔴 LOUD BLIND SPOT — a noisy WEIGHT control inflates the false-positive rate

The partial correlation controls for the **weight**. If the weight proxy (EM contacts / EPSC amp /
baseline response) is **measured with error**, controlling for the *noisy* weight leaves residual
**true-weight** sign structure; and because weight is **axis-correlated** in the anatomy, that
residual **leaks into the partial correlation as a spurious negative ρ — in exactly the direction
decoupling predicts.** Fed a **conflation** truth with multiplicative weight-measurement error
σ_w, scored against the clean-weight τ:

| σ_w (weight meas. error) | conflate ρ̄ | **FPR** |
|---:|---:|---:|
| 0.0 | −0.010 | 0.034 |
| 0.1 | −0.025 | 0.034 |
| 0.2 | −0.053 | **0.086** |
| 0.4 | −0.113 | **0.306** |
| 0.8 | −0.179 | **0.721** |

**A ≳20% weight-measurement error doubles the false-positive rate; ≳40% destroys the test
(FPR 0.3–0.7).** Noisy weight measurement **mimics decoupling.** This is the single most important
qualifier for the Davidson/Hige data request:

- **The per-bouton weight must be measured accurately** (low-error EM contact count or a clean
  EPSC/baseline-response proxy), **or**
- the request must include **a weight-error estimate** (e.g., repeat measures) so τ can be
  **re-calibrated under the realized weight noise** (the conflate null widens with σ_w), **or**
- use a weight proxy with **independent axial structure removed**. 

Without this, a conflation truth could be falsely reported as decoupling purely from weight
measurement noise. **This does not weaken the request for the datum — it sharpens its spec.**

---

## Bottom line for the two data requests

1. **PL16 (Davidson paired per-bouton, N≈263) — STRENGTHENED, with one spec added.** The
   partial-correlation statistic genuinely recovers the true mechanism at Davidson's N with
   power 1.0 and a correctly-calibrated ~5% FPR, for any axial effect producing |ρ| ≳ 0.17. **Add
   to the request: an accurate per-bouton weight proxy (or its measurement-error estimate), because
   a noisy weight control inflates the false-positive rate and can mimic decoupling.**
2. **PL10 (Handler receptor-specific timing curves) — QUALIFIED.** The receptor-KO discriminator
   recovers the true mechanism **only under the strict complementary-lobe reading** (the lenient
   "any monophasic KO" reading has an unusable ≥0.10 FPR floor). Power is bottlenecked by the
   **weak DopR2-KO depression lobe**; it is reliable at clean-imaging noise (σ≲0.01) with N≈8–12,
   but **the DopR2 (depression) knockout arm needs the most flies.** **Add to the request:
   adequate N specifically on the DopR2-mutant depression arm, and analyze with the strict
   complementary-lobe rule.**

Both statistics are **sound discriminators within a stated regime**; PL17 marks exactly where each
is reliable and where it fails, so neither data request rests on a statistic with a hidden
false-positive problem.

---

## Honesty / strictness

- **Statistics under test, not re-tuned.** PL10's model + lobe reading and PL16's
  `partial_spearman` / `generate_population` are imported **READ-ONLY**; thresholds (timing α=0.05;
  weight-sign preregistered τ) are **fixed a priori**. Both truths are fed — reported FPR is
  honest, not assumed.
- **Labeled synthetic ground truth; no external data.** The generators carry known labels; the
  biological datum is still awaited. e3_biological = `not_evaluable`. No human→fly transfer.
- **Frozen baselines + PL08/09/10/14/16 untouched** (reused read-only). PL17 owns only
  `experiments/EXP-PL17/`, `tests/test_pl17.py`, and this doc.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL17/run_pl17.py        # ~28 s, CPU, torch.set_num_threads(1)
.venv/bin/python -m pytest tests/test_pl17.py -q
```

Runner: `experiments/EXP-PL17/run_pl17.py` · results: `experiments/EXP-PL17/results_pl17.json` ·
tests: `tests/test_pl17.py`. Reused **READ-ONLY**: `experiments/EXP-PL10/run_pl10.py`,
`experiments/EXP-PL16/run_pl16.py`, `projectv/circuits/plastic_synapse.py` (`PlasticityParams`).

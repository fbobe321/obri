# EXP-PL11 — Does the unified local plasticity rule still learn / retain / stay-stable / coexist at FULL connectome scale?

**Date:** 2026-11-13 · **PRD:** v2.1 (P3) — the next decisive milestone (circuit scale) ·
**Evidence level:** `synthetic_validation`; **e3_biological = `not_evaluable`** — this is the
**SIMULATION SIDE** of the decisive milestone (no real fly post-learning multi-compartment
recording to validate against). **No human→fly transfer.** Dopamine is a **gating** third
factor, not universal reward. The appetitive↔aversive sign is **ENCODED** (PL07), not predicted.

> **The question.** Everything in PL04–PL09 lives at ONE compartment (γ1pedc). PL11 asks the
> decisive scale question: does the biologically-grounded PL09 **unified** local rule still
> **learn / retain / stay stable / coexist** when embedded in a MUCH larger, anatomically-
> grounded circuit — the **full extracted mushroom body** (all ~5000 KC, **five** MBON
> compartments γ1–γ5 with their **real** PAM/PPL1 dopaminergic teachers, global APL sparse
> coding) — or do **new failure modes / cross-compartment interference / recurrent effects**
> emerge that the single-compartment story missed? **Honest either way; negatives preserved.**

## Scale actually run (bounded compute)

| | single-compartment (PL04/PL06/PL09) | **PL11 full MB (at scale)** |
|---|---|---|
| compartments | 1 (γ1pedc) | **5** (γ1pedc, γ2, γ3, γ4, γ5) |
| MBON columns | 2 | **10** |
| KC population | 4032 (γ1pedc fan-in) | **4900** (union; **96%** of all 5095 KC) |
| plastic KC→MBON gain entries | 4214 | **49 000** (4900 × 10 matrix) |
| DAN teachers | PPL101 only | **PAM + PPL1**, compartment-appropriate valence |

Full MB extracted read-only from FlyWire/Shiu-630 (`extract_circuit`): 563 PN / 5095 KC /
83 MBON / 298 DAN. The 5 γ compartments selected by MBON cell_type (Aso-2014 MBON11/12/09/05/01);
**DAN identity (PAM appetitive vs PPL1 aversive) read from the real `cell_type` field agrees with
the literature valence for all five** (as PL07). 3 seeds. **Runtime ≈ 7 s, CPU** (pure-numpy rule
over the full population; no GPU needed — reported as run).

## What is REAL / ENCODED / MODELLED (anti-circularity)
- **REAL (structure):** full MB connectivity + per-pair EM contact counts; which MBON = which
  compartment; PAM/PPL1 DAN identity per compartment. Read-only.
- **ENCODED (biological INPUT, NOT credited):** per-compartment **valence sign** (appetitive +1 /
  aversive −1) via `set_receptor_mod` (PL07 identities). It multiplies into Δg.
- **MODELLED:** the PL09 `UnifiedPlasticityRule` (read-only subclass of the PL02 candidate), global
  APL as k-WTA sparseness over the full KC population, the **separate** passive-recovery retention
  model. **Not fit to any biological learning recording.**

Offline-frozen vs in-circuit (§8): η=0.02, τ_recover=60, global APL sparsity 0.05, **one** global
crossover θ/width from the full-circuit bouton distribution (no per-compartment refit), and the
encoded valence signs are all **offline-frozen**; the **only** thing that learns in-circuit is the
per-(KC,compartment) gain `g`, via `rule.step` (verified: no optimizer, no backprop — below).

---

## 1. LEARNING — multi-compartment acquisition (all 5 conditioned at once, own valence)

CS+ paired with every compartment's DAN (compartment-appropriate valence); CS− unpaired. We
report **two** metrics, kept honest and separate:

- **GAIN-space** net Δg over CS+-reachable synapses (the PL07 metric), and
- **READOUT** change = mean MBON output `g·w0` (the PL04 metric, the behaviourally relevant one).

| compartment | valence (rec) | READOUT CS+ Δ (3 seeds) | GAIN net Δg | gain sign = valence? | CS+-specific? |
|---|---|---:|---:|:--:|:--:|
| γ1pedc | aversive (−1) | +12.9 / −0.0 / +3.1 % | −0.075 / −0.18 / −0.15 | ✓ depression | mostly |
| γ2 | aversive (−1) | −13.4 / −8.5 / −6.5 % | −0.31 / −0.28 / −0.27 | ✓ depression | ✓ |
| γ3 | appetitive (+1) | −8.7 / −7.5 / −1.2 % | +0.041 / +0.042 / +0.100 | ✓ potentiation | mostly |
| γ4 | appetitive (+1) | −27.8 / −25.1 / −26.4 % | **−0.15 / −0.12 / −0.09** | **✗ depression** | ✓ |
| γ5 | appetitive (+1) | −3.9 / −1.0 / −6.8 % | +0.104 / +0.131 / +0.066 | ✓ potentiation | ✓ |

**Honest verdict — the rule learns, but the *readable direction* changes at scale:**
- **CS+ specificity is robust** (|CS+| ≫ |CS−|, typically 3×–200×). A downstream reader can decode
  *that* CS+ was learned in essentially every compartment-seed (a few near-zero-net cases fail the
  strict ≥3× test — the noise below).
- **GAIN-space direction matches the encoded valence for 4/5** compartments (γ1,γ2 depress; γ3,γ5
  potentiate) — the weight trace is coherent. **γ4 is the exception:** its boutons are the
  strongest in the MB (PL07 median 8), so under a **single global** bouton normalisation at scale
  its synapses sit above the crossover and the Davidson strong-**depress** term overrides the
  appetitive hook **even in gain space**. A real scale effect of the one-global-rule choice.
- **READOUT direction does NOT track valence and is noisy / seed-dependent (can flip sign).**
  The MBON output `g·w0` is dominated by **strong, high-contact (high-w0) boutons**, whose
  plasticity **sign is set by the magnitude rule** (strong→depress), **anticorrelated** with w0 and
  largely **independent of the appetitive/aversive receptor sign**. This is exactly PL04's
  bidirectional-rule caveat ("small, noisy, sign-flipping net readout") — here made vivid across 5
  compartments (γ1pedc's net readout spans sign across seeds). **Honest negative, preserved.**

Scale control: full-circuit γ1pedc conditioned alone reproduces a **single-compartment-only** run
**bit-for-bit** (CS+ Δ identical), and leaves **every other compartment's weights EXACTLY
unchanged** (max |Δg| on other compartments = **0.0**). Scale does not alter within-compartment
learning.

## 2. RETENTION — holds at scale

The local rule has **no intrinsic decay**, so learned state is held **indefinitely** and is
**drift-free**: over 20 unreinforced CS+ re-presentations the max gain drift = **0.0** (all seeds,
all compartments) — PL04/PL06's honest negative (no spontaneous forgetting) is **unchanged at
scale**. A graded forgetting curve requires the **separate** passive-recovery model
`g(t)=g₀+(g_tr−g₀)e^(−t/τ)` (τ offline-frozen): γ1pedc retained 100→78→61→37→14→2 % over delays
0–240 — identical form to PL04. Both reported so the emergent-vs-added distinction stays explicit.

## 3. STABILITY — graceful soft-bound saturation REGRESSES for aversive compartments (new negative)

60 repeated CS+ episodes, soft-bounded unified rule. **The circuit stays physical (in [0,2]) on
every seed** (out-of-band fraction = 0) and there is **no runaway/blow-up**. **But** a **new
instability** appears that the single-compartment PL06 did not show:

| compartment | valence (rec) | frac at floor | frac at ceiling | saturation |
|---|---|---:|---:|---|
| γ1pedc | aversive (−1) | **0.50** | **0.28** | **HARD-PIN at clip** |
| γ2 | aversive (−1) | **0.78** | 0.09 | **HARD-PIN at clip** |
| γ3 | appetitive (+1) | 0.00 | 0.00 | graceful soft asymptote (g∈[0.06,1.90]) |
| γ4 | appetitive (+1) | 0.00 | 0.00 | graceful soft asymptote |
| γ5 | appetitive (+1) | 0.00 | 0.00 | graceful soft asymptote |

**Mechanism (honest).** PL06 found the weight-dependent **soft bound** self-limiting (no
hard-pinning) — but PL06 used the default receptor sign **+1**. Applying PL07's compartment-
appropriate valence, the **aversive** compartments carry **rec = −1**, which **inverts** the
soft-bound bracket `s⁺(g_max−g) − s⁻(g−g_min)`: the depression drive then multiplies `(g_max−g)`,
which does **not** vanish near `g_min`, so there is **no effective floor** and the gains hard-pin at
the clip. Appetitive compartments (rec=+1) keep PL06's graceful asymptote. **Consequence:** at
scale, for aversive compartments, staying physical relies on the **hard clip**, not the rule's
self-limiting soft bound — a **genuine regression from single-compartment PL06**, surfaced only by
combining PL07 valence with the PL06 stress test. (The soft bound is matched to the sign it was
designed around; the receptor hook can invert it.)

## 4. INTERFERENCE — graceful coexistence survives; cross-compartment interference is structurally ZERO

- **Within a compartment (PL06 at scale).** Train CS_A (20 ep) then CS_B (20 ep) at γ1pedc over
  the full KC population: **A-only synapses are EXACTLY preserved** (max change by B = **0.0**,
  all seeds); B writes only onto A∩B-shared KCs. Overlap-proportional, non-catastrophic — PL06's
  result holds at scale.
- **Cross-compartment (NEW at scale).** Train the **same** odor on γ1pedc (aversive) then on γ4
  (appetitive). The two compartments **share ~49% of their KC fan-in (2398 KCs)** — yet training
  γ4 leaves γ1pedc's **weights and readout EXACTLY unchanged** (max |Δg| = **0.0**). **Cross-
  compartment interference is structurally zero**: the plastic variable is a per-(KC,compartment)
  synapse and DA-gating confines each change to the dopamine-bathed **columns**, so the shared KC
  **population** — the obvious candidate for new interference — creates **no** weight crosstalk.
- **Simultaneous == sequential.** Conditioning all 5 compartments at once (mixed valence) is
  **bit-identical** to conditioning them one at a time (max diff = 0.0). Multi-compartment learning
  does not cross-talk.

**What IS coupled at scale** is what the compartments **READ**, not what they **STORE**: one odor
drives all compartments through the **same** sparse KC code (global APL k-WTA). Compartments share
the presynaptic code, not the plastic weights.

## 5. RECURRENCE probe — the DAN→KC feedback pathway (a real channel the feed-forward model omits)

The extracted MB has a real **DAN→KC** pathway (`W_DAN_KC`: 41 283 edges). The feed-forward
PN→KC→MBON model ignores it. If a compartment's DANs fire during conditioning and their DAN→KC
feedback enters the KC drive at an odor-comparable gain, the **shared KC code shifts materially**:
worst-case code Jaccard with/without feedback = **0.72** (γ4; 83 KCs flip), 0.72–0.95 across
compartments. **Honest flag:** this is a candidate **recurrent, cross-compartment** effect — firing
one compartment's teacher could reshape the odor code every other compartment reads. Its magnitude
is **model-dependent** (the true DAN→KC functional gain is unmeasured), so this is reported as a
**prediction to test**, not a result. Note the **plasticity loop itself remains feed-forward** (KC→
MBON gains do not feed back), and there is no MBON→MBON or MBON→DAN recurrence in these 4 matrices.

## No-backprop / locality — VERIFIED at scale (STRICT)

Over the full **4900×10** gain matrix: silencing one presynaptic KC leaves its **entire** synapse
row unchanged; CS+ with zero DA changes **nothing** (DA-gating); the plasticity state is pure numpy
(no autograd); `g` changes **only** via `rule.step`. All checks pass on all 3 seeds — the local
rule stays local at scale.

## What CHANGES at scale vs the single-compartment baselines (summary)

- **NEW negatives / failure modes:** (i) **soft-bound stability regresses for aversive
  compartments** (rec=−1 inverts the bound → hard-pinning; physical only via the clip); (ii) the
  **MBON-readout direction does not track valence and is noisy/sign-flipping** (strong-bouton
  dominated — PL04 caveat amplified); (iii) **γ4's gain-space direction even contradicts its
  appetitive valence** under a single global bouton normalisation.
- **Positives that SURVIVE at scale:** CS+ specificity, drift-free perfect retention, no
  runaway/blow-up, within-compartment A-only preservation, and — the headline scale result —
  **structurally zero cross-compartment interference** despite a 96%-shared KC population, with
  simultaneous == sequential multi-compartment learning and no-backprop/locality intact.
- **Genuinely coupled at scale:** the **shared KC code** (global APL) and the candidate **DAN→KC**
  recurrent channel — coupling in what compartments READ, not what they STORE.

## Decisive milestone — the SIMULATION side, and WHAT MEASURED DATA would validate it

This is the **simulation half** of the decisive milestone: a connectome-scale **prediction** of how
KC→MBON efficacy (and the MBON readout) reorganises across 5 compartments after multi-compartment
conditioning. It is **data-blocked** (`e3_biological = not_evaluable`): no public raw post-learning
multi-compartment MB recording exists (PL04–PL09 audits found the relevant studies plot-only /
on-request). The recording that would **close** it:

1. **Compartment-resolved MBON activity** (GCaMP / whole-cell) for MBON-γ1pedc/γ2 (aversive) and
   MBON-γ3/γ4/γ5 (appetitive), **before and after** an odor-conditioning paradigm **in the same
   animal** — to test the predicted per-compartment change and CS+ specificity, and crucially to
   test the honest prediction that the **MBON-output direction is strong-bouton-dominated and need
   not follow the valence sign** (falsifiable).
2. **KC→MBON efficacy change localised to CS+-active KCs** (Davidson-style bouton ACh-release /
   EPSC) — to test the predicted **A-only preservation** and the **structural cross-compartment
   isolation** (shared KCs, independent columns).
3. **A DAN→KC feedback test:** does activating a compartment's DANs measurably reshape the KC odor
   code (the recurrence probe)? This would tell us whether the feed-forward assumption is safe at
   scale.

These bridge to the fly-prediction program and are concrete **data requests**.

## §16 status report

1. **Biological experiment** — multi-compartment odor conditioning across γ1–γ5 (PPL1 aversive
   γ1,γ2; PAM appetitive γ3–γ5), rule forms from Davidson 2023 / Handler 2019 / Yamada 2024 (all
   summary/plot-only). 2. **Raw vs summary** — neither fit; structure real, dynamics modelled;
   e3 not_evaluable. 3. **Neurons/synapses** — full MB (5095 KC / 83 MBON / 298 DAN); 5 compartments
   = 10 MBON columns over 4900 union KCs; 49 000 plastic KC→MBON gains. 4. **Local rule** — PL09
   unified (magnitude/receptor + STDP-like timing), read-only subclass; one global rule, no
   per-compartment refit. 5. **↑/↓/unchanged** — CS+-active KCs onto the conditioned compartment's
   columns change (bidirectional); all other columns (other compartments) **exactly unchanged**
   despite shared KC rows. 6. **Unseen conditions** — overlap-graded generalisation to a held-out
   novel odor; cross-compartment isolation is a falsifiable structural prediction. 7. **Retains?** —
   yes, perfectly and drift-free at scale (graded forgetting only via the separate recovery model).
   8. **Necessary vs uncertain** — DA-gating + locality necessary (verified at scale); the soft
   bound is **not sufficient** for aversive compartments (hard-pinning — the hard clip is doing the
   work); the valence sign is **encoded**, not predicted. 9. **vs simpler** — single-compartment
   PL04/PL06 are the explicit baselines; what changes at scale is itemised above. 10. **Falsifier /
   data request** — the three recordings above; in particular, a real circuit whose MBON-output
   direction cleanly followed valence (not strong-bouton magnitude), or whose compartments showed
   catastrophic cross-compartment interference, would falsify this model.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL11/run_pl11.py        # ~7 s, 3 seeds, CPU
.venv/bin/python -m pytest tests/test_pl11.py -q
```
Runner: `experiments/EXP-PL11/run_pl11.py` · results: `experiments/EXP-PL11/results_pl11.json` ·
tests: `tests/test_pl11.py`. Reuses **READ-ONLY**: `projectv/circuits/mushroom_body.py`
(`extract_circuit`), `projectv/circuits/plastic_synapse.py` (PL02 candidate + baseline weights),
`experiments/EXP-PL09/unified_rule.py` (the unified rule). No PL0x file, `baseline.py`,
`mushroom_body.py`, `plastic_synapse.py` or `unified_rule.py` is edited.

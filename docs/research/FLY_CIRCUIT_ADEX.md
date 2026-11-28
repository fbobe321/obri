# EXP-FLY21 — Does the single-neuron AdEx adaptation advantage matter at the CIRCUIT level?

**Date:** 2026-11-13 · **PRD:** v2.0 · **Evidence:** `synthetic_validation`
(real connectome STRUCTURE + MODELLED dynamics — **NOT** fly-validated)

> **The question (standing director concern).** EXP-HUM02/HUM02b showed that an adaptive
> exponential neuron (**AdEx**) beats a plain leaky-integrate-and-fire neuron (**LIF**) at
> reproducing a *single* human cortical neuron's response **out of distribution** (held-out
> high drive). The director's concern: *"a single high-drive protocol does not establish AdEx
> is generally more faithful than LIF; its value needs to survive multiple independent
> conditions."* FLY21 asks a complementary, circuit-level version of that question: **if we
> swap the neurons of a real fly sub-circuit from LIF to AdEx — keeping the real wiring,
> weights and inputs identical — does the single-neuron adaptation mechanism change circuit
> dynamics in a measurable, biologically-directional way across MULTIPLE drive conditions, or
> does it wash out?**

## Honesty / scope (PRD §3, §16) — read this first
- **Real STRUCTURE.** The circuit is the mushroom-body (MB) **PN→KC→MBON** sub-circuit
  extracted from the FlyWire/Shiu 630 connectome via
  `projectv.circuits.mushroom_body.extract_circuit` (563 PN, 5095 KC, 83 MBON; real
  contact-count connectivity, excitatory feed-forward signs preserved).
- **MODELLED dynamics.** Point-neuron membranes are a model: the project's Brian2-faithful
  **voltage-based LIF** from `EXP-FLY04b/torch_lif.py` (`dv/dt=(V₀−v+g)/τ_m`, α/exp synapse,
  hard threshold, refractory). `torch_lif.py` was **not edited**; its math is re-implemented
  and extended in `experiments/EXP-FLY21/torch_adex.py`.
- **This is a MECHANISM-SUBSTITUTION study, not a biological validation.** There is **no fly
  recording of this circuit's adaptation** to validate against. `e3_biological = not_evaluable`.
  This experiment does **not** prove AdEx is more faithful *in the fly*. It measures whether
  the single-neuron adaptation mechanism **changes circuit behaviour, by how much, and in
  which direction**, across conditions. A null result (AdEx≈LIF) would be reported as such —
  it was not null.

## 1. The only thing that differs: a spike-frequency adaptation current
LIF and AdEx runs share **everything** — wiring, synaptic weights, inputs, integrator,
threshold, APL inhibition. The sole difference is an AdEx **adaptation current `w`** (mV,
hyperpolarising) added to the membrane equation:

```
dv/dt = (V₀ − v + g − w) / τ_m          # w present only in AdEx
dw/dt = (a_sub·(v − V₀) − w) / τ_w       # subthreshold adaptation
on spike:  v → V_rst ,  w += b_v         # spike-triggered adaptation
LIF  ≡  (a_sub = 0, b_v = 0)  ⇒  w ≡ 0  ⇒  identical to the torch_lif circuit.
```

We keep the hard-threshold spike generation identical for both models (we do **not** add
AdEx's exponential spike-initiation term): this **isolates the adaptation mechanism** — the
thing HUM02b identified as AdEx's advantage — rather than confounding it with a change in
spike generation.

### Adaptation params are carried over from the human-neuron fit — NOT re-fit here
The `(a, b, τ_w)` triple comes from the **EXP-N02 / EXP-D05b** AdEx cell-fits (reference cell
676839274), which give consistently across cells `a_nS=1.0`, `b_pA=40`, `τ_w=100 ms` with the
cell's passive `gL`. We deliberately did **not** free-fit new adaptation parameters to make
AdEx look good. Transfer to the circuit's voltage units (principled, scale-aware):

| fit quantity | value | transferred as | circuit value |
|---|---|---|---|
| τ_w | 100 ms | timescale → direct | **100 ms** |
| a (subthreshold) | a_nS/gL = 1.0/9.771 | conductance ratio (scale-free) → direct | **a_sub = 0.102** |
| b (spike-triggered) | b_pA/gL = 4.09 mV = 0.308·DR_cell | per-spike **fraction of dynamic range** | **b_v = 0.308·7 mV = 2.16 mV** |

(DR = spike-to-rest dynamic range; reference cell DR = 13.3 mV, circuit DR = V_th−V₀ = 7 mV.)

## 2. Protocol
One odor (225/563 PNs active — a broad odor is needed because the Shiu-630 MB has sparse
KC←PN sampling, mean KC in-degree ≈ 3.8 PNs; documented modelling choice). PN inputs are
Poisson spike sources; KC and MBON are the swapped LIF/AdEx neurons. A global **APL-like
feedback inhibition** on KCs provides biological sparse coding. The two synaptic/APL scales
were **calibrated once on LIF** (target ≈10% KC recruitment; achieved 9.3%) and then
**frozen and reused identically for AdEx**. dt = 0.25 ms (≪ every time constant); 2 seeds.

**8 drive conditions:** APL-on {sustained low 50 Hz, med 100 Hz, high 200 Hz, transient
50 ms pulse, repeated 5×50 ms}; plus an **APL-off robustness sweep** {sustained low/med/high}
that unmasks the neuron-intrinsic effect by removing network inhibition.

## 3. Result — AdEx does NOT wash out; the direction is biologically expected

### 3a. Intact circuit (APL feedback ON) — AdEx vs LIF, % change
| condition | KC total spikes | KC late-window rate | KC sparseness (late) | KC adaptation index (LIF→AdEx) | MBON output |
|---|---:|---:|---:|---|---:|
| sustained low (50 Hz)  | **−10.5%** | −12.2% | −12.2% | +0.018 → **+0.043** | 0→0 (silent) |
| sustained med (100 Hz) | **−10.6%** | −14.2% | −14.2% | −0.014 → **+0.032** | 4→2 (tiny) |
| sustained high (200 Hz)| **−9.4%**  | −11.1% | −11.1% | −0.009 → **+0.008** | **42→15 (−64%)**, MBON AI 0.05→**0.43** |
| transient (50 ms pulse)| −2.9% | −1.9% | −1.9% | +0.105 → +0.099 | 0→0 |
| repeated (5×50 ms)     | −4.6% | −4.8% | −4.8% | +0.007 → +0.019 | 3→3 |

### 3b. Robustness — APL feedback OFF (intrinsic adaptation unmasked)
| condition | KC total (LIF→AdEx) | MBON total (LIF→AdEx) | KC adaptation index (LIF→AdEx) |
|---|---:|---:|---|
| sustained low  | 2248 → 1535 (**−31.7%**) | 17 → 4 (−73.5%) | −0.018 → **+0.112** |
| sustained med  | 11516 → 7128 (**−38.1%**) | 400 → 121 (−69.7%) | −0.028 → **+0.133** |
| sustained high | 34370 → 21270 (**−38.1%**) | 1177 → 500 (−57.6%) | −0.022 → **+0.118** |

### What this says
1. **Measurable and consistent.** Across all sustained conditions, AdEx **reduces sustained
   KC firing** (−9 to −11% with APL, −32 to −38% without) and **reduces MBON output** (up to
   −64% with APL at high drive, −58 to −74% without APL). The effect does **not** wash out.
2. **Biologically directional.** Every effect is in the expected direction of spike-frequency
   adaptation: lower sustained rate, **sparser sustained KC code**, and MBON **accommodation**
   (KC adaptation index moves from facilitating/flat under LIF to clearly **adapting** under
   AdEx — e.g. med drive −0.014 → +0.032 with APL, −0.028 → +0.133 without).
3. **Amplified at the output stage.** The modest ~10% KC-rate change is **amplified through
   the KC→MBON convergence** into a large MBON accommodation (MBON adaptation index 0.05→0.43
   at high drive) — a genuinely *circuit-level* consequence of a single-neuron mechanism.
4. **Drive/duration-dependent (honest caveat).** The effect is **largest for sustained,
   high-activity** drive and **smallest for brief transients** (−2.9% KC for a 50 ms pulse):
   adaptation needs time to accumulate (τ_w = 100 ms), so a single short odor barely engages
   it. This is itself the expected signature of spike-frequency adaptation, and it means the
   adaptation advantage is **condition-dependent, not universal**.
5. **Network inhibition partially substitutes for intrinsic adaptation.** With APL feedback
   present, the circuit's own gain control does much of the work, shrinking the intrinsic
   AdEx effect from ~35% (APL-off) to ~10% (APL-on) at the KC level — but it is **not**
   erased, and the MBON-stage accommodation survives. Honest reading: in the intact circuit,
   feedback inhibition and intrinsic adaptation are partly redundant gain-control mechanisms.

## 4. Compute cost
At this circuit size (5095 KC + 83 MBON, dt = 0.25 ms, CPU), AdEx costs **+15%** wall time
over LIF (1.65 s vs 1.44 s per ~500 ms simulation) — one extra state variable `w` with an
exact-exponential update per step. Adaptation is **cheap** at the circuit scale; GPU not
needed.

## 5. Evidence level and the explicit caveat
- **Evidence class: `synthetic_validation`** — real connectome STRUCTURE, modelled dynamics.
- **`e3_biological = not_evaluable`** — there is no fly recording of this circuit's adaptation.
- **This does NOT prove AdEx is more faithful in the fly.** It establishes that the AdEx
  adaptation mechanism, parameterised from an *independent* human-neuron fit (not re-fit here),
  **changes the MB circuit's dynamics measurably and in the biologically-expected direction
  across 8 drive conditions** (reducing sustained KC firing, sparsening the sustained KC code,
  accommodating MBON output), with the effect amplified at the readout stage and scaling with
  drive duration/intensity. It is a **mechanism-substitution** result: directionally consistent
  and multi-condition (addressing the "single protocol" concern at the circuit level), but
  **not fly-validated**. The decisive test — a fly recording of KC/MBON adaptation to compare
  against — remains open.

## Reproduce
```
.venv/bin/python experiments/EXP-FLY21/run_fly21.py
# -> experiments/EXP-FLY21/results/fly21_lif_vs_adex.json
```
Files: `experiments/EXP-FLY21/torch_adex.py` (AdEx-augmented MB circuit; extends — does not
edit — `torch_lif.py`), `experiments/EXP-FLY21/run_fly21.py` (calibration + 8 conditions +
metrics).

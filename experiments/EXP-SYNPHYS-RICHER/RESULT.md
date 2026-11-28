# EXP-SYNPHYS-RICHER — RESULT (F1), 2026-11-26

**Question:** can richer *measurable* biology explain more of the reproducible between-synapse
variance in `log|psp_amplitude|` than cell type alone, held out by entire biological preparation?
**Answer: essentially no — richer biology adds little-to-nothing beyond cell type, and a
nonlinear model with matched features adds nothing.** ~86–88% of held-out synaptic-amplitude
variance remains connection-specific and unexplained by any measured biology. Extends the
reviewed EXP-SYNPHYS-WEIGHTS; same leave-experiments-out K=5, inner-CV ridge λ, group-bootstrap
CI, log|amp| target, E/I separate, one synapse/pair. `fit_eval_richer.py` → `results.json`.

## R² ladder (held-out by experiment; group-bootstrap CI over experiments)

| Model | Excitatory R² (CI95) | Inhibitory R² (CI95) |
|---|---|---|
| M0 null | −0.004 [−0.010, −0.001] | −0.003 [−0.009, −0.001] |
| M1 + cell identity (cre+class) | **0.111** [0.076, 0.142] | **0.121** [0.089, 0.153] |
| M2 + layer + distance + anatomy | **0.136** [0.097, 0.176] | 0.114 [0.057, 0.157] |
| M3 + intrinsic ephys | 0.122 [0.071, 0.172] | 0.097 [0.041, 0.142] |
| M4 + network/presence + protocol counts | 0.115 [0.070, 0.157] | **0.122** [0.063, 0.171] |
| M5 nonlinear (GBT, M4 features) | 0.121 [0.061, 0.178] | 0.113 [0.048, 0.168] |
| **best** | **0.136 (M2)** | **0.122 (M4†)** |
| **residual unexplained** | **≈86%** | **≈88%** |

Incremental steps (paired group-bootstrap CI; excludes 0 → the step adds real held-out signal):
- **Excitatory:** M1 over null **+0.111** [0.081, 0.147] (real). M2 over M1 **+0.025** [0.0001, 0.049]
  (**marginal** — lower bound essentially 0). M3 (intrinsic) **−0.014** [−0.045, +0.013] (no gain / slight
  overfit). M4 **−0.008** (no gain). **M5 nonlinear 0.121 < best linear M2 0.136 → no exploitable nonlinear structure.**
- **Inhibitory:** M1 over null **+0.124** [0.092, 0.156] (real). M2 **−0.008**, M3 **−0.016** (richer biology
  *hurts*). M4 over M3 **+0.025** [0.008, 0.043] (real) — but see † below. **M5 0.113 < M1 0.121 → nonlinear adds nothing.**

## Ranked predictor blocks (leave-one-out ablation from the full M4; ΔR² added, paired CI)
**Excitatory** — only **cell identity** carries robust held-out signal:
1. identity **+0.081** [0.046, 0.116] ✅ real
2. layer +0.012 [−0.008, 0.032] — not real
3. net (reciprocal/electrical presence) +0.012 [−0.004, 0.028] — not real
4. anatomy +0.009 [−0.005, 0.021] — not real
5. distance +0.004 [−0.006, 0.013] — not real
6. proto (test-spike counts) **−0.026** — not real / hurts
7. intrinsic ephys **−0.028** [−0.055, −0.004] — **hurts (overfits)**

**Inhibitory** — **cell identity** + a **flagged protocol count** only:
1. identity **+0.102** [0.069, 0.136] ✅ real
2. **proto (test-spike counts) +0.017 [0.002, 0.033] ✅ statistically real — but BORDERLINE (see leakage)**
3. distance +0.008 [−0.005, 0.021] — not real
4. net +0.008 [−0.002, 0.019] — not real
5. anatomy −0.002; layer −0.009; intrinsic −0.016 — not real / hurt

## Leakage self-audit (clean, with one flag)
- Target = `psp_amplitude`. **No target-derived predictor used:** no `psc_amplitude`, `rise/decay_tau`,
  `resting_state_fit`, `synapse_model`/quantal (`ml_*`), or STP/`dynamics` — verified by column grep.
- Leave-ENTIRE-experiments-out → cells/reciprocal/co-records never cross folds.
- **†/⚠ The one inhibitory "beats cell type" signal is carried by `proto` = `n_ex/n_in_test_spikes`,
  a protocol/QC quantity, NOT a biological mechanism.** Treating it as borderline and discounting it,
  **no measured-biology block beats cell type for inhibitory synapses** (inhibitory best biological
  model = M1 cell type, 0.121). Reported but not claimed as biology.
- `latency` (co-measured timing) kept out of the primary ladder; flagged side-check M4+latency raises
  excitatory 0.115→0.131 and inhibitory 0.122→0.125 — consistent with latency being partly response-
  coupled, which is exactly why it is excluded from the headline.

## Honest interpretation (mission-relevant; NOT a novelty claim)
- **Richer measurable biology does not meaningfully bridge the per-connection weight gap.** Beyond cell
  type, cortical layer + soma distance + anatomy add only a small, fragile excitatory increment
  (0.111→0.136, paired CI lower bound ≈0); intrinsic ephys and a matched nonlinear model add nothing
  and can overfit; inhibitory gains biologically nothing beyond cell type.
- **Caveat vs the ~7% baseline:** the excitatory cell-type-only baseline here is ~0.11, above the
  reviewed 0.071. Most of that rise is **methodological** (hardened ridge: prediction clipping + wider
  λ grid + combining cre∪cell_class), **not richer biology** — so the "richer features help" effect is
  even smaller than the raw ladder suggests. Honest framing: the richer framework modestly *recovers*
  cell-type signal that weak regularization had lost; it does **not** reveal substantial new biology.
- **Reconstruction-budget implication (OBRI payoff):** in a mammalian ground-truth system, even a broad
  panel of independently-measured biology (type, layer, distance, anatomy, intrinsic ephys) +
  nonlinear interactions leaves **~86–88% of per-connection synaptic strength unexplained** when held
  out by preparation. A faithful reconstruction must **measure per-connection strength** — it cannot be
  inferred from measured cell/neuron properties. This **strengthens, in a system with ground truth, the
  argument that OBRI's per-edge binding gap genuinely requires per-edge measurement (B1)**.
- Consistent with Campagnola 2022 *Science* (within-subclass strength heterogeneity) and Song 2005 /
  Barbour 2007 (lognormal within-type weights): this is a **held-out-by-preparation quantification +
  reconstruction-budget framing of a known qualitative result, not a discovery.**

## Honesty / caveats
- **Detectable connections only** → truncated at low amplitude → a **LOWER BOUND on the gap**.
- Mammalian cortex ≠ C. elegans — mechanism-testing, informs (does not prove) the worm strategy.
- No measurement-reliability ceiling on this DB (1 synapse/pair) → residual = biology + measurement,
  inseparable here; a true ceiling needs the per-pulse time-series (FULL DB).
- Robustness guards (clipping, wider λ) are only conservative; the ladder is stable post-guard (no
  negative pooled R² except the ~0 null). This target-swap/extension is **not separately
  independently reviewed** — supervisor owns the review gate + any ORKB promotion.

## Repro
`python3 fit_eval_richer.py --check` (shapes) · `python3 fit_eval_richer.py` (full, ~40s CPU,
numpy-only) → `results.json`. Data `${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite` (read-only,
NOT committed).

---
## SUPERVISOR FINALIZATION — independent script review applied (2026-11-26)
**Review verdict: CLEAR-WITH-NOTES → promoted.** Leakage PASS (no target-derived predictor; `proto`/`latency` correctly excluded; the lone inhibitory "win" is the non-biological `proto`, discounted). Regularization guards (wider-λ + train-range clipping) **cannot manufacture the negative** — clipping biases TOWARD "richer helps" (richer models extrapolate more), applied identically to M1–M5. GBT is a fair, functioning comparator (~0.12, no exploitable nonlinear structure). The marginal excitatory layer/distance **+0.025 is FRAGILE (CI lower ~0, single-seed) → not promoted as a finding.** Qualification (review note): the ~86–88% residual is **connection-specific biology + measurement noise, inseparable here** (1 synapse/pair), detectable-connections-only (a lower bound). Promoted: `CLM-SYNPHYS-RICHER-NOGAIN`.

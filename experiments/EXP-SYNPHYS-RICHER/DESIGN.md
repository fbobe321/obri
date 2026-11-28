# EXP-SYNPHYS-RICHER — design (F1; extends the reviewed EXP-SYNPHYS-WEIGHTS)

**Question (owner-GO):** Can richer *measurable* biology explain more of the reproducible
between-synapse variance in `log|psp_amplitude|` than **cell type alone**, held out by entire
biological preparation? This sharpens OBRI's per-edge binding-gap question in a mammalian
ground-truth system: how much of per-connection synaptic strength is bridgeable from measured
biology vs. genuinely connection-specific (must be measured per edge). **Mechanism-testing in
mammalian cortex — informs, does not prove, the C. elegans strategy.** A null (richer biology
adds little beyond cell type) is a scientifically valuable, mission-relevant result.

**Status:** extends the independently-reviewed EXP-SYNPHYS-WEIGHTS. Reuses its framework
(`fit_eval.py`: `onehot`, `_prep`, `_ridge`, `r2`, `boot_ci`, fold construction) via import —
the reviewed file is **not modified**. Data: Allen SynPhys r2.0 **medium** DB (read-only sqlite3).

## Target & sample
- Target `log(|psp_amplitude|)` (current-clamp), **E and I fit separately** (sign is set by type).
- `AMP_FLOOR=1e-6` drops zeros/denormals. n = 958 excitatory, 1100 inhibitory synapses
  (607 / 645 experiments) — identical synapse set to the reviewed run (small/medium share the
  `synapse` table), so the comparison to the ~7% baseline is apples-to-apples.
- **Selection bias (uncorrectable):** only detectable+fit synapses enter → truncated at low
  amplitude → every R² here is a **LOWER BOUND on the gap**, not the full weight distribution.
- **One synapse per pair** (verified in the reviewed work) → no identifiable pair random effect;
  the residual is pair-biology + measurement noise, inseparable on this DB.

## Model ladder (nested)
- **M0** global marginal (null).
- **M1** + pre & post **cell identity** (`cre_type` + `cell_class`; rare categories spanning
  <5 experiments collapsed to `"other"`, as in the reviewed robustness rule).
- **M2** + cortical **layer** (`target_layer`) + **soma distance** (`distance`, log-distance,
  lateral/vertical) + **anatomy** (`depth`, `fractional_depth` pre & post).
- **M3** + pre & post **intrinsic ephys** (`rheobase, input_resistance, tau, ap_width, sag,
  fi_slope`) — imputed per-fold TRAIN median + missingness flag.
- **M4** + further pre-measurement predictors, split for attribution:
  - `net` = **reciprocal-connection presence** (reverse-direction pair has a synapse) +
    **electrical-coupling presence** (`has_electrical`) — booleans, not strengths; biological.
  - `proto` = **stimulation counts** (`n_ex_test_spikes`, `n_in_test_spikes`) — **BORDERLINE**:
    an experimental-protocol/QC quantity, flagged and discounted (see leakage rules).
- **M5** a flexible **NONLINEAR** model — from-scratch numpy **gradient-boosted regression trees**
  (depth 3, lr 0.08, inner experiment-grouped early stopping) on the **M4 feature set**, same
  leave-experiments-out folds, same features (matched data access).

## Evaluation (identical disciplines to the reviewed script)
- **Leave-ENTIRE-experiments-out K=5 is the SOLE primary CV** (cells never cross experiments →
  closes cell/reciprocal/co-record leakage). Same `SEED`/`K` as the reviewed run → identical fold
  construction; all models/blocks share the same folds (predictions align per row).
- **Inner experiment-grouped CV ridge λ** (the prior script hit held-out R²=−0.32 from weak ridge).
- **Group-bootstrap 95% CI over experiments** for each R²; **paired** group-bootstrap CI on each
  nested increment and on each block's leave-one-out contribution (CI excludes 0 → real signal).
- **Remaining unexplained variance** = 1 − best held-out R² (floored at 0).

## Robustness deviations from the reviewed script (documented; only make R² more conservative)
The reviewed λ grid left some continuous-block folds under-regularized → single held-out folds
blew up (e.g. inhibitory M2 pooled R² = −0.24; anatomy-alone = −0.53). Two standard guards, added
locally (reviewed file untouched):
1. **Wider λ grid upward** (`[1 … 1e5]`) so inner-CV can pick stronger shrinkage when a fold needs it.
2. **Clip held-out predictions to the TRAIN target range** — ridge must not extrapolate `log|amp|`
   beyond anything seen in training. GBT predictions clipped likewise.
Both only shrink held-out R²; they cannot inflate it. After the guards the ladder is stable
(no negative pooled R² except the ~0 null).

## CRITICAL leakage rules (self-audited)
Predictors must be observable **before** measuring the target synapse's strength. **NOT used as
predictors:** `psp_amplitude` (target), `psc_amplitude`, `psp/psc_rise_time`, `psp/psc_decay_tau`,
`resting_state_fit`, any `synapse_model`/quantal (`ml_*`) fit, any `dynamics`/STP property —
i.e. nothing derived from the target response. **Allowed** (measured independently of this
synapse's amplitude): cell type, layer, distance, anatomy, the two cells' intrinsic ephys, and
reciprocal/electrical **presence** (booleans about a *different* connection in the same, held-out-
together experiment). **Flagged borderline:**
- `proto` (test-spike counts): a protocol/QC quantity → reported, but **discounted**; if it is the
  only thing beating cell type, the biological conclusion is read as a negative.
- `latency`: co-measured from the same evoked response (timing, not amplitude) → **not in the
  primary ladder**; reported only as a labeled M4+latency side-check.

## Honesty / prior art
The qualitative result (cell type explains little of within-subclass strength heterogeneity) is
**already published** (Campagnola 2022 *Science*; Song 2005 / Barbour 2007 lognormal weights).
The reportable contribution is the **held-out-by-preparation variance partition + reconstruction-
budget framing**, not a discovery. No novelty claim beyond that.

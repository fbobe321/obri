# EXP-SYNPHYS-M6 — DESIGN (electrical / gap-junction coupling, WP-E)

## Question
Is measured electrical-coupling **STRENGTH** predictable from cell type + measured biology,
held out by entire biological preparation? And how much coupling variability is **within** vs
**between** cell-type pairs? Parallels M4 (synaptic weight, ~7% held-out R²) and M5 (STP, ~0%).

## Data & measurement semantics (confirmed, not re-derived)
- Allen SynPhys **MEDIUM** DB `${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite`,
  table `gap_junction` (22,704 rows). REAL measured coupling **strength**:
  `coupling_coeff_pulse`, `coupling_coeff_noise`, `junctional_conductance`, plus
  `corr_coeff_*` / `p_val_*`. Strength, NOT a boolean.
- `pair.has_electrical=1` marks significant electrical connections. 387 flagged; **312** join
  to a `gap_junction` row **and** both cells. Of those, **292** have `coupling_coeff_pulse > 0`
  (20 are small negatives = measurement noise in genuinely weak connections), across **151**
  distinct experiments. Both-ends `cre_type` labeled: 312/312; `cell_class`: 294.
- Electrical coupling is an **interneuron** phenomenon here: cre is essentially
  `{pvalb, sst, vip, unknown}` (+3 `sim1`, collapsed); `cell_class` ~95% `in`/`mixed`.

## Target & transform (justified)
- **PRIMARY** = `log(coupling_coeff_pulse)` on the positive subset (n=292). Coupling coefficient
  is a ~log-normal strength (log(pos): mean −3.27, sd 0.87, approx normal); log matches M4's
  `log(|psp_amplitude|)`. Logit is inappropriate (values are small, near 0, with noise negatives,
  not a clean (0,1) proportion).
- **ROBUSTNESS** = `coupling_coeff_pulse` linear on all 312 (keeps the 20 noise negatives).
- **SECONDARY** = `log(junctional_conductance)` (absolute conductance, Siemens) on its positive
  subset (n=285).

## Predictors (nested), leakage-guarded
Every predictor is observable **before** measuring the gap junction:
- **M0** null · **M1** cell type (`cre_type` + `cell_class`, both ends, rare-cre collapse <5 exps
  → "other") · **M2** + distance (raw+log) + `target_layer` (both ends) · **M3** + intrinsic ephys
  (rheobase, Rin, tau, ap_width, sag, fi_slope, ap_threshold, adaptation; both ends + missingness).
- **No `gap_junction`-derived quantity is ever a predictor.** Chemical-synapse strength is NOT
  used to predict electrical coupling (distinct channels). `has_synapse` overlap reported as a
  side fact only.

## Protocol (reuses reviewed EXP-SYNPHYS-WEIGHTS framework)
- **Leave-experiments-out K=5** = SOLE primary CV (hold out whole preparations).
- **Inner experiment-grouped CV** selects ridge λ per fold (guards under-regularization; this was
  the bug that produced spurious negative R² in WEIGHTS before the fix).
- **Group-bootstrap 95% CI** over experiments (1000 reps).
- Impute/standardize on TRAIN only. Numpy-only ridge; E/I not split (population is ~all inhibitory).

## Self-audit plan
- Leakage: enumerate predictors; confirm none are gap-junction-derived; confirm chemical strength
  absent. · Stability: refold under 5 seeds; report held-out-R² spread per model. ·
  Under-regularization: inner-CV λ; expect M3 (high-dim intrinsic) to overfit at small N and be
  honestly reported. · **Power**: N≈292 / 151 experiments is LOWER-POWERED than M4/M5; wide CIs
  expected; a null (CI includes 0) is the expected, still-informative outcome.

## Variance partition (Task 4)
In-sample η² of (log) coupling explained by the unordered cell-type pair (cell_class-pair and
cre-pair, groups ≥5) — descriptive within-vs-between, NOT held-out.

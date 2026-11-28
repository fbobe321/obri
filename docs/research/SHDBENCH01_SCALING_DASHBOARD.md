# SHDBENCH01 — Passive SNN Scaling Dashboard

> **Secondary observation only** (OBRI Harness Amendment, 2026-11-20). Biological reconstruction remains the primary mission. This dashboard is auto-generated from `benchmark/scaling_log.jsonl`; it records trends/uncertainties/ceilings and launches NO training. No scaling law is inferred from thin or saturated data.

- records: **108** · trend threshold: **>= 4 matched sizes** · saturation guard: acc >= 0.95
- **Escalation trigger** (to justify a dedicated scaling study, as a NEW owner decision): a mechanism must first show a CI-separated practical benefit AND that benefit must strengthen with size. Do NOT launch large-scale training without separate authorization.
- **Compute-scaling caveat (preserve):** equal-training-budget comparisons are valid for *controlled* size experiments but are NOT sufficient to establish *compute* scaling — that needs multiple compute budgets at each model size. Future consideration; this dashboard does not attempt compute-scaling claims.

## Size-controlled groups (size is the ONLY varying covariate within a group)

### SHD · feedforward · mech=B0(none) · budget(epochs_cap=60, train_ex=7340)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 92160 | 92160 | 3 | 0.3751 | 0.3454/0.3909 | 0.5061 | 24.7 | 0.106 |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B1_probabilistic_release+B4_homeostasis · budget(epochs_cap=2, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 2 | 0.3030 | 0.2959/0.3101 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B1_probabilistic_release · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 5 | 0.5281 | 0.5093/0.5605 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B1_probabilistic_release · budget(epochs_cap=2, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 2 | 0.2900 | 0.2845/0.2955 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B2_short_term_plasticity · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 5 | 0.4698 | 0.4532/0.5049 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B3CAP_shuffled_hebbian · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 10 | 0.6068 | 0.5292/0.6436 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B3_long_term_plasticity · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 10 | 0.5635 | 0.5172/0.6188 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B4_homeostasis · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 10 | 0.6304 | 0.5543/0.7001 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B4_homeostasis · budget(epochs_cap=2, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 2 | 0.2968 | 0.2805/0.3132 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B4_homeostasis · budget(epochs_cap=50, train_ex=6920)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 8 | 0.5947 | 0.5473/0.6842 | 0.5269 | 19.8 | 0.187 |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B0(none) · budget(epochs_cap=15, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 35 | 0.5594 | 0.5062/0.6109 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B0(none) · budget(epochs_cap=2, train_ex=8156)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 2 | 0.3045 | 0.2959/0.3132 | — | — | — |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B0(none) · budget(epochs_cap=50, train_ex=6920)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 8 | 0.5523 | 0.5093/0.6210 | 0.5166 | 27.4 | 0.229 |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

### SHD · recurrent · mech=B0(none) · budget(epochs_cap=60, train_ex=7340)

| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | val_acc | epochs→best | spike_rate |
|---|---|---|---|---|---|---|---|---|
| 128 | 108544 | 108544 | 6 | 0.5696 | 0.4678/0.6343 | 0.7349 | 27.3 | 0.231 |

> **WATCH ONLY** — 1 distinct matched size(s) < 4 required. Direction (if any) shown above is NOT a trend; accumulating more comparable sizes before any scaling statement.

## Increasing-advantage watch (mechanism vs capacity-matched control)

### SHD · recurrent · B1_probabilistic_release+B4_homeostasis vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | -0.0015 | no |

> advantage does not grow monotonically — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).

### SHD · recurrent · B1_probabilistic_release vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | -0.0313 | no |
| 128 | — | — | -0.0146 | yes |

> **FLAG: advantage grows with size** — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).

### SHD · recurrent · B2_short_term_plasticity vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | -0.0896 | yes |

> advantage does not grow monotonically — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).

### SHD · recurrent · B3CAP_shuffled_hebbian vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | +0.0475 | no |

> advantage does not grow monotonically — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).

### SHD · recurrent · B3_long_term_plasticity vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | +0.0041 | no |

> advantage does not grow monotonically — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).

### SHD · recurrent · B4_homeostasis vs capacity-matched B0
| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |
|---|---|---|---|---|
| 128 | — | — | -0.0077 | no |
| 128 | — | — | +0.0423 | no |
| 128 | — | — | +0.0710 | no |

> **FLAG: advantage grows with size** — a dedicated scaling study is justified only if the advantage is CI-separated AND strengthens with size (then: new owner decision).


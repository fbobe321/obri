# EXP-SYNPHYS01 — Measured functional synaptic physiology vs. anatomical + molecular proxies

**Owner-authorized bounded experiment (OBRI, Flagship C / hypothesis H1).** Date: 2026-11-19. Seed=0.
Code: `experiments/EXP-SYNPHYS01/exp_synphys01.py` · Result: `experiments/EXP-SYNPHYS01/result_synphys01.json`
Tests: `tests/test_synphys01.py` (12 passed) · Manifest: `data-manifests/allen_synphys.yaml`.

> **Independent review (`f57ccb1`): MIXED RESULT STANDS — 0 BLOCKER / 0 MAJOR / 4 MINOR, all integrated.** The
> reviewer reproduced every headline number to full precision from the DB (B1 R²=0.0750; M1 Spearman 0.5716 vs
> B2 0.3240, M1−B2 +0.247 CI[0.216,0.282]; structure AUC 0.7089) and confirmed the split is genuinely
> experiment-grouped and leakage-free. Crux confirmed: the measured STP/latency features lift **rank** but not
> **magnitude** (`paired_pulse_ratio` ρ+0.45/Pearson+0.05; `stp_induction` ρ−0.53) — the fingerprint of real
> biology (release probability), **not** circular re-derivation; the redundant re-measure `psc_amplitude`
> (ρ+0.73) was correctly excluded. Integrated refinements: (1) the ~92% residual is an **upper bound** that also
> contains measurement + trial-to-trial noise → recoverable connection-specific signal is strictly <92% (the
> CI-separated Spearman gain is the evidence that *some* of it is real signal); (2) the "cross-experiment
> batch-effect" half of the negative-R² explanation is plausible but **not demonstrated** (within-experiment
> demeaning did not recover positive R²) — the magnitude-null conclusion survives regardless; (3) the
> Structure/Function dissociation is **qualitative** (AUC vs R², not like-for-like).

## Question (owner framing)
Can **measured functional synaptic physiology** explain synaptic **FUNCTION** better than **anatomical +
molecular (cell-type) proxies alone**? This separates three things:
- **STRUCTURE** — who connects (anatomy / cell-type connection probability);
- **FUNCTION** — how strongly a connection actually influences activity (measured PSP amplitude);
- **persistent individual state across time** — **NOT addressable with this data** (stated below).

## Data and reproduced suitability counts
Allen Institute Synaptic Physiology summary DB `synphys_r2.1_small.sqlite` (CC-BY; Campagnola 2022 *Science*
`10.1126/science.abj5861`, Seeman 2018 *eLife* `10.7554/eLife.37349`). Mouse + human cortical **slice**,
multipatch paired recordings. The DB is **gitignored and never committed**.

Reproduced on the actual data (matches director verification):

| count | value |
|---|---|
| `pair` rows | 123,506 |
| `synapse` rows | 3,297 (1,482 ex / 1,815 in) |
| `synapse.psp_amplitude` non-null | 2,099 |
| `cre_type` subclasses | 23 |
| **Clean analysis set** (psp + both `cre_type` + distance) | **2,081** |
| experiments spanning the clean set | 1,047 |
| experiments spanning all 3,297 synapses | 1,410 |
| Structure set (both `cre_type` + distance) | 93,378 pairs, 3,273 connected (3.5%) |

Modeling note: `psp_amplitude` is signed by type (ex > 0, in < 0), so the target is `log10(|psp_amplitude|)`.
3 exact-zero-amplitude rows are undefined in log and dropped → **2,078 modeled** rows.

## Design (predeclared before running)
- **Target (FUNCTION):** `log10(|psp_amplitude|)` — the **AGGREGATE paired-connection strength** (possibly
  multi-contact). **This is NOT an individual synapse's weight.** A measured *connection property*, not a weight.
- **Leakage-free splits:** 5-fold CV **grouped by `experiment_id`** (every pair/synapse from one slice/experiment
  stays in one fold). All vocabularies, scalers, and cell-type-pair means are computed on **TRAIN folds only**.
  No pair appears in both train and test; no test experiment informs feature construction. Verified in-code
  (assertion) and in tests.
- **Models at equal footing (held-out `log|psp|`):**
  - **B0** grand mean (train).
  - **B1 cell-type-pair mean** (`pre_cre_type × post_cre_type`, train-computed) — the standard published-style
    proxy (Campagnola 2022 reports connectivity + strength *by subclass*).
  - **B2** ridge on **anatomy + type proxies only**: pre/post `cre_type` one-hot, `synapse_type`, distance,
    lateral, vertical, pre/post `target_layer`, pre/post depth.
  - **M1** = B2 **+ measured physiology**: `paired_pulse_ratio_50hz`, `stp_induction_50hz`, `latency`
    (genuinely-distinct measured-physiology axes, not re-measures of amplitude).
  - **M1_psc_ref** = B2 + `log10|psc_amplitude|` — **upper-reference only** (psc ≈ redundant measure of psp;
    reported separately as a leakage guard, not as the headline test).
  - Ridge α selected per fold by inner 3-fold grouped CV on train (no test peek).
- **Primary metric:** held-out **R²** and **Spearman** on pooled out-of-fold predictions, with **experiment-level
  bootstrap 95% CIs** (2,000 resamples of experiments). Residual variance beyond proxies reported.
- **Companion STRUCTURE metric:** connection-probability model `has_synapse ~ cell-type-pair + distance` over all
  93,378 cre+distance pairs; experiment-grouped held-out **AUC** with bootstrap CI.
- **Predeclared falsification / stopping:** (a) "proxies largely suffice for function" if B1/B2 explain most
  variance and M1 adds nothing CI-separated; (b) "measured function carries substantial info beyond proxies" if a
  **large residual remains AND/OR M1 beats B2 CI-separated." Either is informative. Stop if a trivial baseline
  explains everything. **Neither degenerate stop condition triggered.**

## Results — FUNCTION (held-out `log10|psp_amplitude|`, experiment-grouped 5-fold)

| model | held-out R² (95% CI) | held-out Spearman ρ (95% CI) |
|---|---|---|
| B0 grand mean | −0.001 (−0.004, −0.000) | −0.055 |
| **B1 cell-type-pair mean** (proxy) | **0.075 (0.030, 0.111)** | 0.305 (0.263, 0.349) |
| B2 ridge on anatomy+type proxies | −0.087 (−0.497, 0.089) | 0.324 (0.285, 0.364) |
| **M1 proxies + measured STP/latency** | −0.017 (−0.385, 0.183) | **0.572 (0.539, 0.603)** |
| M1_psc_ref (psc upper-reference) | −0.048 (−0.434, 0.133) | 0.471 (0.436, 0.507) |

**Measured-vs-proxy comparison (paired experiment bootstrap):**
- **R² (magnitude):** M1 − B2 = +0.067, CI [−0.295, 0.426] → **NOT CI-separated**. M1 − B1 = −0.092 (not
  separated). M1_psc_ref − B2 = +0.041, CI [0.019, 0.071] (CI-separated, but psc is a redundant re-measure of
  psp — an upper reference, not evidence of distinct functional info).
- **Spearman (rank):** **M1 − B2 = +0.247, CI [0.216, 0.282] → CI-separated.** M1 − B1 = +0.266, CI
  [0.225, 0.305] → CI-separated.

**Residual beyond proxies:** the strongest proxy (B1 cell-type-pair mean) leaves **~92.5%** of held-out
`log|psp|` variance unexplained.

### How to read the magnitude vs. rank split
The ridge proxy/physiology models have **negative held-out R²** despite **positive Spearman**: they rank
connection strength but mis-calibrate its *magnitude* across experiments (slice/condition batch effects shift the
absolute `log|psp|` scale, and the grouped CV correctly penalizes that). The additive-in-type B2 also cannot
represent the full `pre×post` interaction that the B1 cell-type-pair *mean* captures, which is why the simple B1
mean is the best **magnitude** model while remaining weak in absolute terms (R²≈0.075).

## Results — STRUCTURE (companion)
Connection probability `has_synapse ~ cell-type-pair + distance`, experiment-grouped held-out:
- **AUC = 0.709 (95% CI 0.694, 0.723).** Cell-type-pair alone AUC = 0.708; distance alone AUC = 0.651.

So **proxies capture STRUCTURE (who connects) moderately well** (AUC ≈ 0.71, driven mostly by cell-type-pair
identity), the natural companion to the FUNCTION result.

## Structure vs. Function separation (the headline)
- **STRUCTURE:** cell-type-pair + distance predict *whether* two neurons connect at AUC ≈ 0.71 — proxies carry
  substantial structural information.
- **FUNCTION:** cell-type/anatomy proxies explain only **~7.5%** of held-out connection-**strength** variance;
  **~92.5% residual remains.** Measured STP + latency improve the **rank** ordering of strength substantially and
  CI-separately (Spearman +0.25 over B2), but do **not** produce a CI-separated **R² (magnitude)** gain on this
  cortical-slice target.

The two analyses dissociate cleanly: **proxies know who connects far better than they know how strong the
connection is.** Some of the strength gap is recoverable from *other measured functional properties* of the same
connection (STP, latency improve rank), but not from anatomy + cell type alone — consistent with OBRI's standing
finding that structure/type under-determines function.

## Honest verdict
A **rigorous, informative result with a mixed sign** (both valid under the predeclared criteria):
1. **Falsification prong (b) is met in part:** a **large residual remains** — cell-type/anatomy proxies explain
   only ~7.5% of held-out connection-strength variance (so proxies do **not** "largely suffice" for FUNCTION).
2. **Measured physiology helps rank, not magnitude:** measured STP + latency beat proxies on **Spearman**
   (CI-separated, +0.25) but **not on R²** (not CI-separated). So on this target the added measured information is
   real but **ordinal and modest**, not a clean magnitude win.
3. **STRUCTURE is well captured by proxies** (AUC ≈ 0.71) — the clean counterpoint to the weak FUNCTION fit.

This is a **cortical-slice mechanism result**, consistent with — but not proof of — the hypothesis that measured
functional physiology carries connection information beyond anatomy + cell type. It neither confirms nor refutes
H1 at magnitude resolution; it localizes the signal to **rank, from distinct measured functional axes (STP,
latency)**, with a large unexplained residual.

## What is NOT addressable here (explicit limits)
- **Persistent individual state across time.** This is a slice snapshot under standardized conditions; it cannot
  speak to whether an individual's synaptic state persists or is recoverable across time. Out of scope.
- **Whole-individual reconstruction / memory / identity.** A mechanism result only.
- **Single-synapse weight.** `psp_amplitude` is the **aggregate paired-connection strength** (possibly
  multi-contact), explicitly **not** an individual synapse's weight.
- **Scale/species.** Mouse + human cortical slice, connected-pair-sampled — not a whole small nervous system and
  not paired with behaviour.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNPHYS01/exp_synphys01.py
.venv/bin/python -m pytest tests/test_synphys01.py -q      # 12 passed
```
The sqlite DB is gitignored (`.research_data/`) and must never be committed.

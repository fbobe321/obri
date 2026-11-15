# MN9 Firing-Rate Discrepancy Investigation

**Date:** 2026-11-05
**Investigator:** isolated sub-investigation (did NOT touch the project `.venv`, main experiment code, or git index)
**Subject:** Reproducible ~11% gap in motor neuron MN9 (FlyWire id `720575940660219265`) firing rate between our
reproduction of the Shiu et al. *Drosophila* "sugarR" experiment and the upstream reference output.

---

## 1. Background and the discrepancy

We reproduced the sugarR experiment (activate 21 sugar-sensing neurons as 150 Hz Poisson input over the FlyWire
v630 connectome; LIF network via Brian2) from the upstream repo
`external/Drosophila_brain_model` (pinned commit `91bdd1e`). The repo ships a 30-trial reference at
`results/example/sugarR.parquet`.

| quantity | our 30-trial run (recorded) | shipped reference (30-trial) |
|---|---|---|
| MN9 mean rate | **83.0 Hz** | **93.267 Hz** |
| neurons spiking | 436 | 448 |
| Pearson (log rate) | 0.9811 | — |
| Spearman (rate rank) | 0.9895 | — |

The rate **pattern** matches extremely well (Pearson 0.981 / Spearman 0.990), but MN9 is ~11% low and the gap did
not shrink from 6→30 trials, i.e. it is systematic, not Monte-Carlo noise.

**Reference MN9 per-trial distribution** (from the shipped parquet, 30 trials): mean 93.27, std 3.20, min 86, max 99.
Tightly systematic.

**Hypothesis under test:** the gap is caused by dependency versions. The paper pinned (from
`environment_full.yml`, the *locked* env — note the loose `environment.yml` says numpy 1.24, but the lock is 1.22.3):
Python 3.10.11, **Brian2 2.5.1**, **numpy 1.22.3**, pandas 1.4.3, pyarrow 11.0.0, Cython 0.29.33, gsl 2.7.
Our main run used Python 3.12.3, Brian2 2.10.1, numpy 2.5.4.

---

## 2. Method

**Isolation:** all work done in throwaway virtualenvs under `/tmp`; the main venv and repo code were never modified.
The upstream `model.py` / `utils.py` were imported unmodified via `sys.path`; inputs were the repo's
v630 files (`2023_03_23_completeness_630_final.csv`, `2023_03_23_connectivity_630_final.parquet`), `exp_name='sugarR'`,
the 21 sugar ids from `example.ipynb`, default params. Driver: `/tmp/mn9_driver.py`; comparison: `/tmp/mn9_compare.py`.

**Compute bound:** `n_run=10` per environment (reference is 30; noted in results). Runs were serial (`n_proc=1`) so the
Brian2 codegen target is deterministic in-process (loky workers re-import Brian2 with default prefs, so parallel runs
cannot pin the target).

**Key modelling fact:** the NeuronGroup uses `method='linear'` — exact (matrix-exponential) integration computed at
code-generation time. The integration math is therefore version- and target-independent; the only genuinely
stochastic element is the `PoissonInput` RNG, which is unseeded, so individual trials differ but the 30-trial (or
10-trial) **mean** converges. A *systematic* 11% offset cannot arise from RNG-stream choice alone — it would require a
difference in model semantics, parameters, or inputs.

### 2.1 Could the exact paper env be built? No.

The system has only Python 3.12.3 (no conda/pyenv/mamba). On Python 3.12:
- `numpy==1.24.*` / `1.22.3` — **no cp312 wheels**; source build fails (`ModuleNotFoundError: pkg_resources`, needs
  legacy setuptools; numpy<2 does not build cleanly on 3.12).
- `brian2==2.5.1` / `2.5.4` — **no cp312 wheels**; source build fails the same way. Earliest Brian2 with a cp312
  wheel is **2.6.0**.

So **Brian2 2.5.1 / numpy 1.22–1.24 on Python 3.10 could NOT be reproduced here.** Instead we built the closest
feasible env and isolated the numpy major-version and codegen-target variables independently.

### 2.2 Environments actually built (exact versions)

All Python 3.12.3. gcc/g++ 13.3.0 present; compiled (Cython) codegen verified working in every env below.

| env | Brian2 | numpy | pandas | pyarrow | scipy | Cython | codegen | notes |
|---|---|---|---|---|---|---|---|---|
| **A** | 2.6.0 | 1.26.4 | 2.2.3 | 16.1.0 | 1.17.1 | 0.29.37 | cython **and** numpy | paper-*closest* feasible (earliest cp312 Brian2 + numpy 1.x + compiled) |
| **C1** | 2.9.0 | 1.26.4 | 2.2.3 | 16.1.0 | 1.17.1 | 3.3.1 | cython | numpy-isolation: numpy 1.x |
| **C2** | 2.9.0 | 2.1.3 | 2.2.3 | 26.0.1 | 1.18.1 | 3.3.1 | cython | numpy-isolation: numpy 2.x (Brian2 held at 2.9.0) |
| **D** | 2.10.1 | 2.5.4 | 3.1.1 | 26.0.1 | 1.18.1 | 3.1.3 | cython | modern / matches main venv |
| main (not re-run) | 2.10.1 | 2.5.4 | 3.1.0 | 26.0.1 | 1.18.1 | 3.1.3 | cython | recorded 30-trial result = 83.0 Hz |

Build notes / dead-ends (documented for provenance):
- Brian2 **2.6.0 requires Cython < 3** (`from Cython.Utils import get_cython_cache_dir` was removed in Cython 3);
  pinning Cython 0.29.37 fixed compiled codegen in env A.
- `pyarrow` 26 requires numpy ≥ 2, so numpy-1.x envs use pyarrow 16.1.0.
- Brian2 **2.6.0 + numpy 2.x fails** (AST / `Call` syntax error — predates numpy-2 support); Brian2 **2.9.0 + numpy ≥ 2.3
  fails** (`ndarray.ptp` removed), hence numpy 2.1.3 for the 2.9.0 numpy-2 cell. Brian2 2.10.1 requires numpy ≥ 2.0 (so
  it cannot be paired with numpy 1.x). This is why the clean numpy A/B is done at Brian2 2.9.0 (the only version that
  straddles the numpy-1/numpy-2 divide here).

---

## 3. Results

MN9 mean rate (n_run=10 unless noted) and pattern correlation vs the shipped 30-trial reference. Pearson/Spearman here
are computed on 10-trial data with a consistent own methodology (Pearson of log10 rate over neurons spiking in both;
Spearman of rate over the union), so they run a bit below the recorded 30-trial 0.981 — expected from fewer trials.

| env | Brian2 | numpy | target | **MN9 Hz** | MN9 std (per-trial) | Pearson(log) | Spearman | n spiking |
|---|---|---|---|---|---|---|---|---|
| A | 2.6.0 | 1.26.4 | **cython** | **81.4** | 5.13 | 0.964 | 0.990 | 429 |
| A | 2.6.0 | 1.26.4 | **numpy** | **84.6** | — | 0.951 | 0.988 | 411 |
| C1 | 2.9.0 | 1.26.4 | cython | **83.8** | 5.61 | 0.947 | 0.988 | 414 |
| C2 | 2.9.0 | 2.1.3 | cython | **80.9** | 4.23 | 0.953 | 0.989 | 412 |
| D | 2.10.1 | 2.5.4 | cython | **82.9** | 5.80 | 0.949 | 0.989 | 413 |
| main (recorded, 30-trial) | 2.10.1 | 2.5.4 | cython | **83.0** | — | 0.981 | 0.990 | 436 |
| **REFERENCE (30-trial)** | 2.5.1 | 1.22.3 | compiled+gsl | **93.27** | 3.20 | — | — | 448 |

**Controlled comparisons:**
- **numpy major version** (C1 numpy 1.26.4 vs C2 numpy 2.1.3, Brian2 fixed at 2.9.0, cython fixed): MN9 83.8 vs 80.9.
  No move toward 93; difference is within trial noise and in the "wrong" direction for the hypothesis.
- **codegen target** (env A cython 81.4 vs numpy 84.6, Brian2/numpy fixed): no move toward 93.
- **Brian2 version** (A 2.6.0 → C1 2.9.0 → D 2.10.1, numpy-1 side 81.4/83.8; numpy-2 side C2 80.9 / D 82.9 / main 83.0):
  flat ~81–84 across three Brian2 minor versions.

All five independent re-runs give **MN9 = 80.9–84.6 Hz (≈ 82 ± 1.5 across runs; per-trial std ≈ 5)**. The reference
sits at **93.27 ± 3.20**, whose minimum single trial (86) is already above our across-run mean. The offset is ~10–11 Hz
≈ 7 SEM at the mean level — reproducible and systematic in **every** environment, including the paper-closest one.

---

## 4. Conclusion

**The dependency-version hypothesis is not supported (effectively refuted for the tested range).** MN9 did **not**
move toward 93 Hz under paper-matched-direction versions. Downgrading to numpy 1.26.4 and Brian2 2.6.0 with *compiled*
(Cython) codegen — the closest feasible approximation of the paper's Brian2 2.5.1 / numpy 1.22 / gsl-compiled env —
gives MN9 ≈ 81 Hz, essentially identical to our modern result (≈ 83 Hz). Varying numpy (1.26 vs 2.1), Brian2
(2.6→2.10), and codegen target (cython vs numpy) each independently leaves MN9 at ~82 Hz. The reproduction quality
(Spearman ≈ 0.99) is preserved throughout.

This is consistent with the model's structure: `method='linear'` is exact integration, so numerics are
version-insensitive, and the only stochastic element (unseeded `PoissonInput`) averages out — neither can produce a
fixed 11% offset.

**What was and was not tested:**
- Tested: Brian2 2.6.0 / 2.9.0 / 2.10.1; numpy 1.26.4 / 2.1.3 / 2.5.4; Cython (compiled) vs numpy codegen; v630 inputs;
  identical repo code (single squashed commit — code, params, and the reference parquet are all the same commit, so no
  parameter-history drift is possible).
- **Not tested (residual uncertainty):** the *exact* paper stack — Brian2 **2.5.1**, numpy **1.22.3**, Python **3.10**,
  gsl-compiled — because none of those build on the only available interpreter (Python 3.12) and no conda/pyenv is
  present. An 11% MN9 shift (and +35 spiking neurons) arising specifically between Brian2 2.5.1 and 2.6.0 — one minor
  release, for an exact-integration linear model — is implausible but was not directly ruled out.

**Most likely cause of the gap (evidence-based, not proven):** something in the *original generation of the shipped
reference parquet* that is not captured by the pinned repo, rather than the installed package versions. Supporting
observations: the reference has both higher MN9 **and** more neurons spiking (448 vs ~413) and a *lower* per-trial MN9
variance (3.20 vs ~5) — i.e. the reference network received systematically stronger/steadier drive than the repo code
produces for us, across every engine we tried. Because the repo is a single squashed commit, we cannot see the true
provenance of `sugarR.parquet`; candidate explanations now ahead of "package versions" include a different
data/parameter snapshot at generation time, or a `PoissonInput` implementation detail specific to Brian2 2.5.1. This
remains simulation-vs-simulation throughout — none of it is agreement with a living fly.

## 5. Recommendation

1. **Do not attribute the MN9 gap to dependency versions** in any writeup; the controlled evidence is against it.
2. Treat ~82 Hz as our pipeline's reproducible MN9 value and report the reference's 93 Hz as an *unexplained
   systematic offset in the upstream artifact*, with Spearman ≈ 0.99 pattern agreement as the headline reproduction metric.
3. To close the residual gap, the highest-value next steps are (a) rebuild the **exact** paper env via conda/mamba
   (Python 3.10 + Brian2 2.5.1 + numpy 1.22 + gsl) on a machine that allows it, and (b) seed the `PoissonInput` and/or
   instrument the total synaptic drive into MN9 to compare input statistics directly against a Brian2 2.5.1 run — this
   would distinguish a genuine 2.5.1 `PoissonInput` difference from an input/provenance difference in the shipped parquet.
4. If exact-env rebuild still yields ~82 Hz, conclude the shipped reference was generated from inputs/params not
   present in the pinned commit, and stop treating 93 Hz as a reproducibility target.

---

### Appendix: artifacts
- Driver: `/tmp/mn9_driver.py` · comparison: `/tmp/mn9_compare.py` · per-env outputs: `/tmp/mn9_out/<env>/` (sugarR.parquet, df_rate.parquet, .log) · table: `/tmp/mn9_out/comparison_table.json`
- Virtualenvs: `/tmp/mn9_env` (A), `/tmp/mn9_env_b` (C1), `/tmp/mn9_env_c2` (C2), `/tmp/mn9_env_d` (D)
- Reference: `external/Drosophila_brain_model/results/example/sugarR.parquet`
- Prior run records: `results/runs/V-001_20261104-174145_956253/`, `results/g1_30trial.log`

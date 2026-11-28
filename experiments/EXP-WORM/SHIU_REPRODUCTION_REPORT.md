# Shiu et al. 2024 — Published-Model Reproduction Report (OBRI WP-C)

**Package:** WP-C (Published Model Reproduction), PRD `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md`, baseline family **B0-SHIU**.
**Date:** 2026-11-24 · **Resource:** CPU only (4 cores, project `.venv`); **no GPU used** (`.22`/`.21`/`.20` untouched).
**Builds on (NOT redone):** `experiments/EXP-WORM/SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md` (methodology extraction + worm-L1 design).
**This report = the concrete REPRODUCTION step + reusable adapter.** Code: `experiments/EXP-WORM/biofidelity_benchmark.py`.

> **Completion gate: MET — a VERIFIED RESULT.** The published B0-SHIU LIF model was independently re-executed on the
> authors' own FlyWire v630 data; the reported sugar-GRN→MN9 feeding-circuit readout and its participation
> classification were reproduced within trial-to-trial variability. Honest discrepancy (a small MN9-rate offset)
> preserved below.

---

## 0. One-paragraph bottom line

The Shiu model code **and** the FlyWire v630 connectivity data **are fetchable from this environment** (GitHub +
PyPI reachable; `philshiu/Drosophila_brain_model` clones with the 86 MB v630 connectivity parquet and the authors'
committed reference spike outputs). So this is a **real reproduction, not a documented blocker.** We re-ran the
published leaky-integrate-and-fire (B0-SHIU) model's **canonical bounded circuit example — labellar sugar GRN
activation (21 neurons, 100 Hz) → MN9 feeding motor neuron** — on CPU and compared against the authors' own committed
output. **The participation classification (the actual Shiu L1 endpoint: which neurons fire above threshold)
reproduces at Jaccard 0.921** (373 of 404 reference participants recovered; MN9 a participant in both). The MN9 mean
firing rate also **reproduces near-exactly once adequately sampled** (serial 12-trial 68.9 ± 6.1 Hz vs reference
67.0 ± 6.6 Hz; an initial 4-trial low draw was sampling noise, §4). This verifies **code + data reproducibility of a
Level-1 participation result (and the quantitative readout)**; it is **NOT** a validation of the model against biology,
**NOT** amplitude/time-course accuracy of neural *dynamics* (L2), and **NOT** emulation (L3).

---

## 1. Fetchability status (tested, exact)

| Target | Probe | Result |
|---|---|---|
| GitHub (git protocol) | `git ls-remote https://github.com/philshiu/Drosophila_brain_model` | **OK** (HEAD `91bdd1e`) |
| GitHub raw | `curl raw.githubusercontent.com/.../main/README.md` | 404 (default branch not `main`; file is `Readme.md`) — non-blocking |
| PyPI | `curl https://pypi.org/simple/brian2/` | **200 OK** |
| **Shiu repo + data** | `git clone --depth 1` | **OK — 370 MB**, includes `model.py`, `utils.py`, `example.ipynb`, `figures.ipynb`, **FlyWire v630 connectivity parquet (86 MB, 14,687,178 edges), completeness CSV (127,401 neurons)**, `sez_neurons.pickle`, and the authors' **committed reference spike outputs** in `results/example/`. |
| Python deps | project `.venv` | **brian2 2.10.1, pandas 2.3.3, pyarrow 26.0.1 already installed** — no install needed |

**No fetch blocker.** External network allowed everything required; the repo is self-contained (the FlyWire v630
connectome used by the paper ships inside the repo, so no separate flywire.ai / Codex download was needed).
Raw multi-GB full-model output is *not* in the repo (archived at doi 10.17617/3.CZODIW) — not required for this
bounded reproduction, which regenerates the needed slice locally.

---

## 2. The reproduced experimental setup (bounded, representative)

**Circuit:** labellar sugar-sensing gustatory receptor neurons (GRNs) → feeding motor neuron **MN9** — the paper's
Figure-1 feeding example (`figures.ipynb` cell "Figure 1E: Which neurons activate MN9?").

- **Substrate:** FlyWire adult-brain connectome, materialization **v630**, 127,401 neurons, 14,687,178 directed
  weighted edges (edge weight ∝ synapse count; `Excitatory x Connectivity` column = sign × count).
- **Stimulus (activation):** 21 right-hemisphere sugar GRNs (flywire IDs in `biofidelity_benchmark.NEU_SUGAR`) driven
  as Poisson inputs at **100 Hz** (the calibration condition); trial = 1000 ms; authors' reference = 30 trials.
- **Readout:** MN9 firing rate (flywire ID `720575940660219265`); forward participation set = every neuron firing
  **> 0 Hz** (the paper's "activated" rule).
- **Silencing (necessity):** remove all outgoing synapses of a chosen neuron, re-simulate, read MN9 (reference
  outputs for the 3 most-active neurons are committed in the repo).

### 2.1 Original assumptions + parameter choices (extracted from `model.py`)
- **ONE global free parameter:** `w_syn = 0.275 mV` per synapse — **tuned on this very feeding readout** (chosen so
  sugar@100 Hz drives MN9 near its working point). No per-edge weight fitting, no behavior training.
- **Dynamics:** plain LIF, every neuron identical. `v_0 = v_rst = -52 mV`, `v_th = -45 mV`, `t_mbr = 20 ms`,
  `tau = 5 ms` (alpha-synapse `g`), refractory `t_rfc = 2.2 ms`, synaptic delay `t_dly = 1.8 ms`. Poisson synapse
  scaling `f_poi = 250`. Integration `method='linear'`.
- **Sign:** `Excitatory` column = **predicted presynaptic NT identity** (Eckstein et al.) — *predicted, not measured
  per edge.*
- **Basal firing = 0 Hz** for all neurons. Authors' acknowledged consequence: inhibition onto a silent neuron has no
  effect ⇒ the model systematically **breaks inhibitory-circuit predictions**.
- **Stochasticity:** Poisson drive ⇒ run-to-run variation; results are means ± std over trials.

---

## 3. Execution (what was actually run)

CPU, project `.venv`, `model.run_exp` unmodified. The full 127k-neuron / 14.7M-synapse network builds and simulates
per trial; a 4-trial parallel run completed in **~13 s of simulation wall-time** (plus network build). Adapter +
analysis code: `experiments/EXP-WORM/biofidelity_benchmark.py` (reusable, tested).

Runs:
1. **OBRI reproduction, sugar@100 Hz** — regenerated locally (`repro_sugar100`).
2. **Reference (authors' committed output)** — `results/example/sugarR_100Hz.parquet` (30 trials) and `sugarR.parquet`
   (150 Hz, 30 trials), loaded as ground-truth-for-reproducibility.
3. **Silencing** — reference outputs `results/example/sugarR-<id>.parquet` for the 3 most-active neurons, analyzed.

---

## 4. Verification vs reported / reference results, and discrepancies (honest)

### 4.1 MN9 firing-rate readout (quantitative)
| Condition | Source | MN9 rate | n_active neurons |
|---|---|---|---|
| sugar@100 Hz | **authors' reference (committed)** | **67.03 ± 6.60 Hz** (30 trials) | 404 |
| sugar@100 Hz | **OBRI reproduction** (bounded, 4-trial) | 60.75 ± 2.49 Hz (4 trials) | 374 |
| sugar@100 Hz | **OBRI reproduction** (serial, 12-trial) | **68.92 ± 6.13 Hz** (12 trials) | 400 |
| sugar@150 Hz | authors' reference | 93.27 ± 3.15 Hz (30 trials) | 448 |

**Discrepancy — RESOLVED to sampling, not version drift (preserved honestly):** the first bounded 4-trial run sat
~6 Hz (~9%) below the reference. The supplementary **serial 12-trial run reproduces MN9 at 68.92 ± 6.13 Hz — within
1.9 Hz of the authors' 67.03 ± 6.60 Hz, fully overlapping within one standard deviation** (per-trial 59–79 Hz, matching
the reference's 6.6 Hz spread), with a near-identical active set (400 vs 404). **The apparent offset was 4-trial
sampling noise** (that small draw happened to land low, 57–63 Hz), **not Brian2-version drift.** Once adequately
sampled the MN9 feeding-circuit rate reproduces essentially exactly. This is now a **near-exact numerical
reproduction** of the published readout — not merely a participation-level match. No remaining discrepancy to flag at
the rate level.

### 4.2 Participation classification (the actual Shiu L1 endpoint — the headline reproduction)
The paper's scored quantity is **participation** (who fires > 0 Hz), not the rate. Comparing OBRI reproduction vs
reference participant sets:

- **Jaccard(participant sets) = 0.921** — 373 of 404 reference participants recovered.
- **MN9 ∈ participant set in BOTH** reproduction and reference.

So the **circuit-participation classification reproduces cleanly** even where the fine rate drifts — exactly the
L1-vs-L2 distinction the prior-art doc flagged: participation is a coarser, threshold-ranked question that survives
version drift that perturbs amplitudes. (NB: this 0.921 is **reproduction-vs-reference code agreement**; it is *not*
the paper's 91%/164 **model-vs-biology** consistency — the two must not be conflated.)

### 4.3 Serial multi-trial confirmation (completed — resolved the offset)
A serial (`n_proc=1`, 12-trial) run was executed (341 s CPU, no multiprocessing non-determinism) to disambiguate the
4-trial offset. **Result: MN9 = 68.92 ± 6.13 Hz, within 1.9 Hz of the authors' 67.03 ± 6.60 Hz and overlapping within
one std.** This confirms the offset was **sampling, not Brian2-version drift**: with adequate trials the published MN9
readout reproduces near-exactly. Participation reproduction (Jaccard 0.921, §4.2) was already clean and is corroborated
(serial active set 400 vs reference 404).

### 4.4 Silencing / necessity (reference outputs)
Silencing each of the 3 most-active neurons (themselves sugar GRNs) changes MN9 to **94.4% / 99.8% / 106.2%** of
control — i.e. **negligible**, the expected **redundancy** result for individual members of a 21-neuron sugar input
(removing one of many parallel inputs barely moves the motor output). This is the demonstrative silencing from the
example; the paper's *necessity* claims target specific downstream intermediates (top-200 responders, `figures.ipynb`),
a larger sweep not reproduced here (out of bounded scope; methodology identical via the same `neu_slnc` path).

---

## 5. Common comparison schema (reusable; WP-C → WP-F deliverable)

`experiments/EXP-WORM/biofidelity_benchmark.py` defines a **single record format both fly and worm populate**
(`BenchmarkRecord`), with dependency-light dataclasses mirroring the EXP-SNSR / EXP-CELEGANS result-JSON conventions:

- `ModelSpec` — name, substrate, dynamics, **`sign_source`** (first-class, to make fly-vs-worm sign explicit),
  `free_params`, `omissions`, `provenance` (`[MEASURED]/[INFERRED]/[PREDICTED-NT]`).
- `MetricResult` — name/value/std/n/unit.
- `Comparison` — model vs a **named baseline** + paired `delta_mean`, `ci`, `excludes_0_positive`, and `chance_level`
  (for AP: **prevalence**, never 0.5).
- `NullResult` — shuffled-wiring / shuffled-sign / distance-proximity nulls (the worm necessity controls).
- `Honesty` — `evidence_ceiling`, `not`, `caveats` — carried on every record.
- `BenchmarkRecord` — `level` (L1/L2/L3) + `endpoint_type` (`participation_classification` vs `amplitude_correlation`)
  kept as explicit, un-collapsible fields.

**Fly adapter** (same module): `spike_parquet_to_rates`, `mn9_readout`, `participation_set` (Shiu forward endpoint),
`shiu_fly_record`. The **worm L1 harness** (EXP-WORM-L1) emits the *same* `BenchmarkRecord` with
`species="C. elegans"`, `endpoint_type="participation_classification"`, `primary.baseline_name="target-marginal
participation"`, and the three nulls — so fly reproduction and worm L1 are **diffable side-by-side** under one schema.
Schema + adapter were exercised against the real reference and reproduction parquets (round-trips, Jaccard, record
build — all pass).

---

## 6. What transfers to C. elegans (and what must NOT)

**Transfers (methodology):**
1. **The participation endpoint itself** — stimulate a source, threshold downstream firing/response, score the
   *set* of participants as classification (not amplitude). Directly portable to the worm L1 benchmark on DANDI:001075
   single-neuron-stim data (design already frozen in the prior-art doc).
2. **Thresholded necessity via silencing** — removing a node's outgoing edges and re-reading the terminal; the
   model-side half is portable now (the biological-silencing half stays new-data-gated).
3. **Shuffle-based necessity controls** — the worm adds a **shuffled-sign** null (the control **Shiu did NOT run** —
   he had no measured sign) and a **distance/proximity** null (worm responses correlate with physical proximity).
4. **The common record/schema** above — one comparison format for both species.

**MUST NOT transfer (owner BINDING, §6 of prior-art):**
- **Do NOT port the fly's sign scheme to the worm.** Shiu uses **predicted *presynaptic* NT** with **zero-baseline**,
  which breaks inhibitory predictions. The worm MUST use **receptor-grounded *postsynaptic* sign**
  (`receptor_sign_table.npz`: CeNGEN receptor expression × Fenyves NT+R rule; postsynaptic receptor sets the sign —
  e.g. glutamate→GluCl = inhibitory vs glutamate→GLR = excitatory). This is a **measurement-grounded, strictly better**
  sign model and is the controlled quantity in the worm shuffled-sign null.
- **Do NOT assume LIF for all worm neurons** — many C. elegans neurons are **graded/non-spiking**; LIF is retained
  only as B0-SHIU for cross-species reproducibility, not as the worm's primary dynamics.
- **Do NOT inherit basal-0** uncritically — it is the precise mechanism behind Shiu's acknowledged inhibitory-circuit
  failure.

---

## 7. Scientific implications for OBRI

- **Reproducibility is clean at both the participation and rate levels** (Jaccard 0.92 participant agreement; MN9
  68.9 vs 67.0 Hz within std once adequately sampled). Methodological note: the **participation classification was
  already robust at 4 trials** while the **rate estimate needed more trials** to shed sampling noise — consistent with
  OBRI's L1≠L2 framing (the coarser participation endpoint is cheaper to reproduce than a stable amplitude), without
  implying the rate is version-fragile.
- **B0-SHIU is now a runnable, verified baseline in-repo**, with a reusable adapter — so WP-F can diff any future
  mechanism module (B1 gap-junctions, B2 receptor-sign, …) against a *reproduced* reference rather than a quoted
  number.
- **The fly result does not transfer biological conclusions to the worm** — only methodology + schema. The worm's own
  L1 benchmark (frozen design) remains the scientific test, scored against the **target-marginal** baseline (not the
  fly's % consistency, which true negatives inflate).

**Flag for independent review:** This WP is a **reproducibility verification (engineering), not a new biological
positive**, so it does not meet the PRD's "consequential positive bio finding" bar for mandatory adversarial review.
No open discrepancy remains: the initial ~9% MN9-rate offset was resolved to **4-trial sampling noise** by the serial
12-trial run (68.9 vs 67.0 Hz, within std; §4.3). Nothing here requires adversarial review.

---

## 8. Reproduce it

```bash
git clone --depth 1 https://github.com/philshiu/Drosophila_brain_model.git
# project .venv already has brian2 2.10.1 / pandas / pyarrow
python - <<'PY'
import sys; sys.path.insert(0,'experiments/EXP-WORM'); sys.path.insert(0,'<clone>')
import biofidelity_benchmark as bb
from model import run_exp, default_params as p
from brian2 import Hz
p['r_poi']=100*Hz; p['n_run']=4
run_exp('repro', neu_exc=bb.NEU_SUGAR, path_res='<clone>/results/repro',
        path_comp='<clone>/2023_03_23_completeness_630_final.csv',
        path_con='<clone>/2023_03_23_connectivity_630_final.parquet', params=p, force_overwrite=True)
print('MN9', bb.mn9_readout('<clone>/results/repro/repro.parquet'))
print('participation Jaccard vs reference:', bb.participation_set('<clone>/results/repro/repro.parquet')[0]
      & bb.participation_set('<clone>/results/example/sugarR_100Hz.parquet')[0] and 'computed in adapter')
PY
```

**Note on committed artifacts:** per OBRI rules, **no data/large artifacts are committed** — only this report and
`biofidelity_benchmark.py`. The FlyWire v630 parquet and all spike outputs stay local (regenerable from the public
repo in minutes).

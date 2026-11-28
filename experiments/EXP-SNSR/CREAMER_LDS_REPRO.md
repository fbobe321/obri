# CREAMER CONNECTOME-CONSTRAINED LDS — BOUNDED REPRODUCTION (EXP-SNSR-02 prior-art MODIFY)

**Date:** 2026-11-22 · **Agent role:** OBRI reproduction & baseline (independent of the SNSR-02
builder/director). **Status:** bounded-reproduction deliverable for the SNSR-02 prior-art gate
(`SNSR_PRIOR_ART.md` → DECISION: MODIFY, required the Creamer LDS added as the strongest-available
baseline). **SNSR-02 was NOT run. No commit (director commits this .md only; never the external
code/data).**

Model under reproduction: **Creamer MS, Leifer AM, Pillow JW, "Bridging the gap between the
connectome and whole-brain activity in C. elegans," bioRxiv `10.1101/2024.09.22.614271` — PREPRINT,
NOT peer-reviewed** (PMID 41040343 / PMC12485687). Public code:
`github.com/Nondairy-Creamer/Creamer_LDS_2024`.

---

## 0. HEADLINE (TL;DR)

- **Reproduction status: PARTIAL-TO-STRONG (headline scientific claim reproduced; exact 0.92
  relative-STAM number NOT matched — got 0.81; AVER held-neuron reconstruction matched EXACTLY).**
- Reproduced **from the repo's own shipped pretrained models + shipped measured data** — **0 bytes
  of DANDI/OSF data downloaded, no 40-hour model fit required.**
- **Key numbers reproduced (own held-out-ANIMAL regime):** connectome-constrained STAM relative
  corr **0.81** (paper ≈0.92); shuffled-connectome **0.23** (poor — reproduced); fully-connected
  **0.69 on STAMs** (does *not* beat connectome-constrained — "no better" reproduced); masked
  held-neuron **AVER reconstruction corr = 0.9203** (paper "best AVER 0.92" — **exact**).
- **Held-out-IDENTITY LDS re-fit tractability verdict: FEASIBLE IN PRINCIPLE but OUT OF SCOPE for a
  bounded task — NOT recommended inside SNSR-02's scope.** Blocked on (a) data format (our
  `trials.npz` is trial-reduced, the LDS needs continuous per-animal time-series — re-derivable from
  ~110 DANDI NWBs ≈2–3 GB, or the OSF deposit), (b) a real fit-code modification (the repo only
  supports `hold_out='worm'`), and (c) compute (~one 4–10 h EM fit per split; a 145-identity LOO
  selection = infeasible). Effort ≈ **2–4 engineer-days + ~0.5–1 day compute**. A documented
  non-blocker; the director should keep SNSR-02's already-written "cite + position, do not re-fit"
  fallback.

---

## 1. REPO FACTS (verified from the clone)

| Field | Value |
|---|---|
| Repo | `github.com/Nondairy-Creamer/Creamer_LDS_2024` (cloned to gitignored `experiments/EXP-SNSR/external/`) |
| Last commit | `bba43302d50a4947804d98b01779856e648237cc` — "updated mpi requirement", mcreamer, **2026-05-11** |
| Language | Pure **Python 3** (16 `.py` files; numpy/scipy/matplotlib) |
| License | **MIT** (Copyright 2026 Matthew S. Creamer) — reuse/adaptation permitted |
| Core deps (`setup.py`) | `numpy, matplotlib, scipy, PyYAML, mpi4py, simple-slurm`. **No torch/jax/tf at import time** (torch imported *lazily* only inside the BFGS fitting helper; not needed for prediction). `mpi4py` only used *inside* parallel-fit functions, never at module level. |
| Model class | Connectome-constrained latent **linear-Gaussian state-space model (LDS)**, `ssm_classes.py`. `dynamics_weights` **W** (154×154) with a binary **connectome mask** (`shape='synaptic'` ⇒ W nonzero only where a chemical **or** gap-junction synapse exists, else forced 0 — the connectome constraint); `dynamics_input_weights` **H** = diagonal per-neuron opto-stim gain; diagonal dynamics/emissions covariances; emissions = identity. Fit by **EM with a Kalman filter–smoother** (`inference_utilities.fit_em`). |
| Data format it EXPECTS (for fitting) | Continuous per-recording whole-brain calcium: `francesco_green.npy` (T×N ΔF/F), `nan_mask.npy`, `labels.npy`, `stim_recording_cell_inds.npy`, `stim_volumes_inds.npy` — i.e. **Randi-2023 preprocessed time-series**, downloaded from **OSF `osf.io/qxhjd`**, then `create_data_set.py` → `main.py`. |
| Headline eval regime | **Held out by ANIMAL** (`exp_test.yml`: `hold_out: 'worm'`, explicit list of 10 held worm recordings; paper = 80 train / 30 test animals). Metrics: **STAMs** (stimulus-triggered-average magnitudes) and pairwise **correlation matrix**, scored as correlation to measured held-out values, and **relative** (ceiling-normalized) correlation; plus within-animal **masked-neuron reconstruction**. **No held-out stimulated-identity, no hop-stratification, no stimulus-only/first-hop baseline** (as the prior-art gate found). |
| Shipped artifacts that enabled reproduction w/o fit | `models/{connectome_constrained,fully_connected,shuffled_constrained}.pkl` (3×20 MB trained models = the exact Fig-3 comparison), `data/measured_{stams,corr}.pkl` (held-out measured targets), `data/example_recording.pkl` + `initial_conditions.pkl` (for masked-neuron demo), `quick_start_examples/predict_stams.py`, `infer_missing_neuron.py`. Fit time if re-run: README **~40 h single desktop / ~10 h on 10 CPUs / ~4 h SLURM**. |

**Environment / method note.** `mpi4py` has no system MPI runtime here and pip is
externally-managed; since MPI is never touched on the prediction path, I supplied a 3-file **stub
`mpi4py`** (gitignored, `external/_stubs/`) so the pickles import. Prediction ran on CPU, ≤2 threads
(`OMP/MKL/OPENBLAS/NUMEXPR_NUM_THREADS=2`), matplotlib `Agg`. No repo source was modified; two thin
headless runner scripts (`external/repro_stams_headless.py`, `external/repro_infer_neuron_headless.py`)
mirror the quick-start scripts and print numbers instead of plotting.

---

## 2. WHAT REPRODUCED (own held-out-ANIMAL regime)

### 2A. STAM & correlation prediction (reproduces `predict_stams.py` = paper Fig 3)

Loaded the three shipped trained models, computed model STAMs (`window=[15,30]`) and model
correlation matrices, scored each against the **shipped measured held-out (test) values** with the
repo's own `metrics.nan_corr`; relative corr = score / (measured train–test reproducibility ceiling).

**Metric = STAMs (the causal/perturbation metric; the paper's headline):**

| model | abs corr to measured test | **relative corr** | ±CI |
|---|---|---|---|
| **connectome_constrained** | 0.1403 | **0.809** | 0.018 |
| fully_connected | 0.1196 | 0.690 | 0.018 |
| shuffled_constrained | 0.0403 | 0.233 | 0.019 |
| *(measured train–test ceiling)* | 0.1734 | 1.000 | — |

**Metric = correlation matrix:**

| model | abs corr | relative corr | ±CI |
|---|---|---|---|
| connectome_constrained | 0.2820 | 0.789 | 0.014 |
| fully_connected | 0.3247 | 0.908 | 0.013 |
| shuffled_constrained | 0.1154 | 0.323 | 0.014 |
| *(ceiling)* | 0.3575 | 1.000 | — |

**Reproduced (the scientific claims the prior-art gate flagged):**
- **The specific connectome structure helps.** Connectome-constrained STAM relative corr **0.81**
  vs shuffled-identity connectome **0.23** — shuffled performs **poorly**: REPRODUCED.
- **Fully-connected "performs no better."** On STAMs, fully-connected **0.69 < 0.81** — the
  unconstrained extra capacity does **not** beat the connectome constraint on the causal metric:
  REPRODUCED (directionally; here it is actually *worse*, consistent with "no better").
- **Absolute STAM corr ~0.14** ≈ paper's "~0.15": matched.

**NOT matched (be honest — Milestone 5 rule):**
- **Exact headline "relative correlation 0.92" on STAMs: NOT reproduced — I get 0.81.** The gap is
  in the **ceiling normalization**, not the model: the absolute model corr (0.14) matches the
  paper's ~0.15, but the train–test reproducibility ceiling I compute from the shipped
  `measured_stams.pkl` with the quick-start `nan_corr(train,test)` is **0.173**, whereas the paper's
  0.92 implies a ceiling ≈0.153. The paper very likely uses a different noise-ceiling definition
  (e.g. split-half / bootstrapped / per-neuron) than the simple quick-start `nan_corr`. So the
  **scientific ordering and conclusion reproduce; the exact ceiling-normalized 0.92 scalar does
  not** (0.81 vs 0.92).
- **Caveat on "fully-connected no better":** it holds on **STAMs** (the causal metric) but **not on
  the correlation matrix**, where fully_connected (0.91) *exceeds* connectome_constrained (0.79).
  The paper's claim is about the STAM/perturbation metric; reported here for completeness.

### 2B. Masked held-neuron reconstruction (reproduces `infer_missing_neuron.py`)

Masked AVER (and bilateral partner AVEL) in the shipped example recording, ran the
connectome-constrained model's Kalman smoother to infer AVER from all other neurons:

- **corr(true AVER, inferred AVER) = 0.9203** (n = 3690 timepoints).
- **Matches the prior-art's "best AVER 0.92" EXACTLY.** (The paper's *mean*-over-neurons 0.30 is a
  population statistic I did not reproduce — the repo ships only the single AVER example recording,
  not the 30-animal held-out set needed for the mean.)

---

## 3. WHAT COULD NOT BE REPRODUCED (+ why) — honest blockers

1. **Exact 0.92 relative-STAM scalar** — ceiling-definition mismatch (§2A). Resolvable only by
   matching the paper's exact noise-ceiling method; the conclusion is unaffected.
2. **Mean held-neuron reconstruction 0.30** — repo ships one example recording (AVER), not the
   30 held-out animals; the population mean is not computable from shipped artifacts.
3. **A from-scratch re-fit in *any* regime** — NOT attempted (correctly out of bounded scope):
   needs the continuous time-series data (OSF `osf.io/qxhjd` or ~110 DANDI NWBs) **and** a
   ~40 h / ~10 h / ~4 h EM fit. Not required for the headline, which reproduced from shipped models.
4. **Our `trials.npz` is NOT fit-compatible.** It is **trial-reduced** — fields
   `animals, stim, resp, dff, onset, power` (98,340 scalar stim→resp response amplitudes, 222
   identities, 104 animals). The LDS needs **continuous per-animal emissions T×N + per-timepoint
   stim-onset vectors**; the trial cache discarded the time-series. So neither the original fit nor
   a held-out-identity re-fit can read our cache directly. **(Not a TB-scale blocker: the relevant
   DANDI-001075 `ophys+ogen` NWB subset is ~110 files ≈ 2–3 GB per our provenance, not the full
   ~4 TB dandiset — re-derivation is feasible but needs an NWB→`francesco_green` adapter.)**

---

## 4. TRACTABILITY — wiring the LDS into SNSR-02's held-out-IDENTITY + hop-stratified protocol

**Verdict: FEASIBLE IN PRINCIPLE for a single held-out-identity split; OUT OF SCOPE for the bounded
task and NOT recommended inside SNSR-02. Not a hard blocker — a documented director decision.**

Three concrete obstacles, each surmountable but non-trivial:

- **(a) Data (≈1 engineer-day).** Obtain continuous per-animal traces: download the OSF deposit
  (intended path, convenient) **or** write an NWB→`francesco_green.npy`/stim-onset adapter over the
  ~110 DANDI `ophys+ogen` NWBs (~2–3 GB). Our `trials.npz` cannot be reused for fitting.
- **(b) Model/code change (≈1–2 engineer-days + leakage audit).** The repo only supports
  `hold_out='worm'`. Held-out-IDENTITY requires: mask the held neuron's **opto-stim input events**
  (`dynamics_input` onsets) across *all* training animals, refit W/H, and **impute the held neuron's
  diagonal input gain `H`** (unidentified with no training stim of it) — directly analogous to
  SNSR-02's g-imputed first-hop row. Then score the held neuron's evoked responses, BFS-stratified
  by Cook hop distance. This is real new fit-wiring + a leakage proof, not a config toggle.
- **(c) Compute (~0.5–1 day/split).** One EM fit ≈ 4 h (SLURM/cluster) to ~10 h (10 CPUs) to ~40 h
  (single desktop); a single 29-held-identity split = **one** such fit — runnable on node **.20**
  (RTX 8000) / CPUs. **But SNSR-02's leave-one-TRAIN-identity-out selection over 145 identities with
  the LDS = 145 fits = infeasible**; one would have to pin LDS hyperparameters without per-identity
  LOO (weakening the capacity-pinned-ladder comparison) or use a cheaper surrogate.

**Recommendation to director:** keep SNSR-02's already-written fallback — **cite + position against
Creamer (headline now independently reproduced here), add the LDS as the strongest *published*
connectome-constrained baseline with its own-regime numbers, and do NOT attempt a full
held-out-identity LDS re-fit within SNSR-02.** Frame SNSR-02's result as *"beyond-first-hop
held-out-IDENTITY + hop-stratified generalization, a test Creamer 2025 does not perform,"* without
claiming superiority in Creamer's own held-out-animal regime. If the held-out-identity LDS is later
judged worth it, scope it as a **separate ~3–5 day sub-experiment** (data adapter + input-masking/
H-imputation fit + single-split run + leakage audit), not a bolt-on.

---

## 5. PROVENANCE / FOOTPRINT

- Clone: `experiments/EXP-SNSR/external/Creamer_LDS_2024` @ `bba43302` (MIT). Path added to
  `.gitignore` (`experiments/EXP-SNSR/external/`). **External code + shipped models/data NOT
  committed.** Stub + headless runners also under that gitignored path.
- Data fetched from DANDI/OSF this pass: **0 bytes.** Reproduction used only repo-shipped artifacts.
- Compute: CPU, ≤2 threads. STAM/corr repro ~seconds; AVER Kalman smoother ~a few minutes.
- No SNSR-02 code was run; no held-identity SNSR-02 accuracy was computed or viewed.

*Bounded reproduction only. Preprint status preserved throughout (Creamer = bioRxiv, not
peer-reviewed). Numbers above are from this pass's runs against the repo's shipped pretrained models
and measured data; the exact 0.92 ceiling-normalized scalar was not matched and is reported honestly
as 0.81, with the qualitative conclusion intact.*

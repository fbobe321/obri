# Eon Systems fly-brain vs. Shiu et al. — Architecture Inventory & Comparison

_Date: 2026-11-04. Evidence-based inventory of the Eon Systems (eonsystemspbc)
fly-brain work vs. the Shiu et al. connectome LIF model we already reproduced._

## Overview

Eon Systems has publicly released **two separate, disconnected repositories**:

| Repo | Pinned SHA | Authorship | What it is |
|---|---|---|---|
| `eonsystemspbc/fly-brain` | `a3db62f9436074e485c0278290c2164ed6150808` | Eon-authored (last commit "Alexis", 2026-08-29) | Multi-backend **performance benchmark** of the Shiu whole-brain LIF model |
| `eonsystemspbc/flybody` | `dd72f4138d2c4a4dc6797227a12d1e89ffc104c9` | **Unmodified mirror** of upstream TuragaLab (last commit by Roman Vaxenburg, 2025-07-21) | Google DeepMind / HHMI Janelia **MuJoCo body** model + RL tasks |

Reference baseline: Shiu et al. model at `external/Drosophila_brain_model` (repo-relative)
(SHA `91bdd1e7dcf193f3e7ca5a8933497fcef63b7960`), a Brian2 LIF network over the
FlyWire connectome with fixed connectome-derived weights, Poisson optogenetic-style
activation, and neuron silencing.

**Headline finding:** Across the three dimensions of interest, neither Eon repo
adds new *neuroscience* beyond Shiu. `fly-brain` adds **engineering** (GPU
backends, updated connectome version, benchmark/accuracy tooling). `flybody` adds
**embodiment** — but it is an upstream public model with **no Eon modifications**
and **no connection to the spiking brain**. The brain↔body integration reported in
press is **not present in either released repo** (see Gaps section).

## Comparison table

| Dimension | Shiu et al. (`Drosophila_brain_model`) | Eon `fly-brain` | Eon `flybody` |
|---|---|---|---|
| Connectome source & size | FlyWire v630 (`figures.ipynb`), v783 via data files; ~138k neurons, ~5M synapses | FlyWire **v783** public (`data/2025_Connectivity_783.parquet`), v630 archived; ~138k neurons, ~5M synapses (README L4) | **None** — no connectome at all |
| Neuron model | Brian2 LIF + alpha synapse (`model.py` L19-52) | **Same LIF**, reimplemented in 6 backends (`code/run_pytorch.py` L36-47) | n/a (physics body; policy is an ANN) |
| Plasticity / learning | **None** — weights fixed from connectome (`model.py` `eq_rst`: `v=v_rst; w=0; g=0`) | **None** — same fixed weights; PyTorch `ATan` surrogate gradient exists but there is **no training loop / no weight update** | RL **policy** training (DMPO/D4PG) trains an ANN controller, **not** synaptic plasticity of a brain |
| Chemical signaling | **None** — no NT/receptor/Ca/neuromodulation | **None** (the `'receptor'` field in `code/run_nestgpu.py` L179/L185 is a NEST multisynapse port index, not biochemistry) | **None** |
| Embodiment | **None** — no body, no sensorimotor loop | **None** — no MuJoCo, no motor output (grep for `mujoco/flybody/actuator` = empty) | **Yes** — MuJoCo body, eye-camera vision + proprioception, actuators, behaviors |
| Simulation backend | Brian2 2.5.1 (paper) / 2.10.1 (our repro), CPU | Brian2 C++ CPU, Brian2CUDA, PyTorch CUDA, NEST GPU, GeNN, Brian2GeNN (README "Frameworks" table) | MuJoCo via `dm_control`; TensorFlow 2.8 + Acme for policies |
| Reproducible tests available | Example/figures notebooks | Benchmark CLI (`main.py`), cross-backend accuracy scripts (`compare_ground_truth.py`, `compare_spike_outputs.py`); spike bundle gitignored (Google Drive) | `tests/` (pytest: `test_core.py`, `test_flywalker.py`, `test_walking_env.py`); CI workflows |

## Dimension-by-dimension detail with citations

### 1. Neuron dynamics
- **Identical LIF to Shiu.** `fly-brain/code/run_pytorch.py` L36-47 `MODEL_PARAMS`:
  `v0=vReset=vRest=-52.0 mV`, `vThreshold=-45.0 mV`, `tauMem=20.0 ms`,
  `tauSyn=5.0 ms`, `tRefrac=2.2 ms`, `tDelay=1.8 ms`, `wScale=0.275`, `dt=0.1 ms`.
  These match Shiu `Drosophila_brain_model/model.py` L19-52 (`v_0=-52mV`, `v_th=-45mV`,
  `t_mbr=20ms`, `tau=5ms`, `t_rfc=2.2ms`, `t_dly=1.8ms`, `w_syn=0.275mV`) exactly.
  The docstring even states "Model architecture (from Shiu et al.)" and
  "matching Brian2 default_params" (`run_pytorch.py` L10, L34).
- `fly-brain` ships a **verbatim copy** of Shiu's Brian2 code under
  `code/paper-phil-drosophila/model.py` (kept under upstream MIT per README license section).
- **No richer dynamics** (no Hodgkin-Huxley, no multi-compartment, no adaptation).
- **`flybody` has no neuron model.** Control policies are feed-forward ANNs:
  `flybody/agents/network_factory.py` L25-38 builds `LayerNormMLP` policy/critic via
  DeepMind Acme/Sonnet. No spiking, no connectome.

### 2. Plasticity / learning
- **No synaptic plasticity / STDP anywhere.** grep for
  `stdp|plasticit|neurotransmitter|...|learning_rate|reward|synaptic weight update`
  over `fly-brain` (excluding the Shiu copy) returns nothing substantive. Shiu's
  reset rule `eq_rst = 'v = v_rst; w = 0; g = 0*mV'` (`model.py` L55) only resets
  state — weights come from the connectome and never change.
- The PyTorch `LIFNeuron` defines an `ATan` surrogate-gradient (`run_pytorch.py`
  L95, L128-135) that would *enable* gradient-based training, but the repo contains
  **no training loop and no weight update** — it is a benchmark/inference harness.
- `flybody` does reinforcement learning, but that trains an **artificial** policy
  network (DMPO: `flybody/agents/learning_dmpo.py`, `train_dmpo_ray.py`); it is
  not plasticity of a biological/spiking brain and is unrelated to the connectome.

### 3. Chemical signaling
- **None in any repo.** No neurotransmitter identity, receptor kinetics, calcium
  dynamics, or neuromodulation. Synapses are a single current/voltage-kick alpha
  synapse with a connectome-derived scalar weight (sign only distinguishes
  excitation/inhibition in the Shiu formulation). The only `receptor` tokens found
  are NEST GPU multisynapse **port indices** (`fly-brain/code/run_nestgpu.py`
  L179, L185), not biochemistry.

### 4. Embodiment (`flybody` only)
- MuJoCo body model lives in `flybody/fruitfly/assets/fruitfly.xml` (+ per-part
  `.obj` meshes); body builder in `flybody/fruitfly/fruitfly.py`.
- Task environments (`flybody/fly_envs.py`): `flight_imitation`, `walk_imitation`,
  `walk_on_ball` (tethered), `vision_guided_flight`, `template_task`.
- Sensory → policy → motor loop: vision via eye cameras
  (`flybody/tasks/vision_flight.py` L23-24, `eye_camera_size=32`, `fovy=150`),
  proprioceptive observables in `flybody/tasks/base.py`; motor = joint/tendon
  actuators (walking action dim = 59, README example). The controller is an ANN
  policy (Acme DMPO/D4PG), **not** the spiking connectome model.
- This is the upstream Vaxenburg et al. 2025 model (`README.md` links
  `nature.com/articles/s41586-025-09029-4`, authors at HHMI Janelia / Google
  DeepMind); the eonsystemspbc fork has **no Eon-authored commits** (HEAD is
  upstream author Roman Vaxenburg, 2025-07-21).

## What Eon adds beyond Shiu

- **Engineering / performance (fly-brain):** the same Shiu LIF model ported to
  **six** simulation backends (Brian2 C++ CPU, Brian2CUDA, PyTorch CUDA, NEST GPU
  with a custom `user_m1` CUDA neuron kernel, GeNN/PyGeNN 5.4.0, Brian2GeNN), with
  batched multi-trial execution and a benchmark CLI (`main.py`). Reported speedups
  are modest (single-digit to ~37% sim-time reductions vs Brian2 across backends;
  `data/results/nature_2026_07/no_io/framework_summary.csv`).
- **Updated connectome version:** moves the default data to FlyWire **v783** public
  release (vs v630 used for the Shiu paper figures), keeping v630 archived.
- **Cross-backend accuracy tooling:** `compare_ground_truth.py`,
  `compare_spike_outputs.py`, `compare_backend_to_brian2.py` compute active-neuron
  Jaccard overlap, firing-rate correlation, and spike-time matching between backends.
- **A second stimulation experiment:** "P9s forward walking (100 Hz)" alongside the
  "Sugar GRNs (200 Hz)" experiment (`code/benchmark.py` L57-101). These are just
  different **input-neuron selections / drive rates**, not new model physics.
- **Embodiment (flybody):** a MuJoCo body + RL behaviors — but this is **re-published
  public upstream work, not new Eon code**.

**Net:** Eon's *novel released contribution* is a faster/multi-backend, v783-updated
benchmark of the existing Shiu model. The neuron model, the absence of plasticity,
and the absence of chemistry are **unchanged from Shiu**.

## Gaps / not released / not verifiable

- **No brain↔body integration in the released code.** `fly-brain` contains no body,
  no motor output, and no reference to MuJoCo/`flybody` (grep empty). `flybody`
  contains no connectome, no spiking neurons, and no reference to `fly-brain` or
  Shiu (grep empty). The two repos never import or mention each other. Any
  closed-loop "connectome brain drives the MuJoCo body" system — the novel piece
  emphasized in press coverage — **is not present in either repository as of these
  pinned SHAs**. _(This "withheld integration" expectation is a press-derived,
  non-code claim; what we can verify from code is only that the integration is
  absent, consistent with it being withheld.)_
- **flybody carries no Eon IP.** It is a verbatim upstream mirror (last commit by
  the upstream author). Treat it as the public Vaxenburg et al. model, not an Eon
  deliverable.
- **Large result artifacts are not in the repo.** The `nature_2026_07` spike bundle
  (600 parquet files) is gitignored and hosted on Google Drive; only `manifest.csv`
  + `checksums.sha256` are committed. Trained flybody policy weights are fetched
  externally (`flybody/download_data.py`), not in the clone.
- **Not independently run here.** Per task scope this is a code/architecture
  inventory; benchmarks and MuJoCo were not executed. Heavy deps (brian2cuda,
  genn, nestgpu, tensorflow, mujoco) are not installed in the project venv.

## Validation caveat (project-lead framing)

`fly-brain` designates **Brian2 CPU as "ground truth"** for cross-backend accuracy
(README "Ground truth comparison"). That measures only **simulation-vs-simulation**
agreement — whether GPU backends reproduce the reference *simulator's* spikes. It
says nothing about biological fidelity. Separately, the Shiu paper's oft-quoted
"~91% prediction accuracy" is against **experimental optogenetic/behavioral data**,
not against another simulation. A high backend-to-backend correlation here is **not**
evidence of agreement with a living fly's actual neural activity, and should never be
reported as such.

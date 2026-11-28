# PL01 — Fixed-Weight Mushroom-Body Compartment Baseline

**Experiment:** EXP-PL01 · **PRD:** v2.1 (P0 plasticity) · **Milestone:** M1 (anatomically-grounded
circuit running) · **Date:** 2026-11-13 · **Evidence class:** `synthetic_validation`

> The honest, **fixed-weight** baseline that the plasticity ladder (PL02–PL06) builds on. There is
> **no synaptic plasticity here** — weights are frozen. Acceptance criteria per PRD v2.1 §5 are
> **numerical stability and reproducibility**, plus an honest comparison to published baseline
> observations where they exist. Nothing is tuned to compensate for a bad stimulus/observation model.

## 1. Circuit selected — the γ1pedc compartment

We selected the **γ1pedc** compartment, the single best-characterised MB compartment
(whole-cell MBON-γ1pedc recordings in Hige et al. 2015; Aso et al. 2014; Perisse et al. 2016).
It is a small, cleanly connected KC→MBON(+DAN) subcircuit:

| population | n | identity |
|---|---|---|
| MBON (readout) | 2 | **MBON11** = MBON-γ1pedc>α/β (MVP2), GABAergic — L+R |
| DAN (dopamine, for PL02+) | 2 | **PPL101** = PPL1-γ1pedc (MB-MP1), the aversive teaching DAN — L+R |
| KC (fan-in) | 4032 | KCs presynaptic to MBON11 (γ-dominant: KCg-m 2132, KCαβ 1451, KCg-d 272, …) |
| PN (fan-in) | 263 | ALPNs presynaptic to those KCs (uniglomerular 201, multiglomerular 62) |

Edges: PN→KC 16 083 · KC→MBON 4214 · DAN→MBON 4. The dominant dopaminergic input to MBON11 is
PPL101 (458 + 436 EM contacts onto the compartment's MBONs); all other DAN inputs are <10 contacts
and are excluded by the `dan_contact_floor=20` filter.

### 1.1 Provenance (PRD v2.1 §4.1)
- **Graph version:** FlyWire proofread connectome, **Shiu 2024 "630" release**
  (`2023_03_23_connectivity_630_final.parquet` + `…_completeness_630_final.csv`), neuron
  annotations from `data/raw/flywire/Supplemental_file1_neuron_annotations.tsv`.
- **Neuron identity:** exact FlyWire `root_id`s recorded in `results_pl01.json`
  (`provenance.mbon_readout`, `.dan_inputs`); e.g. MBON11 R = 720575940617749538, L = 720575940623201833;
  PPL101 L = 720575940621040737, R = 720575940617691170.
- **Cell type:** FlyWire `cell_type` / `hemibrain_type` (MBON11, PPL101); KCs by `cell_type` subtype.
- **Connectivity:** per-pair EM synaptic-contact counts (Shiu `Connectivity`), oriented pre→post.
- **Compartment:** γ lobe, pedunculus-proximal (γ1) compartment.
- **Annotation confidence:** NT labels are FlyWire ML predictions with per-neuron confidence
  (`top_nt_conf`). MBON11 = **GABA** (0.84 / 0.71) and PPL101 = **dopamine** (0.78 / 0.86) are
  high-confidence and match the literature. **KC NT predictions in this release are unreliable**
  (KCs are known cholinergic but are frequently mispredicted as dopamine here); we rely on KC
  **cell_type identity**, not the NT predictor, for KCs.

### 1.2 Modelling-assumption caveat (PRD v2.1 §13 — stated, not assumed away)
We do **not** assume EM synaptic-contact counts equal functional synaptic strengths. Contact count
is an anatomical **proxy** for connection strength only; true efficacy also depends on receptor
density, release probability, electrotonic distance, and neurotransmitter — none measured by the
connectome. Here contact counts set **relative** weights up to a single global scale
(`pn_kc_scale`, `kc_mbon_scale`); the quantitative contacts→millivolts mapping is **unvalidated**
for this circuit. The KC→MBON contact distribution is heavy-tailed (max 30, median 4), so this
caveat is load-bearing.

## 2. Method — fixed-weight spiking dynamics

**Reuse, read-only:** the real connectome extraction is
`projectv.circuits.mushroom_body.extract_circuit` (never edited). The neuron dynamics reuse the
project's Brian2-faithful **voltage LIF** (EXP-FLY04b/`torch_lif.py`) with the optional **AdEx**
adaptation of EXP-FLY21/`torch_adex.py`. The same constants and update equations are re-implemented
in an explicitly-stepped, **checkpointable** circuit (`experiments/EXP-PL01/baseline.py`), the same
re-implementation pattern FLY21 used on FLY04b.

- **Explicit state:** membrane `v`, synaptic conductance `g`, adaptation `w`, refractory counter
  `ref` per KC and MBON layer, plus the APL integrator and step index.
- **Spike timing / propagation:** exact exponential integration; hard threshold; 1-step
  feed-forward synaptic delay; Brian2-faithful blocking of synaptic input to refractory neurons.
- **Checkpoint/restore:** dict convention (as `projectv/generative/spiking.py`).
- **APL sparse coding:** the extracted subcircuit has no explicit APL neuron, so APL's biological
  role (enforcing sparse KC coding; Lin 2014, Amin 2020) is a **modelled** global subtractive
  inhibition `k_apl`. Its gain is a **free modelling parameter**, calibrated to the biological
  sparse-coding band — **not** fit to any plasticity measurement.
- **Stimulus:** each odor activates 10% of the compartment PNs; active PNs fire Poisson at 100 Hz
  during a 200 ms odor window within a 300 ms simulation (dt = 0.1 ms). Fixed protocol, not tuned
  per result.

### 2.1 Reuse-fidelity check
The explicitly-stepped circuit reproduces the trusted `torch_adex.simulate` engine **bit-for-bit**
on an identical deterministic drive (LIF, APL off): KC total = 13 074, MBON total = 104, KC fired =
1587 — identical for both. This proves the stepping/checkpoint re-implementation is a faithful reuse,
not a silently-different model.

## 3. Results

### 3.1 KC sparseness vs APL gain (the sparse-coding control knob)
Reported transparently so the dependence is fully inspectable (not a hidden fit):

| k_apl | KC sparseness (mean ± sd over 6 odors) |
|---|---|
| 0.00 | 26.7% ± 3.1% (no APL — too dense) |
| 0.01 | 9.18% ± 0.72% |
| **0.02** | **6.55% ± 0.57%  ← operating point** |
| 0.03 | 5.36% ± 0.44% |
| 0.05 | 4.01% ± 0.42% |
| 0.08 | 2.98% ± 0.34% |

Operating point **k_apl = 0.02** was selected to place sparseness near the centre of the biological
5–10% band. Without APL the code is ~27% dense, consistent with APL's established role in sparsening.

### 3.2 Baseline response (fixed weights, operating point, 8 odors)
- **KC population sparseness: 6.51% ± 0.53% (CV = 0.082)** — stable across odors.
- **MBON-γ1pedc firing rate: ~39 / 53 Hz** (two hemispheres), std ~a few Hz across odors.
- Per-odor PSTHs recorded in `results_pl01.json` (`baseline.example_kc_psth`, `example_mb_psth`).

### 3.3 Stability & reproducibility (the PL01 acceptance criteria)
- **Fixed seed → identical:** rerunning the same (odor, seed) gives **bit-identical** KC and MBON
  spike-count vectors. ✔
- **Checkpoint/restore → identical:** checkpoint mid-run, continue, vs restore-then-continue gives
  **identical** downstream KC counts. ✔
- **Multiple seeds → stable statistics:** sparseness CV = 0.082 across 8 odors; sweep std ≤ 0.7%. ✔
- **Numerical stability:** no divergence/NaNs; bounded firing across the full APL sweep. ✔

## 4. Biological comparison (honest)
| observable | published | model | verdict |
|---|---|---|---|
| KC population sparseness | ~5–10% of KCs respond per odor (Turner 2008; Honegger 2011; Lin 2014) | **6.51%** | **in-range** |
| MBON-γ1pedc odor-response rate | qualitative (Hige 2015 whole-cell) | ~39–53 Hz | **synthetic** (no matched quantitative value) |

**Caveat / honesty:** KC sparseness depends on the APL gain (a free parameter) and the contacts→mV
scale, and the operating point was **calibrated** into the biological band — so this is a
**consistency check, not an independent prediction**. The MBON rate is **not** matched to any
specific published number and is labelled **synthetic**. This is the pre-learning baseline;
quantitative biological validation of *plasticity* is the job of PL03, not PL01.

## 5. Reusable API for PL02+
`experiments/EXP-PL01/baseline.py`:
- `build_compartment("gamma1pedc")` → `CompartmentCircuit` (real matrices `W_PN_KC`, `W_KC_MBON`,
  `W_DAN_MBON` + full provenance dict).
- `FixedWeightMBCompartment(circ, SimConfig)` → `.run_odor(raster)` (KC/MBON counts, sparseness,
  rates, PSTHs), `.step(pn_spk)` (explicit single-step), `.checkpoint()` / `.restore()`.
- `make_odor_pn(n_pn, active_frac, seed)` → odor PN index set.
- **For PL02:** `W_KC_MBON` is the fixed KC→MBON matrix a plastic-synapse module will modulate;
  `W_DAN_MBON` is carried to define compartmental dopamine (PPL101 → MBON11) for DA-gated rules.
  PL02 owns the shared plastic-synapse module; PL01 stays fixed-weight.

## 6. PRD v2.1 §16 status (this cycle)
1. **Biological experiment:** none reconstructed — fixed-weight baseline only (pre-learning).
2. **Raw data vs summaries:** no plasticity data used; only published *baseline* summary (KC
   sparseness 5–10%) as a consistency target.
3. **Identified neurons/synapses:** MBON11 (×2), PPL101 (×2), 4032 KCs, 263 PNs — real FlyWire 630
   root_ids; KC→MBON EM contacts as fixed weights.
4. **Plasticity rule:** none (fixed weights — by design; PL02 introduces the three-factor rule).
5. **Connections ↑/↓/unchanged after reinforcement:** n/a (no reinforcement, no weight change).
6. **Predicts unseen conditions:** n/a for plasticity; the circuit generalises across odor draws
   with stable sparseness.
7. **Retains:** n/a (no memory written).
8. **Mechanisms necessary vs uncertain:** APL inhibition is necessary for sparse coding;
   contacts→mV scale and APL gain are uncertain free parameters.
9. **Vs simpler algorithms:** this *is* the simplest (fixed-weight) control that PL03/PL05 compare
   plastic models against.
10. **Next experiment that could falsify the strongest conclusion:** PL02 — introduce a local
    three-factor rule and test whether DA-gated KC→MBON changes are even expressible/stable on this
    exact circuit; later PL03 falsifies against held-out Davidson bouton-level measurements.

**Artifacts:** `experiments/EXP-PL01/baseline.py`, `experiments/EXP-PL01/run_pl01.py`,
`experiments/EXP-PL01/results_pl01.json`.

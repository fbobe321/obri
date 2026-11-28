# B3 Richer-Readout Feasibility — DATA WALL (no pilot run)

**Date:** 2026-11-27
**Experiment:** EXP-CIRCUIT-RECON-MULTI (B3), richer-readout extension
**Outcome:** DATA-WALLED — STOP. No richer readout exists in what we hold, and none
exists anywhere in the source dataset. The B3 NEGATIVE stands unchanged.

---

## 1. The question this was meant to sharpen

B3 (BENCHMARK_RESULT.md) found the textbook *Cancer borealis* pyloric connectome:
- **beats** condition-mean on held-out `phaseOn_PY` (RMSE 0.0948 vs 0.1491; Δ −0.0542
  [−0.0710, −0.0350], CI-separated), but
- **FAILS the decisive shuffled-connectome null** — 47% of 200 topology/sign shuffles
  tie or beat the real wiring; the real connectome sits in the *middle* of the shuffle
  distribution, not its upper tail. NEGATIVE for connectome-sufficiency.

Pre-registered MAIN CAVEAT (DESIGN.md REV2, BENCHMARK_RESULT.md §"3-node limit"):
the readout was only a **3-node extracellular phase readout (PD/LP/PY)**, so the
shuffle space is tiny (6 directed edges among 3 nodes) and partly re-confirms the
textbook order by construction. The richer-readout ask: **does adding cells (IC, VD,
AB) and/or intracellular membrane-potential traces enlarge the node/shuffle space
enough to make the real connectome separate from the shuffle null?**

## 2. What we actually hold (feasibility inspection)

Source: `data/raw/stg_pyloric/Schneider2024_analyzed.zip` (sha head 6a5bd7e9),
Zenodo 23765467, Schneider et al. 2024 eNeuro (ENEURO.0167-24.2024), CC-BY-4.0.
Inspected the full 249-file / 8.3 MB archive:

| Asset | Content | Cells | Signal type |
|---|---|---|---|
| `spike_times_set3/` (83 `*SpikeTimes*.mat`) | spike times + extracted phases, 12 preps | **exactly 3** per file | extracellular |
| `NetworkVariability_subset_fixedFrqs_20230221.xlsx` (the frozen B3 data file) | per-prep×condition features | **3** | extracellular |
| `LP_SingleCellVariability_lowmidConc_...xlsx` | LP first-spike latencies (summary) | 1 (LP) | extracellular |
| `ExamplesInFigs.xlsx` | figure examples | — | — |

**Every `.mat` `phase_nm` field is literally `PD-extra`, `LP-extra`, `PY-extra`.**
All 83 files have `spiketime`/`c_spike`/`phase_nm` of shape (1,**3**) — histogram
`{3: 83}`, max cells across files = 3. The NetworkVariability xlsx columns are, for
PD/LP/PY only and all suffixed `_extra`: `phaseOn/phaseOff`, `latencyOn/latencyOff`,
`bDuration`, `dutyCycle`, `spkfrqPerBrst`, `spkPerBrst`.

So we DO hold **richer per-cell features** (burst duration, duty cycle, spikes/burst,
etc.) — but all of the **same 3 extracellular cells**. We hold:
- (a) **NOT** ≥4 cells — no IC, no VD, no AB. Exactly PD/LP/PY.
- (b) **NOT** intracellular membrane-potential time series — everything is `-extra`
  (extracellular nerve-recorded spike times), never Vm.
- (c) per-prep raw traces: none in the analyzed zip (spike times only).

No raw `.abf` exists under `data/raw/`, `${OBRI_DATA_DIR}/`, or `data/` (targeted
searches returned nothing — only the analyzed zip was fetched).

## 3. Why fetching the un-downloaded raw sets would NOT help

The acquisition record (`experiments/data_acquisition/acquire_queue_stg_pyloric.json`)
documents the complete Zenodo 23765467 structure. The raw sets we deliberately did
NOT fetch are:
- `..._raw_network_set1_low-mid_Figs2-4.zip` (585 MB): "72 Axon .abf, N=15 preps,
  simultaneous **lvn/pdn/pyn**"
- `..._raw_network_set2_high_Fig8.zip` (4.0 GB), `..._set3_mid-only...zip` (3.5 GB):
  additional network sets (set3 analyses already inside the analyzed zip)
- `..._raw_LP_single-neuron_Figs5-7.zip` (7.8 GB): isolated-LP intrinsic (B1-adjacent)

**lvn/pdn/pyn are extracellular motor nerves** (lateral ventricular, PD, and PY
nerves) that carry the spikes of the *same* PD/LP/PY cells. The entire Schneider 2024
deposit is **extracellular**. There is **no intracellular recording and no IC/VD/AB
cell anywhere in the record** — not in the analyzed zip, not in the GB-scale raw sets.
Fetching 585 MB–7.8 GB of raw `.abf` would add raw voltage-of-nerve traces of the same
3 cells; it would **not** add nodes to the connectome or intracellular signals, so it
**cannot** enlarge the shuffle space that the B3 null needs. This is a property of the
dataset, not of our download budget.

## 4. Decision: STOP (data-walled). B3 NEGATIVE preserved.

The richer-readout test as scoped (≥4 cells and/or intracellular traces → larger
shuffle space → does the real connectome now separate from the shuffle null?) **cannot
be run on any data we hold or can pull from this source.** Running a "richer" pilot on
the extra per-cell *features* of the same 3 cells would not address the caveat — the
shuffle space is set by the **node/edge count (3 nodes, 6 directed edges)**, which more
features of those 3 nodes do not change. No pilot was run; no manifest frozen. Per the
pre-registration and honesty constraints, we do not manufacture a result.

## 5. What would be needed, and where it might exist

To genuinely enlarge the pyloric shuffle space one needs **simultaneous recordings of
≥4–6 identified STG cells (adding IC, VD, AB/PD pair, possibly MG/LPG) and/or
intracellular membrane-potential traces** from the same preps, held out cell-wise.

- Such data are the classic Marder-lab **intracellular** STG regime (e.g. Prinz/Bucher/
  Marder simultaneous intracellular PD/LP/PY/IC/VD), but cell-resolved intracellular STG
  datasets are generally **not openly deposited** at this resolution. Likely
  **owner-gated / lab-contact** (request to the Marder lab), not a one-click open pull.
- The Schneider 2024 Zenodo record itself is closed for this purpose (extracellular,
  3 cells) — confirmed above.

Recommend **not** opening a data-acquisition request for intracellular STG now (slow,
owner-gated, uncertain), and instead advancing the queue.

## 6. Recommended next action

**Pull RECON-B2-generalize next** (the Allen Institute Synaptic Physiology isolated
2-neuron synapse track — the B2 lineage in this program, per the stg acquire-queue's
own framing of B1/B2/B3). It is open, already-scoped, and tests connectome/synapse
identifiability on a different substrate without the 3-node shuffle-space ceiling that
walls B3 here. The B3 richer-readout door is closed by the dataset; move the program
forward rather than hold it on this branch (ref: feedback_obri_continuous_replenishment).

---

*Feasibility only — no scoring performed, no pre-registration frozen, B3 NEGATIVE
unchanged. CPU-only, private, no raw data committed.*

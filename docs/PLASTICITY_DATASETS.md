# Long-Term Plasticity Validation Datasets — public inventory

**Document type:** Research inventory / dataset specification · **Track:** B (Cellular fidelity)
**Supports:** G-N1.4 (long-term plasticity) · experiment **EXP-P01** (frequency-dependence of
spike-timing plasticity), future EXP-N06 (LTP/LTD/STDP), retention tests
**Created:** 2026-11-07 · **Author:** OBRI (Project V) (drafted with Claude Opus 4.8)
**Status:** survey. One small digitized dataset downloaded (~0.6 KB, rodent) and extracted to
`data/raw/plasticity/measured_plasticity.json`; manifest `data-manifests/plasticity.yaml`.
Nothing else downloaded. No simulations were run.

---

## 0. Why this document exists (honesty framing)

Project V (PRD v1.3, *fidelity before performance*) must validate **long-term** plasticity —
LTP/LTD time courses, STDP induction, frequency-dependence, repeated-stimulation effects —
against real biological measurements. The prior inventory
(`docs/CHEMICAL_SYNAPSE_DATASETS.md` §4, category 5) found this the single weakest category:
**no native-human public dataset exists.** This document drills specifically into long-term
plasticity, with emphasis on the **frequency-dependence** data EXP-P01 needs (its negative
result requires a real Sjöström-type pairing-frequency dataset).

**Headline findings:**
1. Public **raw time-series** of LTP/LTD/STDP induction are essentially absent from the major
   NWB repositories (DANDI returns **0** hits for STDP/LTP/LTD; see §1). What exists is almost
   entirely **rodent**, and usually as **summary statistics** (Δweight vs condition), not sweeps.
2. The strongest cleanly-usable frequency-dependence target is **Sjöström et al. 2001**
   (rat V1 L5 pairing-frequency data). Raw sweeps are not public, but the **measured
   summary points are digitized and redistributable** — downloaded and extracted here.
3. **No native-human** long-term-plasticity dataset was found. The only human in-vivo
   plasticity signals are **paired-associative-stimulation (PAS) TMS** studies (MEP/corticospinal
   excitability — a systems-level proxy, not synaptic EPSP), and the hiPSC **assembloid** model
   (human genotype, organoid, not native tissue). Both stay `INFERRED` for human synapses.

---

## 1. Repositories surveyed

| Repository | Searched for | Result for long-term plasticity induction |
|---|---|---|
| **DANDI Archive** (`api.dandiarchive.org`) | STDP, LTP, LTD, "paired pulse", "spike timing", plasticity | **0 hits** for STDP/LTP/LTD. "plasticity" (24) and "spike timing" (13) hits are all in-vivo behavioral/network recordings, not synaptic induction. Closest: 000399 (mouse in-vivo BTSP, all-optical), 001171 (mouse homeostatic/whisker-deprivation). No slice LTP/LTD/STDP pairing dataset. |
| **Zenodo** | STDP/plasticity data | Scattered per-paper supplements (mostly rodent patch-clamp, e.g. inhibitory-LTP supplements); no canonical multi-condition human set. Relevance search noisy. |
| **GitHub (modeling repos)** | digitized Sjöström / STDP fit data | **Hit:** `IiroAhokainen/SL-STDP` ships digitized Sjöström 2001 CSVs — the frequency-dependence data (see §2, §4). This is the acquired dataset. |
| **CRCNS.org** | hippocampal LTP/LTD, field-EPSP plasticity | Hosts rodent hippocampal plasticity datasets (e.g. place-cell-pattern-induced LTP in vitro). **Requires free registration + data-use terms.** Rodent; not fetched (account-gated). |
| **OpenSourceBrain / ModelDB** | STDP/plasticity | Predominantly **models** (Pfister–Gerstner triplet, Clopath voltage-STDP, Graupner–Brunel/Chindemi Ca-based). These are `reference_simulation`, **not** biological recordings — usable as L4 priors only. |
| **EBRAINS / Human Brain Project** | human STDP / plasticity | Human **morphology / ephys-model** resources (e.g. human pyramidal 3D reconstructions); **no** native-human paired LTP/LTD/STDP recording dataset surfaced. Marked uncertain, not asserted. |
| **OpenNeuro** | — | Human MRI/MEG/EEG focus; not a cellular-plasticity source. No candidate. |

---

## 2. Candidate datasets (summary table)

| Dataset | Organism / prep | What it measures | Format | Approx size | Access terms | Workstream-B use |
|---|---|---|---|---|---|---|
| **Sjöström et al. 2001** (via SL-STDP repo CSVs) | **Rat** V1 **L5 pyramidal** paired, acute slice | LTP/LTD magnitude (ΔEPSP) vs **pairing frequency × spike timing**; and vs Poisson firing rate | **Digitized summary** (mean±SEM points) CSV | ~0.6 KB | SL-STDP repo **Apache-2.0**; cite orig Neuron paper | **PRIMARY for EXP-P01** (frequency-dependence); STDP-window-vs-frequency; BCM-like rate dependence. **DOWNLOADED + extracted.** |
| **Human thalamocortical assembloids** (Cell Reports 2024) | **Human hiPSC-derived** (organoid *model*, not native tissue) | LTP/LTD + STDP induction (HFS), whole-cell + 2-photon | patch `.dat` in paper supp. | — (not fetched) | journal/author terms | LTP time course / STDP — but `INFERRED` for in-vivo human (organoid). |
| **DANDI 000399** — all-optical BTSP | **Mouse**, in vivo | synaptic basis of behavioral-timescale plasticity (all-optical) | NWB (processed ~87 MB) | CC-BY-4.0, open | in-vivo plasticity time course (rodent); retention/induction proxy. |
| **CRCNS hippocampal plasticity** (e.g. place-cell-pattern LTP in vitro) | **Rodent** hippocampus, slice | field/intracellular LTP induction before/after | per-dataset (NWB/custom) | **free registration + DUA** | account-gated | LTP time course (rodent); not fetched (gated). |
| **Zenodo 3827171** — inhibitory LTP of PV interneurons | **Rodent** | LTP of inhibition, patch-clamp | paper supp. | open | rodent inhibitory LTP; secondary. |
| **DANDI 001171** — whisker-deprivation homeostatic plasticity (Fmr1 KO) | **Mouse** | cortical homeostatic plasticity in vivo | NWB | CC-BY-4.0 | homeostatic (not Hebbian LTP/LTD); tangential. |
| **Human PAS / TMS plasticity** (literature, e.g. PMC3847812) | **Human**, in vivo | STDP-*like* bidirectional change in **MEP / corticospinal excitability** | published summaries | open (papers) | **only human in-vivo** plasticity signal, but a **systems-level proxy** (not synaptic EPSP) → `INFERRED` for synapse model. |

Reference-only (NOT biological recordings — never count toward validation):
- **Pfister–Gerstner 2006** triplet STDP, **Clopath 2010** voltage-STDP, **Graupner–Brunel /
  Chindemi 2022** Ca-based rules (Zenodo 6352774). All are `reference_simulation`; several are
  *fit to* the Sjöström 2001 data below, so using the model as "validation" would be circular.

---

## 3. Per-experiment mapping (Workstream B)

### EXP-P01 — frequency-dependence of spike-timing plasticity (the negative result)
- **PRIMARY = Sjöström et al. 2001** (`data/raw/plasticity/sjostrom_regular.csv`, extracted to
  `measured_plasticity.json`). The canonical measured dataset: at **low** repetition frequency,
  timing dominates (pre→post ≈ neutral, post→pre → LTD); at **≥40 Hz**, *both* timing orders give
  robust LTP and the timing dependence collapses. **This is exactly the phenomenon EXP-P01 must
  reproduce** — a model that produces a fixed, frequency-independent STDP window will fail against
  these points, which is likely the root of the EXP-P01 negative result.
- Secondary: the **Poisson/stochastic** frequency sweep (`sjostrom_stochastic.csv`) gives the
  BCM-like rate dependence (LTD at low rate, crossover ≈35 Hz, LTP by 50 Hz).
- **Cross-species:** rodent. Any EXP-P01 pass must be logged `validated_against = biological_recording
  (rodent, INFERRED for human)`, never as human.

### STDP window / timing dependence
- Sjöström points at dt = ±10 ms across frequencies give the timing axis. A fuller ±ms window is
  not in this small set; the uncertain `Fig_7C_comb.csv` (dt −25…+25 ms) is **not** validated
  (provenance unconfirmed — see §4).

### LTP time course / induction (baseline → induction → post) & retention
- **No clean public raw time-series** found. Best rodent options: DANDI 000399 (mouse in-vivo
  BTSP), CRCNS hippocampal LTP (account-gated). Human: only PAS/TMS proxy or hiPSC assembloid —
  both `INFERRED`. The Sjöström data are **endpoint ΔEPSP**, not full time courses; they validate
  *outcome* (direction + magnitude vs protocol), not the induction trajectory.

---

## 4. Acquired dataset — provenance & extracted values

**Source file (downloaded):**
`https://github.com/IiroAhokainen/SL-STDP` (commit `99aa5577ac5ce87647ecce7ceb30d36c37b10011`,
Apache-2.0), `experimental_data/sjostrom_regular.csv` + `sjostrom_stochastic.csv`.
**Original measurement:** Sjöström PJ, Turrigiano GG, Nelson SB (2001), *Rate, timing, and
cooperativity jointly determine cortical synaptic plasticity*, **Neuron 32(6):1149-1164**,
DOI `10.1016/S0896-6273(01)00542-6`. Rat V1 layer-5 pyramidal→pyramidal pairs, acute slice,
dual whole-cell current-clamp; ΔEPSP after 60 pre/post pairings.
**Nature of values:** plot-**digitized** means ± SEM across cells (not the authors' raw tables,
not raw sweeps). Small digitization error (a few %) expected. **MEASURED (rodent) summary
statistics** — use for frequency/timing dependence; never as raw traces, never as human.

`mean_change` = fractional change in EPSP amplitude (0 = no change; +0.5 = +50% LTP; −0.3 = −30% LTD).
`dt` = t_post − t_pre (+10 = pre-before-post; −10 = post-before-pre).

**Frequency × timing (Sjöström 2001 Fig 1 — `sjostrom_regular.csv`):**

| freq (Hz) | dt +10 ms (pre→post) | dt −10 ms (post→pre) |
|---|---|---|
| 0.1 | −0.04 ± 0.05 | −0.29 ± 0.08 |
| 10  | +0.14 ± 0.10 | −0.41 ± 0.11 |
| 20  | +0.29 ± 0.14 | −0.34 ± 0.10 |
| 40  | +0.53 ± 0.11 | +0.56 ± 0.32 |
| 50  | +0.56 ± 0.26 | +0.75 ± 0.19 |

**Poisson/stochastic firing rate dependence (`sjostrom_stochastic.csv`, no fixed dt):**

| rate (Hz) | ΔEPSP |
|---|---|
| 0.14 | −0.244 ± 0.083 |
| 20   | −0.151 ± 0.041 |
| 35   | +0.035 ± 0.096 |
| 50   | +0.353 ± 0.132 |

**Uncertain (NOT extracted):** `Fig_7C_comb.csv` (same repo) uses percent-of-baseline units and
dt −25…+25 ms at 0.1/20/50 Hz; its originating figure/paper is unconfirmed from the repo alone.
Logged in `measured_plasticity.json` under `uncertain`, flagged, not used for validation.

Manifest: `data-manifests/plasticity.yaml` (loads via `projectv.provenance.Manifest.load`;
`verify_all()` passes). Raw files live under `data/raw/plasticity/` (gitignored); the measured
values above are committed here so provenance survives.

---

## 5. Human-data gap (explicit)

| Need | Native-human public data? | Status |
|---|---|---|
| STDP window (synaptic, Δw vs dt) | **No** | GAP. Rodent only (Sjöström). |
| Frequency-dependence of plasticity | **No** | GAP. Rodent only (Sjöström) — the acquired dataset. |
| LTP/LTD time course (induction → post) | **No** | GAP. Rodent (DANDI 000399 mouse; CRCNS gated); human only via PAS/TMS proxy or hiPSC assembloid. |
| Retention / repeated stimulation | **No** | GAP. No clean public dataset, any species, with raw retention traces. |

**Net:** every long-term-plasticity validation target for Project V is **cross-species (rodent)**
or a **human model/proxy** (hiPSC organoid; PAS/TMS systems-level). There is **no native-human
synaptic long-term-plasticity recording** in public repositories. Any L3/L4 plasticity parameter
fit or EXP-P01/EXP-N06 pass must be logged `INFERRED` (rodent / hiPSC-model / TMS-proxy origin),
and the scorecard banner must state that **no native-human long-term-plasticity biological
validation has been achieved.** Acquiring one would require either (a) a collaborator's
unpublished human slice LTP/STDP recordings, or (b) extracting human PAS/TMS plasticity curves
and accepting them explicitly as a systems-level proxy, not a synaptic measurement.

**Access notes.** SL-STDP CSVs: Apache-2.0, trivially downloadable (done). DANDI sets: CC-BY-4.0,
open. CRCNS: free account + per-dataset DUA (not fetched). hiPSC assembloid data: journal supp.,
verify terms. PAS/TMS: published summaries only. No large download performed (total ~0.6 KB).

---

## 6. Sources

- Sjöström, Turrigiano & Nelson 2001, *Neuron* 32:1149-1164 — DOI 10.1016/S0896-6273(01)00542-6
- SL-STDP repo (digitized CSVs) — https://github.com/IiroAhokainen/SL-STDP (commit 99aa5577, Apache-2.0)
- Pfister & Gerstner 2006, *J Neurosci* 26(38):9673 (triplet STDP; fit to Sjöström) — https://www.jneurosci.org/content/26/38/9673
- Morrison, Diesmann & Gerstner 2008 review (reproduces Sjöström Fig) — https://pmc.ncbi.nlm.nih.gov/articles/PMC2799003/
- DANDI Archive API — https://api.dandiarchive.org (STDP/LTP/LTD: 0 hits; 000399 mouse BTSP; 001171 mouse homeostatic)
- CRCNS.org — https://crcns.org (rodent hippocampal plasticity, account-gated)
- EBRAINS / HBP — https://ebrains.eu (human morphology/model; no native-human plasticity recording found)
- Human PAS/TMS plasticity (proxy) — https://pmc.ncbi.nlm.nih.gov/articles/PMC3847812/
- Prior inventory — `docs/CHEMICAL_SYNAPSE_DATASETS.md` §4 (category 5)

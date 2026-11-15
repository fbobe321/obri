# Chemical-Synapse Validation Datasets — public inventory

**Document type:** Research inventory / dataset specification · **Track:** B (Cellular fidelity)
**Supports:** G-N1.3 (chemical signaling), G-N1.4 (plasticity) · future experiments EXP-N03 (chemical synapse), EXP-N05 (transmitter/receptor ablation), EXP-N06 (plasticity)
**Created:** 2026-11-05 · **Author:** OBRI (Project V) (drafted with Claude Opus 4.8)
**Status:** inventory only. Nothing here has been downloaded. No simulations were run.

---

## 0. Why this document exists (honesty framing)

Project V's electrical core (L1–L2) is validated against **DANDI 000023 human Patch-seq
current-clamp** voltage traces. That recording modality measures *emergent electrical
behavior* (Rin, τ_m, sag, AP waveform, f–I, adaptation) and nothing else. It is
**physically incapable** of measuring the chemical-synapse mechanisms catalogued in
`NEURON_MECHANISM_INVENTORY.md` §§4–8:

- transmitter release / release probability (§4),
- postsynaptic receptor currents — AMPA / NMDA / GABA-A / GABA-B kinetics (§5),
- intracellular Ca²⁺ dynamics (§6),
- short-term plasticity (§4, Tsodyks–Markram),
- long-term plasticity — LTP / LTD / STDP (§8),
- pharmacological agonist/antagonist responses.

To move any L3/L4 scorecard metric to `validated_against = biological_recording`, Project V
needs **different modalities**: paired (multi-)patch recordings, voltage-clamp of isolated
synaptic currents, calcium imaging with stimulation, and plasticity-induction protocols with
before/after readouts. This document inventories the public datasets that *would* supply
those readouts, and — per the G-N1 risk register ("cross-species priors smuggled in as human
fact") — flags explicitly where only **rodent / non-human / hiPSC-model** data exist, which
**downgrades** human-specific certainty to `INFERRED`.

**Headline finding:** human chemical-synapse data are scarce. Exactly one strong public
dataset carries native **human** synaptic physiology (Allen, human MTG), and it covers only
categories 1 and 4 (paired EPSP/IPSP + short-term plasticity). Categories 2, 3, 5 and 6 have
**no good public human dataset**; the best available are rodent, non-human-primate, or
hiPSC-derived human *model* systems. See §4.

---

## 1. The six target categories

| # | Category | Required modality | Mechanism inventory ref |
|---|---|---|---|
| 1 | Synaptic transmitter release / paired EPSP–IPSP | Pre+post simultaneous patch (multipatch) | §4 release, §5 AMPA/GABA-A |
| 2 | Postsynaptic receptor responses | Voltage-clamp of pharmacologically isolated AMPA/NMDA/GABA currents | §5 |
| 3 | Intracellular Ca²⁺ dynamics | Ca imaging (2-photon / spine) with stimulation | §6 |
| 4 | Short-term plasticity | Paired-pulse + train stimulation, PPR/depression | §4 (Tsodyks–Markram) |
| 5 | Long-term plasticity | LTP/LTD/STDP induction, before/after | §8 |
| 6 | Pharmacological intervention | Agonist/antagonist wash-in | §5, §7 |

---

## 2. Candidate datasets (summary table)

| Dataset | Organism | Measures (cat.) | Access | Agreement? | Notes |
|---|---|---|---|---|---|
| **Allen Synaptic Physiology** (aisynphys) | Mouse V1 **+ human MTG** | 1, 4 (and kinetics for 2) | `s3://allen-synphys` (us-west-2); `aisynphys` Python pkg; SQLite | No DUA; Allen Terms of Use + citation policy | Strongest. ~175 GB full DB; `small`/`medium` subsets. Human = 330 chemical connections; mouse ≈1800 chem + 180 electrical from ~23k probed pairs. Standardized STP train protocols. |
| **DANDI 000223** — paired spine Ca imaging + extracellular | Rat (*R. norvegicus*) | 1, 3 | DANDI public; NWB; S3 | No (CC-BY-4.0) | ~84 GB. Two-photon spine Ca + large-scale spiking; infers monosynaptic connections. Rodent → downgrades human certainty. |
| **DANDI 000336** — Allen OpenScope Dendritic Coupling | Mouse | 3 | DANDI public; NWB | No (CC-BY-4.0) | ~42 TB (remote/ROI access only). Two-photon dendritic Ca imaging. Rodent, in vivo. |
| **DANDI 000399** — all-optical BTSP | Mouse | 3, 5 | DANDI public; NWB | No (CC-BY-4.0) | Small (~87 MB processed). All-optical physiology resolving a *synaptic basis for behavioral-timescale plasticity* (in-vivo plasticity). Rodent. |
| **DANDI 001510** — SuM whole-cell patch + imaging | Mouse | 2, 6 (partial) | DANDI public; NWB | No (CC-BY-4.0) | ~24 GB. Contains **voltage-clamp** + current-clamp + 1-photon — closest public source of isolated-current voltage-clamp traces. Rodent, subcortical (supramammillary). |
| **DANDI 001036** — Tonic GABA transmission (SNr) | Unverified (likely rodent) | 2, 6 | DANDI draft | No (CC-BY-4.0) | Draft metadata empty (0 bytes, no species/technique) — **uncertain**; title implies GABA pharmacology (tonic current, likely antagonist wash). Verify before use. |
| **Human thalamocortical assembloids** (Cell Reports 2024) | **Human hiPSC-derived** (model, not native tissue) | 1, 4, 5 | Paper + supplementary; patch-clamp `.dat` | Check journal terms | LTP/LTD + STDP induction (HFS; 92.9% of cells potentiated/depressed) with whole-cell patch + 2-photon. Human *genotype* but an organoid model — NOT native human cortex; treat as `INFERRED` for in-vivo human. |
| **Zenodo 3827171** — LTP of PV-interneuron inhibition | Rodent | 5 | Zenodo; patch-clamp data | No (open) | Example published-paper plasticity supplement (inhibitory LTP). Rodent. |

Reference-only (NOT biological recordings — do not count toward validation):
- **Zenodo 6352774** — Chindemi et al. 2022 calcium-based plasticity model (Blue Brain). This is a `reference_simulation` artifact; usable as an L4 prior, never as `biological_recording`.

---

## 3. Per-category mapping — what to use for EXP-N03 / N05 / N06

### EXP-N03 — chemical synapse (release → postsynaptic current)
- **Category 1 (release / paired EPSP–IPSP):** PRIMARY = **Allen Synaptic Physiology**
  (human MTG + mouse V1; the only native-human option). Secondary = DANDI 000223 (rat,
  monosynaptic from paired spine Ca).
- **Category 2 (receptor currents):** weak. Best public = **DANDI 001510** (mouse
  voltage-clamp). Isolated human AMPA/NMDA/GABA kinetics via voltage-clamp are **not
  publicly available** — fall back to `INFERRED` published kinetics (ModelDB / Channelpedia),
  logged as cross-species prior.
- Honesty: Allen gives synaptic **strength + kinetics (latency, rise/decay)** but not
  pharmacologically isolated receptor components; receptor-level isolation stays `INFERRED`.

### EXP-N05 — transmitter / receptor ablation (pharmacology)
- **Category 6 (agonist/antagonist wash-in):** the weakest category. Candidate =
  **DANDI 001036** (tonic GABA, antagonist wash implied — *unverified, likely rodent*). No
  confirmed public **human** receptor-pharmacology wash-in dataset found. EXP-N05 ablations
  will mostly be validated *in silico* against literature IC50/kinetics (`INFERRED`), not a
  biological recording, unless a specific wash-in dataset is located.
- Supporting: DANDI 001510 voltage-clamp (mouse) can anchor the receptor current an ablation
  removes.

### EXP-N06 — plasticity (LTP/LTD/STDP, short-term)
- **Category 4 (short-term plasticity):** PRIMARY = **Allen Synaptic Physiology** —
  standardized paired-pulse + train protocols, with human MTG pairs. Strongest validation
  target in this whole inventory alongside category 1.
- **Category 5 (long-term plasticity):** no native-human public dataset. Best options:
  **human thalamocortical assembloids** (hiPSC model — human genotype, LTP/LTD + STDP,
  but an organoid, `INFERRED` for in-vivo human); **DANDI 000399** (mouse in-vivo BTSP);
  rodent supplements (Zenodo 3827171). The Graupner–Brunel / Chindemi Ca-based rules
  (`reference_simulation`) ride the L3 Ca signal and are fit against rodent LTP/LTD curves.
- **Category 3 (Ca²⁺, the L4 prerequisite):** DANDI 000223 (rat spine Ca), 000336 (mouse
  dendritic 2P), 000399 (mouse). All rodent → human Ca microdomain behavior stays
  `Insufficiently understood` per inventory §6.

---

## 4. Gaps / human-data-scarce / access-blocked

| Category | Human public data? | Status |
|---|---|---|
| 1 — release / paired EPSP–IPSP | **Yes** (Allen human MTG, 330 connections) | Covered, but mouse-dominant; human n is small. |
| 2 — isolated receptor currents (VC) | **No** | GAP. Only rodent voltage-clamp (001510); human kinetics stay `INFERRED`. |
| 3 — intracellular Ca²⁺ | **No** (native human) | GAP. Rodent only (000223 rat, 000336/000399 mouse). |
| 4 — short-term plasticity | **Yes** (Allen human MTG trains) | Covered, mouse-dominant. |
| 5 — LTP / LTD / STDP | **No** (native human) | GAP. Only hiPSC human *model* (assembloids) + rodent. Inventory §8/§11 flags this as the riskiest cross-species transfer. |
| 6 — pharmacology wash-in | **No** (verified) | GAP. Only an unverified rodent candidate (001036). |

**Net:** of the six categories, only **1 and 4** have a credible native-human public dataset,
and both come from a single source (Allen MTG) with modest human sample sizes. Categories
**2, 3, 5, 6 have no good public human dataset** — exactly the regions the mechanism
inventory marks `Partially characterized` → `Insufficiently understood` for human. Any L3/L4
parameter fit from these sources must be logged `INFERRED` (rodent / NHP / hiPSC-model
origin), never `MEASURED`, and the scorecard banner must state that no native-human
chemical-synapse biological validation has been achieved.

**Access notes:** Allen data carry no formal data-use agreement (Allen Terms of Use +
citation policy); all listed DANDI sets are CC-BY-4.0 and openly downloadable; the hiPSC
assembloid data live in paper supplementary material (verify journal/author terms). Large
sets (000336 ~42 TB; Allen full ~175 GB) should be accessed remotely / as subsets
(`small`/`medium` Allen DB, ROI-only NWB streaming) — do not bulk-download.

**To verify later (not confirmed here):** EBRAINS / Human Brain Project human synaptic-
physiology holdings (searches surfaced mostly morphology/ephys-model resources, not a
paired-recording chemical-synapse dataset); CRCNS and OpenSourceBrain were not found to host
a native-human chemical-synapse dataset beyond models. Marked uncertain rather than asserted.

---

## 5. Sources

- Allen Synaptic Physiology portal — https://brain-map.org/connectivity/synaptic-physiology
- aisynphys docs — https://aisynphys.readthedocs.io/en/current-release/introduction.html
- AWS open-data registry (allen-synphys, `s3://allen-synphys`, us-west-2) — https://github.com/awslabs/open-data-registry/blob/main/datasets/allen-synphys.yaml
- Campagnola et al. 2021, *Connectivity and Synaptic Physiology in Mouse and Human Cortex* (bioRxiv) — https://www.biorxiv.org/content/10.1101/2021.03.31.437553v1.full
- DANDI 000223 — https://dandiarchive.org/dandiset/000223
- DANDI 000336 — https://dandiarchive.org/dandiset/000336
- DANDI 000399 — https://dandiarchive.org/dandiset/000399
- DANDI 001510 — https://dandiarchive.org/dandiset/001510
- DANDI 001036 — https://dandiarchive.org/dandiset/001036
- Human thalamocortical assembloids (Cell Reports 2024) — https://www.cell.com/cell-reports/pdf/S2211-1247(24)00832-5.pdf
- Zenodo 3827171 (inhibitory LTP) — https://zenodo.org/records/3827171
- Zenodo 6352774 (Chindemi 2022 Ca plasticity model, reference only) — https://zenodo.org/records/6352774

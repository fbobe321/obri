# Project V — Living Bibliography (PRD section 14, FR-11)

Primary sources for the G0 "Foundation" gate. Each entry: citation, direct
link(s), and how it is used in Project V. Keep this current; add a line to
`docs/DECISION_LOG.md` when a source changes strategy.

> Link URLs below are recorded as described in the PRD. Verify each before
> relying on it — treat an unreachable link as "unverified", not as absent.

1. **Sandberg & Bostrom (2008)** — *Whole Brain Emulation: A Roadmap.*
   Oxford research archive (Future of Humanity Institute technical report).
   Use: framing of evidence layers and feasibility criteria (G8).

2. **Shiu et al. (2024)** — *A Drosophila computational brain model reveals
   sensorimotor processing.* Nature.
   - Paper: Nature 2024.
   - Model source code: public GitHub (`shiu_drosophila_model`).
   Use: scientific reference implementation for G1 reproduction (V-001).

3. **Eon Systems (2026)** — *How the Eon Team Produced a Virtual Embodied Fly.*
   - Technical explanation (blog/report).
   - Eon fly-brain repository: public GitHub (`eon_fly_brain_code`).
   Use: parity/performance reference and MuJoCo embodiment integration (V-002).

4. **FlyWire** — FAFB v783 connectivity release (Zenodo) and FlyWire Codex.
   Use: primary Drosophila connectome graph import (FR-01, V-018).

5. **Janelia MaleCNS** — official dataset downloads (weights ~1.1 GB; synapse
   points ~12.7 GB; partners ~6.8 GB).
   Use: second connectome for cross-individual reproducibility (V-019).

6. **FlyGym / NeuroMechFly** — EPFL physics-based virtual fly platform.
   Use: embodiment environment for the closed loop (G2, V-002/V-003).

7. **Shapson-Coe et al. (2024)** — *A connectomic study of a petascale fragment
   of human cerebral cortex.* (Harvard/Google H01, ~1.4 PB.)
   - Research paper.
   - Google H01 dataset explorer.
   Use: human microcircuit ROI source (G6, V-014/V-015); remote ROI only.

8. **Carboncopies Foundation** — Whole-Brain Emulation Roadmap.
   Use: complementary roadmap and terminology for evidence levels.

## Track D — living neural data sources (added 2026-11-05)

9. **DANDI 000023** — *Patch-seq recordings from human cortex* (June 2020),
   v0.210914.1900, CC-BY-4.0. Human intracellular electrophysiology (318 NWB).
   <https://dandiarchive.org/dandiset/000023>. Use: EXP-D05 human-neuron twin.

10. **Natural Scenes Dataset (NSD)** — Allen, E.J. et al., *A massive 7T fMRI
    dataset to bridge cognitive neuroscience and AI*, Nature Neuroscience (2021).
    <https://naturalscenesdataset.org>. **Requires Data Access Agreement.**
    Use: EXP-D01/D02 repeated-observation + personalized prediction.

11. **OpenNeuro ds000117** — multi-subject, multimodal MEG+EEG / fMRI
    face-recognition (Wakeman & Henson 2015), CC0, v2.0.0.
    <https://openneuro.org/datasets/ds000117>. Use: EXP-D03/D04 multimodal.

12. **Allen Brain Observatory** — mouse Neuropixels + two-photon calcium (AWS
    Open Data). <https://registry.opendata.aws/allen-brain-observatory/>.
    Use: EXP-D07 living-circuit (mouse, not human).

## Neuron-engine chemical-synapse sources (PRD v1.2, added 2026-11-05)

13. **Allen Institute Synaptic Physiology** (aisynphys) — mouse V1 + **human MTG**
    multipatch; synaptic connectivity, strength, kinetics, short-term plasticity.
    The only native-human chemical-synapse source. `s3://allen-synphys`.
    Full inventory: `docs/CHEMICAL_SYNAPSE_DATASETS.md`.
14. **DANDI 000223 / 001510 / 000399 / 000336** — rodent paired-recording, Ca
    imaging, voltage-clamp, all-optical plasticity (CC-BY-4.0; INFERRED for human).
15. Human thalamocortical assembloids (Cell Reports 2024) — hiPSC-derived human
    *model* LTP/LTD/STDP (organoid ⇒ INFERRED for in-vivo human).

## Source inventory status (G0 exit tracking)

| Source key | Cataloged | Locally acquired | Verified (sha256) |
|---|---|---|---|
| shiu_drosophila_model | yes | yes (external/, pinned 91bdd1e) | n/a (git SHA) |
| eon_fly_brain_code | yes | no | no |
| flywire_fafb_v783 | yes | no | no |
| malecns_v1_weights | yes | no | no |
| flygym_2x | yes | no | no |
| h01_human_cortex | yes | n/a (remote ROI only) | n/a |

G0 exit criterion: all primary sources cataloged (above) **and** the
installation script runs (`scripts/install.sh`; verified by `scripts/g0_check.py`).

## Biological references cited in the technical report (v2.x)

> **Pre-release note:** these strings are internally consistent with the committed research
> docs (FLY_PLASTICITY_DATA.md, CX_DATA_DISCOVERY.md, the scoreboard). The exact
> PMID/DOI/volume strings MUST be externally verified against the journals before any public
> release (flagged by REPORT_REVIEW_v2.md §7).

| key | citation (verify before release) |
|---|---|
| davidson2023 | Davidson, Kaushik & Hige 2023, *eNeuro* 10(11), ENEURO.0275-23.2023 (PMC10616905) — dopamine-dependent bouton-level MB plasticity |
| stahl2022 | Stahl et al. 2022, *eLife* 11:e76712 (PMID 35285796; PMC8956283) — compartment-graded presynaptic MB plasticity; Dryad doi:10.5061/dryad.dfn2z353h (verified NOT public) |
| handler2019 | Handler et al. 2019, *Cell* 178(1):60–75 (PMID 31230716) — DopR1/DopR2 timing-dependent plasticity; Lead Contact V. Ruta |
| yamada2024 | Yamada, Davidson & Hige 2024, *J Physiol* (doi 10.1113/JP285745; PMID 38488688) — cAMP/cGMP bidirectional KC→MBON LTP/LTD |
| fisher_wilson2019 | Fisher, Lu, D'Alessandro & Wilson 2019, *Nature* 576:121–125 (doi 10.1038/s41586-019-1772-4) — experience remaps visual input to the heading-direction network |
| dandi_000289 | DANDI:000289 (Basnak & Wilson, CC-BY) — whole-brain EPG calcium under cues of varying reliability |
| dandi_functional | DANDI:000023 (human Patch-seq), 001850 / 001336 (human organoid), 000727 (fly walking), 001869 (fly loom) |

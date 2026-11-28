# Longitudinal Same-Individual Neural Data Scout (2026-11-27)

**EXP-RECON-01 Workstream A (continuous data acquisition), director's targeted ask.** CPU + light
network only; discovery + metadata + §A3 gate; no bulk download, no GPU. Companion docs:
`EXP-RECON-01_CHARTER.md`, `RECON_SCOREBOARD.md` (R4 result + R5/R6), `DATA_INVENTORY_2026-11-27.md`,
`MANYSYN_SCOUT_2026-11-27.md`.

## The question this scout serves
R4 returned a **scoped negative**: on single-session DANDI:001075 the connectome-constrained LDS could
not extract an individual-specific advantage — but the director's binding qualification is that this does
**not** prove there is no individual signal, because single-session data **cannot separate persistent
individual biology from in-session brain state**. The measurement that *would* resolve it (RECON_SCOREBOARD
R6(a)): **longitudinal recordings of the SAME individual neurons / SAME animal ACROSS TIME and changing
states.** This scout searches for that data, prioritizing *C. elegans*, then any species that provides a
real testbed for "do stable individual-specific properties of a nervous system exist across time/state?"

**Load-bearing distinction enforced throughout (director):** a *long continuous single session* (even one
that crosses behavioral states within the session) is **NOT** the same as *multi-session same-animal
across time/days/states*. Only the latter separates persistent individual biology from within-session
state. Every candidate is marked for which it is.

---

## Repositories searched
DANDI (C. elegans set + mammalian longitudinal), OpenNeuro, Zenodo/Figshare/Dryad, WormWideWeb /
OpenWorm / Flavell lab, Allen Brain Observatory (Visual Behavior & Visual Coding 2P), and the published
*C. elegans* whole-brain imaging literature (Kato, Nguyen/Leifer, Venkatachalam, Flavell/Atanas, Yemini
NeuroPAL, aging/WorMotel). Metadata/landing-page only; no bulk bytes fetched.

## Ranked candidate table

| # | Candidate | Species | Same animal **across time/sessions**? | Identified neurons? | Scale | License | Held / dup? | Power to resolve "stable individual properties across time/state" |
|---|---|---|---|---|---|---|---|---|
| **1** | **Allen Visual Behavior 2P** (Brain Observatory) | mouse | **YES — same neurons tracked across multiple DAYS and states** (familiar/novel, active/passive; 1 session/day/mouse) | **YES** (`cell_specimen_id` matched across sessions via `ophys_cells_table`) | 107 mice, 703 ophys sessions, 326 FOVs, **50,476 matched cortical neurons** | Allen ToU (free research, attribution) + AWS open-data S3 | **cross-session MATCHING METADATA + some per-exp traces ALREADY HELD** (see §Held) → low acquisition novelty | **Highest** — the one dataset here that tracks *named* single neurons in the *same* animal across days AND states |
| 2 | **Mouse stress — Zenodo 24453223** ("Cortical microcircuits… stress-induced behavioral persistence") | mouse | **YES — same animal across STATES** (13 mice × pre-stress / post-stress / drug-rescue sessions) | **NO** (population dF/F CSVs; cells not matched across sessions) | 13 stress animals (+35 interneuron-type animals); 325 CSV | CC-BY-4.0 | **NOT held; not dup** | Medium — same-*animal* across states, but population-level (no persistent single-neuron identity) |
| 3 | **DANDI:002047** (hippocampus, open field) | mouse | **YES — longitudinal, 64 sessions / 16 mice** (verification-pending on single-cell matching) | likely (cell registration typical; unverified this pass) | 16 mice, 64 sessions | open (DANDI, CC-BY typ.) | NOT held | Medium — longitudinal same-animal; relevance is hippocampal/spatial, not identified-circuit |
| 4 | **Atanas/Flavell — DANDI:000776 (SF) / 000565 (SK1)** + Zenodo 8150515 + wormwideweb.org | **C. elegans** | **NO — long SINGLE session per worm** (freely moving, ~1.67 Hz; within-session roam/dwell state transitions only) | **YES** (NeuroPAL; ROI IDs) | 000776 = 38 worms (~1 TB); 80 sessions total across releases | CC-BY-4.0 | **partly held** (`flavell776`: 6-worm derived npz) | **Does NOT meet the ask** — single-session; captures state *within* a session, not individual stability *across* time. Full 1 TB out of scope + redundant with held subset |
| — | **(honest negative)** multi-session same-individual **whole-brain** *C. elegans* | C. elegans | — | — | — | — | — | **No such open dataset found** (see below) |

### C. elegans — the targeted-ask result is a scoped NEGATIVE
Within the repositories searched, **no openly available dataset images the SAME *C. elegans* across
multiple separate sessions/days at whole-brain resolution with neuron identities.** Specifically:
- **Kato 2015, Nguyen/Leifer, Venkatachalam, Flavell/Atanas 2023 (000776/000565):** each animal is a
  **single continuous recording bout** (immobilized or freely-moving). Atanas crosses behavioral states
  *within* one session — valuable, but it is exactly the "long single session" the director separates from
  multi-session-across-time. It cannot, by construction, dissociate persistent individual biology from
  in-session state (the same confound that produced the R4 scoped negative on 001075).
- **Longitudinal *C. elegans* that exists is behavior-only:** WorMotel / microfabricated-device aging
  studies track up to 240 identified animals for 60+ days — but **behavior, not whole-brain neural
  activity**. No whole-brain neural longitudinal worm dataset is public.
- Repeated short whole-brain sessions over days are *technically* feasible (noted in the literature) but
  **no one has released such a dataset.** This is a genuine gap in the open landscape, not an OBRI
  acquisition failure.

**Scope of this negative (per director — do not over-claim):** bounded to DANDI, OpenNeuro,
Zenodo/Figshare/Dryad, WormWideWeb/OpenWorm, Allen, and the whole-brain worm literature as of
2026-11-27. It is NOT a claim that no such data could be generated or that a lab holds none privately.

### Already held (dedup, load-bearing)
`.research_data/allen_vb2p_meta/` already contains the **cross-session cell-matching structure**:
`ophys_cells_table.csv` (4.3 MB — `cell_specimen_id × cell_roi_id × ophys_experiment_id`, i.e. which named
neuron appears in which session), plus `ophys_experiment_table`, `ophys_session_table`,
`behavior_session_table`. `.research_data/indiv_func_data/` holds per-experiment `exp_*.npz` dF/F extracts,
and `experiments/EXP-MAMM-NEURON01/` has AllenSDK installed. **We already possess the matching metadata and
a trace sample of the single best longitudinal same-neuron-across-days-and-states dataset in the landscape.**
(Note: a prior OBRI individual-function line on Allen VB / Flavell data hit a *no-signal / low-rank trap* —
itself an informative prior for how hard the individual-stability signal is to extract.)

---

## §A3 lightweight gate — applied to #1 (Allen Visual Behavior 2P)

- **Source (verified):** Allen Brain Observatory Visual Behavior — Optical Physiology. Portal
  `portal.brain-map.org/explore/circuits/visual-behavior-2p`; AllenSDK `VisualBehaviorOphysProjectCache`;
  open-data S3 `visual-behavior-ophys-data.s3-us-west-2.amazonaws.com` (per-experiment NWB:
  `.../behavior_ophys_experiments/behavior_ophys_experiment_<id>.nwb`).
- **Accessibility:** open; AllenSDK or anonymous S3; no auth/PII (mouse). License = Allen Institute Terms
  of Use (free research/non-commercial, attribution) — same terms already accepted for held Allen assets.
- **Content vs the ask:** **PASS on substance** — the same neurons (`cell_specimen_id`) are imaged
  repeatedly across days under familiar/novel + active/passive states, i.e. *persistent identity × time ×
  state*. This is precisely the design R4/R5 flagged as missing for the worm.
- **Format:** processed NWB per experiment (baseline-corrected dF/F + detected events + behavior/stimulus);
  matching via `ophys_cells_table`.
- **Dedup:** **the cross-session matching metadata and a per-experiment trace sample are ALREADY HELD**
  (above). Only the full per-session NWB dF/F corpus is unheld.
- **Size:** matching metadata = small (held). Full NWB corpus = **large (hundreds of GB)** → a bulk fetch
  is **out of scope** for this CPU/light-network pass and largely redundant at the metadata layer.

**Gate verdict for #1: PASS on source/license/substance, but DEDUP-BLOCKED on bulk acquisition** — the
scientifically load-bearing layer (which named neuron recurs across which day/state) is already on disk.
→ **Do NOT bulk-download.** The correct next action for #1 is **analysis-first on held data**, not
acquisition. A *bounded* pilot (one experiment container's matched NWBs, ≤ a few GB, size-checked first)
is the only acquisition worth considering for #1, and only if the held `exp_*.npz` traces prove
insufficient for a same-neuron-across-days stability test.

---

## Recommendation

1. **Primary (no new bulk acquisition):** the resolving dataset for the *C. elegans* flagship **does not
   exist in the open landscape** (scoped negative above). The **best longitudinal same-neuron-across-days-
   and-states dataset that exists anywhere openly (Allen VB2P) is already substantially held** (matching
   metadata + trace sample). → **Mine the held Allen VB2P matched-cell data first** to directly ask the
   stable-individual-properties question *as a cross-species methods testbed* (does a neuron's own history
   predict its held-out future responses across days better than a population baseline — the mammalian
   analogue of the R4 test, but now with genuine across-time separation). This is analysis work for the
   reconstruction flagship, not an acquisition; flagged here because it changes the acquisition priority.

2. **Optional small NEW stage (low priority, cross-species testbed — NOT worm biology):** Zenodo
   **24453223** (candidate #2) is small (~2.1 GB CSV), CC-BY-4.0, not held, and is a clean *same-animal-
   across-states* corpus (pre/post-stress/drug). It is population-level (no single-neuron identity), so it
   tests *individual-animal* stability, not *individual-neuron* stability. A staged queue entry is provided
   (`experiments/data_acquisition/acquire_queue_longitudinal.json`) **as a recommendation, not a launch** —
   fetch only under supervisor approval, and only if the held Allen VB2P analysis (action 1) motivates a
   population-level same-animal-across-states control.

3. **C. elegans forward path (for the reconstruction flagship, not this pass):** since no open worm
   longitudinal dataset exists, the honest options are (a) treat Atanas 000776 *within-session* state
   transitions as a **partial, clearly-labeled** state-change proxy (not individual-across-time), or
   (b) record the missing measurement — out of scope for acquisition. Do **not** expand the 1 TB 000776
   full corpus: it is single-session and redundant with the held subset for this question.

**Headline for the director:** *No open longitudinal same-individual **whole-brain C. elegans** dataset
exists (scoped negative). The single best open longitudinal same-identified-neuron-across-days-and-states
dataset in any species is Allen Visual Behavior 2P — and OBRI already holds its cross-session cell-matching
metadata and a trace sample. The highest-leverage next step is therefore analysis on held data, not a new
download; the only new acquisition worth staging is a small, optional, population-level mammalian
same-animal-across-states control (Zenodo 24453223).*

---

## Honesty invariants
Calcium ≠ voltage/spikes. "Available in a repository" = IDENTIFIED, never conflated with ACQUIRED. A
long single session that crosses states is NOT multi-session-across-time. Population-level same-animal
(no tracked cells) is weaker than same-identified-neuron for the individual-properties question and is
labeled as such. This scout promotes no scientific claim; the negative is scoped to the repositories and
date searched and does not assert the landscape is exhausted beyond them.

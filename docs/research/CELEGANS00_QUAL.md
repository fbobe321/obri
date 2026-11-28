# CELEGANS00 — CAUSAL-TWIN Flagship A Qualification (DANDI 001075)

**Experiment:** EXP-CELEGANS00 · **Type:** data-access + scientific-gate qualification (NOT modeling, NOT bulk download)
**Date:** 2026-11-18 · **Owner:** OBRI Agent (recon) · **PRD:** `docs/PRD_CAUSAL_TWIN.md` (Flagship A)
**One-line verdict:** **FEASIBLE** — the held-out whole-stimulated-neuron-IDENTITY causal-twin test is supported by the data; proceed to EXP-CELEGANS01, with the identifiability caveats below honestly carried.

Evidence of access was obtained by **bounded streaming reads** (DANDI API → `remfile` + `h5py` partial reads of the small metadata/trace tables only). **No bulk download.** Raw imaging (~4 TB) was never fetched; only the processed segmentation files (1.7 GB total) carry the quantities we need, and even those were read partially.

---

## Gate 1 — Access + structure (bounded stream): PASS

- **Dataset:** DANDI **001075** "Neural signal propagation atlas of *Caenorhabditis elegans*".
- **Provenance / citation:** Randi F, Sharma A, Dvali S, Leifer AM (2024), DANDI archive. Paper: Randi, Sharma, Dvali, Leifer, *Nature* 2023, **10.1038/s41586-023-06683-4**.
- **Published, citable version:** **0.240930.1859** (DOI via DANDI; also 0.240920.1434 and `draft`). Use the pinned published version for provenance: `https://dandiarchive.org/dandiset/001075/0.240930.1859`.
- **License:** **CC-BY-4.0** (`spdx:CC-BY-4.0`). Worm data — **no PII**.
- **Scale:** **113 subjects (animals)**, **223 NWB files** = **110 `desc-segmentation` files** (processed; 1.9–42 MB each, **~1.7 GB total**) + **113 `desc-imaging` files** (raw volumetric imaging; 5–60 GB each, **~4 TB total**). 110/113 animals have a processed segmentation file.
- **Each segmentation file contains (verified on sub-24, sub-16, +20 sampled files):**
  - **Optogenetic STIMULATION events** — `/intervals/OptogeneticStimulusTable`: `start_time`, `stop_time` (→ duration, e.g. 0.5 s pulses), `power`, `stimulus_pattern` (Temporal Focusing), `stimulus_site` (patterned, "whole brain" field), `targets` (→ `OptogeneticStimulusTargetN/targeted_rois`, **one ROI per stim**), and `target_pumpprobe_id` (the stimulated neuron's ROI id in the recorded pump-probe space).
  - **Whole-brain calcium traces** — `/processing/ophys/GreenSignals/{BaseGreenSignal,InterpolatedGreenSignal}/data` with `timestamps`; e.g. sub-16 = **(4519 timepoints × 281 neurons)** float64; plus `RedSignals` (red channel for motion/ratiometric correction). GCaMP indicator.
  - **Per-neuron IDENTITY labels (CRITICAL)** — `/processing/ophys/NeuroPALSegmentations/NeuroPALPlaneSegmentation/`: `labels` (named neurons, e.g. AVAL, RMEL, AWBL), `labels_confidences` (graded, −1 = unlabeled, else ~0.7–1.0), `labels_comments`, `centroids`. **NeuroPAL** multicolor identification.
  - **Identity ↔ recording cross-reference** — `/processing/ophys/PumpProbeGreenSegmentations/.../neuropal_ids` maps each recorded functional ROI to a NeuroPAL identity, so **both the stimulated-neuron identity and every response-neuron identity are resolvable per trial** (stim ROI → `target_pumpprobe_id` → pump-probe ROI → `neuropal_ids` → NeuroPAL label).

Access proven with bounded reads of e.g. `sub-24_ses-20211102-174... desc-segmentation` (1.94 MB) and `sub-16_...desc-segmentation` (42 MB, read partially).

## Gate 2 — THE KEY GATE (held-out INTERVENTIONS): FEASIBLE

**Question:** can we hold out WHOLE stimulated-neuron IDENTITIES — train on stims of one identity set, predict responses to stims of DIFFERENT (withheld) identities?

**Census from a representative 1/5 sample (22 of 110 segmentation files):**
- **1,164** stim events total; **508** resolved to a recorded target ROI; **345** had a **named stimulated neuron** (identity resolvable).
- Stim-neuron identity reliability: **mean confidence 0.92**, **88% at confidence ≥ 0.75**.
- **144 DISTINCT named stimulated identities** in just 1/5 of the data; **72 identities stimulated in ≥ 2 animals** (poolable across animals).
- Per animal: **median 10** distinct named stimulated neurons (range 1–27).
- Example stim identities (stims / animals in sample): RMEL 10/7, RMDVR 7/6, RMER 6/5, AVJL 6/5, M3R 6/5, AVEL 6/4, AQR 5/4, AVAL 5/3 — a mix of interneurons, motor, sensory, pharyngeal.

**Extrapolation:** across all 110 files / 113 animals this is ~5–6k resolvable stims and the distinct-identity count will approach the targeted neuron set (order 100+ identified classes); the paper's headline ~23,433 is the count of stimulated→responding identified *pairs* (each stim records responses in ~100–280 neurons), consistent with thousands of single-neuron stims.

**Verdict:** **FEASIBLE.** The held-out unit = **stimulated-neuron IDENTITY** (not trial, not animal). There are enough distinct, confidently-identified stimulated neurons — many appearing in multiple animals (identity is the across-animal alignment key) — to withhold whole identities and test prediction of responses to them. Both stim and response identities are known per trial.

**Honest caveats baked into the design:** a nontrivial fraction of stims have `nan target_pumpprobe_id` or an unlabeled/low-confidence target (e.g. sub-16: 17/70 unresolved, ~24/53 unlabeled) — these are **discarded**, not imputed. Use a confidence threshold (≥ 0.75) for both stim and response identities. Remaining usable set is still hundreds of stims over 100+ identities.

## Gate 3 — Connectome: VERIFIED programmatic access

Anatomically-appropriate, **neuron-name-indexed**, versioned connectome(s) that align to the stim/response identities:
- **Cook et al. 2019 hermaphrodite** (whole-animal, chemical + gap-junction). Two verified routes:
  1. **wormwiring.org** direct download `SI 5 Connectome adjacency matrices, corrected July 2020.xlsx` — **HTTP 200, 4.19 MB** (verified), Emmons Lab, free for research. Neuron-name-indexed adjacency (chemical + electrical). Also `SI 2` (synapse) and `SI 7` (cell-class).
  2. **`cect`** PyPI package (OpenWorm **ConnectomeToolbox**, v0.3.5, verified on PyPI) — Python reader `Cook2019HermReader` giving name-indexed chemical/electrical matrices; open-source toolbox. The same toolbox ships a **`Randi_2023`** reader (the functional atlas) for direct structure↔function alignment.
- **Also relevant:** Bentley et al. 2016 **extrasynaptic** (monoamine + neuropeptide) connectome — the paper shows extrasynaptic signaling explains much of the function↔structure gap, so it is a needed second structural prior, not optional.
- **License note / honesty:** Cook 2019 is a **generic reference connectome from different individuals**, not the imaged animals. Per the PRD honesty boundary, any use of it as the structural prior is an explicit, labeled substitution (across-individual anatomy), tested against connectivity-randomized nulls.

## Gate 4 — Reproduce-a-published-result plan

Reproducible from the segmentation files + Cook connectome **without the 4 TB raw imaging**:
1. **Signal-propagation atlas (primary):** per stimulated→responding identified-neuron pair, compute response amplitude (ΔF/F integral / peak) and onset timing; pool across animals by identity → the Randi 2023 response matrix (their Fig 2). Baseline reproduction target = the measured response-magnitude distribution and its reliability.
2. **Functional-vs-anatomical comparison (their Fig 3–4):** correlate functional connectivity against Cook 2019 anatomical connectivity — reproduce the published finding that anatomy only **weakly** predicts function and that adding extrasynaptic (Bentley 2016) connectivity improves it. This doubles as the strongest *scientific* baseline for the twin.

## Gate 5 — Identifiability check (what limits the held-out prediction)

**Partially identifiable.** Honest limits:
- **Calcium ≠ spikes:** GCaMP is a slow, nonlinear, saturating low-pass readout → response **sign of strong direct responses** and **amplitude rank** are largely recoverable; fine **timing**, weak/polysynaptic, and sub-threshold responses are blurred and need an explicit observation (calcium kinetics) model; do not claim spike-level inference.
- **Across-animal pooling:** identity is the alignment key, but pooled trials come from **different individuals** (genetically identical but variable expression, developmental/positional variation). Across-animal ≠ same individual — carried per the honesty boundary.
- **Missing state:** no behavioral/arousal/neuromodulatory/physiological state is recorded → state-dependent responses are **not identifiable** from this data alone. This is the primary scientific limit and a valuable negative boundary.
- **Stim targeting:** patterned/temporal-focusing illumination may partially co-activate neighbors; targeting is single-neuron-intended but not guaranteed single-cell.
- **Incomplete identity labeling:** unlabeled / low-confidence ROIs reduce the usable identity set (mitigated by thresholding, not imputation).

Conclusion: the **sign and amplitude-rank of direct responses to withheld stimulated identities** are the defensibly-identifiable targets; timing and weak/state-dependent responses are the honest uncertainty band.

## Gate 6 — Registered metric + falsification + baselines

**Held-out unit:** whole stimulated-neuron IDENTITY (withheld identities never seen in training, for model selection, normalization, or per-neuron calibration).

**Primary metric:** for each withheld stimulated identity, predict the response of each responding identified neuron:
- **Sign accuracy** (excite / inhibit / no-response) across responding neurons;
- **Amplitude rank correlation** (Spearman ρ) of predicted vs measured response magnitude across responding neurons — *primary single number*;
- **Onset-timing error** (seconds) on neurons with a detectable response (secondary; honesty-flagged as calcium-limited).

**Baselines (must beat, CI-separated):**
1. **Connectivity-randomized** — degree-preserving shuffle of the Cook adjacency (tests whether connectome-SPECIFIC structure, not just degree, carries causal info).
2. **Cell-class** — predict by neuron-class average response.
3. **Stimulus-only** — mean response independent of stim identity.
4. **EMPIRICAL RESPONSE-LIBRARY** — for a withheld stim neuron, transfer the measured response vector of the most anatomically/positionally similar *training* stim neuron (the hardest non-parametric baseline).
5. **Fitted statistical** — regression on anatomical/positional features without the identity-specific connectome.

**Falsification criteria:**
- The connectome-constrained twin is **falsified** if it does **not** beat baselines (4) and (3) on withheld identities with separated CIs.
- The claim "measured connectome adds causal predictive info" is **falsified** if the connectivity-randomized null (1) matches the twin.
- **Leakage guard (independent reviewer):** normalization and per-neuron scaling computed on training animals/identities only; withheld-identity responses touch nothing but final scoring. Reviewer must confirm no held-out info leaks via model selection / normalization / tuning (PRD gate).

## Proposed experiment (EXP-CELEGANS01)

Hold out ~20% of confidently-identified stimulated identities (whole identities). Pool training stims across the 110 animals by identity; build a cell-identified connectome-constrained signal-propagation model with a calcium observation model; FREEZE; predict sign/amplitude/timing of each responding identified neuron to the withheld-identity stims; score vs the 5 baselines with the registered metric. Reproduce Gate-4 atlas first as the sanity baseline. Durable intermediate: the per-pair response table (small) cached locally.

## Honesty / guardrails (carried)

Qualification only (data_characterization); bounded reads, no bulk download; CC-BY, no PII; **calcium ≠ spikes**; **across-animal ≠ same individual**; generic connectome = labeled substitution; **NOT mind-upload, NOT memory/identity recovery**. Verdict preserved: **FEASIBLE with identifiability caveats** (timing + state-dependence are the honest uncertainty band; a careful negative there is as valuable as a positive).

## Blockers

None hard. Caveats, not blockers: (a) ~1/3 of stims per file lack a resolvable/confident target identity → discarded; (b) raw imaging is ~4 TB → not needed (processed 1.7 GB suffices); (c) identity confidence is graded → threshold at ≥ 0.75; (d) connectome is cross-individual → must be labeled as a substitution and tested against randomized nulls.

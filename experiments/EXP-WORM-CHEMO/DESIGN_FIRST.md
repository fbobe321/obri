# EXP-WORM-CHEMO — design-first assessment (supervisor, 2026-11-26)

**Trigger:** DANDI:000981 ("Whole-brain chemosensory responses of both C. elegans sexes") fully acquired (47 animals, 82.27 GB, all processed). Per the design-first gate (same discipline that correctly RETIRED EXP-HYDRA-INDIV), characterize the data and decide GO-TO-DESIGN vs NO-GO **before** committing fleet compute.

## What 000981 actually contains (verified from the NWBs, not metadata)
- **Identified-neuron activity:** `CalciumActivity/ActivityTraces/activity` = **186 neurons × ~4979 timepoints** per animal (≈2.85 Hz, ~29 min), each row a NeuroPAL-identified cell (`neuron` names: ASEL/ASER/ADFL/ADLL/AFD/AWA… — the known chemosensory set is present).
- **Defined stimulus battery:** `CalciumActivity/StimulusInfo` = **93 timestamped, labeled events**: ~10 distinct chemosensory stimuli each ×3 — `10mM CuSO4`, `100mM NaCl`, `450mM NaCl`, `e-2 IAA`, `e-6 IAA`, `OP50`, `1uM ascr#3`, `800mM Sorbitol`, `Fluorescein`, `Control` — interleaved with `CTX` buffer (63 washout events). Stimulus identity + concentration + onset time are known.
- **Cross-animal / cross-sex identity:** NeuroPAL `ID_labels`; a hermaphrodite (h6, 186 neurons) and a male (m1, 194) share **185 identified neurons**. 22 herm + 25 male total.

## Why this is NOT a re-run of an answered question
- **Not the amplitude marginal** (the robust cross-animal *spontaneous* amp-Spearman negative): this endpoint is **stimulus-locked evoked response** to defined chemicals.
- **Not the low-rank Flavell trap:** spontaneous whole-brain data is global-signal-dominated (geometry≈function confound). Stimulus-triggered averaging to *known* onsets isolates the evoked component, which is not the spontaneous low-rank manifold.
- **Not the SNSR optogenetic line verbatim:** SNSR-02/03 (beyond-first-hop) used DANDI:001075 **single-neuron optogenetic** perturbation. 000981 is **natural multi-neuron chemosensory drive** — a different stimulus modality. The prior beyond-first-hop negatives lower the prior on a positive but do **not** make this redundant: the question "are natural chemosensory evoked responses more structure-predictable than single-neuron optogenetic ones?" is unanswered.

## Candidate endpoint (narrow, measurable, held-out)
**Primary:** given a chemosensory stimulus, predict the **evoked response sign/amplitude of DOWNSTREAM (non-sensory) identified neurons** from connectome structure + the measured sensory first-hop, **held out across animals**, vs baselines: (a) stimulus-identity-only mean, (b) sensory-response-only (no structure), (c) matched-random wiring. GO only if structure beats (a)+(b)+(c) on held-out animals beyond first-hop.
**Secondary (novel):** **sex-dimorphism** — are male−hermaphrodite response *differences* to the same stimuli predictable from the sexually dimorphic connectome? (Characterization is novel regardless of sign.)

## Honest risks / NO-GO conditions (design-first)
1. **First-hop triviality** — sensory neurons responding to their cognate chemical is trivial (SNSR-01 pattern). Mandatory: partition sensory (first-hop) vs downstream; score **downstream only**.
2. **Prior beyond-first-hop negatives** → realistic prior is a bounded/near-null result. Pre-register that a bounded-negative is an acceptable, informative outcome (not a failure), and route it to B1 like SNSR-03.
3. **Male connectome completeness** — the sex arm needs male-specific wiring; if that wiring is too incomplete, restrict the primary endpoint to the hermaphrodite/shared connectome and treat the sex arm as exploratory-characterization only.
4. **Evoked-response reliability** — must first verify stimulus-triggered responses are reliable across the 3 repeats (SNR check) before any prediction claim; if evoked SNR is too low (buffer-dominated), NO-GO.
5. Standard invariants: calcium≠spikes; across-animal≠individual; NeuroPAL=identity-not-wiring; a structure-predicts result is correlational not causal.

## Verdict
**GO-TO-DESIGN (not GO-TO-RUN).** 000981 is a genuinely new, well-posed, owner-prioritized stimulus→response endpoint with the identity + stimulus + both-sexes structure to support it — materially different from every answered OBRI question. It is **not launch-ready**: it needs the full design pass (power/SNR pre-check → frozen held-out split → baselines → first-hop partition → termination criteria) and an independent design review before any fleet job. That design work is the next scientific pull; the reliability/SNR pre-check (risk #4) is CPU-scale and is the gating first step.

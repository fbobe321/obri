# ORI Critical Unknowns Register (seed)

The decision-support artifact. Each entry is a major UNRESOLVED question drawn
from OBRI's own documented open items (scoreboard "next"/unresolved rows, PRD
open items, data-blocked results). For each: **what we know**, **what's
blocking**, **which OBRI experiments bear on it**, **what evidence would change
it**. Faithful to docs/SCOREBOARD.md; evidence classes are not upgraded.

Generated 2026-11-18 for ORI01. This is a SEED (9 entries), not exhaustive.

---

## U1. Does a connectome causally predict responses to WITHHELD interventions in a real small nervous system?
- **What we know:** OBRI's first causal test (C. elegans, DANDI:001075) produced
  a high-quality **informative NEGATIVE**: the connectome-twin is FALSIFIED (does
  not beat a stimulus-only baseline) though the specific wiring adds a little over
  a degree-null. Response magnitude is dominated by intrinsic responsiveness +
  extrasynaptic/neuromodulatory signaling absent from a synaptic wiring diagram
  (consistent with Randi 2023).
- **What's blocking:** METHOD/DATA — no behavioural/neuromodulatory state recorded
  in 001075; a synaptic connectome omits extrasynaptic signaling; calcium != spikes.
- **Bearing experiments:** EXP-CELEGANS01 (falsified), EXP-CELEGANS00 (gate),
  EXP-FISH00 (observational same-animal zebrafish, no interventions yet).
- **What would change it:** a 2nd structural prior that carries extrasynaptic
  signaling (Bentley 2016 extrasynaptic connectome — the registered follow-up most
  likely to close the gap); or an intervention dataset with recorded state.

## U2. Does measured anatomy predict function in REAL cortex, beating competent nulls?
- **What we know:** the biological connectivity->activity test (MICrONS) is
  **DATA-BLOCKED token-free**: anon S3 Select denied, the 51 GB synapse CSV is
  unindexed by root_id, and the 190 token-free cells are too sparse to have
  connected pairs. The analysis pipelines are validated synthetically (connectome
  must beat an ADP null, not a floor).
- **What's blocking:** ACCESS — a free CAVE token (Google sign-in + ToU), an
  OWNER action, not bypassable. It scales connected pairs ~5400x to adequately
  power a real like-to-like fit + a real connectome-beats-ADP-null test.
- **Bearing experiments:** EXP-ANAT00 (access), EXP-ANAT01-ANAT02 (pipelines
  validated; real verdict blocked).
- **What would change it:** the CAVE token run → thousands of connected pairs; the
  priority-#1 question becomes answerable on biology.

## U3. Is there a recoverable molecular/structural signature of presynaptic RELEASE PROBABILITY that survives tissue preservation?
- **What we know:** this is OBRI's schema-level `critical_measurement_gap` — the
  one field structure cannot give you. Literature shows structural preservation !=
  functional-information preservation, and NO study recovers a synapse's functional
  weight from preserved tissue validated against its prior living function. BUT
  "not demonstrated" != "no signature exists": candidate Pr signatures (active-zone
  area, Caᵥ2.1/Munc13/RIM counts) are in the preservation-RETAINED class and are
  UNTESTED, not disproven. In-silico, static structure recovers the memory PATTERN
  but not its functional MAGNITUDE even with living calibration under realistic
  release variance.
- **What's blocking:** DATA/METHOD — no published pipeline has relocated a
  functionally-weight-characterised SINGLE synapse through preservation (BWSI-06
  R1, the gated crux); SDS-FRL is terminal so per-synapse co-measurement of Pr +
  postsynaptic q is an open wet-lab challenge; whether real biology sits in the
  feasible (a>=0.3, survival>=0.5) or hopeless regime is data-blocked.
- **Bearing experiments:** EXP-BWSI04 (structure insufficient), EXP-BWSI05
  (literature gap), EXP-BWSI06B (powered feasibility ceiling), EXP-BWSI03 (pre/post
  is the threshold), EXP-BWSI08 (schema gap).
- **What would change it:** the BWSI-06 living->preserved experiment measuring the
  true per-signature effect size `a` and preservation-survival `f` on paired
  synapses; or Davidson/Hige per-bouton physiology resolving EM-contacts-vs-weight.

## U4. Can an individual's LEARNED MEMORY STATE (not decoding, not identity) be recovered across sessions?
- **What we know:** a persistent, subject-SPECIFIC representation IS recoverable
  (LEARN02 subject-identifiability 6x chance; IBL01 individual-gap CI excludes 0) —
  but that is identity/decoding, NOT a stored memory. A learned-state latent from
  mesoscale resting-state dF/F is drift-confounded and HURTS prediction vs a
  no-state baseline (LEARN01/02). A decoder checkpoint never yields a biological
  synaptic weight.
- **What's blocking:** DATA — same-neuron chronic tracking is data-blocked on IBL
  (acute recordings); mesoscale is region-level not single-neuron; the across-day
  learning signal is not separable from UV-isosbestic drift; motor-skill != declarative.
- **Bearing experiments:** EXP-LEARN01, EXP-LEARN02 (negatives), EXP-IBL01,
  EXP-NL01-NL02-NL03, EXP-CHKPT-REAL (decoder != synapse).
- **What would change it:** chronic same-neuron longitudinal data (BCI/BrainGate or
  chronic imaging) + a task where the learning-specific component separates from
  drift (regress UV trajectory out; more subjects x task-days).

## U5. Does the SPECIFIC wiring EVER confer predictive value over a competent generic matched-class model (axis C)?
- **What we know:** axis-C tally is **8 SUPPORTS, 0 COUNTERS** — competent generics
  tie the real wiring on every tested fly phenomenon; circuits beat scrambles (A/B)
  but lose to competent generics (C). This is a synthetic-heavy fly hypothesis, NOT
  a law. The untested regime: a task where the TARGET DIVERGES from the cue (path
  integration), where specific wiring might finally matter.
- **What's blocking:** DATA/METHOD — the divergent-target regime is data-blocked in
  public recordings; the synthetic "faithful" compass is near-identity-to-cue which
  structurally favors generic baselines.
- **Bearing experiments:** EXP-PL18, EXP-CHKPT01/03 (axis-C ties), EXP-SYNTH-EPG3
  (generic integrator beats connectome), EXP-NEWDATA01/02 (lose to cue).
- **What would change it:** a biological path-integration dataset (target diverges
  from any instantaneous cue) with the ER receptive fields needed to drive it.

## U6. Can a human intracortical BCI decoder be stabilized across sessions (the human flagship)?
- **What we know:** on NHP data, cross-day drift is in the latent MAP not the
  output; unsupervised alignment fixes adjacent days and ~30s supervised
  recalibration recovers 76% of ceiling week-apart (NL04). On human ECoG the frozen
  decoder does not transfer zero-shot, but that test is underpowered (AJILE12).
- **What's blocking:** ACCESS — BrainGate (CC0, 729 sessions, 9 participants,
  genuinely multi-day human intracortical) is behind a website-session download
  gate (one-step OWNER fetch, not a DUA). CRCNS is account+DUA gated.
- **Bearing experiments:** EXP-NL04 (NHP method), EXP-AJILE12 (human ECoG, underpowered),
  EXP-HBCI00 (access), EXP-NL-AUDIT (alignment methods).
- **What would change it:** the owner fetching BrainGate → run NL02/NL03/NL04 on
  human intracortical multi-day data.

## U7. Is the EM-contact count a valid proxy for functional synaptic WEIGHT?
- **What we know:** OBRI enforces "EM contacts != functional weight" everywhere.
  The same uncalibrated contact count sets both the readout w0 and the Ca sign
  proxy, which is the ROOT of the BV01 Stahl-gradient failure (PL13/PL14) — a
  modeling conflation, not missing physiology.
- **What's blocking:** DATA — Davidson/Hige PAIRED per-bouton physiology (release/Ca
  sign-magnitude AND KC->MBON weight on the same boutons) is summary-level / raw
  data is request-only; Stahl raw is Dryad-non-public.
- **Bearing experiments:** EXP-BV01 (negative), EXP-PL03/PL09 (summary), EXP-BWSI03
  (pre/post threshold), the PL14/PL16/PL17 data-request specs.
- **What would change it:** the Davidson/Hige per-bouton paired dataset (pre-registered
  partial-Spearman adjudication, N>=263 boutons).

## U8. What is the biological held-out-activity prediction ceiling for the fly central complex?
- **What we know:** connectome-drive models lose to a trivial raw-cue / low-pass-cue
  baseline on real EPG data (NEWDATA01/02); the across-fly test is biologically
  ill-posed because ER->EPG input mapping is LEARNED/plastic per fly.
- **What's blocking:** DATA — ER receptive fields are non-public (request-only); the
  learned ER->EPG mapping (NEWDATA01 resolution) is needed; public voxel calcium has
  no reproducible evoked signal (FLY08d/FLY10).
- **Bearing experiments:** EXP-NEWDATA01, EXP-NEWDATA02, EXP-FLY12 (sensory-entry positive).
- **What would change it:** ER receptive-field measurements + a stimulus-locked,
  ROI-extracted, higher-SNR evoked recording.

## U9. What is the single most important experiment OBRI has NOT yet performed?
- **What we know (decision synthesis):** the highest-leverage unblocks are all
  OWNER actions on ALREADY-IDENTIFIED datasets: (a) the **CAVE token** (U2) —
  unblocks the priority-#1 real-cortex connectivity->activity test; (b) the
  **BrainGate fetch** (U6) — unblocks the human cross-session flagship; (c) the
  **Bentley extrasynaptic connectome** (U1) — the registered attempt to close the
  C. elegans causal gap; (d) the **Davidson/Hige per-bouton** request (U7) — the
  single datum that adjudicates the release/weight conflation underlying several
  negatives.
- **What's blocking:** these are access/correspondence actions (owner-gated), not
  compute. Expected-uncertainty-reduction ranking, not agent utilization, should
  drive the choice.
- **Bearing experiments:** the four access rows above plus their validated pipelines.
- **What would change it:** completion of any one owner unblock converts a
  data-blocked pipeline into a biological verdict.

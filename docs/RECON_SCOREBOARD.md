# OBRI Reconstruction Scoreboard — authoritative capability board

**WP-G deliverable. The single authoritative ladder of demonstrated reconstruction capability on REAL
biological data.** Grounded only in committed evidence (commit hashes cited). A simulation-only result
MUST NEVER appear here as a validated biological reconstruction. These are **research capabilities**, not
consciousness/identity/"uploading" claims — no row asserts recovery of a specimen's selfhood.

> **SYNC NOTICE (binding):** this board is one of three synchronized artifacts
> (`RECON_SCOREBOARD.md` · `DATA_SUFFICIENCY_MATRIX_2026-11-28.md` · `ORKB_SYNC_2026-11-28.md`).
> **Status 2026-11-28: overnight campaign (WP-F/G) COMPLETE** — all protected runs landed and are reviewed.
> No result below is pre-judged; each cell carries a committed hash + a review verdict.

Updated: 2026-11-28 (final). Provenance tags: **[measured]** held biological data · **[modeled]** model fit ·
**[inferred]** derived quantity · **[reviewed]** passed independent review.

---

## Capability ladder (R0–R5)

| Level | Biological target | Dataset | Best tested model | Strongest baseline | Held-out performance (CI) | Review verdict | Missing measurements | Current next action |
|---|---|---|---|---|---|---|---|---|
| **R0** baseline-reproducibility | Whole-brain latent dynamics, held-neuron masked reconstruction (*C. elegans*) | DANDI:001075 (Randi/Leifer) via shipped Creamer–Leifer–Pillow models [measured+modeled] | Connectome-constrained latent LDS (Creamer 2024, reproduced) | Shuffled-connectome / fully-connected LDS | STAM rel-corr **0.81** (paper 0.92); masked held-neuron AVER **0.9203** (paper 0.92); shuffled **0.23**, fully-connected **0.69** (does not beat connectome) | **ACHIEVED (bounded)** — ceiling-def sensitive; preprint | per-edge measured weights (LDS weights are EM-fitted, NOT measured); individual-specificity 0% | hold as R0 anchor; it is identity-contaminated for R3 (fit on 001075) |
| **R1** biological neuron dynamics (predict withheld single-cell activity) | Mouse cortical neuron held-out frozen-noise **spike timing** (Γ, Δ=3 ms) | Allen Cell Types all-active confirm corpus — 30 NEW cells / 19 reliability-valid [measured+modeled] | All-active multi-compartment biophysical **model class** (Allen shipped fit) | Reduced single-compartment AdEx (long-square **refit-matched**) | **PRE-REGISTERED PRIMARY non-Htr3a n=11: ΔΓ +0.152, cell-boot 95% CI [+0.061,+0.263], 10/11**; robust to dropping dominant cell (+0.108 [+0.049,+0.175]); all-19 +0.131 [+0.074,+0.201] | **CONFIRMED — review GO-WITH-QUALIFICATION** [reviewed] (9001986/fab8b80); **now BOUNDED: PROTOCOL-SPECIFIC** (B2-generalize **DOES-NOT-GENERALIZE**, 34da21e) | individual-level params (this is model-CLASS/morphology fidelity, **individual specificity 0%**); timing-Γ only; **does not transfer cross-protocol** | superseded → R2 probes individual axis; B2-generalize bound recorded, no re-open |
| **R2** individual specificity (stable same-individual properties beyond population average) — **data-driven tuning-geometry axis** | Are HD tuning **fingerprints** individually specific and persistent enough to re-identify tracked cells across weeks, above a PD-matched, HD-shuffle-controlled floor? | DANDI:001676 (chronic 1P calcium, ADn HD cells, CellReg-tracked; **3 subjects / fresh out-of-sample confirmation**) [measured] | Per-cell graded-amplitude + multi-feature HD-tuning fingerprint (predict-later-from-earlier) | Mismatched-cell shuffled-identity null; **PD-matched ±45° distractor**; **HD-label-shuffle artifact control** | **CONFIRMED (first-in-series):** out-of-sample on score-blind subject **sub-A0667, 3/3 cohorts clear the de-novo frozen floor at point est AND CI-lower** (folds 2.10/2.41/2.65×, z=41/55/140); HD-shuffle collapses on all 3 (1.13–1.31× < floor → HD-driven) | **CONFIRMED — mandatory adversarial review PASSED (GO)** [reviewed] (1187056; review db5210f) | broader replication (more subjects / 2nd dataset / other regions-modalities / longer intervals); C. elegans single-cell tracking (unmet) | RECON-R2-broaden (queued, deliberate next-cycle) |
| | *Biophysical-ephys axis (DISTINCT from the tuning-geometry axis above) — individual specificity is **NEGATIVE** at BOTH model levels:* | Allen Cell Types frozen-noise spike timing [measured+modeled] | (a) reduced single-compartment AdEx; (b) **all-active multi-compartment (B1c)** | Operating-point (spike-count) matched within-type donor | (a) reduced-AdEx matched ΔΓ **−0.002** CI[−0.036,+0.036] (4/9); (b) **all-active (B1c) matched +0.030 CI[−0.007,+0.069]** (14/27, sign-p=0.50 = chance; raw +0.062 collapses) | **SCOPED NEGATIVE** (both) [reviewed] (reduced 0853a61; all-active B1c 3caa50f, supervisor-audited) | finer individual signal below type level (none found at either level) | CLOSED at the single-neuron biophysical level — individual ephys = excitability/operating-point + cell TYPE |
| | *Convergent (known biology, no ORKB claim):* transcriptomic TYPE explains ~2/3 of individual ephys-feature variance; residual individual structure below trial variance | Scala Patch-seq DANDI:000008 [measured] | Type-level vs individual-residual ephys-feature model | Trial-to-trial variance floor | **weak negative** — residual individual structure below trial variance | not reviewed (known biology, no claim) | whether individual signal exists below type level | converges with the biophysical negatives (prereg 9411c23 / score 8e9ae0f) |
| **R3** causal intervention | Predict held-out optogenetic single-neuron stimulation response (*C. elegans*) | DANDI:001075 stim-atlas [measured] | Connectome-constrained twin (SNSR-01/02); Creamer LDS | Stimulus-only / null-ensemble | First-hop **+0.0225 over stimulus-only** CI [0.005,0.041]; **beyond-first-hop Δ_deep CI includes 0** | **PRIOR-ART GATE: affordable milestone ANSWERED** (first-hop yes, beyond-first-hop NO) | continuous time-series + EM re-fit for the one novel expensive angle | owner-gated (expensive LDS-beats-twin-deep angle); otherwise answered |
| **R4** small-circuit | (a) **2-neuron synapse:** withheld-regime postsynaptic train; (b) **multi-neuron CPG:** withheld-neuron phase | (a) Allen **SynPhys** r2.0 (615 experiments) [measured]; (b) crab **STG pyloric** CPG, Zenodo 23765467 (25 preps×6 cond) [measured] | (a) own-fit Tsodyks–Markram STP; (b) textbook-fixed connectome + rest-of-circuit state | (a) connection's own-nearest **raw** measurement; (b) condition-mean **and** shuffled-connectome null | (a) **BOUNDED POSITIVE** full-profile dRMSE +0.140 med / +0.243 mean 95% CI [+0.214,+0.277]; survives denoising-fair Control B (+0.168 [+0.146,+0.190]); **(b) NEGATIVE** — beats condition-mean (phaseOn_PY −0.0542 [−0.0710,−0.0350]) but **47% of shuffles tie/beat** the real wiring | (a) **GO** [reviewed] (78f5cf1); (b) **GO-WITH-QUALIFICATION** [reviewed] (result-review 3971f34; design GO b3cf9e2) — CONCLUSIVE-WITHIN-READOUT | (a) per-connection resolvability (95% sub-MDE); frequency axis negative; (b) richer readout (IC/VD, intracellular Vm) — 3-node extracellular limits the shuffle space | (a) RECON-B2-generalize on larger corpus; (b) richer-readout CPG is **data-walled / owner-gated** (Marder-lab), B3 negative preserved |
| **R5** whole-nervous-system | End-to-end functional reconstruction of a complete nervous system | — (flagship target: *C. elegans* herm) | — | — | **not started** (R0 reproduces whole-brain *dynamics*, not reconstruction) | — | measured per-edge efficacy + same-individual longitudinal data | gated behind R2/R3/R4 frontier + owner-gated acquisition |

---

## Current R1 / R2 headline (campaign-complete)

**R1 = CONFIRMED positive (model-class), now BOUNDED PROTOCOL-SPECIFIC.** The all-active biophysical **model
class** out-reconstructs a reduced AdEx on held-out mouse-cortical spike timing — pre-registered out-of-sample
**non-Htr3a ΔΓ +0.152, 95% CI [+0.061,+0.263], 10/11 cells**, independent review **GO-WITH-QUALIFICATION**
(`CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`, 9001986/fab8b80). This is MODEL-CLASS / morphology fidelity —
**individual specificity remains 0%**. **B2-generalize (34da21e) bounds it: DOES-NOT-GENERALIZE cross-protocol**
— the advantage predicts the withheld ramp rheobase on raw Δerr (+38.2 pA CI[+5.9,+82.2]) but **FAILS the
mandatory static-step-rheobase accommodation gate (−2.4 pA CI[−13.9,+10.1], not separated)** + the 7/9 count +
leave-one-out. The in-regime advantage is largely excitability/absolute-rheobase, protocol-specific to
frozen-noise timing, NOT a general cross-protocol reconstruction capability.

**R2 = CONFIRMED first-in-series individual-specificity — on the TUNING-GEOMETRY axis, with the BIOPHYSICAL
axis NEGATIVE.** This contrast is the campaign's sharpest result:
- **Identity lives in stable TUNING GEOMETRY (data-driven):** HD tuning fingerprints in CellReg-tracked ADn
  cells (DANDI:001676) re-identify individual cells across weeks above a pre-committed, HD-shuffle-controlled
  floor. Out-of-sample **CONFIRMED on score-blind subject sub-A0667 (3/3 cohorts, folds 2.10/2.41/2.65×,
  z=41/55/140, HD-driven)**; mandatory adversarial review **PASSED (GO, db5210f)**
  (`CLM-INDIV-SPECIFICITY-R2-CONFIRMED`, 1187056).
- **Identity does NOT live in intrinsic BIOPHYSICS:** an individual neuron's own biophysical fit does **not**
  beat a within-type donor at its own held-out timing once the operating point is matched — at the reduced
  single-compartment AdEx level (matched ΔΓ −0.002 CI[−0.036,+0.036], 0853a61) **and** at the richer all-active
  multi-compartment level (B1c: raw +0.062 collapses to matched +0.030 CI[−0.007,+0.069], sign-p=0.50, 3caa50f).
  Transcriptomic type explaining ~2/3 of ephys variance (molectype, 8e9ae0f) converges with this. Individual
  ephys signal = **excitability/operating-point + cell TYPE, at BOTH model levels.**

**The sharp statement:** on real held-out biological data, individual identity is reconstructable in a cell's
**stable functional tuning geometry** (confirmed, reviewed), but **NOT** in its **intrinsic biophysical
excitability** (negative at both model levels). R2's CONFIRMED signal is **identity PERSISTENCE** — a necessary
condition for individual reconstruction — scoped first-in-series (one dataset/region/modality/independent
subject), **NOT reconstruction, NOT identity, NOT consciousness.** Broader replication is pending.

## What the ladder does and does NOT claim
- **DOES:** on real held-out biological measurements, (R1) a richer model class reconstructs single-neuron
  **type/dynamics** better than a reduced one [reviewed], bounded to the frozen-noise protocol; (R2) individual
  cells are **re-identifiable by their persistent tuning geometry** [reviewed, first-in-series]; (R4a) measured
  per-connection STP reconstructs a withheld synaptic regime [reviewed]. All bounded and scoped.
- **DOES NOT:** reconstruct any individual's **intrinsic biophysics** (R2 biophysical axis negative at both
  model levels); generalize the model-class advantage cross-protocol (R1/B2 DOES-NOT-GENERALIZE); reconstruct a
  circuit's prep/condition deviation from anatomy (R4b negative); reach whole-system (R5 not started). No
  consciousness, selfhood, memory-content, or "mind-uploading" claim is made or implied anywhere on this board.

## Convergent mission answer (anatomy→function binding gap)
Where **measured per-connection functional parameters** are available, bounded reconstruction WORKS (R4a
SynPhys STP). Where **stable functional tuning** is directly measured and tracked, individual identity
persists and is recoverable (R2 tuning-geometry). Where only **anatomy/connectome + population-type priors or
intrinsic biophysics** are available, reconstruction caps at the canonical/type level and cannot set individual
or deviation structure (R2 biophysical axis negative at both levels, R4b CPG negative, prior worm body). The
binding requirement = **measured functional parameters on the same specimen** — the standing gap the
Data-Sufficiency Matrix tracks for acquisition.

## Rules
1. Nothing enters a "positive" cell without an independent holdout + a baseline + a review status.
2. Negatives are preserved and scoped; a failure updates uncertainty, it does not delete a row.
3. Population/type-derived ≠ individual: individual-specificity is tracked separately. The tuning-geometry axis
   is now **CONFIRMED first-in-series** (reviewed); the biophysical-ephys axis stays **NEGATIVE** (both model
   levels). Neither is a whole-system or identity/consciousness claim.

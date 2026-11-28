# EXP-WORM-CHEMO — experiment design (AWAITING INDEPENDENT DESIGN REVIEW before any run)

**One-line question:** Does the Cook2019 connectome predict the **downstream** (non-sensory) chemosensory-evoked response, held out across unseen animals, beyond the first-hop sensory drive and beyond non-structural baselines?

**Status:** design frozen (`frozen_design.json`), risk-#4 reliability gate PASSED (`RESULT_snr_precheck.md`), data QC'd (43 animals, `harmonized_manifest.json`), **independent design review CHANGES-REQUIRED → applied (rev2 below).** Realistic prior = bounded/near-null (prior beyond-first-hop negatives SNSR-02/03); a bounded-negative is a pre-registered, informative outcome that routes to B1.

### rev2 — changes applied from independent design review (2026-11-26)
1. **Residualized co-primary metric (review #1, most important):** the raw per-(animal,stim) Spearman is dominated by the shared stimulus-tuning profile (which neurons respond to stimulus X), which stim-mean/sensory-only/connectome all reproduce. **Co-primary = stimulus-mean-RESIDUALIZED, per-animal:** correlate predicted vs measured *deviations from the TRAIN stimulus-mean*. A "beyond sensory drive" claim requires a GO on the **residualized** metric, not just the raw one. CI unit = **animal-level bootstrap** over test animals (herm-primary n=7); report MDE.
2. **Herm-only PRIMARY (review #2):** males scored against a herm connectome are a systematic mismatch. Primary GO = **7 herm test animals**; α/w_gj fit on **15 herm train** only. Male arm = secondary/exploratory, reported separately (never pooled into the primary GO).
3. **First-hop completeness (review #3):** added **NSM** (direct OP50/bacterial sensor) to first-hop (now 26). Pre-registered **sensitivity analysis** on `downstream_core` (163→141, dropping 22 non-chemo gas/mechano/thermo sensory neurons BAG/URX/AQR/IL2/OLQ/CEP/ADE/FLP that are not direct sensors of this soluble/volatile battery) — a positive must survive it before the "beyond first-hop" label.
4. **Fit-script review gate (review #4):** leakage is design-clean but UNENFORCED until the fit script exists — the GO gate includes **independent review of the fit/eval script** (train-only stim-mean, train-only α/w_gj, train-only sensory regression), not just this doc. Scored panel is now defined on the **TRAIN union only** (`partition_split.py`).
Plus: explicit **rank-1/global-mode null** added to the baseline suite (OBRI's recurring failure mode).

## Data (frozen)
DANDI:000981, 43 QC-pass animals (22 herm + 21 male), 1 Hz, ~83 min, 186±-ish identified neurons each, 10-stimulus chemosensory battery ×3 repeats + CTX buffer. Evoked response vector per (animal, stimulus) = mean(z[t+2:t+12]) − mean(z[t−10:t−2]), per-neuron nan-safe z-score.

## Partition (frozen)
- **First-hop sensory (24):** amphid chemosensory classes (ASE/ASH/ASI/ASJ/ASK/ASG/ADF/ADL/AWA/AWB/AWC/AFD, L/R). Their response to a cognate chemical is the trivial first-hop (SNSR-01). **Not scored as targets** — used only as model INPUT.
- **Downstream targets (165):** recorded ∩ Cook2019-herm-connectome, non-sensory. **These are the prediction targets.**
- Excluded (6): male-specific/pharyngeal neurons absent from the herm connectome (CEM*, MCM*). The herm-connectome arm cannot score them; the male/sex arm is exploratory only (needs a male connectome — not attempted here).

## Split (frozen, by animal → no within-animal leakage)
Train = 30 animals (15 herm + 15 male); Test = 13 animals (7 herm + 6 male), seed 20261126. **PRIMARY = herm only** (train 15 / test 7); α, w_gj fit on herm-train only, reported on herm-test. **Secondary (exploratory) = male** (train 15 / test 6), reported separately, never pooled into the primary GO. Scored-neuron panel defined on the **train union only**.

## Model
Reuse the audited `EXP-CELEGANS01/celegans_connectome.py` linear calcium-propagation operator: signed W = sign(pre)·chem + w_gj·gap; P = (I − αA)⁻¹ − I. Predicted downstream response = P restricted to [first-hop sensory inputs → downstream targets], driven by the measured sensory evoked response for each (animal, stimulus). Honest scope = linear-propagation class on count-based structure; NOT recovered wiring, NOT per-synapse weights.

## Baselines (the result must beat ALL to be a positive)
1. **Stimulus-identity mean** — each downstream neuron's response = its train-set mean response to that stimulus (no structure, no sensory).
2. **Sensory-only** — downstream = regression on the measured first-hop sensory responses with NO connectome (does structure add over "the sensory neurons already say it"?).
3. **Matched-random wiring** — degree-preserving randomized connectome (same propagate operator; ≤50 shuffles); isolates structure-specific signal. *(This null is the main false-positive guard — it stops the 2-param connectome "winning" by being lower-variance than the 24×165-param sensory regression.)*
4. **Rank-1 / global-mode null** — predict from the leading shared temporal mode only (OBRI's recurring low-rank "Flavell trap"); a positive must beat it.
5. **Within-vs-across ceiling** — across-animal reliability ceiling (≈0.35) as achievable upper bound.

## Primary metric + GO rule
Two metrics on the **held-out herm test animals**, downstream neurons only:
- **Raw:** Spearman(predicted, measured) over (herm-test-animal × stimulus × downstream-neuron).
- **Residualized co-primary (decisive for "beyond sensory drive"):** Spearman of predicted-vs-measured **deviations from the train stimulus-mean**, per animal.
CI unit = **animal-level bootstrap** (herm-test n=7); pre-report the MDE given n=7 and expected ~2nd-decimal margins (power is modest — a null/bounded result is the likely, pre-registered outcome).
**GO (consequential positive → independent review + fit-script review before ANY promotion):** connectome beats stim-identity mean AND sensory-only AND matched-random AND rank-1 null, **on the residualized metric, with animal-bootstrap CI separation**, AND survives the `downstream_core` sensitivity analysis (secondary-sensory dropped). **Bounded-negative** (connectome ≈ baselines) = pre-registered informative alternative → strengthens the measured-weight-limited finding, routes to B1. **No GO on first-hop or raw-metric-only.**

## Termination criteria (no unbounded search)
Single frozen model class + the 4 baselines + one degree-preserving null ensemble (≤50 shuffles). α/w_gj fit by 1-D line search on TRAIN only (≤ a few hundred evals, CPU/one-GPU). NO mechanism sweep, NO per-synapse search (L3 gated-locked). Done in one fit pass; finalize whatever it yields (positive→review, negative→preserve).

## Honesty invariants
calcium≠voltage/spikes · across-animal≠individual · NeuroPAL=identity-not-wiring · Cook2019=generic cross-individual reference connectome (labeled substitution) · structure-predicts=correlational not causal · synthetic≠biological. A positive = "count-based connectome carries downstream chemosensory-response information beyond sensory drive," NOT reconstruction.

## Resource
CPU or 1 GPU, minutes-scale (165×302 matrices, 43 animals). Fits the fleet trivially; detached+checkpointed per standing rule. **Gated on design review.**

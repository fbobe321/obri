# EXP-CAUSAL2HOP — B-1 resolution: silencing predictions from the REAL fitted Creamer LDS

**Date:** 2026-11-22 · **Status:** computation only, resolves REVIEW.md **BLOCKER B-1**. **No new data; no
outreach; external clone stays gitignored and is NOT committed; no commit (director commits this .md).**
**Compute:** `causal2hop_lds_predict.py` (reproducible; CPU, ≤2 threads, ~15 s) → `lds_predictions.json`.
**Model:** `experiments/EXP-SNSR/external/Creamer_LDS_2024/models/connectome_constrained.pkl` — the shipped
pretrained **connectome-constrained** LDS (Creamer 2024 bioRxiv, PREPRINT), the exact Fig-3 model reproduced in
`CREAMER_LDS_REPRO.md`.

> **Honesty frame (enforced).** PREDICTION, not reconstruction. `[MEASURED]` = Cook connectome topology,
> NeuroPAL identity, stim identity. `[INFERRED]` = the LDS's EM-fit dynamics **W**, opto-gain **H**, and the
> silencing effect `f`. calcium ≠ spikes. **This replaces the `[PROXY]` LDS row of `PREDICTIONS.md` with the
> real fitted model** — the whole point of B-1. The review's reframe (`REVIEW.md` M-1/M-2) is preserved:
> FAMILY-1 is a twin-falsification **existence** test carried by the **EXACT NULL**, not by the LDS; FAMILY-2 is
> the proxy-dependent LDS-vs-null claim that B-1 gates.

---

## 0. HEADLINE (TL;DR)

- **B-1 blocker is RESOLVED, not a dead end: the real fitted LDS CAN express a node-silencing intervention,
  cleanly and exactly.** The silencing operator is the *same* node-removal used by the proxy (zero B's row+column
  of the fitted dynamics matrix **W**, zero B's stim-input row ⇒ B's latent is clamped to 0 for all t, verified).
  The stimulus-triggered response integrator is validated to match the repo's own
  `lgssm_utilities.calculate_stams` **exactly** (max|diff| = 0). So the experiment **can** discriminate the LDS.
- **The twin-vs-LDS disagreement, in the FORM the proxy predicted, does NOT survive.** The α=0.95 masked
  linear-anatomy proxy **systematically overstated** the LDS's silencing effect and manufactured a sign-flip the
  real EM-fit state-space model does not reproduce.
- **FAMILY-1 (existence test):** the real LDS does **NOT** robustly predict `f≈1`. Over unique-intermediate
  FAMILY-1 motifs the proxy gave median `f=+0.896` (87 % with `f>0.5`); the **real LDS gives median `f=+0.036`,
  only 24 % with `f>0.5`, and 46 % with `|f|<0.1`** — i.e. on ~half the stratum the real connectome-constrained
  *dynamical* model predicts `f≈0`, **agreeing with the twin, not the structural null.** The existence test
  still stands, but **only because it rests on the EXACT NULL** (unique-intermediate ⇒ structural `f=1`, a model
  that is unchanged); the real LDS is **no longer a reliable large-drop ally of the null.**
- **FAMILY-2 (the decisive methodological question):** the three-way separation and the headline sign-flip
  **VANISH.** Motif #10 **RMEL→OLLR→RMER**: proxy LDS **−0.270** (sign-flip vs null +0.375) → **real LDS
  +0.009 ≈ 0**. No sign flip. The named FAMILY-2 LDS-vs-null discriminators are properties of the proxy only.

**Bottom line:** B-1 is answered. The real LDS makes an intervention prediction, and that prediction is close to
the twin on a large fraction of motifs and far from the proxy. **Any FAMILY-2 / sign-flip outreach claim built on
the proxy must be dropped.** FAMILY-1's twin-falsification existence test survives on the strength of the exact
null (as `REVIEW.md` M-2 already required), but the "LDS and null both predict `f≈1`" framing does not.

---

## 1. The real LDS's structure + how node-silencing is implemented

**Structure (verified from the shipped model).** `connectome_constrained.pkl` is an `Lgssm` with
`dynamics_dim = 154`, `dynamics_lags = 1`, `sample_rate = 2 Hz`:

- **Dynamics:** `latents[t] = W @ latents[t−1] + input_drive[t]`, with **W = `dynamics_weights`** a plain
  **154×154** fitted matrix (lags=1 ⇒ no companion/delay embedding), convention **`W[post, pre]`** so the
  motif edge `A→B` is `W[B, A]`. The connectome constraint is a binary mask (`param_props['mask']`, **2165**
  nonzero entries): W is forced 0 off chemical/gap synapses. `[INFERRED]` weights, EM/Kalman-fit.
- **Opto-stim:** `input_drive[t] = dynamics_input_weights @ lagged_inputs`, a **diagonal per-neuron gain H**
  spread over **45 input lags** (the stim temporal kernel). Stimulating A = impulse on input channel A at t=0.
- **Readout:** `emissions = latents` exactly (`emissions_weights = Identity`, `emissions_input_weights = 0`), so
  C's emission is C's latent — no readout confound.

**Node-silencing intervention (same operator as the proxy's node removal).** To silence B:
`W[B,:]=0` (B receives nothing), `W[:,B]=0` (B sends nothing), and `dynamics_input_weights[B,:]=0` (B not
stim-driven). With zero incoming + zero drive and a zero initial state, **B's latent is clamped to 0 for all t**
— verified (`max|latent_B| = 0` under A-stim). This is the faithful LDS analogue of the proxy's "zero B's row &
column, recompute the resolvent."

**Endpoint (identical to `PREDICTIONS.md`).** Stimulate A with an impulse, integrate C's emission over the STAM
window — this equals the repo's `calculate_stams` entry `[C, A]`, validated **exactly** (max|diff| = 0 on sample
entries). Then `R = response_C(stim A, B intact)`, `ΔC = R − response_C(stim A, B silenced)`,
**`f_LDS = ΔC / R`** — the same fractional silencing effect `f` the wet experiment yields and the same currency
as `f_twin`, `f_null`, `f_proxy`.

---

## 2. Motif → LDS coverage (honest mapping)

- **Node coverage.** The LDS has 154 neurons. **All 14 priority-motif A/B/C identities are present.** Of the
  10,421 feasible motifs in `predictions.json`, **8,857 (85 %)** have all three of A, B, C in the 154-neuron set;
  the remaining 1,564 touch a neuron the LDS does not model and are **excluded (reported)**.
- **Edge-set mismatch — the important caveat.** The motifs were enumerated on the **Cook/`frozen_twin`**
  connectome; the LDS carries its **own** anatomical mask (also Cook-derived, but a different thresholded edge
  set). Among the 8,857 mapped motifs, **only 4,185 (47 %) have BOTH the `A→B` and `B→C` edges present in the
  LDS's own mask** (`A→B` absent in 2,660; `B→C` absent in 3,039). Where a motif's intermediate edge is absent
  in the LDS, B is not the LDS's wired relay and silencing it does little — a real reason (alongside the
  dynamics) that `f_LDS` falls below the proxy. **This is reported, not hidden**; it also means a `[MEASURED]`
  "2-hop motif" per Cook is often **not** a 2-hop route in Creamer's fitted connectome.

---

## 3. Priority-motif results — `f_LDS` (real) vs `f_proxy`, `f_null`, `f_twin`

`eAB`/`eBC` = is the motif edge present in the LDS's own connectome mask. `R` = LDS A-evoked response at C
(integrated). `f_LDS` = real fitted-LDS fractional silencing effect.

| A → B → C | family | eAB | eBC | R (LDS) | ΔC | **f_LDS (real)** | f_proxy | f_null | f_twin |
|---|---|:--:|:--:|--:|--:|--:|--:|--:|--:|
| **AVJR→AVHL→AWBR** | F1 feedforward-only | ✗ | ✓ | −0.017 | −0.005 | **+0.297** | +0.991 | +1.000 | +0.004 |
| **OLLL→AVER→AVDL** | F1 feedforward-only | ✓ | ✗ | −0.218 | −0.001 | **+0.003** | +0.924 | +0.955 | −0.000 |
| RMER→RMEV→RMEL | F1 | ✓ | ✓ | +1.573 | +0.722 | **+0.459** | +0.979 | +1.000 | +0.000 |
| RMDVL→AUAL→AWBL | F1 | ✗ | ✓ | +0.011 | +0.000 | **+0.008** | +0.995 | +1.000 | +0.000 |
| AVEL→RMGL→URXL | F1 | ✗ | ✓ | −0.135 | +0.001 | **−0.004** | +0.960 | +1.000 | +0.002 |
| M3R→NSMR→I2L (pharynx) | F1 | ✗ | ✗ | 0.000 | 0.000 | **n/a (R≈0)** | +0.980 | +1.000 | −0.001 |
| M3L→I1L→I3 (pharynx) | F1 | ✗ | ✗ | 0.000 | 0.000 | **n/a (R≈0)** | +0.993 | +1.000 | +0.002 |
| URXL→RICL→AWBR | F1 | ✓ | ✓ | −0.050 | −0.086 | **+1.711** † | +0.969 | +0.970 | +0.001 |
| AVEL→AVAL→URYVR | F2 | ✓ | ✓ | +0.426 | +0.125 | **+0.294** | +1.511 | +0.717 | −0.001 |
| RIVR→SMBVL→AVJR | F2 | ✓ | ✗ | +0.017 | +0.001 | **+0.046** | +0.279 | +1.000 | −0.001 |
| AVER→AVKR→AQR | F2 | ✗ | ✓ | +0.161 | +0.003 | **+0.016** | +0.298 | +1.000 | −0.011 |
| **RMEL→OLLR→RMER** | **F2 sign-flip** | ✗ | ✓ | +0.718 | +0.007 | **+0.009** | **−0.270** | +0.375 | −0.000 |
| RMEL→RMEV→RMER | F2 | ✓ | ✓ | +0.718 | +0.318 | **+0.442** | +1.249 | +0.625 | +0.018 |
| ASGL→AIML→AVJL | F2 | ✓ | ✓ | +0.299 | −0.161 | **−0.537** † | +0.250 | +1.000 | +0.003 |

† Values with `|R|` near/below the 0.02 response floor (URXL→RICL→AWBR; and ASGL→AIML→AVJL from a modest
baseline) are **ratio-unstable** — the same `f=ΔC/R` blow-up `REVIEW.md` MINOR-2 flagged — and should not be
read as clean large effects. Both the pharyngeal F1 motifs collapse to **no A-evoked response at all** in the
LDS (R≈0, both edges absent): the LDS does not route them, so it makes **no** silencing prediction there.

---

## 4. Aggregate results (robust, over the mapped feasible set — not just 14 motifs)

Restricted to motifs with a **real** LDS A-evoked response (`|R| ≥ 0.02`, avoiding ratio dust):

| stratum | n (real resp) | **real `f_LDS` median [IQR]** | real `f>0.5` | real `|f|<0.1` | proxy `f` median | proxy `f>0.5` |
|---|--:|--:|--:|--:|--:|--:|
| ALL mapped | 6,926 | **+0.021** [−0.022, +0.249] | 0.16 | 0.49 | +0.210 | 0.28 |
| **FAMILY-1** (unique inter., n_inter=1) | 873 | **+0.036** [−0.011, +0.463] | **0.24** | **0.46** | **+0.896** | **0.87** |
| FAMILY-1 **∩ both LDS edges present** | 419 | +0.234 | 0.39 | 0.26 | — | — |
| FAMILY-2 (multi-inter., n_inter≥2) | 6,053 | **+0.019** [−0.024, +0.232] | 0.15 | 0.50 | +0.159 | 0.20 |

The collapse is **not solely** the edge-set mismatch: even on FAMILY-1 motifs where the LDS *agrees* that B is a
wired intermediate (both edges present, n=419), the real LDS gives **median `f=+0.234` and only 39 % `f>0.5`** —
the EM-fit recurrence + alternative paths spread the A→C drive instead of concentrating it on the single node B,
unlike the high-α masked resolvent. So both factors — the sparser/different LDS connectome **and** the real
dynamics — push `f_LDS` well below the proxy's near-total abolition.

---

## 5. The two milestone questions — answered straight

### Q1 — FAMILY-1: does the real LDS still predict `f≈1` (large drop) where the twin predicts `f≈0`?

**No, not robustly.** The proxy's near-universal large drop (median +0.896, 87 % `f>0.5`) **does not survive**:
the real LDS gives **median +0.036**, with **46 % of FAMILY-1 motifs at `|f|<0.1`** — i.e. on about half the
stratum the real connectome-constrained *dynamical* model predicts `f≈0`, the **same as the twin.** Of the two
feedforward-only motifs the review prioritized (MAJOR-4), one (**OLLL→AVER→AVDL**) is `f_LDS = +0.003 ≈ 0`
(twin-like), and the other (**AVJR→AVHL→AWBR**) is only +0.297 — and in **both** the LDS's own connectome is
missing one of the two motif edges, so the LDS does not even carry the feedforward path.

**What this does and does not do to the existence test.** Per `REVIEW.md` M-2, FAMILY-1's twin-falsification
rests on the **EXACT NULL** (unique intermediate ⇒ structural `f=1`), which is **unchanged** — so the two-way
existence test {diffuse/direct `f≈0`} vs {connectome-masked structural propagation `f≈1`} **still stands.** What
changes is the company the LDS keeps: the real LDS is **no longer a reliable member of the `f≈1` class.** The
clean "LDS and null both predict f≈1" line of `PREDICTIONS.md` §FAMILY-1 is **not supported by the real model**;
it should read "the **structural null** predicts f≈1; the real connectome-constrained LDS is split and frequently
predicts f≈0 like the twin." An observed `f≈0` would therefore fail to distinguish the twin from the *real* LDS
on much of this stratum.

### Q2 — FAMILY-2: does the twin-vs-LDS-vs-null three-way separation, and the sign-flip, SURVIVE the real LDS?

**No — it vanishes.** This is the decisive methodological result:

- **The headline sign-flip discriminator does not survive.** Motif #10 **RMEL→OLLR→RMER**, billed as "the
  maximally clean discriminator" (proxy LDS **−0.270** vs null +0.375), is **`f_LDS = +0.009 ≈ 0`** in the real
  model — **no sign flip, no large effect** (and `RMEL→OLLR` is absent from the LDS mask, so there is no route
  for B to carry an inverting signal). Using it in outreach "on the strength of the proxy" would have been wrong,
  exactly as `REVIEW.md` FLAG-2/B-1 warned.
- **The LDS-vs-null gap closes the wrong way.** Across FAMILY-2 the real LDS median is **+0.019** (proxy +0.159);
  the proxy's `f>1` "concentration" overshoots (AVEL→AVAL→URYVR 1.511→0.294; RMEL→RMEV→RMER 1.249→0.442) and its
  `f<null` "partial" cases collapse toward 0. The real LDS does carry **some** sign structure (15 % of motifs
  `f<−0.1`), but it appears in **different** motifs than the proxy named (e.g. ASGL→AIML→AVJL: proxy +0.25 → real
  −0.54, though from a ratio-unstable baseline). **The specific, pre-registered FAMILY-2 discriminators are
  proxy artifacts; the real three-way separation as characterized does not hold.**

---

## 6. Verdict, and what it means for the experiment

1. **B-1 is RESOLVED.** The real fitted Creamer LDS **can** express node-silencing and makes a well-defined
   `f` prediction (method validated exactly against the repo's own STAM code). The experiment is **not**
   undiscriminable on the LDS — the honest-STOP contingency in the directive does not trigger.
2. **The proxy was not a faithful stand-in** (confirming the review's core worry). It overstated the silencing
   effect on FAMILY-1 (f≈0.9 → f≈0.04 median) and invented the FAMILY-2 sign-flip (−0.27 → +0.01). **Every
   FAMILY-2 / LDS-vs-null / sign-flip claim must be dropped or re-derived from the real LDS**; the real LDS does
   not currently supply a clean LDS-vs-null discriminator in the named motifs.
3. **FAMILY-1 survives as a twin-vs-NULL existence test only** (as M-2 already scoped it), and should be
   restated so the LDS is not presented as a guaranteed `f≈1` ally — on much of the stratum the real LDS predicts
   `f≈0`, like the twin. If anything, the real LDS **weakens** the prior that connectome-constrained dynamics
   force `f≈1`: Creamer's own fitted model often does not.
4. **New blocker surfaced (report, not hide):** the **connectome edge-set mismatch** — only 47 % of mapped
   motifs are 2-hop in the LDS's own mask, and both review-priority feedforward motifs lack an LDS edge. A clean
   FAMILY-2 re-derivation should **select motifs on the LDS's own connectome** (and pre-commit a
   ratio-robust estimator, MINOR-2) rather than porting Cook/`frozen_twin` motifs.

**Honest bound (owner caveat, enforced).** This is **model discrimination on the polysynaptic stratum, not
reconstruction.** `f_LDS` is an `[INFERRED]` property of a PREPRINT EM-fit state-space model on across-animal
calcium; it supports which hypothesis class a wet silencing result would favour, it does not identify synaptic
parameters or prove a route. prediction ≠ reconstruction; necessity ≠ correlation.

---

## 7. Provenance / footprint

- Real model: shipped `connectome_constrained.pkl` from the gitignored clone
  `experiments/EXP-SNSR/external/Creamer_LDS_2024` @ `bba43302` (MIT). **External code + models NOT committed.**
- Repro: `causal2hop_lds_predict.py` (this dir) → `lds_predictions.json`. CPU, ≤2 threads, ~15 s. 0 bytes of
  DANDI/OSF downloaded; uses only the shipped pretrained model + the existing `predictions.json` motif set.
- Integrator validated to equal `lgssm_utilities.calculate_stams` exactly; silencing clamp (`latent_B≡0`)
  verified. No repo source modified. No outreach. No commit (director commits this `.md`).

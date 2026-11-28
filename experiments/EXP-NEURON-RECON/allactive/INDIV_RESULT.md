# EXP-NEURON-RECON — ALL-ACTIVE INDIVIDUAL-SPECIFICITY (RESULT)

**Does the richer biophysical ALL-ACTIVE model class carry INDIVIDUAL spike-timing
beyond cell type, once the B1 excitability/operating-point confound is removed?**

## VERDICT — SCOPED NEGATIVE (confirms TYPE-only at the all-active level, like B1)

The apparent individual advantage of a cell's **own** all-active model over a
**within-type donor** all-active model **collapses under the operating-point
(spike-count) match**, exactly as it did for the reduced single-compartment AdEx
in B1 (`CONTROL_RESULT.md`). **The all-active model class does NOT begin to
reconstruct the individual — it carries cell-TYPE timing + excitability, not
individual fine timing.** This is **not** the program's first individual-
specificity signal; it tightens the boundary: richer biophysics reconstructs the
TYPE, not the INDIVIDUAL.

Pre-registration frozen **before** any matched score: `INDIV_PREREG.md` +
`indiv_manifest.json` at commit **`ca7357b`**; matched-control method correction
(depolarization-block rising-limb match, made before any Δ_matched was read) at
**`5a4b163`**. Primary decision rule (CI-separation of Δ_matched from 0) fixed in
advance. CPU/NEURON 9.0.2, dt 0.025 ms, seed 20261127. Raw ephys never committed.

---

## 1. CORPUS & WITHIN-TYPE DONOR STRUCTURE

28-cell Allen all-active corpus (9 B1 discovery + 19 CONFIRM), each with a shipped
all-active fit and a reliability-valid held-out Noise-2. **27 eligible recipients**
(cre group size ≥ 2 → ≥ 1 within-type all-active donor); the lone **Sst** cell
(313862167) is excluded (no within-type donor), counted not dropped.

| cre type | n recipients | within-type donors each | n positive Δ_matched | mean Δ_matched |
|---|---|---|---|---|
| Htr3a | 10 | 9 | 2/10 | **−0.029** |
| Nr5a1 | 8 | 7 | 5/8 | +0.051 |
| Pvalb | 4 | 3 | 4/4 | +0.135 |
| Rorb | 3 | 2 | 2/3 | +0.018 |
| Scnn1a | 2 | 1 | 1/2 | +0.049 |
| **pooled** | **27** | — | **14/27** | **+0.030** |

**166 ordered (recipient, within-type donor) pairs**, 845 total all-active sims
(amplitude-response map per donor, cached across recipients). Match quality:
**161/166 count-matched** within tolerance |Nm−Nd| ≤ max(2, 0.10·Nd); **5
`undershoot_at_peak`** — all the single extreme high-rate Pvalb recipient
321707905 (Nd ≈ 1280 spikes/11 s) and two other high-count Pvalb cells, where a
donor cannot reach the recipient's count before depolarization block. Match gains:
median **1.00**, range [0.278, 8.0].

## 2. SHARED-WAVEFORM FACT & METHOD CORRECTION (both pre-score)

- **Shared stimulus:** every cell's Noise-2 is the SAME pink-noise waveform scaled
  only by a cell-specific (rheobase) amplitude — epoch+preroll correlation
  **1.00000 across all 28 cells**; epoch-std s_R spans ~10× ([0.020, 0.203] nA).
  This is the rheobase-scaling the B1 control identified as the confound source,
  and it makes driving a donor with recipient R's stimulus at gain g **exactly**
  equal to driving the donor at epoch-amplitude s_R·g — so one amplitude-response
  map per donor serves all its recipients. Sim path **validated to reproduce the
  own-model all-active spike count bit-for-bit** (71 == own ckpt).
- **Depolarization-block correction (committed `5a4b163`, before any Δ_matched was
  scored):** all-active spike count is **non-monotone in gain** — it rises then
  FALLS under depol block (e.g. donor 474267418 on recipient 464188580: ~245
  spikes at gain 1, peak 309, down to 38 at gain 8). B1's monotone bisection would
  wrongly match on the depol-blocked descending limb. Corrected to match Nd on the
  **rising (physiological, non-blocked) limb** = the recipient's operating point.
  Validated: that pair now matches at gain 0.28, count 69 ≈ Nd 66 (`matched`).

## 3. PRIMARY RESULT (cell-grouped bootstrap, 10k, seed 20261127)

| endpoint | mean Δ (own − donor) | 95% CI | CI-sep from 0? | n positive | sign-test p (1-sided) |
|---|---|---|---|---|---|
| **RAW** (un-matched within-type donor) | **+0.062** | **[0.026, 0.103]** | **yes** | 20/27 | 0.0096 |
| **MATCHED** (operating-point count-match) — **PRIMARY** | **+0.030** | **[−0.007, 0.069]** | **NO** | 14/27 | **0.50** |
| MATCHED, drop dominant (382982932, Δ=+0.348) | +0.018 | [−0.014, 0.050] | NO | 13/26 | — |

Mean Γ: own all-active **0.209**, raw donor template **0.147**, **operating-point-
matched** donor template **0.179**. The match **lifts** the donor template
(0.147 → 0.179) — it is **generous / conservative toward the donor** (hands each a
free per-recipient gain DOF fit to the recipient's exact count), so a surviving
own-advantage would be meaningful; **it does not survive**. Under the match the
pooled own-advantage falls from RAW +0.062 (CI-separated) to **+0.030 with a 95%
CI straddling zero and an exactly-chance sign test (14/27, p = 0.50)**, and halves
again (and still crosses zero) when the single dominant cell is dropped. **No
CI-separated residual individual-timing advantage at the all-active level.**

## 4. WHAT THIS MEANS

Lifting the B1 operating-point-matched control to the richer **all-active
multi-compartment** model class gives the **same verdict** as the reduced AdEx:
within a cre line, individual neurons differ mainly in **excitability / operating
point** under the rheobase-scaled stimulus, **not** in reconstructable fine
spike-**timing** beyond cell type. A within-type donor's all-active model, once
placed at the recipient's operating point, predicts the recipient's held-out
frozen-noise timing **as well as the recipient's own all-active model** (Δ ≈ 0).
Richer biophysics buys **model-class / morphology fidelity** (B1b/CONFIRM,
`CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`) but **not** individual specificity — the
all-active fit is Allen's shipped per-cell-TYPE feature fit, and it reconstructs
the TYPE. This **sharpens the program's central individual-specificity gap**: the
gap is not closed by moving from a reduced to a detailed biophysical model class.

## 5. HONEST CAVEATS / NON-CLAIMS

1. **Underpowered per type.** The pooled primary is NEGATIVE, but subgroups are
   small. **Pvalb shows 4/4 positive (mean +0.135)** — a hypothesis-generating,
   **non-claim** (n = 4; pooled CI includes 0; 3 of its pairs `undershoot_at_peak`
   so the match could not fully equalize the extreme Pvalb firing rate, which
   inflates own-advantage there). **Htr3a (n=10) is flat/reversed** (2/10,
   −0.029), several Htr3a cells have near-floor own Γ (~0.05) where a matched donor
   predicts as well or better. No per-type claim is registered.
2. The modest positive point estimate (+0.030) is **carried by one cell**
   (382982932, Δ = +0.348); removing it → +0.018, CI still crosses 0.
3. Single-cell, somatic frozen-noise spike **timing**, Δ = 3 ms, mouse cortical,
   NEURON-9 all-active. Suprathreshold Vm is **not** a pass channel. All-active is
   Allen's shipped fit (individual specificity of the fit itself = 0%). Not a
   circuit, in-vivo, longitudinal, identity, or consciousness claim.
4. The match is **generous toward the donor** (per-recipient gain DOF); this makes
   the negative **strong**, not weak.

## 6. PROMOTION

**NONE.** This is the honest negative that extends B1's scoped negative
(`CLM-NEURON-RECON-INDIV-NEGATIVE`) to the all-active model class. It does **not**
weaken the separate, powered model-class positive
(`CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`, model-class fidelity) — it **bounds** it:
the all-active class reconstructs TYPE, not INDIVIDUAL. No ORKB claim is registered
here (a descriptive record `CLM-NEURON-ALLACTIVE-INDIV-NEGATIVE` could be
registered on review: *the all-active model class carries cell-type, not
individual, spike-timing — individual within-type differences are excitability /
operating-point, replicating B1 at a richer model class*).

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

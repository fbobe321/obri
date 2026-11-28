# EXP-NEURON-RECON — Individual-Neuron Reconstruction Benchmark (DESIGN)

**Workstream B1 (★PRIORITY), EXP-RECON-01 program.** Date: 2026-11-27.
**Status: DESIGN ONLY.** No model built, no fit run, no held-out accuracy computed, no bulk download.
Design + independent review → then build on the `EXP-MAMM-NEURON01/external/venv` toolchain. Owner/director gated.

**Governing docs:** `docs/EXP-RECON-01_CHARTER.md` (R1–R6 pipeline, honesty guardrails, L0–L4 levels),
`docs/CONTINUOUS_REPLENISHMENT_2026-11-27.md` (B1 row), `docs/EXP-RECON-01_FIDELITY_SYNTHESIS_2026-11-27.md`.
**Supersedes nothing** in the closed `EXP-MAMM-NEURON01` line; it is a *distinct* experiment (see §1).

---

## 0. One-line thesis

> Take a **real neuron** with measured current-clamp electrophysiology and morphology, fit a computational
> model to a **SUBSET** of its sweeps, and test whether the model predicts the neuron's membrane-potential /
> spiking response to **WITHHELD current-injection protocols** — better than a passive baseline, a trivial
> within-cell null, and crucially a **population-template** (another cell's fitted model applied to this cell).

The endpoint is **held-out INPUT prediction** — a *forward functional-reconstruction* test — **not**
feature-matching to a published model (that was M2) and **not** conductance identifiability (that was M3/E2).

---

## 1. DISTINCTNESS VERDICT (vs EXP-MAMM-NEURON01 M2 and M3/E2) — explicit

**Verdict: GENUINELY DISTINCT. This is not a rerun of either closed leg.** The prior line closed (2026-11-23,
`EXP-MAMM-NEURON01/CLOSURE.md`) with **no held-out run ever performed**; its two legs had different endpoints,
both of which this benchmark deliberately avoids.

### 1a. vs **M2 (reproduce the Allen all-active model — feature-matching)**
- **M2's endpoint** = reproduce Allen's *shipped biophysical model* and match **eFEL feature vectors**
  (spike amplitude/threshold/width/resting/`time_to_first_spike`) against Allen's own reference. Result
  (`M2_REANCHOR.md`): **timing reproduces (<2SD), amplitude/shape does NOT (z≈3–4.3)** — a documented
  *model-vs-model reproduction ceiling* on the **fitted** sweeps, at a single somatic location.
- **This benchmark's endpoint** = predict the **real cell's voltage/spike response to current-injection
  sweeps the model never saw**. There is **no model-vs-model feature comparison** and **no "reproduce Allen"
  deliverable**. Scoring is forward prediction of the **biological recording** on **withheld inputs**.
- **Why not a rerun:** (i) the subject is the cell's held-out *response*, not Allen's model's *features*;
  (ii) M2's ceiling was fit-quality on *seen* features — orthogonal to *generalization to unseen inputs*;
  (iii) Allen's all-active model is **not even available** on the two held cells (§6), so a reproduce-M2 leg
  is impossible here; the published reference becomes the Allen **GLIF** (Teeter 2018), used as a *baseline*
  on held-out inputs, not as a feature-match target.

### 1b. vs **M3 / E2 (conductance identifiability — the inverse problem)**
- **M3/E2's endpoint** = *which conductances are recoverable* — a calibrated per-conductance identifiability
  verdict (d′ vs the current-clamp noise floor; preserve-uncertainty over the degenerate conductance set).
  That leg was **PAUSED/closed as data-limited** (`CLOSURE.md`, `E2_VALIDATION.md`): resolving it needs
  **conductance voltage-clamp** or the per-cell **BluePyOpt Hall-of-Fame ensemble**, neither open; and the
  cross-cell axis was data-blocked (only 3 all-active cells).
- **This benchmark does NOT attempt to recover or identify conductances at all.** It asks the **well-posed
  forward question** (does the model predict held-out responses?), which is answerable **even when the
  inverse (conductance ID) is ill-posed**. Conductance **degeneracy** (Prinz 2004; Achard & De Schutter
  2006; Marder & Taylor 2011) is precisely *why* many conductance sets predict the same voltage — so forward
  prediction can **succeed where identification fails**. We step around the exact wall that closed M3/E2.
- **Why not a rerun:** the ill-posed inverse problem is **replaced** by a well-posed forward one; the data
  limitation that closed M3/E2 (no VC, no HOF) **does not block input-prediction** — no conductance needs to
  be uniquely resolved for a trace to be predicted.

### 1c. vs the prior **DESIGN.md §4 "leave-out-protocol-class"** (designed, never run)
The prior DESIGN *did* sketch a leave-out-protocol-class axis, but (i) it was **never executed**
(`CLOSURE.md`: "No held-out run was performed"), and (ii) it was **subordinate** to a method-transfer +
identifiability framing with **Allen's all-active model as a reproduce-reference**. This benchmark makes
**held-out-input prediction THE primary (and only) endpoint**, adds the **population-template cross-cell
transplant** as the decisive *individual-specificity* control (absent from the prior design — prior
"leave-out-CELL" tested method generalization to an unseen cell, **not** whether the fit is individual-
specific vs a transplanted generic model), and runs on the **two actually-held human cells** with their
**real protocols** — on cells where **no all-active model ships**, so the reference is the shipped GLIF.

---

## 2. Question (R2 / R4-flavored held-out-input prediction)

**Q.** Does a model of a real (human cortical) neuron, fit to a **SUBSET** of its current-clamp sweeps,
predict that same neuron's membrane-potential / spiking response to **WITHHELD current-injection protocols**
(held-out amplitudes, held-out protocol *types*, and held-out noise realizations) **better than**
(a) a passive/linear baseline, (b) a trivial within-cell null, and — the decisive bar — (c) a
**population-template** (another cell's fitted model applied to this cell)?

A positive answer is a bounded, specimen-level **functional reconstruction** result (predict-unobserved-
responses, the PRD §17 criterion at the single-unit scale). It is explicitly **not** a claim about circuits,
in-vivo function, human brains, identity, or consciousness (§7).

---

## 3. Model families (what is fit vs fixed; includes the F2 mismatch dimension)

| Family | Model | Fit params | Fixed | Role |
|---|---|---|---|---|
| **Reduced (OBRI)** | **AdEx** (adaptive exponential I&F) | C, gL, EL, VT, ΔT, a, b, τw, Vreset, Vpeak | spike-reset form, obs. model | primary reduced reconstruction; GLM/Gerstner family |
| **Reduced (published ref)** | **Allen GLIF** (Teeter 2018) — shipped for **both** held cells (§6) | none (shipped params) | all | published reduced **reference baseline** (run via AllenSDK GLIF simulator) |
| **Biophysical (OBRI)** | **single-compartment / perisomatic** conductance-based (HH-style: Na, K, leak ± Ca/KCa, M) in NEURON | conductance densities + passive; soma area from SWC | morphology→single compartment, obs. model | biophysical reconstruction leg |
| **Biophysical (published ref)** | Allen **perisomatic** model — shipped for **531526539 only** (§6) | none (shipped) | all | published biophysical reference on the cell that has one |

**Mismatch dimension (F2 lesson — fit a reduced model, test generalization):** a reduced model (AdEx/GLIF)
typically fits **steps** well but can fail on **ramps / noise / brief pulses** whose temporal structure it
was not fit to; a **single-compartment** model cannot see **active-dendritic** contributions present in the
somatic recording. These mismatches are **informative outcomes**, not failures to hide — the design scores
each family on each held-out protocol *type* to localize where the reconstruction breaks.

**Fit discipline:** stimulus command is taken from the **actual recorded** current waveform (not idealized);
simulated Vm is compared to data **only through an explicit observation model** (sampling rate, spike
detection threshold/refractory, series-resistance/junction handling per `allen_loader.py`'s SI-unit note).

---

## 4. Held-out splits (leakage-safe, per-claim) — using the REAL protocols present in the NWBs

Protocols enumerated from the two held `*_ephys.nwb` (both **Homo Sapiens**; inspected 2026-11-27):

| Protocol | 488386504 | 531526539 | Use |
|---|---|---|---|
| **Long Square** (~2 s steps) | 25 sweeps, −110…+270 pA | 25 sweeps, −110…+310 pA | fit base + Split A (amplitude) |
| **Ramp** (~33 s, →400 pA) | 3 | 3 | Split B (held-out type) |
| **Ramp to Rheobase** | — | 3 (~152 pA) | Split B |
| **Noise 1 / Noise 2** (frozen-noise, ~21 s) | 3 / 4 (~147 pA) | 2 / 3 (~166 pA) | Split C (held-out realization) + repeat-reliability |
| **Short Square** (brief, ~1 ms) | 15 | 23 | Split B (fast transient) |
| **Short Square – Triple** | 21 | 21 | Split B (temporal summation) |
| **Square – 2 s Suprathreshold** | 12, 150–230 pA | 12, 190–270 pA | Split B (alt step family) |
| **Square – 0.5 ms Subthreshold** | 2 | 2 | passive-baseline fit material |

**Split A — held-out AMPLITUDE (within Long Square, f–I extrapolation).**
Fit on **low+mid** Long Square steps (e.g. −110 … +150 pA), **predict HIGH** steps (+190 … +270/+310 pA).
Tests whether the model extrapolates firing rate / adaptation / spike shape to **unseen drive**. 25 steps
over a wide amplitude range → ample support.

**Split B — held-out PROTOCOL TYPE (cross-class generalization).**
Fit on **Long Square** only; predict **Ramp** (slow depolarizing ramp — tests dynamic threshold/
accommodation), **Square-2s-Suprathreshold** (alt step timing), and **Short Square / Triple** (fast
transient + temporal summation). This is the Nandi-2022 held-out idea made **systematic and cross-class**.

**Split C — held-out NOISE realization (gold-standard spike-timing prediction).**
Fit on Long Square (± Noise 1); predict the **frozen-noise** sweeps. Cleanest variant: **fit Noise 1,
predict Noise 2** (independent realization at ~the same mean) — the INCF/Jolivet single-neuron spike-
prediction endpoint. Noise repeats (2–4 each) give the **intrinsic reliability ceiling** (§5).

**Leakage rule (pre-registered, mirrors SNSR/EXP-RECON leakage discipline):** the held item never enters
fitting, feature selection, normalization, hyperparameter choice, early stopping, or uncertainty
calibration. All per-sweep normalization constants come from the **fit split only**. **Holdout-per-claim:**
each split is reported separately with its own frozen sweep manifest; no single aggregate hides a failing
axis. Freeze the per-cell / per-split sweep manifest **before** any fit.

---

## 5. Metric + pre-registered MDE/power (compute the floor BEFORE fits — the pattern that works)

**Primary (suprathreshold / noise): spike-train distance.**
- **Gamma coincidence factor Γ** (Jolivet–Kistler; INCF Quantitative Single-Neuron Prediction standard),
  coincidence window Δ = 2–4 ms, normalized by the expected chance coincidences — the established metric.
- **van Rossum** and/or **Victor–Purpura** spike-distance as secondary spike-timing measures.

**Subthreshold:** Vm **RMSE** and explained-variance on subthreshold sweeps and between-spike segments.

**f–I prediction (Split A):** predicted vs measured firing rate across held-out amplitudes (rate RMSE,
rheobase error, gain error).

**Secondary features (through the observation model):** first-spike latency, ISI distribution, spike-
frequency adaptation index, AP amplitude/width — reported, not optimized.

**Pre-registered MDE / power (BEFORE fits):** from the **repeated** presentations already in the data
(Noise 1/2 repeats; Short-Square-Triple repeats; repeated Long-Square amplitudes), compute the **intrinsic
within-cell reliability**: the Γ / RMSE **between repeats of the same stimulus**. This sets (i) the
**prediction ceiling** — no model can beat the cell's own trial-to-trial reliability — and (ii) the noise σ
for the **minimum detectable effect**: the smallest Γ/RMSE gap vs each baseline that is resolvable given
within-cell variability. Pre-register the MDE per split; if a baseline gap is below MDE, report "below
detection," not "no effect." **Power note:** with **2 cells**, statistical power is **WITHIN-cell** (across
sweeps/repeats/splits), **not across cells** — any cross-cell / cross-type claim is **A1-gated** (§6).

---

## 6. Baselines / nulls (mandatory) — and their availability on the held cells

1. **Passive / linear** (RC membrane, no spike), fit on subthreshold sweeps → the floor ("does anything
   beat trivial"). Available on both cells (Square-0.5ms-Subthreshold + hyperpolarizing Long Square).
2. **Within-cell trivial null** — mean-of-fitted-sweeps / nearest-fitted-amplitude / last-value hold.
   The "predicts nothing new" bar. Always available.
3. **★ POPULATION-TEMPLATE (the decisive individual-specificity control).** Apply the model **fitted to a
   DIFFERENT cell** (or a population-median parameter set) to **this** cell's held-out inputs. If the
   OBRI-fitted model does **not** beat the transplanted model, the "reconstruction" is capturing **generic
   class behavior, not this individual** — the wrong-animal / mismatched-fly / wrong-circuit discipline
   applied to neurons. **On 2 cells** this is a **single transplant each way** (531→488, 488→531): a
   *minimal but real* pilot version. A proper population template (median of N fitted models, held-out cell
   excluded) requires **A1**.
4. **Published-model reference (the ceiling).** On the held cells the **Allen all-active model is NOT
   shipped** (verified 2026-11-27 via Brain-Map API): `488386504` ships **only 2 GLIF** models; `531526539`
   ships **5 GLIF variants + one perisomatic biophysical** — *no all-active for either*. Therefore the
   published reference here is the **Allen GLIF** (Teeter 2018; both cells) and the **perisomatic
   biophysical** (531526539 only), each run on the **same held-out inputs**. The **all-active ceiling**
   (Gouwens 2018 / Nandi 2022) is **A1-gated** — it needs a cell that ships one (e.g. the mouse V1 Cux2
   cell `486239338` used in the closed M2 leg).

**Pre-registered success bar:** the OBRI reconstruction must beat **(1) passive and (3) population-template**
on held-out inputs, CI-separated, and be **competitive with the shipped Allen GLIF/perisomatic reference**
(honest positioning — not beating a straw baseline).

---

## 7. Honest scope (positive vs negative; preserve the scoped negative)

- **Single-neuron, somatic, single-compartment.** Active-dendritic integration is out of reach from somatic
  patch (prior `D6 §2.1`) → **explicitly excluded and flagged**, carried as an unmodeled contribution, never
  silently absorbed.
- **A POSITIVE establishes:** a model fit to a subset of **one human cortical neuron's** sweeps predicts its
  **held-out-input** responses better than passive and better than a **transplanted generic model** — bounded
  evidence that a **specimen-specific** functional reconstruction of a single somatic unit is possible. It is
  **not** a circuit, in-vivo, longitudinal, whole-brain, identity, or consciousness claim.
- **A NEGATIVE (pre-registered, preserved):** (i) OBRI ties the **population-template** → the predictable
  part is **generic class behavior**; individual-specific function not recoverable from somatic CC at this
  level/model (a scoped boundary, like R4). (ii) OBRI predicts within-type but fails on held-out **protocol
  type** → generalization is **protocol-bound** (the honest F2 mismatch). (iii) Nothing beats passive → the
  machinery earns nothing on these cells. All outcomes are written up; negatives are findings.
- **Evidence tags** (`FIDELITY_SYNTHESIS` vocabulary): results are **(bio-measured)** targets, model-derived
  predictions; graded [ESTABLISHED]/[SUGGESTED]/[HYPOTHESIZED]; no simulation promoted to reconstruction.

---

## 8. Prior art (single-neuron prediction benchmarks — reproduce vs novel)

| Work | What it did | Reproduce / Novel here |
|---|---|---|
| **Jolivet, Kobayashi, Gerstner et al. — INCF Quantitative Single-Neuron Modeling Competition (2007–09)** | Γ coincidence-factor ranking of reduced models (GLIF/SRM/AdEx) predicting cortical spike times from noisy current, to ~intrinsic reliability | **REPRODUCE** the metric (Γ), noise-driven held-out, reduced-model family. **NOVEL:** leakage-safe **cross-protocol-class** held-out + **population-template individual-specificity** control (the competition ranked *methods*, not individual-specific reconstruction). |
| **Teeter et al. 2018 — Allen GLIF catalog** (Nat Commun 10.1038/s41467-017-02717-4) | GLIF models fit to Allen cells (incl. **these two** — shipped) | **REPRODUCE/USE** shipped GLIF as the published reduced reference. **NOVEL:** held-out-protocol-class curve + population-template per cell (not reported as such). |
| **Gouwens 2018 / Nandi 2022 — all-active biophysical** (10.1038/s41467-017-02718-3; 10.1016/j.celrep.2022.111176) | GA/BluePyOpt conductance fits; Nandi held out **noise within-cell**; HOF ensemble; degeneracy ackn. | **REPRODUCE-as-ceiling only on A1 cells that ship one** (not the held human cells). Degeneracy **cited as prior**, never claimed. |
| **Brette & Gerstner 2005 (AdEx); Mensi/Pozzorini/Gerstner GLM** | reduced spiking model families | **REPRODUCE** the model family (AdEx / GLM) as the OBRI reduced leg. |
| **Markram 2015 / Van Geit BluePyOpt (BBP)** | biophysical single-neuron fitting infrastructure | **REPRODUCE** the method (fit single-compartment), not a claim. |

**Gate:** a **mandatory ORKB prior-art pass** (Scientific-Intelligence PRD §5: GO / REPRODUCE-FIRST / MODIFY)
must run **before build** and confirm the novel contribution = *leakage-safe cross-protocol-class held-out-
INPUT prediction with a population-template individual-specificity control*. Preliminary verdict:
**REPRODUCE-FIRST** (Γ metric, reduced-model family, shipped Allen GLIF) **/ MODIFY** (the held-out-class +
population-template angle as the sole novelty). Not GO (bare fit duplicates Teeter/Nandi), not BLOCK
(angle new, data open+held), not DATA-REQUIRED (held cells + venv in hand).

---

## 9. Feasibility — do the 2 held cells suffice? (pilot vs A1 expansion)

**Held assets (verified 2026-11-27):** `data/raw/allen_celltypes/` — `531526539` and `488386504`, each
`*_ephys.nwb` (NWB-v1) + `*_recon.swc`; both **Homo Sapiens**; rich protocol sets (§4). Toolchain:
`EXP-MAMM-NEURON01/external/venv` → **NEURON 9.0.2** ✓, **AllenSDK GLIF simulator** (`allensdk.model.glif`) ✓.

**The 2 cells SUFFICE for a PILOT** of the within-cell held-out-input machinery: both have wide-amplitude
Long Square (Split A), Ramp + Square-2s + Short Square (Split B), and **2 noise realizations with repeats**
(Split C + intrinsic-reliability MDE). Within-cell power (sweeps/repeats) is real; the full metric +
leakage + MDE harness can be validated and pre-registered on these 2 cells.

**The 2 cells do NOT suffice for** (→ **A1 expansion first**, `CONTINUOUS_REPLENISHMENT` A1, N~20–50):
1. **A statistically meaningful population-template** — n=2 gives only one transplant pair; a population
   median (held cell excluded) is undefined.
2. **Any cross-cell / cross-cell-type claim** — 2 cells, both human; no type contrast, no across-cell CI.
3. **The all-active ceiling baseline** — neither held cell ships one (§6); needs a cell that does
   (e.g. mouse Cux2 `486239338`). A1 should **prefer cells that also ship all-active models** so the
   ceiling leg is available alongside the GLIF reference.

**Recommended sequencing:** (a) **pilot on the 2 held cells** → validate harness, freeze metric +
leakage + pre-registered MDE, run Splits A/B/C with the passive + trivial + GLIF baselines and the minimal
2-cell cross-transplant; (b) **promote to the A1 corpus** for the statistically-powered population-template
and the all-active ceiling (the individual-vs-population claim).

**Toolchain notes / version lessons:**
- **Pin NEURON 9.0.2** (M2 lesson: outputs **bit-identical** across 7.8.2 / 8.0.2 / 9.0.2 — reproducible;
  `M2_VERSIONFIX.md`). Record AllenSDK + NEURON versions + commit hash in the run record.
- **`allen_loader.py` currently exposes only Long Square** → extend to Ramp / Noise / Short Square /
  Square-2s. **Preserve the SI-unit quirk** (NWB-v1 stores Volts/Amps directly; the HDF5 `conversion` attr
  is spurious — do **not** apply it; loader note is load-bearing).
- `allensdk.core.cell_types_cache` has a **numpy-compat import break** (`VisibleDeprecationWarning` removed
  in newer numpy) → pin numpy or monkeypatch at launch. The **GLIF path and direct h5py loader are
  unaffected**, so the pilot is not blocked.

---

## 10. What must pass independent DESIGN review before build

1. **Distinctness confirmed** — endpoint = forward held-out-**input** prediction, not M2 feature-matching,
   not M3/E2 conductance identifiability (§1).
2. **Leakage spec + holdout-per-claim frozen** — per-cell, per-split sweep manifest committed **before**
   any fit; held item touches nothing in fit/selection/normalization/calibration.
3. **Pre-registered MDE computed from within-cell repeats BEFORE fits**; prediction ceiling stated.
4. **Population-template defined concretely** (2-cell transplant for pilot; A1 population-median for the
   claim) and set as a **mandatory success bar** alongside passive.
5. **Baseline availability resolved** — confirm the shipped **Allen GLIF** runs on both cells; document that
   the **all-active ceiling is A1-gated** (not shipped on held cells); perisomatic ref on 531526539 only.
6. **Metric + observation model + spike detection frozen**; NEURON 9.0.2 pinned; loader extended to all
   protocol classes with the SI-unit quirk preserved.
7. **ORKB prior-art gate run** (Teeter / Nandi / INCF-Γ reproduce-vs-novel) → GO/REPRODUCE-FIRST confirmed.
8. **Honest-scope boundaries stated; the scoped negative pre-registered** (§7).

---

## 11. Provenance / honesty footer

Design only. **No model built, no fit run, no held-out accuracy computed, no bulk download, no promotion.**
Protocol enumeration + model-availability + toolchain checks performed **2026-11-27** on the held data
(`data/raw/allen_celltypes/`, both cells **Homo Sapiens**) and the Allen Brain-Map API
(`neuronal_models` → GLIF×{2,5} + perisomatic×{0,1}, **no all-active** on either held cell). Boundaries held:
functional prediction ≠ reconstruction ≠ consciousness/identity; single-compartment somatic only; `[MEASURED]`
targets vs `[INFERRED]`/model-derived predictions; preserve negatives; distinguish reproduce (Γ metric,
reduced-model family, shipped Allen GLIF) from the novel contribution (leakage-safe cross-protocol-class
held-out-input prediction + population-template individual-specificity control). A **bounded negative is a
valid, pre-registered outcome.**

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

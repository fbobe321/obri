# EXP-CIRCUIT-RECON — Synaptic-Transmission Reconstruction Benchmark (DESIGN)

**Workstream B2 (small-circuit reconstruction), scaling up from the closed single-neuron B1
(`EXP-NEURON-RECON`).** Date: 2026-11-27.
**Status: DESIGN ONLY.** No model built, no TM fit run, no held-out error computed, no download
(data already HELD locally). Design → independent DESIGN review → fit-script → script review → run.
Director/owner-gated per the standing consequential-result discipline.

**Governing docs:** `docs/CONTINUOUS_REPLENISHMENT_2026-11-27.md` (B2 row + operating model),
`experiments/EXP-NEURON-RECON/` (B1 validated harness + its operating-point-matched-control lesson),
the SynPhys measurement-necessity body (`experiments/EXP-SYNPHYS-WEIGHTS`, `EXP-SYNPHYS-CEILING`,
`EXP-SYNPHYS-RICHER`, `EXP-SYNPHYS-M6`).

---

## 0. One-line thesis

> Take a **real cortical synaptic connection** (pre→post) with measured multi-frequency
> short-term-plasticity physiology, fit a **Tsodyks–Markram (TM) STP model** to a **SUBSET** of its
> stimulation conditions (some induction frequencies / recovery intervals), and test whether the
> connection's **OWN measured STP** predicts its postsynaptic per-pulse response to **WITHHELD**
> stimulation conditions — better than a static-weight floor **and, decisively, better than a
> population / within-type average STP template** (another pool of connections' STP applied here).

The mission question is NOT "is efficacy/STP type-predictable?" (that is the SynPhys *predictability*
body, which returned negatives — §2). It is the **forward functional-reconstruction / measurement-payoff**
question: **does a connection's OWN measured per-connection STP buy held-out functional-prediction
payoff over a population/type template?** This is the synaptic-transmission analog of B1's
individual-neuron-vs-within-type-template test — one hop, pre→post, not a multi-neuron circuit (§6).

---

## 1. FEASIBILITY VERDICT — **FEASIBLE on the HELD SynPhys medium DB** (real schema counts)

Inspected `${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite` (6.9 GB, read-only). The Allen
multi-patch protocol is present and recoverable per connection. **Verdict: feasible — a leakage-safe
held-out-frequency (and held-out-recovery) split is directly supported by the held data.**

### 1a. The join path (verified, indexed)
Per-pulse measured amplitude and its stimulation condition are joinable per synapse:
- `synapse` (3,280 detected synapses) → `pair` (`pair_id`, `experiment_id`, `distance`).
- postsynaptic response: `pulse_response` (23.2 M rows; `pair_id` [indexed], `stim_pulse_id` [indexed],
  `ex_qc_pass`/`in_qc_pass`) → `pulse_response_strength` (2.07 M measured per-pulse amplitudes:
  `pos_amp`/`neg_amp`, sign-appropriate, + baseline fields).
- presynaptic stimulus condition: `pulse_response.stim_pulse_id` → `stim_pulse` (`recording_id`
  [indexed], `pulse_number` [0-indexed], `previous_pulse_dt`) → via `patch_clamp_recording.recording_id`
  → **`multi_patch_probe` (`induction_frequency`, `recovery_delay`)** [both indexed].
- `cell` (`cre_type`, `cell_class`, `target_layer`) for the within-type template.

### 1b. Protocol structure (verified)
- Induction frequencies present: **10, 20, 50, 100, 200 Hz** (standard; plus negligible 1/25/150 Hz off-nominal).
- Recovery delays cluster at the nominal **0.125, 0.25, 0.5, 1, 2, 4 s**.
- Train = **8 induction pulses (`pulse_number` 0–7) + 4 recovery pulses (8–11)** — the uniform Allen
  multipatch train (pulse# 0–11 each ≈106–110 k QC responses; >11 negligible).
- Per-condition per-pulse amplitudes are ALSO pre-summarized in `dynamics.stp_all_stimuli` (JSON keyed
  by `["ic", freq, recovery_delay]` → `pulse_amplitudes` [mean, std, n]) — a cross-check/shortcut; the
  **gold path is per-pulse `pulse_response_strength`** (raw repeats → the reliability ceiling, §3d).

### 1c. Held-out split is supported — **real per-synapse counts** (QC-passing, sign-matched, ≥10 pulses/condition)

| cohort (≥10 QC pulses per condition) | # synapses |
|---|---|
| ≥ 2 distinct standard induction frequencies | **2,677** |
| ≥ 3 distinct standard induction frequencies | **1,415** |
| **full {10,20,50,100} Hz set** (primary cohort) | **897** |
| {20,50} Hz only | 1,236 |
| {20,50,100} Hz | 375 |
| ≥ 2 distinct recovery delays | **2,524** |
| ≥ 3 distinct recovery delays | **2,339** |

3,280 synapses span **1,401 experiments** (supports leave-experiment-out for the template, §3c).
(Counts regenerated at design time; the fit script re-freezes exact synapse IDs before any fit.)

**Conclusion:** the 4-frequency cohort (**897** connections, each with 10/20/50/100 Hz + multiple
recovery delays) is a clean PRIMARY cohort for a leakage-safe held-out-condition split, with the
2-/3-frequency cohorts as pre-registered secondary tiers. **No acquisition / A2 fallback is needed.**

---

## 2. PRIOR-ART GATE — **REPRODUCE-FIRST method + MODIFY framing**

- **TM STP model + cross-frequency generalization is established textbook method:** Tsodyks & Markram
  1997/1998; Markram et al. 1998; Costa et al. 2013 (*Front Comput Neurosci*, probabilistic STP inference);
  Barri et al. 2016; Ghanbari et al. 2017. Fitting TM to a subset of frequencies and predicting others is
  **not novel as a method** → **REPRODUCE-FIRST** (use the canonical deterministic TM; do not claim the
  fitting/prediction machinery as a contribution).
- **On SynPhys specifically:** Campagnola et al. 2022 (*Science*) already fit a (stochastic, generalized)
  release-and-STP model to this dataset. So even the dataset-specific STP fit is reproduce-adjacent.
- **What is defensibly NOT the published question (the MODIFY / mission contribution):**
  the **measurement-payoff framing** — does a connection's OWN measured per-connection STP give held-out
  **functional-reconstruction** payoff OVER a population/within-type average STP template, on
  **scale-normalized held-out train shape**? This is **distinct from the SynPhys *predictability* body**:
  - `EXP-SYNPHYS-WEIGHTS` asked *is PSP amplitude type-predictable?* (held-out-by-prep R² of `psp_amplitude`
    from cre/intrinsic) → excitatory ~7 %, inhibitory ~0 % (`CLM-SYNPHYS-WEIGHT-UNPREDICTABLE`).
  - its M5 extension asked *is the STP INDEX (`stp_initial_50hz`) type-predictable?* → held-out R² ≈ 0.
  - `EXP-SYNPHYS-CEILING` measured the reliability ICC of the mean amplitude (`CLM-SYNPHYS-RESIDUAL-REPRODUCIBLE`).
  None of these is a **forward per-connection reconstruction across held-out stimulation conditions**, and
  none compares **own-TM vs population-template functional prediction**. B2 is the reconstruction/payoff
  question, not the type-predictability question.
- **Verdict: REPRODUCE-FIRST (TM method, cross-frequency prediction) + MODIFY (per-connection-vs-population
  measurement-payoff framing, scale-normalized held-out reconstruction).** No novelty claimed on method;
  the only reportable contribution is the payoff number + its honest sign. **Must be re-confirmed by the
  prior-art step at review** (verify Campagnola 2022 supplements do not already report per-connection vs
  pooled held-out STP prediction).

---

## 3. DESIGN

### 3a. Model — deterministic Tsodyks–Markram STP
Per connection, known presynaptic spike times (protocol: 8 pulses at frequency *f*, then 1 recovery pulse
at delay *d*; `pulse_number`, `previous_pulse_dt`, nominal *f*/*d* from `multi_patch_probe`). TM state:
`R` (available resources), `u` (utilization). Per spike *n*: `u_n = U + u_{n-1}(1−U)·exp(−Δt/τ_fac)`;
`R_n = 1 − (1 − R_{n-1}(1 − u_{n-1}))·exp(−Δt/τ_rec)`; predicted amplitude `Â_n = A · u_n · R_n`.
Free params per connection: **{U, τ_rec, τ_fac}** (dynamics) + **A** (absolute scale). Fit by nonlinear
least squares (`scipy.optimize`, multi-start, bounded) to TRAIN-condition per-pulse amplitudes only.
(Deterministic TM is the pre-registered primary; a stochastic/quantal variant is an explicitly-flagged
secondary, NOT the headline — keep the model class fixed a priori.)

### 3b. Leakage-safe HELD-OUT split (connection-level; no pulse leakage)
Connection-level fit makes the primary split **inherently leakage-safe**: fit on some conditions of a
connection, predict OTHER conditions of the **same** connection; a held-out condition's QC pulses never
enter that connection's fit.
- **PRIMARY — held-out FREQUENCY.** 4-freq cohort (897). Pre-registered partition fixed BEFORE any fit,
  e.g. fit {10, 20, 100} Hz, **predict the full 50 Hz train** (held-out); rotate the held-out frequency
  as a pre-registered secondary (leave-one-frequency-out). Recovery pulses of fit frequencies may be used
  in the fit; the held-out frequency's pulses (induction + recovery) are test-only.
- **SECONDARY — held-out RECOVERY interval.** Fit trains + short recovery delays, **predict a withheld
  long recovery delay** (e.g. fit ≤1 s, predict 4 s) — tests τ_rec reconstruction specifically.
- **Freeze:** explicit synapse IDs, train/test condition assignment, per-condition QC-pulse lists, sign
  convention, and all normalization constants are frozen to a `frozen_manifest.json` before any fit.

### 3c. BASELINES (the B1 lesson: a population/type template is the decisive control)
Scored on the **identical** held-out condition, same pipeline / fit-budget / observation model:
1. **Static-weight floor** — no STP (constant amplitude = TRAIN mean/first-pulse amplitude). "No dynamics."
2. **★ Population-average TM template (DECISIVE CONTROL)** — TM params = aggregate (median) of OWN-fit TM
   params over **connections in OTHER experiments** (strict **leave-experiment-out**, so the template never
   sees the test connection or its co-recorded siblings), applied to this connection. This is the direct
   analog of B1's within-type donor template.
3. **Within-type TM template** — same, restricted to same pre→post `cre_type` (fall back `cell_class`) —
   isolates **individual-vs-type** (not individual-vs-global), per the B1 within-type requirement.
4. **Connection's OWN-fit TM** — the test model.

**Decisive comparison:** own-TM vs population/within-type template on the held-out condition.

### 3d. METRIC + the mandatory confound control (B1 operating-point analog)
- **Primary metric = held-out per-pulse amplitude prediction error on the SCALE-NORMALIZED train shape:**
  normalize each train by the connection's own first-pulse (or mean) amplitude, then score RMSE (and
  Pearson *r*) of the normalized 8-pulse-plus-recovery amplitude profile vs measured.
- **Why normalize (the decisive confound):** B1's positive was *excitability/operating point*, not timing;
  here the analog confound is **absolute synaptic weight / scale**. A raw-amplitude metric would reward the
  own-model merely for matching the connection's absolute strength (the static-weight axis, already known
  per `EXP-SYNPHYS-WEIGHTS` to be connection-specific) — NOT the STP **dynamics** we claim to reconstruct.
  Scale-normalization removes the static-weight advantage and **isolates residual dynamics reconstruction**,
  exactly as B1's operating-point match removed the rate/count advantage and isolated timing. **Raw
  (un-normalized) error is reported as a labeled SECONDARY, never the headline.**
- A held-out-condition template that would fire a pathological profile is handled on the normalized shape
  (no free per-condition gain is handed to the template beyond the shared first-pulse normalization — and
  that is applied identically to own and template, so it cannot favor own).

### 3e. Pre-registered MDE / power
- **Per-connection noise floor / reliability ceiling:** each condition has tens of QC repeats (`EXP-SYNPHYS-CEILING`
  found n̄ ≈ 35 recovered first-pulse repeats; multi-pulse similar) → bootstrap the within-condition
  reliability of the per-pulse normalized profile to get a **per-connection MDE** on normalized-RMSE,
  computed from held-out-condition repeats **BEFORE** any model score is read. **Below-detection** =
  |RMSE_own − RMSE_template| < MDE, counted (not dropped).
- **Cross-connection power:** the 897-connection 4-freq cohort gives a paired own-vs-template test with
  strong power; report a cluster/experiment-bootstrap 95 % CI on the mean paired Δ (grouped by experiment,
  not connection, to respect co-recording). Pre-register the per-connection table (no cherry-picking).

### 3f. PRE-REGISTERED outcomes (both honest, scoped)
- **POSITIVE (scoped):** own-fit per-connection TM predicts the held-out-frequency **normalized** train
  shape better than the population AND within-type template (paired Δ CI excludes 0, beyond MDE, majority
  of connections). Reading: *per-connection measured STP dynamics carries held-out functional-reconstruction
  payoff beyond type/population* — a bounded positive for per-edge functional measurement, **scoped to
  single-connection synaptic transmission, NOT circuit function, NOT whole-system.**
- **NEGATIVE (scoped, equally valuable):** own-TM does not beat the template on normalized shape (Δ CI
  includes 0 / below MDE) → *per-connection STP dynamics, like the static weight (`EXP-SYNPHYS-WEIGHTS`)
  and the STP index (M5), is not individually reconstructable beyond a type/population template on this
  data* — strengthens the measurement-necessity body. **A scoped negative is a valid pre-registered outcome.**

---

## 4. SCOPE / HONESTY (binding)
- **Two-neuron, one hop (pre→post), not a circuit.** This is synaptic-transmission reconstruction, the
  smallest B2 step up from B1; it is **not** a multi-neuron microcircuit and must never be reported as one.
  "Small-circuit" = a measured pre→post connection; multi-neuron circuit function remains queued (needs A2).
- **Measured params are from the HELD Allen SynPhys medium DB** (mammalian cortex) — mechanism-TESTING in a
  ground-truth system; **does not transfer to C. elegans** (per the whole SynPhys body's standing caveat).
- **Reconstruction ≠ function ≠ whole-system.** Predicting held-out PSP trains of one connection says
  nothing about circuit output; state this explicitly in any result.
- **Detection-censored:** only detectable+fit synapses enter → a LOWER BOUND, as in `EXP-SYNPHYS-WEIGHTS`.
- **Preserve the scoped negative;** no "proved"; held-out + per-connection uncertainty; the template (not
  just the static floor) is the bar that decides the claim.
- Resource: **CPU-only, light** (TM fit over ≤~900 connections × a handful of conditions is seconds–minutes
  of `scipy.optimize`; the DB read is the only heavy step, indexed). No GPU, no bulk download, no agents,
  bounded ≈30 min total. Detached/checkpointed per standing rule.

---

## 5. WHAT MUST PASS INDEPENDENT **DESIGN** REVIEW BEFORE BUILD
1. **Confound sign-off:** confirm scale-normalization is the correct B1-analog control and that it cannot
   itself favor own-vs-template (the shared first-pulse normalization is applied identically to both).
   Confirm raw-amplitude error is secondary-only.
2. **Template construction:** leave-experiment-out is the correct leakage closure for the population/within-type
   template (verify cells never cross experiments, as the SynPhys body established); within-type template
   `cre_type` coverage is adequate on the 897 cohort (report fallback to `cell_class`).
3. **Split integrity:** the frozen held-out frequency/recovery partition truly excludes test-condition QC
   pulses from the per-connection fit; recovery-pulse handling across fit/test conditions is unambiguous.
4. **MDE provenance:** per-connection MDE is computed from held-out-condition repeats BEFORE any model score
   is read; below-detection counted; the cross-connection CI is grouped by experiment (not connection).
5. **Model class frozen a priori:** deterministic TM primary; stochastic/quantal only as flagged secondary;
   multi-start/bounds fixed before fitting.
6. **Prior-art re-confirmation:** verify Campagnola 2022 supplements (and Costa/Barri) do not already report
   per-connection-vs-pooled held-out STP prediction on SynPhys; if they do, downgrade to pure REPRODUCE and
   re-scope the contribution.
7. **Distinctness sign-off:** reviewer confirms B2 is genuinely distinct from `EXP-SYNPHYS-WEIGHTS`/M5/CEILING
   (forward reconstruction/payoff, not type-predictability).

On GO: build the fit script → independent **script** review (same discipline as the SynPhys runs) → run →
adversarial result review before any ORKB claim.

---

*Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>*

## REV2 (2026-11-27) — design review NO-GO (point 3) fixed: make it a TM-GENERALIZATION / reconstruction-fidelity claim, not "measured beats unmeasured"
Independent review: harness/normalization/leakage/MDE all SOUND, but the decisive endpoint as written (own-fit TM vs type/population template) is a **near-tautological restatement of the registered M5 negative** (STP ~0% type-predictable → type template worthless by construction → own>template pre-ordained), and the 50 Hz split is dense-condition INTERPOLATION (maximally guaranteed). Fix (both applied, binding):
1. **New CO-DECISIVE baseline — own-nearest-raw-measurement:** predict the held-out condition's normalized profile from the connection's OWN nearest measured frequency/recovery (raw normalized shape, NO TM fit). The registrable claim = **own-fit TM beats the connection's own-nearest-raw-measurement** (isolates mechanistic cross-regime reconstruction value from mere connection idiosyncrasy, which M5 already implies). Population + within-type templates retained as CONTEXT, not the decisive bar.
2. **PRIMARY split = genuine EXTRAPOLATION** (TM transfer can fail → falsifiable): fit {10,20,50} Hz → predict **200 Hz** (outside the fit envelope) AND/OR held-out-RECOVERY τ_rec extrapolation (fit ≤1 s → predict 4 s). The 50 Hz interpolation split is DEMOTED to a labeled sanity check.
- Registrable B2 claim: *per-connection STP params fit on one regime reconstruct a WITHHELD regime beyond the connection's own nearest raw measurement AND beyond a type template, within the per-connection reliability ceiling* — distinct from M5, genuinely falsifiable (own-TM can lose to own-nearest-measurement if TM doesn't capture the connection's cross-regime dynamics).
- Pre-reg carryovers (review): normalize by own multi-repeat first-pulse MEAN (not single noisy pulse); confirm within-type template coverage on the 897 cohort + cell_class fallback; identical fit budget own vs template; MDE on normalized-profile reliability from held-out-condition repeats; below-detection as a distinct bin.
**Status: rev2 build-ready (review said the rest needs no re-litigating). Next = BUILD + RUN → result review before any promotion.**

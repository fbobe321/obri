# OBRI — Biological Reconstruction Gap Analysis (Flagship C, DRAFT 2026-11-19)

**Framing (owner directive):** a biological-checkpoint **feasibility + evidence-gap assessment** — NOT a claim of
successful biological reconstruction. Synthesizes OBRI's reviewed negatives into: the most consequential MISSING
measurements, WHERE they might be obtained, and which EXPERIMENTS could distinguish competing explanations.
Prioritize ACTIONABLE measurements + ACCESSIBLE data over synthetic work. Preserve negatives.

**Status:** COMPLETE. OBRI-internal synthesis grounded in the registry; "where to obtain" grounded in two
verified ORI evidence searches (`EVIDENCE_functional_weights.md`, `EVIDENCE_longitudinal_tracking.md`; director
spot-checked Allen SynPhys S3, Campagnola 2022, DANDI:000351, Marks & Goard 2021, UnitMatch 2024, Allen
Visual-Behavior S3 — all live). No fabricated citations.

## 1. What OBRI has actually established (the convergent result)
Three independently-reviewed CAUSAL-TWIN results converge, and the broader record sharpens them:
- **A synaptic wiring diagram does not predict responses to unseen interventions.** CELEGANS01: a linear
  connectome-propagation twin is *falsified* (loses to a stimulus-only baseline on held-out stimulated-neuron
  identities; beats only a degree-null). Scoped to the linear model class.
- **An expression-predicted extrasynaptic connectome does not rescue it.** CELEGANS02: adding Bentley-2016
  monoamine+neuropeptide layers, the fitted weights collapse to **exactly zero** — the prior *worsens* the fit.
- **Single-cell structure→function is under-identified at current registration precision.** FISH01: the gate
  STOPPED the validated same-animal claim; the exploratory held-out-response test was a weak negative.
- **Individual-specific functional information is real but not captured by shared structure, and does not
  transfer across time.** IBL01 (effect reproduces across animals, frozen decoder fails, individual-gap +0.105);
  NL03/NL04 + AJILE12 (week-apart transfer fails without recalibration).
- **Same-session individual-neuron information IS partly recoverable** (ALLEN01, held-out ΔR²=+0.146) — the
  positive that bounds what is reconstructable from incomplete data *within* a session.
- **In silico, a circuit checkpoint round-trips and the critical missing biological quantity is named:** BWSI/
  CHKPT work points to the **presynaptic release factor / functional synaptic weight** (EM contacts ≠ weight;
  gene expression ≠ weight) as the measurement a valid checkpoint would require but no dataset currently supplies.

## 2. Competing explanations for WHY structure is insufficient (what the gap must distinguish)
| # | Hypothesis | What would confirm / refute it |
|---|---|---|
| H1 | Missing variable = **measured functional synaptic WEIGHTS** (EM/expression ≠ weight) | A dataset with MEASURED weights + function in the same prep: do measured weights predict unseen responses where EM/expression failed? |
| H2 | Missing variable = **extrasynaptic / neuromodulatory STATE** (dynamic, not in any static wiring) | Concurrent neuromodulator-biosensor + activity: does measured neuromodulatory state close the gap? |
| H3 | Missing variable = **intrinsic cellular / biophysical state** (per-cell excitability) | Per-identified-cell biophysical measurements added to the connectome prior |
| H4 | Relevant info is **individual- and time-specific** — needs longitudinal same-neuron data we lack | Chronic same-neuron functional tracking: does an individual functional checkpoint persist + recover? |
| H5 | The MODELS are too simple (linear) — richer model class extracts more from the SAME data | Nonlinear / state-dependent model on the existing C. elegans data BEFORE concluding a data gap |

**H5 is the cheapest to test and must be ruled out first** — CELEGANS01/02 are explicitly scoped to the linear
model class, so a richer model on the same data is a prerequisite control before declaring any *measurement* gap.

## 3. Most consequential missing MEASUREMENTS (ranked by how much they'd resolve)
1. **Measured functional synaptic weights paired with function in one preparation** (resolves H1 — the
   BWSI-named critical gap).
2. **Measured neuromodulatory / extrasynaptic state concurrent with activity** (resolves H2 — the CELEGANS01/02
   interpretation).
3. **Longitudinal same-neuron functional tracking across days–weeks** (resolves H4 — the individual-checkpoint
   persistence question; IBL00 showed IBL can't supply it).
4. **Per-identified-cell intrinsic biophysical parameters** (resolves H3).

## 4. Where these might be obtained (verified accessible routes)
ORI earning its keep — real, license-checked, access-proven data (not simulations):
- **H1 — measured functional synaptic WEIGHTS → Allen Institute Synaptic Physiology (`aisynphys`).** Multipatch
  PSP amplitude + short-term plasticity + CV between *identified* cell pairs — the measured PSP **is** the
  weight. Verified: `synphys_r2.1_small.sqlite` serves HTTP 206 (`SQLite format 3`, 176 MB); Campagnola 2022
  *Science* `10.1126/science.abj5861`, Seeman 2018 *eLife* (CC-BY). **Caveat:** mouse/human cortical **slice**,
  sampled pairs — not a whole small nervous system.
- **H2 — measured neuromodulatory STATE → GRAB-DA / dLight biosensor DANDI sets (CC-BY-4.0):** `000351`
  (Jeong 2022), `001552`, `001084`, `001038`, `000971`. Biosensors mature (dLight, GRAB-DA/5HT verified).
  **Caveat:** regional/bulk photometry = neuromodulator STATE, **not** per-synapse signed modulatory weight (the
  exact quantity CELEGANS02 needed is in no verified open dataset).
- **H4 — longitudinal SAME-NEURON tracking:** (i) **Allen Visual Behavior 2P** — same cells across 3–11 daily
  sessions (`cell_specimen_id`) **with a learned go/no-go task** (anon S3 verified HTTP 200) — the only open set
  pairing same-cells-across-days with a *learned behavior*; (ii) **Marks & Goard 2021** (Nat Commun
  `10.1038/s41467-021-25436-3`) — same V1 cells over **5–7 weeks**, Dryad `10.25349/D9M606` **CC0 ~14.5 GB**
  (best immediately-scriptable); (iii) **UnitMatch** (van Beest 2024, Nat Methods `10.1038/s41592-024-02440-1`)
  — electrophysiological same-unit matching across chronic Neuropixels up to **235 days** (code/demo CC-BY).
- **Structure↔function in one animal → MICrONS** (func `DANDI:000402` CC-BY; struct BossDB). But the weight
  stays **EM-predicted** — it *tests*, does not *fill*, the gap.

**The structural gap, stated precisely:** **no open archive pairs MEASURED functional synaptic weights with
whole-circuit function in one small-nervous-system preparation.** That absence is the gap. And **human
same-neuron chronic tracking is essentially unavailable in open data** — the core data blocker for OBRI's human
individual-reconstruction goal (open human data tops out at same-array BrainGate / same-individual AJILE12 ECoG).

## 5. Distinguishing experiments (forward opportunities)
- **(Control, do FIRST) Richer-model test on existing C. elegans data** — nonlinear / state-dependent propagation
  on the SAME held-out identities, to rule out H5 (models-too-simple) before claiming any *measurement* gap.
  No new data; cheap; reuses CELEGANS01/02 cache.
- **Measured-vs-predicted WEIGHT test (Allen SynPhys)** — does a model with MEASURED PSP weights + STP predict
  held-out paired responses better than the same model with EM-contact / connection-probability weights? The
  direct H1 test CELEGANS01/FISH01 could not run. Bounded, accessible.
- **Individual functional-checkpoint PERSISTENCE test (Allen Visual Behavior 2P / Marks & Goard)** — define the
  individual checkpoint as the *persistent component vs the drifting component* of same-neuron activity across
  days, and test recovery at day N+k. Extends ALLEN01's same-session positive + IBL01's shared-vs-individual
  split to same-neuron, across-day resolution — exactly what was DATA-BLOCKED in ALLEN01. Tests H4.
- **Neuromodulatory-state input test (GRAB-DA)** — whether measured neuromodulator state improves prediction;
  honest ceiling = state, not per-synapse weight (H2, partial).

## 6. Highest-value new biological research opportunities (ranked)
1. **Measured-vs-proxy synaptic-function test on Allen Synaptic Physiology — ✅ DONE + REVIEWED (EXP-SYNPHYS01,
   `8d503ea`; review `f57ccb1`).** Mixed, mission-relevant result: a clean STRUCTURE/FUNCTION dissociation —
   cell-type/anatomy proxies predict *who connects* (AUC 0.709) but explain only ~7.5% of connection-*strength*
   variance (~92% residual, an upper bound incl. noise), and measured physiology adds real **rank** information
   about strength beyond proxies (Spearman 0.32→0.57, CI-separated) though not calibrated magnitude. **Consistent
   with H1** (structure/type proxies do not suffice for function; measured functional properties carry part of
   the missing information) — NOT proof; a cortical-slice *mechanism* result; psp ≠ single-synapse weight;
   persistent individual state NOT addressable here.
2. **Individual functional-checkpoint persistence across days (Allen Visual Behavior 2P + Marks & Goard CC0).**
   Directly advances the primary mission (individual-specific *persistent* information) at the resolution that
   was data-blocked; reframes "representational drift" as the persistent-vs-drifting decomposition a checkpoint
   must capture.
3. **(Prerequisite control) Nonlinear/state-dependent C. elegans model on existing data** — must rule out H5
   before any measurement-gap claim is defensible.
4. **Named data blocker to carry, not paper over:** human same-neuron chronic tracking is open-data-unavailable;
   the human individual-reconstruction goal is measurement-blocked until such data exists (clinical chronic
   imaging/ephys) — an honest limit, not a to-do we can satisfy now.

## 7. UPDATE — the synaptic-measurement arc (SYNPHYS01 → SYNSNN03) + the three-fidelity reframing (2026-11-19)
The H1 thread was pursued end-to-end on measured Allen Synaptic Physiology; the result reframes the whole gap:
- **SYNPHYS01** (reviewed): measured synaptic FUNCTION carries information structural/cell-type proxies miss —
  but modestly (proxies predict *who connects* AUC 0.71 far better than *how strong*, ~7.5% of strength variance).
- **SYNSNN01** (reviewed): a measured-physiology spiking synapse CHECKPOINTS cleanly (persistent params bit-exact
  across a fresh process; restored-vs-reset separates durable identity from transient state) — BUT the underlying
  release parameters are DEGENERATE: **n_release_sites × Pr — only the product is identified.**
- **SYNSNN02** (reviewed, caveated): trial-to-trial VARIANCE (MPFA) can break that degeneracy in-silico — but the
  real-data check was model-internal (circular), and the gain was rank-only.
- **SYNSNN03** (adversarially reviewed): a synthetic-ground-truth, mismatched-model calibration test showed
  variance-based recovery is **fragile and can be CONFIDENTLY WRONG** under realistic departures (non-binomial
  release, noise, heterogeneity), and that SYNSNN02's rank metric OVERSTATED recoverability. The precise
  safe-operating conditions are departure-model-specific and NOT sharply established.

**Net:** we can reproduce + checkpoint synaptic *behavior*, but reliably recovering true internal *parameters*
from feasible single-condition measurements is not established — the degeneracy is real and variance alone is
not a robust fix.

**The reframing — three fidelities (central to Project V):** Parameter fidelity (recover true params) vs
Functional fidelity (behaves like the original) vs **Adaptive fidelity (keeps LEARNING like the original)**. We
may not need exact parameter recovery for functional emulation — UNLESS different hidden parameters produce
identical initial behavior yet DIVERGE during learning, in which case reconstructing *that particular brain*
requires measuring whatever governs the divergence. **Establishing whether functional equivalence implies
adaptive equivalence is now the pivotal question** (see `MEASUREMENT_DESIGN_FEASIBILITY.md`). The measurement
question also shifts from "more statistics from one recording" to "the smallest COMBINATION of ORTHOGONAL
measurements" (direct optical quantal analysis, within-synapse Ca-MPFA, multi-frequency, pharmacology) — most of
which are NOT in the accessible Allen tier and need other datasets (`MEASUREMENT_DESIGN_EVIDENCE.md`, in progress).

## 8. UPDATE — overnight campaign (DURST01 + CKPT-MIN01 + SYNSNN05, 2026-11-20)
See `docs/OVERNIGHT_REPORT_2026-11-20.md` (full). Campaign conclusion (all adversarially reviewed): **the minimum
sufficient checkpoint is C1 (mean+STP) for FUNCTIONAL fidelity, but C2 (+RELEASE STATISTICS) for ADAPTIVE fidelity
— conditionally on plasticity reading per-trial release variance nonlinearly; this survives config-blind
multiplicative homeostasis + prolonged learning.** Release statistics are thus the mission-critical variable, and
(DURST01, REAL optical data) direct optical measurement **reduces but does not eliminate** the n×Pr degeneracy
(with its own SNR/threshold limits). Open gaps: n-vs-Pr factorization (needs spatial super-resolution) and the
plasticity operating-regime (determines whether C2 is even required). Best next experiment: measurement-COMBINATION
identifiability-with-calibration (GO).

## 9. UPDATE — measurement-COMBINATION identifiability (MMCOMBO01, REAL-data-first, 2026-11-20)
See `docs/research/MMCOMBO01_RESULTS.md` (full). Adversarially reviewed — **STANDS-WITH-MODIFICATIONS** (one MAJOR
baseline artifact found and fixed; see below). Directly answers the §8 "best next experiment."

**Coexistence first (the owner's hard constraint).** A measurement combination is real-data-supported ONLY where
the modalities genuinely coexist on the SAME biological connection. Verified: optical variance + within-synapse
Ca-sweep coexist per Dürst bouton (27); electrical variance + STP coexist per Allen pair (745). **The combination
OBRI most wants — optical + electrical + STP + Ca on ONE synapse — does NOT exist in open data.** It is reported as
an explicit MISSING measurement, never fabricated by merging different synapses' modalities.

**On real data, combining helps but does not resolve.** Where modalities coexist, adding a within-synapse Pr-lever
turns an *unidentified* release statistic (single-state n unbounded) into a *finite, partially-calibrated* one, and
lifts held-out-observation coverage: **Dürst optical+Ca 0.19→0.81** (the clean primary result, both arms fairly
resampled); **Allen electrical+STP 0.58→0.75** (fair baselines). **Preserved negative: neither reaches the nominal
0.95** — residual model mismatch (non-binomial/correlated release, quantal variability, Allen summary-stat
coarseness) keeps the binomial combination under-calibrated. Absolute n stays weakly pinned (wide CIs); the robust
gain is *uncertainty reduction + improved-but-imperfect calibration*, not parameter recovery.

**Review MAJOR (fixed, preserved honestly).** An earlier version reported the Allen single-modality baseline at
**0.00** coverage. The independent reviewer traced this to a **zero-width-CI artifact** — the single arm used
un-resampled point estimates while the multi arm bootstrap-resampled, so the two were not apples-to-apples. Fixed:
the single arm now resamples its reference state with the identical parametric bootstrap, giving the FAIR
**0.58→0.75** (≈+0.16 gain), not the inflated 0.00→0.75. The *direction* (combining helps) was unchanged, but the
Allen *magnitude* was far smaller than first reported. Lesson logged alongside SYNSNN03's "confidently wrong":
**a baseline that cannot be resampled is not a zero — it is an un-measured interval; never let an artifactual 0.00
inflate a gain.**

**What this contributes to the measurement specification.** OBRI is converging on a *measurement spec* for
biological reconstruction — which observations, at what precision, with what calibrated uncertainty, preserve
function AND learning. MMCOMBO01's entries: (a) a **within-synapse Pr-lever** (Ca-sweep optically / multi-frequency
STP electrically) on the variance channel is the real-data-validated move from *unidentified* to *finite +
partially-calibrated* release statistics — **GO**; (b) **co-registered optical + electrical+STP on the SAME
synapse** is the highest-value NEW measurement (the missing combination; synthetic feasibility supports it) —
**GO**; (c) do NOT expect calibration from amplitude/variance alone (coverage stays sub-nominal) — pair the
Pr-lever with an **orthogonal n channel** (spatial super-resolution of release sites) and report coverage, not R²
— **MODIFY**; (d) merging different synapses as one, or any biological parameter-recovery claim — **NO-GO**.

## 10. UPDATE — is the residual miscalibration DISPERSION or BIAS? (BIORECON01, REAL-data-only, 2026-11-21)
See `docs/research/BIORECON01_RESULTS.md` (full). Directly decomposes MMCOMBO01's §9 preserved negative
(combined coverage stayed sub-nominal: Dürst optical+Ca 0.81, Allen electrical+STP 0.75 vs 0.95). The open
question MMCOMBO01 left: is that residual a **repairable dispersion** problem (intervals too narrow, fixable
with honest wider intervals from the *same* measurements) or an **irreducible structural bias** (needs a
genuinely orthogonal measurement)? This is exactly what decides whether an orthogonal real measurement is
REQUIRED for calibration.

**Method:** grouped (by-synapse) split-conformal on REAL held-out observations. For each held-out observation,
`mu` = binomial variance-mean POINT prediction (INFERRED), `V_obs` = MEASURED release-variance. Repair A =
symmetric conformal rescale centered on `mu` (dispersion only); Repair B = global recenter (median residual) +
rescale. The scalar correction is learned on TRAIN synapses and tested on DISJOINT held-out synapses
(cluster-bootstrap CIs). REAL-only — no simulation; calibration learned only from MEASURED residuals (no
parameter-recovery claim; MMCOMBO01/SYNSNN02 circularity discipline).

**Result (REFRAMED per external adversarial review — STANDS-WITH-MODIFICATIONS, no BLOCKERs; the original
"REPAIRABLE DISPERSION not bias" headline was retracted as a conformal tautology):** a scalar overdispersion
correction restores ~nominal **MARGINAL** held-out coverage (Dürst 0.815→0.963; Allen 0.745→0.951) **at a
channel-dependent width cost (1.37× optical, 3.05× electrical).** **RETRACTED:** "no recentering → no bias"
(coverage is center-invariant by conformal construction — proven by the reviewer) and "transfers across synapses
→ no heterogeneity" (**contradicted** by the conditional per-synapse coverage, which the marginal number masks:
**Allen ~16% of synapses <0.80 coverage, min 0.00; Dürst ~11% <0.80, min 0.50**). The misprediction is
**heavy-tailed / heterogeneous** (Allen std(z)≈10, max|z|≈487, extrapolation failures; Dürst driven by ~1–2
outlier boutons, its own dispersion diagnostic 0.86<1 not supporting a uniform "too-narrow" story). The genuinely
non-trivial content is the **width cost** (the electrical amplitude channel pays ~3× — the quantitative face of
MMCOMBO01's "n finite but poorly pinned", median n-CI width 43.5). Minor: Allen's predictive SD uses a parametric
bootstrap of summary-stat noise (not strictly "sim-free", though no synapse generator is fabricated).

**What it contributes to the measurement spec (corrected):** **MARGINALLY-calibrated predictive intervals ARE
achievable from the same already-combined measurements at a width cost** — a cheap honesty patch. But this does
**NOT** show "no orthogonal measurement needed": conditional per-synapse calibration FAILS for a sizable minority
of synapses, the misprediction is heterogeneous, and honest marginal calibration already costs ~3× width
electrically. So an orthogonal real measurement (spatial super-resolution of release sites; co-registered
optical+electrical) is valuable for **conditional calibration AND precision** — this **strengthens**, not weakens,
§9's "pair with an orthogonal n channel (MODIFY)". Net addition to the spec: (e) report **conformal-calibrated
MARGINAL** intervals with their **width cost** as an honesty floor, but prioritize an orthogonal channel to fix
**conditional** (per-synapse) calibration where it fails — **GO**.

## 11. UPDATE — H5 (models-too-simple) control: does a richer model rescue the connectome? (CELEGANS03-H5, 2026-11-21)
See `docs/research/CELEGANS03_H5_RESULTS.md` (full). This runs the §2/§5 **"do-FIRST"
control**: CELEGANS01/02 falsified the connectome twin only within the **linear** model
class, so before any *measurement*-gap claim is defensible, a richer model on the SAME data
must be ruled out. Reuses the CELEGANS01 cache + the identical leakage-free held-out-
stimulated-IDENTITY protocol + the same baselines (5-fold over 144 identities; exact
29-identity reproduction matched the committed numbers **bit-for-bit**: stimulus_only
0.12909, linear twin 0.07373).

**Method:** a regularized MLP (weight decay + dropout + inner-validation early stopping) on
**connectome-structure features only** (multi-order signed linear propagation, direct/2-/3-
hop reachability, gap-junction propagation, a genuinely **nonlinear saturating `tanh`
propagation**, node degree) — plus flexibility controls (`mlp_stim` on target-
responsiveness only; `mlp_conn_stim` on both). Capacity swept {8,24,64} hidden; train-vs-
held gap reported.

**Result — H5 REFUTED.** Held-out amp-Spearman: **stimulus_only 0.123** [0.106,0.140] >
mlp_stim 0.069 > mlp_conn_stim 0.059 ≈ linear_twin 0.056 > **mlp_conn 0.017** [0.000,0.033].
Every connectome-based model LOSES decisively to stimulus_only (V1 `mlp_conn`−`stimulus_only`
Δ=−0.106 CI[−0.133,−0.080]); the nonlinear connectome model is **worse** than the linear
twin (V3 Δ=−0.039 CI-excludes-0); adding connectome features to a matched flexible model
adds **nothing** (V2 `mlp_conn_stim`−`mlp_stim` Δ=−0.010 CI[−0.027,+0.007]). Stable across
capacity (sweep flat, all ≪ stimulus_only); **no overfit** (train≈held).

**What it changes:** CELEGANS01's failure is **NOT a models-too-simple artifact** — it is
not fixable by model complexity on the same data. The best held-out predictor remains the
*response* neuron's average responsiveness, not the connectome path to it: the signature of
a **real measurement/structure gap**. H5 is ruled out; this **strengthens** (does not prove)
the measurement-gap explanations H1 (functional weights) / H2 (neuromodulatory state) / H3
(intrinsic state) over "just needs a better function approximator." In-silico capacity
control only; a fitted model is not recovered wiring/weights; the negative is the finding.

## Honesty boundary
Feasibility + evidence-gap assessment only. No claim of successful biological reconstruction. Evidence classes
never collapsed; synthetic ≠ biological validity; decoding ≠ memory; EM contacts ≠ functional weight;
gene expression ≠ weight; calcium ≠ spikes; cross-animal ≠ same individual. Negatives preserved as the finding.

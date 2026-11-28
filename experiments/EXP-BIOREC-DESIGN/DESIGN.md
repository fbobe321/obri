# EXP-BIOREC-DESIGN — Individual Neural-Response Reconstruction via an Individual-Parameterized Spiking Antennal-Lobe Circuit

**Track 2 (Individual Biological Reconstruction) deliverable — DESIGN ONLY, no heavy compute.**
Owner directive (`docs/OVERNIGHT_CAMPAIGN_2026-11-21.md` Track 2): design ONE bounded, falsifiable
experiment toward a biologically-constrained reconstruction of INDIVIDUAL differences, combining
individual-specific neural measurement + stable behavioral differences + observability/identifiability
limits + a plausible circuit-level spiking model + the biological mechanism needed to preserve
individual differences. Builds on `BIO_RECONSTRUCTION_GAP.md`, the CELEGANS01/CELEGANS03-H5 negatives,
and the `EXP-FLYIND30` eligibility + data audit + R2 pre-registration.

**Status:** DESIGN (pre-registration draft). Not executed. No held-out neural target accessed.

---

## 0. The one-line idea

Fit an individual-specific **spiking antennal-lobe (AL) circuit** to a subset of each fly's **measured
per-glomerulus odor responses**, where individuality enters ONLY through a handful of **inferred
per-glomerulus gain parameters** on a **shared (population) circuit scaffold**, and test whether that
individual model reconstructs the **same fly's responses to HELD-OUT ODORS** better than (a) the shared
population model and (b) a **wrong-individual** parameterization. The held-out-**odor** split keeps the
fly — hence its imaging date/rig/staining batch — **fixed** across train and test, which structurally
removes the imaging-date batch confound that dominated the behavioral arm (`EXP-FLYIND30` R2).

This is the ONE form of individual reconstruction the `EXP-FLYIND30` R1 eligibility report deemed
reachable ("held-out-ODOR neural-fingerprint generalization, optionally anchored to the AL generative
model"), promoted here to a **generative spiking-circuit** model with explicit identifiability bounds, a
nested claim hierarchy, and a wrong-individual control.

---

## 1. The specific question (falsifiable)

> Does an **individual-specific spiking AL circuit**, whose individuality is carried entirely by inferred
> **per-glomerulus ORN→PN gain** parameters on a **shared, population circuit scaffold**, reconstruct an
> individual fly's **measured glomerular calcium responses to HELD-OUT ODORS** — and does it require the
> **circuit structure** (lateral inhibition + DoOR combinatorial input), or does a **structure-free
> per-glomerulus gain fingerprint** suffice?

Three NESTED claims, tested in order; the headline is the HIGHEST one that survives:

- **C0 (null):** No individual information generalizes to held-out odors — the matched individual model
  does not beat the shared population model.
- **C1 (individual fingerprint):** Per-glomerulus individual gains predict held-out odors better than the
  shared model AND better than the wrong-individual control — but a **structure-free** per-glomerulus
  linear-gain model already captures it (the circuit adds nothing). Individuality = a static
  per-glomerulus scaling fingerprint.
- **C2 (circuit-constrained individual reconstruction):** The **spiking circuit** with individual gains
  beats BOTH the shared model AND the **structure-free individual-gain** model on held-out odors — i.e.
  the circuit's nonlinear structure (lateral inhibition, DoOR combinatorics) is **load-bearing** for
  reconstructing that individual's responses to new odors. Only C2 is non-trivial evidence toward a
  mechanistic individual reconstruction.

**Honest prior expectation** (given CELEGANS01/CELEGANS03-H5 and FLYIND30-R2): the likely outcome is
**C0 or C1**, not C2. A C1/C0 result is a legitimate, informative negative — it would show the measured
individual neural data support a *static fingerprint* but not a *circuit-mechanistic* individual
reconstruction at this resolution/model class, and would specify exactly which new measurements a
reconstruction claim needs. We pre-commit to reporting whichever claim survives, including C0.

---

## 2. Dataset(s) and why they qualify

### 2.1 Primary — de Bivort / Honegger et al., "Odor loci of individuality" (eLife 90511, 2024)

| Property | Value |
|---|---|
| DOI | `10.5281/zenodo.14252278` · CC-BY-4.0 |
| Access | **Downloaded + md5-verified** (`b6015b767e8accc3e6337154af40a10d`, 5.75 GB) on `.22` at `.research_data/odor_individuality/` (gitignored). **No owner data-access needed.** |
| Loader | `experiments/EXP-FLYIND30/data_loader.py` — verified vs shipped reduced files (ORN corr 1.000000 exact; PN 0.999802). |

**Why it qualifies (the four Track-2 ingredients, grounded in the verified `DATA_AUDIT.md`):**

1. **Individual-specific neural measurement.** Per-fly, per-glomerulus peak-ΔF/F odor responses:
   **5 high-coverage glomeruli (DC2, DL5, DM1, DM2, DM3) × 13 odors = 65-dim** response vector per fly,
   aggregated from 1–4 recordings. PN arm (GH146>GCaMP, PN dendrites) **N=122** raw / **117 post-QC**;
   ORN arm (Orco>GCaMP, ORN terminals) **N=65** raw / **53 post-QC**. Disjoint genotypes = disjoint
   animals; the two arms are analyzed **separately**, never merged per animal.
2. **Same-individual neural + behavioral.** Every fly carries BOTH its 65-dim neural response AND a
   scalar **OCT-MCH preference** (occupancy `occ − preocc`), join confirmed at file level (100% coverage,
   within-fly behavior variance 0). This is a genuine same-individual pairing.
3. **Held-out unit — TWO valid axes.**
   (a) **Held-out ODOR** (PRIMARY here): fit individual gains on a subset of the 13 odors, predict the
       *same fly's* responses to held-out odors. The fly (and its date/batch) is fixed → batch-immune.
   (b) **Held-out FLY** (the `EXP-FLYIND30` R2 behavioral arm, orthogonal to this design).
4. **Neural test–retest reliability EXISTS** (unlike behavior). Repeated recordings per fly
   (L/R hemisphere × run 1/2, mean 3.35 PN recordings/fly) give a **split-half reliability ceiling** on
   how well ANY model can predict a fly's responses — the honest denominator this design uses (the
   behavioral arm's reliability was UNKNOWN; here the neural ceiling is measurable).

### 2.2 Circuit-input resource — DoOR odor-response matrix (MEASURED, external)

`OLOI_experiments/utilities/odorPanel_12_DoORData.mat` (shipped in-package). The DoOR database
(Münch & Galizia 2016) gives **odor → receptor/ORN activation** for the 12-odor panel. This is a
**measured, population-level, odor-encoding resource** — it defines the circuit's INPUT for every odor,
**including odors held out of an individual's fit**, which is what makes held-out-odor generalization
well-posed. It is NOT individual-specific and carries NO individual ground truth.

### 2.3 Circuit scaffold — population AL connectivity (MODELED ASSUMPTION, explicitly flagged)

The shared ORN→PN→LN connectivity scaffold (who-connects-to-whom, lateral-inhibition topology) is a
**population-average prior**. For a 5-glomerulus reduced circuit it can be set from the canonical *D.
melanogaster* AL architecture (uniform/all-to-all LN lateral inhibition across glomeruli) or from a
public hemibrain projection (neuPrint, CC-BY) collapsed to glomerulus level. **This scaffold is a modeled
assumption, not measured individual biology, and is used ONLY as a shared prior identical across all
flies.** No individual parameter, and crucially **no evaluation target**, is ever derived from it. This is
the explicit guard against the core error (manufacturing individual ground truth from a population-average
connectome): individuality lives ONLY in the inferred per-glomerulus gains, and the scored target is ONLY
the measured individual responses.

### 2.4 What the dataset CANNOT supply (hard limits, stated up front)

- **No same-individual measured synaptic weight.** The per-individual Bruchpilot (Brp) presynaptic-density
  scores exist ONLY as a reduced, **anonymized 2-column** file (`ORN_Brp_scores.csv`: Brp-PC2, preference)
  — a **different cohort / different modality (IHC), not the calcium flies**, with no fly IDs and no
  per-glomerulus resolution. So Brp **cannot** parameterize or validate a same-individual calcium model.
  The individual gains in this design are therefore **INFERRED (modeled), not measured** — the central
  honesty boundary of this experiment (§8).
- **No per-odor behavioral choices, no causal perturbation.** Behavior is ONE preference scalar measured
  *before* imaging → behavior stays a correlational secondary (L1), never a causal claim (§6).
- **Calcium ≠ spikes.** Peak ΔF/F is a slow, nonlinear, saturating proxy for spiking output (§3).

---

## 3. Identifiability analysis (observable vs confounded)

**Observable per fly:** 65 numbers (5 glomeruli × 13 odors) of peak ΔF/F, each the `nanmean` over 1–4
recordings; plus split-half reliability from the repeats; plus one behavioral scalar.

**Degrees of freedom:** the individual model fits ~5–12 parameters per fly (5 per-glomerulus ORN→PN gains,
a global inhibition gain, optionally a per-fly output gain/offset). With leave-one-odor-out we fit on
≤12 odors × 5 glomeruli = ≤60 observations → the gains are **nominally identifiable but loosely** (few
odors; strong inter-glomerular and inter-odor correlation in natural odor panels). This looseness is a
reported limit, not hidden.

**Confounds / non-identifiabilities, and how each is handled:**

| Confound | Threat | Handling |
|---|---|---|
| **Imaging-date / batch** (neural η²≈0.39; wrecked R2 behavioral arm) | Batch masquerades as individuality | **Structurally removed** by the held-out-ODOR split (fly, hence date, fixed across train/test). The wrong-individual control is additionally run in a **within-date** variant (stringent) so individuality must beat a same-batch fly. |
| **Hemisphere/run pseudo-replication** | Leakage if a fly's L lobe trains and R tests | Fly is the atomic unit; all of a fly's recordings aggregated before the odor split (per `DATA_AUDIT.md` §c). Split-half across recordings is used ONLY to estimate the reliability ceiling, never to leak the odor target. |
| **Cross-fly mean imputation / standardization / any PCA** | test→train leakage | **Fit per fold on training odors only**, applied to held-out odor (the B3 leakage-safe discipline from R2, adapted to the odor axis). Low-coverage flies dropped by the frozen ≥32/65 QC rule. |
| **n_sites × Pr release degeneracy** (SYNSNN01–04) | Fitted "gain" conflates release components | Acknowledged: the gain is an **aggregate functional scale**, not a factorized synaptic weight. No parameter-recovery claim; only held-out *response* prediction is scored. |
| **Calcium nonlinearity / saturation** | Gain soaks up indicator nonlinearity | Model includes a fixed saturating output nonlinearity; reported as a modeled assumption, and the structure-free control shares it so the C1-vs-C2 contrast is nonlinearity-matched. |
| **Odor-panel collinearity** | Few effective odor dimensions → gains under-constrained | Report the effective rank of the DoOR input over the 13 odors and the per-gain posterior spread; treat held-out-odor extrapolation to odors dissimilar from the train set as the hard case and report it separately. |

**The decisive identifiability question this design answers:** are per-individual circuit parameters
identifiable from the measured responses *well enough to generalize to held-out odors and be
individual-specific*? If yes → partial neural reconstruction (C1/C2). If no → the measured responses are a
fingerprint that does not support a generative individual model at this resolution (C0), which names what
more is needed.

---

## 4. Model class

**Individual-parameterized reduced spiking AL circuit** (shared scaffold + per-fly gains):

- **Input:** for odor `o`, DoOR gives ORN activation per glomerulus `r_g(o)` (measured, fly-independent).
- **Scaffold (shared, population prior, identical across flies):** 5 glomerular PN units + a lateral-
  inhibition LN pool with fixed topology; fixed ORN→PN, PN→LN, LN→PN connection pattern.
- **Individual parameters (the ONLY locus of individuality, inferred):** per-glomerulus ORN→PN gain
  `γ_g` (5), global inhibition gain `β` (1), optional per-fly output scale/offset (2). ~6–8 free params.
- **Dynamics:** leaky integrate-and-fire PN/LN units driven by `γ_g · r_g(o)` with LN-mediated divisive/
  subtractive lateral inhibition; per-glomerulus PN firing-rate readout passed through a fixed saturating
  calcium-indicator forward model to predict peak ΔF/F. A **rate-reduced mean-field surrogate** (same
  equations, fixed-point firing rate) is the default for tractable per-fly fitting; the spiking
  simulation is the forward/validation model and a robustness check (fit on surrogate, score on spiking).
- **Fitting:** per fly, gradient-free (Nelder–Mead) or L-BFGS on the smooth surrogate, minimizing
  train-odor response error with light L2 on gains toward the population mean (ridge-style shrinkage; the
  shrinkage strength chosen by **nested leave-one-odor-out on training odors only**).

**Comparator models (all scored on the identical held-out odors):**
1. **Shared population model** — the same circuit with gains fixed at the population mean (NO individual
   params). Tests C0.
2. **Structure-free individual-gain model** — per-glomerulus linear/affine gains on DoOR input through the
   SAME saturating output nonlinearity but with **no circuit** (no lateral inhibition, no PN/LN dynamics),
   matched in free-parameter count to the circuit's individual params. Tests C1-vs-C2.
3. **Wrong-individual circuit** — fly `f`'s held-out odors predicted with a DIFFERENT fly `g`'s fitted
   circuit params (the mismatch control, §5).

---

## 5. Controls (explicit; wrong-individual is central)

All controls scored on the SAME held-out odors of the SAME held-out fly, so only the thing under test
varies:

1. **Shared population baseline** (gains = population mean). The matched individual model must beat it, or
   C0 stands.
2. **Wrong-individual (mismatch) control — TWO variants:**
   - **Random-fly mismatch (lenient null):** fly `f`'s odors predicted with a random other fly `g`'s
     params, averaged over draws.
   - **Within-date mismatch (STRINGENT null):** `g` is a *same-imaging-date* fly. Because same-date flies
     share batch, this is the hard individuality test — the matched model must beat a same-batch fly's
     params. This is the neural-axis analogue of R2's "within-date mismatched" control (B1).
3. **Structure-free individual-gain control** (C1-vs-C2 discriminator, §4).
4. **Reliability ceiling** (split-half neural reliability per fly) reported alongside every R² as the
   honest denominator; no claim may imply the model captures more than the reliable variance.
5. **Shuffled-odor-label null** (sanity): fit gains with odor labels permuted → held-out-odor skill must
   collapse to chance, confirming generalization is odor-structured, not flexible overfitting.
6. **Parameter-count audit:** the structure-free control and the circuit are matched in free individual
   params so a C2 win cannot be a capacity artifact.

---

## 6. Exact falsification criteria (pre-registered)

Primary metric: **pooled leave-one-odor-out R²** of predicted vs measured per-glomerulus peak-ΔF/F on
held-out odors, pooled over flies and held-out odors, PN arm primary (ORN = replication only, cannot
upgrade the headline). Uncertainty: **cluster bootstrap resampling imaging DATES** (primary) and odors
(secondary), ≥10,000 resamples, fixed seed. Decisions use the two paired contrasts below.

- **C0 is NOT rejected (null stands)** unless
  `Δ₁ = R²(matched circuit) − R²(shared population)` has a bootstrap CI **excluding 0** AND
  `R²(matched) ≥ 0.03` absolute AND matched beats BOTH mismatch variants (random and within-date), each
  paired-Δ CI excluding 0. If any fails → **C0: no generalizing individual signal** (honest negative).
- **C1 is the headline** if C0 is rejected but
  `Δ₂ = R²(matched circuit) − R²(structure-free individual gains)` has a CI that **includes or is below
  0** → individuality is a static per-glomerulus fingerprint; the circuit is not load-bearing.
- **C2 is the headline** ONLY if C0 is rejected AND `Δ₂` CI **excludes 0 (circuit > structure-free)** AND
  this survives the within-date mismatch and the fit-surrogate/score-spiking robustness check.

**The sharp falsifier of the reconstruction claim:** the "individual-specific circuit reconstruction"
hypothesis (C2) is **FALSIFIED** if, on held-out odors, `Δ₂ ≤ 0` (circuit no better than structure-free
gains) OR `Δ₁ ≤ 0` / matched fails to beat the within-date mismatch. Pre-committed: we report C0/C1/C2 as
it falls, preserve the full table including negatives, and never promote a claim its contrast did not
pass.

**Behavioral link (SECONDARY, correlational only).** Relate each fly's fitted individual gains (or
reconstructed held-out responses) to its OCT-MCH preference, with the within-date mismatch null and the
behavioral persistence (0h–3h) as a *stated, non-substituted* reliability caveat. This can at most show
the reconstructed neural individuality *carries information about* the stable behavioral trait — never
that the circuit *causes* the behavior (no per-odor choices, no perturbation). Labeled L1 throughout.

---

## 7. Compute envelope (bounded; CPU-only)

- Per-fly surrogate fit: ~6–8 params, ≤13 leave-one-odor-out folds, Nelder–Mead/L-BFGS → **sub-second to
  a few seconds per fly per fold**.
- Full matrix: ~117 PN (+53 ORN) flies × 13 odor folds × {matched, shared, structure-free, 2× mismatch,
  shuffle} × nested shrinkage selection × spiking robustness subset.
- Bootstraps: 10,000 date-cluster resamples over per-fold cached predictions (cheap; resamples
  pre-computed per-fly errors, not re-fits).
- **Total: a few CPU-hours on one workstation node; NO GPU; pure numpy/scipy (+ optional torch-CPU for the
  LIF forward model).** Deterministic, fixed seeds. Fits the "design only, executable later cheaply"
  constraint — no large scaling runs.

---

## 8. Honest claim level (prediction vs reconstruction)

- **What a positive (C1/C2) buys:** held-out-ODOR **prediction** of an individual's measured glomerular
  responses via an individual-parameterized circuit = **partial reconstruction of the individual neural
  RESPONSE MANIFOLD** (L2-neural). C2 additionally = evidence the circuit *structure* is load-bearing for
  that individuality. This is the strongest claim the data can support.
- **What it is NOT:** NOT recovery of measured individual synaptic weights (the gains are inferred,
  Brp is a different anonymized cohort); NOT a causal circuit reconstruction; NOT behavior causation
  (behavior stays correlational L1); NOT single-synapse, NOT spikes (calcium proxy), NOT mind-upload or
  memory. Fitted gains are a modeled summary, not recovered biology. **No "proved" anywhere; synthetic/
  in-silico fidelity ≠ biological validity.**
- **What a negative (C0) buys (equally valuable):** evidence that measured individual odor responses are a
  *fingerprint* not supporting a generative held-out-odor individual model at this resolution/model class
  — which, with CELEGANS01/CELEGANS03-H5 (structure insufficient) and SYNSNN04 (release statistics matter
  for adaptive fidelity), sharpens the **measurement specification**: what MUST be measured to reconstruct
  an individual.

---

## 9. Realistic biological validation path (and what needs owner / new data)

Within this dataset, validation is bounded to held-out-odor generalization + the wrong-individual control
+ the neural reliability ceiling (all above). To VALIDATE a true individual *mechanistic* reconstruction
beyond a fingerprint, the design makes a concrete, testable biological prediction and names the
measurement that would confirm it:

1. **In-dataset (now, no new data):** the model predicts a per-fly per-glomerulus **gain profile**. A weak
   distributional check is available — does the population distribution of fitted ORN→PN gains match the
   measured ORN **Brp-density** distribution? This is **distributional only, NOT same-individual** (Brp is
   a different anonymized cohort/genotype), and is reported as a consistency check, not validation.
2. **Owner-side / sponsored — the honest validation ask (FLAGGED, no access assumed):** a **same-
   individual** experiment measuring, in the SAME flies: (i) per-glomerulus ORN→PN synaptic strength
   (Brp-Short density **or** optical quantal release per glomerulus), (ii) per-glomerulus calcium
   responses across many odors (incl. held-out odors), and (iii) the behavioral preference. Only such a
   same-individual weight↔function↔behavior dataset can test whether the inferred gains **are** the
   measured individual weights and whether they causally carry the behavioral difference. **This dataset
   does not exist in verified open data** (Brp and calcium here are different cohorts) — it is the primary
   data blocker, matching the `BIO_RECONSTRUCTION_GAP.md` "no open archive pairs measured functional
   weights with whole-circuit function in one prep" finding. This is the sponsored-study ask, not a
   to-do we can satisfy tonight.
3. **Causal validation (further out):** per-glomerulus optogenetic/thermogenetic perturbation predicted by
   the individual model, tested against measured behavioral shift — needed to move from correlate to cause.
   Out of scope for any open dataset; flagged for completeness.

---

## 10. Why this is the right ONE experiment (fit to Track-2 and the gap program)

- **Combines all five required ingredients:** individual-specific measured neural data (per-glomerulus
  calcium) + stable behavioral differences (OCT-MCH preference, persistence-reliability caveat) +
  explicit observability/identifiability limits (§3) + a plausible circuit-level spiking model (§4) + a
  named candidate mechanism for preserving individuality (per-glomerulus ORN→PN synaptic gain, Brp-
  consistent) — **without** manufacturing individual ground truth from a population connectome (scaffold
  is a shared prior; target is measured individual responses only).
- **Batch-robust by construction:** the held-out-odor axis sidesteps the imaging-date confound that forced
  `EXP-FLYIND30` R2 into a hard gate — a cleaner path to a trustworthy individual result.
- **Has a measurable reliability ceiling** (neural test–retest), which the behavioral arm lacked.
- **Pre-registered nested claims + wrong-individual control + sharp falsifier** → cannot drift into
  overclaim; a negative is as publishable/informative as a positive and feeds the measurement spec.
- **Executable later for a few CPU-hours** — no owner compute decision required to run it.

---

## 11. Preservation / integrity

Data never committed (`.research_data/` gitignored); only this design + (on execution) code + derived
stats + figures. Deterministic, pinned commit/env at run. Second independent adversarial review of this
pre-registration + the leakage-safe per-fold pipeline required before any held-out-odor target is scored,
and an independent review of the RESULT before any conclusion is promoted (same discipline as R2). No
public release/outreach without owner.

*Design authored 2026-11-21 (Track 2, overnight campaign). Not executed; no held-out neural target
accessed.*

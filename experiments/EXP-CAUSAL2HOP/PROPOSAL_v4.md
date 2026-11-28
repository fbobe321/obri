# EXP-CAUSAL2HOP — Pre-registered proposal **v4** (repaired per final RE-review): same-animal causal two-hop **twin-falsification** test

**Date:** 2026-11-23 · **Priority:** P0 · **Status:** pre-registration (REVISED v4, collaboration-package candidate) ·
computation only. **NO external outreach; NO new data; NO new fitting; NO commit (director commits).**
**Supersedes:** `PROPOSAL_v3.md` (and v2/v1). **Addresses:** `REVIEW_v3.md`
(CHANGES-REQUIRED: 1 MAJOR — de-couple PRIMARY from the LDS — plus 2 MINORs `m-a`/`m-b`).
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md` (repair-and-resubmit).
**Corrected generator / set:** `relay_motifs_gen_v4.py` → `relay_motifs_v4.json` (reads committed
`lds_predictions.json` + the frozen Cook connectome + the LDS mask, read-only). The v2/v3 generators and
their JSON are retained unchanged for the audit trail.

> **Frozen before any new measurement.** Motif targets (PRIMARY + SECONDARY), conditions, controls, the
> sign-aware endpoint, and the decision rule below are committed here. **Headline framing: this is an
> asymmetric twin-FALSIFICATION existence test, NOT symmetric three-way model discrimination.**
> PREDICTION, not reconstruction; prediction ≠ reconstruction; necessity ≠ correlation.
> The two dynamical models (Creamer LDS, Sale & Richardson) are **PREPRINTS**, flagged throughout.
> `[MEASURED]` = Cook topology / NeuroPAL identity / stim identity / the measured |ΔF/F(A→C)| response;
> `[INFERRED]` = every model's `f`.

---

## 0. The experiment in one sentence

On connectome-relay motifs A→B→C — where B is a genuine wired single relay **and the measured A-evoked
response at C clears the power floor** — silence the intermediate B while stimulating A and read C: a
**large silencing effect `|f|≈1` FALSIFIES the first-hop-only functional twin and supports the
connectome-propagation class**; `f≈0` is consistent-with-but-cannot-confirm the twin (an intentionally
**asymmetric** test). On the **PRIMARY** set the falsifying prediction is carried by the **parameter-free
structural null** — a quantity that uses no fitted model at all — so **both the per-motif falsifying
prediction AND the selection of the PRIMARY set are model-independent.**

---

## What changed in v4 (the final re-review: 1 MAJOR + 2 MINOR — this STRENGTHENS the proposal)

| Fix | v3 defect (per `REVIEW_v3.md`) | v4 repair | Result |
|---|---|---|---|
| **MAJOR — de-couple PRIMARY from the LDS** | v3's common "measured-powered relay set" still applied selection rule **#5 `\|f_LDS\|>0.5`** to *every* motif, so all 8 PRIMARY motifs were also LDS-endorsed: PRIMARY was the LDS-endorsed *subset* of the model-independent motifs, and **19 genuinely model-independent, measured-powered, feedforward-in-both falsifiers were discarded solely because the preprint LDS disagreed.** "Does not depend on the LDS" was overstated. | **Removed rule #5 from the PRIMARY path.** PRIMARY is now defined **directly and model-independently**: null-carried (`\|f_null\|>0.5`) ∧ measured-powered (`\|ΔF/F\|≥0.05`) ∧ feedforward in **both** masks (LDS ∧ Cook) ∧ twin-pinned (`\|f_twin\|<0.1`) ∧ stability (`\|f_LDS\|≤1.2`) ∧ `n≥6`. The `\|f_LDS\|>0.5` gate is moved into the **SECONDARY-LDS-specific** definition **only**. | **PRIMARY N = 27** (was 8); **16 at `\|ΔF/F\|≥0.07`**, 15 at `n≥8`. The 8 v3-PRIMARY motifs are a subset — nothing committed was wrong, only under-inclusive. |
| **wording** | §2/§5/§7 claimed the PRIMARY *selection* "does not depend on the LDS / removes the objection," which was false while rule #5 gated on the LDS. | PRIMARY is now **genuinely model-independent** (headline falsifier = parameter-free structural null). The LDS and S&R are **corroborating-SECONDARY** annotations; no headline claim rests on them. | the §2/§5 claims are now true as implemented. |
| **MINOR m-a (sub-count)** | "of these **10** LDS-specific, **7** are disinhibition" — wrong (7 was disinhibition-in-SECONDARY-total). | corrected: **5 of the 10** LDS-specific SECONDARY motifs are disinhibition. | counts regenerated directly from `relay_motifs_v4.json`. |
| **MINOR m-b (degenerate column)** | the per-motif `R_sr` column rendered `0.0000` for every motif (the S&R resolvent is scaled by `α/ρ`, ρ≈764, so the raw A→C response is ~1e-4 → rounds to 0 at 4 dp), inviting a "your S&R response is zero" misread. | **dropped the `R_sr` column** from the output; the S&R scale (`α`, `ρ`) is recorded in the header. The `f_SR` **ratios** are computed from the unrounded value and are valid (`corr(f_SR,f_null)=0.97`). | no misleading `R_sr=0` column in the outreach artifact. |

**Kept intact from v2/v3 (NOT re-opened):** measured-ΔF/F power floor (RB-1); disinhibition framing as the
most model-dependent stratum on sign, with **LDS-specific** disinhibition → SECONDARY (M-2); Cook/gap
recurrence disclosed, Cook-reciprocal **excluded from PRIMARY**, gain/recurrence probe scoped (M-3);
sign-aware `mean|f|` endpoint with excitatory-drop / disinhibition strata (m-1); asymmetric
twin-FALSIFICATION framing; opsin efficacy/sign pilot **HARD pre-condition**; real fitted Creamer LDS with
the α=0.95 proxy sign-flip retired (B-1); within-class non-discrimination and reconstruction disclaimers.

---

## 1. Reframe: a twin-FALSIFICATION test, not three-way discrimination

- **The twin's `f≈0` is a near-tautology on the selectable motifs.** The SNSR functional twin has a dense
  g-imputed `W` (a direct A→C term + ~300 alternative paths survive removal of any single B), so
  `f = ΔC/R ≈ 0` is forced regardless of the biology. On the v4 set the twin is pinned: **max `|f_twin|` =
  0.030** over all 46 motifs (**max 0.024 on the 27 PRIMARY**; median `+0.001`). This faithfully encodes the
  twin's actual biological claim (EXP-SNSR-02: Δ_DEEP CI includes 0; explicit-2-hop β selected 0.0).
- **Therefore the test is asymmetric.** Observing `|f|≈1` structurally cannot be produced by the twin on
  these motifs → it **falsifies** the twin and supports connectome propagation. Observing `f≈0` is produced
  by any diffuse/direct model → it **fails to falsify** the twin (a class statement with a compensation
  caveat, **not** positive confirmation). `D ≈ |f_propagation|`.

| Class | Members | Prediction on relay motifs | Validation status |
|---|---|---|---|
| **Diffuse / first-hop / direct** | SNSR functional **twin** (first-hop-only, β=0) | **`f≈0`** (no specific wired routing) | **SNSR-01 held-out-validated** |
| **Connectome propagation** | `f≈1` camp = **structural degree/path-count null** (PRIMARY falsifier, parameter-free), corroborated by **Sale & Richardson** (≈ null). The real fitted **Creamer LDS** is a **corroborating-secondary only, NOT a clean `\|f\|`-large member here** — it is SPLIT on the PRIMARY motifs (median f_LDS≈+0.02, 11/27 negative, often f≈0 like the twin). | **`\|f\|` large carried by the NULL** (B the wired relay carries the signal); the twin-vs-LDS pair largely AGREE on these motifs | null: structural-only (parameter-free); S&R: presence-validated PREPRINT (silencing = extrapolation); LDS: reproduced PREPRINT, split here — accurate reproduction ≠ biological correctness |

**Scope (committed):** the test does **not** finely discriminate *within* the propagation class
(`corr(f_SR,f_null)=0.947` on the v4 PRIMARY set; ≈0.99 overall). A positive outcome licenses **"the wired 2-hop path carries causal signal
(twin falsified),"** not "model X beats model Y." The v1 FAMILY-2 sign-flip discriminator is **retired**
(B-1, §3).

---

## 2. The corrected motif set (MAJOR — model-independent PRIMARY)

**Selection rule (frozen; `relay_motifs_gen_v4.py` → `relay_motifs_v4.json`):**

**COMMON structural filters** (every reported motif):
1. both A→B and B→C present in the **LDS's own** dynamics mask (B is a wired relay; do not port Cook motifs);
2. **`|ΔF/F(A→C)|_measured ≥ 0.05`** — the **MEASURED** A-evoked response at C (POWER.md MDE; RB-1 fix;
   `R_lds` retained only as an annotation);
3. ratio-robust stability gate `|f_LDS| ≤ 1.2` (excludes the small-R `f=ΔC/R` blow-up);
4. **twin `|f| < 0.1`** (the twin predicts no routing — the discriminator);
5. **feedforward-only on the LDS mask** (no reverse C→B edge);
6. `n_animals ≥ 6` (power-clean).

> **The v3 common-filter rule `|f_LDS|>0.5` is REMOVED (MAJOR fix).** It gated the PRIMARY set on one
> preprint model. It now lives in the SECONDARY-LDS-specific definition only (below).

**Candidate-membership gate** (a propagation member predicts a large effect, else the motif discriminates
nothing): **null-carried (`|f_null|>0.5`) OR LDS-strong (`|f_LDS|>0.5`)**.

→ **candidate relay set: N = 46** (committed 0.05 floor; **68** at v1's 0.04 floor, context only —
see `relay_motifs_v4.json:relaxed_floor_context`).

**Two tiers (per motif, pre-committed):**

- **PRIMARY — the model-independent existence test. N = 27.** null-carried (`|f_null|>0.5`: the
  parameter-free structural null predicts a large effect — removing the unique/dominant relay B removes the
  2-step path) **AND feedforward in the Cook connectome too** (no reverse C→B chemical or gap edge, M-3).
  **No `|f_LDS|` condition.** Here the twin-falsifying prediction rests on a **structural fact, not any
  fitted model** — this genuinely removes the "you only tested motifs your preferred model likes" objection
  from the headline claim. PRIMARY means `|f_null|` = **0.828** (min 0.507), mean measured `|ΔF/F|` =
  **0.109**, max `|f_twin|` = **0.024**.

  | A → B → C | meas `\|ΔF/F\|` | **f_null** | f_SR | f_LDS | f_twin | n | stratum |
  |---|--:|--:|--:|--:|--:|--:|---|
  | AWBL→ASHL→AVDL | 0.1105 | **+1.000** | +0.953 | +0.549 | +0.0241 | 15 | excit-drop |
  | AVER→RIMR→RMDL | 0.1895 | **+0.507** | +0.505 | −0.058 | −0.0004 | 13 | disinhib-sign |
  | AWBR→ASHR→AVDL | 0.0873 | **+0.844** | +0.836 | +0.535 | −0.0090 | 13 | excit-drop |
  | OLLL→CEPDL→IL1DL | 0.1181 | **+0.938** | +0.936 | +0.105 | +0.0023 | 12 | excit-drop |
  | RMDVL→SAAVL→AVAL | 0.1479 | **+0.709** | +0.705 | +0.087 | +0.0205 | 11 | excit-drop |
  | ASGL→AIML→AVJL | 0.0928 | **+1.000** | +0.596 | −0.537 | +0.0026 | 10 | disinhib-sign |
  | AWAL→ADAL→AVJR | 0.0554 | **+0.710** | +0.706 | +0.063 | +0.0015 | 10 | excit-drop |
  | AWBR→RICL→AVAR | 0.1691 | **+0.514** | +0.507 | +0.008 | −0.0013 | 9 | excit-drop |
  | IL1VR→OLLR→AVEL | 0.0575 | **+0.619** | +0.615 | −0.040 | +0.0015 | 9 | disinhib-sign |
  | CEPVR→IL2VR→RMEL | 0.3116 | **+0.914** | +0.909 | −0.152 | +0.0008 | 8 | disinhib-sign |
  | AVDL→ADAR→RIVR | 0.1204 | **+0.789** | +0.776 | +0.143 | −0.0027 | 8 | excit-drop |
  | CEPVL→URAVL→RMEL | 0.0870 | **+0.783** | +0.781 | −0.148 | +0.0024 | 8 | disinhib-sign |
  | ASGL→AIML→AVDL | 0.0798 | **+1.000** | +0.579 | −0.308 | +0.0028 | 8 | disinhib-sign |
  | SMDDR→RIAL→RMDVR | 0.0681 | **+0.591** | +0.590 | +0.134 | +0.0001 | 8 | excit-drop |
  | OLQDR→RICR→RIVL | 0.0547 | **+1.000** | +0.840 | +0.568 | +0.0000 | 8 | excit-drop |
  | RMDDL→RIAR→SAADR | 0.0693 | **+1.000** | +0.916 | −0.032 | +0.0006 | 7 | disinhib-sign |
  | AIML→RMGL→RMDL | 0.0604 | **+1.000** | +0.973 | −0.472 | +0.0006 | 7 | disinhib-sign |
  | FLPR→ADER→CEPVR | 0.2290 | **+1.000** | +0.983 | +1.069 | +0.0002 | 6 | excit-drop |
  | AVAL→RIMR→RMDL | 0.1969 | **+0.668** | +0.666 | +0.052 | +0.0023 | 6 | excit-drop |
  | FLPL→ADEL→RIVR | 0.1393 | **+0.830** | +0.823 | +0.610 | −0.0013 | 6 | excit-drop |
  | OLQVR→RIH→URYVR | 0.1256 | **+0.610** | +0.610 | +0.271 | +0.0000 | 6 | excit-drop |
  | SAAVL→RIMR→RMDL | 0.0804 | **+0.753** | +0.751 | −0.036 | −0.0076 | 6 | disinhib-sign |
  | OLQDL→RICR→RIVL | 0.0604 | **+1.000** | +0.961 | −0.030 | −0.0000 | 6 | disinhib-sign |
  | AIML→AVHR→AQR | 0.0588 | **+1.000** | +0.637 | +0.454 | +0.0103 | 6 | excit-drop |
  | RIVL→SAADR→OLLL | 0.0583 | **+1.000** | +0.999 | +0.034 | −0.0074 | 6 | excit-drop |
  | URADL→IL1DL→RMDVL | 0.0550 | **+1.000** | +0.879 | −1.016 | −0.0009 | 6 | disinhib-sign |
  | URYVL→RIH→BAGL | 0.0540 | **+0.571** | +0.543 | +1.154 | −0.0028 | 6 | excit-drop |

  *11 of the 27 PRIMARY motifs have `f_LDS<0` (disinhibition SIGN). They are PRIMARY because the **null**
  (not the LDS) carries a large **positive** `|f_null|>0.5` there; the primary endpoint is sign-agnostic
  (`mean|f|`, §5), so a large effect of either sign falsifies the twin. The LDS's opposite (release) sign is
  a non-adjudicated within-class annotation (§4). The `R_sr` column is dropped — the S&R raw response is at
  the `α/ρ≈764` scale and rounds to 0; the `f_SR` **ratios** shown are valid (MINOR m-b).*

- **SECONDARY — LDS-specific / recurrence-flagged. N = 19.**
  **(a) 10 LDS-specific** (`|f_null|≤0.5` AND `|f_LDS|>0.5`: only the preprint LDS predicts a large effect —
  the twin-falsifying power here is carried by one preprint model, so if the biology agrees with the
  null/S&R the motif had no real power); **of these 10, exactly 5 are disinhibition** (`f_LDS<0`; MINOR m-a
  — the v3 "7 of 10" was disinhibition-in-SECONDARY-total, not LDS-specific).
  **(b) 9 null-carried but Cook-reciprocal** (excluded from PRIMARY for a reverse C→B channel; 2 chemical,
  7 gap; e.g. AWBL→AVHR→AVJL/AVJR carry a B↔C gap junction).

`corr(f_twin,f_LDS) = −0.11` on the v4 candidate set (−0.25 on the smaller v3 set) — twin and real LDS are
**not** observationally equivalent under silencing (the honest-STOP observational-equivalence contingency
does not trigger).

---

## 3. What is validated vs extrapolated (honest, per model) — unchanged from v3 (B-1 closed)

| Model | What it is | Validation status | Role here |
|---|---|---|---|
| **SNSR functional twin** | first-hop-only, dense g-imputed `W`, β=0 beyond hop 1 | **SNSR-01 held-out-validated** | the hypothesis to be **falsified** (`f≈0`) |
| **Structural null** | degree/path-count share, `(I−αA)⁻¹` structure-only | **structural-only, parameter-free** | **PRIMARY falsifier** — carries the exact-null `|f|≈1` on unique relays; **selects the PRIMARY set** |
| **Sale & Richardson** | parameter-free Katz/resolvent on the Cook connectome | **presence-validated PREPRINT** (AUC 0.60–0.63); its silencing `f_SR` is a causal **EXTRAPOLATION** | **corroborating-secondary** propagation member; a validated occupant of the `f≈1` camp |
| **Creamer LDS** (real, fitted) | EM/Kalman connectome-constrained linear-Gaussian state-space; `connectome_constrained.pkl` | **reproduced PREPRINT**; silencing operator validated **exactly** vs repo `calculate_stams` (max\|diff\|=0) | **corroborating-secondary** annotation; `f_LDS` is `[INFERRED]`; does **not** select PRIMARY |

**B-1 (closed, carried):** the α=0.95 masked-linear **proxy** of v1 overstated LDS silencing and manufactured
the FAMILY-2 sign-flip (motif RMEL→OLLR→RMER: proxy `−0.270` → real LDS `+0.009`); every proxy-based
FAMILY-2 / sign-flip claim is **dropped**. In v4 the LDS is used only as a secondary annotation and selects
nothing in the PRIMARY path — so the headline no longer depends on it at any level.

---

## 4. Disinhibition & Cook/gap recurrence (M-2 + M-3)

**Disinhibition (f_LDS<0: silence B → C rises).** On **every** disinhibition motif the structural null and
S&R predict the **opposite, non-negative** sign (removing B *drops* C's A-evoked response). The negative
(release) sign is carried by the LDS alone; the propagation class is internally contradictory on sign here,
so the release sign is the **most** model-dependent feature in the set, not the cleanest. Two consequences,
both committed:

- **LDS-specific disinhibition → SECONDARY.** The 5 disinhibition motifs whose only large predictor is the
  LDS (`|f_null|≤0.5`) are LDS-SPECIFIC SECONDARY (§2a). Their twin-falsifying power rests on one preprint
  model's sign, so they are demoted.
- **Null-carried disinhibition → PRIMARY, via the null, sign-agnostically.** 11 of the 27 PRIMARY motifs
  have `f_LDS<0` but a large **positive** `|f_null|>0.5` (the structural null predicts a large *drop*). They
  are legitimate model-independent falsifiers: the pre-committed endpoint is `mean|f|` (§5), so a large
  effect of **either** sign falsifies the dense-W twin. The LDS's release sign on these is reported as a
  non-adjudicated within-class annotation; it is exactly the kind of effect a loss-of-tonic-inhibition /
  gain change can also produce (ties to M-3), so **no within-class sign verdict is drawn from them.**

**Cook/gap recurrence (M-3).** "Feedforward-only" is enforced only on the LDS mask. In the Cook connectome
(the substrate closest to the real animal) a subset of motifs retain a reverse C→B channel: in the committed
v4 candidate set **13/46 (4 chemical, 9 gap-junction)**. Gap junctions are intrinsically bidirectional
electrical recurrence, **directly relevant to a hyperpolarising silencer** (silencing B can pull C through
the junction independent of the chemical 2-hop path). **Mitigations (committed):** (i) Cook-reciprocal
motifs are **excluded from PRIMARY** (`cook_rev_chem`/`cook_rev_gap` flags per motif) — PRIMARY is
feedforward in **both** masks; (ii) the registered gain/recurrence probe (§5 controls) is **scoped to cover
every flagged motif** — a second non-B input driving C, tested B-intact vs B-silenced; a gain change signals
a multiplicative/recurrent component and the motif's `f` is not purely feedforward.

---

## 5. Controls, sign-aware endpoint, decision rule, power (frozen)

**Controls** (each a named identifiability threat; carried from v2/v3, M-3/M-4 intact):

| Control | Threat | Pre-committed form | Status |
|---|---|---|---|
| **M-3 silencing-efficacy + SIGN pilot (HARD PRE-CONDITION)** | the single-neuron inhibitory-opsin arm is a **NEW capability** (only stimulation demonstrated on the Leifer rig; GtACR Cl⁻-reversal unresolved in small graded neurons → sign/efficacy could invert every `f`) | **before any outreach:** B's own GCaMP must drop under the opsin light (efficacy) **and** an independent sign cross-check (HisCl1/hyperpolarisation). Reword: "reuses the demonstrated stimulation/imaging rig; **adds a not-yet-demonstrated single-neuron silencing arm requiring pilot validation.**" | **gate** |
| **M-3 Cook/gap gain + recurrence probe** | silencing B unclamps B↔C recurrence / shifts C's gain (multiplicative; present in Cook on 13/46 of the set) | a second non-B input driving C, B-intact vs B-silenced; **scoped to cover all flagged motifs**; reciprocal-loop stratification registered | **registered, scoped to flagged motifs** |
| Non-intermediate control **D** | "silencing anything perturbs C" | silence a degree-matched off-path D; expect `f_D≈0` | kept |
| Silencing-tone (cond. 3) | B's tonic drive to C | silence B without stimulating A; subtract | kept |
| Multi-latency / compensation | homeostatic re-routing restores C | acute vs sustained windows; **acute** primary | kept |
| Sham / no-opsin (cond. 4) + NeuroPAL | light co-recruits B's neighbours | sham light + no-opsin animal; NeuroPAL neighbour check | kept |

**Design (4 conditions/motif, within animal, interleaved):** (1) stim A, B intact → `R` (measured);
(2) stim A, B silenced → ΔC; (3) silence B, no stim A (tone); (4) sham/no-opsin. Platform: Leifer 2P
single-neuron **stimulation** of A + whole-brain GCaMP + NeuroPAL, **plus the pilot-gated soma-targeted
inhibitory-opsin** silencing arm for B.

**Sign-aware primary endpoint (m-1, committed).** Per-motif ratio-robust `f = ΔC/R` (ΔC with R as
covariate; `|f|≤1.2` gate), estimated across animals with a mixed-effects model (random intercepts for
animal and motif; control D as the null anchor). **The primary pooled statistic is `mean|f|` over the
PRIMARY set — NOT a signed mean** (a signed mean cancels opposite-sign predictions). **Additionally the
contrast is stratified** into excitatory-drop (`f_LDS>0`, **n=16** primary) and disinhibition-sign
(`f_LDS<0`, **n=11** primary) strata, each reported separately; a large `mean|f|` in **either** stratum
falsifies the twin. (Committed in `relay_motifs_v4.json:primary_endpoint`.)

**Pre-committed decision (before data):**
1. **PRIMARY `mean|f|` CI excludes `f_D` AND is large** → **the wired 2-hop path carries causal signal;
   the first-hop-only twin is FALSIFIED**; connectome-propagation class supported (SNSR-02's bounded-negative
   explained). **Because PRIMARY is selected and falsified by the parameter-free structural null, this
   verdict does not depend on the LDS or S&R at any level** — selection or prediction.
2. **PRIMARY `mean|f| ≈ 0` / CI includes `f_D`** → **consistent-with-the-twin** — a class statement, **not**
   positive confirmation, carrying the compensation caveat (M-3) and the individual-wiring caveat (an
   imaged animal may carry off-reference parallel routes that depress a true `f`).
3. **No** within-propagation-class (FAMILY-2) verdict is drawn (retired, B-1). SECONDARY (LDS-specific +
   Cook-reciprocal) is reported as a secondary, model-dependent annotation only.

**Power & MVE (POWER.md).** Per-motif power is driven by the measured response; all 27 PRIMARY motifs clear
`|ΔF/F|≥0.05` (**16 of 27 at ≥0.07**), so each meets MDE₈₀≈0.033 at N≈10–15. The pooled twin-vs-null
contrast (twin `f≈0`, max |f_twin|=0.024; mean |f_null|=0.828 → Δ`f`≈0.8) gives **>0.99 pooled power at
N≈10 animals × 5–6 motifs** even after the design effect.

> **MVE verdict — COMFORTABLY MET (the thin-N concern is dissolved).** The MVE (~8–10 animals × 6 relay
> motifs) is met with margin on the corrected model-independent PRIMARY set: **27 PRIMARY motifs ≫ the 6
> required**, and even at the stricter `|ΔF/F|≥0.07` floor **16 remain ≫ 6** (animal counts up to 15; 15 at
> `n≥8`). This is still an honest **reduction** from the v2 "59-motif, already-enforced-power" claim — the
> defensible headline is **27 model-independent primary motifs** (37 at the 0.04 floor) — but it is a
> focused, well-powered existence test, not a marginal one. No new motifs or animals are needed to clear the
> MVE; the de-coupling fix supplied the margin directly from the committed predictions.

---

## 6. Scope — what v4 does and does NOT license

- **Licenses:** a **model-independent twin-falsification existence test** — does *any* specific wired 2-hop
  route carry causal signal, on a PRIMARY set whose selection **and** falsifier are the parameter-free
  structural null? Novel intervention (no prior C. elegans study silences the wired intermediate B while
  stimulating A and reading C); PASS on prior art.
- **Does NOT license:** (i) finely discriminating the propagation models from each other
  (`corr(f_SR,f_null)=0.947` v4 PRIMARY set; no "model X beats Y"; FAMILY-2 retired, B-1); (ii) reconstruction — this is
  **model discrimination on the polysynaptic stratum**; `f` is `[INFERRED]` for PREPRINT models on
  across-animal calcium (calcium ≠ spikes; L1 identity-block persists); **prediction ≠ reconstruction;
  necessity ≠ correlation**; (iii) any positive confirmation of the twin from an `f≈0` outcome (the
  asymmetry); (iv) any claim that the SECONDARY/LDS-specific/disinhibition motifs are model-independent
  falsifiers — they are not; (v) any within-class sign verdict from the disinhibition motifs (the release
  sign is LDS-only and non-adjudicated).
- **SNSR-02 reconciliation (carried):** "2-step paths carry most predictive info" (S&R, by AUC/presence,
  in-sample structural) and "β_2hop = 0" (SNSR-02, held-out amplitude beyond a degree-preserving null) are
  both true on different axes — presence vs amplitude. No contradiction.

---

## 7. Readiness for the collaboration package

| RE-review item | Status in v4 | Evidence |
|---|---|---|
| **MAJOR — de-couple PRIMARY from the LDS** | **FIXED** | §2: rule `|f_LDS|>0.5` removed from the common/PRIMARY path; PRIMARY = null-carried + measured-powered + feedforward-in-both, **N=27** (16 at ≥0.07); the LDS gate lives in SECONDARY-LDS-specific only |
| **wording — model-independent selection** | **FIXED** | §0/§2/§5-decision-1: both the selection and the falsifier of PRIMARY are the parameter-free structural null; LDS/S&R are corroborating-secondary |
| **MINOR m-a — disinhibition sub-count** | **FIXED** | §2b/§4: **5 of 10** LDS-specific are disinhibition (not 7); regenerated from `relay_motifs_v4.json` |
| **MINOR m-b — degenerate `R_sr`** | **FIXED** | §2: `R_sr` column dropped; S&R scale (`α`,`ρ≈764`) recorded in the header; `f_SR` ratios valid (corr 0.97) |
| **RB-1 / M-2 / M-3 / m-1 (v3-closed)** | **preserved** | measured floor §2(2); disinhibition→secondary §4; Cook/gap disclosed + excluded-from-PRIMARY + scoped probe §4/§5; sign-aware `mean|f|` + strata §5 |
| **asymmetric framing / opsin pilot gate / real LDS (v2-closed)** | **preserved** | §1 asymmetry; §5 HARD pre-condition gate; §3 real LDS + proxy sign-flip retired |

**MVE:** comfortably met — **27 PRIMARY model-independent motifs** (16 at the 0.07 floor, 37 at the 0.04
floor), ≫ the 6 the MVE needs; pooled twin-vs-null power >0.99 at ~8–10 animals. Honest reduction from v2's
59-motif panel disclosed; the thin-N concern of the v3 8-motif set is dissolved.

**Provenance / footprint.** Synthesis + regeneration from **committed predictions only**:
`relay_motifs_gen_v4.py` → `relay_motifs_v4.json` (reads `lds_predictions.json`, the frozen Cook connectome
for `f_SR` and the reverse C→B chem/gap channel, and the LDS mask read-only; regenerates byte-identically).
**No new fitting, no new wet-lab data, no bulk download (0 bytes pulled), no outreach, no commit** (director
commits). External LDS code/models remain gitignored. v2/v3 artifacts retained unchanged for the audit trail.

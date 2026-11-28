# EXP-CAUSAL2HOP — Sale & Richardson 2026 parameter-free path predictor: does it REVIVE a twin/LDS-vs-SR discrimination?

**Date:** 2026-11-22 · **Status:** reproduction of a published parameter-free predictor + computation on existing
data only. **NO new wet-lab data; NO bulk download; NO fitting of a large model; NO outreach; NO commit (director
commits this `.md`).**
**Source (PREPRINT, flagged throughout):** Sale & Richardson 2026, bioRxiv **10.64898/2026.11.03.762695**, posted
2026-11-04, "Connectome structure constrains neural activity across scales" (accessed 2026-11-22).
**Compute:** `sale_richardson_predict.py` (reproducible; CPU, ≤2 threads, ~10 s) → `sale_richardson_predictions.json`.
Reads the frozen Cook connectome `experiments/EXP-CELEGANS01/cache/frozen_twin.pkl`, the committed motif set
`predictions.json`, and the real-LDS silencing predictions `lds_predictions.json`.

> **Honesty frame (enforced).** PREDICTION, not reconstruction. `[MEASURED]` = Cook connectome topology (synapse
> counts, chem+gap), NeuroPAL identity, stim identity. `[INFERRED]` = the causal *silencing* reading `f_SR` we
> impose on their predictor. **Sale & Richardson validated their operator as a predictor of response-PRESENCE
> (AUC), NOT amplitude, and NOT node-removal/silencing** — `f_SR` is a causal extrapolation of their structural
> path-operator, faithful to its functional form but beyond what they tested. calcium ≠ spikes. PREPRINT.

---

## 0. HEADLINE (TL;DR)

- **The predictor was pinned exactly from the paper's Methods and reproduced on the frozen Cook connectome.** It is
  a **Katz / resolvent walk-count operator** `R = (I − αA/ρ)⁻¹ − I`, **α = 0.1**, `A` = raw directed synapse-count
  adjacency (chem+gap combined, unsigned), `ρ` = spectral radius (763.9). **Parameter-free** (one fixed Katz
  discount; no fitting, no functional data used to build `R`). Two-step dominance reproduced (per-step discount
  α/ρ ≈ 1.3×10⁻⁴ ⇒ 3-step paths are ~10⁴× smaller than 2-step).
- **DECISIVE QUESTION — YES.** Sale & Richardson predicts **f_SR > 0 (≈1 on the unique-intermediate stratum)** on
  exactly the motifs where the twin **and** the real fitted Creamer LDS both predict **f ≈ 0**. On the cleanest set
  (FAMILY-1 unique-intermediate motifs where twin~0 **and** real-LDS~0), **468 / 478 = 98 % have f_SR > 0.5**;
  across **all** motifs where both twin and real-LDS are ≈0, **1,035 / 3,643 have f_SR > 0.5** (1,493 > 0.3). On
  the two review-priority feedforward-only motifs **OLLL→AVER→AVDL** (f_SR **+0.951** vs twin −0.000, real-LDS
  +0.003) and **RMDVL→AUAL→AWBL** (f_SR **+0.999** vs twin +0.000, real-LDS +0.008), S&R and {twin, real-LDS}
  flatly disagree.
- **BUT the load-bearing honesty caveat:** Sale & Richardson's silencing predictions are **near-identical to the
  structural NULL** — **corr(f_SR, f_null) = 0.991**, median |f_SR − f_null| = **0.0019** over all 10,421 motifs.
  The f≈1 on unique-intermediate motifs is a **near-tautological** property of *any* unsigned path-sum (if B is the
  sole 2-step relay and A→C has no direct edge, removing B removes essentially all the dominant 2-step weight). So
  S&R does **not** supply a *new* prediction beyond the null; what it supplies is **validation** — a **published,
  parameter-free model that matches the Randi response-presence atlas (AUC 0.60–0.63 across 26 studies)** now
  occupies the **f≈1 camp that the real LDS vacated**.
- **VERDICT: it REVIVES a discriminating experiment — with a scoped caveat.** The causal-2hop silencing experiment
  **can** discriminate {twin, real-LDS → f≈0} from {Sale-Richardson → f≈1} on FAMILY-1 feedforward motifs. This is
  a *genuine* revival because S&R is a **validated** competing model, not the unvalidated structural strawman the
  real-LDS result had left as the only f≈1 occupant. The caveat: S&R's discriminating prediction **coincides with
  the null's** and is a **causal reading of a presence-validated predictor** — so the experiment discriminates
  *twin/LDS-class* from *structural-path-propagation-class*, now with a real paper anchoring the latter, rather than
  discriminating S&R from the null (it cannot — they agree).
- **SNSR-02 reconciliation — NO contradiction.** "2-step paths carry most predictive information" (S&R) and
  "β_2hop = 0" (SNSR-02) are both true: (i) **metric** — S&R scores response-**presence** (AUC), SNSR-02 scores
  held-out **amplitude** (Spearman); (ii) **S&R's own result** that 2-hop path-**count** alone gives AUC 0.601 ≈
  the full operator 0.603 means the 2-step signal is **degree/path-count structure**, which SNSR-02's
  **degree-preserving null absorbs by construction**; (iii) **in-sample structural** (S&R) vs **held-out-identity
  fitted** (SNSR-02). The 2-step signal predicts *which pairs respond* (a topology fact), not *held-out amplitude
  beyond a degree null*.

---

## 1. The reproduced predictor — and how faithfully

**From the paper's Methods (verbatim functional form, access 2026-11-22):**

> `R = (I − αA/ρ)⁻¹ − I` with **α = 0.1**; "R is the Katz walk-count matrix, with the discount expressed relative
> to the spectral radius as in communicability measures."

| Element | Paper | Reproduced here | Faithful? |
|---|---|---|---|
| Operator | resolvent / Katz walk-count `(I−αA/ρ)⁻¹−I` | identical | ✓ exact form |
| Discount α | fixed **0.1** (the sole constant → "parameter-free") | α = 0.1 | ✓ |
| Normalization | `A/ρ`, ρ = spectral radius | ρ = **763.909** on frozen Cook A | ✓ |
| Adjacency A | weighted, directed, **chem + gap combined**, raw synapse counts, **no row-norm**, gap ~symmetric | `A = chem + gap` (302 nodes, Cook/`frozen_twin`); gap symmetric (verified) | ✓ same construction |
| Nodes | 302 (300 neurons + 2 muscles), adult | 302 | ✓ |
| Two-step dominance | adding step 2 raised AUC by 0.070 (0.096 unsynapsed); step 3 only 0.006 (0.008); 2-hop count alone AUC 0.601 ≈ full 0.603 | per-step discount α/ρ ≈ 1.3×10⁻⁴ ⇒ 2-step term ≫ 3-step (disc2 1.7×10⁻⁸ vs disc3 2.2×10⁻¹²) | ✓ mechanism reproduced |
| **Validation target (theirs)** | **AUC for binary response-PRESENCE** vs the **Randi et al.** brain-wide perturbation atlas | — (we do not re-score their AUC; we reproduce the **operator**) | n/a |

**Faithfulness verdict: the predictor is pinned and reproduced exactly in functional form** on the same Cook
connectome family OBRI already holds. **Two honest gaps between their validation and our use:**
1. **Readout mismatch.** They validated `R` as a **ranking of response presence** (AUC), *not* response amplitude
   and *not* a causal silencing fraction. Our `f_SR = ΔR/R` on node-removal is a **causal extrapolation** of their
   path-operator (treating the walk-count as a propagation channel that B mediates). It is the natural reading, but
   it is **ours, not theirs** — flagged.
2. **Absolute scale.** With α = 0.1 the walk-sums are tiny in absolute terms (median R_sr ≈ 1.2×10⁻⁶); the
   **ratio** `f_SR` is scale-free and is the quantity compared. Robust across α ∈ {0.05, 0.1, 0.2, 0.5} and to
   recomputing ρ on the silenced graph (FAMILY-1 median f_SR 0.99→0.91; frac>0.5 0.99→0.90).

**Silencing operator (identical to every other model in this experiment):** zero B's row **and** column in `A`,
recompute `R_noB = (I − αA_noB/ρ)⁻¹ − I`; `f_SR = (R[A,C] − R_noB[A,C]) / R[A,C]`.

---

## 2. f_SR vs f_twin / f_lds(proxy) / f_lds_real / f_null — the committed priority motifs

`R_sr` = S&R A→C walk-count (×10⁻⁶ scale; ratio is what matters). `f_lds_px` = α=0.95 masked-linear **proxy**;
`f_ldsRe` = the **real fitted Creamer LDS** (`CREAMER_LDS_PREDICTIONS.md`).

| A → B → C | family | **f_SR** | f_twin | f_lds (proxy) | **f_lds_real** | f_null |
|---|---|--:|--:|--:|--:|--:|
| AVJR→AVHL→AWBR | F1-ff | **+0.999** | +0.004 | +0.991 | +0.297 | +1.000 |
| **OLLL→AVER→AVDL** | **F1-ff** | **+0.951** | −0.000 | +0.924 | **+0.003** | +0.955 |
| RMER→RMEV→RMEL | F1 | **+0.987** | +0.000 | +0.979 | +0.459 | +1.000 |
| **RMDVL→AUAL→AWBL** | **F1** | **+0.999** | +0.000 | +0.995 | **+0.008** | +1.000 |
| **AVEL→RMGL→URXL** | **F1** | **+0.994** | +0.002 | +0.960 | **−0.004** | +1.000 |
| M3R→NSMR→I2L (pharynx) | F1 | +0.997 | −0.001 | +0.980 | n/a (R≈0) | +1.000 |
| M3L→I1L→I3 (pharynx) | F1 | +0.999 | +0.002 | +0.993 | n/a (R≈0) | +1.000 |
| URXL→RICL→AWBR | F1 | +0.968 | +0.001 | +0.969 | +1.711 † | +0.970 |
| AVEL→AVAL→URYVR | F2 | +0.717 | −0.001 | +1.511 | +0.294 | +0.717 |
| RIVR→SMBVL→AVJR | F2 | +0.849 | −0.001 | +0.279 | +0.046 | +1.000 |
| AVER→AVKR→AQR | F2 | +0.612 | −0.011 | +0.298 | +0.016 | +1.000 |
| RMEL→OLLR→RMER | F2-signflip | +0.373 | −0.000 | **−0.270** | +0.009 | +0.375 |
| RMEL→RMEV→RMER | F2 | +0.623 | +0.018 | +1.249 | +0.442 | +0.625 |
| ASGL→AIML→AVJL | F2 | +0.596 | +0.003 | +0.250 | −0.537 † | +1.000 |

† ratio-unstable (|R| near floor), per `REVIEW.md` MINOR-2. **Bold rows** = the clean cases where S&R predicts
near-total silencing (f_SR≈1) while **both** the twin and the **real** LDS predict f≈0 — the revived discriminators.

**Read:** on every FAMILY-1 row S&R tracks the null (f_SR ≈ f_null ≈ 1) and parts company with the twin (always
≈0) *and* with the real LDS (≈0 on OLLL→AVER→AVDL, RMDVL→AUAL→AWBL, AVEL→RMGL→URXL). On FAMILY-2 S&R again tracks
the null, *not* the proxy's sign-flip (RMEL→OLLR→RMER: f_SR +0.373 = null +0.375, no flip).

---

## 3. Decisive question, quantified over the full set

Fractional silencing `f_SR` distributions (10,421 feasible motifs):

| stratum | n | f_SR median [IQR] | frac>0.5 | frac\|f\|<0.1 | f_twin med | f_null med |
|---|--:|--:|--:|--:|--:|--:|
| ALL feasible | 10,421 | +0.244 [+0.067, +0.664] | 0.32 | 0.32 | +0.001 | +0.250 |
| **FAMILY-1** (unique inter., n_inter=1) | 1,545 | **+0.981** [+0.938, +0.995] | **0.98** | 0.001 | +0.001 | +1.000 |
| FAMILY-2 (multi inter., n_inter≥2) | 8,876 | +0.171 [+0.053, +0.441] | 0.21 | 0.38 | +0.001 | +0.173 |

**Where twin AND real-LDS both predict f≈0 (|f|<0.1), does S&R diverge?**

| set | n | f_SR>0.3 | f_SR>0.5 |
|---|--:|--:|--:|
| all motifs with twin~0 **and** real-LDS~0 | 3,643 | 1,493 | **1,035** |
| **FAMILY-1 unique-inter ∩ twin~0 ∩ real-LDS~0** (cleanest) | 478 | 475 | **468 (98 %)** |

**Answer: YES.** On the clean feedforward/unique-intermediate stratum — the exact SNSR-02 stratum where the twin and
the real LDS tie at f≈0 — **Sale & Richardson predicts f≈1 on 98 % of motifs.** It is a **genuinely different
prediction** from both {twin, real-LDS}.

**The caveat that keeps it honest:** `corr(f_SR, f_null) = 0.9908`, median |f_SR − f_null| = 0.0019. **S&R ≈ the
structural null.** The divergence from twin/real-LDS on FAMILY-1 is structurally guaranteed for any unsigned
path-sum (B the unique 2-step relay ⇒ f≈1), i.e. S&R diverges **for the same reason the null does.** It adds a
*validated* occupant to the f≈1 class, not a *new* f-value.

---

## 4. Verdict — does it revive a {twin, LDS}-vs-SR discrimination?

**YES, with scope.** Before this pass, the causal-2hop discrimination looked **deflated**: the twin predicts f≈0,
and the real fitted Creamer LDS — the strongest *published* competitor — **also** predicts f≈0 on much of FAMILY-1
(`CREAMER_LDS_PREDICTIONS.md`: median f_lds_real +0.036, 46 % at |f|<0.1), leaving only the **unvalidated
structural null** predicting f≈1. A twin-vs-null contrast alone is weak (the null is a strawman).

**Sale & Richardson restores a real opponent in the f≈1 camp.** It is a **published, parameter-free predictor
validated on the Randi presence atlas (AUC 0.60–0.63, agreement across 26 studies)**, and — read as a causal
propagation channel — it predicts **near-total silencing (f≈1)** on exactly the FAMILY-1 feedforward motifs where
twin and real-LDS predict f≈0. So the wet experiment, run on e.g. **OLLL→AVER→AVDL, RMDVL→AUAL→AWBL,
AVEL→RMGL→URXL**, **does** discriminate:
- **f≈0** (C invariant to silencing B) ⇒ favours **{twin, real-LDS}** — diffuse/direct/first-hop routing; the
  wired 2-step path is **not** causally load-bearing (the "model/measurement-limited" branch).
- **f≈1** (silencing B abolishes C's A-response) ⇒ favours **{Sale-Richardson, null}** — the wired 2-step path
  **carries** the causal signal (the "data-limited" branch), now anchored by a validated model.

**Scope caveats (enforced):**
1. S&R's discriminating prediction **coincides with the null's** (corr 0.99). The experiment discriminates the
   **twin/LDS class** from the **structural-path-propagation class** — it does **not** discriminate S&R *from* the
   null (they agree). The revival is "a validated model now stands where only the strawman stood," not "a new
   third prediction."
2. `f_SR` is a **causal node-removal reading of a predictor S&R validated only for response-presence ranking**, not
   silencing. The owner's milestone ("two **validated** models making genuinely different predictions") is met in
   the weak sense that S&R is validated *as a presence predictor*; its *silencing* behaviour is an unvalidated
   extrapolation. Honest ceiling: this strengthens the case that the **causal-2hop silencing measurement is worth
   doing** (it would adjudicate twin/LDS-class vs path-propagation-class), **not** that reconstruction is achieved.
3. Still owner-gated / needs new wet-lab data — unchanged. prediction ≠ reconstruction.

---

## 5. Reconciliation with SNSR-02 (β_2hop = 0 vs "2-step paths carry most info")

**No contradiction. Both are true; they measure different things.**

| | Sale & Richardson 2026 | EXP-SNSR-02 |
|---|---|---|
| Claim | "most predictive info in **two-step paths**" | β_2hop selected **0.0**; no beyond-first-hop skill |
| Readout | response-**PRESENCE** (binary: does the pair respond?), scored by **AUC** | held-out response **AMPLITUDE**, scored by per-identity **Spearman** |
| Baseline | direct-connectivity (1-step) operator | **degree-preserving** scramble null + first-hop-only M1 |
| Regime | **in-sample, structural**, parameter-free | **held-out-identity**, fitted |

**Three reconciling facts:**
1. **Metric.** Predicting *whether* a downstream neuron responds (presence/AUC) is far easier than predicting *how
   much* (amplitude/Spearman). S&R's +0.070 AUC gain from the 2nd step is a **presence** gain; SNSR-02's β_2hop=0
   is an **amplitude** null. Different quantities — no conflict.
2. **The 2-step signal is degree/path-count structure, by S&R's own result.** They report **2-hop path count alone
   → AUC 0.601 ≈ the full operator 0.603**. That structural (degree/topology) content is **exactly what SNSR-02's
   degree-preserving null already contains** — so a fitted explicit-2-hop amplitude term adds **nothing over the
   degree null** (β=0). The signal S&R finds is real **and** is the signal SNSR-02's null absorbs. Consistent.
3. **In-sample structural vs held-out fitted.** S&R's operator is an unfit structural propagator scored in-sample;
   SNSR-02 asks whether a *fitted* 2-hop term **generalizes** to held-out identities beyond first hop. A structural
   regularity can be real in-sample yet yield no held-out *amplitude* skill over a degree null.

**One-line reconciliation:** *"Two-step paths predict **which** C. elegans neuron pairs respond (a degree/topology
fact S&R validate by AUC); they do **not** add held-out **amplitude** skill beyond first hop over a
degree-preserving null (SNSR-02's β_2hop=0). The claims live on different axes — presence vs amplitude, in-sample
structural vs held-out fitted — and are mutually consistent."* This is the same reconciliation `MODEL_DISCRIMINATION_MAP.md`
§2 Pair (a) anticipated, now **confirmed by direct computation**: S&R's silencing predictions reduce to the
structural null (corr 0.99), i.e. to exactly the degree/path structure the SNSR-02 null holds fixed.

---

## 6. Provenance / footprint

- Predictor reproduced from Sale & Richardson 2026 bioRxiv **10.64898/2026.11.03.762695** (**PREPRINT**, posted
  2026-11-04, accessed 2026-11-22); functional form `R=(I−0.1·A/ρ)⁻¹−I` and two-step-dominance taken from the
  paper's Methods/Results.
- Connectome: frozen Cook/`frozen_twin.pkl` (302 nodes, chem+gap), the same substrate as every other model here.
- Compute: `sale_richardson_predict.py` → `sale_richardson_predictions.json`. CPU, ≤2 threads, ~10 s. **0 bytes
  downloaded** (operator reproduced from the paper; no data pull). Robustness (α sweep, ρ-recompute) run inline.
- Comparators: `predictions.json` (twin/proxy/null), `lds_predictions.json` (real fitted Creamer LDS). No repo
  source modified. **No outreach. No commit (director commits this `.md`).**
- Honesty footer: `f_SR` is an `[INFERRED]` causal-silencing reading of a parameter-free **structural** predictor
  validated by its authors for response-**presence**, not silencing or amplitude. It supports which hypothesis
  class a wet silencing result would favour; it does not identify synaptic parameters or prove a route.
  **prediction ≠ reconstruction; necessity ≠ correlation. PREPRINT.**

# EXP-SNSR-02 — DESIGN (design-first, NOT frozen, NOT run) — 2026-11-22

**Beyond-first-hop held-out causal-response prediction in C. elegans: does the
biologically-constrained functional-connectivity twin capture POLYSYNAPTIC (≥2-hop)
neural interactions that stimulus-only and first-hop-only models cannot explain?**

Status: **DESIGN ONLY.** No real held-out eval was run. No frozen code written. No commit.
This document is the input to: director commit → **[prior-art MODIFY applied — see below]** → freeze
(`snsr02_twin.py` extending the frozen EXP-SNSR-01 harness) → independent adversarial review → gated real run.

> ## ⚖️ PRIOR-ART POSITIONING (PRD v1.0 §5 gate = MODIFY, 2026-11-22; see `SNSR_PRIOR_ART.md`)
> **Narrowed novelty claim (REQUIRED — do NOT claim what is already published):**
> - **ALREADY PUBLISHED, do NOT claim as novel:** that the *specific connectome structure* helps predict
>   C. elegans responses, and that *multi-hop signaling contributes* — both are shown by **Creamer, Leifer &
>   Pillow** ("Bridging the gap…", bioRxiv **10.1101/2024.09.22.614271 — PREPRINT, not peer-reviewed**), a
>   connectome-constrained **linear dynamical system (LDS)** fit by EM/Kalman on the **same DANDI-001075 data**.
>   (Also Randi 2023, Nature/peer-reviewed, DOI 10.1038/s41586-023-06683-4: anatomy predicts function *poorly*
>   — which **supports** our honest beyond-first-hop NEGATIVE prior.)
> - **SNSR-02's GENUINE, COMPLEMENTARY novelty (what Creamer does NOT do):** (1) held-out **stimulated-neuron
>   IDENTITY** generalization (Creamer holds out whole animals); (2) held-out accuracy **stratified by hop
>   distance** (≥2-hop deep stratum scored in isolation); (3) explicit **stimulus-only + first-hop-only**
>   baselines; (4) a **fan-out-preserving deep-scramble null**; (5) leakage-safe conformal uncertainty.
>   Frame results as *"beyond-first-hop held-out-IDENTITY generalization, a test Creamer 2025 does not
>   perform,"* NOT as superiority in Creamer's own held-out-animal regime.
> - **LDS baseline — RESOLVED (see `CREAMER_LDS_REPRO.md`):** the Creamer LDS was **independently REPRODUCED**
>   (bounded, from shipped pretrained models, 0 bytes downloaded): connectome-constrained STAM rel-corr **0.81
>   ≫ shuffled 0.23** ("structure helps" confirmed), masked-held AVER corr **0.9203 = paper's 0.92 exactly**;
>   the exact relative-STAM 0.92 scalar did NOT match (got 0.81 — noise-ceiling normalization), reported
>   honestly. **A held-out-IDENTITY LDS re-fit is OUT OF SCOPE** (native regime is held-out-ANIMAL only; a
>   145-identity leave-one-out = 145 × 4–10 h EM fits = infeasible; and our trial-reduced `trials.npz` cannot
>   feed an LDS fit — needs the ~2–3 GB continuous DANDI-001075 subset). **Therefore SNSR-02 cites the
>   reproduced LDS as the strongest PUBLISHED connectome-constrained baseline IN ITS OWN held-out-animal
>   regime, frames its own contribution as the complementary held-out-IDENTITY + hop-stratified test Creamer
>   does NOT perform, and makes NO claim of superiority in Creamer's regime.** (A single-split held-out-identity
>   LDS is a possible ~2–4 day future extension, not part of this freeze.)
> **MODIFY RESOLVED (position ✓ + narrow ✓ + LDS-baseline-via-reproduced-published-result ✓) → freeze UNBLOCKED.**
>
> ## Pre-freeze adversarial review (`EXP-SNSR-02_REVIEW.md`): CHANGES-REQUIRED → RESOLVED
> 0 BLOCKER / 1 MAJOR / 3 MINOR; leakage-safe (all 4 new surfaces), M2=frozen twin confirmed, capacity/DOF fair
> (M1 not a strawman), novelty framing honest, no false-positive machinery (GO reachable but conservative).
> - **MAJOR-1 FIXED:** `conformal_held_uncertainty` was fed `deep+first` scored-identity lists (duplicate
>   double-count, ≈26/29 on real data) → now `sorted(set(deep)|set(first))`. 34/34 fixtures re-pass.
> - **MINOR-2 (RESULT-writeup constraint):** M2 is "+1 fitted DOF (α)" over M1 BUT also leverages the measured
>   functional TRAIN interior graph M1 cannot use — the fixed data substrate under test, controlled by the
>   deep-scramble null; state this explicitly in the result, do not undersell as "one DOF."
> - **MINOR-3 (RESULT-writeup constraint):** carry the SNSR-01 support-leak caveat; the writeup must NEVER
>   claim superiority over the Creamer LDS (held-out-animal regime, out of scope for us).
> - **MINOR-4 (guard, being added pre-run):** add an end-to-end fixture that drives PRIMARY_GO=True, so a latent
>   "GO-unreachable" bug can't silently bias every real result toward the honest-prior NEGATIVE. It reuses the
on-disk `EXP-CELEGANS01/cache/trials.npz`, the Cook 2019 connectome loader
(`celegans_connectome.py`), the committed CELEGANS01 split, and the frozen
`snsr01_twin.run_eval` machinery. **The feasibility probes reported in §7 touched only
anatomy (Cook hop distances) + coverage counts — NO model was fit, NO held response value
entered any selection.**

> **Scope (unchanged ceiling).** Engineering/predictive test on real biological data.
> **Behavioral/response PREDICTION, not neural reconstruction.** A fitted propagation model
> ≠ recovered biological wiring, ≠ single-synapse weights, ≠ memory/identity. calcium ≠
> spikes; across-animal pooling by identity ≠ same individual; Cook 2019 = generic
> cross-individual LABELED reference.
> **[MEASURED]:** connectome topology (Cook), NeuroPAL identity, ΔF/F responses, stim
> identity, **graph hop-distance (derived from [MEASURED] anatomy)**.
> **[INFERRED]:** functional edge weights/kernels, the polysynaptic contribution.

---

## 1. The question EXP-SNSR-01 left open (and why the aggregate number cannot answer it)

EXP-SNSR-01 is a **bounded, independently-reviewed POSITIVE**: on 29 withheld identities the
leakage-safe functional twin beat stimulus-only on **aggregate** amplitude-Spearman
(0.1515 vs 0.1291, **+0.0225**, CI [0.0050, 0.0405]; cluster-over-animals +0.0217
[0.0081, 0.0355]; 8/8 fresh splits positive). LOO selected the **shallowest** depth
(α=0.3; LOO scores 0.117/0.076/0.054 monotone-down in depth) and the largest g-coefficient
is the **shuffle-invariant** `same_class` (0.085) — so the review (`_HELDOUT_REVIEW.md`,
MINOR-4) concluded the gain is a **first-hop structure→function correction**, **NOT** deep
connectome propagation, with the degree-null leaving twin−null at only **+0.0106**.

**But the aggregate metric was scored over ALL eligible responses without regard to graph
distance.** The §7 feasibility probe shows what that aggregate actually contains:

| stratum (held, Cook directed+gap hop distance from stim) | resp-neuron instances | share |
|---|---|---|
| **hop-1 (monosynaptic / first-hop)** | 346 | **8.9%** |
| **hop-2** | 1800 | 46.4% |
| **hop-3+** | 1734 | 44.7% |
| disconnected | 0 | 0% |
| **≥2-hop (polysynaptic)** | **3534** | **91.1%** |

So the aggregate +0.0225 is **numerically dominated by ≥2-hop responses** — yet we do **not
know** whether the twin's *advantage over stimulus-only* is a **genuine polysynaptic signal**
or merely the twin **correctly ranking the ~9% monosynaptic targets high** (they do respond
somewhat larger: hop-1 mean |ΔF/F| 0.102 vs hop-2 0.070 vs hop-3+ 0.064; Spearman(hop,|ΔF/F|)
= **−0.076**, a real-but-shallow gradient). Because Spearman is rank-based, those top-ranked
first-hop items can carry disproportionate weight even at 9% of the list. **The milestone is
precisely to resolve this**: isolate whether the biologically-constrained model explains
interactions **beyond** the direct first hop.

---

## 2. Headline hypothesis + what EXP-SNSR-02 adds

**H1 (primary, beyond-first-hop).** On **≥2-hop held-out responses scored in isolation**, the
propagation twin (richer class) predicts amplitude better than **both** (a) stimulus-only and
(b) a capacity-pinned **first-hop-only** model — CI-separated over held identities **and** over
animals — **and** beats a **deep-scramble null** that preserves each stimulus's monosynaptic
fan-out but destroys specific polysynaptic routing. Meeting H1 licenses: *"the
biologically-constrained model captures polysynaptic neural interactions that stimulus-response
and first-hop models cannot explain."*

**H0 / honest prior (the LIKELY outcome, fully publishable).** The advantage **concentrates at
first-hop** and does **not** survive into the ≥2-hop stratum: deep-stratum twin − {stim-only,
first-hop-only} CI **includes 0**. This is the expected result given α=0.3, the `same_class`
dominance, and the +0.0106 degree-null margin. **A bounded/negative beyond-first-hop result is
the scientifically valuable primary deliverable and must be reported straight — NOT forced
positive.** (It would sharpen the EXP-SNSR-01 scope to "first-hop structure→function correction,
no polysynaptic reconstruction," converging with the three CAUSAL-TWIN negatives and Randi 2023.)

EXP-SNSR-02 adds four things over EXP-SNSR-01, each pre-registered below:
1. **Hop-stratified held-out scoring** (§3) — the core; decomposes +0.0225 into first-hop vs deep.
2. **A deep-scramble null + a first-hop-only baseline** (§4) — replaces the weak degree-null (MINOR-4).
3. **A capacity-pinned model-class ladder** (§5) — shallow (first-hop) vs richer (propagation / explicit 2-hop).
4. **Calibrated predictive-uncertainty analysis** (§6) — conformal intervals + per-stratum coverage, penalizing confident-but-wrong.

---

## 3. Hop-stratified held-out test (the core)

**Hop distance = KNOWN anatomy, leakage-safe.** For each stimulated identity `s`, compute the
directed shortest-path distance in the **binarized Cook graph** (chemical out-edges directed
`pre→post`, gap edges symmetric) from `s` to every response neuron `r` via BFS. `d(s,r)=1` ⇒
monosynaptic/first-hop; `d≥2` ⇒ polysynaptic; `d=∞` ⇒ disconnected (none occur on this data).
These labels use only the Cook connectome — **anatomy the experimenter knows for held
identities** (CELEGANS01_REVIEW check 1) — and **never** a held measured response. The twin
itself already uses this connectome, so stratification introduces **no new information**.

**Stratified metric (reuse the frozen `amp_spearman`, subset the response set).** For each held
identity and each stratum `H∈{FIRST(d=1), DEEP(d≥2)}`:
`amp_rho_H(s) = Spearman(|pred(s,·)|, |ΔF/F(s,·)|)` over that identity's **stratum-H eligible
response neurons** (same eligibility as EXP-SNSR-01: Cook-named, `r≠s`, `has(s,r)`,
NeuroPAL conf ≥0.75 upstream; require ≥`MIN_RESP_PER_STIM=5` **within the stratum**).
Report mean over held identities with a **paired bootstrap over held identities** and a
**cluster bootstrap over the 104 animals** (both reused verbatim from the frozen harness —
the subset is applied scoring-side only, so leakage guarantees are unchanged).

**Decomposition deliverable (always reported, regardless of GO/NO-GO).** Report, with CIs:
- `Δ_FIRST = twin − stim-only` on the FIRST stratum, and `Δ_DEEP` on the DEEP stratum;
- the share of the aggregate +0.0225 attributable to each stratum (how much of the
  EXP-SNSR-01 advantage "lives" at first-hop vs deep). This is the quantitative answer the
  milestone asks for even if H1 is rejected.

**Secondary finer strata (reported, non-gating):** `d=2` vs `d≥3` separately (1800 / 1734
held instances — both well-powered) to check whether any deep signal decays with depth.

---

## 4. Stronger controls — a first-hop-only baseline + a deep-scramble null (fixes MINOR-4)

The EXP-SNSR-01 degree-null was weak because it destroyed first-hop structure too (and most of
0.1515 survived via `same_class`), so "beats null" did not isolate the **deep** contribution.
EXP-SNSR-02 adds two controls whose job is to make a DEEP positive hard to fake:

**(C1) First-hop-only model `M1` (explicit baseline the richer class must beat on DEEP).**
`M1(s,r) = g(features(s→r))` — the **same** frozen 6-coefficient structure→function edge map
`g`, applied **directly with NO propagation** (the α→0 limit of the twin). For a first-hop pair
`M1` uses the real synapse counts; for a ≥2-hop pair `chem=gap=0`, so `M1` collapses to
`same_class·c + gaba·c + bias` — i.e. **it has, by construction, no polysynaptic routing
information**. On the DEEP stratum, the twin must beat `M1` (CI-separated) for any deep claim.
`M1` is nested in and capacity-pinned to the twin (§5).

**(C2) Deep-scramble null ensemble (≥60 draws; replaces the degree-null for the deep claim).**
Per draw: **freeze every scored stimulus identity's entire out-row** (all direct edges
`s→·`, both chem and gap) — this preserves each identity's **monosynaptic fan-out exactly**, so
first-hop predictions are unchanged — and apply the existing degree-preserving double-edge-swap
**only to the complement edge set** (edges whose presynaptic node is not a scored stimulus
identity, i.e. the downstream/interior wiring). Refit `g`+propagation on TRAIN per draw (as the
current ensemble does). Score the twin's **DEEP-stratum** amp-Spearman against this null
distribution. **Twin beats the deep-scramble null (0/≥60) ⟹ specific polysynaptic wiring (not
degree, not first-hop, not `same_class`) carries held deep signal.** The degenerate-spread flag
and `p_approx` from the frozen ensemble code are retained.

**(C3) Retained strong bars.** stimulus-only (primary bar), the subject cluster bootstrap, the
within/across-animal control, and the four leakage guards (§8) are reused unchanged. The
already-falsified linear-anatomy incumbent is reported but **de-rated to context** (low bar).

---

## 5. Model class — a capacity-pinned ladder (leave-one-train-identity-out selection, no held tuning)

A clean, DOF-pinned ladder from "no identity info" to "polysynaptic," each fit/selected on
**training identities only** via the frozen **leave-one-train-identity-out, g-imputed-row**
protocol (MAJOR-3 regime; held never touches fit/selection):

| model | prediction | free DOF | polysynaptic capacity |
|---|---|---|---|
| `M0` stimulus-only | per-`r` train grand mean | 0 (identity-independent) | none |
| `M1` first-hop-only | `g(features(s→r))`, no propagation | 6 (g) | **none** (collapses to class/bias off the first hop) |
| `M2` propagation twin (**primary richer class**) | `(I−αA)^{-1}−I` through the measured-functional TRAIN graph (EXP-SNSR-01 twin, reused) | 6 (g) + 1 (α∈{0.3,0.6,0.9}) | **all-orders** multi-hop |
| `M3` explicit-2-hop (**secondary richer class**) | `g(s→r) + β·Σ_m g(s→m)·w_meas(m→r)` over TRAIN neurons `m` | 6 (g) + 1 (β) | **exactly 2-hop**, single interpretable coefficient |

**Primary model-class contrast: `M2` vs `M1` on the DEEP stratum** — the richer (propagation)
class vs the shallow (first-hop) class, differing by **exactly one DOF** (α). This is the
"does deeper propagation explain deep responses that first-hop cannot" test, capacity-controlled.
`M3` is a **confirmatory** richer variant: if `M2` wins on DEEP, does an explicit, interpretable
2-hop term (coefficient β, same +1 DOF budget) independently confirm it and is `β>0` selected by
LOO? If `M2` loses on DEEP, `M3` is reported as a second bounded-negative (no deep signal under
either richer parameterization) — **not** a license to keep adding DOF until something passes
(the grid/DOF are frozen before the run; no post-hoc class search). α for `M2` and β for `M3`
are selected by LOO-on-TRAIN **against the DEEP-stratum objective** (so the richer class is given
its best honest chance at the deep target, still with zero held leakage).

---

## 6. Uncertainty analysis — leakage-safe conformal intervals + per-stratum calibration

Goal: a **confident-but-wrong** model must be penalized; calibration must be checked **where it
matters (deep responses)**.

**Calibration set = TRAIN LOO g-imputed-row residuals (leakage-safe).** The frozen
`_select_alpha_loo` already produces, for each train identity, a g-imputed-row prediction of its
measured responses (exactly the held regime). Collect the residuals
`e = |ΔF/F_meas| − |pred|` over all train identities, **stratified by hop distance** of each
train `(s→r)`. Held identities never enter this calibration (widths are set on TRAIN only).

**Split-conformal intervals (distribution-free).** For nominal coverage `1−δ ∈ {0.8, 0.9}` and
stratum `H`, the interval half-width `q_{H,δ}` = the `1−δ` empirical quantile of `|e|` within
stratum `H`. On HELD, each prediction gets a stratum-matched interval
`|pred| ± q_{H,δ}`. (Expected and interpretable: deeper strata → wider `q` → the model is
explicitly less certain where it is less reliable.)

**Reported uncertainty metrics (held, overall + per stratum):**
- **Empirical coverage** = fraction of held `|ΔF/F_meas|` inside their nominal interval; report
  a **calibration curve** (nominal vs empirical over a δ grid) and the coverage error
  `|empirical − nominal|`.
- **Sharpness** = mean interval width; **Interval (Winkler) Score** = width + overshoot penalty
  — a narrow-but-missing (overconfident) model scores **worse**, which is the whole point.
- **Per-stratum coverage** is the key diagnostic: **deep-stratum empirical coverage ≪ nominal ⇒
  the twin is overconfident on polysynaptic responses**, which **tempers/over-rides** any deep
  point advantage.

**Uncertainty baseline for comparison:** the same conformal machinery wrapped around `M0`
stimulus-only residuals. The twin is credited on uncertainty **only if** it is at least as
well-calibrated (coverage error no worse) **and** sharper (lower Interval Score at matched
coverage). CRPS over the empirical residual distribution is reported as a secondary proper score.

---

## 7. Power / feasibility for ≥2-hop targets — the binding question, RESOLVED (and reversed)

**Computed directly on-disk** (`trials.npz` + Cook BFS + committed split; §-top caveat: anatomy
+ counts only, no fit):

- **≥2-hop is the ABUNDANT stratum, not the sparse one.** 3534 held ≥2-hop response instances
  (91.1%); **all 29/29 held identities have ≥5 (in fact ≥45) deep responses** → a per-identity
  DEEP amp-Spearman is computable for **every** held identity. Train side: 15 227 deep instances,
  145/145 identities ≥5 → the DEEP-objective LOO selection and deep-scramble refit are
  well-powered. **The milestone's binding risk (deep coverage too sparse) does NOT bind on
  DANDI 001075.**
- **The genuinely sparse stratum is FIRST-HOP** (346 held instances; median ≈11/identity).
  **26/29** held identities have ≥5 first-hop responses; **3** do not (MCL=1, SABD=1, URADL=4).
  Handling (pre-registered): the FIRST-stratum per-identity Spearman is computed on the **26**
  with ≥5; the 3 first-hop-sparse identities are **excluded from the FIRST stratum only** and
  **retained in the DEEP stratum** (they have 128/81/127 deep responses). Reported straight.
- **Detectability (MDE).** EXP-SNSR-01's aggregate paired-bootstrap CI half-width ≈ 0.018
  (n=29); the DEEP bootstrap inherits essentially the same n and per-identity spread, so the
  DEEP test can resolve a deep advantage of **≈0.02 or larger**; a true deep effect below
  ≈0.015 will read as CI-crossing-0 (the expected bounded-negative). The cluster-over-104-animals
  bootstrap and the 1800/1734 split (d=2 vs d≥3) add corroboration. **This is adequate power for
  a decisive two-sided result** (detect a deep effect ≥~0.02, or bound it below ~0.015), **not**
  for proving a deep effect smaller than the MDE — stated honestly.
- **Data verdict: RUNNABLE on 001075 today, no new data.** 0 bytes fetched; CPU-seconds–minutes;
  reuse the exact on-disk cache. **No minimum-additional-data blocker** for the ≥2-hop test. (The
  only sparsity caveat is the 3 first-hop-light identities, which does not affect the DEEP claim.)

---

## 8. Leakage plan (held NEVER touches fit / selection / normalization / threshold / interval widths)

Reuse all four EXP-SNSR-01 constraints verbatim, extended for the new components:
- **(i)** No Funatlas/response-matrix lookup of a held identity's own row (structural guard:
  corrupt held responses ×1e6/sign/zero/perm → frozen operator bit-identical).
- **(ii)** Held excluded from ALL fitting/selection/normalization/threshold — **and the new
  conformal interval widths `q_{H,δ}` are set on TRAIN LOO residuals only.** α (`M2`), β (`M3`),
  `g`, spectral-radius scalar, sign threshold: TRAIN-only via leave-one-TRAIN-identity-out.
- **(iii)** Freeze → serialize → reload with no refit before any held prediction.
- **(iv)** Reuse the committed EXP-CELEGANS01 29-held/145-train split read-only (asserts
  held⊆eligible, held∩train=∅).
- **New guards:** (a) **hop labels are anatomy-only** — assert the stratum assignment is
  bit-identical under held-response corruption (it depends only on Cook, not on `measured`);
  (b) the **first-hop-only `M1`** and the **deep-scramble null** go through the same audit
  (`assert_no_held_in_audit`) and structural (`assert_frozen_independent_of_held`) guards as the
  twin; (c) stratified scoring and conformal coverage read held responses **only on the
  explicitly-unaudited FINAL-SCORING channel** (EXP-CELEGANS01_REVIEW check 1). The complete
  decision procedure (strata, `M0`–`M3`, deep-scramble ensemble, both bootstraps, conformal
  coverage, GO rule) is frozen **inside** `run_eval_v2` before the gated run; the thin real-run
  wiring only substitutes the committed split + on-disk cache (as in EXP-SNSR-01).

**Forking-paths note (MINOR-2, carried forward and worsened-then-mitigated).** The 29-held set
has now been scored by two model classes; EXP-SNSR-02 evaluates strata on the **same** set. The
pre-registration fixes strata, models, nulls, and the GO rule **before** the run; a **fresh
independent identity split** (8 seeds, as in the EXP-SNSR-01 robustness probe) is pre-registered
as a **non-gating confirmatory** check that the stratified verdict is not split-specific.

---

## 9. Pre-registration-ready metric + decision rule (stated BEFORE any run)

Let `Δ_DEEP[X] = twin − X` on the DEEP(d≥2) stratum (mean over held identities).

- **PRIMARY GO — "captures beyond-first-hop interactions" (H1 confirmed):** ALL of —
  1. `Δ_DEEP[stimulus-only] > 0`, paired-held-id CI **and** cluster-over-animals CI both exclude 0;
  2. `Δ_DEEP[first-hop-only M1] > 0`, paired-held-id CI excludes 0 (the richer class beats the shallow class on deep responses);
  3. twin beats the **deep-scramble null** ensemble (0/≥60 ≥ twin on the DEEP stratum);
  4. uncertainty gate: deep-stratum empirical coverage within ±0.10 of nominal (not grossly overconfident) **and** twin Interval Score ≤ stimulus-only Interval Score at matched coverage.
  → License: *"On held-out C. elegans optogenetic data, the biologically-constrained
  functional-connectivity twin predicts polysynaptic (≥2-hop) responses better than
  stimulus-only AND first-hop-only models, beyond direct connections, with specific deep wiring
  (deep-scramble null) and calibrated uncertainty."* (Still: prediction, not reconstruction.)

- **BOUNDED-NEGATIVE beyond-first-hop (H0; the honest-prior expected outcome, fully publishable):**
  `Δ_DEEP[stimulus-only]` **or** `Δ_DEEP[M1]` CI **includes 0**. → Report straight: the
  EXP-SNSR-01 advantage is a **first-hop structure→function correction that does not extend to
  polysynaptic responses**; quantify the first-hop vs deep decomposition (§3). **No spin, no DOF
  search to rescue a positive.**

- **PARTIAL (reported):** `Δ_DEEP[stimulus-only] > 0` CI-separated but `Δ_DEEP[M1]` CI includes 0
  → the deep gain is not distinguishable from the first-hop map's class/bias generalization
  (ambiguous; de-rated).

- **Always reported regardless of branch:** the first-hop-vs-deep decomposition of +0.0225; the
  d=2 vs d≥3 secondary; full calibration curve + per-stratum coverage; the fresh-split
  confirmatory. Decision on amplitude-Spearman; sign accuracy remains non-discriminative.

No post-hoc metric, stratum boundary, model, null, or grid change after freeze.

---

## 10. Honest prior, one sentence (for the owner, to be echoed in the result)

> The most likely outcome is that the EXP-SNSR-01 advantage **concentrates at first-hop and does
> NOT survive into the ≥2-hop stratum** — a bounded, informative beyond-first-hop **negative**
> that would sharpen (not overturn) the EXP-SNSR-01 positive and converge with OBRI's three
> CAUSAL-TWIN negatives and Randi 2023; EXP-SNSR-02 is designed to detect a genuine polysynaptic
> signal (≥~0.02) if it exists **and** to bound it honestly if it does not, on data that is
> **abundantly powered for the ≥2-hop test** (3534 held deep responses, all 29 identities).

---

## 11. Feasibility / compute / footprint

CPU, deterministic, seconds–minutes (EXP-SNSR-01 ran in ~16 s; the deep-scramble ≥60-draw
ensemble adds minutes). **0 bytes fetched** — reuses `EXP-CELEGANS01/cache/trials.npz` (98,340
trials, 222 identities, 104 animals), the Cook loader, and the committed split. New code =
`snsr02_twin.py` (extends the frozen `snsr01_twin.py`: BFS hop labels, stratified scoring,
`M1` first-hop-only, `M3` explicit-2-hop, deep-scramble null, conformal uncertainty, the §9 GO
rule — all frozen before the run) + `tests/test_snsr02_leakage.py` + this design. Data never
committed; result JSON gitignored under `experiments/EXP-SNSR/cache/`.

*Design only. No real held-out eval was run; no held-identity deep accuracy was computed or
viewed. Next: director commit → freeze → independent adversarial review → gated real run.*

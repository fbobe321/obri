# EXP-BV01 — Biological validation: does the FROZEN unified rule PREDICT Stahl 2022?

**Date:** 2026-11-13 · **PRD:** v2.1 (P0) §2+§3+§8 · **Milestone:** biological-validation ·
**Evidence level:** `synthetic_validation`. Biological claim level:
**`held_out_biological_prediction (SUMMARY-LEVEL)` at best** — the Stahl Dryad deposit
(doi:10.5061/dryad.dfn2z353h) is **verified NON-PUBLIC** (0 versions, download 401, landing 404;
`data-manifests/stahl2022_dryad.yaml`). e3_biological = **not_evaluable**. **No human→fly
transfer.** `torch.set_num_threads(1)`.

> **The question (zero-shot, no refit).** Does the **FROZEN** unified plasticity rule
> (`experiments/EXP-PL09/unified_rule.py` + `projectv/circuits/plastic_synapse.py`, parameters
> asserted unchanged) **PREDICT** Stahl et al. 2022's compartment-graded GRAB-ACh release
> plasticity — a **spatial gradient** (appetitive: potentiation proximal γ1 → depression distal
> γ5, linear) with a **valence-dependent sign reversal** (aversive reverses in γ2–γ3; N≈27/27/12)
> — **without any refitting**? BV01 extends PL07's single-finding into a full validation: the
> seven §3 questions, baselines, the two-pathway alternative, uncertainty, and the PL11 readout
> angle. **Honest expected outcome: a partial/negative zero-shot result** (PL07 already showed the
> gradient does not emerge) — a **valuable** validation finding that localizes a wrong assumption,
> not a failure to hide (§8).

## A reusable, auto-ingesting pipeline

`experiments/EXP-BV01/` is a pipeline, not a one-off:

- **`stahl_target.py`** — a clean INGESTION interface. `load_stahl_target(prefer="auto")` tries
  the **real** loader `projectv/living/stahl_loader.py` (owned by the data agent; imported
  read-only, never created/edited) via recognised entry points
  (`load_stahl_target` / `stahl_target` / `StahlTarget` / `TARGET`), and **falls back** to the
  encoded **summary** target. The result is normalised + validated to one schema; the **same
  scoring** runs on either source. The only downstream difference is `target["fidelity"]`
  (`raw` vs `summary`) — which caps how strong a claim BV01 may make. **When real Stahl data
  lands, BV01 auto-upgrades with no code change** (a unit test proves the auto-ingest path).
- **`stahl_summary_target.json`** — the encoded SUMMARY target, **explicitly flagged
  summary-level**, with full provenance (digitized from the published gradient + valence pattern;
  Dryad NON-PUBLIC status recorded). The **sign pattern / geometry** is the load-bearing content;
  magnitudes carry wide uncertainty.
- **`run_bv01.py`** — the scorer (reuses PL07 compartment extraction + the PL09 unified rule,
  **read-only**). **`assert_frozen()`** fails loudly if any unified-rule parameter drifts from its
  committed value — the integrity guard that makes the headline **zero-shot, not fitted**.

## Encoded vs predicted (anti-circularity — read before crediting anything)

| layer | content | credit |
|---|---|---|
| **ENCODED biological INPUT** | the appetitive↔aversive **SIGN** per compartment (receptor hook; Handler DopR1/DopR2). The **net sign** of plasticity follows directly from it. | **NOT credited** |
| **PREDICTED (genuine zero-shot)** | the cross-compartment **GEOMETRY within one valence** (the γ1→γ5 gradient); the **location** of the aversive γ2–γ3 reversal; numerical stability; the within-compartment bidirectional split. Must emerge from each compartment's **REAL bouton heterogeneity**, not the encoded sign. | the actual result |

## Zero-shot result on the seven §3 questions (FROZEN unified rule, SUMMARY-LEVEL)

Headline rule = the **unified** rule under matched **coincident** odor+DA pairing (where the
timing kernel is positive and it reduces to the magnitude/receptor candidate). Global crossover θ
from the pooled boutons (identical for every compartment — PL07 convention). `make_odor(..,40)`,
N_pairings=8.

| # | §3 question | verdict | what it means (summary-qualified) |
|---|---|---|---|
| **1** | **Direction** per compartment? | **FAIL** (2/5) | Uniform appetitive conditioning **potentiates in every compartment**; matches Stahl's sign only proximally (γ1,γ2), **misses the distal reversal**. The valence sign is ENCODED, so this tests only the sign's cross-compartment geometry. |
| **2** | **Magnitude** pattern? | **FAIL** | Model magnitudes are potentiation everywhere and **non-monotone** (bouton medians 4,2,4,8,4), **anticorrelated** with Stahl's linear proximal→distal decline. |
| **3** | **Spatial GRADIENT**? | **FAIL** | **Decisive negative (preserved).** Model slope **≈ +0.035** (positive, non-monotone) where Stahl requires a **negative, monotone-decreasing** slope. Bootstrap over 12 odor draws: slope 95% CI ≈ [+0.024, +0.054], **P(slope<0)=0.00**. |
| **4** | **Held-out** measurement (not in PL01-PL12)? | **FAIL** | The **aversive γ2–γ3 localized reversal** (never scored before) is **not reproduced**: uniform aversive conditioning **globally** flips the sign (encoded rec=−1), it produces **no mid-axis localized reversal**. Same root cause as Q3. |
| **5** | Beats **simpler** models? | **TIE (all fail)** | On the Stahl gradient **no** model — frozen unified **or** fixed/Hebbian/unidirectional-3factor — reproduces the negative monotone slope. (Honest nuance: Hebbian and 3factor get the slope *sign* by coincidence of the bouton geometry, but neither is monotone and both are unidirectional.) The frozen rule is **not inflated to a win**; its real edge is a **different** measurement (the within-compartment bidirectional split, which the baselines structurally cannot produce). |
| **6** | Distinguishes from **two-pathway**? | **CANNOT (at summary)** | Neither the frozen rule nor the two-pathway alternative (two three-factor arms, different eligibility τ, rec ±1) reproduces the gradient — both are driven by the same real bouton geometry. The summary **lacks the resolution** to separate them. |
| **7** | Numerically **STABLE** under both valences? | **PASS** | The PL12 valence-aware soft bound holds: both valences stay **finite and bounded** in [g_min,g_max] with low clip fraction; **aversive no longer hard-pins** at the clip. The one unambiguous PASS. |

**Bottom line (zero-shot, summary-level).** The frozen unified rule **does NOT predict Stahl's
spatial gradient** (Q3) nor the **held-out aversive γ2–γ3 reversal** (Q4). Direction/magnitude are
driven by the **ENCODED** sign + the **non-monotone real bouton geometry**, not by a genuine
proximal→distal mechanism. It is **numerically stable** (Q7). This **confirms and quantifies PL07's
negative** with the full question set, baselines, and uncertainty. **Root cause** (PL07/PL13): the
Shiu-630 KC→MBON bouton distribution is **non-monotone along the γ axis**, and because the *same*
uncalibrated contact count sets both the readout weight `w0` and the magnitude-sign Ca proxy, the
spatial gradient cannot emerge without changing the rule/baseline.

## Zero-shot vs fitted (kept SEPARATE — §8)

The zero-shot result above is the headline, on the **frozen** model. We additionally **note** (NOT
as validation, and **not run as a headline**) what a *calibrated fit* would need: (a) recalibrating
contacts→Ca **independently** of contacts→w0 (decoupling the magnitude-sign variable from the
non-monotone bouton medians — a **rule/baseline** change owned by other agents, out of BV01 scope);
or (b) adding a compartment-graded DA/receptor ramp — which would **ENCODE** Stahl's gradient, not
predict it, and is therefore **explicitly disallowed** as validation. **No sign/receptor/compartment
rule was tweaked to manufacture agreement** (§3); no per-compartment θ refit was used for the
headline (PL07 already showed the negative survives per-compartment θ).

## §4 / PL11 readout constraint — what Stahl (summary) does and does not resolve

Stahl measures **presynaptic GRAB-ACh RELEASE** (CS+:CS− ratio). The frozen model's plastic
variable is **postsynaptic efficacy gain `g`** (`w = g·w0`). In the model the release proxy
(`ObservationModel.ach_release = f(pre·bouton)`) **does not depend on `g`**, so the learned
plasticity maps to a release change **only under an assumed release-locus coupling** — and Davidson
2023 explicitly found **Ca ≠ ACh** (release dissociates from the presynaptic Ca that sets the sign).
So:

- **Can the summary resolve the readout (contact-count vs efficacy vs plasticity-direction vs MBON
  response)?** **No.** It constrains only that plasticity is **expressed as a graded presynaptic
  RELEASE change** (favouring a presynaptic-release readout over a pure postsynaptic-efficacy one);
  it cannot resolve efficacy-vs-release coupling, and does not touch contact-count or MBON output.
- **The exact missing measurement:** a **paired, same-conditioning, same-compartment** measurement
  of (i) presynaptic ACh release **and** (ii) KC→MBON efficacy / MBON output — to establish whether
  Stahl's graded release plasticity is the **same variable** as the postsynaptic efficacy the model
  learns (PL13's single most decisive datum). Plus the **raw per-compartment CS+:CS− ratios** (the
  non-public Dryad deposit) to upgrade this test from **summary** to **raw**.

## Honest evidence level

`synthetic_validation`; biological claim = `held_out_biological_prediction (SUMMARY-LEVEL)` at best;
e3_biological = `not_evaluable`. Negatives preserved: **Q1–Q4 fail**, Q5 is a tie (all fail), Q6
cannot distinguish at summary, only **Q7 passes**. A failed prediction that **localizes a wrong
assumption** (contacts→Ca ≡ contacts→w0) is a **valid** validation outcome (§8) — it tells the
fleet exactly what would have to change (decouple the magnitude-sign variable from the readout
weight at the source) and what datum would adjudicate it. The pipeline **auto-ingests** a real
Stahl loader the moment the data agent produces one, at which point the same seven scores rerun at
**raw** fidelity.

## Reproduce
```bash
.venv/bin/python experiments/EXP-BV01/run_bv01.py
.venv/bin/python -m pytest tests/test_bv01.py -q
```
Pipeline: `experiments/EXP-BV01/run_bv01.py` · target interface: `experiments/EXP-BV01/stahl_target.py`
· encoded summary + provenance: `experiments/EXP-BV01/stahl_summary_target.json` · results:
`experiments/EXP-BV01/results_bv01.json` · tests: `tests/test_bv01.py`. Reused **READ-ONLY**:
`experiments/EXP-PL07/run_pl07.py`, `experiments/EXP-PL09/unified_rule.py`,
`projectv/circuits/{mushroom_body,plastic_synapse}.py`. No shared/other-agent file is edited.
# EXP-WORM-L1 — Level-1 circuit-participation benchmark: RESULT — **NO-GO (first-class negative)** (2026-11-25)

**Endpoint (pre-registered, sealed):** per-SOURCE **first-hop Average Precision (AP)**, model
(connectome reachability **+ receptor-grounded postsynaptic sign**, rung ii) vs the
**target-marginal participation baseline**, held-source paired CI, decisive **matched sign-shuffle**
null. Run on the **existing DANDI:001075** single-neuron-stim → whole-brain atlas, committed 145/29
held-identity split. CPU-only, 36.7 s. `synthetic=False`.

**Design source of truth (frozen, not re-opened at scoring):**
`SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md` (v2, 8 fixes) + `EXP-WORM-L1_REVIEW.md` (GO-on-fixes) +
the sealed manifest `validation/exp_worm_l1.py`. Launcher (ON-6 wiring): `validation/l1_launch.py`.
Result JSON (gitignored): `validation/outputs/l1_run/l1_result.json`
(manifest `61ffcd70…`, obs `299d7089…`).

**HONESTY FRAME (binding):** L1 = circuit **participation** (Level-1 classification), **DISTINCT**
from L2 dynamics (the negative amplitude endpoint) and L3 emulation. This result is a **negative**:
the worm connectome + receptor-sign model does **not** predict first-hop participation better than
the trivial target-marginal baseline — it is **significantly worse**, and does not beat the matched
sign-shuffle null. It is **not** a dynamics win, **not** reconstruction, **not** recovered
weights/memory/identity. The null-leaning prior was pre-registered as a valid outcome; it is borne
out (and is somewhat stronger than "deep-null" — the model is below baseline even at first hop).

---

## 0. STEP-0 prior-art briefing (mandatory ORKB gate; ran live on .20, `orkb_ro`, :5432)

`prior_art_check("circuit participation prediction C. elegans single-neuron stimulation")` →
`evidence_status=ok`, **`must_account_for_known_negatives=true`**. Counts: prior_experiments 5,
known_negatives 6, reviewed_conclusions 7, running_no_verdict 3, datasets 10, open_questions 54,
distinct_citations 15. Citations include `PMC11446845` (Shiu 2024), `10.1016/j.cell.2021.06.023`
(Randi/Leifer), `10.1371/journal.pcbi.1007974` (Fenyves receptor-sign), `EXP-SNSR-01_RESULT.md`,
`SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md`.

**Known negatives surfaced + how the L1 design accounts for each:**

| Surfaced known-negative | How L1 accounts for it |
|---|---|
| **EXP-CELEGANS01** — connectome-propagation causal twin does NOT beat stimulus-only (held-out) | L1 tests a **different, coarser endpoint** (participation classification), but pins the bar to the **same trivial target-marginal baseline** that defeated the twin at L2 — not AUC=0.5. |
| **CLM-RANDI-ANATOMY-FUNCTION-POOR** — "fairly poor agreement between anatomy-based predictions and measurements" (R²<0) | Pre-registered **null-leaning prior**; the Randi finding predicts exactly the first-hop-small / deep-null (or below-baseline) pattern we then observed. |
| **CLM-SB-CELEGANS01** — connectome reconstruction insufficient for held-out interventions | L1 does **not** claim reconstruction; a positive would license only "predicts *which* neurons participate, first-hop, slightly better than baseline". |
| **CLM-CENGEN-LIMITATIONS** — CeNGEN = transcript (mRNA) presence, not protein/surface/functional current | The receptor-sign table is **[INFERRED]**, flagged so; converges with the receptor-sign L2 NO-GO that an inferred (not measured) property did not clear the bar. |
| **EXP-BV01 / EXP-LEARN01** (reviewed negatives, different tasks) | Out of scope; noted. |
| Open Q **CLM-SHIU-L1-NOT-L2**, **CLM-WORM-RECEPTORSIGN-INPROGRESS** | The L1↔L2 distinction is the organizing lens here; the receptor-sign run has since completed (NO-GO) and is the frozen input. |

The briefing also re-surfaced the **DANDI:001075 measurement wall** (metadata-only in ORKB;
~4.07 TB raw never bulk-ingested; held-out identities not unlocked) — respected: L1 reused only the
already-extracted on-disk cache and the committed 145/29 split, scored held **once**.

Note: the just-completed receptor-sign NO-GO (`RECEPTOR_SIGN_VERDICT.md`) is **not yet in ORKB**
(it ingests only post-independent-review via the hook). The briefing correctly shows it as a
**running/no-verdict** open question, not a settled fact — the gate behaving as designed.

---

## 1. PRIMARY RESULT — per-source FIRST-HOP AP (the pre-registered decision)

Leakage guard **PASSED** (train objective bit-identical under held-row corruption). Held sources
scored **exactly once**. 20 of 29 held sources met the pre-committed first-hop floor (≥8 candidates,
≥2 positives, review m4). Both arms have **0 fitted DOF** (rank-based; sealed equal-capacity).

| quantity | value |
|---|---|
| measured first-hop participation **prevalence** (AP chance line) | **0.2890** |
| **model** AP (reach + receptor-sign, rung ii) | **0.4116** |
| **baseline** AP (target-marginal participation rate) | **0.5447** |
| **Δ = model − baseline** (held-source paired) | **−0.1331** |
| paired bootstrap 95% CI on Δ | **[−0.2299, −0.0415]** (excludes 0, **negative**) |
| p(model vs **MATCHED sign-shuffle** null), decisive | **0.886** |

**GO rule (first-hop): Δ>0 AND CI excludes 0 AND p(vs matched sign-shuffle) ≤ 0.05.**
Δ is **negative** and p=0.886 → **fails on both**.

### DECISION: **NO-GO**

Both the model and the baseline beat chance-at-prevalence (0.41 and 0.54 > 0.289) — the connectome +
receptor-sign does carry *some* first-hop participation signal — **but the model is significantly
WORSE than the trivial target-marginal baseline**, and does not beat the matched sign-shuffle. The
dominant, cheaply-available signal is *which target neurons are globally responsive* (target
marginal), exactly the confound the review (B1/M1) warned would otherwise manufacture a false
positive; pinning the correct baseline instead surfaces a clean negative.

### Matched necessity nulls (all three: model does NOT beat them)
| null | kind | null Δ mean | p(model beats) | beats? |
|---|---|---|---|---|
| **sign_shuffle** (DECISIVE) | flip_matched receptor-sign permutation | −0.1275 | 0.886 | **No** |
| wiring_shuffle | degree-preserving config-model Cook shuffle + gap | −0.1015 | 0.796 | No |
| proximity (proxy) | in-degree/hubness-matched model-score permutation | −0.1284 | 0.502 | No |

The nulls' Δ-vs-baseline (≈ −0.10 to −0.13) are **close to the real model's −0.1331**: perturbing
the mechanism barely changes the (already below-baseline) score, i.e. the receptor-sign / wiring
specificity is **not carrying first-hop participation information** beyond what the baseline holds.

> **Proximity-null caveat (honest):** no soma coordinates are among the committed frozen inputs, so a
> true physical-distance null is not constructible. The proximity null is implemented as an
> in-degree (hubness / global-responsiveness) matched permutation of the model's own drive — a proxy
> for the spatial confound. It is a **secondary** necessity qualifier; the GO rule rests on the
> decisive sign-shuffle, which the model also fails. The spatial/hubness confound is in any case
> largely absorbed by the target-marginal baseline (per-target response rate), which the model
> already loses to.

---

## 2. SECONDARY strata (reported, NOT in the GO rule)

| stratum | n sources | model AP | baseline AP | Δ | prevalence |
|---|---|---|---|---|---|
| first-hop (d=1) **[primary]** | 20 | 0.4116 | 0.5447 | **−0.1331** | 0.2890 |
| deep (d≥2) | 29 | 0.2292 | 0.2860 | −0.0568 | 0.1754 |
| aggregate (all) | 29 | 0.2640 | 0.2952 | −0.0312 | 0.1856 |

The model is **below the target-marginal baseline in every stratum** — no stratum licenses a
participation claim. This is the SNSR first-hop-small / deep-null pattern, re-expressed as AP and
here landing **below** rather than marginally above baseline, consistent with the L2 negative
(held amp-Spearman 0.089 < stim-only 0.129) and the receptor-sign NO-GO (p=0.22).

---

## 3. Pre-registered model (frozen before scoring; NOT tuned)

Signed-reachability drive, observation-free (graph + receptor-sign table only; reads no ΔF/F →
trivially leakage-safe): `M[i→j] = sign_ij · chem_norm[i,j] (+ gap_norm, sign-neutral)`,
`Drive = Σ_{k=1..6} 0.5^k M^k`, participation score `= |Drive[A,r]|`. `ALPHA=0.5`, `KMAX=6` are
fixed round constants (0 fitted DOF, data-independent like `SIGN_THR_MEAS=0.10`); they were
committed in the launcher before any held AP was computed and were **not varied or selected** on any
outcome. Sign enters first-hop scores only via multi-hop interference, so the decisive sign-shuffle
is a genuine test. Receptor sign = `receptor_sign_table.npz` (CeNGEN × Fenyves NT+R rule,
**postsynaptic receptor determines sign**; built with zero DANDI access). **The fly's
presynaptic-NT / basal-0 sign scheme was NOT transplanted** (owner binding).

---

## 4. Honest reading & status

A **NO-GO is a valid, first-class negative** and discharges the owner directive. It bounds a
specific claim under specific conditions: *the Cook connectome + the [INFERRED] receptor-grounded
postsynaptic sign, scored by a parameter-free signed-reachability drive, does **not** predict
first-hop circuit participation (|ΔF/F|>0.10 under single-neuron stimulation, across-animal
calcium) better than knowing each target's marginal participation rate — it is significantly worse,
and the receptor-sign and wiring specificity are not necessary to its (sub-baseline) score.* It does
**not** prove receptor biology or the connectome unimportant; it bounds **this representation** under
**this endpoint**. It converges with three prior negatives (CELEGANS01 L2, SNSR deep-null,
receptor-sign NO-GO) on the measurement-limited pattern: an **[INFERRED]** structural property does
not clear a held-out functional bar that a trivial **[MEASURED]**-marginal baseline clears.

**Independent adversarial review:** **NOT required.** The mandatory-review route is triggered only by
a *consequential POSITIVE* (GO); the harness did **not** fire the review marker (verified: no
`REVIEW_EXP-WORM-L1*` under `validation/outputs/review_requests/`). A negative is preserved as-is,
not promoted. (A routine re-compute / integrity check of this negative remains available as
flagship rigor, but it is not the mandatory GO-review.)

**Post-review ingest:** deferred — `ingest_reviewed_result` writes only after independent review; a
negative with no review stays out of the validated registry (recorded here, not promoted).

---

## 5. Hard-constraint compliance

CPU-only, single process (no GPU; `.22/.21` untouched). The frozen receptor-sign fits
(`gpu/outputs/addprop/`) were **read-only / untouched** (git clean). `.20`'s ORKB DB / forge-train
untouched (briefing via `orkb_ro`, SELECT-only, synced read-only tool files to `/tmp/orkb_harness`).
The DANDI:001075 raw was not re-ingested; held identities scored once via the committed split. The
run is checkpointed to the gitignored `validation/outputs/l1_run/l1_result.json`. **Committed: code +
this doc only (no data).**

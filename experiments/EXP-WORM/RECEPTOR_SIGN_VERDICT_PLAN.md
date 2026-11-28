# EXP-WORM / ADD-MEASURED-PROPERTY — Receptor-Sign Verdict Plan (ON-10 pre-build)

**Status:** PRE-BUILD ONLY (P1, CPU-only, READ-ONLY on the frozen store). **No verdict is drawn
from the live partial run.** The frozen candidate-(b) receptor-sign experiment is in flight on the
`.22`/`.21` GPU workers (152 fits total; 78/152 at prebuild time). This document + the verdict
script `gpu/receptor_sign_verdict.py` make the GO/NO-GO decision **instant and rigorous on
completion**: when the 152nd fit lands, one CPU command emits the pre-registered verdict and, on a
GO, fires the independent-review-request marker.

**Pre-registration lineage (binding, do not re-derive):**
`ADD_MEASURED_PROPERTY_DESIGN.md` (v2, commit 4d38d4f) → the 8-fix independent review
`ADD_MEASURED_PROPERTY_REVIEW.md` (GO on candidate (b) only) → the frozen run driver
`gpu/worm_addprop_run.py`. The verdict math below is a **verbatim mirror** of that driver's
`aggregate()` and of `worm_infer.paired_delta` — this plan adds *no new statistical method*, only a
CPU-only, read-only re-aggregation + a strict completeness gate + the review hook.

---

## 0. Hard constraints (ON-10)

- **CPU-only**, numpy-only; runs on `external/venv-eworm/bin/python` (no torch; the GPU driver can't
  run here). The verdict is a pure function of the completed per-fit JSONs.
- **READ-ONLY on `gpu/outputs/addprop/`.** The script opens fit JSONs for reading only and
  **refuses** (`SystemExit`) to write any path under the frozen store (`_assert_not_in_frozen_store`).
  Verified: the store's file-stat checksum is identical before/after a full read-only run.
- **Never signals / contends with the `.22`/`.21` workers.** No claims, no checkpoints, no writes.
- **Draws NO conclusion from the partial run.** The completeness gate (below) emits `PENDING —
  NOT A VERDICT` for anything short of all 152 fits. The 78/152 partial numbers are **not** a verdict.
- **No data commits.** Verdict JSON + review markers land under `validation/outputs/` (gitignored,
  WP-F convention). Only `gpu/receptor_sign_verdict.py` + this md are committed.

---

## 1. The pre-registered GO rule (restated verbatim — the sole authority is the DESIGN §1)

Candidate (b) — connectome + receptor-expression-derived (**INFERRED**) postsynaptic sign (**M**)
vs connectome-only baseline (**B**), identical except the per-edge sign layer, **equal DOF** (both
fit the same six edge-class scalars; sign is loaded fixed, not an ABC free param).

**GO ⇔ all four hold:**
1. **Beats connectome-only on held-out:** `Δ₁ = M_held − B_held > 0` with paired-bootstrap 95% CI
   excluding 0. (Primary metric = sign-blind per-identity amplitude-Spearman `amp_spearman`, over
   the locked 29 held identities; 2000-boot paired bootstrap, **seed 12345**.)
2. **Attributable to the REAL receptor sign (decisive):** `Δ₁` exceeds the **flip-matched null**,
   reported as exact rank-based **p = (#nulls ≥ Δ₁)/(K+1) ≤ 0.05**, K ≥ 50. Plain + degree-matched
   nulls reported for context.
3. **Anti-hollow-win:** `M_held` reported against stim-only **0.1291** (and connectome-only 0.0889).
   Because `B = 0.0889 < 0.1291`, "beats connectome-only" is **not** a functional win on its own.
4. **Sign-sensitivity evidenced:** the sign-sensitive secondary readouts S1 (signed-response
   Spearman) and S2 (d=1 per-edge sign-agreement) are reported in the same pass (reported, **not
   gated**), so a null can be attributed between "metric can't see sign" and "sign doesn't help."

A result passing (1) but not (2) is **NOT a GO** ("any imposed sign helps"). A GO (1∧2∧3∧4) is a
**consequential positive** → mandatory independent adversarial review (§4) before **any** claim.
A **NULL is a valid, informative bounded-negative** (symmetric with M5) — read jointly with S1/S2.

---

## 2. The two-verdict interpretation frame (owner's binding frame)

Two **distinct** verdicts, kept separate in every writeup:

- **(V1) M beats matched-random signs (flip-matched null, p ≤ 0.05)** → **supports the VALUE of
  receptor biology**: the *real* receptor-derived sign pattern carries held-out-predictive
  information that random sign patterns of equal structure do not.
- **(V2) M still below the stimulus-only baseline 0.1291** → a **validated INCREMENTAL improvement,
  NOT a reconstruction** of worm neural function. The connectome-only shortfall is partially closed,
  not erased.

These are not mutually exclusive: the expected-plausible GO outcome is **V1 ∧ V2** — "receptor
biology demonstrably helps, and it is still not reconstruction." The verdict script encodes exactly
this in its `interpretation` field (`_interpret`).

**Honesty labels (binding):**
- Receptor sign is **[INFERRED]** — CeNGEN scRNA-seq *measures* receptor expression; the Fenyves
  2020 pharmacology rule *derives* the per-edge sign. It is **NOT [MEASURED]** per edge. Never write
  "independently-measured synaptic sign/weight."
- Independent **modality** (scRNA-seq) + independent **datasets** (CeNGEN Taylor 2021 + Hobert +
  Fenyves rule), distinct from the DANDI:001075 functional held set. Shares only presynaptic-NT
  identity with B (where they agree); the new content is purely **postsynaptic**.
- Behaviour ≠ neural reconstruction; a derived-sign layer ≠ biological validity. The receptor layer
  makes the forward map more *constrained*, not *proven correct*.

---

## 3. The verdict script — `gpu/receptor_sign_verdict.py`

**Inputs (READ-ONLY):** `gpu/outputs/addprop/fits/*.json` — one JSON per fit written atomically by
the driver. Each carries `amp{per,ids,mean,n}` (primary), `signed{per,ids,mean}` (S1), `s2{agree_frac,n,n_agree}` (S2).
Worklist = `B` + `M` + `{flip_matched,plain,degree_matched}_{000..K-1}` (2 + 3K = **152** at K=50).

**What it computes (mirrors `worm_addprop_run.aggregate` exactly):**
- `Δ₁ = M_held − B_held` via `paired_delta(seed=12345, nboot=2000)` → `delta`, 95% `ci`, `excl0`.
- Per null type: point-delta of each null vs B (`_point_delta`), then exact rank-based
  `p = (#null_δ ≥ Δ₁)/(K_done+1)`; `flip_matched` is **decisive**.
- `M_vs_bars` anti-hollow-win framing vs 0.1291 / 0.0889.
- S1 signed paired bootstrap (seed 23456) + S2 sign-agreement Δ (reported, not gated).
- `decision = GO ⇔ Δ₁>0 ∧ excl0 ∧ p(flip_matched)≤0.05`; else `NO-GO`.

**Completeness gate (the safety that forbids a partial verdict):** `is_verdict=True` and a GO/NO-GO
are emitted **only** when `n_done == 2 + 3K` **and** every null type has `≥ K` completions.
Otherwise `decision = "PENDING"`, `is_verdict=False`, with a `NOT A VERDICT (n/152)` message. Proven:
on the live 78/152 store the script returns `PENDING` and writes nothing to the frozen store.

**On a GO → independent-review hook (`fire_review_hook`):** writes an immutable content-addressed
`REVIEW_receptor_sign.<sha>.json` marker under `validation/outputs/review_requests/`, reusing the
WP-F `validation/harness.py::_default_review_hook` convention. **Never self-promotes** — it only
routes to the §4 checklist. (Fired only with `--emit-review`; a GO without the flag prints the
instruction to re-run with it.)

**Dry-run / plumbing proof (NOT a verdict):**
```
# synthetic planted + flat + incomplete fixtures (temp dir; never touches addprop/)
external/venv-eworm/bin/python gpu/receptor_sign_verdict.py --selftest
#   [planted] decision=GO   (Δ=+0.0300, excl0, p_flip=0.000) + review marker fired
#   [flat]    decision=NO-GO (CI incl 0, p_flip >> 0.05)
#   [partial] decision=PENDING / is_verdict=False (17/152)   -> completeness gate works
```
This is **plumbing validation only** — synthetic fixtures, `synthetic=True`, labelled NOT A VERDICT.

**On completion (one command, instant verdict):**
```
external/venv-eworm/bin/python gpu/receptor_sign_verdict.py --emit-review
# reads all 152 fits READ-ONLY -> prints GO/NO-GO + the two-verdict interpretation,
# writes the verdict JSON to validation/outputs/, and (on GO) fires the review marker.
```

---

## 4. Pre-registered ADVERSARIAL-REVIEW CHECKLIST (mandatory before ANY consequential-positive promotion)

A GO is **PENDING INDEPENDENT ADVERSARIAL REVIEW** until a reviewer *independent of the run* signs
off every item below. The verdict script routes here; it does not and cannot promote. (The harness
caveat applies: process integrity ≠ construct validity — the reviewer supplies the judgement the
automation cannot.)

**A. Leakage re-check**
- [ ] `leakage_guard` present and PASSED in **every** fit JSON (B, M, all nulls):
      `train_objective_bit_identical_under_held_corruption == true` and
      `audit_train_stim_disjoint_from_held == true`.
- [ ] Held set never tuned on: held responses entered only final scoring; the 29 held ids are the
      committed EXP-SNSR-01/CELEGANS01 split, disjoint from the 145 train.
- [ ] Frozen receptor-sign table built with **zero held-data access**; the DANDI:001075-independence
      provenance log is present and checks out (`RECEPTOR_SIGN_TABLE_BUILD.md`).

**B. Null validity (the decisive control)**
- [ ] All three null types have **K ≥ 50** completed fits (frozen; driver refuses K<50).
- [ ] Every null re-fit the **IDENTICAL** ABC budget/rounds/draws/keep/seed as M (full ~120k) —
      **no reduced-budget nulls** (would bias null-Δ down → false GO). Spot-check `abc` + `abc_seed`
      in null JSONs == M's.
- [ ] **Decisive null is flip-matched** (matched-random signs that keep each presynaptic neuron's
      default sign, permuting only which postsynaptic targets carry the receptor deviation). The GO p
      is scored against flip-matched, **not** the weaker plain/degree shuffles.
- [ ] Rank-based `p = (#nulls ≥ Δ₁)/(K+1)` computed exactly as pre-registered; plain + degree-matched
      reported for context; sanity: degree-matched guards against sign∼count/hubness confounds.

**C. Held-out integrity & capacity/DOF**
- [ ] B and M fit the **IDENTICAL six free params** (equal DOF) — M has no capacity advantage; the
      only difference is the fixed per-edge sign *pattern*. (Confirm `theta_mean` keys == `PARAMS`.)
- [ ] Uncovered edges (~71/3709 Fenyves-uncovered) keep B's presynaptic default → **M ⊇ B** on sign
      coverage (M can only add postsynaptic info, never remove B's).
- [ ] Δ₁ CI and p are reproducible from the committed per-fit JSONs (re-run the verdict script;
      deterministic seeds 12345/23456).

**D. The two-verdict interpretation frame (§2) is honored in the writeup**
- [ ] **V1 and V2 stated separately.** If GO with `M_held < 0.1291`: framed as "receptor biology
      demonstrably helps (V1) **and** still below the stimulus-only baseline → incremental, **not**
      reconstruction (V2)." No clean functional-win headline when M < 0.1291.
- [ ] **[INFERRED] ≠ [MEASURED]** stated: receptor expression measured, per-edge sign *derived* via
      the Fenyves rule. No "independently-measured sign" wording anywhere.
- [ ] Independent modality/datasets vs DANDI:001075 stated; only presynaptic-NT identity shared with B.
- [ ] Primary metric flagged **sign-blind**; a null read jointly with S1/S2 (metric-blindness vs
      biology). "Behaviour ≠ neural reconstruction; derived-sign layer ≠ biological validity."
- [ ] Alternative bounded contributors acknowledged (sensory transduction, body mechanics/calibration,
      neuromodulation, static-graded vs state-dependent structure, unit calibration) — attribution to
      the sign layer comes **only** from the flip-matched null, never by assumption.

**E. Selection / multiplicity**
- [ ] Candidate (b) is the **SOLE PRIMARY**, evaluated **once** against the locked held set. (c)/(d)
      are separate secondaries with their own held-once budgets; if >1 primary is ever promoted, apply
      Bonferroni/Holm over the number of primary held-evaluations.

**Sign-off:** reviewer name/id, date, commit of the completed fits manifest, and an explicit
"promote / do-not-promote / revise" verdict. Only on a clean sign-off does a GO become a claim.

---

## 5. Artifacts & provenance

- Committed (this WP): `gpu/receptor_sign_verdict.py` + `RECEPTOR_SIGN_VERDICT_PLAN.md`.
- Gitignored (no data commits): the verdict JSON (`validation/outputs/receptor_sign_verdict/…`),
  review markers (`validation/outputs/review_requests/…`), and the entire frozen store
  (`gpu/outputs/addprop/…`).
- Determinism: Δ₁ seed 12345, S1 seed 23456, nboot 2000 — all mirrored from the frozen driver.
- Verified at prebuild: self-test PASSED (planted→GO, flat→NO-GO, incomplete→PENDING); real
  partial store (78/152) → `PENDING — NOT A VERDICT`; frozen store byte-stat checksum unchanged by a
  full read-only pass.

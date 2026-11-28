# EXP-WORM-L1 — RUN-READINESS (Night Work Package ON-5)

**Status:** READY TO LAUNCH — **GATED**. CPU-only. **Do NOT launch until the frozen receptor-sign
eval on `.22` completes.** This package makes L1 launch-ready; it does **not** run the real
evaluation (that is gated and was not run here).
**Date:** 2026-11-24 · Working dir `.` · Repo HEAD at authoring: `714594516`.
**Design source of truth (frozen, do NOT re-open at scoring time):**
`experiments/EXP-WORM/SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md` (v2, 8 review fixes) +
`experiments/EXP-WORM/EXP-WORM-L1_REVIEW.md` (CHANGES-REQUIRED → all 8 fixes closed → GO-on-fixes).
**Harness-manifest code:** `experiments/EXP-WORM/validation/exp_worm_l1.py` (sealed immutable
manifest + plan contracts + SYNTHETIC plumbing dry-run).

---

## 0. One-line verdict

**L1 is run-ready.** The design is fully specified and all review fixes are closed; every frozen
input is on disk and checksummed; the pre-committed decision rule is sealed into an immutable,
leakage-safe WP-F manifest; and the pipeline PLUMBING passed an end-to-end SYNTHETIC dry-run
(17/17 harness suite still green). The **one** thing between "gate opens" and "result" is wiring
the two real plan-builders to the committed DANDI loaders (step 2 below) — a small, named step —
then running the harness once. **Nothing else blocks an instant launch.**

---

## 1. Readiness checklist (all ✅ unless noted)

| # | Item | State | Evidence |
|---|---|---|---|
| 1 | Design fully specified, 8 review fixes closed | ✅ | §4.5 crosswalk B1,B2,M1–M4,m1–m5 in the design doc; review verdict CHANGES-REQUIRED → fixes present |
| 2 | Single PRIMARY endpoint pre-committed | ✅ | per-source first-hop **AP**, vs **target-marginal**, rung **ii**, held-source paired CI (design §4.2) |
| 3 | Label + denominator + chance pre-committed | ✅ | `participate = \|ΔF/F\|>0.10`; denominator = recorded Cook-named ≠ A (honest set, **not** ≥5-resp); AP chance = **measured prevalence**, never 0.5 |
| 4 | Frozen inputs present on disk | ✅ | `cook_herm.npz`, `receptor_sign_table.npz`(+`.provenance.json`), `relay_motifs_v4.json`, `frozen_twin.pkl` — all 5 checksummed by `frozen_input_checksums()` |
| 5 | DANDI:001075 stim→whole-brain cache on disk | ✅ | `experiments/EXP-CELEGANS01/cache/` — 113 `f_sub-*.json` + `trials.npz` extractor + `frozen_twin.pkl` |
| 6 | Committed 145/29 identity split reused read-only | ✅ | `exp_celegans01.py` `SEED=0`, `HOLDOUT_FRAC=0.20`, deterministic `rng.shuffle` over eligible identities |
| 7 | Nulls = 3 **matched** controls, decisive one matched | ✅ | `sign_shuffle`(flip_matched, **decisive**), `wiring_shuffle`(degree_matched), `proximity`(distance_matched); seal refuses an unmatched decisive null |
| 8 | Immutable manifest seals + verifies | ✅ | `exp_worm_l1.py --seal-only` → sealed+verified, checksum `6f55dfa4…`, decisive-null-matched=True |
| 9 | Leakage / exactly-once / review-on-GO guards inherited | ✅ | manifest enforces train/held disjoint, endpoint-on-held, equal 0-DOF; harness enforces held-corruption invariance + exactly-once + review hook |
| 10 | End-to-end plumbing dry-run passes (SYNTHETIC) | ✅ | `exp_worm_l1.py --dry-run` → guard PASS, held n=6/arm, AP computed, 3 nulls × 60 draws, paired CI, decision rendered. **SYNTHETIC / NOT a result** |
| 11 | Receptor-sign fly-sign NOT transplanted | ✅ | model arm = receptor-grounded **postsynaptic** sign only (design §6 binding) |
| 12 | Real data-loader glue wired to committed loaders | ⬜ **remaining** | step 2 below — reuse `load_pooled()` / `cook_resps()` / `hop_distances()`; **not** done here (gated, unverifiable without a real run) |

The only open box (#12) is the real-data plan-builder bodies. They are **fully specified** as
contracts in `exp_worm_l1.py` (the "REAL run — plan-builder CONTRACTS" block) and reuse committed,
leakage-audited loaders; they were intentionally not executed (the RUN is gated, and running them
on real data is exactly what this package must not do).

---

## 2. EXACT LAUNCH SEQUENCE (run the moment receptor-sign finishes)

> Interpreter: `experiments/EXP-WORM/external/venv-eworm/bin/python` (CPU, numpy-only).
> **Precondition (BLOCKING):** the frozen `.22` receptor-sign eval is COMPLETE and its result
> committed. Do not touch `.22/.21`. CPU-only; no data commits.

**Step 1 — confirm the gate + plumbing (safe, no real eval):**
```bash
cd experiments/EXP-WORM
external/venv-eworm/bin/python validation/run_tests.py          # expect: 17 passed, 0 failed
external/venv-eworm/bin/python validation/exp_worm_l1.py --seal-only   # manifest seals+verifies, 5 frozen inputs present
external/venv-eworm/bin/python validation/exp_worm_l1.py --dry-run     # SYNTHETIC plumbing PASS (NOT a result)
```

**Step 2 — wire the two real plan-builders (the single remaining step), reusing committed loaders:**
In a launcher `validation/l1_launch.py`, implement the 4 callables to the contracts documented in
`exp_worm_l1.py`, reusing (do NOT reimplement):
- `EXP-CELEGANS01/exp_celegans01.py` → `load_pooled()` (pooled stim→ΔF/F), `cook_resps(s)` (Cook-named
  recorded responders for source `s`), `meas_sign`/`SIGN_THR_MEAS=0.10`, `CONF_THR=0.75`, and the
  committed `SEED=0` / `HOLDOUT_FRAC=0.20` split → `train_ids` (145) / `held_ids` (29).
- `EXP-SNSR/snsr02_hopstrat.py` → `hop_distances(names, chem, gap)` for the FIRST-HOP (d=1) stratum.
- `gpu/receptor_sign_table.npz` → signs for the model's signed-reachability drive over `cook_herm.npz`.
- `gpu/measured_constraint.py` → `flip_matched` / `degree_matched` null draws; proximity from Cook
  neuron positions for the `distance_matched` null.

  `baseline target_marginal.make_targets` = TRAIN per-target participation rate (train rows only,
  via `obs.train_view`); `model.make_targets` = signed-reachability drive from the frozen graph+sign
  table (observation-free); both `held_metric` = per-source first-hop AP over the honest denominator;
  the 3 nulls perturb the mechanism only.

**Step 3 — build real observations, seal the real manifest, run ONCE:**
```python
# validation/l1_launch.py (sketch — bodies per step 2)
from exp_worm_l1 import build_l1_manifest, frozen_input_checksums
from harness import FixedObservations, ValidationHarness
obs = FixedObservations(real_candidate_tables, name="DANDI001075-stim-participation")  # [MEASURED]
m   = build_l1_manifest(obs.checksum, train_ids, held_ids, synthetic=False,
                        frozen_checks=frozen_input_checksums(), experiment_id="EXP-WORM-L1")
rec = ValidationHarness(m, obs).run(arms, nulls)   # held scored EXACTLY ONCE; GO -> review hook
```
```bash
external/venv-eworm/bin/python validation/l1_launch.py   # CPU; writes a ValidationRecord (no data commit)
```

**Step 4 — on the result:** a **GO** sets `requires_independent_review=True`, is annotated
`GO (PENDING INDEPENDENT ADVERSARIAL REVIEW)`, fires the review-request marker under the gitignored
`validation/outputs/`, and **does not self-promote** → route to independent adversarial review. A
**NULL is a valid, publishable outcome** (the null-leaning prior) — record it, do not re-tune.

---

## 3. THE pre-committed DECISION RULE (frozen; sealed in the manifest)

> **Metric:** per-SOURCE **Average Precision (AP)**, averaged over held sources — *not* ROC-AUC,
> *not* pooled across (A,target) pairs. AP chance = **measured participation prevalence**, never 0.5.
> **Stratum (PRIMARY):** **FIRST-HOP (d=1)**; aggregate and DEEP (d≥2) are reported but do **not** by
> themselves license a participation claim.
> **Model (rung ii):** connectome reachability **+ receptor-grounded postsynaptic sign** (threshold-free
> rank; **0 fitted DOF**).
> **Baseline:** **TARGET-MARGINAL** participation predictor (TRAIN per-target response rate) — the L1
> analogue of the `stimulus_only_predictor` that beat the model at L2. (**0 fitted DOF** → equal
> capacity, enforced at seal.)
> **GO ⇔** AP(model) − AP(target-marginal) > 0 **AND** held-source paired bootstrap CI excludes 0
> **AND** model beats the **MATCHED** `sign_shuffle` null (p ≤ 0.05), **in the first-hop stratum**;
> corroborated by the subject cluster-bootstrap.
> **Necessity (qualifies a GO, does not define it):** real ≫ all three matched nulls
> (`sign_shuffle`, `wiring_shuffle`, `proximity`), each CI-separated; honest ceiling on the gap ≈ 0.01
> (the SNSR magnitude).
> **Null-leaning prior (pre-registered):** the probable, fully valid outcome is the SNSR
> first-hop-small / deep-null pattern re-expressed as AP.

**Honesty ceiling (binding):** a bounded positive licenses only *"the worm connectome + receptor-sign
predicts, in the first hop, which downstream neurons participate slightly better than the
target-marginal baseline."* It is **L1**, not L2 (amplitude), not L3 (emulation), not recovered
weights / memory / identity. The biological **silencing** arm (b) stays **new-data-gated** — the run
reports the forward-participation portion only and never states "biology confirms B necessary."

---

## 4. What blocks an instant launch?

1. **The gate itself** — the frozen `.22` receptor-sign eval must complete first (binding; not
   touched here).
2. **Step-2 real-loader wiring** — the two real plan-builder bodies (named committed loaders above).
   Small and specified; deliberately not executed here because the RUN is gated and cannot be
   verified without a real run. Everything upstream (manifest, guards, nulls, decision rule, AP,
   plumbing) is DONE and proven.

No other blockers. No GPU, no new data, no new download. CPU + numpy only.

---

## 5. Dry-run record (SYNTHETIC — NOT A RESULT, NOT BIOLOGY)

`exp_worm_l1.py --dry-run` on a tiny planted participation slice (24 sources, 6 held, 24 candidates):
leakage guard **PASSED** (train objective bit-identical under held-row corruption); both arms scored
held n=6 **exactly once**; per-source first-hop **AP computed**; all **3 matched nulls** ran 60 draws
with finite rank-based p; paired bootstrap **CI computed**; decision rendered (NO-GO on this synthetic
draw — a valid plumbing outcome). The GO→review-hook routing is independently green in the committed
suite (`test_planted_signal_fires_go_and_review_hook`). **This exercises the pipeline, not biology;
it is explicitly not the EXP-WORM-L1 result.**

---

## 6. Hard-constraint compliance

CPU-only; **the real L1 evaluation was NOT run** (gated on receptor-sign completion); the frozen
receptor-sign run and the `.22/.21` GPUs were **not touched**; **no data commits** (code + md only);
every dry-run artifact is flagged `synthetic=True` / plumbing-only. Readiness only.

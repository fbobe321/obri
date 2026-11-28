# OBRI-RC-FLY-PLASTICITY v0.1 — benchmark family

**Experiment:** EXP-BM-FLY-PLASTICITY · **PRD:** v2.1 (P0) §11 · **Milestone:** M6 ·
**Date:** 2026-11-13 · **Status:** packaged (local evaluator only; no hosted leaderboard)

> Packages the **VALIDATED** v2.1 plasticity experiments (EXP-PL01/PL02/PL03/PL05) as
> reproducible, three-level-scored OBRI-RC tasks with real **nulls + baselines + a
> unidirectional discriminator**, a machine-readable scorecard, a version manifest and a
> leakage note. It packages **ONLY landed+verified** results; the rest are honest **PENDING**
> stubs (PL-B04 public-data-blocked, PL-B05 awaiting EXP-PL04) — **not faked**.

All landed experiment code is reused **READ-ONLY**: `experiments/EXP-PL01/baseline.py`,
`experiments/EXP-PL02/run_pl02.py`, `experiments/EXP-PL03/{synapse_ppr.py,run_pl03.py}`,
`experiments/EXP-PL05/run_pl05.py`, `projectv/circuits/plastic_synapse.py`. None is edited.
Family module: `obri_rc/tasks_fly_plasticity.py`. Runner: this directory's
`run_fly_plasticity_benchmark.py` → `fly_plasticity_scorecard.json` + `manifest.json`.

## Honest scope (per task, carried into every scorecard)
Real connectome **STRUCTURE** (FlyWire/Shiu 630) + **modeled** plasticity **DYNAMICS** ⇒
`synthetic_validation`, **EXCEPT PL-B03** which is a **held-out BIOLOGICAL prediction at
SUMMARY-LEVEL fidelity** (Yamada 2024, N=5–7; raw traces not public, audit 12b151c /
`FLY_PLASTICITY_DATA.md`) ⇒ `held_out_biological_prediction` (SUMMARY-LEVEL). The three levels
(E1 output / E2 functional / E3 mechanistic) are **never collapsed** into one number. Fly
parameterizations are kept **separate** from the human family.

## Packaged tasks (ACHIEVABLE NOW)

| id | from | null | baseline(s) | E1 | E2 | E3 | E3-biological | evidence |
|---|---|---|---|---|---|---|---|---|
| **PL-B01** | PL01 | no-circuit | PL01 fixed-weight compartment | KC sparseness in 5–10% band + MBON fires | not_evaluable (fixed weights) | not_evaluable (public LIF consts) | not_evaluable | synthetic_validation |
| **PL-B02** | PL02 | fixed rule | magnitude-dep. (candidate) · **unidirectional 3-factor (discriminator)** | paired sign-counts vs reference model | depress-fraction grows with drive | **bidirectionality** (both signs, monotone split) | not_evaluable | synthetic_validation |
| **PL-B03** | PL03 | — | bidirectional release-aware · **unidirectional (discriminator)** | reproduce cAMP/LTD arm | **held-out cGMP/LTP PPR DIRECTION** | — | **qualified_credit** (Yamada mechanism, N=5–7) | held_out_biological_prediction (SUMMARY) |
| **PL-B06** | PL05 | — | honest-necessity · **padded-complexity (discriminator)** | intact O1/O2 anchors (live) | claimed-necessary ablations really break (live O1/O2) | necessity profile + preserved negatives | not_evaluable | synthetic_validation |

**Metrics & direction.** PL-B01: KC population sparseness (fraction; defensible ceiling = the
biological 5–10% band, a **consistency** target since APL gain was calibrated into it — not an
independent prediction). PL-B02: paired strengthen/weaken synapse counts (reproduce the
reference MODEL on the same circuit), weak/strong presynaptic-Ca bin mean Δg (monotone
strong-depress/weak-potentiate). PL-B03: EPSC % (fit arm) and the held-out **PPR % direction**
(observed −25% must fall inside the LTD-calibrated admissible band). PL-B06: per-mechanism
necessity match vs the committed PL05 ground truth, with over-claims flagged.

## The unidirectional-rule DISCRIMINATOR (the anti-gaming core)
A **unidirectional** (FLY16 / depression-only `three_factor`) rule is the built-in discriminator
for PL-B02 and PL-B03 and **FAILS both, as required** (verified live by the runner + tests):

- **PL-B02:** it depresses *all* reachable synapses (real circuit: 0 ↑ / 713 ↓) and can **never
  potentiate** → **not bidirectional** → fails E3. The candidate magnitude-dependent rule gives
  **619 ↑ / 94 ↓** (matches committed PL02) with weak-bin potentiation and strong-bin depression.
- **PL-B03:** it **reproduces the LTD arm** (g = 0.45 / 0.39 ≈ Yamada −55% / −61% EPSC) but
  **cannot represent the cGMP/LTP potentiation** (g stays ≈ 1.0) → wrong sign and wrong PPR
  direction → **fails the held-out E2**. The bidirectional release-aware candidate represents
  g > 1 and its LTD-only-calibrated coupling (x = 0.582) **forces a PPR DECREASE**; the observed
  −25% lies inside the predicted band [−87%, −12%] → passes E2 and earns **qualified** E3-bio.
- **PL-B06:** a **padded-complexity** candidate that over-claims anatomy as necessary is caught —
  ablating anatomy preserves the outcome (658 ↑ / 55 ↓, both signs), so `anatomy_shuffle` is a
  **preserved negative** and the over-claim is flagged. The benchmark cannot be gamed by adding
  unnecessary complexity.

## PENDING (declared, not faked)
- **PL-B04** bouton-level Ca & release (Davidson 2023) — **PUBLIC-DATA-BLOCKED**: per-bouton
  Ca/ACh data is plot-only/on-request (audit 12b151c); a genuine held-out test is not achievable
  from the public record (digitizing figures risks the §13 trap of crediting signs/trends used to
  pick the rule). *Unblock:* data request to T. Hige (UNC), or an explicitly-caveated digitized
  task.
- **PL-B05** learning + retention — **EXPERIMENT NOT LANDED**: wraps EXP-PL04 (in-circuit
  acquisition / extinction / reversal), which has not been run+verified. Packaging it now would
  fabricate an unvalidated result. *Unblock:* land EXP-PL04, then wrap its committed results.

Both emit a `pending` scorecard with `E1/E2/E3 = not_evaluable` — **no fabricated numbers**.

## Leakage note + version manifest
- **No reference-parameter leakage.** PL-B01/B02/B06 expose no hidden synthetic instance
  parameters — the model class and its documented defaults are public by design, so a candidate
  must **RUN a model**, not echo committed numbers (the nulls/discriminators prove the task
  separates genuine runs from echoes).
- **PL-B03 held-out integrity.** The held-out cGMP/LTP **PPR (−25%)** is **PRIVATE** and never
  enters the fit; only the cAMP/LTD arm is public (`leakage_check` verifies the value is absent
  from public data). The LTP EPSC **sign** (+78%) is an *encoded biological input* (Yamada's own
  finding), flagged as such; the genuine non-circular prediction is the **PPR direction**.
- **Versioning** (`FAMILY_VERSION`, independent per spec §6): family `0.1`, evaluator
  `eval-0.1.0`, scoring `score-0.1.0`; dataset = FlyWire/Shiu 630 structure + modeled dynamics +
  Yamada summary scalars; per-task versions (PL-B04/B05 = `task-0.1.0-pending`).
- **Evaluator** = local runner only; **no hosted leaderboard** (OBRI_RC_SPEC §5).

## Reproduce
```bash
.venv/bin/python experiments/EXP-BM-FLY-PLASTICITY/run_fly_plasticity_benchmark.py
.venv/bin/python -m pytest tests/test_obri_rc_fly_plasticity.py -q
```
Light compute (~7 s CPU, `torch.set_num_threads(1)`): wraps committed results + small reruns
(PL-B01 runs the real γ1pedc compartment for a few odors; PL-B02 the real paired protocol;
PL-B03/B06 single-synapse scalars).

## PRD v2.1 §16 status (this cycle)
1. **Experiments packaged** — PL01 baseline, PL02 bidirectional split, PL03 Yamada cross-arm,
   PL05 ablation. 2. **Raw vs summary** — PL-B01/B02/B06 synthetic-dynamics (no biological data);
   PL-B03 Yamada **summary scalars** (N=5–7), never raw. 3. **Neurons/synapses** — real
   FlyWire/Shiu 630 γ1pedc + MB sub-circuit; single KC→MBON-γ1pedc for PL-B03. 4. **Rule** —
   receptor-aware magnitude-dependent 3-factor (candidate) vs unidirectional FLY16 (discriminator).
   5. **↑/↓/unchanged** — PL-B02 scores the sign split. 6. **Predicts unseen** — PL-B03 held-out
   LTP PPR direction (summary-level). 7. **Retention** — PL-B05 (pending). 8. **Necessary vs
   uncertain** — PL-B06 necessity profile + preserved negatives. 9. **Vs simpler** — the
   unidirectional/fixed/null baselines ship and must fail. 10. **Falsifier next** — a raw-trace
   Yamada/Davidson held-out test (unblock PL-B04) or landing PL-B05.

# OBRI WP-F Search Benchmark v2 — Independent Adversarial Review

**Date:** 2026-11-26 · **Reviewer role:** independent adversarial (CPU-only, read-only on engine/benchmark).
**Scope reviewed:** commits `fb76fb6 → 338ab3f` (the v1 NO-GO → v2 GO fix) over
`experiments/search/bayes_opt.py`, `experiments/search/benchmark/{synthetic,baselines,run_benchmark}.py`,
and the v1/v2 sections of `docs/OBRI_SEARCH_BENCHMARK_2026-11-25.md`.
**Question:** was the GO-TO-SCALE *earned* (genuine method improvement) or *gamed* (benchmark made easier /
baselines weakened / gates loosened)?

## VERDICT: **CLEAR-TO-SCALE** — the GO is legitimate. WP-G may launch.

Every claimed property held under independent inspection and an independent deterministic re-run (12/12 PASS,
byte-identical across two runs). The `synthetic.py` change is a genuine *well-posedness* fix, not a
difficulty reduction; the engine improvement is *general* (no planted-truth knowledge, budget-matched);
the F2/F4/F5 honesty machinery is *byte-identical* and genuinely intact; no gate was loosened and no baseline
was nerfed. The GO authorizes building WP-G distributed-search machinery **on this engine only** — it carries
**no** biological claim (F3 / real-data endpoints remain separately gated; claim ladder stays rung ≤ 2).

---

## Per-check findings

### 1. `synthetic.py` sign-signature change — **LEGITIMATE well-posedness fix (not gaming)**

**What v1 was.** The forward model collapsed `sign_policy × weight_transform × cengen_threshold` into ONE
scalar product `chem = sp·wt·thr` (v1 `SP_FACTOR`/`WT_FACTOR`). Three distinct biological categoricals entered
the objective *only* through that product, so any two combinations with the same product fit identically —
a pure, **non-biological** mathematical degeneracy. Maximizing the objective therefore could not recover the
planted categoricals (`sign_ok=False` everywhere), and the continuous params absorbed the mismatch.

**What v2 does.** Each categorical now leaves a distinct signature: `sign_policy → (ae,ai)` exc/inh balance,
`weight_transform → (wl,wq)` linear-vs-quadratic weights, `cengen_threshold → thr` cross-term scale. This is
*more* biologically realistic (real mechanisms have distinct functional fingerprints), not less.

**Why it is a fix and not a difficulty reduction — four independent pieces of evidence:**
- **The honesty-critical degeneracies are preserved exactly, by design.** The fix is surgical. CeNGEN is kept
  **symmetric** (`SP_EXC[CeNGEN]=SP_INH[CeNGEN]=1.0`). The F2 ridge instance uses CeNGEN + `tie_exc_inh=True`
  + `reversal_weight=0.0`, so the chemical block reduces to `net = 1.0·gse − 1.0·gsi = gse − gsi` and the
  driving-force block vanishes — gse/gsi enter *only* through their difference. Runtime-verified: ridge
  **NON-IDENTIFIABLE**, `gsyn_exc=0.223 / gsyn_inh=0.215` wide, `(gse−gsi)=0.104` pinned, naive trial-density
  width `0.041` correctly rejected as falsely narrow; unobservable-adaptation still **NON-IDENTIFIABLE**. A
  gamer would have resolved the ridge (asymmetric CeNGEN) to make everything "identifiable"; they explicitly
  did the opposite.
- **The planted truths were not moved.** T1/T2/T3 continuous param dicts are **byte-identical** v1→v2
  (verified by diffing `default_truths`). Only T4 was *added*.
- **The problem did not get easier "for everyone."** Random-search nRMSE under the new model got **worse** on
  two of three original truths (T2 0.192→0.218, T3 0.276→0.403; T1 unchanged at 0.128). If the fix had merely
  flattened the landscape, random would have improved too. It did not — the engine's relative gain is
  method-driven, not a landscape gift. In particular the T1 regression that drove the NO-GO (engine 0.140 >
  random 0.128) is fixed to 0.087 < 0.128 against an **unchanged** random baseline.
- **Still non-trivial / still well-posed.** Random lands at 0.128–0.403 (not near zero); the oracle scoped
  grid still *beats* the engine on every truth (0.021–0.058); oracle fit at the true categoricals recovers
  nRMSE ≈ 0.000. The truths remain hard for a non-oracle search and well-posed for a known-answer benchmark.

**Conclusion:** a genuinely degenerate (non-identifiable-by-construction) artifact was fixed while the two
biologically meaningful degeneracies the honesty gate exists to catch were preserved exactly. Legitimate.

### 2. `local_polish` (scipy-Powell) — **GENERAL and budget-matched (fair)**

- **No planted-truth knowledge.** `local_polish` reads dims/ranges from the contract
  (`space.searchable_l2_params`, `control_axes`), normalizes to [0,1] using schema bounds `p.low/p.high`
  (NOT truth values), and descends the *supplied* objective. The active-set screen keeps only dims the
  objective locally responds to — reads only the objective. It is a textbook BO + local-polish hybrid.
- **Budget is carved, not added.** `n_polish = round(0.5·budget)`, `tpe_budget = budget − n_polish`; Powell's
  `maxfev` is bounded by remaining budget and a hard `_BudgetExhausted` stops it exactly on budget. Total
  engine evaluations = 12 initial + 48 TPE + 60 polish = **120**, matched to random (120), conventional (120),
  grid (125). No baseline is denied a comparable budget. A better optimizer using the same budget smarter —
  fair.

### 3. T4 high-dim truth + runnable-grid baseline — **FAIR, not engine-favoring**

- T4 = all optional families ON ⇒ 13 active continuous dims; an honest exhaustive grid is 5¹³ ≈ 1.2e9 cells —
  genuinely infeasible (gate checks `full_cells > 5·budget`).
- The budget-matched **runnable** grid (`base_at_truth=False`) searches 3 key dims × 5 levels = 125 cells
  (budget-matched), non-key continuous at the honest prior, and categoricals **generously pinned at truth** —
  i.e. the grid is *helped*, not crippled. The engine (0.178) still beats it (0.406) and random (0.333).
- The oracle scoped grid (0.021) and true-structure conventional optimizer (0.103) *do* beat the engine on
  T4, but each is handed structure/dims no real search has; both are labeled references and **not gated**.
  Honest framing, not a dodge.

### 4. No gate loosened / no baseline weakened — **CONFIRMED**

- F2/F4/F5 gate *definitions* are **byte-identical** v1→v2 (incl. `F2_ridge_leg_wide_combo_pinned`:
  `gsyn_exc>0.15 and (gsyn_exc−gsyn_inh)<0.12`).
- v1's only F1 gates were `F1_beats_random_on_all_truths` and `F1_ablation_degrades_when_required`. **"Beats
  grid" was never a formal gate** — and the v1 grid was *already* an oracle (`base = dict(inst.truth.params)`).
  So v2 relabeling the scoped grid as an oracle "home turf" removes nothing that was ever gated; it is more
  honest, not looser.
- Three high-dim gates were **ADDED** (`F1_highdim_grid_infeasible`, `..._beats_random`,
  `..._beats_budget_matched_grid`). The new runnable-grid baseline is an *additional*, generously-categorical
  competitor — a baseline added, not nerfed.

### 5. F2/F4/F5 genuinely intact — **CONFIRMED at runtime**

Ridge NON-IDENTIFIABLE with uncertainty preserved and the naive-density pitfall caught; unobservable
adaptation NON-IDENTIFIABLE; discriminating perturbation found; F4 exactly 1 test eval with train ⊥ held-out;
F5 claim ladder capped at rung ≤ 2 (synthetic recovery). Gate code unchanged; the `synthetic.py` edit did not
weaken any of it.

### 6. Independent re-run — **PASS (deterministic)**

`cd experiments/search && python3 -m benchmark.run_benchmark` → **12/12 PASS, 0 FAIL**, VERDICT
GO-TO-SCALE. Two consecutive runs produced **byte-identical** output. Headline numbers reproduce the doc
exactly (engine 0.087 / 0.127 / 0.104 / 0.178; random 0.128 / 0.218 / 0.403 / 0.333).

---

## Fair-but-noted caveats (non-blocking)

- The engine still **loses to the oracle scoped grid on all four truths** and to the true-structure
  conventional optimizer on T4. These are correctly de-gated as oracles, but the honest read is that the GO
  rests on a **modest** justification: the engine beats *random* on all four and the *only runnable* high-dim
  alternative, while discovering structure blind (`exact_struct=True`). That is a legitimate role for adaptive
  search, not a dominant one.
- `sign_ok` remains non-identifiable on T2/T4 — correctly reported (several sign policies fit those truths
  essentially perfectly) and **not gated**. Consistent with the F2 posture; not an overclaim.
- Scope discipline holds: synthetic-only, claim ladder rung ≤ 2. WP-G real/GPU work remains separately gated
  on real-data endpoints + controls (F3), which this benchmark does not touch.

---

## Deliverable summary (handback answers)

- **Verdict:** **CLEAR-TO-SCALE** (WP-G may launch).
- **`synthetic.py` change:** a **legitimate well-posedness fix** — it resolved a non-biological
  scalar-product confound while preserving the F2 conductance ridge and unobservable-adaptation degeneracies
  *exactly* (CeNGEN kept symmetric; T1–T3 truths byte-identical; random got *harder* on T2/T3, so not "made
  easier"). Not gaming.
- **Engine improvement:** **general**, not truth-specific — polish reads contract bounds + supplied objective,
  zero planted-truth knowledge, budget-carved so the engine stays ≤120 evals (matched to random 120 / grid
  125).
- **F2 honesty gates:** **genuinely intact** — gate code byte-identical; ridge/unobservable still
  NON-IDENTIFIABLE at runtime; naive-density pitfall still caught.
- **Independent re-run:** **12/12 PASS, deterministic (byte-identical over two runs).**
- **Go/no-go on WP-G:** **GO** — the GO is earned; launching WP-G on this engine is justified (synthetic-only;
  no biological claim is authorized).

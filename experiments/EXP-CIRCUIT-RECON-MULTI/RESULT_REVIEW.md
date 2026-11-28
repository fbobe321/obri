# EXP-CIRCUIT-RECON-MULTI (B3) — INDEPENDENT RESULT REVIEW

**Reviewer role:** independent RESULT-review gate (WP-F, overnight campaign). LLM/analysis-only:
no sims re-run, no NEURON/CPU jobs launched; audited from committed artifacts and recomputed
cheap numbers from `results.json`.
**Date:** 2026-11-28
**Target claim:** `CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE`
(`experiments/data_acquisition/claims_to_register.json`), staged, result-review gate OPEN.

## VERDICT: **GO-WITH-QUALIFICATION** — ingestible as a *scoped, instrument-limited* NEGATIVE after one
factual correction (the "beats condition-mean on 3/4 targets" overcount → **2/4 CI-separated**).

**Conclusiveness for ORKB:** the negative is **CONCLUSIVE-WITHIN-READOUT** (internal validity is sound;
the real wiring genuinely fails to separate from the null on every target) **but the discriminating
instrument is UNDERPOWERED by construction** (3-node / 6-directed-edge shuffle space). So the negative is
*conclusive that the specific textbook wiring adds no identifiable payoff over generic coupling in this
3-node extracellular readout*, and simultaneously *instrument-limited as evidence for general
connectome-insufficiency* (a richer readout could change discriminability; that extension is data-walled —
`RICHER_READOUT_FEASIBILITY.md`). ORKB must record **both halves**, not just "connectome insufficient."

---

## 1. Pre-registration integrity — PASS

Commit order (verified `git log`):
- `50f2ea0` 2026-11-27 19:16 — DESIGN (v1)
- `b3cf9e2` 2026-11-27 19:23 — **DESIGN REV2** (pre-reg fix)
- `f175faf` 2026-11-27 19:35 — **run + results.json + BENCHMARK_RESULT**

The decisive structure was frozen in REV2 **before** the results commit: leave-one-**PREP**-out = PRIMARY
split; the conjunction bar (**beat condition-mean AND shuffled-connectome null**, CI-separated, beyond band);
inconclusive band **±0.02**; `phaseOff_PY` **pre-labeled UNDERPOWERED**; `phaseOn_PY` named strongest primary;
reliability floor labeled a set1-derived proxy. **No goalposts moved** — REV2 in fact *tightened* the test
(moved the primary off leave-one-condition-out precisely because condition-mean collapses onto grand-mean
there, and pre-committed the underpowered target). `frozen_manifest.json` fixes wiring edges/signs, predictor
rule, prep/condition IDs, seed. Integrity is clean.

## 2. Number re-derivation from `results.json` — PASS (reproduces to the digit)

| quantity | results.json | BENCHMARK_RESULT.md | match |
|---|---|---|---|
| `phaseOn_PY` connectome RMSE (prep-out) | 0.09484 | 0.0948 | ✓ |
| cond-mean / grand / ceiling | 0.1491 / 0.1637 / 0.0946 | 0.1491 / 0.1637 / 0.0946 | ✓ |
| Δ vs cond-mean + CI | −0.0542 [−0.0710,−0.0350] | −0.0542 [−0.0710,−0.0350] | ✓ |
| shuffle frac tie/beat (`phaseOn_PY`) | 0.47 | 47% | ✓ |
| column-null best alt / connectome rank | 0.0937 / 2-of-3 | 0.0937 / 2/3 | ✓ |
| `phaseOff_LP` column rank | 3/3 (worst) | 3/3 | ✓ |

Connectome (0.09484) is marginally **above** the linear ceiling (0.09458) — "essentially reaches the ceiling"
is a fair characterization (it captures ~all linearly-recoverable deviation). Pearson r's match.

## 3. Is the negative honest / correctly scoped? — YES, with one correction

- **Not overstated toward "connectome useless."** The report and claim both state the connectome **beats
  condition-mean** and reaches the ceiling, and scope the negative precisely to "does NOT extend to
  prep/condition DEVIATION **beyond generic triphasic coupling**." Correct framing (collective-consistency
  completion, not ab-initio generation; population-canonical not individual; crustacean STG only). This is a
  genuine, honest scoped negative, matching the pre-committed §5 expectation.
- **Underpowered-vs-truly-negative — correctly distinguished and load-bearing.** The shuffle-null's failure
  is partly intrinsic to the 3-node readout: the signal lives in the adjacent neuron's phase (`phaseOff_LP`),
  and most 4-of-6-edge shuffles that touch the LP–PY pair inherit that same informative column, so ~47% tie.
  That is exactly why the real wiring sits mid-distribution. The report's `[context] 3-node limit` paragraph,
  the REV2 non-blocking concern, and the committed `RICHER_READOUT_FEASIBILITY.md` (data-walled: the entire
  Schneider 2024 deposit is 3 extracellular cells, no IC/VD/AB, no intracellular — enlarging the shuffle space
  is impossible on reachable data) together make the distinction honest. **Two independent nulls agree**
  (topology/sign shuffle AND column-granularity subset), so the negative is robust *within this readout*.

- **REQUIRED CORRECTION (factual overcount).** BENCHMARK_RESULT §4 and the claim statement both say the
  connectome "beats the condition-mean baseline on **3 of 4** targets, CI-separated." Recomputed from
  `results.json`, condition-mean Δ is **CI-separated on only 2/4** (`phaseOn_PY` [−0.071,−0.035],
  `phaseOn_LP` [−0.0476,−0.009]); `phaseOff_LP` [−0.0399,**+0.011**] and `phaseOff_PY` [−0.0191,**+0.0009**]
  both **cross zero** — and the §2 table itself marks those two ✗. (All 4 beat by point estimate; all 4 are
  CI-separated vs **grand-mean**; the "3/4" looks like a grand/condition conflation.) This is in the
  *favorable* sub-claim, so it slightly **over-credits** the connectome and does **not** threaten the
  negative — but it must read **"2/4 CI-separated vs condition-mean (4/4 by point estimate)"** before ingestion.

## 4. Leakage / baseline fairness — PASS, with one secondary caveat

- **Condition-mean baseline fair.** Train-condition means with grand-mean fallback; on prep-out all 6
  conditions are in training so condition-mean is well-defined (the REV2 reason prep-out is primary). Nulls,
  ceiling, and connectome all scored on identical folds/targets — the connectome-vs-null comparison is
  internally consistent and unaffected by any absolute-level leakage.
- **Connectome-implied predictor set correctly specified** per the frozen predictor-derivation rule
  (incoming j→i ⇒ `phaseOff_j`; outgoing i→k ⇒ `phaseOff_k`; drop `phaseOn_PD≡0` and own features);
  `phaseOn_PY` ⇒ {`phaseOff_PD`,`phaseOff_LP`} matches the manifest.
- **SECONDARY caveat — prep-disjointness.** Leave-one-out groups by `pathName`, but the frozen `prep_ids`
  contain within-base-preparation replicate recordings split across folds (e.g. `137_132 I` / `137_132 II`,
  and ~9 other `I`/`II` pairs among the 25 pathNames ≈ 15–16 base preps). So folds are **recording-disjoint,
  not fully base-preparation-disjoint** — mild optimistic leakage. Crucially this leakage **helps every model
  equally** (connectome *and* shuffles), so it can only inflate the beats-condition-mean margin (the part that
  PASSED) and cannot manufacture the shuffle-null failure — it makes the NEGATIVE **more** conservative, not
  less. Worth a one-line caveat; not blocking.

## 5. Scope honesty — PASS

All required boundaries stated in DESIGN §6, BENCHMARK §4-5, and the claim `scope_caveats`: 3-node
extracellular (PD/LP/PY) phase/timing only; population-canonical (not per-prep) wiring → individual-wiring
identification stays at 0%; collective-consistency completion not ab-initio generation; crustacean STG only;
reliability floor = set1 proxy (set2/3 have zero within-(prep,condition) repeats); `phaseOff_PY` underpowered;
richer-readout data-walled. Prior-art gate correctly left OPEN (no network here); moot given the negative.

---

## 6. ORKB recording instruction (what the claim should carry)

- `review_status`: **`independently_reviewed_GO_WITH_QUALIFICATION`**
- `maturity`: **`reviewed_negative`**  · `polarity`: `negative`
- `classification`: "MODEL-PREDICTED / held-out biological prediction / **NEGATIVE — CONCLUSIVE-WITHIN-READOUT,
  discriminability INSTRUMENT-LIMITED (3-node)** / pre-registered (REV2), independently result-reviewed GO-WITH-QUALIFICATION."
- **Statement edit (mandatory before ingest):** change "beats condition-mean on 3/4 held-out targets" →
  **"beats condition-mean CI-separated on 2/4 held-out targets (`phaseOn_PY`, `phaseOn_LP`; all 4 beat by
  point estimate and all 4 are CI-separated vs grand-mean, but `phaseOff_LP`/`phaseOff_PY` condition-mean CIs
  cross 0)."**
- **Add to `scope_caveats`:** "leave-one-prep-out groups by pathName; within-base-preparation I/II replicate
  recordings are split across folds (recording-disjoint, not fully base-prep-disjoint) — optimistic for the
  beats-condition-mean margin only, conservative for the decisive negative." Keep the existing REV2 3-node /
  richer-readout-data-walled caveat.
- **Do NOT let the claim be read as "connectome insufficient for collective dynamics" in general.** The
  evidenced claim is narrower: *within a 3-node extracellular phase readout, the specific textbook wiring adds
  no identifiable payoff over generic coupling*; whether that generalizes is instrument-limited and data-walled.

## 7. Single most important reason for the verdict

Internal validity is clean and every primary number reproduces exactly, and the negative is honestly scoped —
**but** the favorable sub-claim overcounts condition-mean beats as 3/4 when it is 2/4 CI-separated, and the
decisive shuffle-null is underpowered by construction (3 nodes). Neither flips the negative (both cut in the
conservative direction), so it is ingestible **once the 3/4→2/4 correction is made and the negative is logged
as conclusive-within-readout / instrument-limited**, not as general connectome-insufficiency.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

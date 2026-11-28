# EXP-SYNSNN01 — Independent Review

**Reviewer:** OBRI Independent Reviewer (did NOT run or implement the experiment).
**Date:** 2026-11-19 · **Target commit:** 61e6ce4 · **Working dir:** .
**Target files:** `experiments/EXP-SYNSNN01/{exp_synsnn01.py,result_synsnn01.json}`,
`tests/test_synsnn01.py`, `docs/research/SYNSNN01_RESULTS.md`
**Data (local, gitignored, verified absent from git):** `.research_data/synphys/synphys_r2.1_small.sqlite`

## TOP-LINE VERDICT: RESULTS STAND — RE-FRAME THE HEADLINE (1 MAJOR, 0 BLOCKER)

The experiment is numerically reproducible, the held-out split is genuinely leakage-free, the
checkpoint and identifiability demonstrations are sound, and the honesty boundary is stated and not
violated. **The mixed result stands.** The single material correction is a **framing** one, and it is
exactly the nuance the director flagged:

> The headline leads with **M_obs** (measured PPR+induction → measured recovery, R²=0.193,
> +0.068 over the cell-type proxy, CI-separated). But M_obs is **not a mechanism→function
> reconstruction** — it predicts one measured STP summary of a connection from two other measured STP
> summaries of the **same** connection, and I show that gain is **almost entirely within-connection
> autocorrelation** (measured induction↔recovery, r=0.471; PPR contributes ~nothing, r=−0.007 to
> recovery). The **actual mechanistic reconstruction (M_release**, ML release params → function)
> beats the cell-type proxy only **modestly and rank-only**: ΔR²=+0.028 **NOT CI-separated**
> (CI [−0.014, 0.070]); only Spearman +0.055 is CI-separated. **The headline should foreground
> M_release's modest/rank-only gain, not M_obs.**

A clean "results stand, but the measured-physiology-beats-proxy claim is carried by within-connection
autocorrelation and the true mechanistic gain is modest/rank-only → re-frame" — which the task
anticipated — is the outcome.

## What I verified myself
- **`pytest tests/test_synsnn01.py -q` → 14 passed** (re-run; matches the "14 passed" claim).
- **STEP1 reproduced bit-for-bit** from the local DB (independent re-run of `run_step1`):
  B1 proxy R²=0.1249, M_obs R²=0.1933, M_release R²=0.1533, M_mlpred (upper ref) R²=0.3122;
  M_obs−B1 = +0.0685 CI[0.0218,0.1150] **CI-separated**; M_release−B1 = +0.0282 CI[−0.014,0.0699]
  **NOT CI-separated** (Spearman +0.0549 CI[0.005,0.102] separated). Secondary target induction:
  M_release R²=0.281 > B1 0.229 (separated); M_obs 0.186 < B1 (ΔR²=−0.044, not separated). All
  match `result_synsnn01.json` and `SYNSNN01_RESULTS.md` exactly.
- **Leakage-free split CONFIRMED:** experiment-grouped 5-fold with **no experiment in train & test**
  (re-checked `set(groups[tr]).isdisjoint(groups[te])` on all folds); B1 pair-means and all ridge
  feature means/scalers/winsor bounds are fit **train-only** (`build_features`/`select_alpha` take
  `train_idx`); target is never a predictor. No predictor/fit leak found.
- **KEY concern quantified (own analysis):** raw correlations among the three measured STP scalars
  (n=1728 connections): **induction↔recovery r=0.471**, **PPR↔recovery r=−0.007**, PPR↔induction
  r=−0.033. In-sample PPR+induction→recovery R²=0.222. → M_obs's predictive power is carried
  essentially entirely by the induction↔recovery correlation; PPR is inert for this target.
- **STEP2 reproduced:** restored nRMSE 0.000 / reset 1.486 / static 9.275 / resting-baseline 2.226;
  gap +1.486; persistent bit-exact 200/200; fresh-process example pair 26597 reload matches
  in-process and ground truth bit-exact (genuine subprocess via `--reload`, SHA-256 over canonical
  param bytes).
- **STEP3 reproduced:** sites_pr_ratio = n/Pr corr 1.000, span 1→3200 (3.505 orders); q=n·Pr corr
  1.000; strength=q·mini corr 1.000; structural identifiability R²: q_per_spike 0.319, Pr 0.109,
  n_sites 0.072, facil_tau 0.064, depr_tau 0.048, sites_pr_ratio 0.011, strength 0.011, mini_amp
  0.009. per_connection_CIs_available = False. All match.
- **STEP4 reproduced:** restored reproduces continuation spike train exactly (True), JSON round-trip
  OK; all three spike counts (full/restored/reset) = 63.
- **DB not committed:** `git ls-files '*.sqlite'` empty; `committed_to_git=False`.

## Findings by severity

### MAJOR-1 — Headline leads with M_obs (within-connection autocorrelation), understating that the MECHANISTIC reconstruction (M_release) beats the proxy only modestly/rank-only
**Where:** `SYNSNN01_RESULTS.md` headline table (M_obs bolded as the lead result) + STEP-1 verdict;
`result_synsnn01.json` `verdict.answer_summary` ("YES (bounded): measured per-connection physiology
predicts the HELD-OUT measured STP observation CI-separably better than the proxy (M_obs R²=0.193…)");
the `_verdict` gate sets `answer_more_faithful_functional_reconstruction = (obs_beats OR rel_beats)`,
so the headline "YES" is satisfied by **M_obs alone**.

**Why it matters.** The owner's question is whether *reproducing the measured physiological properties
in a model* gives a more faithful **functional reconstruction**. The model that reconstructs function
from physiology is **M_release** (ML release/STP params → held-out measured function). M_obs does not
reconstruct anything — it regresses one measured observable on two others of the **same connection**.
My correlation analysis shows M_obs's edge is **induction↔recovery self-consistency** (r=0.471), two
facets of the same short-term depression/recovery process of one connection; PPR adds nothing
(r=−0.007). That is legitimately "one measured STP metric predicts a correlated measured STP metric,"
i.e. **STP-profile self-consistency**, not "measured physiology reconstructs function." The honest
mechanistic answer is M_release: **+0.028 R², CI-overlapping zero (NOT separated); rank-only +0.055
Spearman separated** — and it is target-dependent (M_release *does* beat the proxy on induction, M_obs
does not). The current headline reads as a stronger claim than the mechanistic reconstruction supports.

**Correction the director must apply (no re-run needed; numbers already present):**
1. Lead the STEP-1 headline and the JSON `answer_summary` with **M_release** (mechanistic
   reconstruction): modest, **rank-only** improvement over the cell-type proxy (ΔR²=+0.028 not
   CI-separated; Spearman +0.055 separated), target-dependent (recovery rank-only; induction R²
   separated).
2. Re-label **M_obs explicitly as within-connection STP self-consistency** (measured induction
   predicting measured recovery, r≈0.47; PPR inert), and state that its +0.068 R² gain is **not a
   mechanism→function reconstruction** and should not anchor the "measured physiology beats proxy"
   claim. Keep it reported — it is a legitimate, honestly-bounded observation — but demote it from the
   headline.
3. Tighten `_verdict`: the "more faithful functional reconstruction" verdict should be driven by (or
   at minimum separately report) **M_release**, not satisfied by M_obs alone.

### MINOR-1 — STEP2 "restored nRMSE = 0.000 bit-exact" is trivially true by construction
Ground truth is produced by the **same deterministic** `tm_simulate` with no noise; restoring the
exact saved (u,x) state and continuing necessarily reproduces the simulator's own continuation. The
0.000 is a serialization/round-trip property, not a biological result. The **meaningful** content is
the restored-vs-reset gap (temporary state carries information the persistent params don't) and the
genuine fresh-process reload. The doc already labels this "MECHANISM/ENGINEERING checkpoint … NOT a
claim that the real synapse's future is captured" — honest. Recommend one clause making explicit that
0.000 is expected-by-construction so it is not read as an empirical fidelity result; lead STEP-2 with
the restored-vs-reset gap instead.

### MINOR-2 — STEP3 headline correlations (1.000) are definitional identities, not empirical findings
`sites_pr_ratio` **is** n/Pr and `quanta_per_spike` **is** n·Pr by the model's construction, so corr
1.000 is tautological and not evidence of anything measured. The substantive, non-trivial results are
the **3.5-order span** of sites_pr_ratio and the **structural-identifiability regression** (measured
STP pins q_per_spike R²=0.319 but leaves n/Pr split and quantal size near-free, R²≈0.01). The doc does
say "a MODEL identifiability limit, not a measured biological fact" — honest — but the corr=1.000 lines
could be mistaken for empirical confirmation; recommend flagging them as definitional.

### MINOR-3 — STEP4 note claims "a reset state does not [reproduce]" but the result does not substantiate it
`result.STEP4` reports restored==continuation (True) and all three spike counts = 63, but reports **no
reset-vs-reference field**; the code computes `restored_matches` but never records whether the reset
train differs. With equal counts, the asserted distinction is unverifiable from the committed result.
STEP4 is explicitly a non-validated demo, so this is minor; recommend adding a
`reset_reproduces_continuation_exactly` field (expected False) or dropping the claim from the note.

## Checkpoint, identifiability, and honesty-boundary assessments
- **Checkpoint (STEP2): SOUND, correctly scoped as engineering.** Persistent-param bit-exact
  round-trip (repr-float, exact in Python) and the **genuine** fresh-process subprocess reload are
  real; restored-vs-reset is a meaningful demonstration that dynamic (u,x) resources carry information
  absent from the persistent params. Restored=0.000 is trivially true by construction (MINOR-1) but
  not misrepresented. Persistent-vs-temporary ("durable identity vs temporary activity") distinction
  is cleanly and honestly made. **No biological-future claim is made.**
- **Identifiability (STEP3): CONFIRMED and HONEST.** n×Pr degeneracy real (3.5-order span); product
  identified / factors not; scope reduction stated straight — per-connection CI columns are literal
  `'null'` and `stp_all_stimuli` is empty `'[]'` in the small-tier DB, disclosed in STEP0 and STEP3.
  Headline corr=1.000 are definitional (MINOR-2).
- **Honesty boundary (Q6): STATED, NOT VIOLATED.** Measured aggregate paired-connection ≠
  single-synapse authentic weight; ML params are max-likelihood fits with uncertainty on a discrete
  grid; cortical slice, not in-vivo; no LTP/neuromod/NMDA/network/behavioral ground truth; SNN demo
  explicitly NON-VALIDATED; no memory/identity claim. All present in `honesty[]`, STEP3 `missing[]`,
  and tests. Negatives (B2≈0; induction target flip) preserved.

## Bottom line for the director
The experiment is reproducible, leakage-free, and honestly bounded; **the mixed result stands and
nothing needs re-running.** Apply **MAJOR-1**: re-frame the STEP-1 headline and JSON verdict to
foreground the **mechanistic** reconstruction (M_release: modest, rank-only gain over the cell-type
proxy, target-dependent), and explicitly label **M_obs as within-connection STP self-consistency**
(induction↔recovery autocorrelation, PPR inert) rather than the lead evidence that "measured physiology
beats the proxy." Optionally address the three MINORs (construction-trivial checkpoint 0.000;
definitional STEP3 correlations; unsubstantiated STEP4 reset claim).

*Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>*

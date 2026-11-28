# EXP-INDIV-FUNC-V3 held-out-DAY positive — Independent Adversarial Review

**Reviewer:** independent (did not design or run the experiment). **Date:** 2026-11-22.
**Target:** the frozen (commit 8830fde) run-once result in `V3_HELDOUT_RESULT.json`, surfaced in
`V3_HELDOUT_STATUS.md` as a consequential POSITIVE after being mis-declared "execution-blocked."
**Read-only review; no committed artifact altered; result JSON not modified. Do NOT commit (director commits).**

---

## VERDICT: **VALID-BUT-FRAGILE**

The positive is **real in the frozen/pre-registered sense** — not tuned, not same-day-leaked, pre-declared
primary, CI-separated, and internally replicated on the secondary arm. But the **interpretation "individual
neural *function*"** is **not secured**, because the control the +0.05 margin beats is an *expression-only*
2-scalar proxy, while the headline confound of this program — residual position/retinotopy — is handled only
by a partial quadratic residualization that provably leaves ~35% of the stable signature position-explainable
(and the proxy is position-blind). The margin is genuine relative to its stated control; it is **not** a clean
demonstration that individual neural selectivity survives position/anatomy. This is neither a clean VALID-POSITIVE
nor an INVALID artifact.

---

## 1. Frozen run-once integrity — **PASS (with one honest nuance)**

- **The runner did not exist at 8830fde — and that is correct, not a violation.** `git diff 8830fde --
  run_v3_heldout.py` renders as a full `--- /dev/null` new-file add. Commit 8830fde froze the **design**
  (`V3_DECISION.md` "FROZEN" block pinning the residualization basis); its own message says *"runs once next."*
  The runner was authored afterward **to execute** that frozen spec. So the literal check "runner bit-identical
  to 8830fde" is N/A; the correct check is **faithful implementation of the frozen spec**, which holds.
- **Faithful to the pinned spec — verified line-by-line against `.research_data/indiv_func_power/power_sim_v3.py`:**
  identical rank signature (`np.argsort(np.argsort(X,axis=1),axis=1)`, mean-centre, L2-norm); identical **pinned**
  position design `Dx=[1, x, y, x², y², xy]` with **no kernel/bandwidth** (the exact Item-3 freeze pin), fit by
  `lstsq` per image-column and subtracted **before** z-score+rank; identical `bal_acc`; animal-cluster bootstrap
  10k, seed 20261122. The one freeze DOF (residualization order/bandwidth) is honoured verbatim.
- **Ran once, frozen seed, no tuning:** `frozen_commit:"8830fde"`, `seed:20261122`, `n_boot:10000`,
  `779/779` experiments cached. There is a **single** `V3_HELDOUT_RESULT.json` (mtime 14:23; the N=1–2 partial
  at 09:22 that triggered the false "blocked" call was overwritten by the complete run). **No `.bak`, no alternate
  V3 result files, no second run.** Runner committed once (0477c47, bundled — harmlessly — into the unrelated
  "Flavell D#4" commit) and clean. The JSON matches the briefed headline numbers bit-for-bit. **No evidence the
  held-out margin was optimized.**

## 2. Proxy control adjudication — **the decisive weakness; +0.05 does NOT cleanly survive as neural function**

- **What the margin actually compares.** `margin = neural_rank_balacc − proxy_balacc`, where in the *real runner*
  the proxy is `[ROI-area, baseline-F]` — **two anatomical scalars** (cell size, baseline brightness), z-scored,
  negative-squared-distance match. This is an **expression/anatomy** control. It encodes **no position/retinotopy**
  and only weakly, if at all, imaging-date batch. (NB: the brief calls the proxy a "position/retinotopy proxy" —
  that is inaccurate per the code; position is handled by *residualization*, and the position *competitor* at
  **0.990** is reported, **not** subtracted into the margin.)
- **So "neural beats proxy by +0.05" is a low bar.** An 8-dimensional across-day rank tuning vector out-identifying
  2 anatomical scalars is close to expected: tuning patterns are reproducible across days (established), and 8 dims
  carry more cell-distinguishing information than 2. This mostly shows *tuning is more individuating than two
  anatomical scalars* — a weaker statement than "individual neural function beyond position/expression."
- **The position confound — the exact channel that sank R2/BIOREC — is attenuated, not excluded.** The neural
  signature is only quadratic-residualized; the M1 diagnostic reports **`m1_pos_align = 0.355`**: after
  residualization, **~35% of the *stable* (day-A/day-B-averaged) neural signature's energy is still re-explained by
  the position design**. Because the proxy is position-blind, any residual fine retinotopy/position that survives the
  global quadratic (and the nonlinear rank step can re-introduce position correlation) accrues to **neural**, not
  proxy — i.e. a non-trivial share of the +0.05 could be residual position masquerading as neural selectivity.
- **M1 "pass" is softer than it looks.** The pre-registered pass rule is `neu_align (0.504) ≥ pos_align (0.355)`.
  These are **different units** — `neu_align` is a cross-day **cosine reliability** (−1..1), `pos_align` is an **R²
  variance fraction** (0..1). The comparison is dimensionally mismatched, so it does not cleanly establish "more
  neural than position"; and even at face value 0.355 is a **large minority**, not a clean bill of health. M1
  mitigates but does not exonerate the position channel.

**Adjudication:** the +0.05 is a valid margin **over an expression-only control**, but it does **not** establish that
individual neural *function* survives the position/anatomy confound. The strong confound of this program is only
partially controlled.

## 3. Held-out-DAY leakage — **PASS (no illegitimate leakage)**

- Primary pairs **earliest vs latest** same-`image_set` familiar day per container → genuinely cross-day; no same-day/
  same-session pairing. Signatures are built **independently per day**: residualization (`lstsq` on that day's x,y),
  per-cell z-score across the 8 images, and rank are all computed **within a single day's matrix** — **nothing is
  normalized across the held pairing**. The bootstrap resamples **animals** (nested pair level in secondary); no
  cross-pair fitting.
- Cell correspondence is by pre-existing `cell_specimen_id` tracking (Allen registers ROIs by position). That is the
  **premise** of the re-id task, not a leak — and it is why the position *competitor* sits at ceiling (0.99). The
  neural/proxy comparison recovers the *known* tracked correspondence; no identity is leaked beyond the tracking itself.

## 4. 3-arm honesty / multiple comparisons — **PASS, with an honest VISp-specificity caveat**

- **Primary is genuinely pre-declared.** `V3_DECISION.md` fixes "Primary area V1/VISp (N=95 ≥3 days); all-areas as
  secondary," and the active-only arm is an explicitly **pre-registered robustness** arm. So +0.051 is the headline,
  not cherry-picked. (N=94 vs the planned 95: one mouse's single qualifying container failed `analyze_pair`'s
  min-cells/finite filter — a benign realized-N drop; secondary arm = 95.)
- **Internal replication:** the secondary all-pairs nested-bootstrap arm independently gives **+0.0526, CI
  [0.023, 0.080], N=95** — concordant with primary. Good internal robustness; **I did not re-run or re-tune.**
- **The positive is configuration-specific.** The active-only all-areas ≥2-day arm does **not** separate
  (+0.025, CI [−0.009, +0.055]). It differs on three axes at once (area mix, 2-vs-3 days, active-only), so the cause
  is not isolable — but the honest reading is that the positive is **specific to the VISp, ≥3-day, passive-inclusive
  configuration** and does not generalize to the active-only all-areas arm. Note a mild tension with the design's
  "passive inclusion is conservative (biases Δ negative)" argument: the effect appears precisely in the
  passive-inclusive arm and vanishes in the active-only one.

## 5. Robustness — secondary arm replicates; no re-tuning performed

The data are cached (779 experiments) and a sensitivity probe was *invited*, but any change to the residualization
basis would break the freeze / constitute re-tuning, so I **did not** run one. I rely on the **secondary arm's
independent replication** (+0.0526) as the available internal-robustness evidence. The recommended follow-up (owner
side, a new pre-registration — not a tweak to this frozen run) is a **stronger position control**: higher-order/true
retinotopic-RF residualization (interleaved sparse-noise RF mapping — which Allen VB lacks, which is exactly why the
stimulus-generalization rung is already DATA-BLOCKED in `V3_DECISION.md`). That is what would convert fragile→secure.

---

## One honest owner sentence

> On the pre-registered VISp arms, a tracked cell's across-day 8-image **rank tuning signature re-identifies it ~5
> points better than a two-scalar anatomical (size+brightness) proxy** (frozen, run-once, CI-separated, replicated on
> the secondary arm) — a genuine signal of reproducible individual tuning, **but not yet proof of individual neural
> *function beyond position/anatomy***, because the only confound the margin beats is expression-scale while ~35% of
> the stable signature remains position-explainable after the (partial) residualization; treat it as a real but
> under-controlled lead, not an established finding, pending a stronger retinotopic-position control.

---

*Review is read-only. Frozen-integrity, leakage, and honesty checks pass; the proxy/position adjudication is the
reason this is VALID-BUT-FRAGILE rather than VALID-POSITIVE. Do NOT git commit (director commits).*

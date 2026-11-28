# EXP-SNSR-02 — INDEPENDENT ADVERSARIAL PRE-FREEZE REVIEW (freeze gate) — 2026-11-22

**Reviewer role:** independent adversarial reviewer. I did **NOT** design, build, or repair
EXP-SNSR-02. My job: decide whether the frozen-candidate harness
(`EXP-SNSR-02_DESIGN.md` + `snsr02_hopstrat.py` + `tests/test_snsr02_leakage.py`, positioned by
`SNSR_PRIOR_ART.md` + `CREAMER_LDS_REPRO.md`) is leakage-safe, honestly scoped, capacity-fair,
and sound enough to **freeze → gated real run**. I tried to break it.

**Artifacts examined (all):** the design, the build note, `snsr02_hopstrat.py` line-by-line,
the 18 SNSR-02 fixtures, the reused `snsr01_twin.py` (frozen, `358de19`), the SNSR-01 held-out
review, and both prior-art docs.

**What I independently executed** (venv `.venv`; synthetic only — I did **NOT**
run `run_eval_v2(source="real")`, which correctly refuses):
1. Ran both fixture suites: `test_snsr01_leakage.py` (16) + `test_snsr02_leakage.py` (18) →
   **34 passed, 0 failed**.
2. Reconfirmed M2 is bit-identical to the frozen SNSR-01 twin across 6 seeds (α/coef/sr/operator).
3. Confirmed `snsr01_twin.py` is git-clean at the frozen commit `358de19` (untouched).
4. Probed the four new leakage surfaces + a support-leak trap with my own code.
5. Verified the deep-scramble's shuffle-invariant-feature mechanism (why a false deep positive is hard).
6. Verified the §9 GO conjunction is logically reachable (can fire True) and collapses to
   BOUNDED-NEGATIVE when any required clause flips.
7. Found one correctness defect in a frozen gating statistic (the conformal double-count, below).

---

## VERDICT: **CHANGES-REQUIRED** — 1 MAJOR, 3 MINOR.

The design is leakage-safe, the primary M2-vs-M1 contrast is fair and not a strawman, the
prior-art positioning vs Creamer is **honest**, and the harness genuinely makes a false deep
positive **harder**, not easier. **No leakage hole, no unfair contrast, no strawman baseline, no
residual overclaim was found.** The single MAJOR is a one-line correctness bug in a **frozen**
GO-clause statistic (conformal uncertainty double-counts identities scored in both strata). It
cannot by itself manufacture a false positive, but it is inside the pre-registered decision
procedure that is about to be frozen and is trivially fixable now and impossible to fix after
freeze — so it must be fixed **before** freeze. The MINORs are framing/test-coverage polish.
Fix MAJOR-1, re-run the suite, and this is a PASS.

**Counts: BLOCKER 0 · MAJOR 1 · MINOR 3.**

---

## 1. LEAKAGE-SAFETY ON THE NEW SURFACES — **CLEAN** (survives my probes)

All four new surfaces hold, and the 18 fixtures have real teeth. My independent probes agree.

- **(a) Hop strata are anatomy-only.** `hop_distances(names, chem, gap)` and `stratum_of`/
  `_in_stratum` read **only** the Cook graph; no `measured` argument exists on that path.
  Corrupting every held response (×1e6 / sign / zero / perm / noise × seeds) leaves both the
  distance matrix and every held stratum label **bit-identical** (fixture
  `test_hop_strata_cannot_leak_held_responses`; reconfirmed by me). Stratification introduces no
  new information the twin didn't already use.
- **(b) The ≥2-hop scoring subset preserves `audit ∩ held = ∅`.** Stratified scoring is
  scoring-side subsetting: it reuses the frozen `_eligible_resps` + `amp_spearman` and filters the
  response set by the anatomy-only stratum. Held responses enter **only** on the unaudited
  FINAL-SCORING channel (`measured.raw`), exactly as CELEGANS01_REVIEW check 1 permits. I ran a
  fresh fit of M1/M2/M3 + conformal and confirmed directly `set(audit) ∩ held = ∅` and
  `audit ⊆ train`. The eligibility set is identical across all four models, so support-based
  eligibility cannot differentially advantage the twin.
- **(c) The deep-scramble null refits without touching held.** It scrambles **anatomy** and
  refits g/propagation on TRAIN; held enters only via `measured.raw` scoring. Corrupting held
  leaves the null mean/std/`nulls_ge_twin` bit-identical (fixture
  `test_deep_scramble_null_is_anatomy_only_held_independent`). It freezes every scored stimulus's
  monosynaptic out-row (chem out-row + all gap edges touching it; I verified `chem_s[fr,:]`,
  `gap_s[fr,:]`, `gap_s[:,fr]` bit-identical) and double-edge-swaps + weight-permutes only the
  interior edges, with degree preserved.
- **(d) Conformal widths are TRAIN-only.** `conformal_widths_train_only` and
  `_stim_only_conformal_widths` read `items_for_stim(t)` for TRAIN `t` only; corrupting held
  (all modes/seeds) leaves the frozen `q_{H,δ}` bit-identical (fixture + my reconfirmation).

**Leak I tried to construct that the 18 fixtures miss:** a twin that smuggles held **support**
(`measured.has(held_s, r)`, which is unaudited) into its operator. As documented in SNSR-01
MINOR-1, the mult/sign/zero/perm corruptions preserve the response-key SET, so the structural
guard does not catch a pure support leak, and `.has()` is unaudited. **However this is not a live
leak for SNSR-02:** every SNSR-02 model-internal read goes through the audited
`items_for_stims`/`items_for_stim` on TRAIN ids only (M1 `_fit_g`, M3 `_measured_train_weights`/
`_select_beta_loo`, conformal, deep-scramble refit), and the frozen operators' reads are provably
a subset of TRAIN. The only `.has(held, ·)` reads are on the scoring side (`_eligible_resps`),
which is permitted and is identical across models. So the support-leak surface is inherited,
already-reasoned, and not newly opened by SNSR-02. (Carrying forward SNSR-01 MINOR-1's "a
support-auditing corruption mode is a future guard-generality improvement, not a leakage fix" is
fine; see MINOR-3.)

## 2. M2 = FROZEN SNSR-01 TWIN, UNCHANGED — **CONFIRMED**

`snsr01_twin.py` is byte-clean at commit `358de19`. Across 6 seeds, the twin built on the
`run_eval_v2` path (fit → `freeze_bytes` → `load_bytes`, no refit) is bit-identical to a plainly
constructed frozen SNSR-01 twin in α, `coef`, `sr`, and `P_frozen()`. The DEEP objective is used
**only** to select M3's β and M2's... nothing — M2 keeps its aggregate-LOO α (no deep-objective
re-selection). Fixture `test_m2_reuses_the_frozen_snsr01_twin_unchanged` enforces this.

## 3. CAPACITY / DOF FAIRNESS — **FAIR** (M1 is a genuinely strong baseline, not a strawman)

- **M2-vs-M1 is +1 fitted DOF (α).** M1 shares M2's 6-coef `g` bit-identically (`_fit_g` on the
  same TRAIN ids); M2 adds only α ∈ {0.3,0.6,0.9}. Confirmed by fixture + code.
- **M1 is NOT a strawman.** Off the first hop (chem=gap=log1p=0) M1 collapses to
  `c₃·same_class + c₄·gaba_pre + c₅·bias` — and the SNSR-01 review found `same_class` is the
  **dominant** coefficient driving most of the aggregate gain. So on the DEEP stratum M1 **retains
  the strongest first-hop structure→function signal**; the twin must beat it via genuine
  polysynaptic routing. This is exactly the right, hard baseline.
- **The deep-scramble null genuinely isolates polysynaptic wiring.** I verified the
  shuffle-**invariant** features (`same_class`, `gaba_pre`, `bias`) are bit-identical between the
  real and scrambled anatomy, while chem/gap/log1p change. So any class/sign/bias-driven "deep"
  signal is **retained by the null** and cannot be used to beat it — the twin can only beat the
  null through specific chem/gap interior routing. Monosynaptic fan-out of scored stimuli is
  frozen, so the null does not disturb first-hop predictions. This is a strictly better control
  than the SNSR-01 degree-null (MINOR-4 properly fixed).
- **One framing clarification (MINOR-2).** The repeated phrase "differ by exactly one DOF (α)"
  is correct about *free parameters*, but M2 additionally leverages the **measured-functional
  interior graph of TRAIN identities** (via `_assemble_W`'s measured overwrite propagated by α>0),
  which M1 — being a pure g-impute with no propagation — does not use at all. That extra leverage
  is **fixed data, not fitted DOF**, and it is precisely the polysynaptic substrate under test,
  bounded by the deep-scramble null. So the contrast is fair; the writeup should just say so
  explicitly rather than implying the only difference is a single scalar.

## 4. HONEST SCOPE / PRIOR-ART POSITIONING vs CREAMER — **HONEST**

- The design's PRIOR-ART block (MODIFY-resolved) **explicitly disclaims** as novel the two things
  Creamer already published on the same DANDI-001075 data: (i) connectome-specific structure helps,
  (ii) in-model multi-hop contribution. It claims novelty **only** for held-out-**IDENTITY**
  generalization, hop-stratified held-out accuracy, the stim-only + first-hop-only baselines, the
  fan-out-preserving deep-scramble null, and conformal per-stratum uncertainty — none of which
  Creamer does (Creamer holds out **animals**, no hop stratification, no such baselines, and its
  multi-hop result is an in-model decomposition, not a held-out test). This is accurate.
- The reproduced LDS is cited as the **strongest published** connectome-constrained baseline **in
  its own held-out-animal regime**, with **no claim of superiority** in that regime. The
  reproduction (`CREAMER_LDS_REPRO.md`) is honest: it reports **0.81** relative-STAM (not the
  paper's 0.92 — a ceiling-normalization mismatch, stated straight), AVER held-neuron 0.9203
  (exact), shuffled 0.23 (poor) and fully-connected no-better, all from shipped models with 0 bytes
  downloaded. The held-out-identity LDS re-fit is declared **out of scope** with sound reasons
  (trial-reduced `trials.npz` can't feed an LDS; 145-identity LOO = infeasible). This satisfies the
  gate's allowed "cite + position, do not re-fit" fallback.
- **Honest prior preserved.** H0 (the advantage concentrates at first-hop and does **not** extend
  to ≥2-hop) is stated as the LIKELY outcome in §2/§9/§10, a bounded-negative is pre-registered as
  the publishable primary deliverable, and the Randi-2023 "anatomy predicts function poorly" anchor
  is cited as prior support. No forced positive, no post-hoc DOF search (β grid includes 0.0).
- **No residual overclaim found.** The PRIMARY-GO license text is scoped to prediction (not
  reconstruction) and gated on beating both baselines + the null + the uncertainty gate. One
  forward-looking reminder (MINOR-3): the eventual RESULT writeup must continue to avoid any
  "twin beats Creamer" phrasing, since the LDS is never run in SNSR-02's regime.

## 5. NO FALSE-POSITIVE MACHINERY — **CONFIRMED** (harder, not easier)

I reran the two worlds end-to-end (`run_eval_v2`, synthetic, 60-draw null):

- **`signal` (genuine multi-hop):** DEEP twin 0.334 **> M1 0.118** (Δ +0.229, CI [0.04, 0.42]
  excludes 0), beats the deep-scramble null **0/60** — yet does **not** beat stimulus-only on DEEP
  (−0.112), so `PRIMARY_GO=False`, `BOUNDED_NEGATIVE=True`. The harness detects a real
  beyond-first-hop signal **and still withholds the primary GO** until the separate, harder
  stim-only bar is also cleared. Conservative.
- **`firsthop` (no propagation):** DEEP twin−M1 = −0.017 (CI includes 0), null `nulls_ge_twin`
  **60/60**, `PRIMARY_GO=False`, `BOUNDED_NEGATIVE=True`. **No false deep positive.**
- **GO conjunction is reachable, not rigged.** Feeding the pure `_apply_go_rule_v2` favorable
  inputs yields `PRIMARY_GO=True`; flipping the stim-only clause drops it to bounded-negative. So
  the rule can fire True in principle — the experiment is not silently forced to always-negative.

## FINDINGS

### MAJOR-1 — conformal uncertainty double-counts identities scored in both strata (frozen gating statistic)
`run_eval_v2` passes `deep["scored_identities"] + first["scored_identities"]` (a **concatenation
with duplicates**, intent = union) to `conformal_held_uncertainty`, which iterates `for s in
scored`. Identities scored in **both** FIRST and DEEP are processed twice, so their responses are
counted twice in the per-stratum coverage / width / Winkler stats. I measured DEEP coverage
`n=326` (duplicated list) vs `n=249` (deduped) on a synthetic split; on the **real** data this is
large (≈26/29 identities are scored in both strata per design §7). This feeds the
`_uncertainty_gate` → `PRIMARY_GO`. It cannot by itself create a false positive (it reweights twin
and stim-only on the same rows, and the dominant clauses — beat stim-only / M1 / null / cluster —
are untouched), but it is a correctness defect inside the **pre-registered, about-to-be-frozen**
decision procedure, substantial on real data, and impossible to fix post-freeze.
**Fix (one line, before freeze):** dedupe, e.g. pass
`sorted(set(deep["scored_identities"]) | set(first["scored_identities"]))`. Then re-run the suite.

### MINOR-2 — "exactly one DOF" undersells M2's capability gap over M1
Correct about free parameters, but M2 also leverages the measured-functional TRAIN interior graph
that M1 structurally cannot use. State this explicitly in the design/build (it is fixed data, the
polysynaptic substrate under test, and is controlled by the deep-scramble null) so the contrast is
not read as "one scalar."

### MINOR-3 — carry-forward guard/positioning notes
(a) The support-only leak surface (SNSR-01 MINOR-1) remains uncaught by the structural guard; it
is moot here (audit-subset argument holds for all SNSR-02 components), but keep the documented note
rather than implying the guard is evasion-proof. (b) The eventual RESULT writeup must not claim
superiority over the Creamer LDS (never run in SNSR-02's regime).

### MINOR-4 — no end-to-end fixture exercises `PRIMARY_GO=True`
Detection (beats M1 + null), bounding (firsthop), and the pure GO logic's reachability are each
tested, but no synthetic world drives the full four-clause conjunction to True end-to-end (the
signal fixture can't, because stim-only dominates DEEP there). Recommend adding a fixture whose
DEEP generator also beats stim-only, to guard against a latent wiring bug that would make GO
silently unreachable (which would bias every real result toward the honest-prior negative). Not
gating; the pure-logic reachability probe (§5) partially covers it.

---

## HOW THE DIRECTOR SHOULD HEAR THIS (one honest sentence)

> EXP-SNSR-02 is a leakage-safe, capacity-fair, honestly-scoped beyond-first-hop test whose M1
> first-hop baseline and fan-out-preserving deep-scramble null make a false deep positive genuinely
> harder (confirmed on both synthetic worlds), and whose novelty vs the reproduced Creamer LDS is
> honestly narrowed to the held-out-IDENTITY + hop-stratified regime Creamer does not test — but it
> ships one one-line correctness bug (conformal double-count) inside the frozen GO-clause code that
> must be fixed before freeze, after which it is ready to freeze → gated run.

*Independent review only. I did not implement, edit, tune, or run the real decisive eval
(`run_eval_v2` correctly refuses `source="real"`; I kept it synthetic). No held-identity deep
accuracy was computed or viewed. No git commit (the director commits).*

# EXP-WORM-L1 — INDEPENDENT ADVERSARIAL DESIGN REVIEW

**Reviewer role:** OBRI independent adversarial reviewer (CPU, read/analyze only — no run, no GPU, no commit).
**Target:** `experiments/EXP-WORM/SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md` (committed 3183d5a).
**Date:** 2026-11-24 · Working dir `.`.
**Gating acknowledged:** the L1 RUN remains gated on (i) this review AND (ii) completion of the live `.22`
receptor-sign frozen eval — not touched here.

---

## VERDICT: CHANGES-REQUIRED

Not a rubber-stamp and not a NO-GO. The design is honest, reuses leakage-audited committed assets, and the data
genuinely supports a forward-participation endpoint. BUT as written it (a) does not pin the *correct* trivial baseline
— the L1 analogue of the stim-only predictor that already DEFEATED the model at L2 — and instead nominates a weaker
structural (degree) null; (b) leaves the classification denominator (what counts as a scorable non-participant) and the
pooled-vs-per-source AUC convention unspecified, both of which can manufacture or destroy AUC; (c) under-commits the
single primary decision rule among two metrics × four rungs × two shuffles; and (d) frames the opportunity more
optimistically than its own quantitative logic supports. Each is fixable without new data. Fix the eight items in §"RUN-
READINESS" and this is a GO for a bounded, honestly-scoped L1 record.

---

## THE DECISIVE #1 ANSWER — is an L1 positive genuinely DISTINCT and REACHABLE given the L2 negative?

**Distinct as a metric: PARTIALLY YES. A distinct scientific question that escapes the L2 negative: LARGELY NO. A
genuinely-new L1 positive over the correct trivial baseline: UNLIKELY — reachable only in the already-known, small,
first-hop regime.** Concretely:

1. **The participation label is a deterministic binarization of the very quantity L2 already scored.** Ground-truth
   participation is defined as `|ΔF/F| > SIGN_THR_MEAS` with `SIGN_THR_MEAS = 0.10` (`exp_celegans01.py:28,62-67`;
   `snsr01_twin.py:284-289`). The L2 amp-Spearman is `spearman(|pred|, |ΔF/F|)` over the *same* candidate set
   (`snsr01_twin.py:273-281`, `score_identity` in `exp_celegans01.py:96-107`). The **model drive score is the same
   quantity** in both. L1 AUC = rank of that drive score against a thresholded (binarized) version of the same measured
   ΔF/F. Binarizing the target REMOVES information relative to the full-rank Spearman; it does not inject any new model
   signal. A model that cannot out-rank the trivial baseline on the fine amplitude ranking has no mechanism to suddenly
   out-rank it on the coarsened binary ranking — **unless** its (small) correct signal happens to concentrate at the
   easy tails (clear participants vs clear non-participants) where coarsening helps.

2. **OBRI has already run the participation classifier — and it was non-decisive.** The harness already fits a 3-class
   sign-label (`meas_sign`: +1 / −1 / 0 at the *same* 0.10 threshold) and scores **sign-accuracy**
   (`exp_celegans01.py:81-107`, `snsr01_twin.py:255-270`). The "0" class IS "does not participate." So a thresholded
   participation call over this data is **not conceptually new** — it was carried as an explicit *secondary, non-
   discriminative* metric, and decisions were made on amp-Spearman. L1's genuine delta over that prior work is narrow
   but real: (i) it uses a **threshold-free, rank-based** score (ROC-AUC / AP) that needs no fitted model-side threshold
   (cleaner than sign-accuracy's TRAIN-fit `fit_sign_threshold`), and (ii) it ranks over the full candidate set rather
   than scoring per-pair accuracy. That is a legitimately *coarser, tail-weighted* view that can diverge from the L2
   Spearman — but it is a re-view of the same data and the same model score, not a new endpoint that is independent of
   the L2 outcome.

3. **The L2 negative substantially constrains L1.** B_NEURAL_INFERENCE (held amp-Spearman 0.0889 < stim-only 0.1291,
   **significantly BELOW** baseline on the ≥2-hop stratum, Δ −0.0586 CI [−0.106, −0.009]) and SNSR-02
   (deep Δ +0.0095, CI includes 0; β-2hop selected 0.0) both say the count-based connectome does **not** out-predict the
   trivial target-marginal beyond first hop. The **only** place a signal existed is SNSR-01's small FIRST-HOP positive
   (0.1515 vs 0.1291, +0.0225, CI [0.005, 0.041]). Therefore the a-priori expectation for L1 is **not** a clean new win:
   it is the *same first-hop-small / deep-null pattern re-expressed as AUC* — a small, first-hop-localized AUC gain over
   the trivial baseline at best, and a deep-stratum null/negative. That is worth recording (it is the Shiu endpoint
   ported to the worm and directly answers the owner directive), but it must be pre-registered as the *likely* outcome,
   not pursued as a headline "L1 positive."

4. **Shiu's 91%/164 is the wrong yardstick and a trap.** The design itself notes the figure drops to 84% when the group
   where "the vast majority of cell types correctly did *not* activate" is excluded — i.e. **true negatives carry it**.
   A worm participation AUC on a candidate set dominated by true non-participants will likewise post a high nominal
   AUC/consistency that is carried by target-marginal + true-negative structure, NOT by the connectome. Beating AUC=0.5
   (or Shiu-style "% consistency") is meaningless here; the only honest bar is **beating the trivial participation
   baseline** (per-target response-marginal), which is exactly the baseline that beat the model at L2.

**Bottom line for #1:** L1 is a *distinct, coarser metric* whose outcome is not a strict mathematical foregone
conclusion, so a rerun is defensible and cheap. But it is **not a distinct scientific question that escapes the L2
negative**, and a genuinely-new positive is reachable **only** in the narrow first-hop regime SNSR-01 already found.
The design is approvable *only if* it is pinned to beat the correct trivial baseline and pre-committed to report the
(probable) first-hop-small / deep-null result as valid. Absent those fixes it risks manufacturing a false "L1 positive"
from target-marginal / true-negative inflation — which is why this is CHANGES-REQUIRED, not GO.

---

## FINDINGS

### BLOCKER

**B1 — The primary decision baseline is wrong/missing: use the L1 analogue of stim-only, not a degree null.**
At L2 the model LOST to `stimulus_only_predictor` = *per-response-neuron grand mean over TRAINING pairs only*
(`snsr01_twin.py:617-628`), i.e. the **target-response-marginal**. Its exact L1 analogue is: rank each held source's
candidates by their TRAIN-estimated marginal participation rate / mean |ΔF/F| (source-independent). The design instead
nominates "structural null (degree / shortest-path reachability)" as ladder rung (i) and makes "beat the shuffle
ensemble" the necessity bar (§4.2c-d). **Degree is not the baseline that beat the model** — the target-marginal is, and
SNSR already showed the degree-null MEAN (0.141) *exceeds* stim-only (SNSR-01 clause-3, MINOR-4). The GO decision must
be "real model AUC/AP > target-marginal participation baseline, held-id paired CI excludes 0," computed the same way the
frozen L2 harness computes `twin_minus_stimulus_only` (`snsr01_twin.py:849-856`). Without this, an apparent L1 "positive"
is almost certainly target-marginal inflation. **Pre-commit the target-marginal participation baseline as THE primary
bar.**

**B2 — The classification denominator (scorable non-participants) is unspecified — it is the crux of any AUC.**
§4.2(a) says "rank all candidate downstream neurons," but the harness candidate set is `_eligible_resps` (r≠s, Cook-
named, **≥5 responses**, `MIN_RESP_PER_STIM=5`; `snsr01_twin.py:86,713-729`). Three different denominators give three
different, non-comparable AUCs: (i) only measured-eligible pairs → the positive-heavy set that makes AUC/consistency
look high and is selection-biased; (ii) all Cook-named-and-recorded neurons for that source → includes true non-
responders, the honest set; (iii) all 302 → AUC dominated by recording coverage/distance. The participation label
(positive vs negative) and the denominator must be **pre-committed before any scoring**, and the expected class
prevalence (base rate of |ΔF/F|>0.10 within the chosen denominator) reported so AP is interpreted against the right
chance line (AP chance = prevalence, not 0.5). This is load-bearing: a mis-set denominator manufactures the result.

### MAJOR

**M1 — Per-source (within-source) AUC vs pooled AUC must be fixed, and should be per-source.**
AUC "on held-out source identities with cluster-bootstrap over 100+ subjects" (§4.2a) does not say whether AUC is
computed within each source A (over A's candidates) then averaged, or pooled across all (A, target) pairs. **Pooling
inflates AUC via target-marginal structure** — some targets are globally responsive regardless of source, so a pooled
ranking scores well without any source-specific (connectome) information. Pre-commit **per-source AUC/AP, averaged over
held sources, with the subject cluster-bootstrap** (mirrors the frozen per-identity scoring in
`snsr01_twin.py:890-915`), so the metric tests "does A's wiring predict A's downstream participants," not "are some
neurons generally responsive."

**M2 — Hop-stratified AUC must be pre-registered as a PRIMARY (not post-hoc) readout.**
Given B_NEURAL_INFERENCE and SNSR-02, the near-certain structure is first-hop-small / deep-null. If the design reports
only an aggregate AUC it will repeat SNSR-01's pooling artifact (aggregate significant only because high-ranked ~9%
first-hop targets carry rank weight; neither stratum CI-separated — SNSR-02 headline). Pre-register FIRST (d=1) vs DEEP
(d≥2) AUC/AP via the committed `hop_distances` / BFS on the binarized Cook graph (`snsr02_hopstrat.py`), so a first-hop-
only AUC gain is reported honestly as first-hop-only and NOT escalated to "the connectome predicts participation."

**M3 — Single primary decision rule is under-committed (garden of forking paths).**
§4.2(a) names *two* primary metrics (ROC-AUC AND average-precision); §4.2(d) adds a 4-rung ladder; §4.2(c) adds two
shuffles; all ×(held-id CI + cluster-bootstrap). That is many comparisons with no single pre-committed GO clause. Pin
ONE primary metric (recommend **AP**, because participation is imbalanced and ROC-AUC is optimistic under imbalance),
ONE primary comparison (vs the target-marginal baseline, B1), ONE rung (rung ii: structural + receptor-sign, the actual
object of interest), ONE CI (held-id paired), with everything else explicitly secondary/exploratory — exactly the
discipline the L2 pre-reg used (`snsr01_twin.py:1035` "POSITIVE iff beats stimulus-only ... AND cluster-bootstrap ...").

**M4 — Add a distance / spatial-proximity null to the necessity controls.**
The degree-preserving config-model shuffle (`degree_preserving_shuffle`, `snsr01_twin.py:292-325`) preserves in/out
degree but destroys reciprocity, motif, AND spatial embedding; the sign-shuffle preserves ±ratio only. C. elegans
functional responses correlate with physical proximity, so "real ≫ shuffle" can be a **distance artifact**, not wiring
necessity (the design acknowledges "preserves degree but not path structure," §4.2c, but not the spatial confound).
Add a **distance-preserving / proximity null** (or include inter-neuron distance as a covariate baseline) so the
necessity claim isolates wiring beyond both degree and anatomy-independent proximity. "Real ≫ both shuffles with CI
separation" is the right *form* of the bar; it is insufficient without controlling distance.

### MINOR

**m1 — Rung (iii) kernel reuse must be the already-frozen SNSR twin, not a refit.** §4.2(d)(iii) "+ first-hop
functional kernel (the SNSR twin's learned structure→function map)" uses a map fit on TRAIN measured responses. Pre-
commit that it is the frozen SNSR-01 model on the identical committed 145/29 split (not refit for AUC), and scored on
held only — otherwise it reintroduces a fitted DOF into the "mechanism ladder."

**m2 — Threshold/label leakage: clean, but state the invariances explicitly.** Positive observations: `SIGN_THR_MEAS
= 0.10` is a **pre-committed, data-independent physiological constant** reused from prior frozen experiments (no
circularity, not fit on held); labels come purely from measured ΔF/F (no model-structure leakage into labels); the
`receptor_sign_table` was built with **zero access to DANDI:001075** (provenance.json honesty_label confirms
scRNA-seq/CeNGEN/Fenyves, independent modality); AUC needs no model-side threshold (cleaner than sign-accuracy). The
pre-reg should state all four invariances and that the held set is scored **once**. No leakage found; this is a
documentation ask.

**m3 — Honest-framing drift in §0 and §5.** The body is admirably honest (L1≠L2≠L3 throughout, §4.3 ceilings, §2 "may
be L1-capable," §4.2d "a flat ladder is publishable"). But §0 ("high-value, runnable-now opportunity ... an L1 result
is possible") and §5 ("HIGH-VALUE OPPORTUNITY (flagged)") read as pre-judging a positive. Given the quantitative
coupling to the L2 negative (see #1), add to §0/§5 an explicit **null-leaning prior**: "the a-priori expectation is the
SNSR first-hop-small / deep-null pattern re-expressed as AUC; a deep-stratum null and an at-or-below-target-marginal
aggregate are the probable, and fully valid, outcomes."

**m4 — Base-rate / small-n caveat for AUC CIs.** n(held identities) ≈ 29 and per-source candidate counts are small;
AUC/AP CIs will be wide and prevalence-sensitive. §4.3 already flags small-n and degree-carried risk; add that AP will
be reported against the measured prevalence chance line and that per-source AUC with <~8 candidates or <2 positives is
dropped (pre-committed), to avoid unstable single-source AUCs dominating the average.

**m5 — (b) silencing arm correctly gated — keep it firmly separated.** §4.2(b) honestly splits model-side necessity
(design-complete now) from the biological silencing test (new-data-gated, 001075 lacks simultaneous B-silence + A-stim).
This is correct; just ensure the RUN reports ONLY the forward-participation portion and never states "biology confirms B
necessary." No change beyond vigilance.

---

## RUN-READINESS RECOMMENDATION

Runnable on existing DANDI:001075 (forward endpoint only; silencing stays new-data-gated) and reuses committed,
leakage-audited machinery — the feasibility claim in §5 holds. **Before freezing the pre-registration, the design MUST
add:**

1. **Pre-committed primary baseline (B1):** the **target-marginal participation predictor** (TRAIN per-target grand-mean
   / response-rate, the L1 analogue of `stimulus_only_predictor`) — NOT a degree/shortest-path null — as THE bar the
   real model must beat. GO iff real-model AP > target-marginal AP, held-id paired CI excludes 0, corroborated by the
   subject cluster-bootstrap.
2. **Pre-committed label + denominator (B2):** participation = `|ΔF/F| > 0.10` (frozen constant); candidate/non-
   participant set = recorded-and-Cook-named neurons for that source (the honest set, not the ≥5-response positive-heavy
   set); report measured prevalence; interpret AP against prevalence, ROC-AUC secondary.
3. **Per-source AUC/AP averaged over held sources + subject cluster-bootstrap (M1)** — not pooled.
4. **Hop-stratified (FIRST d=1 vs DEEP d≥2) AUC/AP pre-registered as primary (M2).**
5. **One primary metric (AP) / one comparison / one rung (structural+sign) / one CI (M3);** everything else secondary.
6. **Necessity bar (M4):** real ≫ {degree-preserving wiring shuffle, sign shuffle, AND a distance/proximity null}, each
   with CI separation; a gap of ~0.01 (the SNSR magnitude) is the honest ceiling, state it.
7. **Frozen SNSR twin for rung (iii), identical split, held scored once (m1, m2).**
8. **Null-leaning prior stated in §0/§5 (m3):** the probable outcome is first-hop-small / deep-null; record it as valid.

With 1–8 pinned, this is a GO for a **bounded, honestly-scoped L1 circuit-participation record** — most likely the
Shiu-endpoint worm analogue of SNSR's first-hop-small / deep-null result, which is a legitimate and publishable
negative/bounded-positive and directly discharges the owner directive. Without them, the design risks either
manufacturing a false "L1 positive" (target-marginal / true-negative inflation) or producing an un-interpretable AUC —
hence CHANGES-REQUIRED.

**Scope compliance:** review/analysis only; CPU; no run/GPU/commit (director commits this md); the live `.22`
receptor-sign eval and the fleetq migration were not touched; all claims verified against the actual code
(`snsr01_twin.py`, `exp_celegans01.py`, `snsr02_hopstrat.py`), results (`EXP-SNSR-01/02_RESULT.md`,
`B_NEURAL_INFERENCE.md`), and the `receptor_sign_table.provenance.json`.

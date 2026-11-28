# EXP-WORM-H1 — Independent Adversarial Design Review (pre-registration under review: `DESIGN.md` @ c040f8f)

**Reviewer:** independent adversarial (B1-readiness campaign). **Date:** 2026-11-25.
**Resource:** CPU-only; read-only on `trials.npz` (metadata/counts only); no sweep, no compute job, no write to any
protected artifact (frozen fits, `.22`, forge-train, DB listener, ORKB). `DESIGN.md` NOT edited (director applies fixes).
**Mandate:** scrutinize the pre-registration before it becomes the campaign's first real compute experiment; try hard to
break it; return CLEAR-TO-BUILD / CHANGES-REQUIRED / NO-GO, and an explicit recommendation on proceeding to the
confirmatory power-simulation (the first gated BUILD step).

---

## VERDICT: **CHANGES-REQUIRED**

H1 is **not doomed** (not NO-GO) and it is **not yet ready to run the confirmatory power-sim** (not CLEAR-TO-BUILD). The
direction is sound: it genuinely varies the one axis (S1 across-animal pooling) the five frozen negatives never varied,
coverage is **verified exact** (below), the paired within-animal contrast is a legitimate source of power *in principle*,
and the honesty framing on the GO side is strong and consistent with WP-F. But four **MAJOR**, fixable gaps sit upstream
of the power-sim and, if carried into it, would make the power-sim falsely reassuring and leave a live path to an
**INCONCLUSIVE / confounded** landing — the exact SNSR-03 failure the review exists to prevent. Two of the four (the N1
null specification and the σ_between/τ derivation) **must be fixed before** the power-sim, because the power-sim is
meaningless without a pinned null and a defensible between-animal SD.

**Finding count: 0 BLOCKER · 4 MAJOR · 4 MINOR.**

**Coverage spot-check (read-only, `trials.npz`): every headline count reproduces exactly** — 104 animals · 222 stim ·
283 resp · 98,340 trials; per-animal distinct stim median 12; **61 usable animals** at ≥11 eligible stim-ids;
**1,165** within-animal (animal × held-stim) instances; single-trial confirmed (81.4% of conditions single-trial, median
1, p90 2). The coverage gate is real and not overstated. (One prose number is off in the *favourable* direction — see
MINOR-3.)

---

## What is SOUND (credited, so the CHANGES-REQUIRED is scoped, not blanket)

- **Independence on the S1 axis is genuine for a POSITIVE** (§1 table, lines 51–62). The within-animal LOO split is a
  real new split; `trials.npz` is read at the pre-pooling single-trial grain; the frozen 145/29 across-animal split is
  discarded. A GO *cannot* be an artifact of the retained shared observation model (if anything S2 handicaps a positive),
  so a positive robustly shows S1 pooling was a limiter. This is not "a sixth estimator dressed up" on the positive side.
- **The paired-contrast variance-cancellation logic is structurally valid** (§4, lines 156–167). Scoring own vs null on
  the *identical* held-out responses per animal, with the ANIMAL as the resampling unit (61 clusters), and reducing to a
  one-sample contrast over 61 per-animal means, is the correct cluster-level analysis. `MDE = 2.80·σ_between/√61 =
  0.358·σ_between` is arithmetically right.
- **Coverage walls that killed the precedents are absent** (vs Fish1.5 N=1, vs Hydra no-neuron-identity): 61 animal
  clusters, named neurons → N2 is well-defined. Verified.
- **The two-null conjunction correctly encodes the Flavell lesson** (§2, §6): a GO requires Δ_pop > δ_equiv (N1) **AND**
  Δ_mm > 0 (N2), so a positive cannot be pure shared geometry. Decision rule is pre-registered and falsifiable (§6).
- **A trainability gate exists at all** (§3, lines 142–148) — the right instinct, and correctly aborts to INCONCLUSIVE
  (not BOUNDED-NEGATIVE) when the own model cannot fit. The *specification* of that gate is the problem (MAJOR-3), not
  its presence.

---

## MAJOR findings (each pass/fail with evidence)

### MAJOR-1 — The N1 shared-latent null is under-specified and internally inconsistent; as written it cannot predict a held-out STIMULUS, and the ported Flavell/Hydra rationale does not transfer. (FAIL) — lines 78, 90–101
This is the load-bearing defect, because the whole MDE and the entire GO/negative interpretation hinge on what the N1
null actually is.

- **Internal inconsistency.** The hypothesis bullet (line 78) says the null is "fit on the **pooled** responses," while
  the construction (lines 95–97) says it is fit "**within each animal** … on **TRAIN conditions only**." These are
  different nulls with different meanings: a *pooled/across-animal* null makes Δ_pop = "within-animal own − across-animal
  pooled," i.e. the central within-vs-across contrast; a *within-animal low-rank* null makes Δ_pop the Flavell-style
  shared-geometry contrast. The design must commit to exactly one.
- **The ported trap does not apply to a held-out-STIMULUS design.** Flavell/Hydra hold out a *neuron* and predict it from
  the *observed* surrounding population at test (shared geometry has something to lean on). H1 holds out a whole
  *stimulated identity* (§3, line 124) and predicts its entire responder profile with **nothing of that stimulus
  observed at test**. A pure unsupervised PCA/pPCA of the train response matrix **cannot predict a fully-held-out
  stimulus row** (no latent coordinate for it) — it collapses to a per-responder marginal, i.e. ≈ the stimulus-only
  baseline. The menu offered (line 94: "PCA / probabilistic-PCA / low-rank regression") mixes constructions with
  *materially different* prediction mechanisms and power/leakage profiles; only a *low-rank regression from a
  stimulus-feature* (e.g. a generic-anatomy feature of the held stim) is a coherent shared-geometry null here.
- **Why it is MAJOR, not MINOR:** if N1 silently collapses to the marginal, Δ_pop > 0 means only "connectome beats
  stimulus-only within-animal" — the SNSR-01 regime, whose across-animal effect was merely +0.0225 — not "beats shared
  geometry," and the Flavell confound the null was meant to kill is **not** killed. The reconciliation claim with WP-F
  (§1, lines 64–69, "same experiment … refines not duplicates") is **only partly true**: WP-F's shared-latent null
  (Q7b/Q9, ALLEN01 incomplete-population class) is naturally a held-out-*neuron*/partial-observation null; H1 changes the
  held-out unit to a *stimulus* and ports the null without re-deriving it. That is a genuine, un-reconciled divergence.

**Fix (before the power-sim):** pin N1 to a single, precisely-specified construction that can actually predict a fully
held-out stimulus's responder amplitudes using only generic/shared information (recommend a leakage-safe low-rank
regression from a *generic-anatomy stimulus feature* → responder amplitudes, fit on train stims within animal, rank CV'd,
max-over-k as the strongest null). State the input, the prediction target, and confirm the null is **not** a relabeled
stimulus-only marginal.

### MAJOR-2 — σ_between (hence the MDE and the abort gate) is asserted, not derived; the power-sim as specified cannot validate its dominant term (τ); and the "plausible effect" it is compared against is the wrong estimand. (FAIL) — lines 169–201, 272–274
- **τ is assumed.** σ_between = √(τ² + s_a²) ≈ 0.05–0.09 rests on "plausible between-animal heterogeneity τ ≈ 0.03–0.05"
  (line 176) — labelled "plausible," i.e. asserted. Given idiosyncrasy is 4.55× signal, heterogeneity in the *advantage*
  could plausibly be larger; at τ ≈ 0.10, MDE = 0.358·√(0.10² + 0.03²) ≈ 0.037 > δ_equiv 0.0225 → the gate should fail.
  The verdict "MDE ≈ 0.02–0.03" lives entirely inside the assumed-τ band.
- **The specified power-sim cannot pin τ.** The confirmatory sim (lines 272–274) regenerates σ_between "from synthetic
  responses calibrated to the measured two-level noise (σ_w, across ρ=0.11, intra ρ=0.61)." That two-level model contains
  **response/readout noise only** — it has **no** term for between-animal heterogeneity of the own-vs-null *advantage*,
  which is τ. A pure response-noise sim bounds the **null-hypothesis** SD (and thus MDE under H0) but **cannot** confirm
  the σ_between that includes τ. So the gate "MDE > 0.0225 → NO-GO" (line 282) can be cleared by construction with the
  optimistic assumed τ, and the real run then lands INCONCLUSIVE with a wider honest animal-clustered CI — the SNSR-03
  waste pattern, which does not manufacture a false positive but does burn a build→freeze→run cycle to produce "open-data
  underpowered → B1," already the working conclusion.
- **Wrong effect-size anchor.** The power verdict leans on "recovering 10–20% of the gap → Δ ≈ 0.05–0.1 ≫ MDE" (line 186).
  That gap is the **absolute** intra-vs-across skill gap (0.61 vs 0.11). The MDE must sit under the own-vs-null
  **advantage** (Δ_pop), not absolute skill — and the shared-latent null *also* recovers within-animal predictability
  (that is its job), so the advantage can be near zero even when absolute within-animal skill is high (the Flavell
  Δ_pop ≤ 0 outcome). Comparing MDE to the absolute gap makes the effect look ~2–4× larger than the quantity actually
  being tested.

**Fix (before the power-sim):** derive τ empirically (e.g. leakage-safe between-animal SD of within-animal train skill,
or a prior sweep) and require the **upper-τ** MDE to still clear δ_equiv; make the power-sim target the **own-vs-null
advantage** effect-size distribution, not the absolute skill gap; report MDE as a function of τ, not a point.

### MAJOR-3 — The trainability gate is a POOLED abort, not a per-animal inclusion filter, so the "couldn't-fit vs no-signal" ambiguity (Point 3's dominant confound) is NOT fully closed; and there is no symmetric null-adequacy check, opening a false-GO path. (FAIL) — lines 142–148
- **Floor-dilution (false BOUNDED-NEGATIVE).** The gate (line 143) requires "the **own-animal model** must clear its own
  within-animal shuffle … animal-clustered CI excludes 0," and power "comes from **pooling** the paired per-animal
  differences across the 61 animals" (lines 146–147). A *pooled* gate can pass while a substantial minority of the 61
  animals are at the training floor (≈11 single-trial conditions). Those floored animals contribute Δ ≈ 0 and **dilute**
  the pooled Δ_pop toward zero — a precisely-estimated Δ_pop ≈ 0 that is exactly ambiguous between "no individual signal"
  and "a third of the animals couldn't fit." The gate as written does not exclude this; it checks a pooled mean, not
  per-animal eligibility.
- **No null-adequacy check (false GO).** The gate guards only the *own* model. With ~10 train conditions, the N1 null can
  also be underpowered; an under-fit null is a *weak* null, so Δ_pop > 0 can be manufactured by "own fits, null couldn't
  be fit" rather than "individual structure beats shared geometry." (max-over-k partially self-protects on the null, but
  only if N1 is a held-out-scored regression — see MAJOR-1.)

**Fix:** apply the trainability gate at the **per-animal grain** — include only animals whose own model clears its own
within-animal shuffle in the Δ contrast (and report the Δ on that subset *and* on all 61, requiring robustness) — and add
a symmetric **null-adequacy** check so a GO cannot ride an under-fit null.

### MAJOR-4 — The BOUNDED-NEGATIVE branch over-licenses: a within-animal negative under the retained S2 (calcium) confound does NOT cleanly license "structure insufficient → MMB/B1." (FAIL) — lines 56, 232, 246–255
H1 varies **one** axis (S1) and deliberately holds S2 (ΔF/F observation), the metric, and generic structure fixed (§1
table, line 56). That is correct *for isolating S1*. But the BOUNDED-NEGATIVE row (line 232) reads a negative as
"**structure insufficient EVEN within-animal** → the MMB/measured-weights/intervention (B1) case **gains real support** …
licenses moving toward measured functional data." That is the **same over-generalization the WP-C lesson warns against,
now applied to H1 itself**: a within-animal negative excludes S1 pooling as the *sole* binding cause, but S2 (rated HIGH
common-cause risk in WP-C; the untested H3 calcium-forward-model ICR) remains an **unexcluded** ceiling that could
equally produce the negative. So a bounded-negative licenses "S1 pooling was not the whole story," **not** "structure (as
opposed to the observation model) is the limiter, therefore B1." §7 (lines 248–255) concedes S2 "bounds every branch,"
but §6's decision table does not carry that caveat into the licensing — an internal inconsistency that, left as is,
routes a confounded negative to the owner-gated B1 program.

**Fix:** scope the BOUNDED-NEGATIVE licensing to "across-animal pooling (S1) was not the sole binding constraint; MMB/B1
remains gated behind the still-unexcluded S2 (calcium forward model, H3)." State the **asymmetry** explicitly: GO is clean
w.r.t. S2; BOUNDED-NEGATIVE is not.

---

## MINOR findings

- **MINOR-1 — Per-animal fitted DOF unspecified.** "Individual-calibrated connectome+sign model" (line 77) is never
  defined. The frozen CELEGANS01 model fits ~3 scalars (`alpha`, `w_gj`, sign-threshold) by grid search; on ~10
  single-trial train conditions even a few per-animal DOF risk overfitting and complicate leakage auditing. Pre-register
  the exact per-animal parameterization and its fit, so overfitting and leakage are checkable.
- **MINOR-2 — δ_equiv is ported across estimands.** δ_equiv = +0.0225 (line 226) is SNSR-01's *across-animal
  skill-difference*; H1 applies it to a *within-animal paired-advantage*. Defensible as a conservative floor, but the
  scale-commensurability should be argued, not assumed (the within-animal paired contrast is a different scale).
- **MINOR-3 — Factual slip (favourable direction).** §4 (line 173) assumes "amp-Spearman over ~30 responders"; the cache
  gives **median 57** responders per eligible instance. More responders → tighter per-instance Spearman, so this is
  conservative (helps power), but the number should be corrected for the power-sim to be honest.
- **MINOR-4 — N2 overlap prose is over-pessimistic (credit, not defect).** §2/§4 (lines 108–111, 198–199) fear arm (c)
  aborting on partial overlap and call its MDE "looser." Instance-grain check: **95.5%** of the 1,165 held-out instances
  are N2-defined (held stim eligible in ≥1 foreign usable animal); **all 61** animals have ≥10 N2-defined held stims
  (median 17). N2 is adequately covered; the abort gate is unlikely to trigger at the instance grain. Keep the gate, but
  the design under-sells its own N2 power — correct the framing so a spuriously-cautious reading does not weaken a real
  N2 result.

---

## Answers to the six scrutiny questions (explicit)

1. **Powerability / MDE:** Structure of the paired-contrast argument is **sound**; the *quantification* is **not yet
   defensible** — σ_between/τ asserted, power-sim as specified can't validate τ, effect anchored to the wrong (absolute)
   quantity (MAJOR-2). The confirmatory power-sim is correctly framed as a real abort gate (line 282), but it would run
   on an unpinned null and an un-validated τ. **Hold.**
2. **Independence from the frozen negatives:** **Genuine on the S1 axis for a POSITIVE** (verified). **Asymmetric for a
   NEGATIVE** — the retained S2/metric is an unexcluded ceiling, so a bounded-negative is partly confounded and its
   licensing is overstated (MAJOR-4). Not "a sixth estimator dressed up," but not fully independent on the negative side.
3. **Trainability floor:** The gate is **present but inadequate as specified** (pooled, own-model-only) — floor-dilution
   and no null-adequacy check leave a live path where Δ ≈ 0 is ambiguous between "no signal" and "couldn't fit," and a
   GO could ride an under-fit null (MAJOR-3). **Fixable.**
4. **Two mandatory nulls + conjunction:** Conjunction logic is **correct** (GO needs both; Flavell lesson encoded). N1 is
   **under-specified** (MAJOR-1); N2 is **well-specified and adequately covered** (MINOR-4), frozen before scoring (§8).
5. **Leakage / held-out integrity:** The LOO split and animal-clustered resampling are **clean** as described (§3); no
   train/test or identity leakage found (generic connectome ⇒ no per-animal structure leak). Decision rule is
   **pre-registered and falsifiable**. Residual: per-animal DOF unspecified (MINOR-1).
6. **Honesty of licensing:** GO honesty is **strong** — reframes (not overturns) the scoped across-animal claim, does
   **not** license individual-wiring reconstruction (connectome stays generic; §6 GO row, §7). The **negative**-side
   licensing over-claims (MAJOR-4). No GO-side overclaim.

---

## Recommendation on proceeding to the confirmatory power-sim

**Do NOT proceed to the confirmatory power-sim yet.** Fix **MAJOR-1** (pin the N1 null to a single coherent construction
that genuinely predicts a held-out stimulus and is not the marginal) and **MAJOR-2** (derive τ empirically / sweep it;
target the own-vs-null advantage; report MDE(τ) and require the upper-τ MDE < δ_equiv) **first** — the power-sim is
uninterpretable without a pinned null and a validated σ_between. **MAJOR-3** (per-animal trainability filter +
null-adequacy check) and **MAJOR-4** (scope the bounded-negative licensing; state the S2 asymmetry) must be in the frozen
pre-registration before any real-response scoring, but can be applied in parallel. **Then** the confirmatory power-sim is
the correct next gate — and with those four fixes it becomes a genuine abort gate rather than a self-fulfilling one. With
them addressed, H1 is a legitimate, decisive-on-the-positive-branch first compute experiment; without them it has a
material path to an INCONCLUSIVE or S2-confounded landing.

---

*Review/analysis only. No build, freeze, run, sweep, or download performed; the only data read was the committed derived
cache `trials.npz` (metadata/counts, read-only) — every coverage number independently reproduced. `DESIGN.md` not edited;
no frozen fit, `.22`, forge-train, DB listener, or ORKB record modified or write-queried. MEASURED / INFERRED /
MODEL-PREDICTED and Identified / Reconstructed kept distinct; negatives preserved. The director commits any fixes.*

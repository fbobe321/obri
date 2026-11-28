# EXP-SYNSNN05 — Adversarial Independent Review

**Reviewer:** OBRI Adversarial Independent Reviewer (did NOT run the experiment; did NOT edit the
experiment/result/tests/scoreboard). Read-mostly. **Date:** 2026-11-19.
**Under review:** commit `8383a7c` — "Homeostasis + prolonged-learning robustness of the SYNSNN04
adaptive-fidelity divergence."
Files reviewed: `experiments/EXP-SYNSNN05/{exp_synsnn05.py,result_synsnn05.json}`,
`tests/test_synsnn05.py`, `docs/research/SYNSNN05_RESULTS.md`, and the additive diff to
`experiments/EXP-SYNSNN04/exp_synsnn04.py`.

---

## TOP-LINE VERDICT: STANDS (PASS) — 1 MAJOR framing correction, no blockers

The central claim — **the SYNSNN04 variance-driven adaptive divergence survives prolonged learning and
config-blind multiplicative firing-rate homeostasis, and remains hidden-parameter-driven** — **STANDS** on
the held-out LTD E=20 read and the seed-stable channel-level evidence (variance-scaling + deterministic
collapse), which I reproduced. The **training-floor-growth diagnosis is SOUND** (the training-protocol
z→0 is genuinely driven by the matched-state floor growing, not by the divergence vanishing — the cross
magnitude is flat while the floor triples; this is NOT explaining-away a negative). The **decisive held-out
separation survives a direct robustness stress-test**: recomputing the floor from a 4× larger null sample
(K_NULL=5→20) does not flip it — it strengthens it (off z 7.4→14.0; fast-rate z 4.3→10.2, still strictly
exceeds). Negatives (train-detectability decay, additive-rule saturation, strong-homeostasis washout) are
preserved as first-class, and all three homeostasis citations are real.

One MAJOR correction remains, **framing, not verdict-changing**:
- **M1** — The headline conclusion "**Homeostasis does NOT restore equivalence**" is over-generalized.
  For the tested class — config-blind *multiplicative* firing-rate homeostasis toward a config-independent
  set-point — survival of a **relative** divergence is substantially **true by construction** (the authors
  themselves say multiplicative scaling "cannot wash out a RELATIVE divergence"). The genuinely empirical,
  non-tautological contribution is the hidden-parameter **channel** evidence. The claim must be scoped to
  "config-blind multiplicative firing-rate homeostasis," and should note that a second-moment /
  variance-sensitive controller is untested (and would in principle restore equivalence, but only by
  accessing the hidden channel that firing-rate homeostasis does not see).

Severity counts: **0 BLOCKER, 1 MAJOR, 4 MINOR, 0 verdict-changing.**

---

## Tests (actually run)

```
.venv/bin/python -m pytest tests/test_synsnn05.py tests/test_synsnn04.py -q
```
**Result: 29 passed** (15 SYNSNN05 + 14 SYNSNN04). The **SYNSNN04 regression is confirmed (14 passed)** —
the additive change to `exp_synsnn04.py` is genuinely default-preserving. The SYNSNN05 assertions are real
(committed-JSON contrasts + offline numeric safeguards: state-carry, config-independent operating point,
config-blind controller, deterministic-content channel removal), not tautological.

## Reproduction (deterministic SEED=0)

I imported the module and recomputed blocks with the committed seed scheme; the committed result file was
left untouched. **Every decisive number reproduced exactly.**

- **Held-out LTD, E=20, calcium** (independent from-scratch re-run, not read from JSON):
  `off z=7.42`, `scaling_slow z=9.05`, `fastrate z=4.26`; all `exceeds_floor=True`. Matches the doc
  (7.4 / 9.0 / 4.3) and the committed JSON byte-for-byte.
- **Variance-scaling (train, E=20):** Pearson r = **0.883 (off), 0.980 (slow), 0.971 (fast)** — matches
  doc (0.88 / 0.98 / 0.97).
- **Deterministic-content collapse:** stochastic cross 0.00817 (off) / 0.00572 (slow) → deterministic
  cross **0.0 exactly** (collapse_ratio 0.0) — matches "collapses to exactly 0.00000."
- **Train-protocol z erosion (off):** E=1 z=**3.58** (cross 0.0060, floor 0.0015) → E=5 z=2.23 →
  E=20 z=**0.13** (cross 0.0055, floor 0.0043) → E=50 z=**0.00** (cross 0.0047, floor 0.0034). Matches
  the doc's "3.6 → ~0" with a growing floor.
- **Degenerate configs:** all five have n·Pr = 1.5 (identical mean content); release variance
  n·Pr·(1−Pr) spans 0.375→1.485 (ratio **3.96×** ≈ "~4×"); n/Pr spans 2.67→15000 (~3.75 orders).
  Mean matched by construction; the hidden channel is the per-trial release variance. Confirmed.
- **SYNSNN04 code change** (commit 8383a7c, +10/−4 lines): each rule now reads
  `hp.get("w0"/"rho0", DEFAULT)` instead of the hard-coded default. With no override (SYNSNN04's own
  calls) behaviour is identical; the 14 passing SYNSNN04 tests confirm it. **Additive claim holds.**

---

## Adversarial assessment by focus area

### (3) Homeostasis fairness — is "does not restore equivalence" a fair test or pre-ordained?

**Partly pre-ordained for the tested class; honestly scoped in the caveats but over-generalized in the
headline (→ M1).** The controller is `efficacy ← efficacy·(1+β·(set_point − r_est))`, reading only the
scalar efficacy and targeting a config-independent operating point. Because it applies a **common
multiplicative factor** to every config (the rate it sees is config-independent in expectation), it can
shrink the *absolute* cross-config spread only by shrinking the whole signal — it cannot selectively null
the **relative** difference while preserving the mean. The experiment confirms exactly this: slow scaling
even *strengthens* the held-out separation (z 7.4→9.0), and strong gain (β=6) collapses the divergence
only by driving efficacy→0.078. So "the relative divergence survives multiplicative homeostasis" is close
to a structural property of this homeostasis class, which the authors **do disclose** ("Multiplicative
firing-rate homeostasis around the operating point cannot wash out a RELATIVE divergence").

Is config-blind the honest default? **Yes** — firing-rate homeostasis regulates the mean rate, not the
second moment; letting it see per-trial variance would mean handing it the hidden n/Pr channel, which is
not biological. So the *default* is fair. But a **plausible alternative homeostasis** — one whose
set-point depends on second moments, or a variance/noise-sensitive controller — **could** erase the
divergence, precisely because it would regulate on the hidden channel. That alternative is **not tested**,
and the unqualified bolded "**Homeostasis does NOT restore equivalence**" (repeated in headline, pivotal
answer, and decision-gate) reads as a claim about homeostasis *in general*. It must be scoped to
**config-blind multiplicative firing-rate homeostasis**, with an explicit note that (a) survival of the
relative divergence is partly structural for that class and (b) second-moment-sensitive homeostasis is
untested. The robust, non-tautological contribution is the **channel** evidence (variance-scaling r;
deterministic collapse), which stands on its own.

### (4) Training-floor-growth diagnosis — sound, or explaining away the negative?

**SOUND.** The diagnosis attributes the training-protocol z→0 to the matched-state **floor growing**, not
to the divergence vanishing. Numerically: across E∈{1,5,20,50} the cross magnitude stays **~0.005–0.007
(flat / slightly declining)** while the floor grows **0.0015→0.0043 (~2.9×)**. If the divergence were
vanishing, the cross would fall toward 0; it does not. The growth mechanism (identical-parameter
pseudo-configs accumulate seed-specific drift over epochs) is mechanistically real. This is **not**
explaining-away: the cross is seed-stable, the deterministic-content probe collapses it to 0, and the
variance-scaling r is high and stable across modes — three independent seed-stable reads that a
vanishing-divergence story would not produce. **Caveat (ties to M2):** the companion claim that the
held-out LTD read is "clean/decisive" leans on an LTD floor (0.0015) that is itself a single K_NULL=5
draw sitting 2–3× below the train floor at the same E=20. The diagnosis is honest, but the *decisiveness*
of the held-out read is only as strong as that under-propagated floor estimate.

### (5) Saturation + strong-homeostasis collapse — reported as limitations, not buried?

**Yes, straight.** The additive timing/release rules saturate under prolongation (pair/triplet → meanEff
1.000, release → 0.000, `saturated_to_bound=True`, `release_rule_prolonged_status="saturated_to_bound"`),
flagged in RESULT 1, the verdict, and "does NOT establish." The strength sweep reports the strong-gain
collapse (β=6 → cross 0.0009, efficacy 0.078; β=12 destabilizes) and states no gain cleanly restores
equivalence while preserving learning. Both are first-class negatives. (Scope nit → m1: the sweep is run
only on the *train* protocol and only the fast-rate form, where even β=0 does not exceed the floor at
E=20, so it measures magnitude shrinkage, not loss of a strict separation, and cannot speak to the
decisive held-out LTD separation.)

### (6) Honesty boundary + citations

**Respected.** in-silico≠biological, conditional-on-tested-rules, negatives-preserved, Neuralink=secondary
hypothesis are all stated and honored. The three homeostasis citations are **real and correctly
attributed**: Turrigiano, Leslie, Desai, Rutherford & Nelson 1998 *Nature* (10.1038/36103); Turrigiano
2008 *Cell* "The Self-Tuning Neuron" (10.1016/j.cell.2008.10.008); Zenke, Hennequin & Gerstner 2013 *PLoS
Comput Biol* "…Needs Homeostasis with a Fast Rate Detector" (10.1371/journal.pcbi.1003330). The modeled
controllers are recognizable reductions of these rule *forms*; constants are illustrative, not fitted
(stated). Over-generalization to "homeostasis never matters" is avoided in the caveats (though the headline
over-reaches, M1).

---

## Findings

### M1 (MAJOR) — "Homeostasis does NOT restore equivalence" over-generalizes a result that is partly structural for the tested homeostasis class
- The survival of a **relative** divergence under config-blind **multiplicative** firing-rate homeostasis
  is substantially true by construction (a common multiplicative factor preserves relative spread; it can
  only shrink the absolute spread by shrinking the whole signal — confirmed: strong β collapses divergence
  only via efficacy→0). The authors disclose this in RESULT 1 but then state the conclusion unqualified.
- The genuinely empirical contribution is the hidden-parameter **channel** (variance-scaling r=0.88–0.98;
  deterministic collapse to 0), not the relative-divergence survival per se.
- **Impact:** does not change the verdict (channel evidence stands; scoping exists in caveats), but the
  most-quoted sentence should not read as a claim about homeostasis in general.
- **Recommendation:** everywhere the bolded "Homeostasis does NOT restore equivalence" appears, scope it
  to "config-blind multiplicative firing-rate homeostasis"; add one sentence that a second-moment /
  variance-sensitive controller is untested and could in principle restore equivalence (by regulating on
  the hidden channel that firing-rate homeostasis does not access). **Non-blocking.**

### M2 (MINOR — methodological; robustness threat directly tested and refuted) — the decisive floor uses K_NULL=5 and the bootstrap does not propagate null-config sampling variance
- `divergence_block` builds the floor from **K_NULL=5** identical-parameter pseudo-configs; `boot_spread`
  resamples **seeds (columns) within those fixed 5 configs**, so the reported `noise_floor_CI` / z reflect
  seed noise but **not** the variance across which 5 null-seed-offsets were drawn — the dominant source
  (train floor 0.0043 vs LTD floor 0.0015 at identical E=20, which the authors themselves flag as
  "K_NULL=5 … is itself noisy").
- **Direct test (I recomputed the held-out LTD calcium blocks at K_NULL=20, a 4× larger null sample):**
  `off cross=0.0105 floor=0.0022 z=13.97 exceeds=True` (crossCIlo 0.0086 > floorCIhi 0.0044);
  `fastrate cross=0.0088 floor=0.0022 z=10.24 exceeds=True` (crossCIlo 0.0071 > floorCIhi 0.0044). The
  fast-rate separation — the most exposed at K_NULL=5 (z=4.26) — does **not** flip; its z **increases**
  (its K_NULL=5 floor 0.0031 was on the high side; the 20-config floor settles to 0.0022). So the
  under-propagated K_NULL=5 floor does **not** threaten the conclusion.
- **Impact:** the methodological point stands (floor CI understates uncertainty), but the robustness
  *threat* is refuted by direct test. **Downgraded from MAJOR to MINOR.**
- **Recommendation:** for publication-grade rigor, build the decisive held-out floor from K_NULL≥20 and/or
  bootstrap over null-config draws; report the (stronger) z. **Non-blocking.**

### m1 (MINOR) — strength sweep is train-protocol-only and cannot bear on the decisive held-out separation
- The sweep (RESULT 4) uses only the train protocol and only the fast-rate form. On train at E=20 even
  β=0 does not exceed the floor (cross 0.0055 = floor 0.0055), so the sweep measures `divergence_cross`
  **magnitude** shrinkage, not loss of a strict separation. The JSON boolean
  `collapse_regime_also_preserves_learning=True` is therefore semantically misleading (True only because
  no train row exceeds the floor, not because homeostasis collapsed a real separation). The doc **prose**
  interprets it correctly (magnitude only). **Recommendation:** label the sweep as a magnitude map on the
  train protocol; if a collapse claim about the decisive separation is wanted, run the sweep on held-out
  LTD. **Non-blocking.**

### m2 (MINOR) — "survives … out to 50×" is under-supported; the only E=50 evidence (train) does not strictly exceed the floor
- The decisive held-out LTD separation is shown only at **E=20**. The only E=50 numbers are on the
  **train** protocol, where calcium does NOT strictly exceed the floor under any mode (off z=1.57, slow
  1.56, fast 1.75, all `exceeds_floor=False`). No held-out LTD block was computed at E=50. **Recommendation:**
  qualify "out to 50×" to the horizon *swept*, and state that E=50 was train-protocol only (does not
  strictly exceed the floor — consistent with the floor-growth caveat), or add a held-out E=50 block.
  **Non-blocking.**

### m3 (MINOR) — config-independent operating-point set-point is the most survival-favorable anchoring (disclosed)
- Anchoring the homeostatic set-point to the equivalent synapse's own operating point hands homeostasis
  the "correct" target; the authors argue any other anchor is "a measurement artifact." Defensible and
  disclosed, but the robustness is partly a consequence of this modeling choice. Supportive note, not
  refuting. **Non-blocking.**

---

## Bottom line

"**Divergence survives homeostasis + prolonged learning, hidden-parameter-driven**" **STANDS**, scoped to
**config-blind multiplicative firing-rate homeostasis** on the **held-out LTD E=20** read plus the
seed-stable channel evidence. The **training-floor-growth diagnosis is sound** — a growing matched-state
floor, not a vanishing divergence — and the decisive separation **survives a direct 4× floor-sample
stress-test** (K_NULL=20: off z=14.0, fast-rate z=10.2). One MAJOR correction remains (M1: scope the
"homeostasis does not restore equivalence" headline to the tested multiplicative class and foreground the
non-tautological channel result); the K_NULL=5 floor hardening (M2) is downgraded to MINOR after the
direct test. Honesty boundaries and citations are in order.

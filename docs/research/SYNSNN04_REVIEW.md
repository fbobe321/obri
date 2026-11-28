# EXP-SYNSNN04 — Adversarial Independent Review

**Reviewer:** OBRI Adversarial Independent Reviewer (did NOT run the experiment; did NOT edit experiment/result/tests/scoreboard).
**Date:** 2026-11-19 · **Under review:** commit `2592495` · Files: `experiments/EXP-SYNSNN04/{exp_synsnn04.py,result_synsnn04.json}`, `tests/test_synsnn04.py`, `docs/research/SYNSNN04_RESULTS.md`.
**SYNSNN03 lesson applied:** a study claiming a result is "hidden-parameter-driven, not a modeling artifact" must not itself overstate that.

---

## TOP-LINE VERDICT: PASS — conditional divergence STANDS, genuinely hidden-parameter-driven within its honestly-stated (Ca/release-sensitive, nonlinear-regime) scope.

- **0 BLOCKER, 1 MAJOR, 3 MINOR.** No defect changes the verdict.
- The headline — *functional (mean+STP) equivalence does NOT guarantee adaptive equivalence, but ONLY under plasticity rules that read per-trial release/Ca AND operating in their nonlinear regime* — is **reproduced, correctly uncertainty-quantified, and honestly scoped as a conditional**. It does **not** over-generalize to "functional≠adaptive universally."
- The "hidden-parameter-driven, not a modeling artifact" claim is **independently corroborated**: when I surgically remove the per-trial content-variance channel (clamp pre-Ca to mean content), the divergence collapses to the noise floor (ratio 6.86 → 1.13). The divergence genuinely tracks the hidden n×Pr signature (per-trial release variance), not an arbitrary numerical knob.
- The MAJOR is a **framing/robustness-strength caveat**, not a falsehood: the "×floor" ratio (headline "4–7×") is a signal-to-noise ratio that is **seed-count-dependent** (floor shrinks ~1/√S while the true effect is stable), and the "persists across the nonlinear regime" sub-claim rests on the softer ratio≥2× criterion at only 60 sweep seeds (strict CI separation holds for just 3/9 nonlinear settings). The PRIMARY exceeds-floor claim (train + held-out LTD, both Ca families, strict bootstrap-CI separation, z≈9–15 at S=160) is rock-solid and, importantly, gets STRONGER with more seeds.

---

## 1. Tests — ACTUAL RESULT: 14 passed

`.venv/bin/python -m pytest tests/test_synsnn04.py -q` → **14 passed**. The tests include real numeric safeguards (amplitude-blindness of pair-STDP vs content-sensitivity of the calcium rule; monotone variance at fixed mean) plus committed-result assertions (floor present, ≥3 families, ≥2 held-out protocols, bootstrap CIs, honesty labels). No trivially-true or tautological assertions dominate; the Ca-vs-timing contrast is asserted on the committed JSON.

## 2. Reproduction of core numbers — ALL REPRODUCED EXACTLY

Re-derived by importing the module and recomputing the divergence blocks with the committed per-(rule,protocol) seed scheme (no re-run of `main()`, committed result left untouched):

| quantity | committed | reproduced |
|---|---|---|
| functional mean-spread vs max MC-SE | 0.00440 / 0.01157 (ratio 0.38 ≪ 3) | ✓ identical |
| calcium train: cross / floor / ratio / z | 0.008013 / 0.001168 / 6.86 / 9.42 | ✓ identical |
| release train: cross / ratio | 0.005718 / 4.76 | ✓ identical |
| pair & triplet STDP train | 0.000 (exactly at floor) | ✓ identical |
| Pearson r(efficacy, content-var): Ca / release | 0.9472 / 0.9911 | ✓ identical |

Deterministic (SEED=0) and reproducible. Baseline functional equivalence is legitimate (mean spread 2.6× BELOW the MC SE; PPR spread 0.0047; the hidden per-trial CV rises 0.68→0.98 monotonically — the configs are genuinely degenerate-but-different).

## 3. Noise floor — LEGITIMATE; "exceeds floor" is HONEST

- Floor = the identical middle config run through K_NULL=5 independent seed-streams; the correct matched-state null for "cross-config spread from finite-sample MC noise."
- "Exceeds floor" = bootstrap-CI of divergence lies **entirely above** the floor CI (`cross_lo > null_hi`). Verified for calcium train (CI [0.00673,0.00951] vs floor [0.00074,0.00326]) and both LTD blocks.
- **Floor is NOT understated.** I checked the heteroscedasticity worry directly: per-config MC-SE of the efficacy mean is nearly uniform (0.00146–0.00180) **despite** content variance spanning 0.375–1.485 — the bounded/saturating efficacy readout decouples its SE from content variance. The across-config mean spread (std 0.008; n2=0.2645 sits ~4 SE below the cluster at ~0.28) is a genuine MEAN separation, ~5× the per-config SE, not heteroscedastic noise. The floor taken at the middle config is representative.

## 4. KEY ADVERSARIAL QUESTION — is "hidden-parameter-driven" robust, or does it secretly depend on nonlinear-regime parameter placement?

**Answer: it genuinely depends on BOTH (a) configs differing in release variance AND (b) a nonlinear Ca/release rule in its threshold-sensitive regime — and the authors state exactly this conditional.**

- **Hidden-param driver, independently confirmed.** I monkey-patched the calcium rule to feed it the per-trial MEAN content (killing the per-trial variance channel that is the n×Pr signature). Divergence collapsed: cross 0.008→0.0048, floor 0.0043, **ratio 6.86→1.13, exceeds=False**. So the divergence is carried by the per-trial content-variance channel — the hidden parameter's signature — not by an arbitrary numerical artifact. This is strong, independent support for the central claim.
- **Nonlinear-regime dependence is real and disclosed.** The θp×C_pre sweep shows divergence growing monotonically as θp enters the Ca-distribution tail and shrinking to the floor in the near-linear regime (θp=1.4: ratios 1.1–1.2, all below floor). The doc (RESULT 3, decision-gate SCOPE, pivotal-cell answer) repeatedly states the claim is CONDITIONAL on the rule being release/Ca-sensitive **and operating in its nonlinear regime**. No universal "functional≠adaptive" overclaim is made.
- **Generic nonlinear×variance vs specifically-n/Pr:** the honest reading is that divergence is a property of (nonlinear plasticity reading per-trial released content) × (configs differing in per-trial release variance). Because at fixed mean the per-trial variance is a deterministic function of n×Pr, "efficacy scales with content variance" IS the hidden n/Pr signature. The clamp test above shows the two are the same channel here. This is honestly characterized by the authors as a "mechanistic variance-driven effect."
- **Structural-assumption note (MINOR):** the load-bearing assumption is that the pre-synaptic Ca jump scales with the ACTUAL released quantal content (`C_pre·content/Q`), an addition on top of standard Graupner&Brunel 2012 (fixed C_pre). The divergence is contingent on this coupling (the clamp test confirms). It is biologically defensible (glutamate→NMDA/AMPA Ca scales with vesicle content) and the doc frames it as "the mechanistic reason divergence COULD be real" with the in-silico≠biological caveat, so it is honestly scoped as a conditional — but the reviewer flags that the COUPLING itself (not merely the constants) is the assumption under which the result holds.
- **Content-gated-timing control (ratio 2.8, below floor) is a fair demonstration.** Letting content modulate the amplitude-blind pair-STDP update leaks only a tiny sensitivity (absolute divergence 1.2e-5, three orders below the Ca rule's 0.008; exceeds=False). It fairly shows the divergence is not merely "any content coupling." It is a weak gate (modulates only the small depression term under the LTP protocol), so it is a lower bound on leakage, but the authors' modest claim ("can leak some sensitivity but does not reproduce the robust divergence") is supported.

## 5. Generalization honesty — theta-burst washout is reported as a limit, not buried

The RESULTS table and headline explicitly state theta-burst washes out (calcium ratio 1.9 / release 0.40, both at/below floor) due to burst saturation, "an honest limit on generalization, reported as such." Held-out generalization is correctly characterized as PARTIAL: LTD generalizes for both families; high-rate for the release rule only (z=3.7); theta-burst for neither. The doc does not overstate generalization. Negatives are first-class.

## 6. Honesty boundary & citations

- All four honesty boundaries are stated AND respected: in-silico≠biological; no-divergence-under-timing-rules ≠ parameters-irrelevant (scoped to "tested rules/conditions"); failure-to-diverge≠irrelevant; Neuralink = explicitly a secondary hypothesis needing biological validation. No biological, memory, or authentic-weight claim is made.
- **All six plasticity/grounding citations are real, canonical published works with correct DOIs:** Bi&Poo 1998 J.Neurosci (10.1523/jneurosci.18-24-10464.1998); Pfister&Gerstner 2006 J.Neurosci (10.1523/jneurosci.1425-06.2006); Graupner&Brunel 2012 PNAS (10.1073/pnas.1109359109); Costa&Froemke 2015 eLife (10.7554/elife.09457); Tsodyks&Markram 1997 PNAS (10.1073/pnas.94.2.719); Branco&Staras 2009 Nat.Rev.Neurosci (10.1038/nrn2634). None fabricated. The implementations are recognizable reductions of the cited rule FORMS (with the content→Ca coupling of §4 as the experiment-specific addition).

---

## Findings by severity

### BLOCKER — none.

### MAJOR (1)
**M1 — The "×floor" ratio is seed-count-dependent, and the "persists across the nonlinear regime" robustness sub-claim rests on a softer, S-dependent criterion.** The true effect (divergence_cross ≈ 0.008 for calcium train) is stable across seed counts, but the noise floor shrinks ~1/√S, so the ratio inflates with S: I measured ratio 2.84 (S=40) → 5.19 (S=80) → 6.86 (S=160) → 7.23 (S=320), with `exceeds_floor` flipping False→True between S=40 and S=80. The headline "4–7×" is therefore an SNR at the chosen S=160, not a scale-invariant effect size. In the θp×C_pre sweep (S_SWEEP=60), strict bootstrap-CI separation holds for only **3/9** nonlinear settings; the "persists" criterion used by the decision gate is the softer **ratio≥2× (78%)**, which is also S-dependent. **This does NOT undermine the conclusion** — the primary exceeds-floor claim (train+LTD, both Ca families, strict CI, z≈9–15 at S=160) is robust and gets *stronger* with more seeds, and the z-score (which grows with √S as expected for a genuine nonzero effect) is reported alongside the ratio. Recommendation (not blocking): foreground z/CI-separation and the stable `divergence_cross` as the effect size; present "×floor" explicitly as an S-dependent SNR; note the 3/9 strict-CI count for the nonlinear sweep next to the 78% ratio≥2× figure.

### MINOR (3)
**m1 — Calcium scaling is not strictly monotonic; "monotonic" slightly overstated for the Ca rule.** Calcium config means are 0.2645 / 0.2772 / **0.2851** / 0.2799 / 0.2825 (n15 highest, n50/n150 slightly lower) because content variance saturates across the top configs (1.35→1.485). Spearman ρ vs log(n/Pr) is only **0.70** for calcium (Pearson r=0.947 is driven mainly by n2 being the clear low point). The release rule IS essentially monotonic (ρ=1.0). Recommend wording "increases with content variance then saturates" for the Ca rule rather than "monotonically."

**m2 — The content→Ca structural coupling (not just constants) is the load-bearing assumption.** See §4. Honestly scoped as conditional, but worth making explicit that standard Graupner&Brunel 2012 has a fixed C_pre; the divergence requires the added assumption that Ca reads per-trial released content. The clamp test confirms this coupling is necessary and that it carries the hidden-parameter signature (supportive, not refuting).

**m3 — Content-gated-timing probe is a weak (lower-bound) gate.** It modulates only the depression term and only via content/(M0·Q) under an LTP protocol, so its near-floor result (ratio 2.8, exceeds=False) is a conservative demonstration. The authors' modest claim is supported, but a stronger gating form was not tested; the "does not by itself reproduce divergence" conclusion should be read as "under this additive-STDP gating form."

---

## Corrections required before the result is cited downstream
None are blocking. Recommended (all non-blocking wording/robustness-reporting): (M1) present the effect size as `divergence_cross` + z/CI and label "×floor" as an S-dependent SNR, and report the 3/9 strict-CI count beside the 78% ratio≥2× for the nonlinear sweep; (m1) soften "monotonic" to "increases-then-saturates" for the calcium family (Spearman 0.70). The scientific conclusion — conditional, hidden-parameter(variance)-driven adaptive divergence under Ca/release-sensitive rules in their nonlinear regime, with pure-timing rules at the floor — stands as written and is honestly scoped.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

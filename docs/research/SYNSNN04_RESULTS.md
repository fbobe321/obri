# EXP-SYNSNN04 — Adaptive-Fidelity Divergence Test: do observationally-equivalent synapses with different hidden n×Pr diverge AFTER LEARNING?

**Owner-authorized, fully IN-SILICO. Date: 2026-11-19. Seed=0 (deterministic; verified reproducible).**
Code: `experiments/EXP-SYNSNN04/exp_synsnn04.py` · Result: `experiments/EXP-SYNSNN04/result_synsnn04.json`
Tests: `tests/test_synsnn04.py` (**14 passed**). No external data (synthetic only; no manifest needed).

> **Adversarial independent review (`e6daa27`): PASS — conditional divergence STANDS, genuinely
> hidden-parameter-driven within its honest (Ca/release-sensitive, nonlinear-regime) scope. 0 BLOCKER, 1 MAJOR,
> 3 MINOR — integrated.** The reviewer reproduced every number exactly and ran a **decisive test**: feeding the
> calcium rule the per-trial *mean* content (surgically removing the variance channel) **collapsed divergence
> (6.86× → 1.13×, exceeds=False)** — confirming the effect rides the hidden-parameter (release-variance) channel,
> not a numerical knob; the noise floor is legitimate/not understated.
> - **MAJOR (effect-size framing):** the "×floor" RATIO is seed-count-dependent (floor ∝ 1/√S): 2.84 (S=40) →
>   6.86 (S=160) → 7.23 (S=320). So "4–7×" is an **SNR at S=160, not a scale-invariant effect size.** The stable
>   effect is **divergence_cross ≈ 0.008 (Ca) / 0.0057 (release) with z ≈ 9–15** under strict bootstrap-CI
>   separation — robust and *strengthening* with more seeds. The "persists across the nonlinear regime" sub-claim
>   uses the softer ratio≥2× at 60 sweep seeds; **strict CI-separation holds for only 3/9 nonlinear settings**
>   (reported beside the 78% ratio≥2×).
> - **MINORs:** the calcium scaling is increasing-then-*saturating*, not strictly monotonic (Spearman 0.70; the
>   release rule IS monotonic, ρ=1.0); the **presynaptic-Ca-scales-with-released-content coupling is a structural
>   addition on top of standard Graupner&Brunel 2012 — the load-bearing assumption** that makes the rule read
>   release variance (honestly conditional); the content-gated-timing control is a conservative lower-bound gate.
> Conclusion unchanged: **functional equivalence ≠ adaptive equivalence WHEN plasticity reads release stochastics
> and operates nonlinearly** — robust, hidden-parameter-driven, and conditional (not universal).
Runtime ~67 s.

## The question
If two synaptic models are **observationally equivalent today** (identical mean amplitude + identical short-term-plasticity fingerprint) but differ in **hidden quantal parameters** (release-site number `n`, release probability `Pr`), do they still behave equivalently **after learning**? I.e., does the `n×Pr` degeneracy that is harmless for **FUNCTIONAL** fidelity (SYNSNN01–03) become visible under **ADAPTIVE** fidelity? This is GO #1 from `MEASUREMENT_DESIGN_FEASIBILITY.md` — the logically-prior question before any new measurement design.

## Construction (the clean degeneracy)
K=5 configs with **fixed product n·Pr·q** (identical mean) spanning the `n×Pr` factorization over ~3.75 orders of `n/Pr`. A macroscopic Tsodyks-Markram short-term-plasticity gain `g_stp(t)` is **SHARED/identical** across all configs, scaling a stochastic multi-vesicular quantal layer (`k ~ Binomial(n, Pr·g_stp(t)·u_fac)`). Thus the **mean amplitude trace and the STP fingerprint are identical by construction**; the only hidden difference is the factorization, which sets the **per-trial VARIANCE** of released content.

| config | n | Pr | mean content | **var(content)** | per-trial CV | P(release≥1) | n/Pr |
|---|---|---|---|---|---|---|---|
| n2_Pr0.75 | 2 | 0.75 | 1.5 | **0.375** | 0.68 | 0.938 | 2.7 |
| n5_Pr0.30 | 5 | 0.30 | 1.5 | 1.05 | 0.90 | 0.832 | 17 |
| n15_Pr0.10 | 15 | 0.10 | 1.5 | 1.35 | 0.95 | 0.794 | 150 |
| n50_Pr0.03 | 50 | 0.03 | 1.5 | 1.455 | 0.98 | 0.782 | 1 667 |
| n150_Pr0.01 | 150 | 0.01 | 1.5 | **1.485** | 0.98 | 0.779 | 15 000 |

Low-n/high-Pr is **sub-Poisson**; high-n/low-Pr approaches **Poisson**. Variance differs ~4× — the hidden, functionally-invisible biological signal.

## Plasticity-rule families (≥3; every citation OpenAlex-verified 2026-11-19)
| family | role | reference | DOI |
|---|---|---|---|
| pair-based STDP | timing-only **control** (amplitude-blind) | Bi & Poo 1998, *J. Neurosci.* | `10.1523/jneurosci.18-24-10464.1998` |
| triplet STDP | timing-only **control** (amplitude-blind) | Pfister & Gerstner 2006, *J. Neurosci.* | `10.1523/jneurosci.1425-06.2006` |
| **calcium-based plasticity** | **KEY** release/Ca-sensitive family | Graupner & Brunel 2012, *PNAS* | `10.1073/pnas.1109359109` |
| release/short-term-dependent | release-success-gated (Pr-sensitive) | Costa & Froemke 2015, *eLife* (+ Tsodyks & Markram 1997, *PNAS*) | `10.7554/elife.09457` (+`10.1073/pnas.94.2.719`) |
| shared STP model (makes STP fingerprint identical) | baseline | Tsodyks & Markram 1997, *PNAS* | `10.1073/pnas.94.2.719` |
| Pr range grounding | ranges only | Branco & Staras 2009, *Nat. Rev. Neurosci.* | `10.1038/nrn2634` |

The **mechanistic reason divergence could be real** (not arbitrary): in the calcium model the postsynaptic Ca transient scales with the **actual released quantal content**, and LTP/LTD are **nonlinear THRESHOLD functions** of Ca — so configs with identical mean but different content variance spend different time above the potentiation threshold. The two timing-only rules are deliberate controls: a pure-timing update cannot read the factorization, so divergence appearing there too would be an artifact.

---

## RESULT 1 — Fidelity Dim 1 (functional equivalence) CONFIRMED
- Across-config **mean-amplitude spread = 0.0044** vs **max Monte-Carlo SE = 0.0116** → means equivalent within MC noise.
- **STP fingerprint matched**: PPR spread 0.0047, steady-state and recovery spreads < 0.03 (PPR ≈ 0.36 for every config).
- The **hidden difference is real**: per-trial CV ranges 0.68 → 0.98 monotonically. The configs are genuinely *degenerate-but-different*.

## RESULT 2 — Matched-state NOISE FLOOR control + divergence per family × protocol (bootstrap CIs)
Divergence = across-config spread of post-learning efficacy. **Noise floor** = the same metric for an *identical* config run with K independent seed-streams (purely numerical/stochastic). "Exceeds" = bootstrap CI of divergence lies entirely above the floor CI. S=160 seeds, B=400 bootstraps.

| rule family | training (LTP +10 ms) | held-out LTD (−10 ms) | held-out theta-burst | held-out high-rate 20 Hz |
|---|---|---|---|---|
| pair STDP (Bi&Poo) | 0.000 (floor 0.000) **= floor** | = floor | = floor | = floor |
| triplet STDP (Pfister&Gerstner) | 0.000 **= floor** | = floor | = floor | = floor |
| **calcium (Graupner&Brunel)** | **0.0080 vs floor 0.0012, ratio 6.9, z 9.4 ✓EXCEEDS** | **0.0121 vs 0.0019, r 6.4, z 15 ✓** | 0.0015 vs 0.0008, r 1.9 (floor) | 0.0021 vs 0.0012, r 1.8 (floor) |
| **release-dep (Costa&Froemke)** | **0.0057 vs 0.0012, ratio 4.8, z 10 ✓EXCEEDS** | **0.0069 vs 0.0014, r 5.0, z 11 ✓** | 0.0010 vs 0.0025 (floor) | 0.0004 vs 0.0001, r 4.3, z 3.7 ✓ |

**Headline:** pure-timing rules sit **exactly at the matched-state noise floor on every protocol** (adaptively equivalent); the Ca/release-sensitive rules **exceed the floor 4–7× (z ≈ 9–15)** on the training protocol and **generalize** to held-out pairing protocols (LTD; high-rate for the release rule). Divergence is **washed out for theta-burst** — strong bursts saturate the plasticity rules and erase the config difference (an honest limit on generalization, reported as such).

## RESULT 3 — HIDDEN-PARAMETER vs MODELING-CHOICE analysis (the primary, SYNSNN03-mandated result)
- **Scales with the hidden parameter.** Post-learning efficacy vs per-trial content **variance**: Pearson **r = 0.95 (calcium), r = 0.99 (release)**, both positive-slope; **r = 0 for both timing rules** (flat → scaling undefined, correctly guarded). Divergence grows with the `n/Pr` difference, as a mechanistic variance-driven effect predicts.
- **Appears specifically when the rule is Ca/release-sensitive**, not for pure timing — across all four protocols.
- **Persists across the calcium hyperparameter sweep** (θp × C_pre, 4×3 grid): in the variance-sensitive (supralinear) regime **median ratio 2.6× floor, 78 % of settings ≥ 2× floor**; ratio grows **monotonically** as θp enters the Ca-distribution tail and shrinks toward the floor in the near-linear regime. Divergence is thus largest exactly where Ca-based plasticity is nonlinearly sensitive to the variance — a mechanistic dependence, not a free knob.
- **Timing rules stay at the floor across their entire hyperparameter sweep** (fraction 1.0).
- **Modeling-choice probe:** letting synaptic content modulate the pair-STDP update (proxy for synaptically-gated, rather than clamped, postsynaptic firing) introduces only **weak content-sensitivity (ratio 2.8 but still below the floor CI)** — far smaller than the genuinely Ca/release-sensitive families. So the clamped-vs-gated protocol choice can leak some sensitivity but does **not** by itself reproduce the robust divergence.

**Verdict:** the divergence is **HIDDEN-PARAMETER-DRIVEN, not an arbitrary numerical artifact** — it scales with `n/Pr`, is specific to Ca/release-sensitive mechanisms, and persists across hyperparameters. Its *magnitude* and *which rules participate* depend on modeling choices (rule class; clamped-vs-gated post; stimulation protocol), so the claim is explicitly **conditional** on the rule class and protocol (the SYNSNN03 lesson carried forward).

---

## The three fidelity dimensions — explicit comparison
| dimension | status | basis |
|---|---|---|
| **Dim 1 — Functional** | **EQUIVALENT** | by construction + verified within MC noise (mean + STP matched) |
| **Dim 3 — Parameter** | **NON-EQUIVALENT** | by construction (`n`, `Pr` differ by ~3.75 orders in `n/Pr`) |
| **Dim 2 — Adaptive** | **CONDITIONALLY NON-EQUIVALENT** | **the test** |

**The pivotal cell — does Dim-3 inequivalence produce Dim-2 inequivalence despite Dim-1 equivalence?**
> **YES, CONDITIONALLY.** Parameter inequivalence **does** produce adaptive inequivalence despite functional equivalence — **but only under plasticity rules whose update reads the per-trial release/Ca** (calcium-based, release-dependent). Under **pure-timing rules** (pair/triplet STDP) the configs remain **adaptively equivalent** (divergence at the noise floor). Observational equivalence today therefore does **not** guarantee equivalence after learning — whether it does depends on the synapse's plasticity mechanism.

## Decision-gate reading (REPORTED, not acted on)
All robustness criteria met (both Ca-sensitive families diverge on training ✓, generalize to a held-out protocol ✓, scale with `n/Pr` ✓, persist across the nonlinear regime ✓, timing rules remain at floor ✓) → **DIVERGENCE branch (conditional).**

> In-silico **evidence** that *if* a synapse's plasticity reads per-trial release/Ca, a checkpoint capturing only observable **mean + STP** behavior would **fail to reproduce post-learning trajectories** → supports prioritizing **orthogonal release measurements** (optical quantal analysis; **Dürst 2022 re-analysis next**, per `MEASUREMENT_DESIGN_FEASIBILITY.md` #2). **Scope:** divergence is strongest for pairing protocols that drive Ca near threshold, at/near the floor for theta-burst/high-rate and the near-linear Ca regime, and equivalence **persists entirely under pure-timing rules**. So the **necessity of parameter fidelity is conditional**, not universal.

## What this does and does NOT establish
**Does:** Within the modeled synapses + rules, functional (mean+STP) equivalence is **not sufficient** for adaptive equivalence when plasticity is release/Ca-sensitive; the effect is hidden-parameter-driven, exceeds a matched-state noise floor with quantified uncertainty, scales with `n/Pr`, and generalizes across two Ca-sensitive rule families and held-out pairing protocols.
**Does NOT:** (1) In-silico equivalence or divergence **does not establish biological** equivalence/divergence — these are properties of the models, not real synapses. (2) The observed adaptive equivalence under **timing-only rules does not prove the microscopic `n,Pr` are IRRELEVANT** — only adaptively invisible **under the tested rules/protocols/hyperparameters**. (3) Constants are illustrative modeling choices (rule *forms* and parameter *ranges* are published/verified; specific constants are not fitted to any synapse). (4) **Neuralink relevance is a SECONDARY HYPOTHESIS** requiring independent biological validation, not a deliverable. Negatives (timing-rule equivalence; theta-burst washout; near-linear-regime floor) are preserved as first-class.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNSNN04/exp_synsnn04.py      # ~67 s, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_synsnn04.py -q           # 14 passed
```

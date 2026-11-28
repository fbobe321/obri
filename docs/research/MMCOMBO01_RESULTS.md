# EXP-MMCOMBO01 — Measurement-Combination Identifiability of synaptic RELEASE STATISTICS, with CALIBRATED uncertainty, on REAL data

**OBRI, owner-authorized GO (2026-11-20). Seed=0 (deterministic). REAL-DATA-FIRST, bounded.**
Code: `experiments/EXP-MMCOMBO01/exp_mmcombo01.py` · Result: `experiments/EXP-MMCOMBO01/result_mmcombo01.json`
Tests: `tests/test_mmcombo01.py` (**10 passed**) · Runtime ~56 s.
> **Adversarial review: STANDS-WITH-MODIFICATIONS.** Reproduced byte-for-byte; data-clean, non-circular, no biological-recovery overclaim. **One MAJOR fixed:** the Allen single-modality baseline was a zero-width-CI artifact (reported 0.00); the single arm now resamples apples-to-apples with the multi arm → **fair Allen comparison 0.58→0.75** (was 0.00→0.75). Direction unchanged (combining helps); Allen magnitude corrected. Dürst 0.19→0.81 was already fair and is the clean primary headline. MINORs preserved below.
Data (NOT committed; `.research_data/` gitignored): Dürst 2022 optical (Zenodo `10.5281/zenodo.6997651`, CC-BY-4.0); Allen SynPhys `synphys_r2.1_small.sqlite` (Campagnola et al. 2022, `10.1126/science.abj5861`).

## Question
Does **combining** independent measurement types improve identification of synaptic **release statistics** (per-trial release variance / n / Pr — the variables SYNSNN05 flagged as relevant to adaptive fidelity) **on REAL data, with CALIBRATED uncertainty (coverage)** — not headline R²?

---

## STEP 0 — COEXISTENCE AUDIT (done first; the owner's hard constraint)
A measurement combination is real-data-supported **only where the modalities genuinely COEXIST on the SAME biological connection.** Measurements from different synapses are never combined as ground truth for one synapse.

| Combination | Dataset | Coexist per synapse? | Unit | n units |
|---|---|---|---|---|
| optical trial-to-trial variance **+ within-synapse [Ca²⁺] sweep** (2 Pr states) | Dürst 2022 (Schaffer-collateral boutons, per-trial iGluSnFR, 1 vs 4 mM Ca) | **YES** | same bouton | 27 |
| electrical trial-to-trial variance **+ STP** (multiple Pr states) | Allen SynPhys (cortical pairs; pulse-amp mean/std/n per STP state) | **YES** | same pair | 745 (≥3 usable STP states, noise-corrected V>0) |
| **optical + electrical + STP + Ca on the SAME individual synapse** | — | **NO — does not exist in open data** | — | — |

**The explicit missing measurement:** no open dataset co-registers the optical and the electrical+STP channels on one synapse. Dürst boutons (mouse hippocampal CA3→CA1 Schaffer-collateral, optical) are **different synapses** from Allen pairs (mouse/human cortex, electrical patch). Merging them as if one synapse is exactly the cross-synapse error STEP 0 forbids — so the full cross-modal combination is addressed **only** by the clearly-labeled synthetic feasibility analysis (STEP 2), never presented as real.

**Honest orthogonality caveat:** within each dataset the two combined channels are not fully independent in their *noise* (optical variance + Ca-sweep share the iGluSnFR readout; electrical variance + STP share the postsynaptic recording). The combination is orthogonal in the **Pr-lever** (Ca or STP modulates release probability), not in the measurement noise.

---

## STEP 1 — REAL-DATA single-modality vs multimodal (identical protocol within each dataset)
**Common inference:** the binomial variance-mean relation (MPFA), `V = q·M − M²/n`. A lever that modulates per-vesicle Pr at ~fixed (n, q) moves (mean M, release-variance V) along the **same** parabola. The lever is **Ca** (Dürst, optical) or **STP** (Allen, electrical).
- **Single-modality** = ONE state → `{M,V}` is one point → **n is NOT identified** (every n admits a fitting (q, Pr)); a single state can only extrapolate under a constant-CV assumption (Pr fixed).
- **Multimodal** = variance + the Pr-lever (≥2 states) → parabola → (q, 1/n) with a CI.

Prioritizing **calibration over R²**, two metrics: (1) CI width on the release statistic **n**; (2) **coverage** of the 95% prediction interval for a **held-out** biological observation (held-out trials / held-out STP state).

### Dürst (optical), same 27 boutons — held-out TRIALS (50/50 per condition)
| | n identified? | median n-CI width | held-out **4 mM-state** coverage | both-condition coverage |
|---|---|---|---|---|
| **single** (optical variance, 1 mM only) | **NO — UNBOUNDED** | — (degenerate) | **0.19** | 0.32 |
| **multimodal** (optical variance + Ca-sweep, 2 Pr states) | **YES** | **6.5** | **0.81** | 0.82 |

Adding the 2nd Pr state (Ca-sweep) turns the degenerate single `{M,V}` point into a 2-point parabola with a **finite n CI**, and lifts held-out 4 mM-state release-variance coverage from **0.19 → 0.81** (nominal 0.95). The single-state constant-CV extrapolation is **confidently wrong** (narrow interval, misses) — the SYNSNN03 overconfidence signature. (A physical finite n was obtained for 8/27 boutons — consistent with DURST01's 7/27 physical 2-point MPFA; median inferred n̂≈1.8. Absolute n stays weakly constrained; the *identifiability* gain is real.)

### Allen (electrical), same 745 pairs — leave-one-STP-state-out
| | n identified? | median n-CI width | held-out-state coverage |
|---|---|---|---|
| **single** (electrical variance, resting state only) | **NO — UNBOUNDED** | — (degenerate for n) | **0.58** |
| **multimodal** (electrical variance + STP, multiple Pr states) | **YES** | **43.5** | **0.75** |

STP depresses/facilitates the mean amplitude → multiple Pr states on the same pair → a finite n CI where resting-only is **degenerate for n**, and held-out-STP-state coverage rises from **0.58 → 0.75** (over 2611 pair×state cells). The wide n-CI (median width 43.5) says n is **finite but poorly pinned in absolute terms** from the electrical amplitude domain — honest, and consistent with DURST01's finding that amplitude-domain n leans on orthogonal spatial information.

> **Review correction (adversarial review, `STANDS-WITH-MODIFICATIONS`):** an earlier version reported the Allen single arm as **0.00** coverage. That was a **zero-width-CI artifact** — the single arm used un-resampled point estimates while the multi arm bootstrap-resampled, so the baselines were not apples-to-apples. **Fixed:** the single arm now resamples its reference state with the *identical* parametric bootstrap the multi arm uses (matching the Dürst single arm). The **fair** Allen comparison is **0.58 → 0.75** (≈+0.16 gain), not 0.00 → 0.75. The direction is unchanged (combining still helps), but the Allen *magnitude* is far smaller than first reported. **The Dürst 0.19 → 0.81 result was already fairly resampled and is the clean, primary headline.** Two things are now cleanly separated for Allen: a single Pr state **cannot identify n** (unbounded, true), yet constant-CV extrapolation **still partially predicts held-out variance** (0.58) — so the multimodal benefit is a *coverage improvement*, not rescue from worthlessness.

**Both datasets, the robust real-data result:** combining modalities **reduces release-statistic uncertainty** (n unbounded → finite n CI) **and improves calibrated coverage** of a held-out biological observation (Dürst 0.19→0.81; Allen 0.58→0.75). **Preserved negative / nuance:** neither combined channel reaches nominal 0.95 coverage (Dürst 0.81, Allen 0.75) — residual **model mismatch** (non-binomial/correlated release, quantal variability, sensor/recording noise, and — for Allen — re-analysis from summary mean/std/n rather than per-trial raw) keeps the binomial combination somewhat mis-calibrated. Combining helps; it does not fully resolve the release statistics. The Allen coverage *gain* is modest (+0.16); the identifiability gain (n unbounded → finite) is the more robust Allen contribution.

**Measured vs inferred (no circularity).** MEASURED: per-state mean amplitude M, trial-to-trial noise-corrected release-variance V, noise level, CV (Dürst from per-trial iGluSnFR arrays; Allen from per-STP-state pulse-amp mean/std/n). INFERRED: n, q, per-state Pr (binomial parabola). CIs are calibrated **against held-out MEASURED observations**, never against a model's own parameters. The Dürst authors' binomial N/pves/q and the Allen ML release model (`ml_n_release_sites`, `ml_base_release_probability`) are **model fits of the same data** — used as cross-reference only (our multimodal n̂ vs Allen ML n: Spearman(log) ≈ 0.46, model-vs-model consistency) and in **no** coverage/CI metric. **No biological parameter recovery is claimed.** This is the SYNSNN02 circularity lesson applied.

---

## STEP 2 — the UNAVAILABLE combination + CLEARLY-LABELED synthetic feasibility
The full cross-modal combination (optical + electrical + STP + Ca on ONE synapse) does **not** exist in open data (STEP 0). It is **not faked** by merging datasets. Instead, a **SIMULATION / FEASIBILITY ONLY** analysis (SYNSNN03 discipline: mismatched generative/inference):
- **Generative truth (mismatched):** correlated / non-binomial release (trial-shared lognormal gain, ρ=0.25) + quantal-size variability (CV=0.35) + measurement noise.
- **Inference (fixed, deliberately wrong):** standard binomial variance-mean parabola (independent release).
- **Channels:** electrical+STP (3 depression states, SNR≈5) vs electrical+STP **+ optical** (2 extra higher-SNR Ca-sweep states, SNR≈12) on the SAME synthetic synapse.

| channel (200 synthetic synapses) | held-out coverage | median prediction-interval width |
|---|---|---|
| electrical + STP only | 0.57 | 1.19 |
| electrical + STP + optical | 0.68 | 0.98 |

Adding the optical channel **raises coverage (0.57→0.68) and narrows the interval** — a feasibility signal that an optical channel on the same synapse would help. **But under model mismatch neither reaches 0.95** — combining channels does not by itself guarantee calibration. **This is simulation about an experiment worth running, not evidence about any real synapse.**

---

## GO / MODIFY / NO-GO — which measurements are worth pursuing EXPERIMENTALLY
- **GO — a within-synapse Pr-lever on the variance channel is the high-value, real-data-validated move.** On real data, adding a 2nd+ Pr state (Ca-sweep optically; STP electrically) is the difference between an **unidentified** release statistic (n unbounded) and a **finite, partially-calibrated** one, improving held-out coverage (0.19→0.81 Dürst; 0.58→0.75 Allen — fair baselines). Experimentally: protocols that sweep Pr within a synapse (Ca titration / multi-frequency STP) while recording trial-to-trial variance.
- **GO (highest-value NEW measurement) — co-register optical + electrical+STP on the SAME synapse.** This is the explicit missing combination; the synthetic feasibility shows an added optical channel improves coverage even under mismatch. Worth pursuing experimentally (paired optical+electrical on one connection).
- **MODIFY — do not expect calibration from amplitude/variance alone.** Residual sub-nominal coverage on both real datasets says the binomial-variance combination remains model-mismatched; pursue an **orthogonal n channel** (spatial super-resolution of release sites, DURST01) alongside the Pr-lever, and report calibration, not R².
- **NO-GO — merging different synapses' modalities as one synapse** (the cross-synapse error), and any **biological parameter-recovery claim** from these re-analyses.

## Honesty / limitations (preserved)
Re-analysis grade (Dürst figure-level per-trial arrays; Allen small-tier summary mean/std/n — not per-trial raw). In-silico ≠ biological; the synthetic feasibility is labeled simulation throughout. The two within-dataset channels share measurement noise (orthogonal in the Pr-lever only). Absolute n stays weakly constrained (wide CIs); the robust claim is **uncertainty reduction (unbounded→finite) + improved-but-imperfect coverage**, with model mismatch keeping coverage below nominal — reported straight. Model fits (authors' / Allen ML) are cross-reference, never ground truth. No memory/identity/upload claim; Neuralink relevance is a hypothesis.

**Adversarial-review MINORs (preserved, honest):** (1) "n UNBOUNDED" is a correct *identifiability* statement (a single Pr state cannot pin n), not a computed CI width; the multimodal "finite" n CI is computed over bootstrap replicates truncated to `0<n<200`, so "finite" is partly by truncation — the doc already caveats that absolute n is weakly pinned (wide width). (2) The STEP 2 synthetic optical channel also carries more trials / higher SNR than the electrical+STP channel, so its 0.57→0.68 gain conflates "modality" with "more/better data" — acceptable for a *labeled feasibility* signal, not real evidence. These do not change the conclusion; recorded so the result is not over-read.

## Reproduce
```
.venv/bin/python experiments/EXP-MMCOMBO01/exp_mmcombo01.py      # ~56 s, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_mmcombo01.py -q            # 10 passed
```
Data is read from `.research_data/durst/` and `.research_data/synphys/` (gitignored); **never committed**.

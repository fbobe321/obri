# EXP-CKPT-MIN01 — Minimum sufficient checkpoint of a synapse: the smallest representation meeting FUNCTIONAL + ADAPTIVE fidelity, PER plasticity family

**Owner-authorized, fully IN-SILICO. Date: 2026-11-19. Seed=0 (deterministic; reproducible). Runtime ~14 s.**
Code: `experiments/EXP-CKPT-MIN01/exp_ckptmin01.py` · Result: `experiments/EXP-CKPT-MIN01/result_ckptmin01.json`
> **Adversarial review (`1d78398`): STANDS — 0 BLOCKER, 1 MAJOR (scoping), 3 MINOR, integrated.** 12/12 tests
> reproduced byte-identical; the variance-blind "feed the mean" construction confirmed **FAIR** (honest
> operationalization of "checkpoint lacks (n,Pr)"; under convex-threshold plasticity the mean-fed restore is
> Jensen-biased while C2 regenerates matched Binomial variance; means match within 5%, only variance differs).
> **MAJOR correction — the minimum is REGIME-conditional, NOT merely family-conditional:** the C2 requirement for
> calcium is at CA_HP θp=1.8 (SYNSNN04's *maximally variance-sensitive supralinear* regime). Per SYNSNN04's θp
> sweep, the variance-sensitivity grows with θp and **vanishes in the near-linear regime — where mean+STP (C1)
> suffices for adaptive fidelity even under calcium plasticity.** So the conditioning variable is the rule's
> **nonlinear variance-sensitivity**, not family membership: **C2 is required WHEN plasticity reads per-trial
> release variance nonlinearly (supralinear-Ca / release-dependent); a near-linear or saturating regime reverts
> the minimum to C1.** "Family-conditional" must NOT be read as "any calcium synapse needs C2." MINORs: "held-out"
> = distinct eval protocols (nothing is fit); the adaptive baseline=C1 makes "C1 fails" near-definitional but the
> err≫floor + CI-separation are substantive. C2's ~1.0 recovery = in-silico sufficiency under the assumed
> Binomial model, not biological sufficiency.

Tests: `tests/test_ckptmin01.py` (**12 passed**). No external data (synthetic only). Reuses the checkpoint
machinery of **EXP-SYNSNN01** (STEP 2 Tsodyks–Markram checkpoint/restore/reset) and the adaptive-fidelity
plasticity-rule families + stochastic quantal release of **EXP-SYNSNN04** (imported directly).

## The question (Workstream-2 centerpiece — "minimum sufficient state")
What is the **SMALLEST** checkpoint representation of a synapse that meets predefined **FUNCTIONAL** and
**ADAPTIVE** fidelity criteria — **within each plasticity-rule family**? We compare checkpoints carrying
strictly increasing information:

| rep | content | checkpoint bytes |
|---|---|---|
| **C0** | mean synaptic strength only | 35 |
| **C1** | + short-term-plasticity params `{U, τ_rec, τ_fac}` | 80 |
| **C2** | + release statistics `{n, Pr}` (per-trial release VARIANCE channel) | 124 |
| **C3** | + transient dynamic state `{u, x STP resources, c Ca transient}` | 198 |
| **C4** | + plasticity-rule learned state `{ρ efficacy / w weight}` | 222 |

Each rep is a **strict superset** of the previous; all serialize to JSON and **round-trip exactly**; the
checkpoint byte size grows strictly C0 < C1 < C2 < C3 < C4 (the literal "smaller checkpoint").

## Design (criteria FROZEN before running)
A **ground-truth synapse** with KNOWN FULL STATE (mean strength normalized to 1; TM STP U=0.5, τ_rec=200,
τ_fac=50 ms; release `n=5, Pr=0.30` → per-trial CV≈0.90; reused from SYNSNN04). For each rep C0–C4: SERIALIZE
the subset, RESTORE into a fresh synapse (unrestored variables at reset/default), and evaluate on **HELD-OUT**
stimulation histories (distinct from any tuning protocol):

- **FUNCTIONAL fidelity** — reproduce IMMEDIATE responses (seed-averaged mean EPSP-amplitude trace; per-trial
  release noise is real biology present in the ground truth too, so it is NOT penalized). Two sub-tests:
  **(A) fingerprint** (probe train from rest, tests STP params; reset control = C0) and **(B) immediate
  continuation** (probe delivered right after a burn-in checkpoint, tests the transient dynamic state; reset
  control = **C2** — exactly SYNSNN01's restored-vs-reset control).
- **ADAPTIVE fidelity** — reproduce the POST-LEARNING trajectory (final plasticity efficacy) under each
  family. **(A) fresh learning** (checkpoint at quiescent baseline, run a held-out LTP/LTD pairing from
  scratch; reset control = **C1**, the best variance-BLIND functionally-matched reconstruction) and
  **(B) mid-learning continuation** (checkpoint PARTWAY through learning; reset control = C3).

**Controls:** reset control + matched-state **noise floor** (ground truth re-estimated with independent seed
streams); S=160 seeds; **bootstrap 95% CIs** (B=400) on every recovery number; **all** families tested
(the minimum is family-conditional — SYNSNN03/04 lesson). The variance-blind restoration (< C2) feeds the
deterministic **mean** content; C2+ draws the **correct** `Binomial(n, Pr·gain)` variance — exactly the
"feed the mean" manipulation SYNSNN04 used to isolate the release-variance channel.

### PREDECLARED pass thresholds (frozen before running; not tuned to the result)
A rep PASSES a criterion iff it recovers **≥ 0.80** of the reset→full error span
`R_C = (err_reset − err_C)/(err_reset − err_C4)` **and** the bootstrap recovery CI-low ≥ 0.50. **Degeneracy
guard:** if the reset error is already within 3× the noise floor of full fidelity, the span is ~0 → the
criterion is **state-independent** and is satisfied at the smallest rep C0 (this is how amplitude-blind timing
rules read out for adaptive fidelity).

---

## RESULT 1 — FUNCTIONAL fidelity (rule-INDEPENDENT; a property of the synapse's input→output map)
Mean-response nRMSE per rep (held-out probes):

| criterion (reset control) | C0 | C1 | C2 | C3 | C4 | **smallest passing** |
|---|---|---|---|---|---|---|
| **fingerprint** (reset C0) | 2.398 | **0.000** | 0.084 | 0.096 | 0.129 | **C1** |
| **immediate continuation** (reset C2) | 9.648 | 2.954 | 2.822 | **0.286** | 0.287 | **C3** |

- **The STP fingerprint is recovered at C1** (mean + STP params). **Adding release statistics (C2) gives NO
  functional-mean gain** — `n, Pr` are degenerate for the mean response (the SYNSNN01/04 finding), here a
  **preserved NEGATIVE**: C1→C2 does not reduce functional error below the floor.
- **The immediate continuation additionally needs the transient dynamic state (C3).** A rest-state restore
  (C1/C2) badly misses the first post-checkpoint responses (nRMSE ≈ 2.8); restoring `u, x` (C3) collapses it
  to the floor — reproducing SYNSNN01 STEP-2's restored-vs-reset gap on a held-out continuation.

## RESULT 2 — ADAPTIVE fidelity, PER family (the family-conditional centerpiece)
Final post-learning efficacy and recovery (held-out LTD-timing pairing; **identical conclusion on the train
LTP protocol**). Reset/baseline = **C1** (best variance-blind, functionally-matched). Noise floor ≈ 0.0013.

**Calcium (Graupner & Brunel 2012)** — GT mean efficacy 0.204:

| rep | mean efficacy | recovery (95% CI) | passes |
|---|---|---|---|
| C0 (mean only) | 0.148 | −0.35 (−0.41, −0.32) | **FAIL** |
| C1 (+STP, variance-blind) | 0.162 | 0.00 (baseline) | **FAIL** |
| **C2 (+release stats)** | 0.206 | **1.01 (0.93, 1.10)** | **PASS** |
| C3 (+dynamic state) | 0.206 | 0.99 | PASS |
| C4 (+plasticity state) | 0.206 | 1.00 | PASS |

**Release-dependent (Costa & Froemke 2015)** — GT mean efficacy 0.607: C0 and C1 both FAIL (recovery 0.0;
the variance-blind success probability is always 1, so STP shape cannot help), **C2 PASSES (recovery 1.0,
CI-separated)**. Smallest passing = **C2**.

**Timing (pair & triplet STDP)** — the update is **amplitude-blind**, so the variance-blind reconstruction
already achieves full adaptive fidelity (`state_independent = True` on every protocol). Learning is
**independent of the restored synaptic state**; adaptive fidelity is trivially satisfied at **C0**.

> **Headline (the SYNSNN04 expectation, tested straight and CONFIRMED):** under **Ca/release-sensitive**
> plasticity, **mean-only (C0) and even +STP (C1) FAIL adaptive fidelity** — they omit the per-trial release
> VARIANCE that drives the nonlinear (threshold / release-success) learning — while **+release-stats (C2)
> recovers it** (CI-separated). Under **pure-timing** rules release stats are adaptively unnecessary.

## RESULT 3 — mid-learning continuation ⇒ the learned efficacy is a separate (C4) requirement
Checkpointing PARTWAY through a calcium-rule learning protocol and continuing, |efficacy − uninterrupted|:

| restore | err vs uninterrupted |
|---|---|
| C2 (no plasticity state) | 0.099 |
| C3 (fast dynamic only, ρ reset to baseline) | 0.099 |
| **C4 (learned efficacy ρ restored)** | **1.1e-5** |

A mid-learning checkpoint **requires the learned efficacy ρ (C4)**: restoring it reproduces the uninterrupted
trajectory, while restoring only the fast dynamic state (C3) loses all learning accumulated before the
checkpoint. The fast Ca transient `c` decays in ~20 ms and is nearly irrelevant to the continuation — the
**slow learned variable** is what must be stored.

---

## MINIMUM SUFFICIENT CHECKPOINT — per plasticity family
Smallest rep passing BOTH the primary functional (fingerprint) and primary adaptive (fresh held-out learning)
criteria:

| family | functional-min | adaptive-min | **minimum sufficient checkpoint** |
|---|---|---|---|
| pair STDP (timing) | C1 | C0 (variance-independent) | **C1** = mean + STP |
| triplet STDP (timing) | C1 | C0 (variance-independent) | **C1** = mean + STP |
| **calcium (Graupner&Brunel)** | C1 | **C2** | **C2** = mean + STP + **release stats** |
| **release-dependent (Costa&Froemke)** | C1 | **C2** | **C2** = mean + STP + **release stats** |

- **The minimum is FAMILY-CONDITIONAL:** **C1** for amplitude-blind timing rules; **C2** for Ca/release-
  sensitive rules. The **functional** minimum is family-independent (C1); the family-conditionality lives
  **entirely in the adaptive requirement**.
- **Stricter criteria raise the minimum:** immediate-CONTINUATION functional fidelity additionally needs the
  dynamic state (**C3**); a MID-LEARNING checkpoint additionally needs the learned efficacy (**C4**). So the
  full minimum for the *complete* job (continuation + mid-learning) is C3/C4; for the primary
  fingerprint + fresh-learning criteria it is C1 (timing) / C2 (Ca/release).

## Uncertainty
Every recovery number carries a bootstrap 95% CI over S=160 seeds (B=400). The decisive passes/fails are
CI-separated: calcium C2 recovery 1.01 [0.93, 1.10] (PASS) vs C1 at the baseline (FAIL); continuation C3
recovery 1.0 [0.91, 1.0] (PASS) vs C2 at 0.0 (FAIL). The adaptive noise floor (~0.0013) is far below the
C0/C1 variance-blind errors under Ca/release (~0.04–0.06), so the failures are real, not stochastic.

## What this does and does NOT establish (honesty)
- **Fully IN-SILICO model/estimator behavior.** A checkpoint of a MODEL synapse is **NOT recovered real
  biology**; in-silico sufficiency does not establish biological sufficiency. **[in-silico ≠ biological]**
- **The "minimum sufficient checkpoint" is WITHIN the tested models, rule families, protocols, and the
  specific ground-truth synapse — NOT universal.** It is **family-conditional** (SYNSNN03/04 lesson): C1 for
  amplitude-blind timing rules, C2 for Ca/release-sensitive rules.
- **Negatives preserved:** release statistics (C2) give **no functional-mean gain** (`n, Pr` degenerate for
  the mean response); the transient dynamic STP state (C3) gives **no fresh-adaptive gain** (it washes out
  over learning); timing rules need **no** release info for adaptive fidelity (a timing-rule "pass" reflects
  state-INDEPENDENCE of the amplitude-blind update, not captured information). If one additionally demands
  trial-to-trial VARIANCE fidelity of the response (not just the mean), release stats (C2) would also be
  functionally required — reported straight.
- Pass thresholds (0.80 recovery of the reset→full span, with bootstrap CIs) were **PREDECLARED and FROZEN**
  before running. Plasticity-rule forms and parameter ranges are the published, OpenAlex-verified families
  reused from SYNSNN04; specific constants are illustrative. **No memory, identity, authentic weight, or
  recovered biology is claimed** — a mechanism/engineering checkpoint of a measured-form model synapse only.

## Reproduce
```
.venv/bin/python experiments/EXP-CKPT-MIN01/exp_ckptmin01.py     # ~14 s, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_ckptmin01.py -q            # 12 passed
```

# EXP-SYNSNN05 — Homeostasis + Prolonged-Learning Robustness of the SYNSNN04 Adaptive-Fidelity Divergence

**Owner-authorized, fully IN-SILICO. Date: 2026-11-19. Seed=0 (deterministic).**
Code: `experiments/EXP-SYNSNN05/exp_synsnn05.py` · Result: `experiments/EXP-SYNSNN05/result_synsnn05.json`
> **Adversarial review (`cc22478`): STANDS (PASS) — 0 BLOCKER, 1 MAJOR (framing), 4 MINOR, integrated.** 29 tests
> (15 + SYNSNN04 regression 14) reproduced byte-identical; the reviewer's **K_NULL=20 stress-test STRENGTHENED**
> the separation (held-out LTD calcium z 7.4→14.0 off, 4.3→10.2 fast — still strictly exceeds floor). The
> training-floor-growth diagnosis is **sound, not explaining-away a negative** (cross stays flat ~0.005–0.007
> while the floor triples; a vanishing divergence would drive cross→0). **MAJOR (scope):** the headline
> "homeostasis does not restore equivalence" over-generalizes — scope it to **config-blind MULTIPLICATIVE
> firing-rate homeostasis** (which *structurally* preserves a relative divergence and can only erase it by killing
> the whole signal). A **variance/second-moment-sensitive controller could restore equivalence (by accessing the
> hidden channel) and is UNTESTED here.** The genuinely empirical, non-tautological contribution to foreground is
> the **hidden-parameter channel** result (efficacy scales with per-trial release variance r=0.88/0.98/0.97;
> deterministic-content collapse to exactly 0). MINORs: do NOT claim "survives out to 50×" (only train-protocol
> E=50 exists, which does not exceed floor); the strength sweep is train-protocol-only; the config-independent
> set-point is the most survival-favorable anchoring (disclosed). Conclusion unchanged within scope.

Tests: `tests/test_synsnn05.py`. **REUSES** `experiments/EXP-SYNSNN04/exp_synsnn04.py` (degenerate configs + release
machinery + all four plasticity rules) — not rebuilt. The only change to SYNSNN04 was **additive and
default-preserving**: each rule now accepts an optional initial-state override (`hp["w0"]` / `hp["rho0"]`) so a
caller can **carry synaptic state across epochs**. SYNSNN04 never passes these → its results + 14 tests are
byte-identical (re-verified: 14 passed). No external data (synthetic only). Runtime ~39 min.

## The question
SYNSNN04 found **conditional adaptive divergence**: observationally-equivalent synapses (identical mean + STP
fingerprint, different hidden `n×Pr` → different per-trial **release variance**) diverge after learning **only** under
calcium/release-sensitive plasticity, in its nonlinear regime. Does this survive **(a) homeostasis** (synaptic
scaling / firing-rate homeostasis) and **(b) prolonged learning** (many more epochs)? **Key hypothesis tested
honestly: homeostasis may RESTORE equivalence** (renormalizing activity could wash out the variance-driven
divergence). A rigorous "homeostasis erases it" negative would be fully valuable.

## Design (reuses SYNSNN04; adds homeostasis + prolongation)
- **Degenerate configs (reused):** K=5 configs, fixed `n·Pr·q` (identical mean + shared Tsodyks–Markram STP →
  identical fingerprint), differing only in the `n×Pr` factorization → per-trial release **variance differs ~4×**
  (the hidden, functionally-invisible signal). Verified: across-config mean spread **0.0044** < max MC SE **0.0116**;
  PPR spread **0.0047** — functionally equivalent (Dim 1).
- **Prolonged learning:** each epoch is one protocol pass carrying the synaptic state. Primary horizon **E=20**
  (20× SYNSNN04's single pass); longer horizon **E=50**; horizon trajectory **E∈{1,5,20,50}** (E=1 ≈ SYNSNN04).
- **Homeostasis (config-BLIND; every citation Crossref-verified 2026-11-19):** activity proxy = synaptic efficacy
  (postsynaptic drive = efficacy × mean delivered content, and mean delivered content is identical across configs by
  construction → activity depends only on learned efficacy, never on `n/Pr`). Controller:
  `r_est ← r_est + (activity−r_est)/τ ; efficacy ← efficacy·(1+β·(set_point−r_est))`, clip. **Set-point = the
  config-INDEPENDENT operating point** (efficacy under *expected* release at the same horizon) — so homeostasis
  stabilizes around the operating point without ever encoding `n/Pr`. Modes:
  - `off` (control)
  - `scaling_slow_Turrigiano` — slow multiplicative synaptic scaling (β=0.08, τ=20 epochs). Turrigiano, Leslie &
    Desai 1998 *Nature* `10.1038/36103`; Turrigiano 2008 *Cell* `10.1016/j.cell.2008.10.008`.
  - `fastrate_ZenkeGerstner` — fast rate detector (β=0.30, τ=1 epoch). Zenke, Hennequin & Gerstner 2013 *PLoS
    Comput Biol* `10.1371/journal.pcbi.1003330`.
- **Controls / honesty:** matched-state noise floor under the **same** prolonged+homeostasis pipeline; multiple
  families; held-out protocols; bootstrap seed CIs; homeostasis strength sweep (β: 0→12); effect size as
  **divergence_cross + z + CI** (NOT the seed-dependent ×floor ratio alone, per the SYNSNN03/04 lesson);
  hidden-parameter-vs-artifact check. S=80 main seeds, 400 bootstraps, K_NULL=5.

---

## RESULT 1 — the divergence SURVIVES prolonged learning + homeostasis (held-out LTD, the clean generalization test)
On the **held-out LTD** pairing protocol at the prolonged horizon **E=20**, the calcium divergence **strictly
exceeds the matched-state noise floor under every mode** (bootstrap-CI separation):

| mode | divergence_cross | noise floor | z vs floor | exceeds floor |
|---|---|---|---|---|
| `off` (no homeostasis) | 0.0105 | 0.0015 | **7.4** | ✅ |
| `scaling_slow` (Turrigiano) | 0.0118 | 0.0022 | **9.0** | ✅ |
| `fastrate` (Zenke–Gerstner) | 0.0088 | 0.0031 | **4.3** | ✅ |

**Homeostasis does NOT restore equivalence** — slow synaptic scaling even *strengthens* the separation (z 7.4 → 9.0).
Multiplicative firing-rate homeostasis around the operating point **cannot wash out a RELATIVE divergence** (it
scales relative differences). The additive timing/release rules are controls: they **saturate** under prolongation
(pair/triplet → ceiling 1.0; release → 0.0) and sit at the floor (cross=0) — reported as a limitation, not as
"erased divergence."

## RESULT 2 — the hidden-parameter CHANNEL is intact under homeostasis (robust, seed-stable measures)
- **Scales with release variance.** Post-learning calcium efficacy vs per-trial content variance (E=20, train):
  Pearson **r = 0.88 (off), 0.98 (slow scaling), 0.97 (fast rate)** — positive-slope under **all** modes. Timing
  rules: undefined/flat (correctly guarded).
- **Collapses under config-independent content.** Feeding the deterministic *expected* content (variance channel
  removed) drives the across-config spread to **exactly 0.00000** (both `off` and `scaling`), vs ~0.008 stochastic —
  confirming the divergence rides the hidden release-variance channel, not a numerical artifact.
- Homeostasis retains **70–74%** of the train-protocol divergence magnitude (cross 0.0082 → 0.0057 / 0.0060).

## RESULT 3 — HONEST CAVEAT: on the TRAINING protocol, strict separation weakens with prolongation (floor growth)
Horizon trajectory, calcium, **training** protocol, `off` (z = divergence separation from the matched-state floor):

| E (epochs) | divergence_cross | noise floor | z vs floor | mean efficacy |
|---|---|---|---|---|
| 1 (≈SYNSNN04) | 0.0060 | 0.0015 | **3.6** | 0.278 |
| 5 | 0.0071 | 0.0028 | 2.2 | 0.146 |
| 20 | 0.0055 | 0.0043 | 0.1 | 0.147 |
| 50 | 0.0047 | 0.0034 | 0.0 | 0.147 |

The **cross-config magnitude is roughly stable** (~0.005–0.007), but the **matched-state noise floor GROWS** as
independent seed-streams drift apart over many epochs, so the z-separation on the *training* protocol decays to ~0 by
E=20–50 at this seed budget. This is the SYNSNN03/04 lesson in action: the ×floor ratio / strict `exceeds_floor` is
**seed- and horizon-sensitive** (the K_NULL=5 floor estimate is itself noisy — e.g. the train floor came out 0.0034
here vs ~0.0015 on LTD). The **held-out LTD generalization (Result 1) is the clean, decisive read**; the
variance-scaling and deterministic-collapse (Result 2) are seed-stable. **Net:** homeostasis does not erase the
divergence; prolonged *stochastic* learning erodes its training-protocol detectability above a growing floor while its
variance-driven structure persists and generalizes.

## RESULT 4 — homeostasis strength sweep (fast detector, β: 0→12, around the operating-point set-point)
Divergence magnitude is largely preserved at weak–moderate gain and **shrinks only as strong homeostasis drives the
efficacy toward zero** (β=6 → cross 0.0009, mean efficacy 0.078; β=12 destabilizes). No tested gain produces a clean
"restore equivalence while preserving learning" regime — strong homeostasis erases the divergence only by abolishing
the learned signal (and bordering instability). Reported straight.

---

## The three fidelity dimensions (carried from SYNSNN04)
| dimension | status | basis |
|---|---|---|
| **Dim 1 — Functional** | EQUIVALENT | mean + STP matched within MC noise (verified) |
| **Dim 3 — Parameter** | NON-EQUIVALENT | by construction (`n`,`Pr` differ ~3.75 orders in `n/Pr`) |
| **Dim 2 — Adaptive** | **CONDITIONALLY NON-EQUIVALENT, robust to homeostasis + prolongation** | the test |

**Pivotal answer:** Under Ca/release-sensitive plasticity, functional (mean+STP) equivalence is **not** sufficient for
adaptive equivalence — and this remains true **under biologically-motivated homeostasis and prolonged learning**. On a
held-out protocol the prolonged divergence strictly exceeds the matched-state floor under no homeostasis, slow
synaptic scaling, and a fast rate detector; the effect stays hidden-parameter-driven (scales with release variance;
collapses under config-independent content). **Homeostasis does NOT restore equivalence.**

## Decision-gate reading (REPORTED, not acted on)
Homeostasis does **not** rescue functional-only fidelity when plasticity is Ca-sensitive → **strengthens** the
SYNSNN04 motivation for orthogonal release measurements. Scope is explicitly **conditional** on the tested rules,
protocols, homeostasis forms, hyperparameters and seed budget; the training-protocol detectability caveat and the
additive-rule saturation are preserved as first-class negatives.

## What this does and does NOT establish
**Does:** Within the modeled synapses + rules, the SYNSNN04 variance-driven divergence **survives** prolonged learning
and both biological homeostasis families on a held-out protocol; homeostasis does not restore equivalence; the effect
is hidden-parameter-driven (variance-scaling r~0.9–0.98; deterministic-content collapse to 0).
**Does NOT:** (1) In-silico ≠ biological — these are properties of the models, not real synapses. (2) "Divergence
persists / is erased" is **conditional** on the tested plasticity families, homeostasis forms, protocols,
hyperparameters and seed budget; failure to erase ≠ homeostasis irrelevant, and erasing ≠ parameters irrelevant. (3)
Strong fine-tuned homeostasis **does** collapse the divergence (by abolishing the learned signal) — reported straight.
(4) Neuralink relevance is a **secondary hypothesis** requiring independent biological validation, not a deliverable.
Negatives (train-protocol detectability decay, additive-rule saturation, high-rate washout) preserved.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNSNN05/exp_synsnn05.py        # ~39 min, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_synsnn05.py -q
```

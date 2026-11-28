# EXP-PL08 — Does the plasticity rule reproduce Handler 2019's TIMING-dependent SIGN?

**Date:** 2026-11-13 · **PRD:** v2.1 §6/§9/§13 (P0) · **Milestone:** M8 ·
**Evidence level:** `synthetic_validation`; **biological e3 = `not_evaluable`**
(Handler 2019 is **plot-only / on-request**, audit 12b151c → **summary-level, not
raw-trace-validated**). **No human→fly transfer.** `torch.set_num_threads(1)`.

> **The honest question (anti-circularity central).** Does the **existing** plasticity
> machinery in `projectv/circuits/plastic_synapse.py` (reused **READ-ONLY**) produce a
> **timing-dependent SIGN** flip matching **Handler et al. 2019** (Cell 178:60–75; PMID
> 31230716) — a plasticity-sign-vs-(odor→DA delay) curve that **changes sign across the
> timing window**, with forward (odor→DA) and reverse (DA→odor) pairings giving **opposing**
> signs — **WITHOUT encoding Handler's result**? This attacks PL03's main limitation head-on:
> in PL03 the sign was **ENCODED** (set by a receptor hook / Ca-magnitude), **not PREDICTED**.
> PL08 tests the **orthogonal** axis: whether the SIGN **emerges from the odor↔DA relative
> TIMING**.

## Biology targeted (SUMMARY-QUALIFIED)
Handler 2019: the relative timing between odor (KC activity) and dopamine sets the **sign** of
plasticity; learned associations **reverse** under altered timing; **two DA-receptor pathways
(DopR1 → depression, DopR2 → potentiation)** underlie the opposing forms. Raw imaging is **not
public** (audit 12b151c); only the **qualitative shape** — the sign-flip location and the
forward/reverse **reversal** — is the target. **No per-delay-point fitting** is used for any
positive claim.

## Method (single KC→MBON synapse; delay sweep)
A single synapse (`w0=1`, bouton scale 1) driven by a brief **odor** (KC) pulse and a brief
**dopamine** pulse offset by `delay` (onset-to-onset). **`delay>0` = odor BEFORE DA (forward
odor→DA); `delay<0` = DA BEFORE odor (reverse DA→odor).** The observable is the **sign +
magnitude of the net gain change** `g−1`. Sweep `delay ∈ [−12, +12]`. Runtime ≈ 0.35 s.
Mechanisms, all built **only** from the existing module:

1. **`magnitude_dependent`** — the v2.1 three-factor candidate; sign set by the **local Ca-proxy
   magnitude vs θ** + receptor hook (`θ=6.0`, width `4.8` at this synapse). **No timing→sign
   term.** Tested in two odor regimes (brief; strong-sustained).
2. **`stdp`** — the module's spike-timing variant; sign set by **pre/post relative timing**. DA
   is mapped to the **instructive post channel** (a **stated representational choice** — STDP's
   native post is MBON activity) so odor↔DA timing drives the STDP kernel.
3. **`two_pathway`** — **DopR1-depression** (`three_factor`, receptor hook `rec=+1`) +
   **DopR2-potentiation** (`three_factor`, `rec=−1`), summed, with **different eligibility time
   constants** (`τ_pot=4`, `τ_dep=12`; the two receptors' "distinct temporal sensitivities").
   The sign-vs-delay **shape** is then an **emergent** consequence of differential decay, not
   written per point.

## Results — sign-vs-delay curve per mechanism

| mechanism (regime) | reverse side (DA→odor, Δ<0) | forward side (odor→DA, Δ>0) | sign flip vs delay | **Handler reversal across zero** |
|---|---|---|:--:|:--:|
| `magnitude_dependent` (brief odor) | **0** (no eligibility) | **+** only (constant) | no | **NO** |
| `magnitude_dependent` (strong odor) | **0** | **+** then **−** (flip at Δ≈+2/+3) | yes* | **NO** |
| `stdp` (DA→post mapping) | **−** (all) | **+** (all) | yes (flip at Δ≈0→1) | **YES** |
| `two_pathway` (τ_pot<τ_dep) | **0** | **+** then **−** (flip at Δ≈+1/+2) | yes | **NO** |

Representative `dg` (net `g−1`): `stdp` Δ=−2 → **−0.031**, Δ=+2 → **+0.028** (clean reversal).
`two_pathway` Δ=0 → +0.050, Δ=+2 → −0.027, Δ=−2 → **0** (reverse side silent).
`magnitude_dependent` (strong) Δ=+2 → +0.205, Δ=+6 → −0.976, Δ=−2 → **0**.
Full curves + probes in `experiments/EXP-PL08/results_pl08.json`.

\*The strong-odor "flip" is a **Ca-magnitude-crossing-θ artifact**: the Ca proxy starts above θ
(depression) and **decays through θ** as the delay grows (→ potentiation). It is a **magnitude**
effect produced by Ca decay, **not** a timing→sign mechanism — and it is still **zero** on the
reverse side.

## Encoded-vs-predicted split (explicit, as PL03)

- **`magnitude_dependent` — NO timing→sign (the identified GAP).** Its sign is set by Ca
  magnitude vs θ (+ receptor hook), **orthogonal to timing**. For positive delays it can show a
  sign change **only** as a Ca-magnitude-crossing-θ artifact (strong-odor regime), not via a
  timing kernel; and the DA-gated **eligibility** machinery gives **zero** for DA-before-odor.
  → It **cannot** produce Handler's forward/reverse reversal. The sign is **magnitude-ENCODED**,
  neither predicting nor able to encode a timing reversal. **This is an honest NEGATIVE / GAP.**
- **`stdp` — timing→sign SHAPE PREDICTED (emergent), with caveats.** Pre-before-post (odor→DA)
  → potentiation; post-before-pre (DA→odor) → depression: a flip at Δ≈0 and **opposing signs
  forward vs reverse** = Handler's qualitative shape, an **intrinsic property of the STDP
  kernel**, **not fit** to Handler points. **Caveats:** (i) STDP is **not DA-gated** (dopamine
  is absent from the rule); putting it on the odor↔DA axis requires **mapping DA to the post
  channel** — a representational choice. (ii) The specific **direction** of the sign mapping
  (which side potentiates) is a **choice** (`A_plus/A_minus` + the DA→post mapping), not a
  prediction. (iii) STDP is **not** the v2.1 DA-gated biological candidate.
- **`two_pathway` — PARTIAL (emergent forward-window flip; no across-zero reversal).**
  Differential eligibility decay makes **potentiation dominate at short** odor→DA delay and
  **depression at long** delay → an **emergent biphasic sign flip vs delay**, matching Handler's
  **two-receptor (DopR1/DopR2)** account. Only the *biological fact* of two receptors with
  distinct τ is put in; the **delay of the flip is not encoded**. But both pathways ride the same
  **odor-driven** eligibility trace, ≈0 for DA-before-odor → the **reverse side is silent** → it
  reproduces the sign-**flip** but **not** the full forward/reverse **reversal**.

## Is a timing→sign mechanism NECESSARY? (ties to PL05)
**YES.** The v2.1 magnitude/receptor rule's sign is **magnitude-encoded and timing-independent**
— it does not flip sign with timing (except as a Ca-magnitude artifact) and is **zero on the
reverse side**. Reproducing Handler's timing→sign therefore **requires an added mechanism**:
either an **STDP-like pre/post timing kernel** or a **differential-two-pathway timing** mechanism.
This ties directly to **PL05**: there the eligibility trace was found **necessary for the
odor→DA vs DA→odor temporal asymmetry**, and the sign was carried by the **receptor hook /
Ca-magnitude**, not by timing. PL08 makes the consequence explicit — **the current rule's sign
has no timing dependence**, so Handler's timing-set sign is a **genuine gap** of the v2.1
candidate, not something it already does.

**Which mechanism reproduces the across-zero reversal?** Only **STDP** — because it carries
**both** a pre trace **and** a post trace, so DA-before-odor (post-before-pre) still leaves a
trace that depresses when odor arrives. The DA-gated eligibility machinery (`three_factor` /
`magnitude_dependent` / `two_pathway`) has **only** an odor-driven trace, so DA→odor is
structurally silent — the forward-window flip is the most it can do.

## Honest bound / evidence level
- **Summary-qualified:** Handler is plot-only/on-request; **only the qualitative shape** (flip +
  reversal) is compared. **No raw trace**, so **biological e3 = `not_evaluable`**; this is
  `synthetic_validation` on a modeled rule. **No per-delay-point fitting** underlies any positive
  claim. **No human→fly transfer.**
- **Negatives/gaps preserved:** the "the current v2.1 rule cannot do timing→sign" result is the
  **primary finding** and is **not** hidden. STDP's reproduction is **qualified** (not DA-gated;
  DA→post mapping + direction are choices). `two_pathway` is **partial** (forward window only).
- **What would falsify the strongest conclusion:** raw-trace Handler timing curves (on-request /
  unlocked deposit) could show whether the biological flip sits at Δ≈0 with the STDP kernel's
  symmetry, or is biphasic-within-forward as the two-pathway differential-kinetics predicts —
  discriminating the two candidate timing mechanisms, which PL08 cannot separate at summary level.

## §16 status report
1. **Biological experiment** — Handler 2019 odor↔DA timing-dependent sign of MB (KC→MBON)
   plasticity; DopR1/DopR2 opposing pathways. 2. **Raw vs summary** — **summary/plot-only**
   (not raw; audit 12b151c). 3. **Neurons/synapses** — a single abstract KC→MBON synapse (the
   module's plastic site); no connectome extraction needed for a timing-kernel probe. 4. **Local
   rule** — `magnitude_dependent` (v2.1 candidate), `stdp`, and a composed two-pathway
   `three_factor` DopR1/DopR2, all from `plastic_synapse.py` (read-only). 5. **↑/↓/unchanged** —
   sign is a function of **delay**: see the table (magnitude: + forward / 0 reverse; stdp: +
   forward / − reverse; two_pathway: +→− forward / 0 reverse). 6. **Predicts unseen** — the
   sign-vs-delay **shape** is predicted by stdp (full reversal) and two_pathway (forward flip);
   **not** by the v2.1 magnitude rule. 7. **Retains** — PL04/PL06. 8. **Necessary vs uncertain**
   — a timing→sign mechanism is **necessary** (magnitude/receptor rule fails); *which* one is
   **uncertain** at summary level. 9. **vs simpler** — the magnitude rule (no timing term) is the
   simpler baseline and it **fails** the timing→sign target. 10. **Falsifier** — raw Handler
   timing curves would discriminate the STDP-symmetric vs two-pathway-biphasic timing mechanism
   and test whether either matches the biological flip location without fitting.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL08/run_pl08.py
.venv/bin/python -m pytest tests/test_pl08.py -q
```
Runner: `experiments/EXP-PL08/run_pl08.py` · results: `experiments/EXP-PL08/results_pl08.json` ·
tests: `tests/test_pl08.py`. Candidate rules reused **read-only** from
`projectv/circuits/plastic_synapse.py`. Runtime ≈ 0.35 s on CPU (`torch.set_num_threads(1)`).

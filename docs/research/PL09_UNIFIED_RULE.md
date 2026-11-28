# EXP-PL09 — A UNIFIED local rule: does ONE rule capture the timing axis AND the second-messenger axis?

**Date:** 2026-11-13 · **PRD:** v2.1 §6/§7/§9/§10/§13 · **Milestone:** M9 (capstone) ·
**Evidence level:** `synthetic_validation`; **biological e3 = `not_evaluable`** (Handler 2019
plot-only; Yamada 2024 summary N = 5–7; raw traces not public, audit 12b151c).
**Summary-qualified on all biological comparisons. No human→fly transfer.** `torch.set_num_threads(1)`.

> **The capstone question (motivated by PL08).** PL08 showed the v2.1 `magnitude_dependent`
> rule **CANNOT** reproduce Handler 2019's timing-dependent **SIGN** — its sign is set by Ca
> magnitude vs θ (+ receptor hook), orthogonal to timing, and its single odor-driven
> eligibility trace is **zero** for DA-before-odor, so the reverse side is structurally silent.
> PL08 concluded a timing→sign mechanism is **NECESSARY and absent**, and that only a rule
> carrying **both a pre trace and a post trace** (STDP-like) can give the across-zero reversal.
> **PL09 builds that unified rule** — magnitude/receptor sign machinery **+** an STDP-like
> pre/post timing kernel, composed in one Δg update — and asks, honestly: can **ONE**
> biologically-motivated local rule capture **BOTH** the second-messenger axis (Yamada/PL03)
> **AND** the timing axis (Handler/PL08) **WITHOUT** regressing Davidson (PL02) or the PL05/PL06
> invariants — or do the axes **CONFLICT**?

## What was built (NEW file; nothing edited)

`experiments/EXP-PL09/unified_rule.py` — `UnifiedPlasticityRule`, a **read-only subclass** of
the PL02 candidate `MagnitudeDependentSynapse` (reusing its Ca/eligibility state, `local_sign`,
soft bounds and trace machinery **verbatim**). `plastic_synapse.py` and every PL0x file are
reused **READ-ONLY** — a PL09 test asserts the base module is un-edited (no `"unified"` in
`RULES`; the class derives from the candidate). Only `step` is overridden, composing three
factors in **one** local update:

```
Δg_ij = η · T_ij · rec_j · [ s_pos_ij (g_max − g_ij) − s_neg_ij (g_ij − g_min) ]
                 └──┘   └──┘   └──────────────────────────────────────────────┘
               TIMING  RECEPTOR            MAGNITUDE within-bouton split
```

- **TIMING kernel `T_ij`** (the added, PL08-necessary mechanism) — an online STDP-style pre/post
  coincidence built from **two** traces: the module's odor (pre) trace `x_pre` and a **new**
  dopamine trace `y_da` (DA is the **instructive post** channel — Handler's instructive signal
  *is* dopamine, a biologically natural mapping):
  `T_ij = A₊·x_pre_i·da_j − A₋·pre_i·y_da_j`. With **A₊ > A₋** (defaults 0.60 / 0.20) the forward
  (odor→DA) **and coincident** windows give **T > 0** while the reverse (DA→odor) window gives
  **T < 0**, crossing zero just below delay 0. Every term carries a dopamine factor → **T is
  intrinsically DA-gated** and graded; it plays the role of the three-factor `e·d` product but is
  now **signed by timing**. This is the pre+post structure PL08 identified as necessary.
- **RECEPTOR hook `rec_j`** — the second-messenger pathway sign (Yamada cAMP→LTD / cGMP→LTP),
  via `set_receptor_mod`, exactly as PL03. **ENCODED biological input**, not predicted.
- **MAGNITUDE bracket** — Davidson strong-depress/weak-potentiate split from the reused
  `local_sign` (Ca vs θ), exactly as PL02/PL03/PL05.

**Observation stays separate (§4.4):** Ca/ACh via `plastic_synapse.ObservationModel`, EPSC/PPR
via the PL03 `synapse_ppr.ReleaseModel` — both reused read-only. The rule changes only the gain `g`.

## Why it composes — the key observation

Yamada (PL03) and Davidson (PL02) used **coincident / forward (odor→DA)** pairing → there **T > 0**,
so the unified rule **reduces to the magnitude/receptor candidate** and inherits its results
unchanged. Handler (PL08) **varied the timing** → there the signed `T` flips on the reverse side,
adding the across-zero reversal the v2.1 rule lacked. The two biological axes live on **different
parts of the same timing axis**, so one rule covers both — *provided* the coincidence/stability
invariants survive, which the runner tests explicitly.

## Results — all four axes PASS, and they COMPOSE CLEANLY

Runner `experiments/EXP-PL09/run_pl09.py` (≈ 0.33 s, CPU, `set_num_threads(1)`);
full dump `experiments/EXP-PL09/results_pl09.json`.

| Test (axis) | Result | Unified | Intact `magnitude_dependent` (reference) |
|---|---|---|---|
| **1. Handler timing** (PL08) | **PASS** | across-zero **reversal = YES**; forward `+`, reverse `−`, **reverse NONzero**, flip between delay −1 and 0 | reversal = **NO**, reverse **silent** (the PL08 **GAP**) |
| **2. Yamada** (PL03) | **PASS** | LTD fit `g = 0.450 / 0.390`; coupling **x = 0.582**; held-out LTP `g = 1.78`, predicted PPR band **−87…−12%**, observed **−25% INSIDE** | identical (rule reduces to it at forward pairing) |
| **3. Davidson split** (PL02) | **PASS** | paired odor+DA over a bouton population: **17 potentiate / 33 depress**; weak bouton `Δg = +0.48`, strong `Δg = −0.57` | **17 / 33** (exact match) |
| **4. Regression** (PL05/PL06) | **PASS** | coincidence-gated (cyclase-alone `1.000`, odor-alone `1.000`); 60 episodes → `g = 1.9997` bounded, graceful, no overshoot; **retention drift = 0**; locality exact; 200 steps @ 5× η finite & in-band | — |

**Handler across-zero reversal (representative `dg = g−1`):** reverse delay −2 → **−0.019**,
delay +2 → **+0.025**; flip between −1 and 0. The reverse side is **no longer silent** — the
mechanism PL08 said was needed (a DA/post trace `y_da` that signs the update when odor arrives
*after* DA) is exactly what delivers it. The coupling **x = 0.582** reproduced here is **identical**
to PL03/PL05, confirming the unified rule inherits the Yamada release coupling unchanged.

**Overall:** `one_rule_captures_all_without_regression = True`. The axes **do NOT conflict.**
A single unified local rule reproduces Handler's timing reversal (previously impossible for the
v2.1 rule), the Yamada LTD fit + held-out LTP PPR direction, and the Davidson magnitude split,
while preserving every PL05/PL06 invariant.

## Encoded vs predicted (explicit, as PL03/PL08)

- **PREDICTED (non-circular):** (i) the **timing-kernel SHAPE** that yields Handler's across-zero
  reversal — an intrinsic antisymmetry of the pre/post kernel, **not fit** to Handler points;
  (ii) the held-out **Yamada cGMP/LTP PPR DIRECTION** (decrease), from the release coupling `x`
  calibrated **only** on the cAMP/LTD arm (LTP PPR never fit).
- **ENCODED (biological input, not predicted):** (i) the **receptor/valence SIGN** of each arm
  (cAMP→LTD, cGMP→LTP) via the receptor hook — Yamada's own mechanistic finding; (ii) the timing
  **direction convention** (which side potentiates), set by `A₊/A₋` and the DA→post mapping —
  the same representational choice PL08 flagged for STDP. The across-zero *reversal* is predicted;
  its *polarity* is chosen.

## Is this a genuine unification, or two bolted-on pathways? (honest)

It is **one rule with one Δg update**, and the timing factor and the magnitude/receptor factors
**multiply** (they are not summed as independent pathways). The composition is biologically
motivated: the timing kernel **gates and signs** the DA-driven eligibility (DA is the instructive
post signal), while the local Ca magnitude sets the **within-bouton** LTP/LTD split and the
receptor hook sets the **second-messenger** pathway sign. **Honest caveat:** the clean composition
relies on the biological protocols occupying different timing regimes (Yamada/Davidson are
forward/coincident; Handler spans both). The rule **reduces** to the v2.1 candidate at forward
pairing — a test asserts the sign outcomes match the intact candidate on both Yamada arms — so
"no regression" is literally a reduction, not a coincidence. A **raw-trace** Handler curve (not
available; plot-only) would be needed to test whether the biological flip sits where this kernel's
antisymmetry puts it, and to discriminate this STDP-style mechanism from PL08's differential
two-pathway candidate — PL09 cannot separate them at summary level.

## §16 status report

1. **Biological experiments** — Handler 2019 (odor↔DA timing-dependent sign; DopR1/DopR2) **and**
   Yamada 2024 (cAMP/cGMP bidirectional presynaptic LTP/LTD at KC→MBON-γ1pedc) **and** Davidson
   2023 (bouton strong-depress/weak-potentiate). 2. **Raw vs summary** — **summary/plot-only**
   (Handler plot-only; Yamada N=5–7; raw not public, audit 12b151c). 3. **Neurons/synapses** —
   a single abstract KC→MBON synapse + a bouton population for the split. 4. **Local rule** — the
   **unified** rule (magnitude/receptor three-factor **+** STDP-like pre/post timing kernel), a
   read-only subclass of the PL02 candidate. 5. **↑/↓/unchanged** — sign is now a function of
   **both** timing (forward `+` / reverse `−`) **and** receptor/magnitude (cAMP↓/cGMP↑;
   strong↓/weak↑); single factors unchanged (coincidence-gated). 6. **Predicts unseen** — Handler
   reversal SHAPE + held-out Yamada LTP PPR direction (summary-level). 7. **Retains** — yes,
   drift-free (PL06 invariant preserved). 8. **Necessary vs uncertain** — a pre+post timing kernel
   is **necessary** for the across-zero reversal (PL08); *which* timing mechanism (STDP-style here
   vs differential two-pathway) is **uncertain** at summary level. 9. **vs simpler** — the v2.1
   magnitude rule (no timing term) **fails** Handler; it is the simpler baseline the unified rule
   strictly extends (reduces back to it at forward pairing). 10. **Falsifier** — a raw-trace
   Handler timing curve would test the flip location and discriminate the two candidate timing
   mechanisms without fitting.

## Honest bound / evidence level

`synthetic_validation` on a modeled rule; **e3_biological = `not_evaluable`** (no raw Handler
trace; Yamada summary-level). **No per-delay-point or per-condition fitting** underlies any
positive claim (LTD→LTP is a held-out cross-arm prediction; the Handler reversal is an intrinsic
kernel property). Negatives preserved: the v2.1 rule's Handler GAP is re-shown as the baseline,
and the encoded (sign/direction) vs predicted (shape/PPR-direction) split is stated throughout.
**No human→fly transfer.** Dopamine is a **gating** third factor, not universal reward.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL09/run_pl09.py
.venv/bin/python -m pytest tests/test_pl09.py -q
```

Unified rule: `experiments/EXP-PL09/unified_rule.py` · runner: `experiments/EXP-PL09/run_pl09.py`
· results: `experiments/EXP-PL09/results_pl09.json` · tests: `tests/test_pl09.py`. Reuses
**read-only**: `projectv/circuits/plastic_synapse.py` (PL02 candidate + observation model),
`experiments/EXP-PL03/synapse_ppr.py` (release/PPR harness), `experiments/EXP-PL08/run_pl08.py`
(Handler delay sweep).

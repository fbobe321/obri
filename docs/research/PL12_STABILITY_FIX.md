# EXP-PL12 — Fixing the aversive soft-bound stability regression (PL11 §3)

**Date:** 2026-11-13 · **PRD:** v2.1 · **Evidence level:** `synthetic_validation`;
**e3_biological = not_evaluable**. This is a **modelling-defect repair** on the existing local
rule — **no new biological data, no human→fly transfer**, dopamine remains a **gating** third
factor, the appetitive↔aversive sign stays **ENCODED** (PL07), and the offline/in-circuit
separation is untouched. `torch.set_num_threads(1)`.

> **What this fixes.** PL11 §3 surfaced a genuine modelling defect: the magnitude-dependent
> rule's weight-dependent **soft bound** self-limits gracefully for **appetitive** (rec=+1)
> compartments but **hard-pins at the hard clip** for **aversive** (rec=−1) compartments
> (frac_at_floor ≈ 0.5–0.8 over 60 episodes). Staying physical then relied on the **clip**, not
> the self-limiting soft bound. This doc repairs the bound so it is **valence-aware**: a
> net-depressing update self-limits at `g_min` and a net-potentiating update at `g_max` for
> **both** receptor signs. The hard clip becomes a never-binding safety net.

## The defect (verified)

The magnitude-dependent update was

```
M   = a_pre ⊗ (da · rec)                          # eligibility × compartmental DA × receptor sign
dg  = η · M · [ s_pos·(g_max − g) − s_neg·(g − g_min) ]
```

with `s = tanh((θ − ca)/width)`, `s_pos = max(s,0)` (weak bouton → potentiate), `s_neg = max(−s,0)`
(strong bouton → depress). The bracket is self-limiting **only when `M ≥ 0`** (rec = +1): then the
potentiation arm vanishes at `g_max` and the depression arm at `g_min`. For **rec = −1** the
receptor sign multiplies the **whole bracket** and **inverts it**: the depression drive then
multiplies `(g_max − g)`, which does **not** vanish near `g_min` → **no effective floor** → the
gains are driven into the hard clip and **hard-pin** there. (Symmetrically the potentiation arm
loses its ceiling self-limit.) The unified PL09 rule carried the same bracket (`η·T·rec·[…]`) and
the same inversion.

**Root cause in one line:** the bound each arm *approaches* was tied to the raw `s_pos`/`s_neg`
split, but the *actual direction* of `Δg` also depends on `rec` (and, in the unified rule, on the
timing sign `T`). When `rec` flips the direction, the bound no longer matches it.

## The fix (minimal, valence-aware)

Attach the soft bound to the **EFFECTIVE signed drive** `u`, not to the raw split:

```
base     u = M · s                    # = a_pre ⊗ (da·rec) · s
unified  u = T · rec · s
         dg = η · [ u_pos·(g_max − g) − u_neg·(g − g_min) ]   (u_pos = max(u,0), u_neg = max(−u,0))
```

Now a **net-potentiating** drive (`u > 0`) self-limits toward `g_max` and a **net-depressing**
drive (`u < 0`) toward `g_min`, **regardless of `rec` or `T`**. 

**What is unchanged (by construction):** the sign logic, the Davidson magnitude split
(`local_sign`), DA-gating, eligibility, and the receptor/valence hook. Only the **bound an arm
approaches** changes, and the **net per-synapse direction of `Δg` is identical** to before. For
`rec = +1` (any non-negative effective drive) `u_pos = M·s_pos` and `u_neg = M·s_neg`, so the
update is **bit-for-bit identical** to the pre-fix rule — every rec=+1 result is untouched.

**Files changed (soft-bound bracket only, documented inline):**
- `projectv/circuits/plastic_synapse.py` — `MagnitudeDependentSynapse.step`
- `experiments/EXP-PL09/unified_rule.py` — `UnifiedPlasticityRule.step` (overrides the bracket, so
  the fix is mirrored there)

## Verification — PL11 aversive is now graceful

60-episode stability stress test at full MB scale (the PL11 §3 protocol), 3 seeds:

| compartment | valence (rec) | frac_at_floor BEFORE | frac_at_floor AFTER | saturation AFTER |
|---|---|---:|---:|---|
| γ1pedc | aversive (−1) | 0.50 / 0.55 / 0.56 | **0.0 / 0.0 / 0.0** | graceful soft asymptote (g∈[0.10, 1.95]) |
| γ2 | aversive (−1) | 0.78 / 0.73 / 0.73 | **0.0 / 0.0 / 0.0** | graceful soft asymptote (g∈[0.10, 1.93]) |
| γ3–γ5 | appetitive (+1) | 0.0 | 0.0 | unchanged (bit-identical) |

- The circuit **stays physical** (out-of-band fraction = 0) as before, but now because the **soft
  bound** holds it, not the clip. **The hard clip is no longer the binding constraint for aversive
  compartments** (frac at either bound → 0). No runaway, no overshoot, no negative gains.
- Aversive compartments now show the **same graceful saturation** as appetitive — PL11 §3's
  "aversive hard-pin" negative is **repaired**, exactly the authorized fix.

## Regression — previously-supported PL06/PL07/PL09/PL11 findings

Harness: `experiments/EXP-PL12/run_pl12.py` reruns each runner's `main()` with its `RESULTS` path
redirected into `EXP-PL12/` (committed `results_pl0X.json` left intact) and diffs before/after.

| experiment | previously-supported finding | verdict |
|---|---|---|
| **PL06** | graceful bounded saturation (rec=+1); `frac_at_g_min/max = 0`; no runaway | **UNCHANGED** (bit-identical — PL06 is all rec=+1) |
| **PL06** | stabilization NECESSARY (`_nostab` rules diverge) | **UNCHANGED** (those rules not touched) |
| **PL07** | appetitive potentiate / aversive depress (ENCODED sign generalization) | **UNCHANGED** (all signs preserved) |
| **PL07** | Stahl proximal→distal gradient does NOT emerge (negative) | **UNCHANGED** (bit-identical; uniform +1) |
| **PL09** | Handler across-zero reversal | **UNCHANGED** (axis passes) |
| **PL09** | Yamada held-out cGMP/LTP PPR direction | **UNCHANGED** (axis passes) |
| **PL09** | Davidson strong-depress/weak-potentiate split | **UNCHANGED** (axis passes) |
| **PL09** | forward pairing reduces to candidate, no regression; composes cleanly | **UNCHANGED** |
| **PL11** | CS+-specific learning / gain-direction negatives | **UNCHANGED** (same booleans, incl. pre-existing negatives) |
| **PL11** | drift-free retention at scale | **UNCHANGED** |
| **PL11** | cross-compartment interference structurally zero | **UNCHANGED** |
| **PL11** | simultaneous == sequential; no-backprop/locality | **UNCHANGED** |
| **PL11** | within-compartment A-only preservation | **UNCHANGED** |
| **PL11 §3** | **aversive hard-pins at the clip (soft-bound regression)** | **FIXED** (now graceful — the repair) |

### One reported NUMBER changes (intended, not a regression)

PL07 §2 reports the **mean Δg** for aversive compartments. Because the aversive bound now
self-limits at `g_min` instead of driving into the clip, those means **soften** (less extreme):

| compartment | mean Δg BEFORE | mean Δg AFTER | net sign |
|---|---:|---:|---|
| γ1pedc (aversive) | −0.974 | **−0.798** | depression (unchanged) |
| γ2 (aversive) | −0.742 | **−0.578** | depression (unchanged) |
| γ3/γ4/γ5 (appetitive) | +0.698 / +0.887 / +0.870 | identical | potentiation (unchanged) |

This is the **direct, intended effect** of the fix (graceful floor rather than a pin near 0); the
**supported PL07 finding is the SIGN reversal**, which is fully preserved. The committed
`results_pl07.json` / PL07 doc retain the pre-fix magnitudes; the post-fix magnitudes live in
`experiments/EXP-PL12/after_pl07.json`. **Flagged here, not silently changed.**

## Tests

- `tests/test_plastic_synapse.py`, `test_pl03`, `test_pl04`, `test_pl06`, `test_pl07`, `test_pl08`,
  `test_pl09`, `test_pl10`, `test_plastic` — **green, unchanged**.
- `tests/test_pl11.py::test_stability_physical_and_aversive_hard_pins` → renamed
  **`…_aversive_softbound_is_graceful`**: previously asserted the regression
  (`aversive_compartments_hard_pin` True); now asserts the **corrected** behaviour (aversive
  graceful, clip never binds). Documented inline.
- `tests/test_pl05.py::test_unablated_subclass_matches_intact_candidate`: the base candidate is now
  valence-aware while **`run_pl05.py`'s `AblatedMagnitude` carries an INDEPENDENT copy of the
  pre-fix bracket** (that runner is **out of scope** for this fix). The two are still **bit-identical
  for rec=+1**; for rec=−1 they share the same net **sign** but the fixed base **soft-floors**
  while the legacy copy **hard-pins** at `g_min`. The test now asserts exactly that and documents
  it. PL05's ablation verdicts are **sign-based** and unaffected.

## Known third site of the same bracket (out of scope — flagged)

`experiments/EXP-PL05/run_pl05.py:120` (`AblatedMagnitude.step`) reimplements the **same defective
bracket** independently. It was **not** edited (the authorized scope is `plastic_synapse.py` and
`unified_rule.py` only). Consequence: PL05's ablation "intact" baseline no longer bit-matches the
corrected candidate at **rec=−1** (it hard-pins where the candidate now soft-floors). PL05's
reported conclusions are sign-based and therefore unaffected, but **the PL05 owner should mirror
the one-line valence-aware bound** so the ablation study uses the corrected candidate.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL12/run_pl12.py    # reruns PL06/07/09/11 (~45 s)
.venv/bin/python -m pytest tests/test_pl11.py tests/test_pl05.py \
    tests/test_plastic_synapse.py tests/test_pl06.py tests/test_pl07.py tests/test_pl09.py -q
```

Runner: `experiments/EXP-PL12/run_pl12.py` · before/after records:
`experiments/EXP-PL12/after_pl0{6,7,9,11}.json` · regression table:
`experiments/EXP-PL12/results_pl12.json`. Reuses **READ-ONLY** (RESULTS path monkeypatched so
committed JSONs are untouched): `experiments/EXP-PL06/run_pl06.py`, `EXP-PL07/run_pl07.py`,
`EXP-PL09/run_pl09.py`, `EXP-PL11/run_pl11.py`.

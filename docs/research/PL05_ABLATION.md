# EXP-PL05 — Mechanistic falsification by controlled ablation

**Date:** 2026-11-13 · **PRD:** v2.1 §9 (PL05) + §13 safeguards · **Milestone:** M5 ·
**Evidence level:** `synthetic_validation` (ablation on a *modeled* rule); the biological
O1/O2 piece stays **summary-level, not raw-trace-validated** (Yamada 2024, N = 5–7; raw
traces not public, audit 12b151c). **No human→fly transfer.**

> **The question (§9):** which modeled plasticity mechanisms are actually NECESSARY? A
> complex model is superior **only if evidence shows a meaningful advantage.** So this is a
> falsification study: we ablate one mechanism at a time and ask whether the key PL02/PL03
> results **deteriorate**. Ablations that break nothing are reported, **not hidden** — a
> mechanism we'd expect to matter that does NOT is itself the finding.

## Method

The v2.1 candidate rule (`magnitude_dependent` / receptor-aware three-factor in
`projectv/circuits/plastic_synapse.py`) is reused **READ-ONLY**. Ablations are applied via a
read-only **subclass** in `experiments/EXP-PL05/run_pl05.py` (the source module is never
edited); a test asserts the un-ablated subclass is **bit-identical** to the intact rule, so
any measured change is attributable to the ablation alone.

**Evaluation outcomes (held fixed across all ablations):**

- **O1 — PL03 cross-arm PPR prediction / discriminator.** Fit the cAMP/**LTD** arm, predict
  the held-out cGMP/**LTP** arm's SIGN (potentiation, `g>1`) and PPR DIRECTION (decrease,
  via the LTD-only-calibrated release coupling `x = 0.582`). Holds iff: reproduces LTD
  depression **and** represents LTP potentiation **and** forces a PPR decrease.
- **O2 — coincidence falsifier** (Yamada): cyclase-alone (no KC) **and** KC-alone (no
  cyclase) must **both** leave the synapse flat.
- **O3 — PL02 bidirectional magnitude split** (Davidson 2023) on the real MB circuit: paired
  odor+DA yields BOTH strong-depress and weak-potentiate; plus the odor→DA (change) vs
  DA→odor (no change) temporal asymmetry, and DA-gating (odor-alone → no change).

Compute: tiny (single synapse + the real MB sub-circuit); ~3 s on CPU, `set_num_threads(1)`.

## Result — ablation table

Intact candidate reproduces the published anchors: O3 paired split **619 ↑ / 94 ↓**
(matches PL02), O1 LTD `g=0.0` → LTP `g≈1.88` with predicted PPR `≈ −36%` (direction matches
Yamada −25%, inside the PL03 admissible band), O2 both single factors flat.

| mechanism ablated | outcome(s) broken | effect size (vs intact) | NECESSARY? |
|---|---|---|:--:|
| **potentiation branch** (`s_pos=0`) | **O1 discriminator**, O3 split (↑ side) | LTD `g 0.0→1.0`, LTP `g 1.88→1.0` (all plasticity dies: in the single-synapse geometry *both* arms flow through `s_pos`); O3 ↑ `619→0` | **YES** |
| **receptor sign hook** (`rec≡+1`) | **O1 discriminator** | cAMP/LTD arm flips sign: `g 0.0→1.88` (potentiates — wrong sign); LTD no longer reproducible | **YES** |
| **dopamine-gating** (modulator always-on) | **O2 coincidence**, O3 asymmetry, O3 DA-gate | KC-alone `g 1.0→1.99` (plasticity without cyclase); odor-alone/ DA→odor now change (713 each) | **YES** |
| **eligibility trace** (instantaneous `pre`) | **O3 temporal asymmetry** | odor→DA changed `713→0` (no trace to bridge the gap); O1 & O2 **survive** (LTD `g=0.20`, LTP `g=1.48`, both single factors still flat) | **YES** (for temporal asymmetry only) |
| **local Ca-proxy state** (frozen → uniform sign) | **O3 bidirectional split** | O3 ↓ `94→0` (uniform potentiation); split gap `+0.32→−0.19`; **O1 survives** (`g_LTD=0.0`) | **YES** (for the split; **not** for O1) |
| **magnitude-dependence / heterogeneity** (uniform boutons) | **O3 bidirectional split** | O3 ↓ `94→0`; split gap `+0.32→−0.26`; **O1 survives** (single synapse already uniform) | **YES** (for the split; **not** for O1) |
| **depression branch** (`s_neg=0`) | **O3 bidirectional split** | O3 ↓ `94→0`; **O1 LTD SURVIVES** (`g=0.0`): in the single-synapse Yamada geometry LTD is carried by `s_pos × negative receptor`, **not** the depression branch | **YES** (for the split; **NOT** for the Yamada LTD arm) |
| **anatomy** (shuffle KC→MBON) | — (none) | O3 split preserved (658 ↑ / 55 ↓, both signs); asymmetry, gating, O1, O2 all intact | **NO** |

## Which mechanisms are NECESSARY vs NOT (honest, §9/§13)

**NECESSARY — ablation meaningfully degrades a result:**
- **Potentiation branch** → the *entire* PL03 discriminator (O1). In the single-synapse
  Yamada geometry both arms ride `s_pos`, so removing it kills LTD *and* LTP.
- **Receptor/second-messenger sign hook** → the cAMP↔cGMP sign assignment (O1). Without it
  the cAMP/LTD arm potentiates (wrong sign) and LTD is no longer reproducible.
- **Dopamine-gating** → the coincidence falsifier (O2) and the circuit's DA-gating/temporal
  asymmetry (O3). Without it KC-alone drives plasticity — the coincidence requirement fails.
- **Eligibility trace** → the odor→DA vs DA→odor temporal asymmetry (O3) **only**. It bridges
  the delay between odor and later DA; remove it and temporally-separated pairing produces
  nothing.
- **Local Ca-proxy state** and **magnitude-dependence/heterogeneity** → the Davidson
  strong-depress/weak-potentiate split (O3). Either ablation collapses the population to one
  sign (uniform potentiation).

**NOT necessary (negative findings — reported, not hidden):**
- **Anatomy (real KC→MBON wiring)** is **not** necessary for the bidirectional magnitude
  split: shuffling connectivity preserves both signs (658 ↑ / 55 ↓), because the sign is a
  **within-synapse** function of local presynaptic magnitude. *Caveat:* the split's
  genericity is the point of the control — the **biological** claim of compartment-localized
  memory still requires real anatomy (which synapses / which compartment); only the
  sign-split *mechanism* is anatomy-agnostic.
- **The Ca-proxy state and bouton heterogeneity are NOT necessary for the Yamada O1/O2
  result** — O1 and O2 survive both. In PL03 the sign is carried by the receptor hook, not by
  local magnitude; so the Davidson magnitude machinery is irrelevant to the Yamada prediction.
- **The depression branch (`s_neg`) is NOT necessary for the Yamada LTD arm.** This is the
  sharpest falsification finding: one would expect "disable depression → break LTD", but LTD
  at the single KC→MBON synapse is produced by the potentiation branch multiplied by the
  **negative receptor sign**, so ablating `s_neg` leaves `g_LTD = 0.0` unchanged. The
  depression branch *is* necessary for the circuit-level magnitude split (strong boutons).
- **The eligibility trace is NOT necessary for the *instantaneous* coincidence falsifier
  (O2).** Coincidence gating is enforced by the multiplicative `pre × DA` structure, not by
  the trace; the trace is necessary only for *temporally-separated* (odor→DA) coincidence.

## §16 status report

1. **Experiment** — ablation of the DAN-gated bidirectional KC→MBON rule; outcomes anchored
   to Davidson 2023 (O3) and Yamada 2024 (O1/O2). 2. **Raw vs summary** — ablations are on a
   modeled rule (`synthetic_validation`); the O1/O2 biological targets are **summary scalars
   only** (Yamada N=5–7; raw not public). 3. **Neurons/synapses** — single KC→MBON-γ1pedc
   (O1/O2) and the FlyWire/Shiu-630 MB sub-circuit, 51,172 KC→MBON contacts (O3). 4. **Rule**
   — magnitude-dependent / receptor-aware three-factor (reused read-only). 5. **↑/↓/unchanged**
   — see the table. 6. **Predicts unseen** — O1 held-out LTP PPR direction (summary-level). 7.
   **Retention** — PL04/PL06. 8. **Necessary vs uncertain** — necessary: potentiation branch,
   receptor sign hook, DA-gating, eligibility (temporal), Ca-state + heterogeneity +
   depression branch (the split); **NOT** necessary: real anatomy (for the split), and several
   cross-outcome nulls above. 9. **Vs simpler** — each ablation *is* a simpler rule; several
   simplifications cost a specific result, three cost nothing on a given outcome → the model is
   justified only where a null is absent. 10. **Falsifier next** — a raw-trace (not summary)
   Yamada PPR test, or the Davidson bouton-level arm at raw fidelity, would test whether the
   receptor-sign-carried LTD (vs an explicit depression branch) is the true mechanism.

## PL12 bound-fix mirror (2026-11-13)

PL12 (`docs/research/PL12_STABILITY_FIX.md`) made the candidate rule's soft bound
**valence-aware** — the bound now follows the EFFECTIVE signed drive `u = M·s` (`u_pos =
max(u,0)`, `u_neg = max(−u,0)`, `Δg = η·[u_pos·(g_max−g) − u_neg·(g−g_min)]`) so an aversive
`rec=−1` depression self-limits toward `g_min` instead of hard-pinning at the clip. That fix was
scoped to `plastic_synapse.py` + `unified_rule.py`; `AblatedMagnitude.step` in `run_pl05.py` held
an **independent pre-fix copy** of the old bracket. This note records mirroring the one-line
fix into `run_pl05.py` so the ablation study runs on the **corrected** candidate.

**Ablation-flag mapping (the one subtlety).** The ablation still zeros the **RAW** Davidson
magnitude split **pre-M** (`ablate_potentiation → s_pos=0`, `ablate_depression → s_neg=0`), then
the valence-aware bound is applied to `u = M·(s_pos−s_neg)`. The "potentiation branch" is the
weak-bouton (`s_pos`) *machinery* and the "depression branch" the strong-bouton (`s_neg`)
*machinery* — an intrinsic presynaptic-magnitude property decided **before** the receptor sign
sets net direction. Zeroing the *effective post-M* branch (`u_pos`/`u_neg`) instead would
re-define the ablation by net sign; under `rec=−1` that swaps which arm is killed and **would
change the sign-based verdicts** — e.g. it would make `ablate_depression` zero the entire `rec=−1`
LTD drive and break O1, destroying the headline negative finding that the **depression branch is
NOT necessary for the Yamada LTD arm**. The pre-M site preserves every verdict and stays
**bit-identical to the old code for `rec=+1`** (there `u_pos=M·s_pos`, `u_neg=M·s_neg`).

**Verdicts: UNCHANGED.** Every necessity verdict above is identical after the mirror (re-run
`results_pl05.json` diff: `necessity_verdict` byte-identical; **zero** boolean/discriminator
fields changed across all 9 ablations).

**Numeric softening (intended, analogous to PL07 §2).** The only numbers that move are the
single-synapse `rec=−1` **LTD gains** `g_LTD_cAMP`, which were **hard-pinned at the floor** and
now **soft-floor gracefully above `g_min`** (all still `< 1`, so LTD is still reproduced):

| ablation (LTD arm) | `g_LTD_cAMP` BEFORE | AFTER |
|---|---:|---:|
| intact / heterogeneity / depression / anatomy_shuffle | 0.0 | **0.1243** |
| ca_state | 0.0 | **0.0826** |
| da_gating | 0.0 | **0.0148** |
| eligibility | 0.2014 | **0.5215** |
| potentiation (`g` stays 1.0 — drive zeroed) | 1.0 | 1.0 (unchanged) |
| receptor (`rec≡+1` → bit-identical) | 1.8757 | 1.8757 (unchanged) |

All other fields — the entire O3 block (its depression comes from strong-bouton `s_neg` under
`rec=+1`, so it is bit-identical), every LTP (`rec=+1`) gain, every PPR, and all counts — are
unchanged. `results_pl05.json` was refreshed to reflect the corrected candidate; no verdict moved.
`tests/test_pl05.py` restores the strict `rec=−1` bit-match between the un-ablated subclass and the
corrected candidate (both now soft-floor identically). Evidence level `synthetic_validation`.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL05/run_pl05.py
.venv/bin/python -m pytest tests/test_pl05.py -q
```
Runner: `experiments/EXP-PL05/run_pl05.py` · results: `experiments/EXP-PL05/results_pl05.json`
· tests: `tests/test_pl05.py`. Candidate rule reused **read-only** from
`projectv/circuits/plastic_synapse.py`; release model from `experiments/EXP-PL03/synapse_ppr.py`.

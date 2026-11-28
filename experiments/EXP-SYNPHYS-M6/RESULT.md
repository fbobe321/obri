# EXP-SYNPHYS-M6 — RESULT (electrical / gap-junction coupling, WP-E), 2026-11-26

**Status:** built + run + self-audited (`fit_eval_m6.py`, `results.json`). Reuses the independently
reviewed EXP-SYNPHYS-WEIGHTS framework (leave-experiments-out K=5 SOLE primary CV, inner-CV ridge λ,
group-bootstrap CI over experiments, nested models, rare-cre collapse). **Not yet independently
script-reviewed** — numbers below are preliminary pending that gate. **Lower-powered than M4/M5**
(see caveat). A null here is valuable.

## Characterization (Allen SynPhys MEDIUM `gap_junction`)
- 22,704 `gap_junction` rows; `coupling_coeff_pulse` non-null on all; `junctional_conductance` on
  22,579. `p_val_pulse < 0.05` on 1,345. **`pair.has_electrical=1` = 387** significant connections;
  **312** join to a gap_junction row **and** both cells; **292** have `coupling_coeff_pulse > 0`
  across **151** experiments (20 small-negative = noise). Both-ends cre labeled 312/312.
- Distribution (has_electrical=1): `coupling_coeff_pulse` median **0.040**, range **[−0.13, 0.23]**,
  292/312 positive, right-skewed → **log-appropriate** on the positive subset (log med −3.19, sd 0.87).
  `junctional_conductance` median ~3.4e−10 S.
- Population is **almost entirely inhibitory**: cre ≈ {pvalb 353, sst 139, vip 34, unknown 55, sim1 3},
  cell_class ~95% in/mixed. Electrical coupling here is a pvalb/sst/vip **interneuron** phenomenon
  → little cell-type contrast to exploit.
- **Chemical overlap (side fact, not a predictor):** 102/312 electrical pairs also `has_synapse=1`
  (33%). Chemical strength was NOT used to predict electrical coupling.

## Result — held-out R² ladder (leave-experiments-out K=5, group-bootstrap CI over experiments)

### PRIMARY: `log(coupling_coeff_pulse)`, positive connections (n=292, 151 exps)
| model | held-out R² | CI95 | seed spread | verdict |
|---|---|---|---|---|
| M0 null | −0.008 | [−0.034, −0.002] | — | baseline |
| M1 cell type | −0.021 | [−0.088, 0.029] | [−0.03, 0.00] | **0 — no signal** |
| M2 +dist+layer | 0.052 | [−0.038, 0.121] | [−0.08, 0.05] | **unstable, CI incl. 0** |
| M3 +intrinsic | −0.030 | [−0.21, 0.10] | [−0.28, 0.02] | overfits |

→ **The normalized coupling coefficient is NOT reliably predictable** from cell type + measured
biology held out by preparation. The one positive point estimate (M2 = 0.052) has a CI spanning 0
and swings sign across seeds → **read as ~0**. The **linear-all-312 robustness arm confirms it**
(every model ≤ 0, best = null). **~95–100% of coupling-coefficient variance is unexplained.**

### SECONDARY: `log(junctional_conductance)`, positive (n=285, 149 exps) — a MODEST REAL signal
| model | held-out R² | CI95 | seed spread | verdict |
|---|---|---|---|---|
| M0 null | −0.004 | [−0.035, 0.001] | — | baseline |
| M1 cell type | **0.140** | **[0.036, 0.227]** | [0.06, 0.11] | **>0, CI excludes 0** |
| M2 +dist+layer | **0.192** | **[0.071, 0.287]** | [0.10, 0.18] | **>0, best** |
| M3 +intrinsic | 0.153 | [−0.026, 0.297] | [−0.02, 0.19] | intrinsic adds nothing |

→ **Absolute junctional conductance IS modestly type-predictable:** cell type alone reaches
held-out R² ≈ **0.14** (CI excludes 0, all seeds positive), rising to **0.19** with distance/layer.
**~81% residual.** This is **stronger than M4 excitatory weight (0.071)** and far stronger than
M5 STP (~0).

## Within vs between cell-type-pair variability (Task 4)
In-sample η² of (log) coupling explained by the unordered cell-type pair (groups ≥5):
- `log(coupling_coeff_pulse)`: cell_class-pair η² = **0.004**, cre-pair η² = **0.041**
  → **~96% within-type.**
- `log(junctional_conductance)`: cre-pair η² = **0.102** → ~90% within-type, but more between-type
  structure than the coefficient.
- Mechanistic note: `log(cc)` and `log(jc)` correlate r = **0.75**, but the coupling coefficient
  ≈ g_j/(g_j + g_post) also depends on postsynaptic input resistance, which **washes out** the
  cell-type signal that absolute conductance retains. So the SAME connections give a null for the
  normalized coefficient and a modest positive for absolute conductance — a measurement-definition
  effect, not a contradiction.

## Interpretation (honest, mission-relevant — not a novelty claim)
- **Primary answer: electrical coupling STRENGTH (coupling coefficient) is essentially NOT
  predictable from cell type / measured biology across unseen preparations** — joining M4 (weight,
  ~7%) and M5 (STP, ~0%): the normalized functional strength of a connection is connection-specific
  information, not a type property. Within-type variability dominates (~96%).
- **Nuance / partial positive: the absolute junctional conductance carries a modest, reliable
  cell-type signal (~14–19% held-out R²)** — plausibly because absolute conductance tracks cell
  size/identity (pvalb vs vip vs sst differ), while the coupling coefficient normalizes that out.
  This is the **largest type-predictable functional signal across M4/M5/M6**, but still leaves ~81%
  unexplained.
- **Reconstruction-budget implication (OBRI's payoff):** even for electrical synapses in a
  ground-truth mammalian system, cell-type priors bridge **little** of the per-edge coupling gap.
  A faithful reconstruction must **measure per-connection coupling**; the absolute-conductance
  signal says type priors give a weak scale prior at best, not the edge value. Reinforces B1 (the
  C. elegans binding gap genuinely needs per-edge measurement), now across a third functional
  property and a distinct (electrical) synapse class.

## Honesty / caveats
- **POWER: low.** N_primary = 292 / 151 experiments — much smaller than M4 (~2000) / M5 (~2045).
  CIs are wide; the primary null and the secondary ~0.14–0.19 positive both carry real small-N
  uncertainty. The junctional-conductance positive's CI excludes 0 and is seed-stable, but
  **confirmation on the FULL DB is the right next step** before hardening.
- **Detectable/significant connections only** (`has_electrical=1`) → a strength distribution
  truncated at significance → a lower bound on the type-unpredictability of the full population.
- M3 (+intrinsic) overfits at this N despite inner-CV λ (16 ephys dims + missingness) — honestly
  reported as no held-out gain, not a signal.
- Mammalian cortex ≠ C. elegans — mechanism-TESTING, informs (does not prove) the worm strategy.
  `coupling_coeff_pulse` is a specific measured quantity (a voltage-transfer ratio), distinct from
  absolute conductance.
- **Self-audit:** leakage ✓ (no gap-junction-derived predictor; chemical strength unused);
  under-regularization ✓ (inner-CV λ); stability ✓ (5-seed refold reported per model — primary
  unstable → null; secondary stable → positive). **Independent script review is the next gate.**

## Next
Independent fit-script review → on CLEAR, confirm the junctional-conductance positive on the FULL
DB (power) and ingest two claims to ORKB: `CLM-SYNPHYS-ECOUPLING-COEFF-UNPREDICTABLE` (negative,
preliminary) and `CLM-SYNPHYS-JCONDUCTANCE-MODESTLY-TYPE-PREDICTABLE` (modest positive, small-N,
preliminary), both provenance-backed to the MEDIUM DB `gap_junction` table.

---
## SUPERVISOR FINALIZATION — independent script review applied (2026-11-26)
**Review verdict: CHANGES-REQUIRED.** The junctional-conductance "positive" (R²≈0.14–0.19) is **RETRACTED** — it is a **cell-size / input-resistance confound on a derived target, not coupling biology**. The reviewer showed `junctional_conductance ≈ coupling_coeff_pulse / Rin_post` algebraically (`log(jc) = 1.04·log(cc) − 1.00·log(Rin_post)+0.10`, in-sample R²=**0.9994**). Postsynaptic input resistance is strongly type-predictable (cre→log(Rin) R²≈0.42, a long-known interneuron property); after partialling out Rin, cell type explains only ~0.045 of jc. So ~100% of the jc "signal" is type→Rin inherited by a target defined as cc/Rin. The "largest type-predictable functional signal across M4/M5/M6" claim is **withdrawn**.
**PROMOTED (ORKB): only the clean negative** — the electrical-coupling COEFFICIENT (`coupling_coeff_pulse`) is NOT type-predictable (held-out R²≤0; ~96% within-type), joining M4 weight and M5 STP. Small-N (292 connections / 151 experiments) honest caveat; full-DB confirmation is the next step; mammalian mechanism-testing.

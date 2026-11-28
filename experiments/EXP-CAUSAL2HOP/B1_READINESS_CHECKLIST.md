# B1 — Collaboration Readiness Checklist (WP-A)

**Date:** 2026-11-25 · **Companion to:** `B1_SCIENTIFIC_VERIFICATION.md`, `B1_MEASUREMENT_REQUIREMENTS.md`, `B1_RISK_REGISTER.md`.
Independent-verification readiness gate for `docs/OBRI_B1_COLLABORATION_PROPOSAL.md`. Status: ✅ ready / ⚠ ready-with-recommended-fix / ❌ blocker. **No BLOCKERs found.** DO-NOT-SEND stands; owner decides contact.

---

## 1. Scientific-claim readiness

| # | Item | Status | Evidence (recomputed) |
|---|---|---|---|
| 1 | Motif set regenerates reproducibly | ✅ | `relay_motifs_gen_v4.py` → byte-identical to committed `relay_motifs_v4.json` |
| 2 | 27 PRIMARY, 11 sole-relay / 16 multi | ✅ | recomputed from regen |
| 3 | Twin f≈0 (max\|f_twin\|=0.024) | ✅ | 0.0241 over PRIMARY |
| 4 | Propagation \|f\|≈1 (mean\|f_null\|=0.828, min 0.507) | ✅ | 0.8278 / 0.5070 |
| 5 | G3 pooled power >0.99 at ~8–10×5–6 | ✅ | `causal2hop_power.py` re-run → 1.000 |
| 6 | Perturbation 10/27 vs passive 0/27 identifiable | ✅ | recomputed `nansum` from committed JSON |
| 7 | Median SNR 1.38 (over 19) AND 0.40 (over 27) both stated | ✅ | recomputed 1.379 / 0.395; both present in §2-G2 |
| 8 | Prior-spread (σ) dependence stated + correct | ✅ | ratio 0.623 (≈ stated 0.624); at threshold at σ1.0 |
| 9 | Delta-method + ICC robustness holds | ✅ | 11/27 (corrected factor); 12/10/10 across ICC |
| 10 | "~⅓ of n_inter≥2 saturate" scope | ✅ | 5/15 defined multi not identifiable |
| 11 | corr(f_SR,f_null)=0.947 labeled to correct set | ⚠ | **0.947 is 46-candidate-set; PRIMARY=0.73** — relabel (F-A) |
| 12 | median f_twin figure labeled to correct set | ⚠ | **+0.0006 is candidate-set; PRIMARY=+0.0002** — relabel (F-B) |

## 2. Honesty-guardrail readiness

| # | Item | Status |
|---|---|---|
| 13 | No whole-nervous-system reconstruction / WBE claim | ✅ (§6, §7) |
| 14 | identifiability ≠ reconstruction; sensitivity ≠ reconstruction | ✅ (shuffle null 0.178>0.120 disclosed) |
| 15 | G2 = simulation-only hypothesis, secondary, not a result | ✅ (§2-G2, §8.2) |
| 16 | Asymmetric twin-FALSIFICATION (f≈0 never confirms) | ✅ (§2-G3, §3, §7) |
| 17 | Preprints (Creamer LDS, Sale & Richardson) flagged | ✅ |
| 18 | Silencing efficacy + sign is a HARD pre-condition | ✅ (§4) |
| 19 | Data exhaustion is SCOPED, not absolute | ✅ (§7) |
| 20 | No "measured weights will succeed" claim | ✅ |

## 3. Design / statistical readiness

| # | Item | Status |
|---|---|---|
| 21 | Narrow, pre-registered, falsifiable milestone (MVE) | ✅ |
| 22 | Frozen GO / BOUNDED-NEGATIVE decision rule | ✅ |
| 23 | Pilot survives realistic degradation (G3) | ⚠ survives for η≳0.5; add **efficacy-contingent N escalation** (η∈[0.4,0.5)→N≈15; η<0.4→N≈20 or defer) |
| 24 | MVE powers G3 not G2 (stated) | ✅ (§3, §8) |
| 25 | Off-path control D (f_D≈0) specified | ✅ (f_D≈−0.001 simulated) |
| 26 | Fallbacks for partial coverage / imperfect silencing | ✅ (`B1_MEASUREMENT_REQUIREMENTS.md §3`) |
| 27 | Data specification complete enough for the pipeline | ✅ (`B1_MEASUREMENT_REQUIREMENTS.md §4`) |
| 28 | Analysis pipeline committed + ready to run on arrival | ✅ (§5 of proposal) |

## 4. Governance / boundary readiness

| # | Item | Status |
|---|---|---|
| 29 | DO-NOT-SEND banner intact; no recipient, no send-text | ✅ |
| 30 | Lab-capability ask (collect, not share data) | ✅ (§4) |
| 31 | Frozen receptor-sign run untouched during verification | ✅ (not accessed) |
| 32 | Deliverables are md only; no data committed | ✅ |
| 33 | Proposal itself not edited (fixes flagged for Director) | ✅ |

---

## 5. Pre-send gate (owner-only; not for OBRI to action)

Before any contact (owner decision alone): (a) owner selects recipient + confirms contact is appropriate; (b) owner writes the message; (c) the two relabels (F-A, F-B) and the efficacy-contingent N rule are applied by the Director; (d) the hard silencing-efficacy + sign pilot is agreed as gate #1 with any lab. **None of these is an OBRI action under DO-NOT-SEND.**

---

## 6. Readiness summary

**Scientifically verification-ready (✅), with 3 recommended refinements (all ⚠, 0 ❌):** two set-labeling relabels (corr 0.947 → candidate-set; median f_twin → PRIMARY value) and one decision-rule modification (efficacy-contingent N escalation). Every load-bearing number reproduces from the committed artifacts; the honesty guardrails are intact and correct; the pilot survives realistic stress for the G3 endpoint it is powered for. The proposal does **not** require redesign.

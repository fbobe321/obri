# OBRI Adaptive Biological Mechanism Search Space (WP-D)

**Date:** 2026-11-25 · **Work package:** WP-D (Fleet PRD) · **Resource:** CPU / analysis only (no search run, no GPU, no data committed).
**Governing PRD:** `docs/OBRI_FLEET_PRD_2026-11-25.md` (WP-D). **Deliverable pair:** this spec + the machine-readable
`experiments/search/search_space.json` (the candidate-space contract the WP-E search engine consumes).

**Builds ON (does not re-derive, cites):**
- The modular B0–B7 architecture `experiments/EXP-WORM/modular/` (toggleable `SignalingModule`s wrapping the validated
  `ConnectomeNS`; `ModuleConfig` control surface; fail-closed `sign_policy`; `param_provenance`; `bio_state`). The search
  **reuses** this layer; it does **not** rewrite `closedloop/` and does **not** duplicate the FROZEN GPU receptor-sign
  experiment (`gpu/worm_infer.py`, `measured_constraint.py`, `worm_addprop_run.py` — read-only).
- The F1–F8 biofidelity matrix `docs/ri/biofidelity_registry.json` + `docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (the
  mechanism→gap mapping, the ICR-vs-MMB dichotomy, the ranked falsifiable hypotheses H1–H6).
- ORKB prior-art (`orkb.mechanism` = F1–F8 verbatim; `orkb.claim` / `orkb.measurement`, `.20:5432` `orkb_ro`, read-only):
  receptor-sign/CeNGEN (Taylor 2021 × Fenyves 2020), neuropeptide/Ripoll-Sánchez 2023, OpenWorm/c302/Izquierdo/BAAIWorm,
  measured-weight exemplars (Allen SynPhys / MICrONS), the frozen negatives (CELEGANS01/02/03-H5, SNSR-01/02).

> **Honesty (binding).** M1–M6 are **working categories**, *not* a claim that exactly six families are sufficient for
> faithful reconstruction. Synthetic recovery ≠ biological reconstruction. Optimization success ≠ predictive gain ≠
> identifiability ≠ mechanistic validation ≠ causal prediction ≠ faithful reconstruction. No parameter range is invented;
> every range carries a provenance tag `[MEASURED] / [INFERRED] / [ASSUMED] / [PLACEHOLDER]` or is marked `ABSENT`. **No
> family has MEASURED per-edge FUNCTIONAL values** — the measured content is structural (counts, gap matrix, NMJ map); the
> named binding gap (efficacy ≠ count, M4) is unresolved and worm-data-blocked.

---

## 1. The six mechanism families (+ two recorded, out-of-initial-scope)

| Family | F-map | Name | Status (representation) | Measured content | Initial scope |
|---|---|---|---|---|---|
| **M1** | F1 | Receptor-specific signaling + synaptic polarity | partial (sign adapter; kinetics absent) | — (sign is `[INFERRED]`) | in |
| **M2** | F2 | Extrasynaptic + neuropeptide / neuromodulatory signaling | absent (minimal OFF module) | — (`[INFERRED]`/`[PLACEHOLDER]`) | in (interface) |
| **M3** | F3 | Realistic neuron electrophysiology / dynamics | partial (correct graded family; uniform 9 scalars) | connectome + graded family `[MEASURED]`; params `[ASSUMED]` | in |
| **M4** | F4 | Functional synaptic strengths (efficacy ≠ count; STP) | partial (count×class scale; no STP) | synapse counts `[MEASURED]`; efficacy `[ASSUMED]`/fitted | in (L1/L2; L3 gated) |
| **M5** | F5 | Internal state / adaptation / plasticity | absent (minimal OFF module) | — (`[PLACEHOLDER]`) | in (interface) |
| **M6** | F6 | Electrical gap junctions | functional (structure + global g) | gap matrix `[MEASURED]`; ggap fitted | in |
| M7 | F7 | Sensory/muscular/environmental coupling (embodiment) | functional loop / NEGATIVE behaviour (0 crawlers) | NMJ map `[MEASURED]` | **out (recorded)** |
| M8 | F8 | Development / slow processes / aging | absent (intentional) | — | **out (recorded)** |

M7/M8 are preserved with their F7/F8 mappings but deferred: M7's bottleneck is the **M4 neural-drive gap** (so embodiment
search is premature), and M8 is not a prerequisite for the short-timescale optogenetic target. Full per-family detail —
parameter ranges, evidence (MEASURED vs INFERRED), species constraints, existing implementations, cost, uncertainties,
interactions, validation endpoints — is in `search_space.json` under `families[]`; the table below is the digest.

### 1.1 Per-family digest

- **M1 (F1).** Modular toggle: `ModuleConfig.sign_policy` (fail-closed) + the reserved `receptor_kinetics` flag (raises if
  enabled — kinetics belong to the frozen GPU experiment). L2: sign-policy choice, CeNGEN threshold (1–4), reversals
  `Eexc/Einh`. Evidence: sign `[INFERRED]` = CeNGEN × Fenyves, coverage **32.3 %** (1199/3709 edges; 11.6 % flip). Negative:
  receptor-sign L2 NO-GO (p=0.33 vs flip-matched), L1 first-hop AP 0.412 < baseline 0.545. Species: worm sign is
  **postsynaptic/receptor-determined** (not presynaptic-NT as in fly). L3-gated: per-edge sign (3709).
- **M2 (F2).** Toggle: `ExtrasynapticModule` (default OFF, `[PLACEHOLDER]` g_extra=0.02/E_extra=0.0 → loud on-enable
  warning). L2: g_extra, E_extra, diffusion-model (3 Ripoll-Sánchez variants), #modulator channels. Evidence: 31,417
  `[INFERRED]` neuropeptide edges (Ripoll-Sánchez 2023); Beets 2023 ligand-receptor `[MEASURED]` in-vitro; Randi 53
  candidate extrasynaptic functional edges `[MEASURED]`. Negative: CELEGANS02 expression-predicted extrasynaptic → w=0.
  L3-gated and **down-weighted**: 31,417 free edges = massive unidentifiability.
- **M3 (F3).** Toggle: graded point model is baseline (`leak`+`chemical`). L2: `Gl` (0.05–0.50), `Vth` (−0.30–0.30), `kw`
  (0.05–0.50), `C`, plus a **coarse cell-class split** (B-type/D-type/command/regenerative-minority) — the H4 lever,
  P-class identifiable from existing data. Evidence: graded (non-spiking) is the **correct** family (gap report Part E —
  do *not* convert to spiking); membrane constants are `[ASSUMED]` BlindGuess priors, in-sample CONSTRAINED, held-out
  NEGATIVE. L3-gated: per-cell ion channels (BAAIWorm gene set `[MEASURED]` but not integrated — D-class, blocked),
  multi-compartment morphology.
- **M4 (F4).** Toggle: `chemical` weights = count×class scale. L2: `gsyn_exc` (0–1.50, CONSTRAINED), `gsyn_inh` (0–1.50,
  **PARTIAL** identifiability), weight-transform (linear/tanh/log). Evidence: counts `[MEASURED]` (Cook 2019); per-edge
  efficacy is the **binding gap** — held-out NEGATIVE (twin amp-Spearman **0.0737** [0.032, 0.113] vs stimulus-only
  **0.1291**; randomized null 0.0206); H5 refuted models-too-simple (richer MLP+multi-hop+gap Δ −0.106 vs stimulus-only).
  L3-gated: **per-edge efficacy (3709)** — this is precisely the unrestricted per-synapse search the staging rule forbids,
  and it is worm-data-blocked (proxy only: Allen SynPhys, >92 % of log|PSP| variance residual to anatomy).
- **M5 (F5).** Toggle: `AdaptiveStateModule` (default OFF, stateful `w`; all `[PLACEHOLDER]`, `E_adapt=−30` is
  convention-coupled). L2: g_adapt, E_adapt, tau_w. `plasticity_rule`=none (ABSENT; worm data-blocked for before→after
  longitudinal fits). L3-gated: per-neuron adaptation, per-synapse plasticity.
- **M6 (F6).** Toggle: `GapJunctionModule` (baseline ON). L2: `ggap` (0–1.00, CONSTRAINED) over `[MEASURED]` Cook 2019 gap
  matrix; innexin-type split (`[INFERRED]`); rectification (ABSENT). Best-represented mechanism; type-resolution is a
  second-order refinement, not a leading cause. L3-gated: per-junction/innexin conductance.

---

## 2. The 3-level parameter hierarchy

| Level | What it is | Encoding (modular layer) | Searchable | Cost | Cardinality |
|---|---|---|---|---|---|
| **L1 — STRUCTURE** | which mechanisms are active (on/off per family + combinations) | `ModuleConfig` enabled flags + `sign_policy` categorical | discrete model-selection outer loop | cheap | ~16 structural combinations |
| **L2 — mechanism-level** | global conductances, release/kinetics models, sign POLICY, neuromodulatory gains, timescales, plasticity hyperparameters | continuous + categorical per active family | primary continuous optimization | moderate | ~27 base dims (~37 with M3 class-split) |
| **L3 — circuit-specific** | individual neurons/synapses/motifs/receptor distributions | high-dim per-element vectors | **GATED** (see §3) | high (GPU) | ~O(4.4×10⁴) if ever unlocked |

**L1** maps 1:1 to the modular control surface: `{leak(always), chemical(required), gap_junction, receptor_kinetics[reserved],
extrasynaptic, adaptive_state}` + `sign_policy`. Every structural candidate must reduce to `ModuleConfig.baseline()` with the
NEW modules OFF — which reproduces the validated `ConnectomeNS` **bit-identically** (the reproduction gate).

**L2** is the current frontier: the frozen `worm_infer` ABC posterior *is* an L2 fit (5/6 params CONSTRAINED in-sample,
`gsyn_inh` PARTIAL) — and it is **held-out NEGATIVE**. L2 ranges are taken from the committed ABC priors
(`worm_infer.py:79–88`, `worm_batch_sim` `DEFAULT_RANGES`), not invented.

**L3** is the per-element layer (per-edge sign 3709, per-edge efficacy 3709, neuropeptide 31,417, per-cell ion channels
~3020, per-junction, per-neuron adaptation). It is **disabled initially**.

---

## 3. Staging rule — how the hierarchy prevents premature per-synapse search

> **Binding rule:** *Do NOT enable unrestricted per-synapse (L3) optimization before identifiability + predictive value are
> established at L1/L2.*

**Why (evidence-grounded).** L3 adds O(10³–10⁴) DOF on a channel whose **across-animal reproducibility ceiling is
ρ ≈ 0.11–0.18** (intra-animal 0.61; animal idiosyncrasy ≈ 4.55× the reproducible signal). The L2 fit is already held-out
NEGATIVE and the convergent **H5** result shows that adding capacity (MLP + multi-hop + gap + nonlinearity) without new
MEASURED biology makes prediction *worse*. Free per-edge L3 would overfit in-sample and absorb variance without
generalizing — exactly the failure mode the gap report (Parts E/G, H4 caveat) flags.

**Promotion gates (encoded in `search_space.json::staging_rule`):**
1. **L1 → search L2.** A family may be searched at L2 once active and baseline-reducible (satisfied by construction).
2. **L2 → unlock L3** only when *all* hold: **(a)** the family's L2 parameters are **identifiable** on held-out data
   (WP-F gate F2), **(b)** the family at L1/L2 shows **predictive value** over the matched control baseline on a held-out
   endpoint (WP-F gate F3), and **(c)** a per-element **MEASURED or INFERRED constraint exists** (a receptor table for
   per-edge sign; a measured-efficacy dataset for per-edge weight — the latter is **worm-BLOCKED**, so **M4-L3 stays
   locked** on worm data).
3. **L3 discipline.** Even when unlocked, L3 is entered as a *structured, constrained refinement* (class → motif →
   per-element), carrying the **solution ensemble**, never a single free per-synapse fit; identifiability is re-checked at
   each sub-level.

**ICR before MMB.** The Inadequate-Computational-Representation controls (§5) — within-animal regime (H1), calcium forward
model (H3), baseline/metric, coarse class split (H4) — are evaluated **before** any Measurable-Missing-Biology (L3 /
measured-efficacy) claim is licensed. An MMB conclusion is **not licensed** while the across-animal ceiling stands.

The net effect: the search spends its early budget on the **discrete L1 structural combinations** and the **~27-dim L2**
continuous frontier plus the **ICR control axes** — and is *structurally prevented* from opening the ~44k-dim per-synapse
L3 space until identifiability and predictive value are demonstrated.

---

## 4. Modular-toggle mapping (what the search actually flips)

| Family | L1 flag(s) in `ModuleConfig` | L2 hook | Guard |
|---|---|---|---|
| M1 | `chemical` (+ `sign_policy`); `receptor_kinetics` reserved (raises) | `sign_policy.py` policy + threshold + reversals | fail-closed `SignPolicy` (no silent presynaptic-NT default) |
| M2 | `extrasynaptic` (default OFF) | `ExtrasynapticModule` g_extra/E_extra/diffusion | `require_all_provenanced` (PLACEHOLDER gains) |
| M3 | `leak`+`chemical` (baseline); cell-class split is an L2 expansion | core `p` {Gl,Vth,kw,C} + class split | — (ion-channel module is future) |
| M4 | `chemical` (count×class weights) | `gsyn_exc`/`gsyn_inh`/transform; STP is future | — (STP module absent) |
| M5 | `adaptive_state` (default OFF) | `AdaptiveStateModule` g_adapt/E_adapt/tau_w | `require_all_provenanced` + convention-coupled `E_adapt` |
| M6 | `gap_junction` (baseline ON) | core `p` {ggap}; innexin split | — |

Serialization for search lineage: `bio_state.capture/restore` snapshots a candidate (config + core V/params + per-module
state) bit-identically. The additive `(g, I)` `Contribution` rule guarantees a disabled family cannot silently perturb
another — so L1 toggles and L2 sweeps are clean factorial axes.

---

## 5. Evaluation / regime control axes (NOT mechanism families — ICR, logically prior)

These are the axes WP-F gates on; they are *controls*, exposed to the search so a mechanism's apparent effect is not
confounded by the regime (`search_space.json::controls_and_regime_axes`):

| Axis | Choices | Provenance |
|---|---|---|
| pooling regime | across-animal (committed 145/29) · **within-animal** (leave-one-stimulated-identity-out, H1) | `[MEASURED]` ceiling: intra 0.61 vs across 0.11; idiosyncrasy 4.55× |
| observation model | raw ΔF/F · calibrated-GCaMP forward model (H3) | `[INFERRED]` from published indicator kinetics/nonlinearity |
| baseline/metric | stimulus-only (0.1291) · target-marginal (0.545) · degree-null · randomized-null (0.0206) · flip-matched | `[MEASURED]` marginals / matched nulls |
| leakage guard | train objective bit-identical under held-row corruption (required) | method control |

---

## 6. Per-family validation endpoints + cost (digest)

| Family | Validation endpoint | Cost |
|---|---|---|
| M1 | amp-Spearman; signed-response Spearman; per-edge sign-agreement; flip/degree nulls | L1/L2 CPU; per-edge GPU |
| M2 | (worm-blocked for per-edge) behavioural-state fidelity; H6 idiosyncrasy reduction needs unavailable biosensor | L2 CPU |
| M3 | held-out amp-Spearman; class-split-vs-uniform improvement (H4) | L2 CPU; L3 GPU |
| M4 | held-out amp-Spearman vs stimulus-only + nulls; within-animal (H1); Allen SynPhys proxy (H2) | L2 GPU/CPU; L3 GPU |
| M5 | (none for worm — longitudinal recordings absent) | L2 CPU |
| M6 | held-out amp-Spearman; AVA/AVB synchronization | CPU |

---

## 7. Dimension summary (the WP-E handoff numbers)

- **L1 structure:** 4 optional family toggles + chemical(required) + leak(always) + sign-policy categorical (~3) ⇒
  **~16 structural combinations**.
- **L2 initial searchable:** **~27 base dims** across M1–M6 (M1 ≈ 5, M2 ≈ 4, M3 ≈ 5 [+≈12 under the coarse cell-class
  split], M4 ≈ 3, M5 ≈ 3, M6 ≈ 2) → **~37 dims** with the M3 class-split expansion. Blocked-until-a-module-exists (no range
  invented, marked ABSENT): receptor kinetics (M1), STP/STD (M4), plasticity rule (M5), rectification (M6).
- **L3 gated total:** **~O(4.4×10⁴)** per-element parameters — **disabled initially** by the staging rule.
- **MEASURED vs INFERRED provenance:** MEASURED *structure* (functional params still ASSUMED/fitted): **M3, M4, M6**
  (connectome counts / gap matrix / graded family). INFERRED-only (no MEASURED biological parameter): **M1** (sign = CeNGEN
  × Fenyves), **M2** (Ripoll-Sánchez inferred edges). PLACEHOLDER-only (interface, not fit): **M5**, and the M2 module
  gains. **No family has MEASURED per-edge FUNCTIONAL values** — the binding gap (M4-L3), worm-data-blocked.

## 8. Top mechanism interactions worth searching (ranked, from the gap report)

1. **M4 × eval-REGIME** (within- vs across-animal pooling) — **H1, score 25.** The decisive ICR-vs-MMB fork; no new
   measurement (within-animal re-split of DANDI:001075). Logically prior to any L3 claim.
2. **Observation-model (calcium forward model) × ALL** — **H3, score 15.** Shared omission across all five negatives;
   re-score frozen outputs; a positive partially overturns the whole convergent set.
3. **M3 × M4** (coarse cell-class electrophysiology × conductance scales) — **H4, score 12.** P-class, identifiable from
   existing data.
4. **M1 × M4** (receptor sign × measured/fitted efficacy) — **H2.** The two structural layers; gated behind H1/H3.
5. **M1 × M3 × M6** (sign realized through multi-hop graded + gap propagation) — informative to map; **down-weighted** as a
   rescue path (H5 refuted added-capacity rescue).
6. **M2 × M5** (neuromodulatory/extrasynaptic state × internal adaptation = the idiosyncrasy term) — **H6**, worm-BLOCKED,
   low current priority.

---

*Definition/schema only. No search was run, no GPU used, no frozen fit / ORKB record / protected artifact (`.22`,
forge-train, `.20` ORKB listener) modified; ORKB accessed read-only (`orkb_ro`). MEASURED / INFERRED / MODEL-PREDICTED kept
distinct; no parameter range invented; no mechanism asserted necessary or sufficient; working categories only. Any
consequential use of this space by WP-E/F remains subject to the PRD scientific gates and independent review.*

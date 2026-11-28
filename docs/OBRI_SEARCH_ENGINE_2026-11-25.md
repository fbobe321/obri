# OBRI Adaptive Search ENGINE (WP-E)

**Date:** 2026-11-25 · **Work package:** WP-E (Fleet PRD) · **Depends on:** WP-D (search-space contract).
**Resource:** CPU only. No GPU. **No biological search was run** — the engine is unit-tested on a
synthetic known-answer objective; WP-F benchmarks the method on biology-shaped synthetics + real
endpoints *before* any real/GPU run, and WP-G (the distributed campaign) is gated on WP-F passing.
**Governing PRD:** `docs/OBRI_FLEET_PRD_2026-11-25.md` (WP-E). **Companion:** `docs/OBRI_SEARCH_SPACE_2026-11-25.md`
+ `experiments/search/search_space.json` (the contract this engine CONSUMES).

> **Honesty (binding, baked into the API).** Optimization success != predictive gain != identifiability
> != mechanistic validation != causal prediction != faithful reconstruction. **Synthetic recovery
> (recovering a planted parameter in-silico) != biological reconstruction.** Simulated factorial synergy
> != biological necessity. Every candidate carries `HONESTY_LABELS`; every interaction result carries a
> `COMPUTATIONAL` label; this document and the code state repeatedly that the engine is **NOT validated on
> biology**. These labels travel with the data so no downstream consumer can silently upgrade an
> optimization result into a biological claim.

---

## 1. What the engine is

A **staged adaptive optimization framework** that searches the WP-D C. elegans mechanism space
(M1–M6 families; L1 structure / L2 mechanism params / L3 per-element, the last GATED). It reduces every
candidate to the validated modular layer's `ModuleConfig` (baseline bit-identical) and produces a
reproducible, serializable lineage for the distributed campaign (WP-G).

It **consumes** `experiments/search/search_space.json` as a hard contract:
- only dimensions flagged **`searchable_now: true`** are ever sampled (ABSENT/un-ranged dims — receptor
  kinetics, STP, plasticity rule, rectification — are never exposed);
- only **`scope: "initial"`** families are in the initial search;
- the **L1 → L2 → L3 staging rule** is encoded and cannot be bypassed (L3 stays LOCKED until the
  identifiability + predictive-value + per-element-constraint gates all pass; worm-blocked L3 never opens).

It **reuses** the modular layer (`experiments/EXP-WORM/modular/`) as-is — `ModuleConfig`, `SignPolicy`,
`BioState` — and does **not** rewrite `closedloop/` or duplicate the frozen GPU receptor-sign experiment.

## 2. Package layout (`experiments/search/`)

| File | Role |
|---|---|
| `space.py` | Parse/validate `search_space.json`; enforce `searchable_now`/scope; `StagingRule` (L3 gate); torch-free `ModuleConfig` reduction (`BASELINE_ENABLED_FIELDS`). |
| `candidates.py` | LHS space-filling + alt-hypothesis seeds (H1–H4/ICR) + ORKB-grounded priors; conditional space + staging respected. |
| `bayes_opt.py` | TPE surrogate (mixed discrete/continuous + conditional); density-ratio EI acquisition; sensitivity + support-based uncertainty; random fallback. |
| `halving.py` | Staged fidelity ladder + successive halving; numpy Spearman **rank-validity hook**. |
| `refine.py` | L1 diverse structural frontier → L2 refine → **L3 gated**; `expand_l3` is the only path to L3 content. |
| `interactions.py` | 2×2 factorial contrast + sensitivity for the WP-D ranked interactions; COMPUTATIONAL labels. |
| `lineage.py` | Content-hash `Candidate` ids, parent/root lineage, seed, honesty labels, JSON (de)serialization; lazy `to_module_config()`. |
| `test_search_engine.py` (+`conftest.py`) | 8 toy known-answer unit tests. |

Pure `numpy` (+ optional `scipy` not required). **Does not import `torch` at module load**, so the engine
and its tests run on a CPU box with no torch; `Candidate.to_module_config()` lazily imports the modular
layer only when a live simulator is actually needed (WP-F/WP-G).

## 3. The five components

### 3.1 Candidate generation (`candidates.py`)
- **Space-filling:** Latin-Hypercube (`_lhs_unit`) over the L2 continuous ranges + stratified draws for
  ordinal/categorical dims, cycled across the **L1 structural combinations** (`structural_combos`, 2³ over
  the optional toggles; `receptor_kinetics` is RESERVED and never flipped). LHS chosen over Sobol: no
  external dependency, exact stratification at the small *n* of a cheap screen.
- **Alternative-hypothesis seeds** (`alternative_hypothesis_seeds`): explicit candidates pinned to the
  WP-D ranked interactions — H1 within-animal regime, H3 calcium forward model, H4 coarse class split,
  H2 receptor sign, the stimulus-only ICR control — so the search does not rediscover the controls by luck.
- **ORKB-grounded priors:** the schema `default`s are fitted ABC posteriors / measured methodology; a prior
  seed sits exactly there, plus prior-centred jitter concentrates early budget near the ORKB posterior.
- **Conditional space:** `active_families(structure)` — M1/M3/M4 ride always-on leak+chemical; M6/M2/M5
  are conditional on their toggle. A family's dims appear only when active.

### 3.2 Bayesian optimization (`bayes_opt.py`) — **surrogate: TPE**
**Chosen surrogate: Tree-structured Parzen Estimator (TPE)**, not a GP. Justification: the space is
**mixed** (continuous + ordinal + categorical) and **conditional/hierarchical** (a family's L2 dims exist
only when its L1 toggle is ON). TPE models each dimension with its **own 1-D density built only from the
trials where that dim was present**, so conditional dims need no imputation and mixed types need no kernel
engineering, and the discrete L1 outer loop is handled uniformly. A single GP would have to impute inactive
dims and define a kernel across categorical + conditional axes — awkward and brittle at this cardinality.
Acquisition = the TPE density ratio `l(x)/g(x)` (good-trial density over bad-trial density), the
Expected-Improvement surrogate (Bergstra 2011), which balances exploitation (near good points) against
exploration (regions sparse in bad trials).
- `TPEOptimizer.tell / ask / optimize(...)`; `sensitivity()` (per-dim good-vs-bad separation);
  `predict(cand) -> (ei_logratio, support)`.
- **Fallback (documented):** below `n_startup` observations, or for a dim with no observed good support,
  proposals fall back to the prior (uniform / schema default) — i.e. random search, correct when there is
  nothing to model yet.
- **Honesty:** `support` is an observation-support proxy, **not** a calibrated GP variance.

### 3.3 Successive halving (`halving.py`)
Fidelity ladder `cheap_screen → intermediate → high_fidelity → independent_validation`
(`default_ladder()`); `successive_halving(...)` promotes the top `keep_fraction` each rung.
**Rank-validity hook (the required empirical check):** `check_rank_validity(sample, evaluate, cheap, ref)`
returns the Spearman rank correlation between a cheap rung and a high-fidelity reference on a calibration
sample. ~1 ⇒ the cheap rung ranks like the truth (safe to triage on); ≤ 0 ⇒ the cheap proxy is **deceptive**
and must not control the search. With `validity_guard=True`, every rung below the top is rank-correlated
against the top rung before being trusted; a rung below `min_rank_corr` is recorded in `result.warnings`.
This operationalises the PRD rule that *cheap evals which systematically reject good models must not control
the search*. (The guard **reports**; it never fabricates a better ranking.)

### 3.4 Hierarchical refinement (`refine.py`)
- **L1:** `search_l1` scores every structural combo and keeps a **diverse frontier** — top-k by score PLUS
  a guaranteed representative for each optional toggle ON and OFF, so a structurally-different family (drop
  gap junctions, add extrasynaptic/adaptive) is **never discarded just because it differs** from the favourite.
- **L2:** `refine_l2` runs the TPE optimizer restricted to a fixed structure's active dims.
- **L3 (GATED):** `l3_candidates` asks `SearchSpace.staging.l3_unlocked`; with no WP-F evidence the gate is
  CLOSED and nothing L3 is produced. `expand_l3` is the **only** path to L3 content and refuses unless the
  gate is open. Even when open, L3 is a **structured, constrained refinement** (`L3Plan`: class → motif →
  element, carrying an ensemble, identifiability re-checked at each sub-level), never a free per-synapse fit;
  **worm-blocked** entries (M4 per-edge efficacy, neuropeptide, ion channels, plasticity) never open.

### 3.5 Interaction search (`interactions.py`)
`factorial_interaction(obj, A, B)` computes the 2×2 contrast `f_HH − f_HL − f_LH + f_LL` at the ORKB priors
plus main effects; `rank_interactions` ranks by `|effect|`; `wpd_interaction_pairs()` maps the WP-D ranked
set to concrete dims (H1 gsyn×pooling_regime, H3 gsyn×observation_model, H4 cell_class_split×gsyn,
H2 sign_policy×gsyn, M6 ggap×gsyn). `sensitivity_scan` gives one-at-a-time main effects. **Every output is
labelled `COMPUTATIONAL`** — simulated synergy is not biological necessity, and ICR controls remain
logically prior to any MMB claim.

### 3.6 Reproducible lineage (`lineage.py`)
`Candidate` carries: a **content-hash id** (sha256 over structure + sign_policy + params + any L3 block,
floats canonicalised to 10 dp — content-addressed, so identical points dedup to one id), **parent/root
lineage**, **seed**, the **`structure` = ModuleConfig enabled_fields reduction** (`reduces_to_baseline`
is the bit-identical reproduction gate), **honesty labels**, and optional recorded `scores`. `verify()`
re-hashes for integrity; `save_candidates/load_candidates` are plain JSON (no torch/numpy in the persisted
form) for the WP-G distributed state.

## 4. Public API (quick reference)

```python
from space import load_search_space, GateEvidence
import candidates, bayes_opt, halving, refine, interactions, lineage

ss   = load_search_space()                                  # the WP-D contract
pool = candidates.generate_initial(ss, n=64, seed=0)        # LHS + seeds + ORKB priors

best, score, opt = bayes_opt.optimize(objective, ss, budget=120, seed=0, initial=pool)
sens = opt.sensitivity()                                    # per-param COMPUTATIONAL sensitivity

res  = halving.successive_halving(pool, evaluate, validity_guard=True)   # res.warnings, res.validity
corr = halving.check_rank_validity(pool, evaluate, cheap, reference)     # rank-validity hook

report = refine.hierarchical_search(objective, ss, evidence=GateEvidence())   # L3 closed by default
plans  = refine.l3_candidates(ss.families["M1"], GateEvidence(                 # opens only with evidence
             identifiable_heldout=True, predictive_value_vs_control=True), ss)

ix = interactions.rank_interactions(objective, interactions.wpd_interaction_pairs(), ss)

lineage.save_candidates(pool, "pool.json"); lineage.load_candidates("pool.json")
```

`objective(candidate) -> float` (maximizing) and `evaluate(candidate, rung) -> float` are supplied by the
caller. WP-F provides the synthetic known-answer objective + the identifiability/predictive gates; WP-G
provides the real staged evaluator (per capability-class) and the distributed queue.

## 5. Toy-benchmark results (synthetic; `test_search_engine.py`, CPU, no torch)

All **8/8 pass** (`python3 test_search_engine.py` and `pytest`):

| # | Claim under test | Result |
|---|---|---|
| 1 | engine consumes `searchable_now` + staging rule | ABSENT dims excluded; L3 gate CLOSED by default; baseline matches the modular literal |
| 2 | candidate generation respects the contract | 40 candidates, no ABSENT/L3 leaks, conditional space honoured, baseline reduces bit-identically |
| 3 | **BO beats random** at fixed budget (60) | TPE mean **0.636 > 0.512** random; **7/8** seed wins |
| 4 | **successive halving promotes true top-k** + rank-validity hook | true best survives to the top rung, true top-3 survive the cheap screen; **valid cheap corr 0.99**; **deceptive cheap corr −0.97 flagged** |
| 5 | **hierarchical refinement respects the L3 gate** | default evidence → zero L3; M1 per-edge sign opens on full evidence; **M4 per-edge efficacy stays worm-locked even with all gates passed**; L1 frontier keeps gap-on AND gap-off families |
| 6 | **lineage ids reproducible** under fixed seed | identical id+parent sequences across runs; content-verifies; JSON round-trips; different seed → different design |
| 7 | **interaction search recovers an injected interaction** | top = `gsyn_exc × gsyn_inh`, \|effect\| **4.00** vs next **0.00**; COMPUTATIONAL-labelled |
| — | modular-layer baseline cross-check | skipped here (torch absent); enforced via `BASELINE_ENABLED_FIELDS` literal + runs where torch is present |

**These are synthetic-recovery results. They validate the optimization machinery only — NOT biology.**

## 6. WP-F / WP-G handoff

**WP-F (benchmark + scientific gates — GATES WP-G) must supply and verify:**
1. **F1 known-answer synthetic vs baselines:** a biology-shaped synthetic objective (plant parameters in the
   modular layer; confirm BO > random/grid and successive-halving recovers the planted top-k) — reuse the
   `objective(candidate)` contract. Report synthetic recovery as recovery, not reconstruction.
2. **F2 identifiability** → sets `GateEvidence.identifiable_heldout` per family (posterior width / recovery
   test vs a pre-registered threshold). The engine will **not** open L3 for a family until this is True.
3. **F3 real-data endpoints + controls** → sets `GateEvidence.predictive_value_vs_control` (held-out
   amp-Spearman beats the matched control baseline; stimulus-only / degree / randomized nulls).
4. **Fidelity-ladder calibration:** run `check_rank_validity` on the real evaluators; only promote through a
   rung whose rank-corr vs high-fidelity clears `min_rank_corr`. A failing rung must be redesigned, not trusted.
5. **F4 leakage / F5 interpretation:** keep the leakage guard (train objective bit-identical under held-row
   corruption); enforce the COMPUTATIONAL→biological labelling boundary on every reported interaction.

**WP-G (distributed campaign, GATED on F passing):**
- Consumes `Candidate` JSON as the durable distributed state (content-hash ids = dedup keys; parent/root =
  provenance; `to_module_config()` builds the live simulator on a worker).
- Route by capability-class (Fleet PRD): cheap L1/L2 CPU screens and independent candidates on Class-I GPUs
  (RTX 8000 / RTX 3090); never force equivalence-requiring pooled runs onto non-Class-E GPUs.
- **Bounded pilot first.** L3 remains gated; M4 per-edge efficacy stays worm-blocked until a measured-efficacy
  dataset exists. ICR controls (H1/H3) are evaluated before any MMB/L3 claim.

## 7. Boundaries honoured
CPU only; no GPU; **no biological search run**; no data committed (code + this doc only). Built on the modular
layer (candidates reduce to `ModuleConfig`; baseline bit-identical). No protected artifact touched (frozen
fits, `.22`, forge-train, `.20` ORKB listener); ORKB reused read-only conceptually for grounding priors. The
engine is **not yet validated on biology** — that is WP-F.
```
*No mechanism asserted necessary or sufficient; working categories only. Any consequential use of this engine
by WP-F/WP-G remains subject to the PRD scientific gates and independent adversarial review.*
```

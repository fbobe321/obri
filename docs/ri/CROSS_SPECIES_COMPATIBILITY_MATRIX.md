# Cross-Species Biological Model Compatibility Matrix & Architectural Extension Plan

**Work Package E — Cross-Species Biological Model Audit (PRD v1.0 · WP-E)**
**Date:** 2026-11-24 · **Author:** OBRI Cross-Species Architecture agent ·
**Governing PRD:** `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md` (constraints · F1–F8 · B0–B7 · L1–L6 eval).
**Resource:** CPU-only, read-only. **Design/audit only — nothing launched, nothing validated, no new experiment.**

**Inputs (every claim grounded here; carried, not re-verified from primary source this pass):**
`docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md` (6-layer worm architecture + interface contracts),
`docs/ri/D4_REQUIREMENTS_MATRIX.md` (15 mechanisms → 4 SUPPORTED / 11 UNKNOWN, all measurement-blocked),
`docs/ri/D6_MAMMALIAN_VALIDATION.md` (methodology-transfer prior; species-general data block; SYNPHYS01 done),
`docs/ri/D7_PROJECT_V_ROADMAP.md`, `docs/ri/biofidelity_registry.json` (WP-A machine-readable worm F1–F8 audit by file:line),
`docs/OBRI_DIRECTOR_DECISION_2026-11-24_SHIU2024_CIRCUIT_LEVEL.md` (Shiu B0-SHIU fly reference; L1/L2/L3 lens),
`docs/research/FLY_REGIONAL_COMPARISON.md` (EXP-FLY08 fly forward-model/calcium comparison),
`experiments/EXP-MAMM-NEURON01/{CLOSURE,M2_REANCHOR}.md` (**CLOSED** mammalian single-neuron line).

> **Provenance note.** WP-A's `BIOLOGICAL_FIDELITY_MATRIX.md` and WP-B's `MODULAR_ARCHITECTURE_ADR.md` were **not present in-tree at this pass** (only WP-A's `biofidelity_registry.json` exists). Per PRD WP-E instructions this document proceeds from the committed sources above; where it anticipates those deliverables it says so and should be reconciled if/when they land.

---

## 0. Scope, honesty boundaries, and the one load-bearing claim

**Question (PRD WP-E):** which biological representations **transfer** between **worm (C. elegans)**, **fly (Drosophila)**, and **mammal**, and what common interfaces let species-specific mechanisms live behind a shared contract — **an architectural extension plan, not new experiments.**

**The one load-bearing claim (established in-tree, not asserted here):** what transfers across species is the **scaffold — typed interfaces, the explicit observation model, the measurement-specification framing, and the identifiability / preserve-uncertainty discipline — NOT the biological primitives or their parameters** (D6 §0.1, §4; "there is no single universal neuron equation to carry across"). This is already evidenced cross-species: SYNPHYS01 ran OBRI's measured-vs-proxy framework on mammalian cortex (Allen SynPhys) and EXP-MAMM-NEURON01 confirmed the **same measurement-limited ceiling** on a mammalian single neuron. The matrix below is organized around that claim: for each dimension it separates the **transferable contract** from the **species-bound implementation**.

**Boundaries held in every row (inherited from PRD + D4/D5/D6):**
1. **Represented ≠ Constrained ≠ Validated ≠ Necessary ≠ Sufficient.** Code existing is not validation. No dimension below is claimed validated cross-species.
2. **Methodology transfer ≠ biology transfer ≠ human-brain generalization.** An interface that transfers is a claim about the *scaffold*, explicitly not about parameters, and **never** a human-applicability claim.
3. **MAMM-NEURON01 is CLOSED** (M2 reproduce-ceiling: timing reproduces, amplitude does not; conductance-VC gated; cross-cell data-blocked at 3 all-active cells). Treated as **settled closure — cited, not relitigated**; no reopen implied.
4. **Prediction ≠ reconstruction**; a negative under one model/dataset is scoped to that model, never "mechanism unimportant."
5. **`[MEASURED]` / `[INFERRED]` / `[DATA-BLOCKED]` / `[IN-SILICO]` / `[cross-species]`** tags preserved; no invented measurements or parameters.

**Species reference models (the three "B0" anchors — NOT one ladder):**
- **Worm** = OBRI's digital-worm: single-compartment **graded** point-neuron on Cook-2019 (N=302), **receptor-grounded** synaptic sign (CeNGEN/Fenyves), nominal shared membrane params (`biofidelity_registry.json`; D5).
- **Fly** = **B0-SHIU** (Shiu et al. 2024, Nature 10.1038/s41586-024-07763-9): ~125k-neuron FlyWire central brain, **LIF**, **predicted-NT fixed sign**, weight ∝ connection count × **one global scale**, no learning/state. Validated at **circuit-classification (L1)** = 91%/164 predictions, **not** neural dynamics (L2) (Shiu director decision).
- **Mammal** = Allen Cell Types / Allen SynPhys / MICrONS / Blue Brain: **spiking + active dendrites**, multi-compartment, large channel/receptor repertoire, **measured** functional weights (slice pairs only). Single-neuron line **CLOSED** (MAMM-NEURON01).

> **PRD rule, binding on all of §1–§3:** B0-SHIU is retained **for reproducibility + cross-species comparison only** — it is **not** a rung on the worm ladder, and its LIF default and fixed presynaptic-NT sign **must never** become a worm default (PRD Primary-reference note; Shiu director-decision cautions).

---

## 1. Cross-Species Compatibility Matrix (dimension × {worm · fly · mammal · shared interface})

Columns per species give the **primitive** and its **evidence status**. **Shared-interface** gives the species-general typed contract (the thing that transfers). **Transfer verdict** classifies the dimension as **TRANSFERS (contract-level)**, **SPECIES-SPECIFIC-IMPL (behind shared interface)**, or **SPECIES-UNIQUE (no cross-species analogue)**.

### D1 — Graded vs spiking dynamics (F3 / layer L2)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Primitive | **Graded / non-spiking** single-compartment default; spiking only per-neuron where supported (AWA, RMD, AVL, DVB) `[MEASURED-qualitative]` | **LIF (spiking) for all neurons** (B0-SHIU) — a modeling choice, fly central brain is itself mixed graded/spiking `[INFERRED choice]` | **Spiking + active somatic conductances** default `[MEASURED]` (Allen CC sweeps) | `NeuronModel.step(V, I)→V'` returning a membrane/release trajectory; **default-primitive is a required species-bound field, no cross-species default** |
| Verdict | **SPECIES-SPECIFIC-IMPL.** The `NeuronModel` *contract* transfers; the **default primitive inverts** worm(graded)→mammal(spiking), and fly's global-LIF is neither. This is the #1 contamination axis (§2). |

### D2 — Synaptic signaling / functional weight (F4 / L3a)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Weight source | count-derived / nominal; **functional weight `[DATA-BLOCKED]`** | **∝ connection count × ONE global scale** (B0-SHIU), calibrated on a feeding circuit `[INFERRED]` | **MEASURED** (Allen SynPhys, slice pairs) `[MEASURED, cross-species]` — the only measured source | identity-keyed `ConnectivityObject{pre,post,weight,uncertainty}`; **weight carries a `[MEASURED]`/`[INFERRED]` provenance tag + CI, never a bare scalar** |
| Verdict | **TRANSFERS (contract) + SPECIES-SPECIFIC-IMPL (values).** The identity-keyed weighted-edge contract is fully species-general; **no species has co-registered measured weight + whole-circuit function** (the species-general block, D4/D6). SYNPHYS01: proxies predict *who-connects* (AUC 0.709) not *how-strong* — a transferable measurement-spec result. |

### D3 — Receptor-dependent effects / synaptic sign & kinetics (F1 / L3)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Sign policy | **Receptor-determined** (postsynaptic receptor sets sign; CeNGEN expression → Fenyves ionotropic-polarity rule) `[INFERRED-from-measured-expression]`; **frozen receptor-sign experiment** addresses this | **Predicted presynaptic-NT fixed sign** (B0-SHIU) `[INFERRED]` — the **assumption the PRD forbids transplanting to the worm** | receptor-determined in principle; large receptor repertoire `[MEASURED-vocabulary]` (patch-seq taxonomy) | `SignPolicy` interface: `resolve_sign(edge)→±`; **policy is a REQUIRED species-bound binding with NO default** (worm→receptor, fly→predicted-NT, mammal→receptor/measured) |
| Kinetics | **absent** (instantaneous sigmoid; no receptor temporal filter — `biofidelity_registry.json` F1) | **absent** (acknowledged Shiu omission) | partially measured; `[DATA-BLOCKED]` per-connection | `SynapseKinetics` optional module (rise/decay/desens); off where unmodeled, flagged |
| Verdict | **SPECIES-SPECIFIC-IMPL — highest contamination risk.** The sign *interface* transfers; the **sign-resolution policy must be species-bound and fail-closed.** OBRI's own worm baseline currently falls back to a **presynaptic-NT default** (`worm_infer.py:145-147`) — *structurally the fly assumption* — which the `measured_constraint.SignedForward` receptor override exists to replace (§2.1). |

### D4 — Ion-channel diversity (F3 / L2)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Representation | channel *families* known `[MEASURED-qualitative]`; **quantitative per-cell `[DATA-BLOCKED]`**; one shared ~9-scalar param set across all 302 (`biofidelity_registry.json` F3) | implicit in LIF threshold only (no explicit channels) | **large explicit repertoire** (Allen all-active / Blue Brain) `[MEASURED/modeled]` | `ConductanceSet` map `{channel→(g, kinetics)}` with per-channel provenance + an **identifiability annotation** (which are resolvable from the available measurement) |
| Verdict | **SPECIES-SPECIFIC-IMPL.** Contract (a tagged conductance set) transfers; repertoire and identifiability differ by orders of magnitude. **NI02/03 identifiability discipline is the transferable asset** — MAMM-NEURON01 confirmed cross-species that a hidden conductance is CC-unidentifiable / VC-resolvable, mirroring the worm. |

### D5 — Compartmental / morphological neuron modeling (F3 / L2)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Morphology | **single-compartment / point** (biologically appropriate — worm neurons compact, near-isopotential) `[MEASURED-appropriate]` | **point (LIF)**, morphology omitted (Shiu) | **multi-compartment essential** — active dendrites: NMDA/Ca²⁺ spikes, back-propagation `[MEASURED]`; somatic patch **cannot resolve them** (`[DATA-BLOCKED]`) | `Morphology` interface: compartment graph (degenerate = 1 node for worm/fly); `NeuronModel` consumes it |
| Verdict | **SPECIES-UNIQUE (mammal).** The contract degrades gracefully to a single node for worm/fly, but **active-dendritic nonlinear integration has no worm/fly analogue** and is the dimension MAMM-NEURON01 marked **mostly data-blocked** from somatic data. Do **not** impose multi-compartment structure on the worm as "higher fidelity" — it adds unconstrained DOF with no worm measurement. |

### D6 — Plasticity / adaptive state (F5 / L4)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Status | **`[DATA-BLOCKED]`**; plasticity-rule module **off by default**; in-silico necessity only (BWSI: memory in persistent weight) | **none** (B0-SHIU has no learning / no internal state) | **`[DATA-BLOCKED]`** (activity drift ≠ before→after weight change; Allen longitudinal is drift) | `PlasticityRule` module reading/writing `{weight, release}` over time; **OFF by default, explicit enable**, rule-family swappable |
| Verdict | **TRANSFERS (contract, dormant) — species-general BLOCK.** The *interface* transfers cleanly; **no species has open before→after-conditioning functional-weight data** (D4 #12; the "same block as worm" finding, D6 §4.2). Transfer here is of a **shared gap**, not a shared mechanism. |

### D7 — Neuromodulation / extrasynaptic signaling (F2 / L3b)

| | Worm | Fly | Mammal | Shared interface |
|---|---|---|---|---|
| Representation | **first-class wireless layer** (Ripoll-Sánchez 2023, ~31,417 **inferred** neuropeptide edges); **ABSENT in OBRI sim** (`biofidelity_registry.json` F2); edges `[INFERRED]`, weights `[DATA-BLOCKED]`; measured anchor = ≥53 unc-31 extrasynaptic pairs | **omitted** (acknowledged Shiu limit) | dense neuromodulation + **active glia/astrocytes** `[MEASURED-qualitative]`; GRAB-DA/dLight state sensors `[cross-species, state-not-weight]` | `WirelessNetwork` as a **parallel connectivity object** (own edges/range/τ), **summed into drive — never edits to the synaptic matrix** (D5 L3⟂L1) |
| Verdict | **SPECIES-SPECIFIC-IMPL + SPECIES-UNIQUE sub-parts.** The parallel-wireless contract transfers; **worm neuropeptide density and mammalian glia are species-unique objects**, not drop-ins (D6 §3.4: the worm wireless layer is "a different object, not a drop-in"). CELEGANS02 preserved negative: inferred-edge linear augmentation collapsed to w=0 — scoped, not "unimportant." |

**Cross-cutting transferable layer (all dimensions): the observation model (L6).** The **Vm→Ca→fluorescence forward model is species-general by construction** and already instantiated for two species: worm (EXP-NI04 Ca model) and fly (EXP-FLY08 `calcium_obs.py`, GCaMP6f kernel, parameter-fixed, never fit to data). Mammalian L6 = the patch-clamp amplifier/spike-detection model (D6 §2.4). **This is the strongest clean-transfer result in the matrix** (§3).

---

## 2. The biggest cross-species architectural risk — default-primitive contamination

**Risk (named precisely): a fly/mammal default primitive silently becoming the worm default**, violating the PRD's explicit prohibition ("no fly NT-sign or LIF transplant onto the worm"). Two concrete, in-tree vectors:

**2.1 Sign-policy contamination (present, real).** OBRI's worm **baseline** resolves synaptic sign by **presynaptic NT identity** (`worm_infer.py:145-147`, `worm_batch_sim.py:103-106` — "GABA→inhibitory, else excitatory"). **That is structurally the B0-SHIU fly assumption** (predicted presynaptic-NT fixed sign). It is only corrected by the opt-in `measured_constraint.SignedForward` receptor override (`measured_constraint.py:44-233`), whose coverage is 32.3% of edges with the rest **falling back to the presynaptic default** (`biofidelity_registry.json` F1). The worm's **receptor-determined** sign (the biologically correct policy, and the entire point of the frozen receptor-sign experiment) is therefore **not the default** — the fly-shaped default is. This is exactly the contamination the PRD warns against, already latent in the code as a fallback.

**2.2 Primitive contamination (latent).** A naive "unify the simulators" refactor would make **LIF** (fly) or **active-multi-compartment** (mammal) a shared default `NeuronModel`, transplanting spiking onto a **graded** worm (D1) and unconstrained dendritic/channel DOF onto a point neuron with **no worm measurement to constrain them** (D4/D5). The richer model would look like "higher fidelity" while adding only unidentifiable parameters — the confidently-wrong failure mode.

**Mitigation principle (fail-closed, not fail-silent):** the architecture must make a species' default primitive and sign policy a **required, explicitly-bound field with no cross-species default**, and the loader must **refuse** to instantiate a worm model carrying a fly/mammal primitive rather than silently defaulting. See §4 interface recommendation.

---

## 3. What transfers cleanly vs what needs a species-specific implementation

| Transfer class | Dimensions / components | Why |
|---|---|---|
| **TRANSFERS cleanly (contract-level, species-general by construction)** | **L6 observation model** (worm + fly already built; mammal = amplifier model) · **identity-keyed `ConnectivityObject`** (D2 contract) · **parallel-wireless contract** (D7 contract) · **identifiability / preserve-uncertainty discipline** (NI02/03; cross-species-confirmed by MAMM-NEURON01) · **`PlasticityRule` interface** (D6, dormant) · **measurement-specification framing** (SYNPHYS01) | These are scaffold/measurement objects, not biology. One already has two independent species instantiations (L6: worm+fly). |
| **SPECIES-SPECIFIC-IMPL (shared interface, re-bound primitive)** | **graded↔spiking `NeuronModel`** (D1) · **`SignPolicy`** (D3) · **`ConductanceSet`** (D4) · **functional-weight values** (D2) · **wireless mechanism** (D7) | Same typed contract, different primitive/parameters; **default inverts across species** (graded vs spiking; receptor vs predicted-NT). Must be species-bound. |
| **SPECIES-UNIQUE (no clean cross-species analogue)** | **mammalian active dendrites** (D5; data-blocked from somatic patch) · **mammalian glia/astrocytic signaling** (D7) · **worm neuropeptide-density wireless topology** (D7; Ripoll-Sánchez) · **fly global-scale single-parameter weight calibration** (D2; a fly-specific modeling convenience) | Represented in at most one species; forcing onto others adds unconstrained DOF. Interface accommodates by **degenerate default** (1 compartment, no wireless), never by transplant. |

---

## 4. Architectural extension plan — how B0–B7 accommodates three species without contaminating the worm-primary models

**Principle: one shared set of typed *interfaces* (from D5's L1–L6 contracts); three *species-bound* implementation registries; the B0–B7 ablation family is defined PER SPECIES, never shared as a progression.**

### 4.1 Separation of concerns (the anti-contamination core)
- **Interfaces (shared, species-agnostic):** `ConnectivityObject`, `NeuronModel`, `SignPolicy`, `SynapseKinetics`, `ConductanceSet`, `Morphology`, `WirelessNetwork`, `PlasticityRule`, `ObservationModel` (L6). These carry **no default biology** — only typed input/output contracts + provenance/uncertainty fields.
- **Species registries (bound, isolated):** `worm/`, `fly/`, `mammal/` each bind the interfaces to their own primitives and parameter provenance. **No registry imports another's defaults.** B0-SHIU lives **only** in `fly/` and is tagged `reproduction/comparison-only` per PRD.
- **B0–B7 is per-species.** The worm B0–B7 family (B0 anatomical … B7 embodied) ablates **worm** mechanisms; the fly's B0-SHIU is a **single fly configuration**, not worm-B0; mammalian modules (where open data exists: B4 SynPhys measured-weight = SYNPHYS01; B3 single-neuron = **CLOSED** MAMM-NEURON01) are a **separate mammalian family**. Cross-species comparison happens by running the **same eval ladder (L1–L6) and the same measurement-spec metrics** on each species' own family — **not** by sharing module instances.

### 4.2 The B0–B7 modules as shared interfaces with species-bound implementations
| Module | Shared interface | Worm binding | Fly binding | Mammal binding |
|---|---|---|---|---|
| **B0** anatomical ref | `ConnectivityObject` | Cook-2019 (302) | FlyWire (~125k) | MICrONS / Allen |
| **B1** +gap junctions | `ConnectivityObject.gap` | Cook gap adjacency `[MEASURED-struct]` | omitted (Shiu limit) | present; conductance `[DATA-BLOCKED]` |
| **B2** +receptor sign/kinetics | **`SignPolicy`** (required) | **receptor-determined** (CeNGEN/Fenyves) | predicted-NT (B0-SHIU) **— fly-only** | receptor/measured |
| **B3** +cell-specific graded/conductance | **`NeuronModel`+`ConductanceSet`** | **graded** default | LIF **— fly-only** | **spiking+active** |
| **B4** +functional synaptic physiology | `ConnectivityObject.weight` | `[DATA-BLOCKED]` | count×global-scale | **measured (SYNPHYS01)** |
| **B5** +extrasynaptic/neuropeptide | **`WirelessNetwork`** (parallel) | Ripoll-Sánchez inferred `[INFERRED]` | omitted | neuromod+glia `[cross-species]` |
| **B6** +adaptive state/plasticity | `PlasticityRule` (off-default) | `[DATA-BLOCKED]` | none | `[DATA-BLOCKED]` |
| **B7** embodied | `Body+Env` | BAAIWorm/Sibernetic | — | — |

### 4.3 Hard acceptance criteria (extends D5 §7, cross-species)
1. **No cross-species default.** `NeuronModel` default primitive and `SignPolicy` are **required species-bound fields**; the loader **fails closed** (raises) if a worm config carries a fly/mammal primitive — it must never silently default (directly fixes §2.1/§2.2).
2. **Species registries are import-isolated;** a worm run cannot resolve a fly/mammal default even transitively.
3. **B0-SHIU is quarantined** as `fly/, comparison-only`; it is never a worm rung and its LIF/NT-sign are never reachable from `worm/`.
4. **L6 is mandatory and shared;** every species compares simulated state to data only through its bound `ObservationModel` (Vm never == fluorescence).
5. **Provenance+uncertainty on every parameter**, tagged incl. `[cross-species]`; measured-weight anchors (Allen SynPhys) constrain the **measurement spec**, never supply worm values (D5 §4 caveat).
6. **Cross-species comparison is metric-level, not instance-level:** run the same L1–L6 ladder + measurement-spec metrics on each species' own family; report per species.
7. **No human-applicability claim; MAMM-NEURON01 stays closed** — the mammalian registry carries its closure + reopen-conditions, not a live single-neuron rung.

### 4.4 Concrete interface recommendation (the single highest-value one)
**Make `SignPolicy` a required, species-bound, fail-closed interface — and demote the presynaptic-NT rule from "worm baseline default" to an explicitly-labelled `fly-style fallback` that the worm loader refuses to use silently.**

```
interface SignPolicy:
    resolve_sign(edge) -> {+1, -1}          # no default implementation
    provenance: tag                          # [MEASURED]/[INFERRED]/[cross-species]
# bindings (import-isolated, no shared default):
worm.SignPolicy   = ReceptorDeterminedSign(CeNGEN, Fenyves2020)   # biologically correct worm policy
fly.SignPolicy    = PredictedPresynapticNT(FlyWire)               # B0-SHIU, fly-only, comparison-tagged
mammal.SignPolicy = ReceptorDeterminedSign(patchseq_taxonomy)     # measured/receptor
# the PRESYNAPTIC-NT fallback (worm_infer.py:145-147) is renamed `FlyStyleNTFallback`,
# tagged [INFERRED, cross-species-assumption], and the worm loader RAISES rather than
# falling back to it silently on the 67.7% of edges the receptor table does not cover.
```

**Why this one:** it is the **direct, minimal fix for the already-present contamination vector** (§2.1) — the only place in the live codebase where a fly-shaped assumption is the worm's effective default — it requires no new data, it makes the receptor-sign experiment's purpose structurally explicit (the worm's correct policy becomes the named default, not an opt-in override), and it generalizes the pattern (required species-bound, fail-closed, provenance-tagged) that every other dimension in §1 needs.

---

## 5. Provenance / honesty footer
Design/audit synthesis only. **No experiment run, no data downloaded, no GPU touched, frozen receptor-sign run untouched, no outreach, no human-applicability claim.** All DOIs/PMIDs/file:line refs are **carried** from the committed inputs (D4/D5/D6/D7, `biofidelity_registry.json`, Shiu director decision, EXP-FLY08, MAMM-NEURON01 closure) and **not re-verified from primary source this pass**; input flags preserved (Creamer LDS = preprint; exact peptide–GPCR count not re-verified; in-silico BWSI/NI results = sufficiency for *modelled* circuits; SYNPHYS01/MAMM results are measurement-limited cross-species confirmations, not validations of any mechanism). **Nothing here is claimed validated.** The matrix is a **compatibility/architecture audit**: it says what *could* share an interface and what must not, not what *works*. MAMM-NEURON01 remains **CLOSED**; no reopen is implied or recommended.

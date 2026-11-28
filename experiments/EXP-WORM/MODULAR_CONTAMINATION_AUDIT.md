# MODULAR CONTAMINATION & SILENT-DEFAULT AUDIT (ON-9)

**Scope:** `experiments/EXP-WORM/modular/` only (the modular arms). Audit + bounded hardening.
**Date:** 2026-11-24  ·  **Mode:** CPU-only, no data commits.
**Predecessor:** ON-4 fixed ONE latent cross-species contamination — synaptic SIGN silently
inheriting the fly-style presynaptic-NT default — with a fail-closed, species-bound `SignPolicy`
(`modular/sign_policy.py`). ON-9 systematically checks whether OTHER silent defaults /
unprovenanced parameters / cross-species assumptions of the SAME shape remain.

**Off-limits (read-only, untouched):** the frozen GPU receptor-sign experiment
(`gpu/worm_infer.py`, `measured_constraint.py`, `worm_addprop_run.py`, `gpu/outputs/addprop/`,
.21/.22 GPUs). The ±1 reversal convention lives there and was only *read*, never modified.

**Gate status:** `modular/run_tests.py` — **29 → 38 passed, 0 failed.** All prior 29 tests
(incl. `test_baseline_repro::*` bit-identical + closed-loop) still pass; baseline unchanged.

---

## 1. Method

Enumerated every parameter, default, and assumption in the five modular arms
(`contracts.py`, `modules.py`, `modular_ns.py`, `bio_state.py`, `sign_policy.py`) plus the two
I/O helpers (`io_bridge.py`, `_bootstrap.py`). Each is classified **MEASURED / INFERRED /
ASSUMED / PLACEHOLDER** and marked **silent-default** (bare constructor/registry default, no
explicit choice) vs **explicit+logged**. The contamination test is the sign-default shape:
*a silent default that is a PLACEHOLDER or tied to a convention/species, so a future model
config inherits it blindly.* The classification is encoded machine-readably in
`modular/param_provenance.py::MODULAR_PARAM_INVENTORY` (tests assert it stays in sync with code).

---

## 2. Full parameter / default inventory

### 2.1 Core (baseline) mechanisms — values INHERITED from the validated foundation

These are read from `core.p` / `core.W*` at each step; the modular layer **never re-defaults
them**, so they are NOT new modular defaults and carry no new contamination risk. Their own
provenance (nominal `[INFERRED]` priors) is the foundation's concern, documented in
`BIOLOGICAL_FIDELITY_MATRIX.md`.

| Owner | Param | Value (source) | Class | Silent? |
|---|---|---|---|---|
| `LeakModule` | `Gl`, `El` | `core.p` (connectome_ns.DEFAULT_PARAMS) | MEASURED/inherited | No |
| `ChemicalSynapseModule` | `gsyn` | `core.p` | MEASURED/inherited | No |
| `ChemicalSynapseModule` | `Eexc=+30`, `Einh=-30` | `core.p` (±30 convention) | MEASURED/inherited | No |
| `ChemicalSynapseModule` | sign split `Wc_exc/Wc_inh` | ON-4 `SignPolicy` | INFERRED, fail-closed | No |
| `GapJunctionModule` | `ggap` | `core.p` | MEASURED/inherited | No |
| `contracts.StepContext.activation` | `Vth`, `kw` | `core.p` (shared helper) | MEASURED/inherited | No |

### 2.2 `modular_ns.py` integrator constants

| Param | Value | Class | Silent? | Note |
|---|---|---|---|---|
| `eps` in `Veff=I/(g+eps)` | `1e-9` | MEASURED/inherited | No | **Verified bit-identical** to `connectome_ns._exp_step` `1e-9`. Matched, not a free default. |
| `method` | `"exp"` | ASSUMED | No | Only `exp` accepted; any other value **raises** (explicit). |
| `Iext` fallback | zeros | ASSUMED | No | Benign; matches baseline. |

### 2.3 `bio_state.py`

| Item | Value | Class | Silent? | Note |
|---|---|---|---|---|
| `SCHEMA` | versioned string | ASSUMED | No | Explicit, checked on restore. |
| `restore(strict=True)` | default strict | ASSUMED | No | Fail-closed on name/config mismatch (tested). |
| `torch.load(weights_only=False)` | — | — | — | Minor hardening/security note (see §4, P3); not biological. |

### 2.4 `sign_policy.py` (ON-4) — already hardened

| Param | Value | Class | Silent? | Note |
|---|---|---|---|---|
| `from_demo_coverage(fraction)` | `0.323` | INFERRED | No | Documented receptor coverage (biofidelity F1); **explicitly a demo placeholder table**, tagged `[INFERRED]`, no measured claim. |
| `from_demo_coverage(seed)` | `0` | ASSUMED | No | Determinism only. |
| policy binding | REQUIRED | — | No | Fail-closed; no cross-species default. Already correct. |

### 2.5 NEW placeholder modules — **the remaining silent-default risks**

| Owner | Param | Value | Class | Silent? | Risk |
|---|---|---|---|---|---|
| `ExtrasynapticModule` | `g_extra` | `0.02` | **PLACEHOLDER** | **Yes** | magic number, not fit |
| `ExtrasynapticModule` | `E_extra` | `0.0` | **PLACEHOLDER** | **Yes** | reversal = rest, assumed |
| `AdaptiveStateModule` | `g_adapt` | `0.05` | **PLACEHOLDER** | **Yes** | magic number, not fit |
| `AdaptiveStateModule` | `E_adapt` | `-30.0` | **PLACEHOLDER + convention-coupled** | **Yes** | **silently equals core `Einh=-30` (±30 scale); frozen arm uses ±1** |
| `AdaptiveStateModule` | `tau_w` | `5.0` | **PLACEHOLDER** | **Yes** | time constant, not fit |

---

## 3. Flagged contamination risks (sign-default shape)

**Five silent, unprovenanced defaults**, all in the two NEW, default-OFF placeholder modules
(`ExtrasynapticModule`, `AdaptiveStateModule`). They were each bare constructor defaults with a
`[INFERRED]`-in-docstring note but **no in-code provenance tag and no loud signal on use** — so a
FUTURE config that enabled F2/F5 would inherit them exactly as the sign default was inherited.

The sharpest one is **`AdaptiveStateModule.E_adapt = -30.0`**: it is not just a magic number, it
**silently couples to the core's ±30 reversal convention** (`connectome_ns.DEFAULT_PARAMS`). The
frozen receptor-sign arm uses a **±1** convention (`worm_infer.py:89 FIXED Eexc=1.0, Einh=-1.0`) —
the exact **cross-arm reversal nonuniformity** WP-A flagged (`BIOLOGICAL_FIDELITY_MATRIX.md`
lines 117-118). Within the modular layer the reversal scale is internally uniform at ±30 (so no
*active* bug today), but `-30.0` baked into F5 would silently break if a future config rescaled
the reversals, and it hard-codes a scale choice with zero provenance. **This is the clearest
candidate to contaminate a future config the way the fly-sign default did.**

**Not a risk (verified):** the core params (§2.1) are inherited not re-defaulted; the `1e-9`
epsilon is bit-matched to the baseline (§2.2); `method="exp"` and `restore(strict=True)` already
fail closed; `sign_policy.py` is already hardened (ON-4).

---

## 4. What was hardened vs. listed

### Hardened now (bounded, safe — the ON-4 pattern; zero numeric change → baseline bit-identical)

Added `modular/param_provenance.py` and wired the two placeholder modules to it:

1. **Explicit provenance tags.** Every modular parameter is now a `ParamSpec`
   (value + MEASURED/INFERRED/ASSUMED/PLACEHOLDER + tag + source + `silent_default` +
   `convention`), enumerated in `MODULAR_PARAM_INVENTORY`. `E_adapt` carries an explicit
   `convention="±30 reversal scale … frozen arm uses ±1"` flag.
2. **Loud-on-enable (never silent).** When a placeholder module is **enabled**, its constructor
   calls `warn_unprovenanced_enabled()`, emitting a `WARNING` that names each un-fit default.
   The default-OFF baseline builds these modules DISABLED, so it logs **nothing** and stays
   bit-identical (asserted by `test_baseline_modularns_emits_no_provenance_warning`).
3. **Opt-in fail-closed guard for FUTURE configs.** `require_all_provenanced(modules, acknowledge=…)`
   raises `ParamProvenanceError` if an enabled module still carries an un-acknowledged
   placeholder — mirroring `ModuleConfig.require_sign_policy()`. The frozen `baseline()` path
   never calls it, so existing behaviour is unchanged.
4. **Drift guard.** `test_inventory_matches_actual_constructor_defaults` asserts the audit
   inventory can never silently drift from the real constructor defaults.

**+9 tests** (`modular/tests/test_param_provenance.py`), suite 29 → 38, all green.

### Listed for later (larger — needs data / design, not a bounded CPU fix)

| Pri | Item | Action |
|---|---|---|
| **P1** | `E_adapt=-30.0` convention coupling | When F5 is actually used, derive the adaptation reversal from `core.p` (e.g. tie to `Einh`) or bind it as a REQUIRED species-param — don't hard-code a scale. Flagged + acknowledged-gated now. |
| **P1** | `g_extra, g_adapt, tau_w, E_extra` | Replace placeholders with fit/measured values before any F2/F5 biological run; `require_all_provenanced` blocks an un-acknowledged run. |
| **P2** | Cross-arm ±1 vs ±30 reversal nonuniformity | Document a single canonical reversal convention for the project; the frozen arm is read-only, so reconcile at the config layer, not by editing either arm. (WP-A matrix §Parameter provenance.) |
| **P2** | F2 `ExtrasynapticModule` pooled-mean form | Whole-network scalar pool is a structural placeholder; a real volume-transmission spatial kernel is new-measurement territory (biofidelity F2). |
| **P3** | `bio_state.torch.load(weights_only=False)` | Prefer `weights_only=True` + explicit allowlist once torch version permits, to harden checkpoint deserialization. Non-biological. |

---

## 5. Invariants preserved

- **Baseline bit-identical:** no numeric default changed; placeholder modules remain default-OFF
  and are constructed-but-disabled in `baseline()`, emitting nothing. `test_baseline_repro::*`
  (bit-identical + closed-loop) still pass.
- **Frozen experiment untouched:** no file under `gpu/` or `measured_constraint.py` /
  `worm_addprop_run.py` was read-modified; the ±1 convention there is unchanged.
- **No data commits.** Code + this markdown only.
- **Tests:** 29 (before) → 38 (after), 0 failed.

# EXP-WORM / ADD-MEASURED-PROPERTY — Frozen receptor-sign table + MeasuredConstraint adapter: BUILD & PROVENANCE LOG

**Status:** PREREQUISITE ARTIFACTS BUILT + VALIDATED + FROZEN. **The ~3–4 day gated ABC run is NOT started** (separate gated step). **P0 (owner 2026-11-24).** Working dir `.`.
**Scope of this log:** the two gated prerequisites for the candidate-(b) run per `ADD_MEASURED_PROPERTY_DESIGN.md` (v2, cleared, commit 4d38d4f): the **frozen receptor-expression-derived per-edge sign table** and the **`MeasuredConstraint` adapter + its batched==serial equivalence test**. Build/validate/freeze only; no ABC fits launched.

---

## 1. What was built

| Artifact | Path | Committable? |
|---|---|---|
| Frozen per-edge sign table (derived) | `experiments/EXP-WORM/gpu/receptor_sign_table.npz` | **yes** (small derived input, 12 KB) |
| Provenance + DANDI-independence JSON | `experiments/EXP-WORM/gpu/receptor_sign_table.provenance.json` | **yes** |
| Table builder (reproducible) | `experiments/EXP-WORM/gpu/build_receptor_sign_table.py` | yes |
| MeasuredConstraint adapter | `experiments/EXP-WORM/gpu/measured_constraint.py` | yes |
| Equivalence / M⊇B / null unit test | `tests/test_worm_measured_constraint.py` | yes |

Raw CeNGEN / NT-atlas data are **not** committed — they are delivered by the already-installed, peer-reviewed `wormneuroatlas` Python package (CeNGEN `cengen.h5`/`cengen_021821_*`; Fenyves 2020 supp. `journal.pcbi.1007974.s003.xlsx`). No new raw download was performed; nothing raw is added to git.

---

## 2. Method (candidate (b): connectome-wide receptor-derived POSTsynaptic sign)

For every chemical edge `i→j` in the committed Cook-2019 hermaphrodite connectome — the **exact edge set and neuron ordering `worm_infer.load_data()` uses**, read from the already-exported `outputs/cook_herm.npz` (302 neurons, 3709 chemical edges) — a per-edge sign `s_ij ∈ {+1,−1}` is assigned from the **postsynaptic receptor**:

```
presynaptic NT (Fenyves/Hobert NT atlas)  ×  postsynaptic receptor subunit expression (CeNGEN)
        → Fenyves et al. 2020 NT+R rule
   glutamate → GluCl / AVR (glc-*, avr-14/15)      = inhibitory
   glutamate → cation (glr-*, nmr-*)               = excitatory
   ACh       → nAChR (acr-*, unc-29/38/63, …)      = excitatory
   ACh       → ACh-gated Cl (acc-*, lgc-47/48/49)  = inhibitory
   GABA      → cation (exp-1, lgc-35)              = excitatory
   GABA      → GABA-A Cl (unc-49, gab-1, ggr-*, …) = inhibitory
```

This is the published Fenyves NT+R method, computed via `wormneuroatlas.NeuroAtlas.get_chemical_synapse_sign()` (receptor gene classes from `SynapseSign`; per-class receptor expression from `Cengen`). The potential-synapse sign cube `sign[k, post, pre] ∈ {+1,−1, 0(single-NT conflict), nan(no prediction)}` is collapsed per Cook edge:

- **COVERED** (receptor-derived, `s_ij = +1/−1`): the presynaptic neuron produces a fast transmitter (Glu/ACh/GABA), the postsynaptic neuron expresses matching ionotropic receptors, and the prediction is **non-conflicting** (no opposing-polarity receptors for the same NT and no cross-NT disagreement).
- **UNCOVERED** → **fall back to B's presynaptic default** (`−1` if presyn is GABAergic in the committed 26-neuron set, `+1` otherwise). Uncovered = no prediction (presyn NT unassigned/monoaminergic, or postsyn expresses no matching receptor) **or** conflicting receptors. The fallback guarantees **M ⊇ B** (M can only *add* postsynaptic information, never remove B's presynaptic sign).

**CeNGEN threshold (frozen hyperparameter): `th = 4` (stringent)** — the `wormneuroatlas` default; highest-confidence receptor calls, hence the fewest ambiguous opposing-receptor conflicts and the most *confident* per-edge signs. See the sensitivity table in §4.

**Equal DOF.** The six ABC free params (`Gl, gsyn_exc, gsyn_inh, ggap, Vth, kw`) are unchanged; only the per-edge sign *pattern* is imposed. M and B fit the identical six params.

---

## 3. Coverage and FLIP FRACTION (the genuinely-new information content)

Measured on all **3709** Cook chemical edges, `th = 4`:

| Quantity | Value |
|---|---|
| Covered (receptor-derived sign) | **1199 / 3709 = 32.3%** (681 excitatory, 518 inhibitory) |
| Uncovered → B presynaptic default | 2510 / 3709 = 67.7% |
| **FLIP COUNT** (receptor sign ≠ B presyn default) | **429** |
| **FLIP FRACTION** | **0.1157 (11.57%)** |
| &nbsp;&nbsp;of which non-GABA presyn → inhibitory | 428 |
| &nbsp;&nbsp;of which GABA presyn → excitatory | 1 |

**Flip breakdown by presynaptic dominant NT** (Fenyves atlas): Glu→flip 332, ACh→flip 31, GABA→flip 66. The dominant signal is **glutamate→GluCl/AVR inhibition** (the classic C. elegans glutamate-gated chloride channels) — exactly the postsynaptic structure B *cannot represent* (B calls all non-GABA presynapses excitatory). Example flipped edges: `ADAL(Glu)→AIAL = −1`, `ADAL(Glu)→URXL = −1`, `ADAR(Glu)→PVR = −1`.

> **Power read (honest):** the flip fraction is **11.57% (429 edges)** — **not tiny**. The experiment therefore has meaningful new-information content to test (unlike a near-zero-flip table, which would have limited power). Flips persist at every CeNGEN threshold (2.6%–11.6%, §4), so the result is not an artifact of the threshold choice.
>
> **Honest coverage note:** coverage (32.3%) is **lower than the design's optimistic "~71/3709 uncovered" estimate**. That estimate assumed Fenyves covers ~3638 ionotropic edges; our stricter, *confident, non-conflicting* criterion (plus Cook edges from presynaptic neurons with no assigned fast NT and postsynaptic neurons expressing no matching ionotropic receptor at the stringent threshold) yields 1199 confident signs with 2510 falling back to B. This does **not** weaken M⊇B or the flip-fraction result; it means M differs from B on 429 edges (the flips), with the remaining covered edges (770) agreeing with B's presynaptic default.

---

## 4. CeNGEN-threshold sensitivity (transparency on the frozen choice)

| CeNGEN th | label | covered | coverage | flips | flip fraction |
|---|---|---|---|---|---|
| 1 | liberal | 243 | 6.6% | 95 | 0.0256 |
| 2 | medium | 429 | 11.6% | 217 | 0.0585 |
| 3 | conservative | 945 | 25.5% | 389 | 0.1049 |
| **4** | **stringent (frozen)** | **1199** | **32.3%** | **429** | **0.1157** |

Coverage *rises* with stringency because our "opposing-receptor conflict ⇒ uncovered" rule flags fewer multi-receptor ambiguities when fewer genes pass the confidence bar. `th=4` maximizes the number of *confident* per-edge signs. (Threshold semantics verified directly: th1 liberal = 45.2% of gene×neuron calls nonzero → th4 stringent = 23.2%.)

---

## 5. LEAKAGE-SAFETY — zero held-data access (binding)

The table is a function **only** of CeNGEN expression + the Fenyves NT atlas + the Fenyves rule + the anatomical Cook connectome. It reads **zero** functional/held data.

- The DANDI:001075 (Randi/Leifer) functional recordings and the Randi signal-propagation atlas (`funatlas.h5`, shipped inside `wormneuroatlas`) are **never opened**.
- **Hard guard (in `build_receptor_sign_table.py`):** an `h5py.File` wrapper **raises** on any attempt to open `funatlas.h5`; `NeuroAtlas.load_signal_propagation_atlas` is monkeypatched to a no-op so it is never loaded. Only `cengen.h5` (expression) is read. The build completed with the guard armed and never tripped.
- `train ∩ held` is irrelevant to the table (no identity split is consulted); the table is external to the fit and cannot carry held responses.
- The adapter and unit tests likewise read only the connectome + frozen table — no functional data.

Full machine-readable provenance (sources, accessions, versions, rule, receptor gene lists, timestamp, independence statement, counts) is in `receptor_sign_table.provenance.json`.

**Sources / accessions.** CeNGEN receptor expression: Taylor et al. 2021, *Cell*, `10.1016/j.cell.2021.06.023`, GEO **GSE136049** / cengen.org (via `wormneuroatlas.Cengen`, version 021821). Presynaptic NT identity + NT+R rule + receptor gene classes: Fenyves et al. 2020, *PLoS Comput Biol*, `10.1371/journal.pcbi.1007974` (PMID 33347479), supp. S3 (via `wormneuroatlas.SynapseSign`); NT assignments consistent with the Hobert-lab complete NT atlas (Wang/Hobert et al. 2024, *eLife*, `10.7554/eLife.95402`). Connectome: Cook et al. 2019 hermaphrodite via `cect` (EXP-CELEGANS01 loader), exported to `outputs/cook_herm.npz`.

---

## 6. MeasuredConstraint adapter + equivalence test

**Adapter (`measured_constraint.py`).** Replaces `Forward`'s per-presynaptic-ROW exc/inh masks (`worm_infer.py:145-147`) with a **per-edge** signed chemical matrix built from the frozen table, via `SignedForward(Forward)` (dtype-selectable). It exposes:
- `sign_matrix(mode, seed)` / `make_forward(...)` for the real table (`mode="receptor"`) and the B-default control (`mode="default"`);
- `scramble`/`edge_signs(mode, seed)` for the three attribution nulls:
  - **`plain`** — shuffle the full per-edge sign pattern, preserving the +/− marginal;
  - **`flip_matched`** (the design's PRIMARY control) — keep each presynaptic neuron's default sign, permute *which* postsynaptic targets carry the receptor-driven deviation, **same #flips per presynaptic neuron**;
  - **`degree_matched`** — permute signs only within synapse-count strata (guards against sign ↔ connection-strength/hub-ness).

The adapter imposes the sign pattern only; it does **not** change the six ABC free params (equal DOF). Null re-fitting is the gated run step — not performed here.

**Unit test (`tests/test_worm_measured_constraint.py`) — ALL 8 PASS:**

| Check | Result |
|---|---|
| **batched == serial (float64)** `SignedForward.responses` vs `.responses_batched` | **max_abs_diff = 0.0** (bit-identical; ≪ 1e-12) |
| batched == serial (float32, production path) | max_abs_diff = 2.1e-7 (< 1e-5; float32 rounding) |
| **M ⊇ B bit-identical**: default-sign table reproduces B | masks `torch.equal` (Wc_exc/Wc_inh/Wg) **and** `responses_batched` `np.array_equal` vs base `Forward` |
| receptor table actually differs from B | yes (429 flips; flip mask == where receptor ≠ default) |
| `plain` null preserves +/− marginal | pass |
| `flip_matched` preserves per-presyn flip count; deviations are away from presyn default | pass |
| `degree_matched` preserves marginal | pass |
| nulls deterministic for fixed seed, seed-sensitive | pass |

> The float64 batched==serial equivalence is **exactly 0.0** — the design's requirement (demonstrated, not asserted) that the adapter's per-edge signed-matrix path is numerically consistent batched-vs-serial. (The base `Forward.responses` stores into a float32 output buffer; `SignedForward` honors `self.dtype` end-to-end so the equivalence is exact in float64.)

---

## 7. Status / what remains gated

- **DONE (this step):** frozen sign table + provenance (zero held access, guard armed), adapter, batched==serial equivalence (0.0 float64), M⊇B bit-identical sanity, three nulls implemented + validated, flip fraction = 11.57%.
- **NOT done (separate gated step, director clears):** the ~150+ full-budget ABC fits (B + M + flip-matched/plain/degree-matched nulls, K≥50) and held-out scoring on the locked 29 identities. No GPU fit was launched.
- Director to verify the equivalence test + provenance before clearing the run (per the design's gates).

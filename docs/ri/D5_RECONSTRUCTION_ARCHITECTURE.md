# D5 — Modular C. elegans Reconstruction Architecture (PRD v1.0 · RI-5)

**Date:** 2026-11-22 · **Author:** OBRI Architecture & Synthesis agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (RI-5, 6-layer architecture; RI-6 model ladder).
**Inputs (verified, cited inline):** `docs/ri/CELEGANS_ATLAS.md`, `docs/ri/DATASET_REGISTRY.json`,
`docs/ri/D3_PRIOR_ART_AUDIT.md`, `experiments/EXP-SNSR/SNSR_PRIOR_ART.md`,
`experiments/EXP-SNSR/CREAMER_LDS_REPRO.md`, `docs/MEASUREMENT_REQUIREMENTS.md` (EXP-NI02/03/04),
and the OBRI measurement-sufficiency memories (checkpoint / BWSI / MEASREQ).
**Status:** design-document draft. **DO NOT COMMIT** (director commits). **No code, no experiments, no new data.**

---

## 0. Purpose, scope, and what this document is NOT

This is a **scientifically-justified design document** for a modular architecture capable of
*representing* a C. elegans nervous-system reconstruction. It is a **research framework**, not an
implementation and **not a claim that a functioning worm can be reconstructed from currently
available data.**

**Hard honesty boundaries (held throughout, per PRD §constraints and the D3 audit):**

1. **Behavioral / response prediction ≠ reconstruction.** A model that predicts a held-out response
   better than a baseline is evidence about *one layer under one measurement model*; it is not a
   reconstructed organism. OBRI's own strongest worm positive (SNSR-01: amp-Spearman +0.0225 over
   stimulus-only, first-hop-concentrated — `D3_PRIOR_ART_AUDIT.md`) is explicitly **not** "the
   connectome predicts interventions."
2. **Most layers are NOT reconstructable from available open data today.** This document states, per
   layer, exactly what open data constrains it versus what is **DATA-BLOCKED**, and names the single
   blocking measurement for each. This ties directly to the dominant D3 finding: the portfolio's
   limiting constraint is **data-blockage, not duplication** (8 of 24 audited projects are
   PAUSE/data-gated awaiting owner-secured measurements).
3. **Every layer tags its content `[MEASURED]` vs `[INFERRED]`.** A fitted value that happens to
   reproduce a measurement is not "measured"; an edge inferred from co-expression is not a measured
   edge.
4. **Preserve uncertainty — do not hide an unidentified parameter behind one fitted value.** EXP-NI02/03/04
   (`docs/MEASUREMENT_REQUIREMENTS.md`) is the governing precedent: a hidden membrane state (slow-Na
   inactivation) is **unidentifiable from current clamp** (d′≈2 at the noise floor) yet changes the
   neuron's internal machinery; a single best-fit conductance silently commits to one of several
   observationally-equivalent mechanisms. The architecture must carry the *range*, not collapse it.

**C. elegans-specific framing** that shapes every layer below:
- **Anatomy under-predicts function** — the wiring diagram alone is insufficient (Randi et al.,
  *Nature* 2023, DOI 10.1038/s41586-023-06683-4; Yan et al., *Nature* 2017, DOI 10.1038/nature24056;
  reproduced internally as the CELEGANS01/02/03-H5 negatives, `D3_PRIOR_ART_AUDIT.md`). The
  **neuropeptidergic "wireless" layer** is therefore a **first-class layer (L3), not a correction
  term** (Ripoll-Sánchez et al., *Neuron* 2023, DOI 10.1016/j.neuron.2023.09.043).
- **C. elegans is largely a GRADED (mostly non-spiking) nervous system** — this is a biological fact
  that forces L2 to be graded-membrane / conductance-based by default, with spiking admitted **only
  where biologically supported** (see L2).
- **The dominant open functional dataset is calcium, not voltage and not spikes** — DANDI:001075 is
  whole-brain GCaMP at an ~1.7 s volume rate (`DATASET_REGISTRY.json`). This makes **L6 (the
  measurement/observation model) load-bearing**, not optional: simulated membrane voltage must never
  be equated with calcium fluorescence.

---

## 1. Architecture at a glance — six interchangeable layers (RI-5)

The reconstruction is a stack of **interchangeable modules** behind stable interfaces. Each layer
exposes a typed input/output contract so a mechanism can be **added, removed, swapped, or compared
without rebuilding the rest of the stack** (e.g. replace an L3 "no wireless layer" module with an
"inferred neuropeptide edges" module and re-score, holding L1/L2/L5/L6 fixed — this is exactly the
CELEGANS01 → CELEGANS02 contrast, `D3_PRIOR_ART_AUDIT.md`). Parameters are **evidence-constrained
ranges with a cited source**, never bare point values.

| Layer | What it represents | Default primitive | Data status TODAY | Best reachable ladder rung (today) |
|---|---|---|---|---|
| **L1 Anatomy** | neurons, identity, chemical+gap-junction wiring, anatomical uncertainty, individual variation | Cook-2019 reference connectome + NeuroPAL identity + Witvliet variability band | **SUPPORTED** (reference); individual-specific anatomy **BLOCKED** | M5-capable scaffold |
| **L2 Electrophysiology** | graded membrane dynamics, conductance-based cell models, cell-specific params | graded / conductance-based (c302 NeuroML); spiking only where supported | **PARTIAL / largely BLOCKED** (cell-specific params) | M2–M3 (hand-tuned, not fit) |
| **L3 Chemical signaling (incl. neuropeptide "wireless")** | synaptic transmission + **extrasynaptic neuropeptide network (first-class)** | measured ligand–receptor biochem + CeNGEN expression; **inferred** edges | ligand–receptor + expression **MEASURED**; **edges/weights INFERRED/BLOCKED** | M2 (structure), M3 BLOCKED |
| **L4 Adaptive state** | plasticity, homeostasis, persistent/silent memory state | parameterized plasticity-rule module (off by default) | **DATA-BLOCKED** (no open worm longitudinal/before–after) | M0–M1 only |
| **L5 Body + environment** | soft body, musculature, fluid mechanics, sensory world | **reuse BAAIWorm / Sibernetic — build nothing** | **SUPPORTED** (mechanistic demonstration) | M5 (demonstration, not predictor) |
| **L6 Measurement / observation model** | explicit map Vm/Ca/fluorescence/behavior → observed signal | forward indicator model (Vm→Ca→GCaMP kernel) + behavior readout | **PARTIAL** (indicator kinetics characterizable; worm forward model not fit) | M2–M3 (as emission model) |

**Interface contracts (the thing that makes modules interchangeable):**
- **L1 → L2/L3:** a typed connectivity object keyed by NeuroPAL identity (chemical weight, gap-junction
  conductance, *and an anatomical-uncertainty/variability annotation per edge*). `cect`'s
  `Cook2019HermReader` and `Randi_2023` readers already emit identity-keyed matrices
  (`CELEGANS_ATLAS.md §3`).
- **L2 → L6:** per-neuron membrane trajectory `Vm(t)` and/or graded release signal — **never** a
  fluorescence value. L6 alone converts state to observable.
- **L3 ⟂ L1:** the wireless layer is a **parallel** connectivity object (its own edge set, range
  parameter, time constants), summed into L2's drive — **not** edits to the synaptic matrix. This
  enforces "first-class layer, not correction term."
- **L4 reads/writes L2+L3 parameters over time** (plasticity acts on weights/release); it is **off by
  default** and must be explicitly enabled, because it is DATA-BLOCKED (below).
- **L5 ⟷ L2/L6:** closed sensorimotor loop (muscle drive out, proprio/sensory in). Reused wholesale.
- **L6** is the only layer that emits the quantity a dataset actually records.

---

## 2. Per-layer specification

Each layer below states: **(a)** what it represents, **(b)** the default reusable primitive, **(c)**
evidence-constrained parameter ranges with `[MEASURED]`/`[INFERRED]` tags and citations, **(d)**
interchangeable variants, **(e)** DATA status + the single blocking measurement, **(f)** the model-ladder
rung it can currently reach.

### L1 — Anatomy (neurons, identity, wiring, uncertainty, individual variation)

**(a) Represents.** The 302-neuron (hermaphrodite) cell set; per-neuron **identity** (NeuroPAL); the
chemical-synapse and gap-junction adjacency; **anatomical uncertainty** (edge confidence, sex,
developmental stage); and **measured individual variation** across animals.

**(b) Default primitive — REUSE, don't build.**
- Reference connectome: **Cook et al., *Nature* 571:63–71 (2019)**, DOI 10.1038/s41586-019-1352-7
  (both sexes; chemical + gap-junction). Adjacency SI `.xlsx` is **locally-verified** downloadable
  (4.19 MB, wormwiring.org; `CELEGANS_ATLAS.md §4`, `DATASET_REGISTRY.json`).
- Readers / alignment: **`cect` / ConnectomeToolbox** (`github.com/openworm/ConnectomeToolbox`,
  **MIT**, active; `Cook2019HermReader` + a `Randi_2023` reader → structure↔function in one API).
  **Top reuse candidate for L1** (`D3_PRIOR_ART_AUDIT.md`, "Top 3 resources to integrate" #2).
- Identity substrate: **NeuroPAL** (Yemini et al., *Cell* 184:272–288.e11, 2021, DOI
  10.1016/j.cell.2020.12.012) — the deterministic multicolor landmark strain that makes per-neuron
  identity resolvable in both DANDI:001075 and 000776.

**(c) Parameters + ranges.**
- Wiring adjacency: `[MEASURED]` (EM reconstruction, Cook 2019) — but of **reference individuals, not
  the imaged animal**.
- Individual variation band: `[MEASURED]` — **Witvliet et al., *Nature* 596:257–261 (2021)**, DOI
  10.1038/s41586-021-03778-8 (8 isogenic connectomes across development) supplies an empirical
  across-individual / across-stage variability envelope. Encode wiring as a **distribution/CI per
  edge**, not a single binary, so the "which individual?" uncertainty is preserved rather than
  hidden.
- Identity confidence: `[MEASURED]` graded NeuroPAL confidences (DANDI:001075 discards low-confidence
  ROIs rather than imputing — `DATASET_REGISTRY.json`).

**(d) Interchangeable variants.** Cook-2019 vs White-1986 vs Witvliet-developmental vs a
future individual-specific EM; swap the reader, keep the interface.

**(e) DATA status.** **SUPPORTED** at the *reference* level. **BLOCKED** at the *individual* level:
no functional recording in DANDI:001075/000776 has its **own** EM connectome — every model substitutes
a reference connectome for the imaged animal (the honesty boundary OBRI already enforces in
`CELEGANS00_QUAL.md`; `CELEGANS_ATLAS.md §3` caveats). **Single blocking measurement:** same-animal EM
connectome co-registered to that animal's functional recording (the FISH01 ambition in zebrafish is
the analogue, and it is itself gate-blocked — `D3_PRIOR_ART_AUDIT.md`).

**(f) Ladder rung:** supports up to **M5** (anatomy-to-function benchmark) as a scaffold.

### L2 — Electrophysiology (graded membrane dynamics; conductance-based; cell-specific)

**(a) Represents.** Single-neuron membrane dynamics and intercellular electrical coupling.

**BIOLOGICAL FLAG (load-bearing):** **C. elegans neurons are largely GRADED / non-spiking.** Most
neurons signal by graded potential and tonic/graded transmitter release; a minority (e.g. AWA, AVL,
DVB, RMD-class) show regenerative/action-potential-like events in specific conditions. The default L2
primitive is therefore **graded, conductance-based membrane dynamics**, and **spiking is admitted only
per-neuron where biologically supported** — never as a global default. This is the opposite of a
mammalian-cortex default and must be stated explicitly in any reconstruction claim.

**(b) Default primitive — REUSE.** **c302** (`github.com/openworm/c302`, **MIT**, active) generates
multiscale **NeuroML** conductance-based network models of the 302-neuron system with parameterizable
cell/synapse models (`CELEGANS_ATLAS.md §3`; `D3_PRIOR_ART_AUDIT.md` resources #2). Use it as the
**L1+L2 scaffold** and as the engine for graded membrane dynamics.

**(c) Parameters + ranges — and the identifiability caveat.**
- Channel/conductance parameters: **`[INFERRED]` (hand-tuned / literature-priored), NOT fit to the
  functional atlas.** `CELEGANS_ATLAS.md §3` is explicit: c302/OpenWorm/BAAIWorm biophysical
  parameters are "largely hand-tuned / literature-priored... mechanistic demonstrations, not validated
  predictors of held-out neural responses." Tag the whole L2 parameter set `[INFERRED]` by default.
- **Preserve-uncertainty requirement (from EXP-NI02/03/04, `docs/MEASUREMENT_REQUIREMENTS.md`):** for a
  concrete worked case, a hidden slow-Na inactivation state is **unidentifiable from current-clamp**
  (CC d′≈2–3 at the biological noise floor) while a voltage-clamp hold resolves it (d′≈199 at −50 mV;
  VC/CC contrast ≈68–190×). An intracellular Ca state's τ_Ca **trades off with g_SK** and is
  unrecoverable from the CC spike train, though Ca **imaging** recovers it non-destructively. Lesson
  for L2: **do not collapse an unidentified conductance to one fitted value** — carry the
  observationally-equivalent set, and record which measurement (and whether non-destructive) would
  resolve it. These results are `simulator_agreement`, not measured biology, and are tagged so.

**(d) Interchangeable variants.** graded-only ↔ graded+conditional-spiking ↔ reduced LIF/AdEx (for
speed) ↔ full HH/conductance (for identifiability studies). The EXP-NI01/NI02 framework (LIF vs AdEx
are distinguishable d′ 8–18; accommodation sub-mechanisms are not) is the template for scoring which
variant a given measurement can even distinguish.

**(e) DATA status.** **Largely DATA-BLOCKED** for *cell-type-specific, validated* worm membrane
parameters: C. elegans patch-clamp is sparse and the open functional data is calcium (an **indirect,
slow** readout of membrane state), not voltage. **Qualitatively SUPPORTED** (channel families known
from genetics/WormBase; graded nature established). **Single blocking measurement:** cell-type-resolved
membrane/conductance recordings (voltage-clamp where a hidden state demands it per NI03) for the
identified neuron classes — invasive, with **no non-destructive analog** for membrane-electrical hidden
states (NI02 headline).

**(f) Ladder rung:** **M2–M3** as a *demonstration* engine (reproduces known behaviors); not a
validated held-out predictor of membrane dynamics.

### L3 — Chemical signaling, INCLUDING the neuropeptide / extrasynaptic "wireless" layer (FIRST-CLASS)

**(a) Represents.** Two parallel sub-layers:
- **L3a Wired chemical synapses** — fast transmitter release at anatomical synapses (co-located with
  L1's chemical adjacency).
- **L3b Wireless extrasynaptic / neuropeptidergic network** — volume/diffusion signaling by
  neuropeptides and monoamines, decoupled from the wiring diagram. **This is a first-class layer, not a
  correction term** — motivated by the convergent finding that anatomy under-predicts function and that
  the neuropeptide network has "high connection density, extended signaling cascades, autocrine foci,
  and a decentralized topology" absent from the synaptic diagram (Ripoll-Sánchez 2023; `CELEGANS_ATLAS.md §2.1`).

**(b) Default primitive.**
- L3a: c302 synapse models (conductance-based), identity-keyed to L1.
- L3b: the **neuropeptidergic connectome** — **Ripoll-Sánchez et al., *Neuron* 111:3570–3589.e5
  (2023)**, DOI 10.1016/j.neuron.2023.09.043, PMID 37935195 — as a separate connectivity object with
  its own range parameter and diffusion/decay time constants.

**(c) Parameters — the `[MEASURED]` vs `[INFERRED]` split is the whole point of this layer.**
Per the neuropeptidergic-connectome paper (verified abstract, `CELEGANS_ATLAS.md §2.1`):
- **`[MEASURED]` — ligand↔receptor pairings:** biochemically grounded (deorphanized GPCR–peptide
  biochemistry). The *vocabulary* of who-can-signal-to-whom is experimentally supported.
- **`[MEASURED]` — neuron-level expression:** which neuron expresses which peptide/receptor is measured
  (CeNGEN; Taylor et al., *Cell* 184:4329–4347.e23, 2021, DOI 10.1016/j.cell.2021.06.023).
- **`[INFERRED]` — the specific neuron-to-neuron EDGES:** computed from co-expression of a cognate
  ligand+receptor **plus a diffusion/range assumption**. It is an explicitly **"draft"** connectome.
- **`[INFERRED]`/`[DATA-BLOCKED]` — edge WEIGHTS and dynamics:** the *strength* and time course of each
  extrasynaptic connection is not measured.
- *Not re-verified this pass:* the exact count of biochemically-determined peptide–GPCR pairs (in the
  companion Beets deorphanization work) — **do not cite a number without checking** (`CELEGANS_ATLAS.md §2.1`).
- **Measured anchor for extrasynaptic importance:** Randi 2023 identifies **53 candidate purely
  extrasynaptic neuron pairs via `unc-31`** (`SNSR_PRIOR_ART.md §1B`) — direct measured evidence the
  wireless layer carries real functional signal.

**(d) Interchangeable variants.** no-wireless ↔ inferred-edges (expression-predicted) ↔
measured-edges (future). **Preserve the OBRI negative honestly:** CELEGANS02 added
expression-predicted (Bentley-2016 + inferred) extrasynaptic edges to a *linear twin* and the fitted
extrasynaptic weights **collapsed to exactly 0** — i.e. the **expression-predicted, linear
augmentation is a dead-end for that model class (RETIRE)**, and this is **not** evidence that
extrasynaptic signaling is unimportant (`D3_PRIOR_ART_AUDIT.md`, CELEGANS02 row). The architecture
keeps L3b precisely because the *measured* importance is established while the *inferred edges* failed —
the gap between them is the research target.

**(e) DATA status.** **MIXED:** ligand–receptor biochem + expression **SUPPORTED/MEASURED**; the
**neuron-to-neuron edges are INFERRED** and the **edge weights/dynamics are DATA-BLOCKED.** **Single
blocking measurement:** *measured* extrasynaptic connection strengths (not expression-predicted),
ideally co-registered to the functional atlas — currently **no open dataset** (`D3_PRIOR_ART_AUDIT.md`,
CELEGANS02 "highest-value next").

**(f) Ladder rung:** **M2** for structure (the draft network exists and is reusable); **M3 BLOCKED**
(no measured-weight held-out prediction possible).

### L4 — Adaptive state (plasticity, homeostasis, persistent / silent memory)

**(a) Represents.** Time-dependent change in L2/L3 parameters: synaptic plasticity, homeostatic
set-point regulation, and **persistent "silent" state** that stores learned information without being
visible in current activation.

**(b) Default primitive.** A **parameterized plasticity-rule module that writes L2/L3 weights/release
over time**, **OFF by default**. When enabled, it exposes the rule family (Hebbian / three-factor /
metaplastic / homeostatic) and its parameters as an explicit, swappable choice.

**(c) Parameters — grounded in OBRI's own measurement-sufficiency program, tagged `[IN-SILICO]`.**
The adaptive layer's *requirements* are better characterized than its worm data:
- **Where memory lives:** `[IN-SILICO]` in silent-persistent synaptic state, **not** current
  activation (BWSI-01/03: keep-weight/hide-activation retains behavior; keep-activation/hide-weight
  loses it — `project_obri_bwsi` memory).
- **Minimum synaptic representation:** `[IN-SILICO]` a scalar weight is **not** robustly sufficient;
  the **pre/post (release × receptor) decomposition** is the threshold once a spiking readout or a
  presynaptically-read (Davidson-type) learning rule is involved (BWSI-03). The **presynaptic RELEASE
  factor / functional weight is the single critical gap** (BWSI-08 schema).
- **Causal necessity ≠ correlation:** `[IN-SILICO]` a maximally-correlated but non-causal decoy is
  causally inert; only perturb-and-measure (and, for redundant stores, combinatorial ablation)
  adjudicates (BWSI-02).

**(d) Interchangeable variants.** none / homeostatic-only / Hebbian / three-factor / metaplastic — each
a drop-in module scored against the same held-out protocol.

**(e) DATA status.** **DATA-BLOCKED for C. elegans.** DANDI:001075 is immobilized with **no behavioral
or learning covariates** (`DATASET_REGISTRY.json`); DANDI:000776 has behavior but is **observational,
minutes-scale, not a longitudinal before/after-learning record**. No open worm dataset pairs a
circuit's **pre-learning** and **post-learning** functional weights. **Single blocking measurement:**
same-animal, same-synapse **before→after conditioning** functional-weight recordings (the worm analogue
of the fly-plasticity wall — compartment-resolved before/after conditioning, `D3_PRIOR_ART_AUDIT.md`
Fly-plasticity row; and of BWSI-06's missing alive→preserved validation).

**(f) Ladder rung:** **M0–M1 only** (can be specified and unit-tested in silico; **cannot** be
validated against worm data → cannot reach M3/M4). M4 (longitudinal checkpoint) is explicitly gated on
"only if genuine multi-session data" (PRD_v2.3 ladder) — which does not exist for the worm.

### L5 — Body + environment (soft body, muscle, fluid mechanics, sensory world)

**(a) Represents.** The neuromechanical closed loop: musculature, soft-body mechanics, fluid/substrate
interaction, and the sensory environment that closes the sensorimotor loop.

**(b) Default primitive — BUILD NOTHING; reuse wholesale.**
- **BAAIWorm** (`github.com/Jessie940611/BAAIWorm`, **Apache-2.0**) — biophysically-detailed 302-neuron
  net + lifelike body in a 3D environment; **Zhao et al., *Nature Computational Science* 4:978–990
  (2024)**, DOI 10.1038/s43588-024-00738-w. **The closest published brain+body+environment integration
  to OBRI's ambition** — study its assumptions before any replacement (`CELEGANS_ATLAS.md §3`).
- **Sibernetic** (`github.com/openworm/sibernetic`, PCISPH soft-body + fluid, OpenCL) for
  locomotion/neuromechanics; heavier dependency.
- **OpenWorm** umbrella (`github.com/openworm/OpenWorm`, MIT, active) as the integration hub.
- D3 is explicit: building a worm simulation from scratch would **duplicate mature, permissively-licensed
  tools** and must stay **INTEGRATE, never a build project** (`D3_PRIOR_ART_AUDIT.md`, duplication risk
  #3 and the embodied/virtual-worm row: "explicitly do NOT build a new sim").

**(c) Parameters.** Body/fluid mechanical parameters `[INFERRED]`/literature-priored within each tool;
reused as-is with their published assumptions, not re-fit.

**(d) Interchangeable variants.** BAAIWorm vs Sibernetic vs a disembodied (no-L5) configuration for
pure neural-prediction experiments.

**(e) DATA status.** **SUPPORTED as a mechanistic demonstration** (lifelike locomotion is reproduced).
**Not a validated predictor** of an individual's held-out neural responses — like L2, these are
"mechanistic demonstrations, not validated predictors" (`CELEGANS_ATLAS.md §3`). **Single blocking
measurement (if one wanted L5 to be predictive, not just demonstrative):** simultaneous whole-brain +
high-resolution behavior/posture in the *same* freely-moving animal — partially available in
DANDI:000776 but observational and minutes-scale.

**(f) Ladder rung:** **M5** as a demonstration (embodied behavior reproduced); not M3 as a per-animal
predictor.

### L6 — Measurement / observation model (the explicit map state → observed signal)

**(a) Represents.** The **forward model** from latent biophysical state to the quantity a dataset
actually records: membrane voltage → intracellular calcium → **GCaMP fluorescence**; and neural state →
behavior. **This layer is what makes the whole stack testable against real data**, and conflating its
input with its output is the most common silent error in reconstruction claims.

**HARD RULE (load-bearing):** **do NOT equate simulated membrane voltage with calcium fluorescence.**
The open worm functional data (DANDI:001075) is **GCaMP calcium at ~1.7 s volume rate — a slow,
nonlinear, saturating, indicator-filtered proxy for spiking/voltage, not voltage and not spikes**
(`DATASET_REGISTRY.json`). Any comparison of an L2 `Vm(t)` to that data **must** pass through an L6
forward model (Ca influx + buffering/decay kernel + indicator nonlinearity + volume-rate sampling).

**(b) Default primitive.** A composable forward-observation module:
- **Vm → Ca:** per-spike / graded Ca influx + decay τ_Ca (the EXP-NI04 calcium model is the in-house
  template; `docs/MEASUREMENT_REQUIREMENTS.md`).
- **Ca → fluorescence:** a GCaMP indicator nonlinearity (Hill/saturating `Ca/(Ca+K_d)`) + indicator
  kinetics + the dataset's sampling rate and noise.
- **State → behavior:** an encoding/decoding readout (the CePNEM-style behavior encoding associated with
  DANDI:000776 is the reference point; `DATASET_REGISTRY.json`).

**(c) Parameters + ranges.**
- Indicator kinetics (GCaMP variant K_d, rise/decay): `[MEASURED]` in the probe literature (tag with the
  specific indicator used in the Randi/Flavell preps; **verify the exact variant before citing constants**).
- τ_Ca / buffering: `[INFERRED]` and, crucially, **often unidentifiable from the observable alone** —
  EXP-NI04 shows τ_Ca trades off with g_SK in CC but is recoverable **non-destructively by Ca imaging**
  (`docs/MEASUREMENT_REQUIREMENTS.md`). This is a direct argument that L6 is not a nuisance wrapper but a
  place where identifiability is won or lost.
- **Why this layer is not optional even for strong published models:** the Creamer LDS
  (`CREAMER_LDS_REPRO.md`) operates in the **calcium/observation space** with emissions = identity and a
  latent/observed split via Kalman smoothing — i.e. it *implicitly* adopts a (linear) measurement model
  rather than predicting voltage. OBRI reproduced its held-out-animal headline (connectome-constrained
  STAM relative corr **0.81** vs paper ≈0.92; shuffled **0.23**; AVER held-neuron reconstruction **0.9203**,
  exact) **from shipped models, 0 bytes downloaded** — a concrete, reusable L1→function baseline that
  already lives in observation space. Making L6 **explicit and swappable** (rather than baked into a
  model's emission assumption) is the architectural contribution.

**(d) Interchangeable variants.** identity/linear emission (Creamer-style) ↔ nonlinear GCaMP forward
model ↔ spikes-available (counterfactual) ↔ behavior-readout. Swapping L6 while holding L1–L4 fixed
measures how much of a result is biology vs observation model.

**(e) DATA status.** **PARTIALLY SUPPORTED:** indicator kinetics are characterizable from probe
literature and the paired stim+calcium structure of DANDI:001075 constrains the forward map; **but a
worm-specific, validated Vm→fluorescence forward model is not fit**, and the calcium→voltage inverse is
fundamentally ill-posed at 1.7 s resolution. **Single blocking measurement:** simultaneous
voltage(or spikes) + calcium in the same identified worm neurons, to *calibrate and validate* the
forward model instead of assuming it.

**(f) Ladder rung:** **M2–M3** as an emission model attached to L2 (the Creamer reproduction is a
concrete M2 anchor in observation space).

---

## 3. The OBRI model-ladder (M0–M6, RI-6) — mapping layers to testable rungs

So the architecture is **testable, not aspirational**, each layer maps to the rung it can currently
reach. The ladder (per PRD v1.0 RI-6 and the PRD_v2.3 operational form) is a **data-/evidence-gated**
progression, not a calendar:

| Rung | Definition (RI-6 / PRD_v2.3) | Whole-stack status |
|---|---|---|
| **M0** | anatomy-only / structural scaffold + specified mechanisms, no fit | **Reached** (c302+cect scaffold; L1 reference) |
| **M1** | real, licensed, accessible dataset verified (≥1 downloaded/inspected) | **Reached** (DANDI:001075 locally-verified) |
| **M2** | published baseline reproduced | **Reached** (Creamer LDS headline reproduced, `CREAMER_LDS_REPRO.md`) |
| **M3** | held-out neural reconstruction beats simpler baselines | **Partial** (SNSR-01 bounded +0.0225, first-hop; SNSR-02 beyond-first-hop **not run**) |
| **M4** | longitudinal checkpoint — **only if genuine multi-session data** | **BLOCKED** (no longitudinal worm data) |
| **M5** | anatomy-to-function benchmark (does structure beat simpler baselines?) | **Partial / contested** (anatomy under-predicts function; structure helps weakly, first-hop) |
| **M6** | integrated checkpoint (reconstruct + continue) | **Aspirational / BLOCKED** (gated on L2/L3/L4 measurements) |

**Per-layer ceiling today (the honest bottom line):**
- L1 anatomy → scaffold for **M5**; individual-specific anatomy blocks true M5/M6.
- L2 electrophysiology → **M2–M3 as demonstration**, not validated prediction (params `[INFERRED]`).
- L3 wired synapses → M2; **L3 wireless → M2 structure, M3 BLOCKED** (edges inferred, weights unmeasured).
- L4 adaptive state → **M0–M1 only; M3/M4 DATA-BLOCKED.**
- L5 body/env → **M5 demonstration** (reused), not a per-animal predictor.
- L6 measurement model → **M2–M3** emission model (Creamer anchor).

**The composite verdict:** the *stack as a whole* is **at M2, reaching toward a contested M3/M5** on a
single layer (L1→function, in observation space), with **L4 fully data-blocked and L2/L3-weights
data-blocked.** A "reconstructed C. elegans" (M6) is **not** supportable from open data today.

---

## 4. Reuse recommendations (concrete — reuse over build)

Per the D3 "Top 3 published resources to INTEGRATE" and the atlas reuse assessment:

| Need | **REUSE (recommended)** | License / status | Role in the stack |
|---|---|---|---|
| L1 anatomy reader + structure↔function alignment | **`cect` / ConnectomeToolbox** | MIT, active | `Cook2019HermReader` + `Randi_2023` reader → identity-keyed L1 |
| L1+L2 conductance-based scaffold | **c302** | MIT, active | NeuroML graded-membrane network generator |
| L3 wireless layer structure | **neuropeptidergic connectome** (Ripoll-Sánchez 2023) + CeNGEN expression | published / open | draft extrasynaptic edge set (inferred) + measured ligand-receptor vocabulary |
| L1→function **baseline in observation space** | **reproduced Creamer LDS** (`Nondairy-Creamer/Creamer_LDS_2024`) | MIT | strongest published connectome-constrained baseline (0.81 rel-STAM reproduced) |
| L5 body + environment | **BAAIWorm** (primary) + **Sibernetic** + **OpenWorm** hub | Apache-2.0 / OpenCL / MIT | build nothing; study BAAIWorm assumptions first |
| L2/L3 **measured functional weights** (cross-species anchor only) | **Allen Synaptic Physiology** (Campagnola 2022, DOI 10.1126/science.abj5861) + **Dürst 2022** optical-quantal (Zenodo 6997651) | open | **only open MEASURED functional-weight sources — mammalian, cross-species**; anchor the *measurement spec*, not worm values |

**Explicit "do NOT build":** a worm body simulator, a connectome reader, or a conductance-network
generator — all exist, are permissively licensed, and are maintained (`D3_PRIOR_ART_AUDIT.md`
embodied/virtual-worm row; duplication risk #3).

**Cross-species honesty caveat on the measured-weight anchor:** Allen SynPhys and Dürst are
**mammalian/cortical and molluscan-optical**, *not* C. elegans. They are the only open sources of
**measured** functional synaptic weights and release statistics (`D3_PRIOR_ART_AUDIT.md` SYNPHYS01 /
DURST01), so they constrain the **measurement-specification** question (what must be measured to pin a
functional weight — SYNPHYS01: proxies predict who-connects AUC 0.709 but not how-strong) but supply
**no worm parameter values.** Tag any use `[MEASURED, cross-species]`.

---

## 5. Data-SUPPORTED vs DATA-BLOCKED — the whole-stack honest summary

**Data-SUPPORTED today (open data meaningfully constrains the layer):**
- **L1 anatomy (reference level)** — Cook connectome, NeuroPAL identity, Witvliet variation band.
- **L5 body + environment** — reusable, mechanistically demonstrated (BAAIWorm/Sibernetic).
- **L3 partial** — ligand–receptor biochemistry + CeNGEN expression (the wireless *vocabulary*).
- **L6 partial** — indicator kinetics + paired stim/calcium structure (the forward model can be
  specified, not yet validated).

**DATA-BLOCKED today (no open data to constrain; layer is specified in silico or inferred only):**
- **L2 cell-specific membrane/conductance parameters** — sparse worm ephys; functional data is slow
  calcium, not voltage; hidden membrane states are CC-unidentifiable (NI02/03).
- **L3 neuron-to-neuron extrasynaptic EDGES and WEIGHTS** — edges inferred (draft), weights unmeasured;
  the expression-predicted augmentation already failed in a linear model (CELEGANS02 RETIRE).
- **L4 adaptive state** — no open worm longitudinal / before→after-learning functional recording.
- **L1 individual-specific anatomy** — no same-animal EM + function.

This is the direct, per-layer expression of the D3 thesis: **the dominant constraint on OBRI's worm
flagship is data-blockage, not duplication.** Four of six layers have a load-bearing block, and the two
most mechanistically decisive layers for the "anatomy under-predicts function" problem (**L3 wireless
weights** and **L4 plasticity**) are both blocked.

---

## 6. The single highest-value missing measurement across the whole stack

Three independent OBRI lines converge on the **same** bottleneck:
- the worm negatives (CELEGANS01/02/03-H5): anatomy + *inferred* extrasynaptic structure cannot predict
  held-out responses;
- the measurement-sufficiency program (BWSI/SYNSNN/MMCOMBO/DURST): the **presynaptic release factor /
  functional weight** is the one channel that stays unrecovered, and **structural preservation ≠
  functional-information preservation**;
- the wireless-layer finding (Ripoll-Sánchez 2023): the extrasynaptic edges that most plausibly close
  the anatomy-function gap are **computationally inferred, not measured.**

**→ Single highest-value missing measurement:** a **measured functional connection strength — synaptic
*and* extrasynaptic/neuropeptidergic (release × receptor) — co-registered to the functional
response atlas in the same preparation.** Concretely for the worm: *measured* (not expression-predicted)
extrasynaptic edge weights obtained in, or cross-registered to, the Randi-style single-neuron
stimulation + whole-brain response assay — so the inferred L3b network can be replaced by a measured one
and the "anatomy under-predicts function" gap can be attributed to a *measured* wireless layer rather
than an inferred one.

This measurement would simultaneously **unblock L3 (measured wireless weights), de-risk L2 (a measured
functional-weight target), and enable a genuine M3/M5 test** of whether structure-plus-measured-wireless
predicts held-out causal responses. It is the worm-specific instance of OBRI's already-identified
cross-species gap (SYNPHYS01/DURST01/BWSI-08: "pair measured weights with whole-circuit function"). It
is **owner-gated** — OBRI cannot acquire it autonomously (no wet-lab, no private-data purchase, no
outreach without approval; PRD §constraints).

---

## 7. Architecture rules — restated as acceptance criteria

A conforming implementation (future, director-authorized) must satisfy:
1. **Interchangeable modules** — any layer's mechanism can be swapped behind its interface and re-scored
   without rebuilding other layers (the CELEGANS01↔02 and L3-on/off contrasts are the canonical tests).
2. **Evidence-constrained ranges with citations** — every parameter carries a source and a range, tagged
   `[MEASURED]` / `[INFERRED]` / `[IN-SILICO]` / `[DATA-BLOCKED]` (and `[cross-species]` where applicable).
3. **Preserve uncertainty** — unidentified parameters are carried as observationally-equivalent sets or
   CIs, never collapsed to one fitted value (NI02/03/04 precedent).
4. **L6 is explicit and mandatory** — no comparison of simulated state to data without passing through a
   declared observation model; simulated Vm is never compared directly to fluorescence.
5. **Every layer maps to a ladder rung** and states whether it is reached, partial, or blocked (§3).
6. **Reuse before build** — L1/L2 (cect/c302), L5 (BAAIWorm/Sibernetic), the Creamer LDS baseline, and
   the Allen/Dürst measurement-spec anchors are adopted, not re-implemented.
7. **No claim of reconstruction from prediction** — a held-out win is a layer-and-measurement result;
   "reconstructed worm" requires M6, which is data-blocked.

---

## 8. Provenance / honesty footer

Design-document synthesis only. **No code written, no experiment run, no data downloaded, no git commit
(director commits).** All DOIs/PMIDs/repos/datasets are carried from the verified inputs
(`CELEGANS_ATLAS.md`, `DATASET_REGISTRY.json`, `D3_PRIOR_ART_AUDIT.md`, `SNSR_PRIOR_ART.md`,
`CREAMER_LDS_REPRO.md`, `docs/MEASUREMENT_REQUIREMENTS.md`) and are **not re-verified from primary
source in this pass** — where an input flagged an unverified detail (e.g. exact peptide–GPCR pair count;
Creamer = **preprint, not peer-reviewed**; WormBase release id blocked), that flag is preserved here.
This is a **research framework**: most layers are **not reconstructable from available data today**, and
the blocking measurement for each is named per layer (§2) and for the stack as a whole (§6).

# EXP-WORM D2 — Failure → Cause Map: Parameter-Identifiability vs Missing-Mechanism vs Missing-Measurement

**Campaign:** P0 Digital Worm · Track D2 (analysis/intelligence, CPU, parallel — does NOT touch C-GPU or A-track runs).
**Date:** 2026-11-23 · **Author:** OBRI Scientific-Intelligence agent.
**Scope:** Map the digital worm's CONCRETE current failures (A3 closed-loop buckling + the general fidelity gap) to causes, and classify each cause as **(P) parameter-identifiability gap** — fixable by inference on EXISTING data — vs **(M) missing mechanism/structure** — needs new biology — vs **(D) missing measurement** — a parameter no existing dataset can constrain. This directly scopes the gated B-INFER experiment and feeds the M7 roadmap.
**Grounds in actual results:** `A3_CLOSED_LOOP.md` + `closedloop/*.py` (read line-by-line), `A1_FOUNDATION_EVAL.md`, `D1_WORM_MODEL_LIT.md`. Does NOT duplicate the broad `docs/ri/` review — cites it where topics are already covered (`D5_RECONSTRUCTION_ARCHITECTURE.md`, `CELEGANS_ATLAS.md`), and the convergent anatomy-under-predicts-function conclusion (`EXP-SNSR/EXP-SNSR-02_RESULT.md`, CELEGANS01/03-H5).
**Status:** research/verification synthesis. **DO NOT COMMIT, no code, no runs** (director commits the md). CPU, no outreach/purchase.

**Evidence tiers:** **[PR]** peer-reviewed · **[CODE]** verified in the committed A3 source this pass · **[DOC]** established in a committed OBRI doc · **[MEASURED]** experimental value.

---

## 0. What the model ACTUALLY is (confirmed by reading the code, not the prose)

Verified in `closedloop/connectome_ns.py`, `bridge.py`, `body.py`, `export_loop_data.py` this pass:

**INCLUDED:**
- Measured Cook-2019 connectome: **chemical count matrix** `Wc[pre,post]` (3709 edges) + **symmetric gap matrix** `Wg` (2196 edges), identity-keyed. [CODE `export_loop_data.py:43,78–86`]
- **GABA sign-split:** a per-neuron `sign` vector (−1 for the 26 GABAergic cells, +1 otherwise) splits the chemical matrix into `Wc_exc`/`Wc_inh`, so DD/VD/RME inhibition IS structurally present. [CODE `connectome_ns.py:77–81`, `export_loop_data.py:46`]
- **Graded (non-spiking) single-compartment membrane model** (Wicks 1996 / Kunert 2014 form): `C dV/dt = −Gl(V−El) + Isyn + Igap + Iext`, graded release `a = σ((V−Vth)/kw)`. Exponential-Euler integrator. [CODE `connectome_ns.py:106–133`]
- **Measured NMJ map** (cect `read_muscle_data`, 956 chemical edges → dorsal/ventral × 24 rows); muscle activation = NMJ-weighted mean of presyn graded activations. [CODE `bridge.py:52–56`]
- **Minimal neuromechanical body:** 24-segment viscoelastic rod, muscle-commanded preferred curvature `θ0 = κ_gain·(A_D − A_V)`, overdamped anisotropic drag (C⊥/C∥=40). [CODE `body.py:69–110`]
- **Proprioceptive feedback:** DB(+)/VB(−) index-tiled local curvature + DVA(mean) injected as `Iext`. [CODE `bridge.py:91–104`]

**OMITTED (confirmed absent — grep for peptide/neuromod/dopamine/serotonin/plastic/adapt/calcium-muscle returns nothing in `closedloop/`):**
- The **31,417 neuropeptide "wireless" edges** cect exposes (Ripoll-Sánchez 2023) — loaded nowhere; only chem+gap are exported. [CODE `export_loop_data.py` loads only `load_cook()` chem/gap]
- Any **neuromodulatory state** (monoamines, peptidergic tone), **plasticity/adaptive state**, **sensory transduction** beyond proprioception.
- **Cell-specific electrophysiology:** every one of the 302 neurons uses the SAME 9 scalar params `{C, Gl, El, gsyn, ggap, Eexc, Einh, Vth, kw}`. [CODE `connectome_ns.py:39–49`] No per-cell / per-class conductances.
- **Muscle activation dynamics:** `θ0` is an INSTANTANEOUS static map of `(A_D − A_V)` — no muscle-calcium low-pass, no length–tension, no activation time constant. [CODE `body.py:79–82`]
- **Functional synaptic weights:** weights ARE raw synapse COUNTS; no measured conductance/efficacy. [CODE `export_loop_data.py:78–81`]

**Every biophysical parameter is `[INFERRED]`/BlindGuess** (DEFAULT_PARAMS, mirroring c302's `SRC: BlindGuess, certainty 0.1`). [CODE `connectome_ns.py:38`, DOC `A1 §2.1`]

---

## 1. The buckling failure → cause map

**The observed failure (A3 §5), stated mechanistically:** under BlindGuess params the loop drives **nearly all motor neurons toward saturation** → `a ≈ 0.99` for BOTH dorsal and ventral pools → the body-drive signal `(A_D − A_V) ≈ 0` everywhere, dominated by small incoherent differences → **high-spatial-frequency buckling (~6.6–8 body-waves vs ~1 real), dorsoventral co-contraction, traveling-wave consistency ≈ 0, no AP phase propagation.** Net displacement exists but is a drag artifact, NOT crawling. Robust across a 3×3 drive sweep. The body was independently verified to crawl under an imposed coordinated wave, so **the bottleneck is the neural drive, not the physics.** [DOC `A3 §5`]

Three things must be fixed to convert buckling → crawl: **(i) DESATURATE** the operating point; **(ii) enforce DORSOVENTRAL ALTERNATION** (anti-phase D vs V); **(iii) establish an AP-PROPAGATING traveling wave** (fix TWC≈0). The candidate causes, classified:

| # | Candidate cause of buckling | In model? | Class | Why | Inferrable from existing data? |
|---|---|---|---|---|---|
| B1 | **Excitability / operating point** `{Gl, Vth, kw, gsyn, tonic AVB drive}` pins neurons at saturation → co-contraction | YES (scalars, BlindGuess) | **P** | Model HAS these; they are the proximate cause of `a≈0.99`. Desaturating is a ~scalar objective. | **Yes** — fit to locomotion kinematics (desaturation + bend amplitude). *The single most-likely fix for co-contraction.* |
| B2 | **No separate GABAergic (DD/VD) inhibitory gain** — inhibition uses the SAME global `gsyn` as excitation; cross-inhibition is the mechanism that enforces D/V alternation | PARTIAL — sign-split present, but no distinct inhibitory conductance | **P** | Adding ONE class-level inhibitory-gain scalar is identifiable; it is the candidate that turns buckling into *alternation*. | **Yes** — 1 extra param, fit to the alternation/anti-phase objective. |
| B3 | **gsyn / ggap balance** — gap junctions synchronize (over-strong ggap → co-contraction); chemical enables sign-differentiated push-pull | YES (two scalars, BlindGuess) | **P** | Both present; their ratio sets synchrony-vs-differentiation. Izquierdo-Beer 2018 identify gap junctions as the inter-unit coordinator. [PR] | **Yes** — 2 scalars, kinematics-identifiable. |
| B4 | **Proprioceptive feedback gain + AP phase/sign** — sets whether local bends PROPAGATE head→tail into a traveling wave | YES (scalar gain=4.0; index-tiling) | **P** (gain/sign) / semi-P (phase) | Model has the gain; Boyle 2012 / Wen 2012 [PR] show proprioception SUSTAINS + propagates the wave. The TWC≈0 failure is most directly a feedback-phase problem. | **Yes** for gain/sign; AP phase partly a tiling-structure choice refinable against Wen 2012 measured range. |
| B5 | **Uniform (non-class-specific) electrophysiology** — one param set for all 302 cells | Structure absent (scalars only) | **P (coarse) / D (full)** | COARSE class split (B-excitability vs D-inhibition vs command) = few params, kinematics-identifiable → P. FULL per-cell biophysics needs per-neuron voltage-clamp (NI03) → **D**. | Coarse: yes. Full per-cell: **no** — measurement-blocked. |
| B6 | **Count-based weights ≠ functional weights** (raw synapse counts as `W`) | Counts used as weights | **P (class-scale) / D (per-edge)** | A low-dim per-class weight-scale rescaling is identifiable (P). Full per-edge functional weights are the convergent binding gap (Randi 2023; SNSR-02; CELEGANS01) → **D**. | Class-scale: yes. Per-edge functional: **no.** |
| B7 | **No muscle activation dynamics** (instantaneous `(A_D−A_V)`→curvature; no Ca²⁺ low-pass / length–tension) | Absent | **M** | A muscle temporal low-pass would cosmetically attenuate high-spatial-frequency buckling, but does NOT create alternation. Body already verified sufficient → not the bottleneck. Boyle 2012 [PR] includes it. | Add only if P-fixes leave residual HF artifact. |
| B8 | **Neuropeptide "wireless" signaling** (31,417 edges, unused) | Absent | **M** | See §2.1 — modulatory (state/turning/local-search), NOT the core undulatory-wave / D-V alternation generator. No evidence it is needed for the buckling fix. | Premature; not for B-INFER. |
| B9 | **Neuromodulatory state / plasticity / non-proprioceptive sensing** | Absent | **M** | See §2.4–2.6 — modulatory or behavior-repertoire, irrelevant to the baseline forward-crawl wave. | Premature. |

**Reading:** the buckling failure is **overwhelmingly P-class.** Every lever needed to break saturation and enforce alternation + propagation (B1–B4, and the coarse slices of B5–B6) is a parameter the current model structure *already has or needs only 1–2 class-level additions of*, and is identifiable from LOCOMOTION KINEMATICS on existing published behavioral data (Fang-Yen 2010, Boyle 2012 viscosity-modulation curve; Izquierdo-Beer gait metrics — `D1 §2.1`). No new biology is required to attempt the fix. The M-class items (B7–B9) have **no evidence of being necessary for the buckling failure specifically** (§2).

---

## 2. Directive mechanism checklist — current status + is incorporation justified NOW?

Each tagged with its CURRENT model status and whether EVIDENCE justifies adding it NOW (a citation is required before recommending incorporation).

### 2.1 Extrasynaptic neuropeptide signaling — **M, NOT justified now**
- **Status:** cect exposes **31,417 neuropeptide edges** (Ripoll-Sánchez 2023, Neuron 111:3570, `CELEGANS_ATLAS.md §2.1` [PR]); the A3 model loads **none** [CODE]. `D5 §L3b` already frames this as a first-class future layer, structure MEASURED / **edges/weights INFERRED-BLOCKED**.
- **Evidence for LOCOMOTION specifically?** The neuropeptide connectome is characterized as a **decentralized, high-density "wireless" MODULATORY layer** (Ripoll-Sánchez 2023). Its documented locomotion roles are **higher-order**: roaming/dwelling state transitions (PDF-1/PDFR-1), local-search body-bend amplitude and reversal/turn dynamics (NLP-12/CKR-2 via DVA), quiescence/arousal — i.e. it MODULATES locomotion, it does not generate the core forward undulatory wave or dorsoventral alternation. The three reference locomotion models that DO produce a validated crawl — Boyle 2012, Izquierdo-Beer 2018, Wen 2012 proprioception (`D1 §1.1–1.3` [PR]) — all generate the wave **without any neuropeptide layer.**
- **Verdict:** **premature complexity for the buckling fix.** 31,417 unconstrained edges would add enormous unidentifiability (parameters no kinematics objective can constrain) for a layer with no evidence of necessity for the specific failure. Add later, evidence-gated, ONLY for the higher-order behavioral repertoire (state transitions, turning), and even then the edges/weights are **INFERRED/BLOCKED** (`D5 §L3b`) → largely D-class.

### 2.2 Gap-junction conductance — **P, already in model, fit it**
- **Status:** present as the symmetric `Wg` matrix scaled by a single BlindGuess `ggap` [CODE `connectome_ns.py:82,112`].
- **Evidence:** Izquierdo-Beer 2018 [PR] identify **gap-junction coupling between motoneuron classes as the key inter-unit oscillation coordinator** (`D1 §1.2`). This is a direct, published, locomotion-specific warrant.
- **Verdict:** **P-class, fit in B-INFER** (the `gsyn/ggap` balance, B3). Not a missing mechanism — a missing *value*.

### 2.3 Cell-specific electrophysiology — **P (coarse) / D (full)**
- **Status:** uniform 9 scalars for all 302 cells [CODE]. `D5 §L2` already flags cell-specific params as **PARTIAL / largely BLOCKED**.
- **Evidence:** real classes differ (e.g. RMD/AWA bistable vs graded B-class); but a FULL per-cell conductance set needs **per-neuron voltage-clamp / patch ephys** (D5 NI03) — not in any existing whole-worm dataset.
- **Verdict:** **coarse class-level split (B-class / D-class / command) = P**, fit now (part of B1/B2). **Full per-cell biophysics = D**, measurement-blocked → M7. Do NOT attempt full per-cell identification from kinematics (unidentifiable).

### 2.4 Neuromodulatory state — **M, NOT justified now**
- **Status:** absent [CODE]. Monoamines (5-HT dwelling/slowing on food; tyramine/octopamine reversal/escape) are MODULATORY — they bias state, not generate the forward wave.
- **Evidence:** no primary source places monoaminergic tone as necessary for baseline forward crawling; its role is behavioral-state modulation.
- **Verdict:** **premature** for the crawl-wave fix. Add evidence-gated only for state-dependent behavior.

### 2.5 Plasticity / adaptive state — **M, NOT justified now**
- **Status:** absent [CODE]. Role = learning/habituation (tap habituation, associative), not the baseline gait.
- **Evidence:** no evidence plasticity is involved in steady forward undulation.
- **Verdict:** **premature; irrelevant to buckling.**

### 2.6 Sensory transduction (beyond proprioception) — **M/D, NOT justified now**
- **Status:** only proprioceptive feedback + tonic AVB drive [CODE]. Chemo/mechano/thermo transduction absent.
- **Evidence:** forward crawling is proprioception-driven and does not require exteroception (Wen 2012; Boyle 2012). Needed later for taxis.
- **Verdict:** **premature** for crawl; roadmap item for behavioral repertoire (and transduction gains are partly measurement-limited → D).

### 2.7 Body mechanics / muscle feedback — **P (body constants) / M (muscle dynamics)**
- **Status:** minimal rod-spring body with instantaneous muscle→curvature map; NO muscle Ca²⁺/activation dynamics or length–tension [CODE `body.py`].
- **Evidence:** Boyle 2012 [PR] includes muscle activation + the viscosity-modulation validation; the A3 body was *independently verified* to crawl under an imposed wave (`A3 §5`), so muscle dynamics is NOT the buckling bottleneck.
- **Verdict:** body spring/drag constants are a **P**-style nuisance to co-fit; muscle activation dynamics is **M** — add ONLY if P-class neural fixes leave a residual high-frequency artifact (evidence: Boyle 2012). It is the lowest-cost M-item (body-side, 1 ODE), not neural biology.

---

## 3. Prioritized recommendation

### 3.1 What B-INFER should fit FIRST (the P-class params most likely to break saturation + enforce alternation)
A **low-dimensional (~6–10 param) fit over a locomotion-KINEMATICS objective** (Fang-Yen 2010 / Boyle 2012 viscosity-modulation curve + Izquierdo-Beer gait metrics: wave number≈1, posterior-propagating phase, speed≈0.14 BL/s, λ≈⅔BL — `D1 §2.1`), **never** to the locked neural eval (M5 stays locked). In priority order:

1. **Excitability / operating-point set** `{Gl, Vth, kw, gsyn-scale, tonic AVB drive}` — sets neurons off saturation so `(A_D−A_V)` can swing. *The single most-likely fix for dorsoventral co-contraction* (cause B1).
2. **GABAergic (DD/VD) inhibitory gain** (a distinct inhibitory conductance, split from `gsyn`) **+ the `gsyn/ggap` balance** — the cross-inhibition + gap-coordination that enforces dorsoventral **alternation** (causes B2, B3; Izquierdo-Beer gap-junction coordinator).
3. **Proprioceptive feedback gain + sign + AP phase** — converts local alternation into a **posterior-propagating traveling wave**, the direct fix for traveling-wave-consistency ≈ 0 (cause B4; Boyle 2012 / Wen 2012).

This is exactly the GPU-batched, per-element low-dim parameter search the C-GPU track is built for (shared connectome, identical dynamics in `connectome_ns.py` ↔ `gpu/worm_batch_sim.py`), carrying the solution **ensemble** (not one fit) per OBRI's identifiability rule (`D1 §1.2`, matches NI02/03). Optionally co-fit the coarse class-level electrophysiology split (B5-coarse) and class-scale weight rescaling (B6-class-scale) as P-class extensions if steps 1–3 leave residual error.

### 3.2 Premature complexity (M-class — add ONLY with evidence, NOT now)
- **Neuropeptide "wireless" layer (31,417 edges)** — modulatory, no evidence of necessity for the crawl wave; 31k unconstrained edges = massive unidentifiability. Do NOT add for buckling.
- **Neuromodulatory state, plasticity, non-proprioceptive sensory transduction** — modulatory / behavior-repertoire; irrelevant to the forward-crawl failure.
- **Muscle activation dynamics** — lowest-cost M-item (Boyle 2012-warranted), but add only if P-fixes leave a residual high-spatial-frequency artifact; the body is already verified sufficient.

### 3.3 Genuinely measurement-blocked (D-class → M7 roadmap)
- **Full per-cell electrophysiology** — needs per-neuron voltage-clamp/patch (D5 NI03); not in any whole-worm dataset. (Coarse class-level split is P; full per-cell is D.)
- **Per-edge measured functional / extrasynaptic synaptic weights** — the convergent binding constraint: anatomy under-predicts function beyond first hop (Randi 2023; **SNSR-02 bounded-negative: deep advantage ties the stimulus-only null, Δ_DEEP CI includes 0** — `EXP-SNSR-02_RESULT.md`; CELEGANS01). The binding constraint is **better-controlled measured data (deeper functional/extrasynaptic weights), not a richer model class on existing data.** Count-based weights can be class-scale-rescaled (P) but true per-edge functional efficacy is **D**.
- **Synapse-level measured proprioceptive stretch-receptor wiring** — current DB/VB tiling is index-based, not a measured stretch map (`A3 §2.2`); the measured per-synapse stretch geometry is not available → D. (The scalar gain/phase is still P.)

---

## 4. REPORT summary

**Top 3 parameter-gaps (P) B-INFER should fit FIRST:**
1. **Excitability / operating point** `{Gl, Vth, kw, gsyn-scale, tonic AVB drive}` — breaks motor-neuron saturation / co-contraction (the proximate cause of buckling).
2. **GABAergic DD/VD inhibitory gain + gsyn/ggap balance** — enforces dorsoventral ALTERNATION (cross-inhibition + gap-junction coordination).
3. **Proprioceptive feedback gain + sign + AP phase** — converts alternation into a posterior-propagating TRAVELING WAVE (fixes traveling-wave-consistency ≈ 0).
All low-dim (~6–10 params), fit to locomotion kinematics on EXISTING published behavioral data, never to the locked M5 neural eval; carry the solution ensemble.

**Single most-likely-needed MISSING mechanism (M), with evidence:** **None justified yet** for the buckling/crawl failure. All checklist M-items (neuropeptide, neuromodulation, plasticity, non-proprioceptive sensing) are MODULATORY or behavior-repertoire, and the validated locomotion models (Boyle 2012, Izquierdo-Beer 2018, Wen 2012) generate the crawl wave WITHOUT them. If any M-item is revisited first, it is **muscle activation dynamics** (Boyle 2012-warranted, body-side, 1 ODE) — and only if the P-class fixes leave a residual high-spatial-frequency artifact.

**Measurement-blocked (D → M7):** (a) full per-cell electrophysiology (needs per-neuron voltage-clamp, NI03); (b) per-edge measured functional/extrasynaptic synaptic weights (the Randi 2023 / SNSR-02 / CELEGANS convergent binding gap — "better-controlled measured data, not a richer model"); (c) synapse-level measured proprioceptive stretch wiring. Coarse class-level slices of (a) and (b) are P (fit now); the full-resolution versions are D.

**The crisp P/M/D takeaway:** the buckling failure is almost entirely a **parameter-identifiability (P)** problem — fit the operating point, cross-inhibition, and proprioceptive phase from kinematics on existing data BEFORE adding any new biology. No M-class mechanism has evidence of necessity for this failure, and the genuinely measurement-blocked (D) items are per-edge functional weights and per-cell ephys, which belong on the M7 new-measurement roadmap, not in B-INFER.

---

## 5. Provenance / honesty footer
Analysis/intelligence only; no code changed, no sim run, no data downloaded, no commit (director commits). Model structure claims are **verified line-by-line in the committed A3 source this pass** (`closedloop/connectome_ns.py`, `bridge.py`, `body.py`, `export_loop_data.py`) and tagged [CODE]. Biology claims are primary-sourced [PR] (Boyle 2012, Izquierdo-Beer 2018, Wen 2012, Ripoll-Sánchez 2023, Fang-Yen 2010) or cite an established OBRI doc [DOC] rather than restating the broad `docs/ri/` review (D5 §L2/L3, CELEGANS_ATLAS §2) and the convergent anatomy-under-predicts-function conclusion (EXP-SNSR-02, CELEGANS01). The P/M/D distinction is held strictly: **a value the model structure already has = P; absent structure with locomotion-evidence of necessity = M (none qualify now); a parameter no existing dataset can constrain = D.** Honesty boundary unchanged: a running loop ≠ a reconstructed worm; worm-like behavior ≠ faithful reconstruction.
</content>
</invoke>

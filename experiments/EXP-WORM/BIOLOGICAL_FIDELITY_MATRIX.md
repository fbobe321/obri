# OBRI Biological Fidelity Matrix — digital-worm simulator audit (F1–F8)

**Work package:** WP-A (Biological Fidelity Audit). **Governing PRD:** `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md`.
**Date:** 2026-11-24. **Machine-readable twin:** `docs/ri/biofidelity_registry.json`.

## Method & scope

Audit of OBRI's C. elegans digital-worm simulator by **direct inspection of implementation
source** (file:line cited), not documentation claims. Status vocabulary:
**functional** (implemented and exercised with real effect) · **partial** (a biologically
motivated but reduced/uniform form; major sub-aspects missing) · **placeholder**
(scaffold/interface exists but values are nominal guesses) · **absent** (no implementation).

Three distinctions are kept separate throughout and **never** collapsed:
**Represented** (code exists) ≠ **Constrained** (data narrows the parameters) ≠ **Validated**
(held-out biological evidence). Code existing is *not* validation.

**Audited files:** `closedloop/{connectome_ns,body,bridge,run_closed_loop}.py`,
`gpu/{worm_batch_sim,worm_infer,measured_constraint,build_receptor_sign_table,worm_crawl_fit,worm_muscle_fit,worm_addprop_run}.py`,
and the committed result JSONs under the gitignored `gpu/outputs/`.

**Core model.** A field-standard **single-compartment graded-potential (non-spiking)
point-neuron** membrane model on the Cook 2019 (N=302) connectome:
`C dV/dt = −Gl(V−El) + Isyn + Igap + Iext`, with graded release `a = σ((V−Vth)/kw)`, chemical
drive split excitatory/inhibitory by presynaptic sign, and linear electrical gap junctions
(`worm_batch_sim.py:142-150`, `connectome_ns.py:106-133`, `worm_infer.py:153-174`). Units are
normalized/dimensionless. **All 302 neurons share one ~9-scalar parameter set** (not
cell-specific). Numerical correctness is `batched==serial` to ~1e-6 (float32) / ~1e-12
(float64); this is engineering correctness, not biological validity.

## Status at a glance

| Mech | Name | Status | One line |
|---|---|---|---|
| **F1** | Receptor-specific signaling (sign + kinetics) | **partial** | Sign modeled (functional adapter, receptor-expression-derived); kinetics absent; validation experiment frozen & in-progress |
| **F2** | Extrasynaptic / neuropeptide / neuromodulation | **absent** | No code; 31,417 wireless edges loaded = 0 |
| **F3** | Realistic neuron dynamics (graded/conductance/channels/compartments) | **partial** | Correct graded model family; uniform params, no channels/morphology/cell-specificity |
| **F4** | Functional synaptic strengths (efficacy ≠ count; STP) | **partial** | Counts × fit class-conductances; **held-out NEGATIVE**; no STP/STD |
| **F5** | Internal state / learning / plasticity | **absent** | No code |
| **F6** | Electrical gap junctions | **functional** | First-class, measured structure + fit global conductance |
| **F7** | Sensory / muscular / environmental coupling | **partial** | Loop closes; **0 crawlers** under fitted params (honest negative) |
| **F8** | Development / slow processes | **absent** | Out of current scope |

---

## F1 — Receptor-specific signaling (synaptic sign + kinetics)

- **Current representation.** Chemical-synapse **sign** is modeled. The baseline splits
  exc/inh by **presynaptic** NT identity only (GABA→inhibitory, else excitatory)
  (`worm_infer.py:143-147`; `worm_batch_sim.py:103-106`). A per-**edge**
  receptor-expression-derived sign override is implemented as `SignedForward` +
  `MeasuredConstraint` (`measured_constraint.py:44-233`), built by
  `gpu/build_receptor_sign_table.py`. **Receptor kinetics are absent**: synaptic drive is an
  *instantaneous* graded sigmoid of presynaptic V — no rise/decay time constant,
  desensitization, or receptor conductance. → **sign: functional (adapter); kinetics: absent.**
- **Parameter provenance.** *Sign = INFERRED* from scRNA-seq receptor expression:
  **CeNGEN** (Taylor 2021, Cell, GSE136049) receptor-gene calls at **stringent threshold 4**,
  mapped through the **Fenyves 2020 NT+R ionotropic-polarity rule**; presynaptic NT identity
  from Fenyves 2020 (consistent with Wang/Hobert 2024). Postsynaptic receptor determines sign.
  Coverage **1199/3709 chem edges (32.3%)**; **429 edges (11.6%) flip** away from the
  presynaptic default (428 non-GABA→inh, 1 GABA→exc; dominated by glutamate→GluCl/AVR
  inhibition, 332 of the flips); 2510 edges fall back to the presynaptic default
  (**M ⊇ B** guarantee). Built with **zero** DANDI:001075 access (hard h5py guard).
  (`receptor_sign_table.provenance.json`; `RECEPTOR_SIGN_TABLE_BUILD.md §2-§6`.)
- **Identifiability.** Sign pattern is *imposed* at equal DOF (same 6 ABC params), so it is
  tested by **attribution nulls** — `plain`, `flip_matched` (the decisive primary null),
  `degree_matched` (`measured_constraint.py:173-213`) — not by posterior width.
- **Prediction affected.** Polarity/sign of downstream responses to single-neuron
  optogenetic stimulation (amplitude-Spearman, signed-response Spearman, per-edge d=1 sign).
- **Validation evidence / Result.** **PENDING.** The EXP-WORM ADD-MEASURED-PROPERTY
  (receptor-sign) experiment is **FROZEN and RUNNING** (`worm_addprop_run.py`; `outputs/addprop/`).
  At audit time: **70/152 fits**; `GO=PENDING` (CI does not exclude 0; p vs flip-matched 0.33).
  An earlier partial showed B (connectome-only) held ≈0.0875 → M (+receptor-sign) ≈0.106
  (interim Δ≈+0.019), above the first flip-null but **still below the stimulus-only 0.1291
  baseline**. **These interim numbers are not a result.** A completed **GO would be a
  CONSEQUENTIAL POSITIVE requiring independent adversarial review** — flagged, not self-promoted.
- **Represented + independently sourced; NOT yet Validated.**
- **Compute:** CPU-feasible table build; full attribution test is GPU (frozen on protected nodes).
- **Priority:** P0 (primary current experiment). **Deps:** Cook 2019, CeNGEN, Fenyves rule, EXP-CELEGANS01 split, `worm_infer` engine.

## F2 — Extrasynaptic / neuropeptide / neuromodulatory signaling

- **Current representation.** **None.** The model wires only chemical (point-to-point) +
  electrical coupling. No volume transmission, neuropeptide/GPCR signaling, monoamine
  (dopamine/serotonin/octopamine/tyramine) diffusion, or slow neuromodulatory gain. Grep of
  `closedloop/` + `gpu/` finds no such code (only a comment in `build_receptor_sign_table.py:32`
  noting monoaminergic/unassigned-NT edges are left **uncovered** → presyn default). → **absent.**
- **Provenance / identifiability:** N/A.
- **Prediction affected.** State-dependent modulation (arousal, roaming/dwelling, feeding,
  reversal); known to be large in C. elegans. cect exposes **31,417 neuropeptide "wireless"
  edges** (Ripoll-Sánchez 2023); the A3 loop loads **zero**.
- **Validation evidence / Result.** **ABSENT (honest gap).** Classified a missing mechanism in
  `D2_MISSING_MECHANISMS.md §2.1` (modulatory, not the core-wave generator). **EXP-CELEGANS02**
  (expression-predicted extrasynaptic edges in the linear twin) is a **reviewed NEGATIVE,
  RETIRED** — fit to w=0, **scoped to that model** (not evidence extrasynaptic is unimportant).
  D4 ranks *measured* extrasynaptic connection strengths co-registered to the functional atlas
  as the **#1 missing measurement**. Monoaminergic/peptidergic edges are explicitly excluded
  from the receptor-sign table rather than faked.
- **Priority:** low for short-timescale optogenetic prediction; high for behavioral-state fidelity.
  **Deps:** would need measured per-edge peptide signaling strengths — Ripoll-Sánchez 2023 and
  Dvali 2025 give inferred *structure* only.

## F3 — Realistic neuron dynamics (graded / conductance / ion-channel / compartments)

- **Current representation.** Single-compartment, graded-potential (non-spiking) leaky
  membrane with a sigmoidal graded-release nonlinearity and conductance-based synaptic/gap
  currents (`worm_batch_sim.py:142-150`; `connectome_ns.py:106-133`). This is the **field-standard
  worm single-neuron model (Wicks 1996 / Kunert 2014 / Kato 2015)** and the correct primary
  choice for C. elegans (vs LIF). A stable exponential-Euler conductance integrator keeps V
  between reversals (`connectome_ns.py:116-133`). **Missing:** explicit voltage-gated ion
  channels; cell-type-specific dynamics (**all 302 neurons share one ~9-scalar set**);
  multi-compartment morphology (point neurons); the minority of neurons with action
  potentials/regenerative dynamics (AWA, RMD, AVL, DVB). → **partial.**
- **Parameter provenance.** ASSUMED/INFERRED nominal priors (c302-style BlindGuess,
  certainty 0.1). Gl, Vth, kw, reversals C/El/Eexc/Einh are normalized constants
  (`connectome_ns.py:38-49`; `worm_batch_sim.py:118-125`), not fit to membrane recordings.
  **Note a cross-module nonuniformity:** Eexc/Einh = ±1 in `worm_infer`/`worm_batch_sim` vs
  ±30 in `connectome_ns`/closed-loop — normalized and documented, but inconsistent.
- **Identifiability.** Edge-class params are in-sample CONSTRAINED (see F4) but do not generalize.
- **Validation evidence / Result.** **PARTIAL.** Model *family* is literature-grounded;
  numerics verified; **no electrophysiological validation of the dynamics.** Contrast: c302
  level-D and eworm/BAAIWorm carry multi-compartment morphology + named ion-channel
  conductances (egl19, unc2, shl1, kqt3, slo1/2…); Nicoletti 2019/2024 gives ephys-constrained
  HH models for ~8 named classes — **none integrated** into OBRI's point model.
- **Priority:** medium (cell-specific dynamics = future module B3). **Compute:** CPU-cheap.

## F4 — Functional synaptic strengths (efficacy ≠ count; STP/STD; release prob; uncertainty)

- **Current representation.** Synaptic weight = anatomical **synapse count** (Cook 2019)
  normalized by max incoming count, × a small number of **fit class-level conductance scales**
  (gsyn_exc/gsyn_inh) — **not** per-edge measured efficacy (`worm_infer.py:143-144,165`;
  `worm_batch_sim.py:101-106`). **No short-term plasticity/depression/facilitation, no release
  probability, no per-synapse efficacy or per-edge uncertainty** (only posterior spread on the
  6 class params). This is exactly the "efficacy ≠ count" gap the mechanism names. → **partial.**
- **Parameter provenance.** Structure MEASURED (Cook 2019 counts); per-edge efficacy ASSUMED
  ∝ count; class conductance scales FITTED by GPU-batched ABC-SMC against the real
  **DANDI:001075 (Randi/Leifer)** functional atlas (`worm_infer.run_abc`). STP/STD/release-prob: absent.
- **Identifiability.** Directly studied. Posterior (`outputs/worm_infer_posterior.json`):
  Gl/gsyn_exc/ggap/Vth/kw **CONSTRAINED** (std_ratio 0.20–0.36), gsyn_inh **PARTIAL** (0.60) on
  TRAIN; degeneracy carried as pairwise correlations; leakage-guarded (train objective
  bit-identical under held-row corruption).
- **Prediction affected.** Whole-brain stimulus→response amplitudes — the core
  EXP-CELEGANS01/SNSR target.
- **Validation evidence / Result.** **HELD-OUT NEGATIVE (preserved).** On 29 held identities:
  posterior-mean amp-Spearman **0.0889 vs stimulus-only 0.1291** (Δ **−0.040**, 95% CI
  [−0.087,+0.009] — does not exclude 0, below baseline). Beyond-first-hop **DEEP Δ −0.0586,
  CI [−0.106,−0.009] excludes 0** (significantly worse on polysynaptic). Converges with
  **SNSR-01** (twin 0.1515 vs 0.1291, Δ **+0.0225**, **first-hop only**) and **SNSR-02** (no
  beyond-first-hop; 2-hop β selected 0.0). The **"models-too-simple" hypothesis was REFUTED**
  by **EXP-CELEGANS03-H5** (a richer MLP + multi-hop + gap junctions reproduced CELEGANS01 and
  *still* lost to stimulus-only) → the gap is a **MEASUREMENT gap, not a model-capacity gap**.
  Randi atlas has ~23,433 stim→response pairs, but **EM contact ≠ functional weight**
  (Allen SynPhys: >92% of log|psp| variance residual to anatomy).
- **This is the leading — not proven-sole — limiter** of faithful reconstruction (owner honesty:
  sensory transduction, body mechanics, neuromodulation, calibration may also contribute).
- **Priority:** P0 (dominant reconstruction gap). **Compute:** GPU full ABC; CPU at reduced budget.

## F5 — Internal state / learning / plasticity

- **Current representation.** **None.** The model is stateless across trials: fixed
  weights/params; no activity-dependent change, adaptation/homeostasis, or internal-state
  variable; no learning rule. Grep confirms no plasticity/learning/adaptation code. → **absent.**
- **Prediction affected.** Habituation, associative learning, state-dependent responses
  (evaluation level L5).
- **Validation evidence / Result.** **ABSENT (honest gap).** D4: long-term plasticity is
  DATA-BLOCKED for the worm (no open longitudinal before→after-learning functional recording);
  in-silico BWSI work places memory in silent-persistent weights (causal **in-silico only**).
- **Priority:** low for the frozen short-timescale experiments. **Deps:** longitudinal recordings
  + plasticity model — out of current sim scope.

## F6 — Electrical gap junctions (first-class)

- **Current representation.** **First-class.** Linear symmetric electrical coupling
  `Igap_i = ggap·Σ_j Wg_ij(V_j−V_i)`, Wg the symmetric Cook 2019 gap matrix normalized by max
  gap degree (`worm_batch_sim.py:148`; `worm_infer.py:166`; `connectome_ns.py:112`). Present in
  **every** model variant. **Not** rectifying / innexin-type-resolved (single global scale). → **functional.**
- **Parameter provenance.** Structure MEASURED (Cook 2019 gap matrix); ggap conductance scale
  FITTED (ABC) / sampled.
- **Identifiability.** ggap **CONSTRAINED** in TRAIN posterior (std_ratio 0.28); inherits the F4
  held-out non-generalization.
- **Prediction affected.** Fast electrical spread, synchronization, sign-independent coupling
  (motor circuits; AVA/AVB). Izquierdo-Beer 2018 identify gap-junction coupling as the key
  inter-unit locomotion coordinator.
- **Validation evidence / Result.** **FUNCTIONAL** (structure + global conductance); no
  independent validation of gap conductances (DATA-BLOCKED for the worm); junction-type
  detail would need innexin expression (CeNGEN). **Priority:** medium (module B1).

## F7 — Sensory / muscular / environmental coupling (embodiment)

- **Current representation.** Full **closed loop** (`run_closed_loop.py`): connectome NS →
  **measured NMJ map** → 24-segment viscoelastic body in anisotropic-drag (resistive-force)
  medium → curvature → proprioceptive current back into measured proprioceptive neurons
  (DB/VB + DVA). `NMJBridge` uses the measured neuron→muscle map (`bridge.py:36-56`).
  `ProprioceptiveBridge` (`bridge.py:59-104`) is an **anterior-posterior tiling** of measured
  proprioceptive cell classes, **not** measured synapse-level stretch-receptor wiring. Body
  (`body.py`) is a minimal elastic-rod/RFT substrate (not the Boyle 2012 DAE). `worm_muscle_fit.py`
  adds first-order muscle-activation low-pass (Boyle 2012) as the one evidence-gated body
  mechanism. → **loop functional; biological realism partial.**
- **Parameter provenance.** NMJ map MEASURED (cect `read_muscle_data`). Proprioceptive
  assignment INFERRED (AP tiling). Feedback gain, body stiffness/drag (ks/kb/kappa_gain,
  C_perp/C_par≈40 from Boyle-Cohen/RoyalSociety2018) NOMINAL/INFERRED. Locomotion params +
  tau_muscle FITTED against published kinematics.
- **Prediction affected.** Whether the measured connectome drives coordinated forward crawling
  (behavioral level L4).
- **Validation evidence / Result.** **NEGATIVE (preserved).** The loop **closes** (M3:
  open-vs-closed V-divergence 1.13 > 0 iff feedback on) but does **not** self-organize into
  crawling (M4). `crawlfit_report.json`: **0 crawlers** (B-INFER, 161,200 evals).
  `musclefit_*` (+ Boyle muscle dynamics): **0 crawlers** (131,200 evals), max wave coherence
  **0.107 — identical to the no-dynamics baseline** (muscle dynamics added nothing; tau_muscle
  uncorrelated with coherence). Combined **~292,000 evals, 0 coordinated crawlers.** The body
  independently crawls under an imposed wave → the bottleneck is the neural drive, consistent
  with the F4 binding gap. No trajectory is hard-coded.
- **Priority:** medium (module B7 / M4). **Compute:** CPU/GPU-batched.

## F8 — Development / slow processes (longer-horizon)

- **Current representation.** **None.** No developmental time course, growth, slow structural/
  parametric change, or aging. Fixed-connectome, fixed-parameter, short-horizon sims. → **absent.**
- **Validation evidence / Result.** **ABSENT (intentional scope exclusion).** PRD classifies as
  longer-horizon, not a current prerequisite. Developmental *anatomy* is MEASURED-open (Witvliet
  2021, 8 isogenic connectomes) and informs L1 across-individual variability, but no developmental
  *process* is simulated. **Priority:** lowest for current scope.

---

## Comparison to the B0-SHIU baseline and established worm simulators

**B0-SHIU (Shiu et al. 2024, Nature; Drosophila).** EM connectome (>125k neurons, ~50M
synapses) + predicted NT identity + **LIF spiking** + count-derived weights × **one global**
W_syn=0.275 mV + sensory stim + recurrent propagation + activation/silencing; **91% consistency
over 164 testable predictions** (84% excluding the all-negative optogenetic group). This is
**circuit-participation (L1) classification consistency, not time-resolved activity accuracy**.
Acknowledged omissions: receptor dynamics, morphology, **gap junctions**, neuromodulation,
neuropeptides, background activity; basal firing assumed 0 (systematically breaks inhibitory
predictions). **OBRI's worm sim deliberately differs:** GRADED (not LIF) is the primary worm
candidate; OBRI *includes* gap junctions (F6, which B0-SHIU omits) and an explicit
**receptor-grounded postsynaptic sign** layer (F1) — a shuffled-sign control Shiu could not run.
OBRI shares B0-SHIU's omission of F2 (neuropeptides/neuromodulation), F5 (plasticity), morphology,
and receptor kinetics. **Key gap:** OBRI's worm is **L2-negative (amplitude) but untested at L1
(participation)** — EXP-WORM-L1 (frozen, next approved) addresses exactly this.

**c302 (OpenWorm, NeuroML2).** Levels A(IAF)/B(graded)/C(conductance)/D(multi-compartment HH).
**302 of 303 bioparameters are literally `BlindGuess`, certainty 0.1** (zero measured values);
synapse sign from GABA-vs-not NT class only; strength = raw synapse **count × one global gbase**.
No F2, F5, receptor specificity, or body/env (delegates to Sibernetic). **OBRI's worm sim is
comparable to c302 level-B** (graded point model, count-based weights, NT-sign) **plus** OBRI's
receptor-expression sign override (F1) that c302 lacks — and OBRI states the count-vs-efficacy
gap explicitly and tests it leakage-guarded.

**eworm / BAAIWorm (Nat Comput Sci 2024).** The most biophysically detailed vendored model:
graded chem synapses with explicit exc/inh reversals (+30/−70 mV) and sigmoidal presyn-voltage
kinetics; **full multi-compartment morphology + real named ion-channel genes** (F3);
gap junctions (F6); **full brain-body-environment closed loop** (F7, MetaWorm 96-muscle body);
weights count-derived then **tanh-scaled and tuned/optimized** to calcium/correlation targets
(F4). Its "learning" (eworm_learn) is parameter fitting, not activity-dependent plasticity; still
lacks F2 and biological F8. **OBRI is far simpler on F3** (no channels/morphology) but makes the
honest count-vs-efficacy (F4) and receptor-sign (F1) framing explicit, held-out, and leakage-guarded.

**RoyalSociety2018 (Izquierdo & Beer 2018).** Abstract CTRNN rate units, repeating-unit ventral
cord (not the full 302-connectome), **evolved** weights, strong neuromechanical + proprioceptive
coupling + gap junctions. Demonstrates connectome→crawl is achievable when physiology is
free-optimized; OBRI instead holds the connectome fixed and finds count-based weights insufficient
to crawl. **Sibernetic:** PCISPH soft-body physics only (F7), no neurons; complements c302.

---

## Honest negatives & the binding gap (preserved)

1. **Count-based connectome is insufficient for held-out function.** Convergent across M4
   locomotion (~292k evals, 0 crawl), M5 neural (0.089 < 0.129 baseline), SNSR-02, and causal
   2-hop. **Measured per-edge functional weights** are the leading candidate limiter.
2. **"Models-too-simple" (H5) REFUTED** (CELEGANS03-H5: richer model, still below baseline) →
   the UNKNOWNs are **measurement** gaps, not model-capacity gaps.
3. **Owner honesty caveat:** this does **not** prove measured functional weights are the *sole*
   missing ingredient — sensory transduction, body mechanics, neuromodulation, model structure,
   and calibration could contribute.
4. **Sign is inferable from existing data** (the real near-term win, F1, receptor-grounded,
   ~3,638 ionotropic edges `[INFERRED]`); **per-edge gain is genuinely new-measurement territory.**
5. Every biophysical parameter in OBRI's worm model is `[INFERRED]`/BlindGuess — **a running
   closed loop is not a reconstructed worm.**

## For independent adversarial review (do NOT self-promote)

- **F1 receptor-sign GO** — *if* the frozen EXP-WORM ADD-MEASURED-PROPERTY experiment completes
  with Δ>0, CI excluding 0, and p≤0.05 vs the flip-matched null — would be a **consequential
  positive**. Currently **PENDING / non-significant** at 70/152 fits (interim M still below the
  stimulus-only baseline). Route to independent review on completion; this audit asserts nothing.

## Completion-gate check

Every mechanism F1–F8 has a supported status + explicit evidence trail (code file:line,
parameter provenance, literature, and OBRI's own experiment results), with
Represented/Constrained/Validated kept distinct and negatives preserved. No data/outputs/large
artifacts committed (only this matrix + `docs/ri/biofidelity_registry.json`). The frozen
receptor-sign experiment was read-only; nothing under `gpu/outputs/addprop/` was written.

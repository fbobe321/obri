# BWSI-07 — Memory Storage vs Processing State (the unified A–F intervention matrix)

**Program:** OBRI BWSI Phase II, **P1** (Q1: where is learned information physically represented —
storage vs correlation vs transient state). **Evidence class:** `synthetic_validation` / in-silico
(Question B — which variables of a **MODELLED** circuit store vs process the learned state).
**e3_biological:** `not_evaluable` (no biological storage-vs-processing recording; DATA-BLOCKED).
**Code:** `experiments/EXP-BWSI07/exp_bwsi07.py` · `result_bwsi07.json` · `tests/test_bwsi07.py`.
5 seeds, `three_factor` primary + `magnitude_dependent` spot-check, `torch.set_num_threads(1)`,
deterministic, ~3 min wall.

## Honesty boundary (read first)
This identifies which variables of a **MODELLED** mushroom-body circuit are **persistent
memory-bearing parameters** vs **temporary computational state** (Question B). It does **NOT**
establish where real biological memories live (Question A, DATA-BLOCKED), nor what real preserved
tissue exposes. **We do NOT generalize these synthetic storage locations to real biological
memories.** No mind-upload / captured-a-mind / biological-readout claim. Intervention **F** is an
honest **architectural null** (the point-neuron MBON has no dendritic processing variable), reported
not smoothed. Per-seed disagreement, baseline discipline, and no leakage/refit are preserved. Frozen
PL01/PL04/PL18/`plastic_synapse` and the **BWSI-01 B3** and **BWSI-03** results are reused READ-ONLY.

## Setup (anchored to BWSI-03)
Ground truth = the PL01 `gamma1pedc` MB compartment (REAL FlyWire structure: 263 PN, 4032 KC, 2 MBON,
2 DAN, 4214 KC→MBON edges; MODELLED dynamics), trained by the frozen `plastic_synapse` local rule on
**2 prior memories** (odor pairs A, B: CS+ paired with compartmental PPL1 dopamine, CS− unpaired). We
checkpoint the trained circuit, apply each **A–F perturbation**, reconstruct in a separate rule/NPU,
and score six axes: **immediate response / learned associations / long-term retention / generalization
/ subsequent learning (CONTINUE) / recovery after transient perturbation**.

## Avoiding duplication (directive)
A/B are the BWSI-01 **B3** arms (keep g / reset activity → retained; keep activity / reset g → lost);
C/D are partly BWSI-03 (the **random-reinit** floor; the **W4 "memory not in STP"** negative). These
four are reproduced **briefly as the matrix's anchor rows and cited**. The **NEW** work is **E
(intrinsic excitability)**, **F (dendritic/operating-point)**, the **recovery-after-transient** axis,
and the **unified restore-vs-continue matrix** across all six.

## The six interventions
| | Perturbation (checkpoint of the trained circuit) | Anchor |
|---|---|---|
| **A** | preserve learned synaptic state `g`; **reset electrical activity** (NPU membrane/conductance/APL + fast synaptic traces) | BWSI-01 B3(a) |
| **B** | preserve an **electrical-activity snapshot**; **reset `g` → naive** | BWSI-01 B3(b) |
| **C** | preserve **connectivity**; **randomize functional params** (shuffle the learned-gain multiset across connected synapses) | BWSI-01 random-reinit |
| **D** | preserve synaptic strength `g`; **reset short-term plasticity** (eligibility `e`, Ca proxy, `a_pre`, STDP traces) | BWSI-03 W4 |
| **E** | preserve `g`; **perturb intrinsic excitability** (NPU operating point: per-MBON readout gain / `kc_mbon_scale` / threshold-like) | **NEW** |
| **F** | preserve operating points; **perturb dendritic processing** (per-synapse dendritic-location weight) | **NEW (null)** |

## The unified matrix (primary rule = `three_factor`, 5 seeds)
`restore` = reproduce the PRIOR learned behaviour (associations retained on all seeds). `continue` =
reach GT's **joint** post-continued-learning state (retain priors AND acquire a new memory) at ≥ 0.90
GT fidelity. `recover` = a **transient** hit self-recovers after release. `new-learn` = the bare
capacity to acquire a NEW association (new-disc sign matches GT), reported separately.

| Interv | restore-suff | continue-suff | recovery | new-learn capacity | recovery dev. after | continued fidelity |
|---|:---:|:---:|:---:|:---:|---|---|
| **A** preserve g / reset electrical | **YES** | YES | **YES** | 5/5 | 0.0 | 1.00 |
| **B** keep activity / reset g | **NO** | NO | **NO** | 5/5 | 0.165 | 0.00 |
| **C** connectivity / randomize params | **NO** | NO | **NO** | 5/5 | 0.130 | 0.00 |
| **D** preserve g / reset STP | **YES** | YES | **YES** | 5/5 | 0.0 | 1.00 |
| **E** preserve g / perturb excitability | **YES** | YES | **YES** | 5/5 | 0.0 | 1.00 |
| **F** preserve op-points / perturb dendrite | **YES (null)** | YES (null) | **YES (null)** | 5/5 | 0.0 | 1.00 |

(The `magnitude_dependent` bidirectional spot-check gives the same restore/continue/recovery verdicts;
its per-seed association retention under B/C disagrees across seeds — reported, not smoothed.)

## What E and F newly show
- **E — intrinsic excitability is an OPERATING POINT, not a store.** With `g` preserved, the memory is
  fully intact: read at the nominal operating point the association, retention and generalization are
  exact (restore YES; continued fidelity 1.0). Shifting the operating point (readout gain `exc`=0.5,
  or the spiking `kc_mbon_scale` 0.5↔1.6) **scales the expressed discrimination magnitude while
  preserving its sign**; a near-silencing shift (`exc`≈0) **collapses the expressed response toward
  zero yet does not erase `g`** (the association sign survives). Excitability therefore **GATES whether
  the stored memory can be EXPRESSED**, but carries none of it. A **transient** excitability shift,
  released, returns the readout **exactly** to baseline (recovery deviation 0) — the decisive marker of
  temporary computational state. Continued learning is in `g`-space (the DA-gated rule reads `g`, pre,
  da — not the readout gain), so it is unaffected by the operating point.
- **F — dendritic processing is an architectural NULL here.** The GT MBON is a **point neuron**
  (PL01/BWSI-03: no dendritic-location term; W3 non-identifiable). Randomizing and rescaling the
  per-synapse dendritic-location weight leaves every readout **bit-identical** (nothing consumes it),
  so F cannot be a store or a process for this electrotonically-compact compartment. We report this as
  an honest negative rather than inflating it into a result; whether a **morphologically extended**
  MBON would make dendritic state load-bearing is out of scope (would need a non-point MBON model).

## Persistent memory-bearing vs temporary computational state
- **PERSISTENT, memory-bearing:**
  - the **per-synapse learned gain `g`** on the baseline efficacy `w0` — carries the association,
    retention and generalization; perturbing it (B reset, C shuffle) does **not** self-recover (it only
    ever changes via DA-gated plasticity), the single decisive marker separating it from everything else;
  - the **connectivity / design matrix that LOCALIZES `g`** — C preserves connectivity **and** the gain
    distribution yet loses the memory by **delocalizing** which synapse holds it (BWSI-01 random-reinit);
  - *(continue-only, measured + cited)* the **DAN→MBON dopamine valence** (and, for the Davidson rule,
    the **presynaptic bouton**, BWSI-03 W2): essential to **continue**, unnecessary to **restore**.
- **TEMPORARY, computational/operating state (recoverable, not memory-bearing):**
  - NPU **electrical state** — membrane V, synaptic conductance, APL integrator (**A**): self-recovers;
  - **short-term synaptic state** — eligibility, Ca proxy, `a_pre`, STDP traces (**D**): self-clears;
  - **intrinsic excitability / operating point** — readout gain, `kc_mbon_scale`, threshold (**E**):
    restoring the operating point returns behaviour exactly to baseline.
- **Dendritic processing (F):** architecturally moot for this point-neuron MBON (null).

## RESTORE ≠ CONTINUE (both directions, kept as separate columns)
- **restore-ESSENTIAL:** wiping `g` (B/C) destroys restore **and** GT-joint continued fidelity — **yet
  B/C retain the bare CAPACITY to acquire a NEW association** (new-disc sign still matches GT on 5/5
  seeds). Losing a stored memory is **not** the same as losing the ability to learn: the substrate
  (connectivity + rule + dopamine) still learns, it just no longer carries A/B.
- **restore-UNNECESSARY / continue-ESSENTIAL:** the `_restore_vs_continue_demo_dopamine_ablated`
  diagnostic preserves `g` (prior behaviour restores fine — the readout reads `g·w0`, no dopamine) but
  **ablates the DAN→MBON dopamine valence** during continued learning → **no new association forms**
  (the rules are DA-gated). This reproduces the BWSI-03 bouton/dopamine finding directly inside BWSI-07.

## Preserved negatives / honest caveats
- **F architectural null** — point-neuron MBON ⇒ dendritic perturbation is a no-op; reported, not inflated.
- **E does not store** — excitability perturbation preserves the association sign (g intact) and is
  fully recoverable; an extreme shift only **gates expression**, it does not erase the memory.
- **C: connectivity + gain distribution are insufficient** — delocalizing `g` destroys the memory.
- **Recovery asymmetry is the decisive split** — temporary state (A/D/E) self-recovers after a transient
  hit (deviation → 0); the persistent gain `g` (B/C) does **not** self-recover (deviation ≫ 0).
- **`magnitude_dependent` per-seed disagreement under B/C** is preserved (some seeds' naive/shuffled
  association sign flips) rather than averaged away.

## Relation to the program
Confirms and unifies the BWSI Q1 picture: the learned association lives in the **silent-persistent,
connectivity-localized synaptic gain** (BWSI-01 B3), while electrical activity, short-term synaptic
traces and intrinsic excitability are **temporary computational/operating state** — necessary to
*process/express* the memory, not to *store* it — and dendritic processing is architecturally moot for
the point-neuron MBON. Feeds **BWSI-08** (which fields a candidate biological checkpoint must carry:
`g` + localization are mandatory; electrical/STP/excitability state is discardable-and-recoverable;
dopamine valence is continue-essential). **In silico only; a lack of biological measurements remains an
explicit limitation, and these synthetic storage locations are NOT generalized to real memories.**

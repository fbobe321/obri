# OBRI / Project V — PRD: Biological Fidelity Framework & Autonomous Research Campaign (v1.0)

**Registered:** 2026-11-25 (owner PRD, genuine, overnight; owner unavailable — no routine approval requests). **Priority: P0 foundational architecture.** Execution: autonomous, parallel, persistent, checkpoint-resumable. Planned horizon ≥8–10 h substantive work; longer when justified.

## Binding constraints (non-negotiable)
- **EXP-WORM receptor-sign run stays FROZEN & UNINTERRUPTED** — do not modify its run, inputs, code, fit_ids, null distributions, or decision rule. (Live on .22×2 + .21×2; this campaign is CPU-first and must not contend for those GPUs.)
- **EXP-WORM-L1 remains the next approved experiment** (gated on receptor-sign completion). This PRD EXPANDS capability; it does NOT displace receptor-sign or L1 from the front of the scientific queue.
- Distinguish **Represented / Constrained / Validated / Necessary / Sufficient** — never interchangeable. Code existing ≠ validated.
- Preserve negatives + failed implementations. No invented biological measurements. No held-out leakage / model-selection bias / inflated significance.
- **Independent adversarial review REQUIRED before promoting:** consequential positive bio findings, new necessity claims, new sufficiency claims, roadmap-altering changes, baseline-affecting integration changes.
- Authorized: private software dev, published-method reproduction, literature analysis, public-data verification, internal sims, bounded numerical testing, independent review, registry/roadmap updates. **NOT authorized:** modify frozen experiment, bypass review, contact external labs, external PRs, publish conclusions, purchase, reconfigure protected infra, unbounded searches/sims, invent measurements. **Leifer/Randi outreach remains DO-NOT-SEND.**

## Primary reference
Shiu et al., *A Drosophila computational brain model reveals sensorimotor processing*, Nature 2024 (10.1038/s41586-024-07763-9; PMC11446845). Baseline family **B0-SHIU** = EM connectome + predicted NT identity + LIF + count-derived weights×global scale + sensory stim + recurrent propagation + activation/silencing + imaging/opto/behavior validation. Acknowledged omissions: receptor dynamics, morphology, gap junctions, neuromodulation, neuropeptides, background activity. **Do NOT assume LIF is appropriate for all C. elegans neurons — graded/conductance models are primary worm candidates; retain B0-SHIU for reproducibility + cross-species comparison only.**

## Biological Fidelity Matrix — mechanisms F1–F8
F1 receptor-specific signaling (sign + kinetics; **current EXP-WORM receptor-sign addresses this — frozen**) · F2 extrasynaptic/neuropeptide (measured vs expression-predicted) · F3 realistic neuron dynamics (graded/conductance/ion-channel/compartments) · F4 functional synaptic strengths (efficacy ≠ count; STP/STD; release prob; uncertainty) · F5 internal state/learning/plasticity · F6 electrical gap junctions (first-class) · F7 sensory/muscular/environmental coupling · F8 development/slow processes (longer-horizon, not a prerequisite for short-timescale experiments).

Matrix fields: Mechanism · Species · Biological evidence · Data source · Current representation · Parameter provenance · Identifiability · Prediction affected · Validation evidence · Result · Compute cost · Priority · Dependencies. Traceable to BOTH literature AND OBRI's own experiments.

## Modular architecture B0–B7 (family of comparisons, NOT an assumed progression)
B0 anatomical ref · B1 +gap junctions · B2 +receptor sign/kinetics · B3 +cell-specific graded/conductance · B4 +functional synaptic physiology · B5 +extrasynaptic/neuropeptide · B6 +adaptive state/plasticity · B7 embodied (body+sensory env). **Rule:** a module must not silently change other mechanisms, capacity, dataset, or eval rules; support factorial/targeted ablation + nested comparisons; where a layer is unavailable, retain explicit uncertainty (never invent ground truth).

## Evaluation levels (separate dimensions, NOT guaranteed progression)
L1 circuit participation (EXP-WORM-L1 frozen controls) · L2 neural dynamics (calcium/voltage + explicit measurement model) · L3 causal intervention (prioritize model-discriminating) · L4 closed-loop behavior (no hard-coded target trajectories) · L5 adaptation/learning (longitudinal evidence) · L6 individual-specific reconstruction (long-term Project-V objective).

## Work packages (dependency-aware)
| WP | Title | Effort | Resource | Deliverable | Completion gate |
|---|---|---|---|---|---|
| **A** | Biological Fidelity Audit | 2–4h | CPU | `BIOLOGICAL_FIDELITY_MATRIX.md` + machine-readable registry | every major mechanism has supported status + evidence trail |
| **B** | Modular Simulator Architecture | 3–6h | CPU | tested modular interface + ADR | existing baseline reproducible |
| **C** | Published Model Reproduction (Shiu) | 3–6h | CPU/GPU-if-justified | reproduction report + reusable benchmark adapter | verified result OR specific reproducible blocker |
| **D** | Missing-Mechanism Research | 3–5h | CPU | ranked mechanism-validation backlog | ≥3 credible experiments OR documented reasons they can't run |
| **E** | Cross-Species Model Audit | 2–4h | CPU | cross-species compatibility matrix + extension plan | (do NOT reopen MAMM-NEURON01; no human-applicability claims) |
| **F** | Scientific Validation Infrastructure | 3–6h | CPU/GPU-if-justified | validated mechanism-comparison harness | synthetic fixtures pass (fixtures ≠ bio evidence) |
| **G** | Next Scientific Experiments | conditional P0 | gated | highest-value bounded experiments from A–F | prior-art check + valid endpoints + bounded design; negatives OK |

**Dependency structure:** A→registry→D/E refinement · B→interface tests→F · C→reproduction→F baseline adapter · D→candidates→G eligibility · E→cross-species architecture · F→harness→G implementation. Pull eligible successors automatically; no owner confirmation between approved tasks.

## Cluster policy
.22 protected controller + receptor-sign workers · .21 receptor-sign workers · .20 available for INDEPENDENT compatible GPU work only (never pool incompatible-arch numerics; its determinism gate already FAILED for the receptor-sign pool) · .129 optional/Windows — excluded pending justified integration. CPU literature/code/architecture/test work prioritized while receptor-sign GPUs occupied. Objective = useful throughput, NOT 100% utilization.

## Execution status
- **2026-11-25 ~02:40 — WP A/B/C/D launched concurrently (CPU background agents).** Receptor-sign verified healthy (70/152, 0 faults) + untouched. E/F pulled when eligible (per dependency structure); G gated. Honest caveat: in-process agents live in the supervised session; detached GPU jobs (receptor-sign) survive independently. Overnight wall-clock coverage depends on supervisor persistence + capacity — not guaranteed, surfaced honestly.
- Morning deliverable: one consolidated **OBRI Biological Fidelity Overnight Report** (architecture · Shiu integration · experimental findings · engineering · continuing research · director GO/MODIFY/HOLD per mechanism + the single biggest limiter of faithful reconstruction next).

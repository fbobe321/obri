# OBRI Flagship Program — Efficient Continual Learning (ECL, PRD v1.0)

**P0 engineering flagship; primary mission (biological reconstruction) remains protected + unblocked.** Folds into the
running fleet (`docs/FLEET_QUEUE_2026-11-21.md`, programs A–F) — **no restart of completed work.** Private only.
Governing rule: **never confuse performance optimization with biological validation; keep the two scorecards separate;
don't abandon a mechanism on an isolated negative.**

## Central question
Can biologically-grounded local learning + plasticity + homeostasis + adaptive regulation learn **continuously** with
competitive accuracy/retention while using **substantially less compute/memory/energy/samples**?

## §19 priorities → fleet mapping (what's done / in-flight / newly queued)
| §19 item | status |
|---|---|
| **3. Verify B4 under compute-matched + longer training** | **IN FLIGHT / partly DONE.** A1 compute-matched = **B4 SURVIVES** (beats equal-iter, FLOP-matched, wider B0; [93423b1], pending combined review). A2 set-point control + A3 convergence (≥16 seeds) running on .22. |
| **2. Revisit B1–B3 via adaptive search + interactions, esp. ×B4** | queued: **Program E — B4×{B1,B2,B3} pairwise** (highest new prior: does homeostasis rescue the instability fixed mechanisms add?). B1/B2/B3 reopened (preserve negatives; test specific hypotheses, not brute force). |
| **1. Credible CONTINUAL-LEARNING benchmark (THE flagship deliverable)** | **NEW — top priority.** Design exists (Foundation Report §5: SHD class-incremental, leakage-safe shared readout, 6 CL metrics; SSC fallback). Implement + first run. **Route to .20 GPU** (CL = many sequential task-trainings; CPU-capped). |
| **4. Prototype a SELF-ADJUSTING mechanism (M3 automated adaptation)** | **NEW — high value.** Adaptive-homeostasis: B4 whose set-point r*/β/τ **adapt during learning** (metaplasticity) vs tuned-fixed-B4 control at matched compute. Ties the "automated adaptation" objective to the one positive mechanism. |
| **5. Sample-efficiency / forgetting / compute-cost measurement** | **NEW.** Multi-objective metrics (acc, forgetting, backward/forward transfer, examples-to-target, SynOps, latency, energy-estimate, memory/checkpoint footprint) + **Pareto frontier** (don't collapse to one score). Extend `benchmark/metrics.py` (CL defs already stubbed). |
| **6. Integrate autonomous search with the distributed scheduler** | **IN FLIGHT.** GPU-enablement of the harness + .20 validation running; cluster buildout (.20 GPU ready, .129 WSL pending, **.21 down — owner power-on needed**). Once GPU-enabled, CL + sweeps run on .20. |
| **7. Independent review + preserve evidence** | standing policy (external review for positives/first-of-kind/consequential; self-audit for negatives; negatives preserved). |

## Evaluation (PRD §7) — multi-objective, Pareto, no collapsed score
Task capability · continual-learning (avg acc / forgetting / BWT / FWT) · sample efficiency (examples-to-target, full
learning curves) · compute (time/latency/SynOps/memory) · **energy MEASURED where possible** (CPU: estimate-only +
labeled; **.20 GPU: real power via nvidia-smi** — a new measurable channel the cluster unlocks) · robustness · **biological
fidelity on a SEPARATE scorecard**. Report equal-compute AND equal-performance comparisons.

## Baselines (PRD §8) — strong, not strawman
Conventional SNN (no bio mechanisms) · B0–B4 · established SNN-CL methods · conventional NN-CL where apt. Matched
data/task/capacity/duration/compute/replay/HP-search budgets. Do NOT weaken competitors.

## Milestones (evidence-gated, not calendar)
M0 baselines (done: B0–B4) · M1 mechanism expansion (B1–B5 done; interactions next) · **M2 continual-learning eval (NEXT)**
· **M3 automated adaptation (adaptive-homeostasis, NEXT)** · M4 efficiency (energy on GPU) · M5 cross-task (SSC transfer)
· M6 reviewed demonstration + explicit bio-fidelity assessment.

## Immediate queue (bounded; CPU one-heavy-job; GPU on .20 once device-enabled; primary mission unblocked)
1. (running) A2 set-point + A3 convergence → combined B4-validation external review.
2. (GPU, after device-enablement) **CL benchmark v1** — SHD class-incremental, 6 metrics, B4 vs conventional-SNN baseline, leakage-safe, multi-seed.
3. (GPU) **Adaptive-homeostasis (M3)** vs tuned-fixed-B4, compute-matched — does self-regulation beat fixed on CL retention/sample-efficiency?
4. (CPU/GPU) **Program E** B4×{B1,B2,B3} pairwise interactions.
5. (primary, concurrent) **Program F** next bio experiment (H5 richer-model control / measured-weight test).

## Boundaries (unchanged, owner-gated)
No public release / outreach / funding solicitation; no multi-machine/GPU/Slurm *disruptive* infra without approval
(lightweight cluster nondisruptive pilot is approved); .21 power-on is owner action. Data never committed; unrelated
working-tree files (EXP-*, ledger, drydock_test_projects) untouched.

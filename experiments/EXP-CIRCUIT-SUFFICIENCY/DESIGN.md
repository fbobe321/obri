# EXP-CIRCUIT-SUFFICIENCY (F2) — DESIGN (AWAITING independent design review before any run)

**Status:** DESIGN ONLY. No simulator built, nothing run. This document goes to independent review; on CLEAR, a fit/sim script is written and *separately* reviewed (same two-gate discipline as EXP-SYNPHYS-WEIGHTS / EXP-SYNPHYS-CEILING) before any consequential run. 2026-11-26.

## 0. Question (falsifiable form)

**What is the minimum CONNECTION-SPECIFIC information needed to reconstruct a circuit's FUNCTIONAL behavior — and does intelligent measurement selection beat random, robustly to model mismatch?**

Operationalized as a **measurement-budget curve**: functional-reconstruction accuracy `A` as a function of the fraction `f` of connections whose true parameters are *measured*, computed per *selection strategy*. The primary scientific outputs are (i) the shape of `A(f)` (knee vs linear), (ii) whether smart strategies reach a target accuracy at smaller `f` than random, and (iii) **whether that advantage survives when the reconstruction model is a different family than the ground-truth generator.**

**This is FUNCTIONAL reconstruction, not parameter reconstruction.** We explicitly allow large per-weight error if function is preserved; we score function, and separately report parameter error to contrast the two.

Motivation (OBRI, reviewed, ORKB): in Allen SynPhys, cell type explains ~7% of synaptic-strength variance and ~89% is reproducible-but-unexplained. F2 asks whether that unexplained per-connection variation *matters for function*, and if so, which connections must be measured.

---

## 1. Ground-truth synthetic circuits (KNOWN parameters; labeled SYNTHETIC)

We generate circuits with fully known true parameters θ* and biologically-plausible heterogeneity. **These are synthetic; no number produced here is a biological measurement.** Heterogeneity is *constrained by* SynPhys where justified, but the circuits remain synthetic test objects.

**≥2 architectures × ≥2 dynamical regimes (4 base families):**

- **ARCH-CPG (conductance-based central pattern generator, STG/pyloric-like).** 3–10 conductance-based cells (Hodgkin-Huxley / Prinz-style multi-conductance), chemical synapses (graded + spike), **electrical coupling (gap junctions)**, short-term plasticity on a subset. Regime: robust rhythmic oscillation (period/phase/duty-cycle are the function). This is the degeneracy-rich regime (Prinz/Marder, Fournier/Marder).
- **ARCH-RNN (rate-based recurrent network).** N = 50–200 rate units, sparse signed connectivity. Two regimes: **(a) decision/attractor** (line-attractor or 2-choice integration — function = categorical choice + integration dynamics) and **(b) chaotic/transient** reservoir regime (function = input-driven trajectory). Tests whether sufficiency differs between a low-dimensional, robust computation and a high-dimensional, sensitive one.
- **(Optional 3rd) ARCH-SNN (spiking E/I balanced network)**, LIF/AdEx, N≈100, included only if GPU budget in §7 permits; balanced regime is known to be sensitive to E/I weight structure — a useful hard case.

**Parameter heterogeneity (constrained by SynPhys where justified, else labeled nominal):**
- Synaptic strengths drawn **lognormal** (SynPhys/Song-2005/Barbour-2007 — justified); within-type CV set from SynPhys subclass heterogeneity.
- Sign (E/I) assigned by cell identity; a minority of mixed/uncertain where biologically motivated.
- Short-term plasticity indices drawn from a distribution (SynPhys STP was ~unpredictable from type — so STP is treated as per-connection latent, a measurable property).
- Electrical-coupling conductances on a sparse subset (SynPhys only has the boolean in the small DB — so gap-junction *strength* is nominal, labeled as such).
- Intrinsic conductances per cell drawn from a Prinz-style plausible range.

**Connections = the measurable units.** A "connection measurement" reveals a connection's true parameter vector (strength, sign, STP, and gap-junction conductance where present), corrupted by **realistic measurement noise** calibrated to SynPhys reliability: single-trial ICC ≈ 0.43, per-connection *mean* reliability ≈ 0.96 at ~tens of repeats (EXP-SYNPHYS-CEILING). We sweep a measurement-noise level (noiseless / mean-reliability-0.96 / single-trial-0.43) to show whether conclusions depend on measurement quality.

---

## 2. The reconstruction procedure (what "measure f% then reconstruct" means)

Given a strategy-selected measured subset M (|M| = f·E connections):
1. **Measured edges:** set to their measured values (+ measurement noise per §1).
2. **Unmeasured edges:** filled by the strategy's prior — type-conditional lognormal mean (the SynPhys-style prior), i.e. exactly the information a connectome + cell-type atlas would give.
3. **Two reconstruction modes (both reported):**
   - **Mode-IMPUTE (pure measurement value):** simulate directly with measured+prior parameters. Isolates the marginal value of having measured those edges.
   - **Mode-FIT (measurement + accessible functional constraint):** treat measured edges as fixed, then fit the *unmeasured* edges to accessible *training* functional data (spontaneous activity + a bank of perturbation responses, see §4) via GPU gradient descent / surrogate-gradient, within the **reconstruction forward model** (which may be mismatched, §3). Tests whether partial measurement + functional data reconstructs function. Mode-FIT is where identifiability/degeneracy bites.
4. Simulate the reconstructed circuit on **held-out test conditions** (different inputs/seeds — never the training conditions) and score functional endpoints (§5).

---

## 3. Model mismatch (THE core robustness check)

For each ground-truth family we run reconstruction under two forward models:
- **MATCHED:** reconstruction model = same family as truth (upper bound; the usual, over-optimistic setting).
- **MISMATCHED (required):** reconstruction model is a **meaningfully different family** than the generator. Concretely:
  - Truth = **ARCH-CPG conductance-based** (gap junctions + graded release + multi-conductance intrinsics); reconstruction model = **reduced rate/phase-oscillator or AdEx** approximation that *omits explicit gap junctions and multi-conductance intrinsics* (folds them into effective synaptic terms). This is a genuine structural-family change, not a reparameterization.
  - Truth = **ARCH-RNN with saturating nonlinearity + synaptic filtering**; reconstruction model = **different nonlinearity + static (no STP) synapses**.
- **Pre-registered decision rule:** a strategy "survives mismatch" only if its advantage over random (§6 metric) remains positive beyond CI **under MISMATCHED**. If advantages exist only under MATCHED, we report that smart selection is **model-specific** (consistent with Transtrum & Qiu 2016) and therefore NOT (yet) a demonstrated route to scalable emulation. This is the headline test; we commit to reporting it either way.

---

## 4. Measurement budgets, selection strategies, functional data

**Measurement fractions (experimental settings, NOT biological claims):** `f ∈ {0, 1, 2, 5, 10, 20, 40, 60, 80, 100}%` of connections. f=0 = priors only; f=100 = all connections measured (still noise-limited and, under MISMATCH, model-limited).

**Selection strategies (all given the SAME budget f at each point — fair matching):**
- **S0 — priors-only.** No measurements; type-conditional prior for every edge. (Defines the f=0 anchor for all strategies.)
- **S1 — random.** Uniformly random subset of connections. The null baseline that smart selection must beat.
- **S2 — oracle-strongest.** Measure the connections with the largest *true* functional sensitivity (computed from θ*). **Biologically UNAVAILABLE comparator** — labeled as a ceiling, not a usable method. Tells us the best achievable if we magically knew importance.
- **S3 — structural/centrality.** Anatomy-only ranking (degree, betweenness, participation in strong loops, gap-junction hubs) — information a connectome gives *without* functional measurement.
- **S4 — functional-sensitivity (TRAIN-only).** Rank connections by sensitivity estimated from *accessible training information only* (the prior model + training perturbation responses), never from θ*. The realistic smart strategy.
- **S5 — active/iterative.** Measure in rounds; after each round, re-estimate sensitivities/uncertainty on the current reconstruction and pick the next connections (greedy). Budget-matched by total measurements.
- **S6 — Bayesian expected-information-gain / information-matching.** Pick connections maximizing expected reduction in posterior uncertainty of the **functional quantities of interest** (information-matching objective, arXiv:2411.02740), not of parameters globally. Budget-matched.

**Training vs test (must differ):** Each circuit has a TRAIN condition bank (spontaneous activity + a set of input drives + a set of perturbations, fixed seeds) used by S4/S5/S6 and by Mode-FIT; and a disjoint TEST bank (different inputs, different seeds, plus — critically — the MISMATCH model). Nothing is scored on a condition it was fit to.

---

## 5. Functional endpoints (what "reconstructed function" means)

Scored on held-out TEST conditions, per architecture:
1. **Neural-state prediction** — correlation / normalized error of per-unit activity traces vs ground truth.
2. **Circuit-output prediction** — the circuit's functional readout: CPG period/phase/duty-cycle (phase-aware metric); RNN choice accuracy + integrated output; SNN population-rate / readout.
3. **Perturbation-response prediction** — response to held-out perturbations (unit silencing, input steps, conductance knockouts) vs truth. (Directly the CAUSAL-TWIN-style test.)
4. **Temporal dynamics** — spectral / autocorrelation / phase-relationship match for oscillatory regimes; Lyapunov-ish trajectory divergence for chaotic.
5. **Robustness across inputs** — accuracy averaged over a distribution of held-out input drives (not a single input).
6. **Cross-condition generalization** — train-bank one input regime, test another (e.g. different drive amplitude / frequency band).

**Primary scalar `A`:** a normalized functional-accuracy in [0,1] aggregating (1)–(4) with pre-registered weights, reported *per endpoint too* (no hiding behind an aggregate). We **also** report mean per-connection parameter error at each f, to make the functional-vs-parameter dissociation explicit (expect: function recovered well before parameters are).

---

## 6. Primary deliverable + how "advantage" is decided

**Measurement-budget curve `A(f)` per strategy, per architecture, per {MATCHED, MISMATCHED}, with CIs** (bootstrap across independent ground-truth circuit instances — the unit of replication is the *circuit draw*, not the timestep).

Derived, pre-registered quantities:
- **Critical fraction f\*:** smallest f at which A reaches 90% of the f=100% ceiling. Compare f\* across strategies.
- **Budget-saving:** f\*(S1-random) − f\*(smart). A strategy "beats random" if this is positive beyond CI at a pre-registered margin (e.g. smart reaches target at ≤ half the random budget).
- **Curve shape:** sharp knee at low f ⇒ "few influential connections dominate function"; near-linear ⇒ "every connection contributes ~equally" (→ no sufficiency shortcut).
- **Mismatch survival:** sign of (A_smart − A_random) under MISMATCHED across f.

---

## 7. GPU / compute plan (6-GPU fleet, Class-I independent, checkpointed)

**Fleet (from `EXP-WORM/gpu/fleet/capability.py`, 6 GPUs):** 4× RTX 4060 Ti 16 GB (.22:0,.22:1,.21:0,.21:1), 1× Quadro RTX 8000 48 GB (.20), 1× RTX 3090 24 GB (.129). The workload is **"same architecture, thousands of independent parameter draws / reconstructions"** — exactly the **Class-I "independent candidates on heterogeneous GPUs, NO numerical pooling"** regime the fleet's own GPU_ACCEL assessment validated (batched small-circuit sims hit ~7k param-sets/s on one 4060 Ti). Each (circuit, strategy, f, seed, noise, {matched/mismatch}) cell is an **independent** job → no cross-GPU numerical dependence; heterogeneous GPUs are fine.

**Execution:** jobs are emitted as validated specs into the persistent **`fleet_runner`** store (`queued/` → `claimed/` → `done/`), LLM-free. Each job: build circuits on-GPU, run Mode-IMPUTE (cheap batched sim) and Mode-FIT (batched gradient reconstruction), write per-cell result JSON + checkpoint. Job granularity chosen so each finishes in minutes (checkpoint-friendly; recoverable via the runner's stale-heartbeat requeue).

**Compute estimate (ORDER-OF-MAGNITUDE, to be firmed in review):**
- Design-matrix cells ≈ 2 primary architectures × ~80 ground-truth circuit draws × 7 strategies × 10 budgets × 2 {matched,mismatch} × ~5 (seed×noise) ≈ **~1.1×10⁵ reconstruction cells.**
- Mode-IMPUTE sim cost is negligible (batched, ~10⁴–10⁵ sims/s/GPU). **Mode-FIT dominates:** each reconstruction ≈ O(10²–10³) batched forward sims for the gradient fit. ⇒ ~10⁷–10⁸ small forward sims total.
- At an effective ~10⁴ fit-sims/s/GPU × 6 GPUs ≈ 6×10⁴/s ⇒ ~1.7×10³–1.7×10⁴ s of pure sim, but with optimization/overhead/retries budget **≈ 200–400 GPU-hours** ⇒ **~2–4 wall-clock days on the 6-GPU fleet**, checkpointed. Memory per job well under 16 GB (smallest GPU), so all 6 GPUs are usable.
- **Pilot first (gate):** 1 architecture (ARCH-CPG), coarse grid (f ∈ {0,5,20,60,100}, strategies S0/S1/S2/S4, MATCHED+MISMATCH, ~20 circuits) ≈ **~10–20 GPU-hours** to validate the pipeline, the metric, and that *any* signal exists, BEFORE the full sweep. No full run without pilot + script review passing.

---

## 8. Honesty / caveats (binding)

- **Synthetic ≠ biological.** Every circuit here is a constructed test object. A low synthetic measurement-budget does **NOT** translate to a human-brain measurement requirement; mammalian/worm numbers do not transfer. The result is about *whether an allocation advantage exists in principle and survives mismatch*, not a biological budget.
- **Matching output ≠ faithful reconstruction.** A circuit reproducing the scored endpoints may still differ mechanistically (this is literally the Prinz/Marder degeneracy point). We therefore report *which* endpoints are matched and treat "function reconstructed" as scoped to the scored, held-out endpoints — never as "the circuit is reconstructed."
- **Oracle strategies (S2, and oracle sensitivity in S4's upper-bound variant) are labeled biologically UNAVAILABLE** and used only as ceilings.
- **Model-mismatch is the load-bearing test.** We commit to reporting the mismatched curves even (especially) if they kill the smart-selection advantage. An advantage that exists only under MATCHED is reported as a likely artifact of knowing the model (consistent with Transtrum & Qiu 2016), i.e. NOT a demonstrated route to scalable emulation.
- **Functional-vs-parameter dissociation** is reported explicitly; we do not conflate low parameter error with reconstructed function or vice versa.
- **Measurement noise is SynPhys-calibrated but the mapping to a given biological assay is nominal.** The noise sweep guards against conclusions that hinge on an optimistic noise assumption.
- **Degeneracy/sloppiness/OED are prior art** (PRIOR_ART.md). The contribution is the quantified, mismatch-tested comparative curve, not the phenomena or methods.

---

## 9. Pre-registered falsifiable outcomes (committed BEFORE running)

| # | Hypothesis | What a POSITIVE looks like | What the NULL looks like (and what it means) |
|---|---|---|---|
| **H1** | Connection measurement matters for function | A(f) rises well above the f=0 priors-only anchor as f grows | A(f) ≈ A(0) flat → **priors already suffice; per-connection measurement doesn't matter for function** (would contradict the SynPhys "must-measure" direction — report plainly) |
| **H2** | Intelligent selection beats random | Smart (S4/S5/S6) reach 90%-of-ceiling at ≤ ~½ the budget of random S1, beyond CI | Smart ≈ random within CI at all f → **NO measurement-allocation advantage; random is as good as smart** → intelligent selection is NOT a route; you must measure ~everything or nothing special |
| **H3 (headline)** | Any advantage SURVIVES model mismatch | (A_smart − A_random) stays positive beyond CI under MISMATCHED | Advantage present under MATCHED but collapses under MISMATCHED → **smart selection is model-specific / an artifact of knowing the generator** → not a demonstrated scalable route (Transtrum-consistent) |
| **H4** | Few influential connections dominate (curve shape) | Sharp knee: large A gain in the first few % of measured connections | Near-linear A(f) → every connection contributes ~equally → **no sufficiency shortcut; sparsity assumption false for this circuit class** |
| **H5** | Function reconstructs before parameters | Functional A high while mean per-connection parameter error still large | Parameter error must be low before A is high → function is NOT cheaper than parameters here |

**A clean NULL (H2 null + H3 null) is a publishable, mission-relevant negative:** it would say measurement-selection intelligence does not help (or doesn't generalize), which directly bounds OBRI's emulation-scaling hopes. We pre-commit to reporting it with the same prominence as a positive.

---

## 10. Workflow / gates (no shortcuts)

1. **This DESIGN → independent design review.** (gate 1)
2. On CLEAR: write the simulator + reconstruction + strategy code; **independent script review.** (gate 2)
3. **Pilot** (§7) → sanity of metric + pipeline + existence-of-signal.
4. Full sweep via `fleet_runner` (checkpointed) → RESULT.md with curves, CIs, the H1–H5 verdicts, and the honest caveats of §8.
5. ORKB claim only after both reviews + a result; mismatch verdict (H3) stated as the headline.

**No consequential run happens before gates 1–2 pass.** This document builds nothing and runs nothing.

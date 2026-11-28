# EXP-CIRCUIT-SUFFICIENCY (F2) — PRIOR ART REVIEW

**Status:** DESIGN-phase prior art (web survey). This is a literature verdict, NOT a result. No experiment has been run. 2026-11-26.

**The F2 question:** What is the minimum *connection-specific* information needed to reconstruct a circuit's **functional** behavior (not its parameters)? Does the per-connection variation that cell type leaves unexplained (OBRI's SynPhys result: ~7% of synaptic-strength variance explained by type, ~89% reproducible-but-unexplained) even *matter* for function — and if so, which connections must be measured? Does *intelligent measurement selection* beat random allocation, and does any advantage *survive model mismatch*?

This review is organized by the eight sub-areas requested, each with a blunt confirmed-vs-uncertain read, then an overall verdict and OBRI's genuinely-new contribution.

---

## 1. Degenerate circuits: many parameter sets → same output (Prinz/Marder — the central prior art)

- **Prinz, Bucher & Marder 2004, "Similar network activity from disparate circuit parameters," Nat. Neurosci. 7:1345–1352.** Built a database of ~20 million three-cell pyloric (STG) models by varying synaptic strengths and intrinsic conductances; showed *indistinguishable* network activity arises from *widely disparate* parameter sets. **This is the foundational statement that function does not uniquely determine parameters (and vice versa) in a biological circuit.** CONFIRMED, landmark.
  - https://www.hms.harvard.edu/bss/neuro/bornlab/nb204/papers/prinz-marder-2004.pdf
- **Successors / the degeneracy program (Marder & Taylor 2011 Nat. Neurosci.; Marder, Gutierrez & Nusbaum 2017 on electrical coupling creating degenerate pathways; Goaillard et al. 2009 on animal-to-animal variability).** Established degeneracy as a general feature: circuits reach the same output through different element combinations; animal-to-animal parameter variability is large yet function is conserved. CONFIRMED.
  - https://www.pnas.org/doi/10.1073/pnas.1010674108 (Marder review)
- **Fournier, Alonso & Marder 2025, "Rhythmic circuit function is more robust to changes in synaptic than intrinsic conductances," eLife 102938 (DOI 10.7554/eLife.102938).** Sensitivity analysis over a population of conductance-based pyloric models: **networks are MORE sensitive to perturbation of intrinsic conductances than synaptic conductances** — i.e. not all parameters are equally function-critical, and *synaptic* strength is comparatively forgiving in this CPG. CONFIRMED and highly relevant: it is direct evidence that *some* connection parameters tolerate large error while others do not.
  - https://elifesciences.org/articles/102938 · https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12037179/
- **Robustness to weight precision:** "Dynamical Characteristics of Recurrent Neuronal Networks Are Robust Against Low Synaptic Weight Resolution" (PMC8740282) — network dynamics survive heavy quantization of weights. CONFIRMED that bulk weight precision is often not function-critical.
  - https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8740282/

**Read:** The qualitative claim "function tolerates large errors in many synaptic parameters; parameters are not uniquely recoverable from function" is **firmly established**. The *complementary* claim OBRI needs — "a small identifiable subset of connections dominates function, and you can choose it under a budget" — is **suggested but NOT quantified as a measurement-allocation problem** by this literature.

## 2. Parameter sloppiness / sloppy models (Sethna / Transtrum)

- **Gutenkunst et al. 2007, "Universally sloppy parameter sensitivities in systems biology models," PLoS Comput. Biol. 3(10):e189.** Multiparameter models generically have sensitivity eigenvalues spread over many decades: behavior depends on a few "stiff" parameter *combinations*; most directions are "sloppy" (huge parameter uncertainty, tiny behavior change). CONFIRMED, foundational.
  - https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.0030189
- **Transtrum et al. — information geometry / "Parameter space compression," and Transtrum & Qiu 2016, "The limitations of model-based experimental design and parameter estimation in sloppy systems" (arXiv:1602.05135).** CRITICAL caveat for F2: in sloppy systems, model-based (optimal) experimental design can be **fragile** — the "most informative" experiment is model-dependent and OED gains can fail to transfer. CONFIRMED and it is the sharpest warning against naive smart-selection claims.
  - https://arxiv.org/pdf/1602.05135
- Machta, Chachra, Transtrum, Sethna 2013, "Parameter space compression underlies emergent theories…" (sloppiness ↔ robustness ↔ evolvability). CONFIRMED context.

**Read:** Sloppiness says **a few stiff combinations dominate behavior** — strong theoretical support that smart selection *could* work. But Transtrum's own follow-up says OED/active selection built on the wrong model can **fail under model mismatch** — which is exactly the robustness check OBRI must run, and which most circuit-reconstruction work does NOT do.

## 3. Identifiability & observability/controllability of neural circuits

- **Montanari, Duan, Aguirre & Motter 2022, "Functional observability and target state estimation in large-scale networks," PNAS 119(1):e2113750119.** Formalizes *functional* observability (reconstruct a *target* subset of states, not the whole system) and gives minimum-sensor placement for it. CONFIRMED and conceptually aligned: you don't need to observe everything to recover the function-relevant part.
  - https://www.pnas.org/doi/10.1073/pnas.2113750119
- **Structural observability & minimum sensor placement for networks** (e.g. arXiv:1507.07205, minimum sensors for robust structural observability). CONFIRMED for linear/structural settings.
- "Predicting how and when hidden neurons skew measured synaptic interactions" (arXiv:1702.00865) — partial observation biases inferred couplings. CONFIRMED caveat: unmeasured connections distort inference of measured ones.

**Read:** Observability theory gives the *minimum-measurement* framing and even a "functional" (target-state) variant — but it is largely developed for **state estimation in linear/structural network-control settings**, not for the "which *parameters* (synaptic weights) must I physically measure to functionally reconstruct a nonlinear biological circuit" question. Adjacent, not the same.

## 4. Network robustness & which weights matter

- **Pruning / ML sensitivity literature:** importance of a weight is set by **how much its removal/perturbation changes function, not by its magnitude** (Moore & Chaudhuri 2020, "Using noise to probe recurrent neural network structure and prune synapses"; general sensitivity-based pruning; PNAS 2025 two-factor consolidation). CONFIRMED: function-based ranking ≠ magnitude ranking, and few connections can be disproportionately important.
  - https://par.nsf.gov/servlets/purl/10282338
- Combined with §1 (Fournier 2025, weight-resolution robustness): CONFIRMED that real/model circuits tolerate large bulk weight error.

**Read:** "Some synapses matter much more than others; function-based importance beats magnitude" is **established in ML and partially in CPG models.** What is NOT established: using that importance as a *measurement-allocation strategy under a fixed budget, benchmarked against random, on biologically-heterogeneous circuits, with model mismatch.*

## 5. Active learning / optimal experimental design for measurement allocation

- **Bayesian OED / expected information gain (EIG):** choose the design maximizing expected posterior-entropy reduction about target quantities (reviews: arXiv:2402.18337; GP-EIG PMC7516703). CONFIRMED mature framework.
- **Information-matching OED (arXiv:2411.02740, 2024):** match data information to the precision required *for the quantity of interest* (not global parameter precision) — **directly the right objective for "functional" reconstruction.** CONFIRMED, recent, and philosophically what F2's S6 should implement.
  - https://arxiv.org/html/2411.02740v3
- **Active learning for practical identifiability (E-ALPIPE, CSBJ 2025 / bioRxiv 2025.07.28.667128):** iteratively pick the most informative next experiment to make parameters practically identifiable. CONFIRMED, recent.
- D-optimal Bayesian interrogation of recurrent nets (arXiv:0801.1883). CONFIRMED older precedent.

**Read:** The *machinery* for S5 (active/iterative) and S6 (Bayesian EIG / information-matching) **already exists and is well-validated in systems biology / dynamical systems.** OBRI would *apply* it, not invent it. Novelty is not the method; it's the comparative, mismatch-tested application to connection-measurement for circuit function.

## 6. Sparse system identification (SINDy)

- **Brunton, Proctor & Kutz 2016 (SINDy) + successors (SINDy-PI, low-data-limit SINDy rspa.2018.0335, Bayesian/rapid SINDy arXiv:2402.15357).** Sparse regression recovers governing equations from comparatively *little* data because only a few library terms are active. CONFIRMED: sparsity → low data requirement. Relevant as a reconstruction method and as evidence that "few active terms" is a recurring theme.
  - https://royalsocietypublishing.org/doi/10.1098/rspa.2018.0335

**Read:** SINDy supports the general "sparse structure ⇒ fewer measurements" intuition and is a candidate reconstruction engine, but it targets *equation discovery from state time-series*, not *allocation of per-connection parameter measurements*. Supporting, not duplicative.

## 7. Measurement-budget / sensor placement in dynamical systems

- Sensor/actuator placement for observability/control (Motter group; structural-observability placement arXiv:1507.07205; simulated-annealing placement PMC6164052). CONFIRMED mature for *state observation*.

**Read:** Mature for choosing *where to observe states*; **not** for choosing *which connection parameters to measure* to functionally reconstruct a heterogeneous nonlinear neural circuit. Different problem instance.

## 8. Neuroscience-specific reconstruction & emulation scaling

- **Whole-brain-emulation roadmaps (Sandberg & Bostrom 2008; State of Brain Emulation Report 2025):** connectome alone is widely argued **insufficient**; functional/chemical per-synapse data (weights, receptors, dynamics) are needed; per-synapse information budget ~100 bits → petabytes for a human brain. CONFIRMED as community consensus that per-connection functional info matters and is the scaling bottleneck.
  - https://brainemulation.mxschons.com/assets/State-of-Brain-Emulation-Report-2025.pdf
- OBRI's own reviewed results (ORKB): SynPhys cell type explains ~7% of synaptic-strength variance, ~89% reproducible-but-unexplained (`CLM-SYNPHYS-WEIGHT-UNPREDICTABLE`, `CLM-SYNPHYS-RESIDUAL-REPRODUCIBLE`); multiple CAUSAL-TWIN negatives (wiring diagram insufficient without measured functional weights). This is the motivation, not external prior art.

**Read:** The *framing* ("how much per-connection info is needed to scale emulation") is in the air in the WBE community, but it is **stated as a bottleneck, not answered with a quantified measurement-budget curve across selection strategies.**

---

## OVERALL VERDICT

**The claim "few influential synapses dominate function; intelligent selection beats random" is PARTIALLY KNOWN — assembled from established pieces, but never integrated, quantified, or stress-tested the way F2 proposes.**

Confirmed by prior art (so NOT novel):
1. Function does not uniquely fix parameters; large parameter error is tolerated along most directions (Prinz/Marder 2004; sloppy models; weight-resolution robustness). **CONFIRMED.**
2. Not all parameters are equally function-critical; synaptic strength is comparatively forgiving vs intrinsic conductances in the STG CPG (Fournier/Marder 2025). **CONFIRMED.**
3. Function-based importance ≠ magnitude; a few connections can dominate (ML pruning). **CONFIRMED.**
4. The *methods* to pick informative measurements (BOED/EIG, information-matching, active learning, functional observability, sensor placement) exist and work. **CONFIRMED.**
5. OED/smart selection can be **fragile under model mismatch** in sloppy systems (Transtrum & Qiu 2016). **CONFIRMED — and under-appreciated.**

**Still OPEN (OBRI's genuinely-new contribution):**
- **(A) The measurement-budget CURVE itself:** functional-reconstruction accuracy vs % of connections measured, computed head-to-head for S0–S6 (priors / random / oracle / structural / functional-sensitivity / active / Bayesian-EIG) with **fairly matched budgets**, on circuits with **SynPhys-grounded heterogeneity** (lognormal strengths, sign/dynamics/electrical-coupling variation). No prior work plots this comparative curve for *connection measurement → circuit function*.
- **(B) The model-mismatch stress test (the core novelty):** does any smart-selection advantage **survive when the reconstruction/forward model is a meaningfully different family than the true generative model?** Transtrum predicts it may collapse; nobody has measured this for neural-circuit connection-measurement. **This is the question that decides whether smart selection is a real route to scalable emulation or a model-specific artifact.**
- **(C) The functional-vs-parameter framing made quantitative:** distinguishing "reconstruct the weights" from "reconstruct the function" as an explicit budget trade-off, with pre-registered nulls, in a system with ground truth.

**Blunt bottom line:** F2 is **not** proposing a new phenomenon or a new method — degeneracy, sloppiness, and OED are all known. F2's contribution is a **rigorous, falsifiable, mismatch-aware *quantification*** that converts scattered qualitative results into a decision-relevant curve: *does intelligent measurement selection offer a scalable route, and does it hold up when you don't already know the model?* That specific, honestly-caveated answer is **open**.

### Sources
- https://www.hms.harvard.edu/bss/neuro/bornlab/nb204/papers/prinz-marder-2004.pdf
- https://www.pnas.org/doi/10.1073/pnas.1010674108
- https://elifesciences.org/articles/102938 · https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12037179/
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8740282/
- https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.0030189
- https://arxiv.org/pdf/1602.05135
- https://www.pnas.org/doi/10.1073/pnas.2113750119
- https://arxiv.org/pdf/1507.07205
- https://arxiv.org/pdf/1702.00865
- https://par.nsf.gov/servlets/purl/10282338
- https://arxiv.org/html/2411.02740v3
- https://www.biorxiv.org/content/10.1101/2025.07.28.667128v1.full
- https://arxiv.org/pdf/0801.1883
- https://royalsocietypublishing.org/doi/10.1098/rspa.2018.0335
- https://arxiv.org/pdf/2402.15357
- https://arxiv.org/pdf/2402.18337
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7516703/
- https://brainemulation.mxschons.com/assets/State-of-Brain-Emulation-Report-2025.pdf

# D1 — State of Whole-Nervous-System Emulation (PRD v1.0 · RI-1 scope A / D1, capstone field-context anchor)

**Date:** 2026-11-22 · **Author:** OBRI Synthesis & Critical-Review agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (RI-1 scope A — the state-of-the-field anchor that frames OBRI's work; last of the 9 deliverables).
**Status:** synthesis deliverable draft. **DO NOT COMMIT** (director commits). **No experiments, no code, no data downloaded, no re-runs — synthesis only.**

**Inputs (synthesized + cited; nothing fabricated; input flags preserved):**
`docs/ri/CELEGANS_ATLAS.md` (D2, verified papers/repos), `docs/ri/D9_DIRECTOR_EXECUTIVE_REPORT.md`,
`docs/ri/D4_REQUIREMENTS_MATRIX.md`, `docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md`,
`docs/ri/D6_MAMMALIAN_VALIDATION.md`, `docs/ri/D7_PROJECT_V_ROADMAP.md`,
`experiments/EXP-SNSR/EXP-SNSR-01_RESULT.md`, `EXP-SNSR-02_RESULT.md`, `CREAMER_LDS_REPRO.md`.
**Light primary-source web verification this pass (access date 2026-11-22):** Sandberg & Bostrom 2008 roadmap;
White et al. 1986 connectome DOI; Zanichelli et al. 2025 state-of-field report (see §1, §9).

**Evidence tiers (carried from D2):** **[PR]** peer-reviewed · **[PP]** preprint (not peer-reviewed) ·
**[SW]** software repo · **[DS]** dataset/portal · **[IN-SILICO]** result on a modelled circuit, not biology ·
**[PRIOR-OBRI]** established in an independently-reviewed OBRI experiment. `[MEASURED]`/`[INFERRED]`/`[DATA-BLOCKED]`
tag the evidence inside a claim.

---

## 0. Thesis (the one paragraph this document exists to defend)

**No demonstrated faithful whole-nervous-system reconstruction exists — in any organism, at any scale — as of
2026-11-22.** What exists is a graded ladder of partial results: a *structurally complete* small connectome
(C. elegans), *measured* functional/signal-propagation atlases that show **anatomy only weakly predicts function**,
connectome-constrained dynamical models that reproduce held-out activity **in observation (calcium) space** at a
useful-but-bounded level (Creamer–Leifer–Pillow LDS, **[PP] preprint**, ~0.81 relative-STAM), and embodied
whole-animal simulations that reproduce *lifelike behavior* without being validated predictors of a specific
animal's neural responses (OpenWorm / c302 / BAAIWorm). Every one of these is **prediction or demonstration, not
reconstruction**, and worm-*like* behavior is **not** faithful reconstruction. The binding obstacle is not model
capacity: OBRI's own `CELEGANS03-H5` refuted the "models-too-simple" hypothesis (a capacity-swept nonlinear MLP
still lost to a stimulus-only baseline), and `SNSR-02` showed a richer kernel class does not extend the advantage
beyond the first synaptic hop (explicit-2-hop coefficient selected **0.0**). The field — and OBRI within it — is
**measurement-limited, not model-limited**, for the beyond-first-hop / functional question: the single missing
quantity is *measured* functional connection strength (synaptic **and** extrasynaptic, release × receptor)
co-registered to whole-circuit function in one preparation, which **no open archive supplies for any species**.

---

## 1. Historical approaches & predictions

Whole-brain / whole-nervous-system emulation (WBE) has, since its inception, split along the axis this report
makes central: **replicate structure and let function emerge** vs **fit function directly from recorded activity**.

- **The structural/scan-and-simulate program.** The canonical articulation is **Sandberg & Bostrom, "Whole Brain
  Emulation: A Roadmap," Future of Humanity Institute Technical Report #2008‑3, Oxford (2008)** [verified this pass:
  ORA/FHI; gwern mirror]. It framed WBE as three sequential capabilities — **scan** structure at sufficient
  resolution, **translate** the scan into a functional model, and **simulate** it computationally — and catalogued
  the resolution/uncertainty at which each becomes feasible. Its implicit prediction was that *given a
  sufficiently detailed structural scan plus known biophysics, function follows.* The convergent evidence below
  (and OBRI's own negatives) is the strongest standing challenge to that implicit sufficiency assumption. A 2025
  reassessment, **Zanichelli, Schons, Freeman, Shiu & Arkhipov, "State of Brain Emulation Report 2025"
  (arXiv:2510.15745)** [verified this pass], re-organizes the field around the same three capabilities (record
  activity · map structure · compute) and catalogues the *gaps* — i.e. 17 years on, the roadmap's structure
  survives but the sufficiency question is still open.

- **The connectomics lineage.** The field's founding demonstration is **White, Southgate, Thomson & Brenner, "The
  structure of the nervous system of the nematode *Caenorhabditis elegans*," *Phil. Trans. R. Soc. B* 314(1165):1–340
  (1986), DOI 10.1098/rstb.1986.0056** [verified this pass] — "the mind of a worm," the first complete synaptic
  wiring diagram of an animal (302 hermaphrodite neurons). This established the *prediction*, still widely held,
  that a complete connectome is the load-bearing substrate for emulation. Modern EM has since delivered the
  hermaphrodite+male reference connectome (Cook 2019 **[PR]**), developmental series (Witvliet 2021 **[PR]**), and
  at mammalian scale the MICrONS cortical cubic-millimetre (2025 **[PR]**) — but the connectome's *predictive
  sufficiency* is exactly what the §7 evidence disputes.

- **The biophysical-reconstruction program (mammalian).** Hodgkin–Huxley conductance modelling scaled up into the
  **Blue Brain / Human Brain Project** reconstruction of a rodent neocortical microcircuit (**Markram et al., *Cell*
  163:456–492 (2015), DOI 10.1016/j.cell.2015.09.029**; successor SONATA circuit, Reimann/Isbister 2024, Zenodo
  11113043 — both carried verified from D6). These are **literature-/data-constrained simulations**, not
  per-individual measured reconstructions; they reproduce *statistics* of cortical dynamics, not a specific
  recorded animal's held-out responses.

- **The functional / data-driven program.** The opposing tradition fits dynamics from recorded activity: global
  brain-state manifolds (Kato 2015 **[PR]**), network-control structure→function (Yan 2017 **[PR]**), the Randi
  2023 measured signal-propagation atlas **[PR]**, and the connectome-*constrained* Creamer LDS **[PP]**. These
  predict activity well in their own regimes but do not claim a reconstructed organism.

**Historical prediction vs outcome, stated honestly:** the dominant early prediction — *complete structure ⇒
emulable function* — has **not** been borne out at the one scale where structure is complete (the worm). The field
has not failed to build models; it has discovered that the **static wiring diagram under-determines the function**,
and that the missing information is a set of *measurements*, not a better algorithm.

---

## 2. Mechanistic vs functional emulation (definitions)

These two targets are routinely conflated; this report keeps them strictly separate, because almost every honest
result below is an instance of one and not the other.

- **Mechanistic emulation.** A model whose *internal variables correspond to biological mechanisms* — identified
  neurons, membrane voltages, conductance-based channels, synaptic/extrasynaptic weights, plasticity rules — such
  that the emulation reproduces behavior *by instantiating the causal machinery*. The claim is about the **parts and
  their causal organization**, not merely the output. c302/BAAIWorm (conductance-based, embodied) and Blue Brain
  (biophysically detailed) are mechanistic in *form*. Crucially, mechanistic *form* does **not** imply mechanistic
  *fidelity*: c302/OpenWorm/BAAIWorm parameters are **hand-tuned / literature-priored `[INFERRED]`, not fit to
  measured function** (D2 §3), so they are **mechanistic demonstrations, not validated mechanistic
  reconstructions**.

- **Functional emulation.** A model that *reproduces the input→output / stimulus→response mapping* of the circuit
  to a stated tolerance, **without requiring its internal variables to be the biological mechanisms**. The Creamer
  LDS (latent linear-Gaussian, emissions = identity in calcium space) and OBRI's SNSR functional-connectivity twin
  are functional emulations: they predict measured responses; their latent states are not claimed to be the
  biophysical truth.

- **Why the distinction is load-bearing.** A functional-emulation success is **weaker** evidence than it looks for
  mechanistic reconstruction: a model can predict held-out responses in observation space while getting the
  mechanism wrong (the "confidently wrong" / unidentifiability failure mode, §5). Conversely a mechanistically
  faithful model that is never fit to measured function (c302) cannot be *claimed* as a reconstruction. **OBRI's
  architecture (D5) forces the distinction explicit** via a mandatory L6 observation model — simulated membrane
  voltage may never be equated with the calcium fluorescence a dataset actually records.

**Faithful whole-nervous-system reconstruction**, the mission's ultimate target, requires **both**: mechanistically
correct, measured-parameter internals **and** validated functional prediction of a *specific* animal's held-out
responses, at whole-circuit scale. **No such demonstration exists.**

---

## 3. Biological-fidelity definitions (the ladder of claims)

To prevent over-claim, fidelity is graded, not binary. This report adopts the OBRI model-ladder (D5 §3, M0–M6) as
the operational fidelity scale and attaches the strict distinctions from D4 §0:

| Fidelity level | What is claimed | Strict boundary held |
|---|---|---|
| **Structural** | the parts + wiring are enumerated | reference connectome ≠ the imaged individual's connectome |
| **Demonstrative** | the model reproduces *a* lifelike behavior | behavior-that-looks-right ≠ this animal's measured responses |
| **Predictive (functional)** | held-out responses beaten vs a baseline, in a stated measurement space | **prediction ≠ reconstruction**; a win is about *one layer under one measurement model* |
| **Mechanistic (measured)** | internal parameters are *measured*, not fitted or inferred | `[MEASURED]` ≠ `[INFERRED]` ≠ `[IN-SILICO]`; a fitted value that reproduces a measurement is not measured |
| **Reconstructive (M6)** | measured mechanism + validated whole-circuit function + continuation | requires all of the above at scale — **unreached, data-blocked** |

Three non-negotiable boundaries run through every fidelity claim (D4 §0, D5 §0):
1. **Prediction ≠ reconstruction.** Even OBRI's strongest worm positive (SNSR-01, +0.0225) is *not* "the connectome
   predicts interventions."
2. **Necessity ≠ correlation; ablation ≠ universal necessity.** Only perturb-and-measure (and, for redundant stores,
   *combinatorial* ablation) adjudicates necessity — a maximally-correlated non-causal decoy fools a
   store-what-changed detector (`[IN-SILICO]` BWSI-02).
3. **Preserve uncertainty.** An unidentified parameter is carried as an observationally-equivalent set / CI, never
   collapsed to one fitted value (EXP-NI02/03/04 precedent: a hidden slow-Na inactivation state is CC-unidentifiable
   d′≈2 yet VC-resolvable d′≈199).

---

## 4. Neural-state reconstruction

"Reconstructing the neural state" means recovering the latent biophysical variables (membrane voltage, calcium,
conductances, synaptic/extrasynaptic weights, plastic/persistent state) from what is actually recorded. The honest
status, per mechanism, is the D4 matrix: **of 15 reconstruction-required mechanisms, 4 are measured only at the
structural/identity/demonstration level and 11 are UNKNOWN — every one of the 11 blocked by a missing *measurement*,
not a missing model; and zero mechanisms are established SUFFICIENT for function** (the one sufficiency claim that
could be tested, anatomy→function, was falsified).

Three structural facts make neural-state reconstruction hard *even where data exists*:

- **The dominant open functional modality is calcium, not voltage and not spikes.** DANDI:001075 is whole-brain
  GCaMP at an ~1.7 s volume rate — a slow, saturating, indicator-filtered proxy. The calcium→voltage inverse is
  **ill-posed** at that resolution; this is why D5 makes the L6 observation model *mandatory and load-bearing*, not
  a wrapper.
- **Where memory lives is specifiable in-silico but unmeasured in biology.** `[IN-SILICO]` BWSI-01/02/03 show
  memory lives in **silent-persistent synaptic weight**, not current activation, and that a scalar weight is not
  robustly sufficient — the **pre/post (release × receptor) decomposition**, and specifically the **presynaptic
  release factor**, is the one channel that stays unrecovered. For the worm this is **UNKNOWN**: no open dataset
  pairs a circuit's pre- and post-learning functional weights.
- **Individual vs reference substitution.** No functional recording in DANDI:001075/000776 has its *own* EM
  connectome; every model substitutes a reference connectome for the imaged animal (a fidelity boundary OBRI
  enforces). "Reconstructing *this* worm" is therefore not possible from open data even at the anatomy layer.

**Net:** neural-state reconstruction is partially achievable in *observation space* (e.g. the Creamer LDS infers a
masked held-out neuron, AVER, at corr 0.92 from the rest of the circuit — §6) but is **not** achievable at the level
of *measured biophysical mechanism* for any whole nervous system with current open data.

---

## 5. Computational tractability

Tractability is **not** the binding constraint, and saying so is itself a finding:

- **Small nervous systems are computationally cheap.** OBRI reproduced the strongest published connectome-constrained
  worm model **on CPU, ≤2 threads, 0 bytes downloaded**, from shipped artifacts (§6). The SNSR twins run CPU-only.
  The Creamer LDS *fit* from scratch is ~4 h (SLURM) to ~40 h (single desktop) — a day, not a barrier. c302/cect are
  pip-installable pure Python.
- **The expensive axis is data acquisition and identifiability, not FLOPs.** The infeasible operation in the Creamer
  reproduction was not compute but a **145-identity leave-one-out re-fit** (145 EM fits) — an *experimental-design*
  cost, not a hardware one. And EXP-NI02/03/04 show some parameters are **unidentifiable from the available
  measurement regardless of compute** (no current-clamp protocol resolves the hidden slow-Na state).
- **Mammalian scale shifts the regime but not the diagnosis.** ~10⁸ neurons (mouse) vs 302 (worm) does make
  whole-brain simulation a genuine compute/storage problem — but D6 scopes the mammalian track to **single neurons /
  small circuits** precisely because the *measurement* gap, not compute, is binding there too. MICrONS functional is
  ~1.35 TB (streamed, not bulk-downloaded); Blue Brain's SONATA circuit ~51.6 GB — large but handled by streaming.

**Tractability verdict:** for small nervous systems, emulation is compute-tractable *today*; the limiting resource
is **measured biological parameters and identifiable measurement protocols**, not computation. A richer/larger model
cannot extract intervention information that is **absent from the static wiring** (the H5 refutation), so throwing
compute at the open-data problem is settled-negative territory (D7 anti-scope §1).

---

## 6. Existing demonstrations AND their failure modes

The honest catalogue — what each demonstration *does* establish, and exactly where it breaks.

### 6.1 C. elegans structural connectome — **[PR]**, the field's furthest structural result
- **Demonstrates:** complete synaptic + gap-junction wiring at single-cell resolution, both sexes (White 1986 →
  Cook 2019), with a developmental variability band (Witvliet 2021) and per-neuron identity (NeuroPAL, Yemini 2021).
  This is the *only* whole-animal connectome that is structurally complete.
- **Failure mode:** structure is of **reference individuals, not the imaged animal**; and — decisively —
  **structure under-predicts function** (§7). A complete wiring diagram is necessary scaffold, not sufficient model.

### 6.2 Randi 2023 measured signal-propagation atlas — **[PR]**, the measured functional anchor
- **Demonstrates:** systematic single-neuron optogenetic stimulation + whole-brain calcium readout with NeuroPAL
  identity → a *measured* functional/signal-propagation atlas (~23,433 stimulated→responding identified pairs),
  including ≥53 candidate purely-**extrasynaptic** pairs (via `unc-31`). Direct measured evidence that a wireless
  signaling layer carries real functional signal.
- **Failure mode (as an emulation target):** it is a *measured map of responses*, not a generative reconstruction;
  and its headline finding is itself a limitation on the whole structural program — **anatomy only weakly predicts
  the measured responses**.

### 6.3 Creamer–Leifer–Pillow connectome-constrained LDS — **[PP] PREPRINT, NOT peer-reviewed**
- **DOI 10.1101/2024.09.22.614271** (PMID 41040343 / PMC12485687; `github.com/Nondairy-Creamer/Creamer_LDS_2024`,
  MIT). The strongest published connectome-constrained worm model, aimed at multi-hop prediction. **[PRIOR-OBRI]
  bounded reproduction** (`CREAMER_LDS_REPRO.md`), CPU, 0 bytes downloaded, from shipped models:
  - **Reproduced (own held-out-ANIMAL regime, in calcium/observation space):** connectome-constrained STAM
    **relative corr 0.81** (paper ≈0.92; gap is ceiling-normalization, absolute model corr 0.14 ≈ paper's ~0.15);
    **shuffled-connectome 0.23** (the specific wiring helps — reproduced); **fully-connected 0.69 on STAMs** (extra
    capacity does *not* beat the constraint on the causal metric — reproduced); masked **held-neuron AVER
    reconstruction corr 0.9203** (paper's "best AVER 0.92" — **exact**).
  - **Failure modes / honest boundaries:** **(i) preprint, not peer-reviewed** — must be cited as such.
    **(ii)** the exact 0.92 relative-STAM scalar was **not** matched (got 0.81 — ceiling-definition mismatch).
    **(iii)** "fully-connected no better" holds on the STAM/causal metric but **not** on the correlation matrix
    (there fully-connected 0.91 > constrained 0.79). **(iv)** it is a **functional emulation in observation space**
    with emissions = identity — not a mechanistic reconstruction, and it does **not** run the held-out-*identity* /
    hop-stratified test (so no OBRI claim of superiority over it is made).

### 6.4 OpenWorm / c302 / BAAIWorm / Sibernetic — **[SW]/[PR]**, the furthest *embodied* integration
- **Demonstrates:** the closest thing to an end-to-end virtual organism — a biophysically-detailed 302-neuron
  conductance network coupled to a soft body and 3-D environment reproducing **lifelike locomotion** (BAAIWorm,
  Zhao 2024 **[PR]**; OpenWorm/c302/Sibernetic **[SW]**, actively maintained, permissively licensed).
- **Failure mode:** **mechanistic demonstrations, not validated predictors.** Parameters are hand-tuned /
  literature-priored `[INFERRED]`, wired from a **generic reference connectome, not the imaged animal**, and
  **none is reported to pass a beyond-first-hop held-out causal-response test**. Worm-*like* behavior is **not**
  faithful reconstruction — this is the single most important over-claim this report guards against.

### 6.5 OBRI's own functional-connectivity twin — **[PRIOR-OBRI]**, a bounded held-out positive and its precise limit
- **SNSR-01 (`EXP-SNSR-01_RESULT.md`): VALID pre-registered POSITIVE, bounded and small.** A leakage-safe
  functional-connectivity twin became the **first model in the C. elegans series to beat the stimulus-only baseline
  on withheld neuron identities** — amp-Spearman **0.1515 vs 0.1291, +0.0225, CI [0.0050, 0.0405], n=29**. Driven by
  a **first-hop structure→function correction (α=0.3, shallow)**, *not* deep connectome propagation; the
  wiring-specific contribution over a degree-null is only ~0.01; 2 of 4 GO clauses are weak bars. Explicitly **NOT**
  "the connectome predicts causal interventions."
- **SNSR-02 (`EXP-SNSR-02_RESULT.md`): BOUNDED-NEGATIVE — the milestone answer.** The advantage does **not** extend
  beyond the first hop: ≥2-hop Δ_DEEP = **+0.0095, CI [−0.0074, +0.0279] (includes 0)**; flips slightly negative at
  d≥3; **explicit-2-hop term β selected 0.0**. Neither stratum alone is CI-separated — the aggregate significance
  comes from pooling (top-ranked ~9% first-hop targets carry disproportionate rank weight).
- **Failure mode / value:** a clean, informative negative that *localizes* the positive and converges with Randi
  2023 / Yan 2017 / the three OBRI CAUSAL-TWIN negatives — the connectome-constrained advantage is first-hop only.

---

## 7. The limits of inference from connectomes alone (the report's central negative)

This is the field's — and OBRI's — most consequential, convergent finding, and the direct refutation of the
structural program's implicit sufficiency assumption (§1).

**The convergent evidence that anatomy under-predicts function:**
- **[PR] Randi 2023** — measured: the wiring diagram only *weakly* predicts measured signal propagation;
  extrasynaptic signaling helps close the gap.
- **[PR] Yan 2017** — control-theoretic structure→function on the wiring diagram; a classic connectome-constrained
  baseline whose limits frame the gap.
- **[PRIOR-OBRI] three CAUSAL-TWIN negatives + `CELEGANS03-H5`** — a capacity-swept, regularized nonlinear MLP with
  multi-hop + gap junctions reproduced the linear twin bit-for-bit and **still lost to stimulus-only**
  (connectome adds nothing, V2 Δ=−0.010, CI incl 0), the richer model *worse*. This **refutes the "models-too-simple"
  hypothesis (H5) directly.**
- **[PRIOR-OBRI] SNSR-02** — a richer kernel class does not extend the advantage beyond first hop (β=0.0).

**Why this licenses "measurement-limited, not model-limited":** a richer model cannot extract intervention
information that is **absent from the static wiring**. The information that closes the gap is *measured functional
quantity*, and the connectome does not contain it. Specifically, the limits of connectome-only inference are:
1. **EM contact ≠ functional weight.** Anatomical adjacency gives who-*could*-connect, not how-strong; cross-species,
   Allen SynPhys measured weights show proxies predict connection-probability (AUC 0.709) but **not magnitude**
   (`[MEASURED, cross-species]` SYNPHYS01). The MICrONS same-animal structure+function pairing has an **EM-*predicted***
   weight, exactly the quantity shown insufficient.
2. **The wireless layer is missing from the wiring diagram.** The neuropeptidergic "connectome" (Ripoll-Sánchez
   2023 **[PR]**) is a dense, decentralized signaling layer with **measured** ligand↔receptor vocabulary and
   expression but **computationally INFERRED** neuron-to-neuron edges and **DATA-BLOCKED** edge weights. OBRI's
   attempt to add expression-*predicted* extrasynaptic edges to a linear twin (CELEGANS02) **collapsed to exactly
   w=0** — a dead-end for *that inferred structure + that model class*, **not** evidence extrasynaptic signaling is
   unimportant (its measured importance is independently established).
3. **Individual-specific wiring is unmeasured.** Reference-connectome substitution is unavoidable with open data.
4. **No open archive, in any species, pairs *measured* functional synaptic weights with whole-circuit function in
   one preparation** (D5 §6, D6 §4.2, D9 §7). The worm block and the mammalian block are the **same** block — its
   species-generality is itself a key finding (D6): the constraint is a **measurement-specification gap, not a worm
   artifact.**

**Conclusion of §7:** a complete connectome is **necessary scaffold and not a sufficient model.** Inference from
connectomes alone reaches, at best, a weak **first-hop** structure→function correction; the polysynaptic / functional
circuit is not recoverable from wiring without measured functional weights — synaptic and extrasynaptic.

---

## 8. Required reporting (PRD RI-1 scope A)

### 8.1 State-of-the-field verdict (one paragraph)
As of 2026-11-22 there is **no demonstrated faithful whole-nervous-system reconstruction** in any organism. The
furthest results are complementary and partial: a structurally complete small connectome (C. elegans, White 1986 →
Cook 2019 **[PR]**) that is **necessary but not sufficient**; measured functional atlases establishing that
**anatomy under-predicts function** (Randi 2023, Yan 2017 **[PR]**); a connectome-constrained dynamical model that
predicts held-out activity usefully but boundedly **in calcium/observation space** (Creamer LDS **[PP] preprint**,
~0.81 rel-STAM reproduced); and embodied simulations that reproduce **lifelike behavior without being validated
per-animal predictors** (OpenWorm / c302 / BAAIWorm **[SW]/[PR]**). OBRI's independently-reviewed work sharpens the
field verdict rather than contradicting it: one bounded held-out positive localized to the **first synaptic hop**
(SNSR-01, +0.0225), a precise negative showing **no beyond-first-hop extension** (SNSR-02, β=0.0), and the H5
refutation showing a **richer model does not close the gap**. The field is **measurement-limited, not
model-limited**: the decisive missing quantity is *measured* functional connection strength (synaptic + extrasynaptic,
release × receptor) co-registered to whole-circuit function in one preparation — which **no open dataset supplies for
any species**. Prediction is not reconstruction; worm-like behavior is not faithful reconstruction.

### 8.2 Top-3 demonstrated capabilities (with evidence tier)
1. **Structurally complete whole-animal connectome (C. elegans).** **[PR]** — White 1986 (DOI 10.1098/rstb.1986.0056)
   → Cook 2019; developmental variability (Witvliet 2021); per-neuron identity (NeuroPAL 2021). *The only
   structurally complete whole-animal wiring diagram.* **Boundary:** reference individuals, not the imaged animal;
   structure under-predicts function.
2. **Connectome-constrained held-out activity prediction in observation space.** **[PP] preprint** — Creamer–Leifer–
   Pillow LDS; **[PRIOR-OBRI] reproduced** at ~0.81 rel-STAM (shuffled 0.23; fully-connected 0.69 on STAMs; masked
   held-neuron AVER corr 0.9203 exact), CPU, 0 bytes downloaded. *The specific wiring measurably helps in calcium
   space.* **Boundary:** not peer-reviewed; functional (not mechanistic) emulation; no held-out-identity / hop test.
3. **Embodied whole-animal behavioral demonstration.** **[SW]/[PR]** — OpenWorm/c302/Sibernetic + BAAIWorm (Zhao
   2024) reproduce lifelike locomotion from a conductance network + soft body + environment. *The furthest end-to-end
   integration.* **Boundary:** `[INFERRED]` hand-tuned parameters on a reference connectome; a demonstration, **not**
   a validated predictor of a specific animal's neural responses. *(OBRI's own SNSR-01 bounded first-hop positive is
   a fourth, smaller, **[PRIOR-OBRI]** demonstrated capability — a leakage-safe held-out functional positive,
   explicitly not connectome-predicts-interventions.)*

### 8.3 Top-3 open questions
1. **Are the connectome + *measured* functional responses sufficient to predict beyond-first-hop individual
   responses?** SNSR-02 says **not** with current open data/models. **Blocking measurement:** co-registered
   **MEASURED** synaptic + extrasynaptic (release × receptor) connection strengths cross-registered to a Randi-style
   stim→whole-brain-response assay — the single highest-value missing measurement, convergently named by three
   independent OBRI lines; **owner-gated, no open dataset.**
2. **Can the latent biophysical/neural state be reconstructed as *measured mechanism* (not just predicted in
   observation space)?** Blocked by the calcium-not-voltage modality and the ill-posed calcium→voltage inverse at
   1.7 s; some parameters are **unidentifiable from the available measurement regardless of compute** (NI02/03).
   **Blocking measurement:** cell-type-resolved voltage/conductance recordings to calibrate the L6 forward model.
3. **Where is learned information physically stored, and does the in-silico "memory = persistent synaptic weight"
   necessity hold biologically?** Specified `[IN-SILICO]` (BWSI) but **UNKNOWN** for any real nervous system — no
   open longitudinal before→after-learning functional-weight dataset exists. *(Cross-cutting fourth: does the
   reconstruction **methodology** generalize across species? Partially validated for the synaptic-weight layer
   cross-species (SYNPHYS01) but the biology-specific layers — mammalian spiking, active dendrites — are expected
   not to transfer, D6.)*

---

## 9. Provenance / honesty footer

Synthesis only. **No code written, no experiment run, no data downloaded, no git commit (director commits).**
All internal DOIs/PMIDs/DANDI-ids/result-files are carried from the verified inputs (CELEGANS_ATLAS/D2, D4, D5, D6,
D7, D9, EXP-SNSR-01/02, CREAMER_LDS_REPRO) and are **not re-verified from primary source in this pass** except the
three WBE-specific historical/contemporary references below, verified via web on **2026-11-22**:
- **Sandberg A, Bostrom N. "Whole Brain Emulation: A Roadmap." FHI Technical Report #2008‑3, Oxford (2008)** —
  verified (Oxford Research Archive / FHI; gwern mirror).
- **White JG, Southgate E, Thomson JN, Brenner S. "The structure of the nervous system of the nematode
  *C. elegans*." *Phil. Trans. R. Soc. B* 314(1165):1–340 (1986), DOI 10.1098/rstb.1986.0056** — verified
  (Royal Society Publishing / ADS).
- **Zanichelli N, Schons M, Freeman I, Shiu P, Arkhipov A. "State of Brain Emulation Report 2025."
  arXiv:2510.15745 (2025)** — verified (arXiv abstract); used only as a contemporary field-framing anchor (abstract
  states scope, not a demonstration claim).

**Input flags preserved throughout:** Creamer–Leifer–Pillow LDS = **bioRxiv preprint, NOT peer-reviewed**
(10.1101/2024.09.22.614271 / PMID 41040343); the exact 0.92 rel-STAM scalar was **not** matched (reported honestly as
0.81); c302/OpenWorm/BAAIWorm parameters are `[INFERRED]` hand-tuned, not fit to measured function; in-silico
BWSI/CHKPT/SYNSNN/NI results are **sufficiency for *modelled* circuits**, not statements about where real memories
live; SNN engineering-utility results are on a separate scorecard, never evidence about biological importance; exact
peptide–GPCR pair count **not re-verified**. **The thesis the evidence supports:** no demonstrated faithful
whole-nervous-system reconstruction exists; the field — and OBRI — are **measurement-limited, not model-limited**,
for the beyond-first-hop / functional question. **Prediction ≠ reconstruction; worm-like behavior ≠ faithful
reconstruction** — held in every claim above.
</content>
</invoke>

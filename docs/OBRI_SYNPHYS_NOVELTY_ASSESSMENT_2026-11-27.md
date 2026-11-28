# OBRI SynPhys "Measurement-Necessity" — Publication Novelty Assessment (2026-11-27)

Assessment only (no drafting/outreach). Verdict labels: NOVEL / PARTIALLY-NOVEL / ALREADY-PUBLISHED.
All OBRI findings are on the public Allen Synaptic Physiology dataset, held-out-by-preparation.

## Per-finding verdict

**F1. Weight (PSP amp) only ~7% type-predictable, held out across preparations — PARTIALLY-NOVEL.**
Campagnola et al. 2022 *Science* already report that the *strength axis accounts for substantial
heterogeneity WITHIN subclass* (qualitative) and Song 2005 / Barbour 2007 established lognormal
within-type weights. The *direction* is established. What is new is a held-out-by-preparation
variance-partition number (R²≈0.07 exc, ~0 inh). That is a quantification of a known qualitative
fact, not a concept. (science.org/doi/10.1126/science.abj5861; pubmed 17983670)

**F2. STP ~0% and electrical coupling-coefficient ~0% type-predictable — PARTIALLY-NOVEL, risky.**
Campagnola 2022 explicitly reports STP/variance IS subclass-dependent (Pvalb low- vs Sst/Vip
high-variance) — but as a *within-sample descriptive* association. OBRI's point (it does not
*transfer* under leave-preparation-out per-connection prediction) is a genuine methodological
nuance, but a reviewer can read it as a weaker/contradictory re-analysis of a *Science* result
rather than a discovery. Coupling-coefficient null is underpowered (n=292); the jc "positive"
was correctly retracted as an Rin confound — good rigor, but thins the contribution.

**F3. RICHER measured biology adds ~nothing beyond cell type (held-out-by-prep) — the most novel single piece (PARTIALLY-NOVEL).**
I found no published held-out-by-preparation test showing intrinsic ephys + layer + soma distance
+ morphology/anatomy + a matched nonlinear model add essentially nothing beyond cell type for
per-connection strength. This is a real negative that is not in Campagnola 2022. Weakness: it is a
negative result on one dataset, and the Comms Biol 2022 work below is adjacent prior art.

**F4. Reliability-ceiling decomposition (residual is ~96%-reproducible biology, not trial noise) — PARTIALLY-NOVEL.**
The *method* (noise/reliability ceiling, split-half, variance partition) is standard in systems
neuroscience (fMRI/encoding-model literature) and, crucially, Moradi & Ascoli 2022 *Commun Biol*
("Normalized unitary synaptic signaling… predicted by deep learning") already **benchmark synaptic-
property prediction against experimental variability** and hit 90–96% of the measurement ceiling —
but for *type-pair-level* signals from cell type + 75 covariates, with a jackknife (not leave-prep)
design, and a POSITIVE result. OBRI's specific contribution — a within-synapse first-pulse
reliability ceiling on the *public SynPhys* data, used to show the *per-individual-connection*
residual is reproducible — appears not previously published, but the framework is not new.
(nature.com/articles/s42003-022-03329-5)

**F5. Within-presynaptic-cell ICC=0.285 (source cell explains ~29%) — ALREADY-PUBLISHED (qualitatively), underpowered.**
Target-cell-specific synaptic properties (the same axon differs across its targets) are a classic,
well-established result (Markram/Thomson/Reyes target specificity). The ICC number is new but
n=46 cells, wide CI, explicitly not promoted. Not a standalone contribution.

## Blunt overall verdict

**No single finding is Nature/Science-novel; each is largely confirmatory of Campagnola 2022 plus
classic lognormal / target-specificity literature.** The strongest external threat is Moradi &
Ascoli 2022 *Commun Biol*, which already published the "predict synaptic properties, benchmark
against experimental variability" paradigm and got a positive type-level result. The genuinely
novel, defensible kernel is the **synthesis/framing**: a *unified held-out-by-preparation
variance-partition + reliability-ceiling decomposition on the open SynPhys dataset* showing that
per-*individual*-connection functional parameters (weight, STP, coupling) are ~90% reproducible
biology yet largely NOT inferable from any measured biology — reframed as a **"reconstruction
measurement budget."** That integrative framing + the richer-features-no-gain negative (F3) are
the only parts not already in print. The reconstruction-budget angle is rhetorically novel but
mechanistically confirmatory.

## Realistic venue tier

- **Nature/Science as novel: NO** (Campagnola owns the flagship; Moradi/Ascoli owns the ceiling-benchmark method).
- **Specialist / methods journal (eNeuro, Network Neuroscience, Commun Biol, J Neurosci, PLoS Comput Biol): PLAUSIBLE**, but only if strengthened beyond the current negatives.
- **As-is: borderline not-publishable-as-novel** — reads as a careful re-quantification of known results.

## What would raise novelty (ranked)

1. **Sufficiency / function test** (the real payoff): show that *inferring* vs *measuring* per-edge
   weights changes a reconstructed circuit's held-out behavior — turns a descriptive negative into
   a reconstruction-necessity claim. This is the differentiator from all prior art.
2. **Power the within-cell correlation (F5)** on a dataset with many synapses/neuron (multi-patch
   octuple recordings; MICrONS functional connectomics) — a real ICC with tight CIs would be new.
3. **Full SynPhys per-pulse data** for a proper per-synapse reliability ceiling at scale.
4. **Cross-dataset replication** (hippocampus/EC, MICrONS) to show generality.

Sources: science.org/doi/10.1126/science.abj5861 · nature.com/articles/s42003-022-03329-5 ·
pubmed.ncbi.nlm.nih.gov/17983670 (Barbour 2007).

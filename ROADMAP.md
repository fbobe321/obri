# OBRI Roadmap

Progress is by **evidence-based completion**, not dates. Current program level on the
achievement ladder (`docs/VALIDATION_CRITERIA.md`): **level 2** (predict an individual's
unseen neural activity), with first level-3 probes. Levels 4–6 are explicitly unproven.

## Milestone 1 — Public foundation *(in progress)*
Clean, reproducible repository: OBRI identity + README, install + runnable examples, tests
+ CI, initial research docs, contributor guidelines, explicit limitations. License and
release-audit reviewed. **Gate:** first public push requires maintainer approval.

## Milestone 2 — Reproducible biology
Publish the human-neuron held-out prediction and synapse-validation demonstrations with
documented data sources, baselines, and known failures (incl. the identifiability results:
where simple models win, and where current-clamp cannot distinguish mechanisms).
Docs: `docs/NEURON_FUNCTIONAL_VALIDATION.md`, `docs/SYNAPSE_IDENTIFIABILITY.md`,
`docs/MEASUREMENT_REQUIREMENTS.md`.

## Milestone 3 — Reproducible fMRI research
Publish the image-conditioned fMRI prediction pipeline (NSD) and baseline evaluations with
exact train/test splits and noise-ceiling methodology, runnable without the full stimulus
archive where terms permit. Docs: `docs/TOPDOWN_FMRI.md`.

## Milestone 4 — Community benchmarks
Standardized evaluation tasks with well-defined held-out conditions; leakage prevention;
a clear separation between public evaluation sets and genuinely independent tests.

## Milestone 5 — Multiscale experiments (Track C)
Controlled experiments linking detailed neuronal models to reduced-resolution observations
— the information-loss curve and the minimum-information table.
Design: `docs/INFORMATION_SUFFICIENCY.md`.

## Milestone 6 — Expanded collaboration
Attract external contributors; support independently reproduced results; grow the
benchmark suite and the three research tracks.

## Research tracks (ongoing, in parallel)
- **A — bottom-up biological reconstruction**: neurons, synapses, intracellular state,
  plasticity, small circuits, identifiability.
- **B — top-down functional modeling**: fMRI (and later EEG/other) response prediction,
  individualization, longitudinal dynamics.
- **C — multiscale convergence**: what higher-level observations can recover about the
  underlying biology.

The long-term ambition — foundations for faithful, ideally non-destructive, whole-brain
emulation — is stated openly and **without** overstating present capabilities.

# Contributing to OBRI

Thank you for helping reconstruct neural circuits — honestly. OBRI's current focus is the
fly connectome, biologically-grounded plasticity on real wiring, and the OBRI Reconstruction
Challenge (OBRI-RC) benchmark (see [`README.md`](README.md) and
[`docs/SCOREBOARD.md`](docs/SCOREBOARD.md)). Contributions range from code and tests to
experiments, datasets plumbing, and scientific review.

## Ways to contribute
- **Computational neuroscience** — connectome-constrained circuit models, neuron/synapse
  models, plasticity rules, biological validation.
- **Machine learning** — reconstruction methods, identifiability, representation learning.
- **Data engineering** — dataset ingestion, provenance, reproducibility, experiment infra.
- **HPC** — efficient spiking simulation, scaling, acceleration.
- **Scientific evaluation** — OBRI-RC benchmark tasks, held-out tests, statistics,
  experimental design, independent/adversarial reviews.

Start with issues labeled [`good first issue`](../../issues?q=label%3A%22good+first+issue%22)
and read the relevant `docs/`.

## Ground rules (scientific integrity is non-negotiable)
Any empirical claim must include, and PRs are reviewed for:
1. **Held-out validation** — withhold whole stimuli/sessions/protocols, not random
   time-points (state the split; avoid leakage).
2. **Simple baselines** — a null, a memorization/lookup, and (for fMRI) a non-personalized
   baseline. Beat them or say you didn't.
3. **A noise ceiling** — report the measurement's own reproducibility and read error
   relative to it.
4. **Uncertainty** — bootstrap/CI on headline numbers.
5. **Evidence level** — tag each result: *biological prediction* (held-out) / *biological
   reproduction* (fit) / *simulator agreement* / *mechanistic plausibility* / *exploratory
   simulation* (`docs/VALIDATION_CRITERIA.md`).
6. **Negative results stay.** Do not delete or massage contradictory findings.
7. **No overclaiming.** Predicting neural activity is not perception, memory, cognition, or
   identity. Say what a result does *not* show.

## Development setup
```bash
python -m venv .venv && .venv/bin/pip install -e .[dev]
.venv/bin/python -m pytest -q          # tests requiring external data skip automatically
```
- **Never commit** raw datasets, model weights, experiment caches, or large binaries
  (`.gitignore` enforces this; CI checks for large files). Datasets are fetched locally
  with the download instructions in `docs/` and recorded in `data-manifests/`.
- Experiments live under `experiments/`, log to the registry (seed, code revision,
  params, metrics), print a summary, and provide a one-line reproduce command.
- Add tests under `tests/`; keep them data-independent (or skip gracefully when data is
  absent).

## Workflow
1. Open or claim an issue (use the templates; concrete acceptance criteria).
2. Branch, implement, add tests, run `pytest -q`.
3. Open a PR with the template filled in. Routine changes get normal review; new
   results/benchmarks/protocol changes need maintainer review (`GOVERNANCE.md`).

By contributing you agree your contributions are licensed under Apache-2.0.

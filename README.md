# OBRI — The Open Brain Reconstruction Initiative

**Reconstructing neural circuits — from connectome to plasticity — and measuring honestly how
much is actually recoverable.**

OBRI is an open, reproducible research project asking a precise scientific question: taking a
**connectome-constrained** neural circuit, can we (a) reproduce its measured activity, (b) make
it change its own synapses through local, biologically-grounded plasticity, and (c) **predict
changes measured in real nervous systems under conditions we did not fit** — while rigorously
separating what is genuinely recovered from what only *looks* recovered?

> **What OBRI is *not*.** OBRI has **not** achieved mind uploading, consciousness preservation,
> or biological reconstruction of any individual brain, and makes **no** such claim. It does not
> reconstruct memories, cognition, or identity. It is a reproducible, honestly-evaluated research
> project. Every result below is tagged with its **evidence level**, and **negative results are
> kept visible** — they are often the point.

> **Status:** local release candidate (internal project name: *Project V*). Prepared for open
> collaboration; nothing is published yet. See [`ROADMAP.md`](ROADMAP.md),
> [`CONTRIBUTING.md`](CONTRIBUTING.md), and the source-of-truth [`docs/SCOREBOARD.md`](docs/SCOREBOARD.md).

> **Earlier exploratory context (retired framing).** Prior iterations of this project were
> organized around three speculative "tracks" (bottom-up biophysics, top-down human fMRI,
> multiscale convergence) oriented toward the whole-brain-emulation question. Some of that
> exploratory code still lives under `experiments/` (e.g. `EXP-GN*`, `EXP-TB*`, `EXP-TC*`,
> `EXP-NF*`) and on the scoreboard with its honest (often null) results. The **current** program
> is narrower and more grounded: the fly connectome and biological plasticity, below. The old
> "tracks / brain-uploading" framing is **not** OBRI's claim.

## What OBRI currently works on

1. **Fly connectome reconstruction.** Reproduce a published whole-brain *Drosophila* connectome
   simulation (the Shiu et al. leaky-integrate-and-fire model, 127,400 neurons / 14.69 M edges)
   and characterize what structure does and does not determine about dynamics.
2. **Biologically-grounded plasticity (a unified local rule).** On the **real** mushroom-body
   wiring, let the circuit change its own synapses via a local, dopamine-gated, three-factor rule
   — no global backpropagation — and test it against published fly-plasticity measurements.
3. **The OBRI Reconstruction Challenge (OBRI-RC).** A versioned open benchmark that scores
   *how much of a neural generating system is reconstructed* on **three independent levels that
   are never collapsed** into one deceptive number (see below and [`docs/OBRI_RC_SPEC.md`](docs/OBRI_RC_SPEC.md)).

## Evidence levels (used on every claim)

Claims are tagged (see [`docs/SCOREBOARD.md`](docs/SCOREBOARD.md) for the authoritative record):

- **reproduced reference** — reproduces a published simulation/measurement.
- **synthetic_validation** — demonstrated on a model with known synthetic ground truth (real
  structure, *modeled* function). **Not** a biological result.
- **held-out biological prediction** — predicts independent biological measurements not used in
  fitting; often **SUMMARY-LEVEL** here (see the data-access note).
- **exploratory_scaling / diagnostic** — measured exploration; no biological claim.
- **not_evaluable** — a level (usually mechanistic/E3) that cannot be scored because the ground
  truth is not independently known. Never reported as 0 or 1.

## What we have actually demonstrated (honest, traced to the scoreboard)

**Fly connectome (reproduction & dynamics)**
- The Shiu reference connectome simulation is **reproduced** (sugar-pathway activation
  ~416 k spikes/30-trial vs the paper's >400 k; byte-identical spike counts across three
  backends). *reproduced reference* — [`FLY01/02/03`](docs/SCOREBOARD.md).
- **Firing regime is set by structure, not size**, and **matched statistical nulls never ignite**:
  degree- and E/I-preserving nulls stay silent at every scale, while the real connectome ignites
  *conditionally* on its captured recurrent core. *exploratory_scaling* — [`NSE02/NSE04`](docs/SCOREBOARD.md).

**Mushroom-body plasticity on real wiring**
- The connectome mushroom-body circuit **learns** a dopamine-gated association on its real wiring
  (CS+ −35.9 % vs CS− −1.2 %, 28.7× discrimination; DAN-required). *synthetic_validation*
  (real structure, modeled learning) — [`FLY16`](docs/SCOREBOARD.md).
- A **single unified, local three-factor rule** produces **bidirectional, magnitude-dependent**
  plasticity (strong boutons depress, weak boutons potentiate) and composes a second-messenger
  axis (Yamada) with a timing axis (Handler) **without regression**. *synthetic_validation* —
  [`PL02/PL09`](docs/SCOREBOARD.md). This is *computational* learning with biologically-motivated
  rules; it is **not** fit to biology.
- **Held-out biological prediction (summary-level):** fitting the rule **only** on Yamada 2024's
  cAMP/LTD arm, it then predicts the held-out cGMP/**LTP** arm's paired-pulse-ratio *direction*
  (a decrease), observed −25 % inside the pre-registered analytic band [−87 %, −12 %].
  *held_out_biological_prediction (SUMMARY-LEVEL, qualified; N = 5–7)* — [`PL03`](docs/SCOREBOARD.md).
  **Honest limit:** the plasticity *sign* is **encoded** via the receptor mechanism, **not**
  predicted de novo.

**The headline negative — kept prominent**
- **BV01 (independently confirmed): the *frozen* unified rule FAILS to predict Stahl 2022
  zero-shot.** Asked, with no refitting, to reproduce Stahl's compartment-graded ACh-release
  gradient (potentiation proximal → depression distal), the model produces the **wrong sign**
  (slope ≈ **+0.035** where a **negative** slope is required; bootstrap **P(slope < 0) = 0.00**)
  and misses the aversive γ2–γ3 reversal. An independent adversarial review **confirmed** the
  negative is real (faithful target, no leakage, corroborated by a separate code path). The
  failure **localizes a wrong assumption** — the same uncalibrated EM-contact count sets *both*
  the readout weight and the magnitude-sign proxy. *synthetic_validation; held_out_biological_prediction
  (summary-level) at best; e3 = not_evaluable* — [`BV01`](docs/research/BV01_STAHL_VALIDATION.md),
  [review](docs/research/BV01_REVIEW.md).

**OBRI-RC benchmark findings**
- **Output equivalence ≠ internal equivalence** (pooled measurement gives near-perfect held-out
  output yet weak internal recovery) — reproducible in under a minute, see the demo below.
  *synthetic_validation* — [`TC03b`](docs/SCOREBOARD.md).
- The benchmark **distinguishes genuine learning from mere output-prediction**: a
  correct-stationary-but-wrong-*learning* model is exposed by a forgetting-curve probe.
  *synthetic_validation* — [`TC06`](docs/SCOREBOARD.md).
- On a real human neuron (DANDI 000023 Patch-seq), **adaptation (AdEx) generalizes out-of-
  distribution where a simpler LIF does not** (spike-count MAE 3.5 vs 26.5). *held-out biological
  prediction* — [`HUM02`](docs/SCOREBOARD.md).

**No result here demonstrates reconstruction of a real brain.** All mechanistic (E3) results are
synthetic; biological results are held-out *prediction* (often summary-level), not mechanistic
validation.

## A data-access limit we are explicit about

For all four target fly-plasticity papers (Davidson, Handler, Yamada, Stahl), **no raw/source
data is publicly retrievable** — on-request or plot-only, and the Stahl Dryad deposit is
**verified non-public**. Every biological-plasticity claim here is therefore **summary-level**
and carries that qualifier. A true raw held-out test needs the authors' data or the Dryad deposit
to be unlocked; the pipelines **auto-upgrade** to raw fidelity the moment real data is provided
(see [`docs/research/FLY_PLASTICITY_DATA.md`](docs/research/FLY_PLASTICITY_DATA.md)).

## Quickstart — reproduce a result in under a minute

```bash
git clone <this-repo> obri && cd obri
python -m venv .venv && .venv/bin/pip install -e .[dev]   # numpy, scipy, pytest
.venv/bin/python -m pytest -q                              # fast suite (data tests skip)
```

**Self-contained reproducible demo** — no data, no connectome, no GPU; shows *output ≠ internal*:

```bash
.venv/bin/python experiments/EXP-REPRO-DEMO/run_demo.py
```

Expected (seed 0, fast config): held-out **output** E1 ≈ 0.95 (null 0.00) but internal
**W_corr** ≈ 0.60 — the reconstruction matches the measurement while recovering the mechanism
only weakly. The script prints a PASS/FAIL verdict against explicit thresholds. Full description,
expected output, and limitations: [`experiments/EXP-REPRO-DEMO/README.md`](experiments/EXP-REPRO-DEMO/README.md).

The larger synthetic benchmark suite (T0/T1/T3, multiple seeds, baselines, leakage check) is
[`experiments/EXP-BM01/run_suite.py`](experiments/EXP-BM01/run_suite.py).

## Data & reproducibility

- **No datasets are committed.** DANDI datasets (e.g. 000023 human Patch-seq, CC-BY-4.0) are
  fetched locally; provenance manifests live in [`data-manifests/`](data-manifests) and download
  instructions in [`docs/LIVING_DATA_INVENTORY.md`](docs/LIVING_DATA_INVENTORY.md).
- **The Shiu *Drosophila* reference model is MIT-licensed but is *not* bundled here.** Its clone
  lives under `external/` (git-ignored) and is pinned by revision in `data-manifests/`; obtain it
  from the upstream repository per those instructions.
- Experiments are **seeded and logged** (code revision, parameters, metrics); each prints a
  summary and writes a JSON artifact.
- The OBRI-RC benchmark ships a **downloadable local evaluator only** — there is **no hosted,
  blind leaderboard** (building one would require sandboxed execution; see the spec). We do not
  fake a blind leaderboard.

## Contributing

OBRI needs computational neuroscientists, ML researchers, data engineers, HPC folks, and
scientific reviewers. Scientific integrity is non-negotiable — held-out validation, simple
baselines, noise ceilings, uncertainty, explicit evidence levels, and **negatives that stay**.
Start with [`CONTRIBUTING.md`](CONTRIBUTING.md), [`GOVERNANCE.md`](GOVERNANCE.md), and
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## License & citation

[Apache-2.0](LICENSE). Please cite via [`CITATION.cff`](CITATION.cff). OBRI is independent
research and claims **no** institutional affiliation.

## Independently-reviewed research record (updated 2026-11-19)
OBRI tracks two independent dimensions per experiment: **maturity** (independently reviewed / completed-awaiting-review / preliminary), separate from **outcome** (positive / negative / mixed). A negative is a valid scientific outcome, not a lower maturity.

**Independently-reviewed experiments — 1 positive · 5 negative · 2 mixed:**

| Experiment | Outcome | Question |
|---|---|---|
| EXP-ALLEN01 | positive | Can an individual neuron's activity be predicted from an INCOMPLETE recording of the surrounding population? |
| EXP-IBL01 | mixed | Which neural representations are reproducible across individuals/sessions/regions, and how much is SHARED vs INDIVIDUAL-specific? |
| EXP-CELEGANS01 | negative | Does a connectome-constrained reconstruction predict responses to WITHHELD stimulated-neuron identities, beating strong non-connectomic baselines? |
| EXP-AJILE12 | negative | Does a FROZEN human-ECoG movement-state decoder checkpoint generalize ZERO-SHOT across days? |
| EXP-LEARN01 | negative | Can a persistent per-subject learned-state checkpoint inferred ONLY from task-OFF resting-state activity predict withheld-later behavior? |
| EXP-LEARN02 | negative | Does DANDI 001425 permit a BETTER learning-state target than LEARN01's weak day-success-rate (hard gate before compute)? |
| EXP-BV01 | negative | Does the frozen unified plasticity rule predict the Stahl gamma1->gamma5 gradient zero-shot? |
| EXP-BWSI06B | mixed | What candidate molecular/structural signatures of release probability exist, and could a living->preserved experiment detect one IF it exists? |

### Recent findings
- **Causal digital twins (C. elegans).** OBRI's first causally-tested connectome twin is *falsified*: a connectome-constrained reconstruction does **not** predict responses to unseen neuron stimulations better than a trivial baseline, and adding an expression-predicted extrasynaptic connectome does not help (fitted weight collapses to zero). Honest negatives that point away from "a wiring diagram is enough."
- **Measured synaptic physiology (Allen Synaptic Physiology).** Cell-type/anatomy proxies predict *who connects* (AUC ~= 0.71) far better than *how strongly* (only ~7.5% of connection-strength variance); measured functional physiology carries real information about connection strength beyond those proxies. Consistent with the hypothesis that faithful reconstruction needs **measured functional** properties, not structure alone. (A cortical-slice mechanism result; a measured paired-connection strength is **not** a single-synapse weight.)

Every result is scoped to exactly what it measured; negatives are preserved, not hidden. Full details in `docs/` and `experiments/`.


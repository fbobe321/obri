# OBRI v0.1 — Release Notes

**OBRI v0.1 is a reproducible, agent-native neuroscience research platform.** The platform is the
deliverable. An agent or a person can clone the repo, read one entry-point doc, discover the
tooling, retrieve an evidence-backed claim and trace it to a public source, and reproduce a small
experiment end-to-end — on a laptop, in under a minute.

The reviewed scientific findings shipped here — scoped positives, **preserved negatives**, the
SynPhys short-term-plasticity work, and the reconstruction-gap record — are included as **evidence
that the platform is rigorous**, not as headline discoveries. There is no breakthrough claim in
this release, by design.

> **What OBRI is NOT.** No mind uploading, no consciousness preservation, no biological
> reconstruction of any individual brain, and no claim of any of these. It does not reconstruct
> memories, cognition, or identity.

Start here: [`AGENTS.md`](AGENTS.md) (agent-native entry point) · [`README.md`](README.md) ·
[`docs/SCIENTIFIC_FINDINGS_v0.1.md`](docs/SCIENTIFIC_FINDINGS_v0.1.md) · the demo at
[`experiments/EXP-REPRO-DEMO/`](experiments/EXP-REPRO-DEMO).

---

## 1. What v0.1 is

A single, traceable path — **clone → read one doc → discover → retrieve evidence → reproduce** —
across three areas that together make a research platform an agent can actually use:

1. a simulation/benchmark **Framework**,
2. an evidence/provenance **Knowledge Base (ORKB)**, and
3. a body of independently-reviewed **Scientific Findings**.

## 2. The three areas

### 2.1 Framework
- `projectv/` + `obri/` — experiment harness and append-only run registry (failures are
  first-class records, not discarded).
- `obri_rc/` — the **OBRI Reconstruction Challenge** scorer: every task is scored on **three
  independent levels that are never collapsed into one number** — `E1` output, `E2` functional,
  `E3` mechanistic (mechanistic is `not_evaluable` when ground truth is not independently known,
  never 0 or 1). Spec: [`docs/OBRI_RC_SPEC.md`](docs/OBRI_RC_SPEC.md).
- `benchmark/`, `simulators/`, `models/` — the SNN fidelity/utility benchmark and model zoo.
- Living records: [`docs/SCOREBOARD.md`](docs/SCOREBOARD.md) (every experiment, every evidence
  level, positives *and* nulls) and [`docs/RECON_SCOREBOARD.md`](docs/RECON_SCOREBOARD.md) (the
  R0–R5 reconstruction-capability ladder on real data).

### 2.2 ORKB — the Research Knowledge Base
A provenance graph over OBRI's publications, datasets, claims, experiments, reviews, and
source-refs, with **in-structure evidence discipline**: a claim cannot exist without a source-ref,
and cannot be marked `reviewed` without a review row.
- **Agent-reachable from a bare clone:** the committed machine-readable registries
  [`experiments/data_acquisition/claims_to_register.json`](experiments/data_acquisition/claims_to_register.json)
  and [`experiments/data_acquisition/datasets_to_register.json`](experiments/data_acquisition/datasets_to_register.json).
- **Optional full graph:** ORKB runs as a **user-local PostgreSQL** instance (not bundled; no DB is
  committed). Read-only query layer `orkb/service/tools.py`, capability demo `orkb/demo.py`,
  configured via the `ORKB_DSN` environment variable. See [`orkb/README.md`](orkb/README.md) and
  [`docs/ORKB_SERVICE_TOOLS.md`](docs/ORKB_SERVICE_TOOLS.md). No network endpoint is exposed.

### 2.3 Scientific Findings
Five independently-reviewed, registered claims (three positive, two negative), each scoped and
traceable to a public dataset. Summarized in
[`docs/SCIENTIFIC_FINDINGS_v0.1.md`](docs/SCIENTIFIC_FINDINGS_v0.1.md).

## 3. The R2 individual-specificity result — scoped (and why it is here)

R2 is the clearest illustration of the platform's transparency discipline, which is exactly why it
is included — **as a demonstration of rigor, not as a headline.**

- **CONFIRMED within-dataset.** Head-direction tuning *fingerprints* in anterodorsal-thalamus cells
  (DANDI:001676, chronic 1-photon calcium, CellReg cross-session tracking) are individually specific
  and persist across sessions enough to re-identify tracked cells above a pre-committed,
  PD-matched, HD-shuffle-controlled floor. Established via a fully pre-registered, out-of-sample
  confirmation on a score-blind subject, replicated across **5 subjects within the dataset**, and
  passed a **mandatory independent adversarial review (GO)**.
- **Cross-dataset: tested, and downgraded — shown openly.** The attempt to generalize to a second,
  deliberately different dataset (DANDI:001431, extracellular ephys / mouse V1 / orientation)
  **failed independent review**. Under the decisive rate-matched-distractor control, the
  rate-normalized tuning-**shape** fingerprint **fails the confirmation floor**; cross-day
  identity there is **mainly carried by mean firing rate**, with only a small residual (~1.6–2.0×)
  shape signal. Recorded as **PARTIAL / rate-carried — NOT confirmed general**
  ([`experiments/EXP-LONGITUDINAL-INDIV/R2_CROSSDATASET_INDREVIEW.md`](experiments/EXP-LONGITUDINAL-INDIV/R2_CROSSDATASET_INDREVIEW.md)).
  The original result doc keeps its pre-review verdict text **under a prominent SUPERSEDED banner**
  so the downgrade is visible rather than quietly erased.
- **Scope guardrail.** Tuning-fingerprint identity *persistence* is a **necessary condition** for
  individual reconstruction — **not** reconstruction, **not** identity, **not** consciousness.
  Blanket "general" is **not** supported.

## 4. Preserved negatives (kept prominent on purpose)

- **Individual single-neuron timing is not reconstructable beyond cell type** (reduced-AdEx *and*
  all-active multi-compartment). An apparent own-fit advantage collapses under an operating-point
  (spike-count) matched control: the individual single-neuron signal is **excitability /
  operating-point + cell type**, not individual spike timing. (`CLM-NEURON-RECON-INDIV-NEGATIVE`.)
- **The textbook pyloric connectome does not reconstruct prep/condition-specific collective
  dynamics beyond generic triphasic coupling** — it beats a condition-mean but **fails the
  decisive shuffled-connectome null** (≈47% of wiring shuffles tie or beat the real wiring).
  (`CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE`, conclusive-within-readout.)
- **The frozen unified plasticity rule fails Stahl 2022 zero-shot** (wrong-sign compartment
  gradient) — the headline BV01 negative, independently confirmed, kept prominent in
  [`README.md`](README.md).

These are permanent scientific records. They are often the point.

## 5. Reproducibility

- `experiments/EXP-REPRO-DEMO/run_demo.py` — self-contained, CPU-only, no data/connectome/GPU,
  < 1 minute; demonstrates *output ≠ internal* with an explicit PASS/FAIL verdict and a leakage
  guard. See [`experiments/EXP-REPRO-DEMO/README.md`](experiments/EXP-REPRO-DEMO/README.md).
- Larger synthetic suite (multi-seed, baselines, leakage check): `experiments/EXP-BM01/run_suite.py`.
- Runtime deps are only **numpy + scipy** (pytest for tests); no torch/GPU/network for the core path.
- Experiments are seeded and logged (revision, parameters, metrics); each writes a JSON artifact.

## 6. Known limitations

- **All mechanistic (E3) results are synthetic.** Biological results are held-out *prediction*,
  often **summary-level**, not mechanistic validation. No result here reconstructs a real brain.
- **Biological-plasticity claims are summary-level**: for the four target fly-plasticity papers no
  raw/source data is publicly retrievable; pipelines auto-upgrade to raw fidelity if data is
  provided.
- **R2 generality is unproven** beyond DANDI:001676 (see §3).
- **The OBRI-RC benchmark ships a downloadable local evaluator only** — there is **no hosted, blind
  leaderboard**, and we do not fake one.
- ORKB's full provenance graph requires a **user-local PostgreSQL** you configure yourself; the
  committed JSON registries cover the offline trace path.

## 7. Naming note: `projectv` vs `obri`

The repository's internal development name is **Project V**; the public project name is **OBRI**.
You will see a `projectv/` package and some "Project V" strings in older documents — they refer to
the same project. New work uses the OBRI name.

## 8. What is NOT in this release

- **No raw datasets.** DANDI/Zenodo/Allen data is fetched locally; provenance manifests live in
  `data-manifests/` and `experiments/data_acquisition/datasets_to_register.json`, with download
  instructions in [`docs/LIVING_DATA_INVENTORY.md`](docs/LIVING_DATA_INVENTORY.md). The Shiu
  *Drosophila* reference model (MIT) is pinned by revision, not bundled.
- **No internal operations material** — fleet/cluster/GPU-queue infrastructure, scheduling and
  campaign logs, director decisions/reports, outreach drafts, and third-party terms-of-use
  material are all withheld.
- **No preliminary or unreviewed findings presented as results.** Running experiments carry no
  verdict; only independently-reviewed claims are registered.

---

*License: [Apache-2.0](LICENSE). Cite via [`CITATION.cff`](CITATION.cff). OBRI is independent
research and claims no institutional affiliation. This is a local release candidate; nothing is
published by the existence of this document.*

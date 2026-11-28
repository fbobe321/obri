# AGENTS.md — the agent-native entry point to OBRI

**Read this first.** If you are an AI agent (or a person who thinks like one), this single file
tells you what OBRI is, how to **discover** its tooling, how to **retrieve an evidence-backed
claim and trace it to its source**, and how to **reproduce** a real experiment end-to-end — the
whole `clone → read one doc → discover → retrieve evidence → reproduce` path, with copy-pasteable
commands.

OBRI is designed to be *navigated by an agent*: every scientific claim carries an id, an evidence
level, a scope, a review status, and a provenance chain that lands on a public dataset. Nothing
below asks you to trust a headline — it asks you to follow a trace.

---

## 0. What OBRI is (and is not)

**OBRI (the Open Brain Reconstruction Initiative) is a reproducible, agent-native neuroscience
research platform.** It asks a precise question — *how much of a connectome-constrained neural
circuit is actually recoverable from measurements?* — and it ships the machinery to ask that
question honestly: a simulation/benchmark **framework**, a provenance-graph **knowledge base
(ORKB)**, and a body of **independently-reviewed scientific findings** (scoped positives *and*
preserved negatives).

> **The platform is the deliverable.** The scientific findings are included as **evidence that the
> platform is rigorous** — not as headline discoveries.

**What OBRI is NOT** (it makes no such claim): mind uploading, consciousness preservation, or
biological reconstruction of any individual brain. It does not reconstruct memories, cognition, or
identity. Every claim is evidence-tagged and scoped; negative results are kept visible on purpose.

> **Naming note.** The repository's internal development name is **Project V**; you will see
> `projectv/` as a package directory and occasional "Project V" strings in older docs. The public
> project name is **OBRI**. They refer to the same thing.

---

## 1. Sixty-second repo map (where everything lives)

| You want… | Go to |
|---|---|
| The human-facing overview | [`README.md`](README.md) |
| This release's scope & wording | [`RELEASE_NOTES_v0.1.md`](RELEASE_NOTES_v0.1.md) |
| Reviewed-claims summary | [`docs/SCIENTIFIC_FINDINGS_v0.1.md`](docs/SCIENTIFIC_FINDINGS_v0.1.md) |
| **The claims registry (machine-readable, the trace root)** | [`experiments/data_acquisition/claims_to_register.json`](experiments/data_acquisition/claims_to_register.json) |
| Dataset provenance (ids → public sources) | [`data-manifests/`](data-manifests) and [`experiments/data_acquisition/datasets_to_register.json`](experiments/data_acquisition/datasets_to_register.json) |
| The living experiment scoreboard | [`docs/SCOREBOARD.md`](docs/SCOREBOARD.md) |
| The reconstruction-capability ladder (R0–R5) | [`docs/RECON_SCOREBOARD.md`](docs/RECON_SCOREBOARD.md) |
| The experiment catalog | the [`experiments/`](experiments) tree (one dir per `EXP-*`) |
| The reproducible demo (CPU, < 1 min) | [`experiments/EXP-REPRO-DEMO/`](experiments/EXP-REPRO-DEMO) |
| The benchmark engine (OBRI-RC spec) | [`obri_rc/`](obri_rc) and [`docs/OBRI_RC_SPEC.md`](docs/OBRI_RC_SPEC.md) |
| The evidence/provenance knowledge base | [`orkb/`](orkb) (see [`orkb/README.md`](orkb/README.md)) |

**Clone and orient:**

```bash
git clone <this-repo> obri && cd obri
python -m venv .venv && .venv/bin/pip install -e .[dev]   # numpy, scipy, pytest only
sed -n '1,40p' README.md                                  # the one entry-point doc
```

---

## 2. Discover the tools

OBRI exposes four tool surfaces. You can discover all of them from a bare clone — no network, no
database required for the core path.

### 2.1 The Framework (simulate / reconstruct / benchmark)
- `projectv/`, `obri/` — the experiment harness, simulators, and run registry (every run is an
  append-only JSON record; failures are first-class).
- `obri_rc/` — the **OBRI Reconstruction Challenge** scorer. Every task is scored on **three
  independent levels that are never collapsed into one number**: `E1` output, `E2` functional,
  `E3` mechanistic (mechanistic is reported `not_evaluable` when the ground truth is not
  independently known — never 0 or 1). Spec: [`docs/OBRI_RC_SPEC.md`](docs/OBRI_RC_SPEC.md).
- `benchmark/`, `simulators/`, `models/` — the SNN utility/fidelity benchmark and model zoo.

### 2.2 ORKB — the evidence & provenance knowledge base
ORKB is a provenance graph over OBRI's scientific records (publications, datasets, claims,
experiments, reviews, measurements, source-refs). Its design invariant is **evidence discipline**:
a claim cannot exist without a source-ref, and a claim cannot be marked `reviewed` without a review
row.

- **Agent-reachable without any server (recommended first):** the committed, machine-readable
  registry [`experiments/data_acquisition/claims_to_register.json`](experiments/data_acquisition/claims_to_register.json)
  and the dataset registry [`experiments/data_acquisition/datasets_to_register.json`](experiments/data_acquisition/datasets_to_register.json).
  Query them with `jq` or Python — this is the offline trace root used in §3.
- **Full provenance-graph queries (optional):** ORKB runs as a **user-local PostgreSQL** instance
  (it is *not* bundled — no DB is committed). If you have one configured, the read-only query layer
  is `orkb/service/tools.py` and the capability demo is `orkb/demo.py` (exact-identifier search,
  claim→evidence / claim→experiment navigation, contradiction/superseded discovery). Point it at
  your instance with the `ORKB_DSN` environment variable; see [`orkb/README.md`](orkb/README.md)
  and [`docs/ORKB_SERVICE_TOOLS.md`](docs/ORKB_SERVICE_TOOLS.md). No network endpoint is exposed.

### 2.3 The benchmarks
- Minimal, data-free: [`experiments/EXP-REPRO-DEMO/run_demo.py`](experiments/EXP-REPRO-DEMO/run_demo.py) (§4).
- Full synthetic suite (multi-seed, baselines, leakage guard): `experiments/EXP-BM01/run_suite.py`.
- SNN fidelity/utility benchmark: `benchmark/` (SHD/SSC tasks, B0–B5 mechanism matrix).

### 2.4 The experiment catalog & scoreboards
- Each experiment is a directory under `experiments/EXP-*` containing its design/pre-registration,
  runner, result doc, and (where applicable) an independent review doc.
- [`docs/SCOREBOARD.md`](docs/SCOREBOARD.md) is the living record of every experiment with its
  evidence level and status (positives *and* nulls).
- [`docs/RECON_SCOREBOARD.md`](docs/RECON_SCOREBOARD.md) is the authoritative reconstruction-capability
  ladder (R0–R5) on real biological data, each cell carrying a committed provenance stamp and a
  review verdict.

---

## 3. Retrieve an evidence-backed claim and TRACE it

This is the core agent loop. The **claims registry** is the root; every claim resolves to a result
doc, a dataset id, and a public source. Here is a complete, real worked trace you can run.

### 3.1 List the registered claims

```bash
jq -r '.claims[] | "\(.id)\t[\(.polarity)]\t\(.maturity)\t\(.review_status)"' \
  experiments/data_acquisition/claims_to_register.json
```

You get five reviewed claims, e.g.:

```
CLM-SYNPHYS-RECOVERY-RECON               [positive]           reviewed              independently_reviewed
CLM-NEURON-RECON-INDIV-NEGATIVE          [negative]           reviewed              independently_reviewed
CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE [negative]        reviewed_negative     independently_reviewed_GO_WITH_QUALIFICATION
CLM-NEURON-ALLACTIVE-RECON-CONFIRMED     [positive]           reviewed_confirmed    independently_reviewed_GO_WITH_QUALIFICATION
CLM-INDIV-SPECIFICITY-R2-CONFIRMED       [positive_confirmed] CONFIRMED_within_dataset_multi_subject_replication  …_GO
```

### 3.2 Retrieve one claim with its scope and evidence refs

```bash
jq '.claims[] | select(.id=="CLM-INDIV-SPECIFICITY-R2-CONFIRMED")
      | {id, maturity, polarity, scope_caveats, sources, cross_dataset_result}' \
  experiments/data_acquisition/claims_to_register.json
```

Read `scope_caveats` and `cross_dataset_result` **before** the headline. For R2 the honest reading
is: individual tuning-fingerprint **identity persistence** is **CONFIRMED within one dataset**
(DANDI:001676, 5-subject replication, independently reviewed) — and the attempted **cross-dataset
generalization (DANDI:001431) FAILED independent review and was downgraded to PARTIAL / rate-carried**.
It is a *necessary condition* for individual reconstruction, **not** reconstruction, identity, or
consciousness.

### 3.3 Trace the claim to evidence → dataset → public source

The `sources[]` array gives `path` (a result/review doc shipped in this tree) and `commit_hash`
(the internal freeze/review stamp recorded when that result was frozen). Follow the chain:

```bash
# (a) claim  ->  result + review docs (present in the tree)
sed -n '1,40p'  experiments/EXP-LONGITUDINAL-INDIV/R2_FRESH_RESULT.md   # out-of-sample confirmation
sed -n '1,40p'  experiments/EXP-LONGITUDINAL-INDIV/R2_FRESH_REVIEW.md   # mandatory adversarial review: GO
sed -n '1,20p'  experiments/EXP-LONGITUDINAL-INDIV/R2_CROSSDATASET_INDREVIEW.md  # the downgrade, shown openly

# (b) result  ->  dataset id  ->  public source (DANDI)
jq '.datasets[]? // .[] | select(.id=="DANDI:001676") | {id,name,repo_url,primary_pub_doi,license}' \
  experiments/data_acquisition/datasets_to_register.json
```

That resolves to the public dataset **DANDI:001676** (`https://dandiarchive.org/dandiset/001676`,
CC-BY-4.0, primary pub DOI `10.1101/2024.06.13.598909`). Trace complete:

```
claim id (claims_to_register.json)
  └─> result + review docs (experiments/EXP-LONGITUDINAL-INDIV/*.md)  [+ frozen commit-hash stamp]
        └─> dataset id DANDI:001676 (datasets_to_register.json)
              └─> public source: DANDI Archive 001676 (CC-BY-4.0) + primary publication DOI
```

> **Provenance-hash honesty:** the `commit_hash` values in the registry (e.g. `1f97e24`, `db5210f`)
> are freeze/review stamps from OBRI's **internal development history**; the result docs they tag
> are what is shipped here, and this public repository carries a **squashed** history, so those
> hashes are provenance *identifiers* (cross-referenced inside the result docs), not checkouts you
> can `git show` in this clone. Trace by **path**, verify the frozen content in the doc.

The same recipe works for every claim — e.g. `CLM-SYNPHYS-RECOVERY-RECON` →
`experiments/EXP-CIRCUIT-RECON/BENCHMARK_RESULT.md` → Allen **SynPhys** (`data-manifests/allen_synphys.yaml`);
`CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE` (a **preserved negative**) →
`experiments/EXP-CIRCUIT-RECON-MULTI/BENCHMARK_RESULT.md` → crab STG pyloric CPG (Zenodo).

---

## 4. Reproduce a small experiment (end-to-end, < 1 minute, CPU-only)

`EXP-REPRO-DEMO` is a fully self-contained, data-free reproduction of OBRI's central methodological
finding: **output/functional equivalence does not imply internal equivalence** — a reconstruction
can reproduce almost every achievable measurement while recovering the hidden mechanism only weakly.

```bash
# from the repo root, with the venv from §1 active
.venv/bin/python experiments/EXP-REPRO-DEMO/run_demo.py          # fast, ~30–60 s
# optional heavier fit:
.venv/bin/python experiments/EXP-REPRO-DEMO/run_demo.py --full   # ~3–4 min
# regression tests:
.venv/bin/python -m pytest experiments/EXP-REPRO-DEMO/test_repro_demo.py -q
```

**Expected (seed 0, fast config):** held-out **output** `E1 ≈ 0.95` (null 0.00) but internal
`W_corr ≈ 0.60` — the `output − internal ≈ 0.34` gap is the finding. The script prints a three-level
scorecard (never collapsed into one number) and a **PASS/FAIL** verdict against explicit thresholds,
exiting non-zero on FAIL. Small numeric drift across BLAS/platforms is expected; the *dissociation*
is the robust, falsifiable claim. Full description, expected output, and honest limitations:
[`experiments/EXP-REPRO-DEMO/README.md`](experiments/EXP-REPRO-DEMO/README.md).

Evidence level: **`synthetic_validation`** — the reference is a known-truth synthetic generator, not
a recording of any brain. This demonstrates a reconstruction-methodology hazard, **not** a
reconstruction of biology.

---

## 5. Honesty rules you must respect when working here

1. **Never collapse the three equivalence levels into one score.** Output ≠ functional ≠ mechanistic.
2. **Never report mechanistic (E3) as 0 or 1 when the ground truth is not independently known** —
   use `not_evaluable`.
3. **Keep the evidence tag on every claim** (`reproduced reference`, `synthetic_validation`,
   `held-out biological prediction`, `exploratory/diagnostic`, `not_evaluable`).
4. **Negatives are permanent.** Do not delete, soften, or hide a preserved negative. Two of the five
   registered claims are negatives on purpose.
5. **Do not promote a claim past its review status**, and **do not edit a frozen pre-registration or
   a frozen result/review artifact** — freeze-before-score ancestry is what makes the reviews
   trustworthy. The R2 cross-dataset result keeps its original "CONFIRMED-GENERAL (pre-review)" text
   *under a prominent SUPERSEDED banner* precisely so the downgrade is visible; that is honesty, not
   an error to "fix."
6. **No reconstruction / identity / consciousness claims.** Not now, not implied.

---

## 6. Honest scope — what this release is and is not

- **Is:** a reproducible platform + ORKB + reviewed findings, all traceable and re-runnable.
- **Is not a brain reconstruction.** All mechanistic (E3) results are synthetic; biological results
  are held-out *prediction* (often summary-level), not mechanistic validation.
- **Not included:** raw datasets (fetched locally; see `data-manifests/`), internal
  fleet/ops/outreach material, and preliminary/unreviewed work. See
  [`RELEASE_NOTES_v0.1.md`](RELEASE_NOTES_v0.1.md) for the full inclusion/exclusion list.

Start the human path at [`README.md`](README.md); start the scientific path at
[`docs/SCIENTIFIC_FINDINGS_v0.1.md`](docs/SCIENTIFIC_FINDINGS_v0.1.md).

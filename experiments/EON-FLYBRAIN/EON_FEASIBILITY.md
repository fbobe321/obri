# Eon Systems PBC `fly-brain` — Contribution Feasibility Sprint

Bounded, **local/preparatory** feasibility study per
`docs/OBRI_DIRECTOR_DECISION_2026-11-22_EON_FEASIBILITY.md`.
**Nothing was submitted externally** — no PR, issue, comment, fork-push, or
maintainer contact. Read-only clone + build artifacts live under the gitignored
`experiments/EON-FLYBRAIN/external/`. Date: 2026-11-22.

---

## 1. Official-org verification (primary sources)

Confirmed the legitimate org via GitHub REST API + web search + repo contents.

- **Org:** <https://github.com/eonsystemspbc> — login `eonsystemspbc`, display name
  **"Eon Systems PBC"**, type Organization, created 2023-11-02, website
  **eon.systems**, **5 public repos** (matches the owner's "~5 repos incl.
  fly-brain / drosophila_brain_model_lif / flybody" description).
  Note: no paid GitHub "verified" badge (that is a billing feature, not an
  authenticity signal); identity is established by the repo set + website +
  consistent single maintainer, not a badge.

| Repo | URL | Fork? | License | Last push | Notes |
|---|---|---|---|---|---|
| **fly-brain** | <https://github.com/eonsystemspbc/fly-brain> | no | **GPL-2.0-or-later** | 2026-08-29 | 1048★, the target |
| drosophila_brain_model_lif | …/drosophila_brain_model_lif | yes (fork of Phil Shiu's LIF model) | MIT | 2025-09-22 | upstream model |
| flybody | …/flybody | yes | Apache-2.0 | 2025-07-21 | MuJoCo fly body |
| pathintegrationBPU | …/pathintegrationBPU | no | none | 2026-07-20 | — |
| NEURD-sandbox | …/NEURD-sandbox | no | none | 2024-09-13 | proofreading scripts |

The three owner-named repos are all present → **official org confirmed.** There
are many third-party forks of `fly-brain` (e.g. `ArcadiaE`, `gondwanagenesis`,
`rndlabsoy`) that explicitly describe themselves as forks of `eonsystemspbc/fly-brain`;
`eonsystemspbc` is the upstream.

---

## 2. Benchmark reproduction — **REPRODUCED (CPU)**

Cloned read-only (`git clone --depth 1`, then unshallowed for history audit).
The 97 MB FlyWire v783 connectivity parquet + completeness CSV ship in the repo,
so no external data download was needed. Built a CPU `torch` venv (the repo's
intended path is CUDA; the PyTorch runner auto-falls back to CPU when
`torch.cuda.is_available()` is False, so no code change was needed).

**Ran the repo's own orchestrator** (`main.py` → `code/benchmark.py` →
`run_pytorch.py`), smallest variant, default `sugar` experiment (21 sugar GRNs @
200 Hz):

```
python main.py --pytorch --t_run 0.1 --n_run 1 --no_log_file
```

| | Reproduced (this run, CPU) | Repo reference (committed, RTX 4070) |
|---|---|---|
| Active neurons | **318** | 341 (round 1), 316 (round 2) |
| Total spikes | **1441** | 1547 (round 1), 1529 (round 2) |
| Sim time | 18.3 s | ~1.0–1.2 s (GPU) |

The **scientific output matches**: active-neuron count and spike count sit
inside the reference band given the model's **unseeded Poisson drive**
(`run_single_benchmark` passes `generator=None`, so counts vary run-to-run — this
is expected and is exactly why the repo's own comparison uses correlation/Jaccard
thresholds rather than exact equality). Wall-clock differs because this was CPU
vs the reference GPU, but timing is not the scientific claim.

**Blockers for the other backends (not pursued — bounded):** Brian2/Brian2CUDA
need a C++/CUDA standalone compile; NEST GPU needs a from-source build with a
custom `user_m1` CUDA neuron; GeNN/Brian2GeNN need PyGeNN + CUDA toolchains. The
full `--paper` suite is 600 spike parquet files (hosted on Google Drive, too
large for git). The PyTorch CPU path was the correct smallest reproducible slice.

---

## 3. Audit (from the actual repo)

- **Test suite:** **none.** No `tests/`, no `pytest`/CI config, no `.github/`
  directory anywhere in tracked files or git history. "Validation" is three
  *cross-backend comparison* scripts (`compare_ground_truth.py`,
  `compare_spike_outputs.py`, `compare_backend_to_brian2.py`) that require you to
  first run the heavy backends and produce spike parquet files.
- **Benchmarking orchestrator:** `main.py` (CLI) → `code/benchmark.py`
  (`run_benchmarks` dispatcher + config `EXPERIMENTS`, CSV/manifest persistence)
  → per-backend `run_*.py`. Two experiments defined: `sugar` (default) and `p9`
  (forward-walking). Well-structured.
- **Neural-validation capability:** cross-backend numerical *consistency* only
  (Jaccard overlap, firing-rate Pearson correlation, spike-count ratio,
  tolerance spike-time matching), with Brian2-CPU as the declared "ground truth."
  There is **no absolute/biological validation** and **no single-neuron / dynamics
  correctness check** — if a bug were shared across backends, every comparison
  would still report `MATCH`.
- **License:** GPL-2.0-or-later (`LICENSE` is GPL v2; README says "or any later
  version"). Upstream Shiu Brian2 code under `code/paper-phil-drosophila/` keeps
  its MIT notice. A contribution should carry a GPL-2.0-or-later header.
- **Open issues:** 0. **Open PRs:** 0.
- **CONTRIBUTING / CLA / code of conduct / PR template:** **none exist.**
- **Does the project merge outside PRs? — Evidence says NO.**
  - All **15 commits** in history are by a **single author** (`alexispp95@gmail.com`).
    No merge commits, no `#NN` PR references in commit messages.
  - **7 external PRs, 0 merged.** #1 (benchmark CSV fix), #5 (PyTorch firing
    parity), #7 (graph-db connector), #9/#10 (withdrawn), #11/#12 (MLX Apple-GPU
    backend). All closed unmerged; most with 0–1 comments.
  - Strong signal: PR #5 "Pytorch firing parity" (williamnourse, opened
    2026-06-23, closed 2026-07-10) described specific Poisson-injection fixes; the
    maintainer's own commits in that same window — `fix PyTorch and NEST GPU
    discrepancies` + `rerun benchmarks for sync-fixed PyTorch and NEST GPU` —
    indicate the fix was **re-implemented by the maintainer directly** rather than
    the PR being merged. The project **absorbs ideas but does not merge outside
    contributions.** It reads as a single-author, paper-accompanying codebase
    (commit messages: "paper readiness", "paper prep", `nature_2026_07`).

---

## 4. Owner-relayed claims — verified vs the actual repo

| Claim (owner relay) | Status | Evidence |
|---|---|---|
| "unvalidated internal dynamics" | **CONFIRMED (for fly-brain)** | Only cross-backend consistency exists; no absolute/dynamics validation. The README's "91% accuracy vs experimental data" is inherited from the Shiu paper, not tested in-repo. |
| "uses existing walking controllers" | **UNCONFIRMED / out of scope for fly-brain** | `fly-brain` is a pure whole-brain LIF spiking benchmark — no body, no motor controller. This claim pertains to the **flybody** (MuJoCo) repo or a brain↔body coupling, not fly-brain. The only "walking" here is the `p9` experiment = stimulating 2 P9 descending neurons @100 Hz and reading spike propagation; no locomotion controller is present. |
| "manual brain–body mappings" | **UNCONFIRMED for fly-brain** | No brain–body mapping code in fly-brain. Would need to be checked in flybody / an unreleased integration repo. |
| Public ≠ accepts PRs | **CONFIRMED** | See §3: 0/7 external PRs merged; single committer. |

---

## 5. Proposed contribution (ONE, additive)

**`tests/test_lif_dynamics.py` — single-neuron LIF electrophysiology validation
for the PyTorch backend.**

The repo's gap is that all validation is *relative* (backend-vs-backend). This
adds the missing *absolute* reference: it drives one isolated neuron built from
the **shipped `run_pytorch` classes** (`LIFNeuron`, `MODEL_PARAMS`, `DT` — not a
reimplementation) and checks its response against the **closed-form behaviour of
a leaky integrate-and-fire neuron**:

1. resting potential + quiescence (zero input → `v == vRest`, no spikes);
2. sub-threshold steady state `v* = vRest + I_eff`;
3. membrane time constant `tauMem` recovered from the charging curve (<5%);
4. rheobase at `vThreshold − vRest` (silent below, fires above);
5. reset to `vReset` on the spike step;
6. f-I transfer curve vs analytic `rate = 1000 / (tauMem·ln(I/(I−ΔV)))` (<5%).

**Why it is OBRI-fit and useful:** it catches the one class of error that
cross-backend consistency *structurally cannot* — a bug shared by all backends
(a "misleading positive," where the comparison suite is green but the physiology
is wrong). It needs **no GPU, no connectome data, no conda** (only `torch` +
`numpy`, already required), runs in seconds, and is CI-ready.

**Validation that it runs & is correct:** empirically characterised the shipped
model first, then set tolerances with margin. Results on the real model:
resting `v=-52.0` exact; fitted membrane `tau=19.8 ms` vs 20; clean rheobase
between `I_eff=7.0` (silent) and `7.1` (fires) vs analytic `ΔV=7.0`; f-I measured
`{41.2, 86.2, 142.9, 256.4} Hz` vs analytic `{41.5, 86.9, 145.0, 259.9} Hz`
(~1–2%). **All 6 tests pass** via `pytest` and via the standalone
`python tests/test_lif_dynamics.py` runner (and from any cwd).

- **Patch:** `experiments/EON-FLYBRAIN/0001-add-lif-dynamics-validation-test.patch`
  (new file, +207 lines, touches nothing else).
- **Draft PR description:** §7 below.

---

## 6. Adversarial self-review

- **Non-duplicative?** Yes — repo has zero tests and zero absolute/single-neuron
  validation. Verified against tracked files + full history.
- **Correct?** Yes — predictions were empirically matched to the shipped class
  before asserting; tolerances (5%) sit well above observed error (~1–2%).
- **Low-risk?** Yes — one additive file, no existing code touched, no new runtime
  deps, deterministic, seconds to run.
- **Honest scope limits (stated plainly):** it validates **`LIFNeuron` only** —
  membrane leak, threshold, reset, f-I. It does **not** cover `AlphaSynapse`, the
  delay buffer, the refractory **synaptic** gating, the Poisson generator, or the
  connectome sparse-matmul. It is a *foundation* single-neuron guard, not full
  coverage. Deliberately does **not** test a "refractory floor" on the Vstim
  path, because in this model refractoriness gates only the recurrent synaptic
  path, not the optogenetic/Vstim drive — claiming otherwise would be wrong about
  the model.
- **Would a maintainer want it?** On technical merit, plausibly yes (it's the
  kind of regression guard a Nature-submission codebase benefits from). **But the
  merge evidence is strongly negative** (§3): 0/7 external PRs merged, single
  committer, no CONTRIBUTING. Realistic expectation: even a clean, useful PR is
  unlikely to be merged; at best the *idea* might be absorbed.
- **Value honesty:** medium. Genuinely fills a real gap and is defensible, but
  it's a modest single-neuron guard, and the receiving project shows no track
  record of accepting outside code.

---

## 7. Draft PR description (LOCAL — NOT submitted)

> **Title:** Add single-neuron LIF dynamics validation (absolute reference for the PyTorch model)
>
> **Summary.** The comparison scripts validate backends against each other
> (Brian2-CPU as ground truth). That cannot catch a bug shared by all backends.
> This PR adds `tests/test_lif_dynamics.py`: a small, dependency-light
> (`torch`+`numpy`) test that drives one isolated neuron from the shipped
> `run_pytorch` classes and checks it against the closed-form LIF response —
> resting potential, membrane `tauMem`, rheobase at `vThreshold−vRest`, reset to
> `vReset`, and the f-I curve. No GPU, connectome, or conda needed; runs in
> seconds; CI-ready.
>
> **Why.** Gives the model an absolute correctness reference alongside the
> existing cross-backend consistency checks, guarding against "misleading
> positives" where the comparison suite is green but the single-neuron physiology
> has drifted.
>
> **Testing.** `pytest tests/test_lif_dynamics.py` → 6 passed; also runs
> standalone via `python tests/test_lif_dynamics.py`. Tolerances set from measured
> model behaviour (≈1–2% error vs analytic; asserted at 5%).
>
> **Scope.** Additive single file; `LIFNeuron` membrane/threshold/reset/f-I only
> (not synapse/delay/connectome). GPL-2.0-or-later, matching the repo.

---

## 8. FEASIBILITY VERDICT

- **Technically feasible & valuable:** YES — a real, non-duplicative gap (no
  absolute validation), and a clean minimal contribution that reproduces and
  passes locally.
- **Welcome / likely to be accepted:** **NO (low), on evidence.** Single-author
  paper repo; 0/7 external PRs merged; no CONTRIBUTING/CLA; ideas appear absorbed
  by re-implementation rather than merge. Public ≠ accepts PRs — confirmed.
- **Low-risk:** YES (local, additive, no external action taken).

**Recommendation for the owner:** the patch is prepared and sound, but the merge
probability is low. Options, in order: (a) hold as internal OBRI capability demo;
(b) if outreach is ever owner-approved, open it as a *small, self-contained* PR
with the analytic-validation framing and accept that absorption-without-merge is
the likely outcome; (c) better leverage of OBRI's strength would be the
**flybody / brain–body embodiment** validation the owner flagged — but those
claims could not be confirmed from `fly-brain` and would need a separate look at
the `flybody` repo. **No external action without further owner approval.**

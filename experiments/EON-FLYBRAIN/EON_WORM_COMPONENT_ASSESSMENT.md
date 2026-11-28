# Eon `fly-brain` ⟵ Digital-Worm Component Transfer Assessment

> **⛔ DO-NOT-SEND — OWNER-APPROVAL-GATED.** Local/preparatory ONLY. No PR, no
> issue, no comment, no push, no fork-push, no maintainer contact, no email, no
> outreach of any kind was performed or is authorized by this document. The
> external Eon clone under `experiments/EON-FLYBRAIN/external/` is gitignored and
> was used **read-only**. Findings are **preliminary**; Eon has **no track record
> of merging outside contributions** (0/7 external PRs merged — see
> `EON_FEASIBILITY.md`). Nothing here changes that posture.

Track E (Eon collaboration readiness). Date: 2026-11-23. Working dir
`.`. Scope: do any **reusable validation components** built in the
EXP-WORM campaign **materially improve** Eon's public `fly-brain` repo — and if
so, prepare the single best one as a **private draft**. Builds on the prior
`EON_FEASIBILITY.md` (org verified, benchmark reproduced CPU, repo has
cross-backend *consistency* tests but no *absolute* validation; the prior draft
`tests/test_lif_dynamics.py` was HELD as an internal demo).

---

## 1. The two code bases, as verified from source

**EXP-WORM reusable components (committed, read from source):**

| Component | File | What it is |
|---|---|---|
| Leakage-safe held-out neural-response scoring + SBI/ABC **parameter-identifiability** | `experiments/EXP-WORM/gpu/worm_infer.py` | GPU-batched ABC-SMC posterior over 6 edge-class params; `leakage_guard()` proves the TRAIN objective is **bit-identical** when every held-as-stim measured row is corrupted; `summarize_posterior()` grades each param CONSTRAINED/PARTIAL/DEGENERATE by posterior-vs-prior std ratio + pairwise-correlation trade-off map; paired bootstrap Δ vs a `stimulus_only` baseline with CI-excludes-0. |
| Batched graded sim + **equivalence self-check** | `gpu/worm_batch_sim.py` | device-agnostic batched 302-neuron sim; "batched == serial to ~1e-6" path-equivalence. |
| **Closed-loop closure** validator | `closedloop/run_closed_loop.py` | env → sensory → connectome NS → NMJ → body physics → proprioception → env; deterministic/seeded/checkpointable; validates that the loop *closes*, explicitly NOT that behaviour is biological. |
| Activity-gated kinematics score | `gpu/worm_crawl_fit.py` | behavioural fidelity metric. |

**Eon `fly-brain`, as verified from the actual clone** (`code/run_pytorch.py`,
`code/benchmark.py`, `code/compare_*.py`, full tree + git history):

- A **disembodied whole-brain LIF spiking benchmark**. FlyWire v783 connectome →
  fixed sparse weight matrix; `MODEL_PARAMS` are **fixed constants** from the Shiu
  paper (`tauMem=20`, `vThreshold=-45`, `vRest=-52`, …). **No parameter inference,
  no fitting, no posterior anywhere in the repo.**
- Input is **unseeded Poisson** on the PyTorch path: `PoissonSpikeGenerator.forward`
  *accepts* a `generator=`, and `TorchModel.forward` threads it through, but
  `run_single_benchmark` calls the model **without** one (`run_pytorch.py` line
  423) → run-to-run variation by design.
- **Validation = cross-backend numerical consistency only** (`compare_*.py`):
  active-neuron Jaccard, shared-rate Pearson, spike-count ratio, optional
  tolerance spike-time matching, with **Brian2-CPU (another simulator) declared as
  "ground truth"** (`REFERENCE_BACKEND = 'brian2cpp'`). **No biological
  response data ships in the repo**; the README's "91% vs experiment" is inherited
  from the Shiu paper, not tested in-repo.
- **No body / muscles / sensorimotor loop** (that lives in the separate `flybody`
  repo). No `tests/` upstream (the only test present, `tests/test_lif_dynamics.py`,
  is *our own* prior HELD draft sitting inside the gitignored clone — not Eon's).

---

## 2. Component → gap mapping (each gap verified from Eon's code)

The honest structural fact: **fly ≠ worm, and more decisively, the EXP-WORM
components each presuppose a repo ingredient that `fly-brain` does not contain.**

| Worm component | Precondition it needs | Present in `fly-brain`? | Transfers? |
|---|---|---|---|
| **Leakage-safe held-out neural-response benchmark** (`leakage_guard`, held/train split, paired Δ vs baseline) | (a) **biological** ground-truth responses to hold out; (b) a **fit** that could leak test info into training | (a) **No** — only a simulator ("Brian2-CPU") is used as truth; zero biological response data in-repo. (b) **No** — nothing is fit. | **NO.** The leakage guard protects a fitting pipeline against train/test contamination. With no biology to hold out and no fit to contaminate, there is nothing for it to guard. |
| **Parameter-identifiability / degeneracy diagnostic** (`summarize_posterior`: std-ratio verdicts, trade-off correlations) | **free parameters** inferred from data → a **posterior ensemble** to diagnose | **No** — params are fixed Shiu constants; there is no posterior. | **NO.** Structurally inapplicable: no degrees of freedom to call CONSTRAINED vs DEGENERATE. |
| **Closed-loop / closure validator** (`run_closed_loop.py`) | a **sensorimotor loop**: body, muscles, proprioceptive bridge | **No** — `fly-brain` is brain-only; embodiment is the separate `flybody` repo. | **NO** (for this repo). Possibly relevant to `flybody`, which is out of scope here and already flagged in `EON_FEASIBILITY.md §8` as a separate look. |
| **Absolute single-neuron validation discipline** ("a running sim ≠ reconstruction"; catch a bug **shared across all backends** that consistency checks are structurally blind to) | a single-neuron closed-form reference | n/a — this is the **one real `fly-brain` gap** | **PATTERN only** — and it is **already covered** by the prior `tests/test_lif_dynamics.py` draft (`EON_FEASIBILITY.md §5`). The worm campaign *reinforces the motivation* but yields **no new code** here. |
| Batched==serial equivalence self-check (`worm_batch_sim.py`) | two code paths that must agree | partial analog: PyTorch vs Brian2 — but that is exactly what `compare_*.py` already does | **NO new transfer** — the repo already has cross-path comparison; the missing piece is an *absolute* anchor, covered above. |

---

## 3. The one honest near-miss (documented, NOT drafted)

While auditing I found a **real, code-confirmed reproducibility gap** that the
worm discipline (deterministic, seeded, checkpointable sims) throws into relief:

- `run_brian2_genn.py` / `run_genn.py` seed their RNG (`BRIAN2GENN_SEED`,
  `GENN_SEED`), but the **PyTorch backend is never seeded** — `run_single_benchmark`
  never passes the `generator=` that the model already plumbs through. So the
  PyTorch path cannot produce a bit-reproducible run for regression testing, an
  **asymmetry** across backends.

A small "seeded PyTorch run → bit-identical spikes; different seed → different but
statistically-consistent" regression test would be genuinely additive and
low-risk. **But I am deliberately NOT preparing it as a draft, and I am NOT
claiming it as a worm-component transfer**, because:

1. It is **generic software-reproducibility hygiene**, not a reuse of any EXP-WORM
   validation component. Labelling it a "worm→fly transfer" would inflate the
   connection — exactly the kind of overclaim the campaign's discipline forbids.
2. The mandate is specifically about **reusable validation components built in the
   worm campaign**. On that question the answer is clean and negative (§2).
3. The category it would occupy — an *absolute*/non-relative check the consistency
   suite can't provide — is **already filled** by the prior LIF-dynamics draft.

It is recorded here only so the owner has it; it is a candidate for a *separate*
decision, on its own (non-worm) merits, not part of this assessment's verdict.

---

## 4. Verdict

**Does any worm validation component materially improve `fly-brain`? — NO.**
"Nothing clean transfers" is the rigorous, code-backed answer:

- The three distinctive worm capabilities (**leakage-safe held-out biological
  benchmark**, **parameter-identifiability/degeneracy diagnostic**, **closed-loop
  closure validator**) each require a repo ingredient `fly-brain` structurally
  lacks — biological held-out data, free/inferred parameters, and a body,
  respectively. Verified from the actual source, not assumed.
- The only `fly-brain` gap the worm *pattern* (absolute single-neuron validation)
  maps onto is **already covered** by the previously-prepared, HELD
  `tests/test_lif_dynamics.py`. The worm campaign adds conceptual reinforcement
  for that draft's rationale — but **no new draftable component**.

**Draft prepared this round? — NONE.** Manufacturing a contribution to have one
would violate the fidelity-vs-engineering discipline the campaign exists to
enforce. No new patch is committed.

**Owner decision — HOLD (status quo).**
- Keep the worm components as an **internal OBRI capability demo**; their value to
  Eon is *conceptual* (they validate the "consistency ≠ correctness" thesis behind
  the existing LIF draft), not a transferable module.
- The prior `tests/test_lif_dynamics.py` remains the single prepared, still-HELD
  `fly-brain` contribution; this assessment does not change its hold status, and
  the merge-probability evidence remains strongly negative (0/7 external PRs
  merged, single-author paper repo, no CONTRIBUTING/CLA).
- If the owner ever wants an *additional* low-risk `fly-brain` item, the
  **seeded-PyTorch reproducibility test** (§3) is the honest candidate — but it is
  generic hygiene, not a worm transfer, and should be decided on its own merits.
- The higher-leverage worm-adjacent target remains **`flybody` embodiment**
  (where closed-loop/closure discipline *could* apply), already flagged for a
  separate look in `EON_FEASIBILITY.md §8`. Not pursued here.

**No external action without explicit, separate owner approval.**

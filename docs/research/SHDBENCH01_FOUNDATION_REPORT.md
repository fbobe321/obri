# SHDBENCH01 — Biological SNN Performance & Utility Benchmark: Phase A Foundation Report

**Experiment:** EXP-SHDBENCH01 (Phase A only)
**Date:** 2026-11-20
**Scope:** ENGINEERING-UTILITY benchmark foundation. **No biological-fidelity claim is made here**; biological fidelity is a separate scorecard. *In-silico ≠ biological.*
**Status of Phase B/C (the B1–B5 biological-mechanism campaign):** **NOT executed** — gated on owner review of this report.

> This report fulfills PRD §16 (Benchmark Foundation Report). It covers: SHD verification; the selected baseline architecture; baseline reproduction results (numbers + seeds + CI vs. cited literature); the proposed B1–B5 integration (+ reuse map + transfer caveat); the continual-learning protocol; metrics & splits; the hardware-measurement approach; estimated resource requirements for the full campaign; scientific risks & confounders; and a **GO / MODIFY / NO-GO** decision.

> **Adversarial review: STANDS-WITH-MODIFICATIONS (no BLOCKERs).** Reproduced bit-exact (recurrent seed-0 TEST = 0.60866, 16-digit match); no test-set leakage; clean data hygiene; no unlabeled energy or biology overclaim. **Three MAJORs found and FIXED in this revision:** (1) across-seed CIs used a normal z=1.96 instead of the Student-t correct for n=3 — the "CI-separated" claim was an artifact; proper t-CIs OVERLAP, and the valid separation argument is **nonparametric** (all 3 recurrent seeds exceed all 3 feedforward seeds). (2) the mechanism seam was wired only to the input projection; the **recurrent** presynaptic spikes bypassed it — now fixed (`mechanism_rec`), with a test proving the recurrent seam is live and B0 is still a bit-exact no-op. (3) the binarized binning discards ~22% of spikes (≈25% of active bins hold >1 spike) — now disclosed as a shortfall contributor and folded into the MODIFY scope. Campaign call unchanged: **MODIFY → GO** (reviewer concurs).

---

## 0. Deliverable layout & justification

Layout chosen: a `benchmark/` Python package (not an `experiments/EXP-SHDBENCH01/` single-file script).

**Justification (PRD §2 "minimize maintenance burden"):** this benchmark is intrinsically multi-module (loader, model, training loop, metrics, a *modular mechanism interface*, a manifest, a CLI runner) and is meant to be *reused and extended* by the gated B1–B5 campaign. A package gives one import path (`from benchmark import ...`), clean seams for the mechanism interface, and testable units — strictly lower maintenance than a monolithic experiment script. The single-file `experiments/EXP-*` convention fits one-shot analyses (e.g. EXP-SYNSNN01); it would force the mechanism campaign to fork/duplicate code, which is exactly what the interface is designed to avoid. The per-experiment result JSONs still live in `benchmark/` (`result_shdbench01_baseline.json`), preserving the repo's "committed metrics, never data" convention.

```
benchmark/
  __init__.py
  shd_data.py          # acquire+verify, deterministic binning, cache, splits, manifest
  snn_model.py         # pure-torch surrogate-gradient LIF (recurrent B0 + feedforward control)
  mechanisms.py        # modular biological-mechanism interface (B0 impl; B1–B5 design specs)
  metrics.py           # accuracy+CI; CL-metric + hardware-accounting definitions
  train.py             # bounded BPTT: early stop, wall-clock cap, checkpoint/resume
  run_baseline.py      # CLI: multi-seed B0 + feedforward control, final TEST eval
  shdbench_manifest.json          # data provenance (urls/md5/sizes/counts) — COMMITTED
  result_shdbench01_baseline.json # baseline metrics — COMMITTED (no data)
tests/test_shdbench01.py          # unit tests (all pass)
docs/research/SHDBENCH01_FOUNDATION_REPORT.md   # this report
```

Data lives only under `.research_data/shd/` (gitignored); **nothing data-like is committed** (verified by test + `git ls-files .research_data/` is empty).

---

## 1. SHD acquisition & verification

Downloaded train+test + `md5sums.txt` from `https://zenkelab.org/datasets/shd/` (the `/shd/` path; the bare `/datasets/shd_train.h5.gz` path 301-redirects here). Gunzipped and loaded with `h5py`.

**Integrity (MD5 verified against `md5sums.txt`):**

| file | md5 | status | .gz bytes | .h5 bytes |
|---|---|---|---|---|
| `shd_train.h5.gz` | `d47c9825dee33347913e8ce0f2be08b0` | ✅ verified | 130,839,480 | 268,826,085 |
| `shd_test.h5.gz` | `3062a80ec0c5719404d5b02e166543b1` | ✅ verified | 38,137,408 | 78,719,235 |

**HDF5 layout confirmed:** group `spikes` with ragged `times` (float seconds) and `units` (int channel) object arrays, one entry per sample; `labels` uint16 ∈ {0..19}.

**Dataset summary (from the real HDF5):**

| | train | test |
|---|---|---|
| n samples | 8156 | 2264 |
| n classes | 20 (digits 0–9, English + German) | 20 |
| n input channels | 700 (unit index 0–699) | 700 |
| label balance | 393–421 per class (near-uniform) | 102–123 per class |
| mean spikes / sample | 7846 | ~10k |
| mean duration | 0.716 s | ~0.7 s |
| p99 / max duration | 1.093 s / 1.369 s | — |

A **stratified 90/10 validation split** is carved from TRAIN (fixed `seed=0`, per-class). The official **TEST set is touched only for final reported numbers**, never for tuning or early-stopping.

**License / provenance:** SHD is CC BY 4.0, Cramer, Stöckel, Baumbach, Billaudelle, Schmitt, Schemmel, Zenke (2020), *"The Heidelberg Spiking Data Sets"*, IEEE TNNLS, 10.1109/TNNLS.2020.3044364. Full provenance (URLs, md5, sizes, counts) in `benchmark/shdbench_manifest.json`.

---

## 2. Selected baseline architecture

**Preprocessing:** bin spikes into **T = 100 time steps of 10 ms** over a 1.0 s window, keeping all **700 input channels**; binarized presence per (bin, channel). Dense `(batch, T, 700)` tensors; binned arrays cached (uint8) under `.research_data/shd/cache/` (gitignored) for fast reruns. (p99 duration is 1.093 s, so a small tail beyond 1.0 s is clipped into the last bin — documented tradeoff; negligible mass, 0.022% of spikes.)

> **Binarization info-loss (disclosed, adversarial-review MAJOR 3).** With `binarize=True`, a (bin, channel) cell holding >1 spike is collapsed to presence=1. Measured on 1500 train samples: **~25% of active cells hold >1 spike, and ~22% of all spikes are discarded** by this collapse. This is a real (not negligible) information loss and a **plausible contributor to the TEST shortfall below** — it is NOT captured by the "augmentation + speaker gap" diagnosis alone. The loader already supports `binarize=False` (spike counts; `test_bin_counts_mode_saturates_nonbinary`); the MODIFY sub-step should A/B count-vs-binary binning. Kept binarized for Phase A only for cache compactness (uint8 presence), not for a principled reason.

**Model B0 (canonical recurrent SHD baseline):** one **recurrent LIF** hidden layer (128 units) with a leaky (non-spiking) readout; logits = max-over-time of the readout potential; cross-entropy loss. Pure torch, **fast-sigmoid (SuperSpike) surrogate gradient** (Zenke & Ganguli 2018; Neftci et al. 2019), trained by BPTT with Adam. No `snntorch`/`tonic` — self-contained (PRD §2). LIF: τ_mem = 20 ms, τ_syn = 10 ms, soft reset, threshold 1.0; fan-in-scaled init gains (in 1.0, readout 1.0, recurrent 0.5) tuned so the network fires at a healthy ~0.07 rate rather than saturating.

**Feedforward control:** identical budget, **no recurrent weights** (the literature reports both FF and recurrent; the FF→recurrent gap is the key sanity check).

**Bounds (guardrails):** ≤ 60 epochs, early stopping on the validation split (patience 8), ≤ 40 min wall-clock per run; model+optimizer+RNG+history checkpointed to `.research_data/shd/ckpt/` (gitignored, not the dataset) so a killed run resumes. ≥ 3 seeds for the headline accuracy with an across-seed CI.

---

## 3. Baseline reproduction results

### 3.1 Documented literature baseline (verified against the primary source)

Verified via web search of the primary source (Cramer et al. 2020/2022, IEEE TNNLS 10.1109/TNNLS.2020.3044364) and Zenke & Vogels 2021:

| configuration | reported SHD **test** accuracy | source |
|---|---|---|
| Feedforward SNN (single hidden layer) | **48.1 ± 1.6 %** | Cramer et al. (primary) |
| Recurrent SNN (RSNN) | **71.4 ± 1.9 %** | Cramer et al. (primary) |
| Recurrent SNN + data augmentation / input noise | **83.2 ± 1.3 %** | Cramer et al. (primary) |
| Recurrent SNN, tuned surrogate scale / regularization | higher still (≈83–94 %, setup-dependent) | Zenke & Vogels 2021, *Neural Computation* 33(4), 10.1162/neco_a_01367 |

These match the PRD's cited figures (≈48 % FF, ≈71 % recurrent, ~83 % regularized).

### 3.2 Our CPU-bounded reproduction (pure-torch, 3 seeds — RESULTS)

Full run: 3 seeds × {recurrent, feedforward}, ≤60 epochs, early stop (patience 8), batch 256, Adam lr 2e-3, fast-sigmoid surrogate (scale 10), **no augmentation**, single hidden layer (128 units), on 4 CPU cores. Total wall-clock **11.4 min** for all 6 runs; each run 1.3–2.2 min, early-stopping at epoch 25–41 (best epoch 16–24). The official TEST set (2264 items) evaluated once per run, at the best-val checkpoint. Numbers from `benchmark/result_shdbench01_baseline.json`.

| model | our **TEST** acc (mean ± SEM, 3 seeds; **95% t-CI**) | per-seed TEST | best **val** | literature TEST | assessment |
|---|---|---|---|---|---|
| **Recurrent B0** | **55.4 % ± 4.4** (t-CI 36.7–74.1 %) | 60.9 / 46.8 / 58.4 % | up to **74.3 %** | 71.4 ± 1.9 % | ordering ✅ (nonparametric); ~16 pt below lit. (explained) |
| **Feedforward control** | **37.5 % ± 1.5** (t-CI 31.1–43.9 %) | 38.9 / 34.5 / 39.1 % | up to 53.4 % | 48.1 ± 1.6 % | ordering ✅; ~11 pt below lit. |

**Key findings (honest):**
- **The qualitative literature ordering reproduces** — recurrent (55.4 %) > feedforward (37.5 %). **The valid separation argument is NONPARAMETRIC: all three recurrent seeds (60.9/46.8/58.4) exceed all three feedforward seeds (38.9/34.5/39.1).** The ~18 pt recurrent advantage mirrors the literature's ~23 pt advantage (71.4 vs 48.1). **Correction (adversarial-review MAJOR 1):** an earlier version claimed the "95% CIs do not overlap." That used a normal z=1.96 interval, which is too narrow for n=3; the **correct Student-t 95% CIs OVERLAP** (recurrent 36.7–74.1 % vs feedforward 31.1–43.9 %), so the formal CI-separation claim is withdrawn. The ordering itself is unaffected (it rests on the per-seed nonparametric fact + 3 more seeds would tighten the CIs). Also note: the val split uses a fixed seed across all 3 runs (init+shuffle vary, partition does not), a mild dependence to keep in mind when interpreting the across-seed CI.
- **Both land below the literature TEST numbers** (recurrent −16 pt, feedforward −11 pt). This is a **reported shortfall, not hidden.** Causes, all tied to the CPU bound and deliberate minimalism: (i) **no data augmentation / input noise** — the literature lifts recurrent TEST from 71 % to 83 % with exactly this, so its absence is expected to cost heavily; (ii) early stop at ~epoch 24 (capped budget); (iii) single hidden layer, fixed surrogate scale (no sweep), no lr schedule; (iv) **binarized binning discards ~22% of spikes** (§2) — a real information loss not present in count-based pipelines; (v) **SHD's held-out-speaker TEST design**: our **validation** accuracy reaches **74.3 %** (recurrent) while TEST is 55 %. This large val→test gap is the **well-documented SHD train/test speaker disjointness** (the test set contains speakers absent from train); a non-augmented model overfits speakers, so val (train-speaker) over-estimates. The literature closes this same gap with augmentation. **Caveat:** our val is *train-speaker* accuracy and the literature 71.4 % is *held-out-speaker* TEST — different distributions, so "val ≈ literature TEST" indicates the training machinery learns the task, but is **not** evidence of literature-level generalization.
- **Firing rate** at TEST: recurrent ~0.21, feedforward ~0.10 — healthy sparse spiking, not saturating.

**"Credible baseline" criterion (predeclared, now assessed):** *recurrent B0 in a defensible range of 71 % under the CPU bound, AND recurrent > feedforward.* **Partially met:** the recurrent>feedforward ordering is cleanly reproduced (nonparametrically — all 3 seeds each side), and the harness reaches ~74 % *val* (the training machinery learns the task) — so the model and training are credible; but the **TEST** number (55 %) falls ~16 pt short of 71 %, driven by the absent augmentation, the SHD speaker-generalization gap, and the ~22% binarization spike-loss. Per the predeclared rule this is the **honest-shortfall-with-reason** outcome, and it points to a **short MODIFY sub-step** (add light augmentation + a surrogate-scale sweep to lift TEST toward ~71 %) *before* the mechanism campaign, so mechanism effects are measured against a stronger, literature-credible baseline.

---

## 4. Proposed B1–B5 integration (mechanism interface + reuse map + transfer caveat)

### 4.1 The mechanism interface (`benchmark/mechanisms.py`, implemented)

A biological mechanism is applied at the **presynaptic interface** of a spiking layer:

```
effective_pre[t] = mechanism.apply(pre_spikes[t])   # shape preserved (B, n_pre)
current[t]       = effective_pre[t] @ W             # downstream unchanged
```

Contract (`SynapticMechanism`): `reset_state()` at sequence start, `apply()` returns a same-shaped tensor, `extra_params()` exposes any trainable params to the optimizer, and **`enabled=False` is a strict no-op**. Phase A ships `IdentityMechanism` (B0) — proven bit-for-bit no-op by test — and a `StochasticReleaseStub` used **only** for a toggle smoke test (a few steps; never trained/evaluated). This lets B1–B5 be enabled/disabled/swapped **without rewriting the benchmark** (PRD §2, §4).

> **Seam now covers the recurrent synapses too (adversarial-review MAJOR 2, fixed).** The recurrent model applies a mechanism at **both** the input projection (`mechanism`, sized n_in) and the **recurrent** projection (`mechanism_rec`, sized n_hidden): `h = mechanism.apply(x_t) @ w_in + mechanism_rec.apply(spk) @ w_rec`. The earlier version hooked only the input projection, so recurrent presynaptic spikes bypassed the mechanism — wrong for a synaptic-mechanism benchmark, since STP/probabilistic release act most strongly at recurrent synapses. B0 uses an IdentityMechanism on each (still a bit-exact no-op; baseline numbers unchanged — identity on `spk` leaves `spk @ w_rec` untouched). A new test (`test_recurrent_synapse_seam_is_live`) proves the recurrent seam actually changes the forward pass when a non-identity mechanism is attached, and is a no-op under identity.

### 4.2 Reuse map (what transfers from prior OBRI work vs. what needs a network-level adapter)

| Mechanism | Hook | Reusable OBRI component | Needs a network-level adapter? |
|---|---|---|---|
| **B1 probabilistic release** | Bernoulli/binomial gating of presyn spikes by per-synapse Pr | EXP-SYNSNN01 measured Pr distribution; `StochasticReleaseStub` gating pattern | **Yes** — map learned \|W\| → (n_sites, Pr) so quantal variance is weight-scaled. Measured Pr does NOT transfer to a trained unit without this mapping. |
| **B2 short-term plasticity** | Tsodyks–Markram `u·x` factor per presyn unit per step | **EXP-SYNSNN01 `tm_simulate()`** mean-field TM update (reusable almost directly, vectorized over units) | **Yes** — per-connection *measured* τ_facil/τ_depress do not transfer; params must be population-initialized or learned. |
| **B3 long-term plasticity** | online `dW` from pre/post correlations (not a presyn gate) | EXP-SYNSNN02–05 plasticity (STDP/calcium) rules as reference | **Yes, hardest** — needs a weight-update seam + care vs. BPTT (run as inference-time adaptation to avoid double-counting gradients). Flagged as the highest-risk transfer. |
| **B4 homeostasis** | per-unit gain/threshold adaptation toward a target rate | adaptive-LIF threshold adaptation (EXP-SYNSNN01 step-4 adaptive-LIF) | Low risk — modulate effective threshold; readout-compatible. |
| **B5 combined** | compose B1–B4 at the presyn + threshold seams | EXP-SYNSNN05 combined-mechanism composition | **Yes** — fixed compose order + capacity-matched control so gains aren't attributable to extra params/compute. |

### 4.3 Honest transfer caveat (PRD §2 — stated plainly)

The measured per-synapse mechanisms validated in EXP-SYNSNN01..05 / EXP-CKPT-MIN01 are driven by **Allen SynPhys measured release parameters for a specific connected pair**. A trained SHD layer has **no measured parameters per unit**. Therefore **a per-synapse measured mechanism does not transfer directly** to a trained network layer; each mechanism needs an explicit *adapter* (how the mechanism's state/params map onto learned weights). The interface provides this seam — it does **not** pretend the biology transfers for free. The `tm_simulate` mean-field TM update reuses cleanly as *math*; its *measured parameters* do not.

---

## 5. Continual-learning (CL) protocol design (Phase B/C — design only, not executed)

**Proposed:** a **class-incremental** split of SHD's 20 classes into a task sequence (e.g. 5 tasks × 4 classes, or 10 × 2). A single shared readout over all seen classes (no task-identity input), evaluated **leakage-safe**: task identity is NOT provided at inference, so the model must discriminate across all classes seen so far — any task-id leak would invalidate forgetting/forward-transfer. Metrics computed on an accuracy matrix `R[i,j]` (acc on task j after training through task i).

**The six required metrics** (defined in `benchmark/metrics.py::cl_metric_definitions`):
1. **Final accuracy** — mean_j R[K−1, j].
2. **Forgetting** — mean_j (max_i R[i,j] − R[K−1,j]).
3. **Forward transfer** — mean_j (R[j−1,j] − R_random[j]).
4. **Sample efficiency** — AUC of samples-seen→accuracy, or #samples to a target (same budget across methods).
5. **Adaptation speed** — steps (or wall-clock) to reach a target fraction of a new task's final accuracy.
6. **Learning stability** — variance of per-task accuracy across the sequence/seeds; drift of earlier tasks.

**Honest instability flag:** SHD is small (8156 train; ~400/class). A 10-task (2-class) partition leaves ~160 train samples/class/task — CL metrics (especially forward transfer and forgetting) will be **high-variance and partition-sensitive**. Mitigations: multiple class-orderings × seeds with CIs, and prefer the coarser 5-task split. **Fallback:** if SHD CL proves unstable, use the larger, better-established **SSC (Spiking Speech Commands, 35 classes, ~100k samples)** — same Zenke-lab family, same loader — as the primary CL benchmark, keeping SHD for the non-CL accuracy/utility axis. (DVS-Gesture is a second, vision-domain fallback but would need a new loader.)

---

## 6. Metrics, evaluation splits, capacity-matched control

- **Splits:** TRAIN → stratified 90/10 train/val (seed 0); TEST reserved for final numbers only. For the mechanism matrix, each config (B0–B5) is run on the *same* splits with ≥ 3 seeds; headline = across-seed mean ± CI (`metrics.across_seed_ci`), plus per-run Wilson CI on the 2264-item test set.
- **Capacity-matched control (required):** every mechanism-ON config is paired with a mechanism-OFF control **matched on parameter count and compute** (mechanisms that add parameters get a param-matched B0, e.g. extra hidden units; inference-time-only mechanisms are compared at equal training budget). This prevents attributing a gain to extra capacity rather than the mechanism.
- **Significance:** a mechanism "helps" only if the **paired** difference vs. its capacity-matched control excludes zero at 95% (paired Student-t or bootstrap CI — NOT a normal z-interval; the n=3 lesson from this report's own stats fix), mirroring the EXP-SYNSNN01 CI-separation discipline. Use ≥5 seeds for mechanism verdicts so the paired CI is not dominated by the small-n t critical value.

---

## 7. Hardware-measurement approach (four separate channels; no unlabeled energy claim)

Per `benchmark/metrics.py::hardware_accounting_spec`, kept strictly separate:

| channel | available here | what it is |
|---|---|---|
| (a) simulated op/synaptic-op counts (SynOps) | **Yes** | SynOps ≈ Σ presyn spikes × fan-out, from the spike tensors. A neuromorphic-work proxy, **not energy**. |
| (b) wall-clock | **Yes** | measured CPU wall-clock. Implementation/hardware-specific; **not** a neuromorphic energy number. |
| (c) measured electrical energy | **No** | no GPU/neuromorphic hardware, no calibrated power meter here. **No measured-energy claim is made.** |
| (d) estimated theoretical neuromorphic energy | **estimate only** | SynOps × (J/SynOp) using a *clearly labeled* literature constant for a named chip. An estimate, not a measurement. |

**Explicit caveat:** on this CPU, **fewer spikes ≠ less CPU/GPU energy** (dense torch matmuls dominate regardless of sparsity). A "spikes↓ ⇒ energy↓" claim is only meaningful on neuromorphic hardware and only as a labeled estimate (channel d) — never asserted as measured.

---

## 8. Estimated resource requirements for the full B1–B5 campaign (CPU-only, realistic)

Empirical anchor: one recurrent B0 epoch on the full 7340-sample train split is **~3–9 s** on 4 CPU cores (T=100, h=128, batch=256); a full capped run (≤60 epochs, early stop ~15–30 epochs typical) is **~2–20 min**.

| campaign element | configs | runs (×3 seeds) | est. wall-clock |
|---|---|---|---|
| B0 + FF control (Phase A, **done**) | 2 | 6 | ~0.3–1.0 h |
| B1–B5 mechanisms (ON) | 5 | 15 | ~0.5–5 h |
| capacity-matched controls | 5 | 15 | ~0.5–5 h |
| CL protocol (per mechanism, 5-task × orderings) | ~6 × 3 orderings | ~54 | ~3–15 h |
| **total (static-accuracy + utility axes)** | | ~90 runs | **~1–2 CPU-days, bounded** |

All runs individually bounded (≤40 min, checkpointed). The campaign is feasible on this CPU-only box within a few bounded days; the CL axis dominates cost and is the main schedule risk (and the main *scientific* risk — see §9).

---

## 9. Scientific risks & likely confounders

1. **CPU-only energy limits.** No measured energy is possible; neuromorphic-energy claims are estimates only (§7). Fewer spikes ≠ less CPU energy. **Mitigation:** report SynOps + wall-clock as-is; label any energy estimate.
2. **Capacity/compute confound.** A mechanism may "help" only because it adds parameters or compute. **Mitigation:** capacity-matched controls + CI-separation on paired differences (§6).
3. **Test-set tuning.** Tuning on TEST would inflate everything. **Mitigation:** TEST touched only for final numbers; all tuning/early-stopping on the val split (enforced in code).
4. **Surrogate-gradient choice.** Accuracy depends on surrogate shape/scale (Zenke & Vogels 2021). A fixed fast-sigmoid (scale 10) may understate achievable accuracy. **Mitigation:** fixed surrogate across all configs so comparisons are fair; scale documented; shortfall vs. 71 % attributed honestly, not hidden.
5. **Small-dataset CL instability.** SHD is small; class-incremental metrics are high-variance (§5). **Mitigation:** multiple orderings × seeds + CIs; SSC fallback.
6. **Transfer invalidity.** Per-synapse measured mechanisms may not transfer to a trained layer (§4.3). **Mitigation:** explicit adapters; mechanisms that fail to transfer are reported as negatives, not forced.
7. **Engineering ≠ biology.** This benchmark measures engineering utility; a mechanism helping (or not) on SHD says **nothing** about its biological fidelity. Kept out of scope by construction.

---

## 10. Decision: GO / MODIFY / NO-GO for the full B1–B5 campaign

**Recommendation: MODIFY, then GO** — proceed to the B1–B5 campaign *after* a short, bounded baseline-strengthening sub-step; do **not** launch the full mechanism matrix against the current 55 % TEST baseline.

Rationale **for the GO direction**: (1) SHD is acquired, MD5-verified, and loads correctly; (2) a pure-torch surrogate-gradient harness is implemented, tested (18/18 unit tests pass), bounded (11.4 min for 6 runs), and checkpoint-resumable; (3) a clean, tested modular mechanism interface exists with B0 as a *proven bit-exact no-op* on **both input and recurrent synapses** and a documented B1–B5 reuse/adapter map; (4) the full campaign is compute-feasible on CPU within ~1–2 bounded days; (5) the CL and capacity confounds have concrete, pre-declared mitigations; (6) the harness is demonstrably sound — it reaches ~74 % **val** (training machinery learns the task) and reproduces the recurrent>feedforward ordering nonparametrically (all 3 seeds each side).

Rationale **for the MODIFY gate first**: the current recurrent **TEST** accuracy (55.4 %) sits ~16 pt below the 71 % literature number, driven mainly by the absent data augmentation and SHD's held-out-speaker generalization gap (§3.2). Mechanism effects (B1–B5) are only cleanly interpretable against a baseline that itself reproduces the literature TEST number; otherwise a mechanism could appear to "help" merely by partially closing the speaker-generalization gap that augmentation should own. The MODIFY sub-step is small and bounded: add light augmentation (time/channel jitter per Cramer et al.), sweep the surrogate scale, A/B **count-vs-binary binning** (recover the ~22% discarded spikes, §2), and allow a slightly longer schedule — target recurrent TEST ≈ 68–72 % — then freeze the baseline and run the mechanism matrix with capacity-matched controls. **The three adversarial-review MAJORs are already fixed in this revision** (t-based CIs + nonparametric ordering; recurrent-synapse seam; binarization disclosure), so the MODIFY sub-step is purely the baseline-strengthening work. **One methodological note the review sharpened:** B1 (probabilistic release) is literally input/recurrent noise, i.e. a form of augmentation — against an under-regularized 55 % baseline it has artificial headroom to "improve generalization." The capacity-matched control handles the *parameter/compute* confound but not this *implicit-regularization-vs-augmentation* confound; strengthening the baseline to ~71 % first (so augmentation's share is already spent) is what makes a B1 gain interpretable.

**NO-GO is not warranted:** the harness reproduces the qualitative ordering and reaches literature-level *val* accuracy; nothing indicates a dead end.

The B1–B5 mechanism campaign (Phase B/C) remains **gated on owner review of this report** and is **not** started here. Suggested gate for owner: approve the MODIFY sub-step + the full campaign plan, or request changes to the protocol/metrics first.

---

## 11. Priority framing & scaling as a watch signal (owner directive, 2026-11-20)

**Priority hierarchy (binding):** (1) PRIMARY — biological reconstruction (the mission); (2) SECONDARY — useful/efficient SNN performance (this benchmark); (3) WATCH — *scaling potential*, a **long-term research signal, NOT a formal success criterion and NOT a separate workstream**.

**What this means operationally for the B1–B5 campaign:**
- **Passively track, don't chase.** As B1–B5 run on the benchmarks we already execute, record whether each mechanism's effect (vs. its capacity-matched control) **persists, disappears, or grows** as network size increases. This is cheap: `run_baseline` already logs param count and hidden size, so "mechanism effect vs. size" is computable from stored results at whatever 1–2 hidden sizes the bounded campaign already uses — **no size sweep is funded now.**
- **Predeclared escalation trigger (the only thing that justifies a dedicated scaling experiment):** a mechanism must FIRST show a practical benefit (learning efficiency / retention / performance, CI-separated vs. capacity-matched control), AND that benefit must **strengthen with size** across the sizes already run. Only then propose a scaling study — to the owner, as a new decision.
- **Explicit non-goal:** do **not** spend substantial resources on scaling-law characterization before a mechanism's practical benefit is established at a single size. No scaling workstream, no large size sweeps, no scaling-law fitting — unless the trigger fires and the owner approves.

This keeps focus on the mission while leaving room to recognize a larger opportunity if the evidence actually emerges. (Relates to the prior NSE scaling work, which stays separate and is not reopened by this note.)

**Implemented (OBRI Harness Amendment, passive instrumentation only):** every `run_baseline` run now appends a **scaling record** (`benchmark/scaling.py` → `benchmark/scaling_log.jsonl`, committed as metrics, never data) capturing neuron/synapse/param counts, training examples/epochs/compute, train loss, accuracy + a learning-efficiency proxy (epochs/examples-to-best-val), spike rate, and the four-channel hardware accounting (measured energy is `null` on CPU; any neuromorphic figure is a labeled estimate). A disciplined **dashboard** (`docs/research/SHDBENCH01_SCALING_DASHBOARD.md`, auto-generated) groups records so size effects are not confounded with data/compute/architecture/optimization, and **refuses to name a trend** unless a matched, non-saturated group has ≥4 distinct sizes; it reports an "increasing advantage" only from mechanism-vs-capacity-matched-control pairs with separating CIs at ≥2 sizes. It launches **no training** and fits no scaling law from thin/saturated data. Tests: `tests/test_scaling.py` (8/8). **Compute-scaling caveat (owner, preserved):** equal-training-budget comparisons are valid for *controlled size* experiments but are NOT sufficient to establish *compute* scaling — that would need multiple compute budgets at each model size. A future consideration, deliberately out of scope now.

## Appendix A — citations & reproduction

- **SHD dataset:** Cramer, Stöckel, Baumbach, Billaudelle, Schmitt, Schemmel, Zenke (2020), *The Heidelberg Spiking Data Sets for the Systematic Evaluation of Spiking Neural Networks*, IEEE TNNLS, 10.1109/TNNLS.2020.3044364. CC BY 4.0.
- **Surrogate gradients:** Zenke & Ganguli (2018) *SuperSpike*, Neural Computation; Neftci, Mostafa, Zenke (2019) *Surrogate Gradient Learning in SNNs*, IEEE SPM; Zenke & Vogels (2021) *The Remarkable Robustness of Surrogate Gradient Learning…*, Neural Computation 33(4), 10.1162/neco_a_01367.
- **Reproduce:** `.venv/bin/python -m pytest tests/test_shdbench01.py -q` (tests), then `python -m benchmark.run_baseline --seeds 0 1 2` (baseline; downloads+verifies SHD into gitignored `.research_data/shd/`).
- **Data hygiene:** `git ls-files .research_data/` is EMPTY; a unit test asserts no dataset blobs under `benchmark/`.

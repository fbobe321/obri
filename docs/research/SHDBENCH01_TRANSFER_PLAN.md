# EXP-SHDBENCH01 TRANSFER — Does B4 firing-rate homeostasis transfer BEYOND SHD?

Status: **SCOPING PASS COMPLETE — loader + runner + test + smoke done; heavy campaign HELD for CPU (director).**
Date: 2026-11-21. Track C of the research fleet. Engineering-utility only; in-silico != biological.

## 0. Question
On **SHD**, B4 (per-unit firing-rate homeostasis / adaptive threshold) delivered a fixed-budget
accuracy win **plus a ~15–18% SynOps reduction** versus a capacity-matched B0 control, under a
strict paired protocol. **Does that effect transfer to another appropriate temporal benchmark?**
This pass does the *lightweight scoping only*: choose + acquire the dataset, implement the loader,
design the transfer experiment, and run a tiny end-to-end smoke test. The heavy B4-vs-baseline
campaign is **NOT run here** — it is serialized behind Track A's CPU use and launched by the director.

## 1. Benchmark choice: SSC (Spiking Speech Commands) — justification
**Chosen: SSC**, the Zenke-lab sibling of SHD.

Why SSC (accessibility + CPU-feasibility + temporal structure):
- **Same HDF5 family / loader pattern as SHD.** Identical 700-channel cochlea model, ragged
  `spikes/times` + `spikes/units`, `uint16 labels`, `extra/speaker`, same ~1 s windows. The SSC
  loader **reuses `shd_data.bin_sample` bit-for-bit** — zero new binning code, no new deps.
- **Same host, verified accessible** (`https://zenkelab.org/datasets/ssc/`), CC BY 4.0.
- **Harder + genuinely different** from SHD: **35 classes** (Google Speech Commands recast) vs 20,
  ~75k train samples vs ~8k — a real generalization test of the mechanism, not a re-run.
- **Native speaker-disjoint splits.** SSC ships train/valid/test that are **fully speaker-disjoint**
  (verified: 0 shared speakers across *any* pair — see §3). So the **native VALID is a faithful
  unseen-speaker selection set** and we need not carve a speaker-disjoint split from train (as SHD
  required). TEST is reserved for the final number only.
- **CPU-feasible with a documented subset** (see §4) — the only concession SSC's size forces.

Alternatives considered:
- **SHD class-incremental continual split** (no new download): viable *fallback* if SSC were
  inaccessible; kept as a future continual-learning extension (§7), not the primary — a *new*
  dataset is a stronger transfer test than re-slicing SHD.
- **DVS-Gesture** (vision): needs an entirely new loader + different input dimensionality; higher
  cost, weaker comparability to the SHD operating point. Rejected for this pass.

## 2. Accessibility & acquisition (DONE)
Downloaded into gitignored `.research_data/ssc/` (NEVER committed), md5-verified against the
upstream `md5sums.txt`:

| split | file | gz bytes | gz md5 | verified | n_samples | n_speakers |
|-------|------|---------:|--------|:--------:|----------:|-----------:|
| train | ssc_train.h5.gz | 1,189,043,998 | `cc61f72a5a5b6d564a3cfdbc75dadcc5` | ✅ | 75,466 | 1,864 |
| valid | ssc_valid.h5.gz |   155,548,348 | `555645b13e15fe270fbfe39cb763f805` | ✅ |  9,981 |   256 |
| test  | ssc_test.h5.gz  |   323,314,788 | `e3cf5aa4524459b8e5141b9b34a9e759` | ✅ | 20,382 |   498 |

- 35 classes (labels 0–34); 700 input channels; spike times in seconds over a ~1 s window.
- Decompressed `.h5`: train ≈ 2.65 GB, valid ≈ 0.35 GB, test ≈ 0.73 GB (gitignored).
- Full machine-readable manifest (urls/md5/sizes/counts): `benchmark/sscbench_manifest.json` (committed).

## 3. Loader — `benchmark/ssc_data.py` (DONE)
Mirrors `shd_data.py`; reuses `bin_sample`, adds SSC specifics:
- `download_and_verify()` — train+valid+test `.gz`, md5-verify, gunzip, idempotent, into gitignored dir.
- `stratified_subset(labels, n_per_class, seed)` — deterministic, balanced **subset-before-binning**
  (the CPU-RAM control; see §4).
- `load_binned(split, subset_idx=…, binarize=…)` — dense `(N, T, 700) uint8` + labels; cached under
  `.research_data/ssc/cache/` keyed by binning params **and a subset signature** so distinct subsets
  never collide. Full-split binning is allowed but warns past ~8 GB dense.
- `load_speakers(split)` — SSC `extra/speaker` is an 8-char **string hash** (|S8), decoded to `str`
  (differs from SHD's uint16 ids).
- `class_names()` (35 decoded names), `dataset_summary()`, `write_manifest()`.

**Verified property (hygiene): native splits are speaker-disjoint** — `train∩valid = train∩test =
valid∩test = 0 speakers`. Unit test: `tests/test_ssc.py` (9 tests, all pass) — stratified-subset
determinism/balance/capping, subset-signature stability, `bin_sample` reuse + shapes, binary
hygiene (`max ≤ 1`), cache determinism, speaker-disjointness, and a **data-hygiene test** asserting
`.research_data/` is gitignored with nothing tracked. Data-gated tests skip cleanly when SSC is absent.

## 4. CPU-bounded compute & the subset (the serialization constraint)
Full SSC train binned dense `(75466, 100, 700) uint8 ≈ 5.0 GB` — too large to hold for a 4-core CPU
run alongside Track A. So training uses a **stratified balanced subset** (fixed seed), which is the
unit of compute the director budgets. Default full-run subset:
- **train 200/class = 7,000** trials (≈ SHD train size; dense ≈ 0.49 GB),
- **valid 60/class = 2,100** trials (native speaker-disjoint selection set),
- **test 120/class = 4,200** trials (native speaker-disjoint; final eval only).

**Measured on this machine (2 threads, h=128, T=100):**
- binning all three subsets: **5.6 s** (one-time, cached);
- **~22 s/epoch (MECH)**, **~30 s/epoch (CTRL)** on 7,000 train (incl. the 2,100-trial val pass during selection).

## 5. Experiment design (B4 vs a STRONG conventional SNN baseline) — DESIGNED, NOT RUN AT SCALE
Runner: `benchmark/run_transfer_b4.py` (ready; mirrors `run_mechanism_b4.py`). Everything identical
between arms **except the B4 homeostasis seam**:
- **Arm MECH (B4 ON):** recurrent surrogate-gradient LIF SNN + per-unit firing-rate `Homeostasis`
  at the separate POSTsynaptic seam (presyn + B3 plasticity seams off). FIXED `(r*, β, τ)` regime,
  **zero trainable params**.
- **Arm CTRL (B0):** the **strong, augmentation-matched recurrent SHD baseline** (the canonical
  Cramer/Zenke recurrent net, same hidden size, same light augmentation, same surrogate scale) —
  **not** a weak baseline. Capacity-matched by construction (B4 adds no params).

Protocol (non-negotiable, identical rigor to the SHD B4 run):
1. **Selection on SSC VALID only** (speaker-disjoint): sweep the 4 `HOMEO_REGIMES`, argmax val acc;
   freeze. TEST never touched for selection / early-stop / regime choice.
2. **Frozen refit** on the train subset (no val monitor, fixed epoch budget), **TEST once per seed**,
   **≥5 paired seeds**. Seed *k* → identical init / data order / augmentation across arms; only the
   homeostasis seam differs → **paired per-seed difference**.
3. **Decision rule:** B4 "**transfers / helps**" only if the **paired t-CI AND bootstrap-CI on
   (MECH−CTRL) exclude 0**. Positive / negative / neutral are all reportable; the sign is not tuned.

Metrics (all emitted to the result JSON):
- **Accuracy:** per-seed TEST acc + Wilson CI; across-seed mean ± Student-t CI; paired t + bootstrap
  CI on the delta; per-seed min/max for a nonparametric ordering check.
- **Efficiency axis:** mean spike rate and **SynOps/sample** per arm, plus **relative SynOps**
  (MECH vs CTRL) — the SHD win was partly a −15–18% SynOps reduction, so this is the key transfer axis.
- **Sample / learning efficiency:** epochs- and examples-to-best-val from the paired selection runs.
- **Runtime:** wall-clock per run (reported; CPU-specific, not an energy claim). Energy channels
  follow `metrics.hardware_accounting_spec` (measured energy unavailable here; SynOps is a proxy only).

Guardrails baked in: `--threads` default **2** (serialization guard), wall-clock caps + checkpoints
per run, augmentation held constant in both arms (confound control), no test-tuning, no new deps,
data never committed. **No general-superiority claim** — this is a scoping *replication* of the SHD
effect under the same paired protocol on a harder dataset.

## 6. Smoke test (DONE — pipeline proof, NOT a result)
`python -m benchmark.run_transfer_b4 --smoke` (train 15/class=525, valid/test 8/class=280, h=64,
2 epochs, 1 seed, 2 regimes, 2 threads). Completed end-to-end in **< 1 min**:
- selection on VALID (regime `near_weak` chosen) → paired MECH/CTRL frozen refit → TEST eval →
  paired t + bootstrap → JSON written (`benchmark/result_sscbench_transfer_b4_smoke.json`, not committed).
- Numbers are **near chance (1/35 ≈ 0.029)** by construction: MECH 0.025 vs CTRL 0.021, paired delta
  +0.004 (**NEUTRAL**), `capacity_matched=True`. **This proves the plumbing, not an effect.**

## 7. CPU-bounded compute estimate for the FULL campaign (what the director launches)
Grounded in §4 measurements (2 threads, h=128), default subset, 5 seeds, 4 regimes:
- **Binning:** ~6 s (cached; near-free on resume).
- **Selection:** 5 runs (4 MECH regimes + 1 CTRL), `sweep_epochs=30` w/ early stop (patience 8),
  per-run cap 12 min → realistically **~50–60 min** total.
- **Frozen:** 10 runs (5 seeds × 2 arms) × 15 epochs × ~26 s/epoch → **~65 min** (+ negligible test evals).
- **Total: ~2–2.5 h wall-clock on 2 CPU threads** (budget ~3 h with overhead/caps). Checkpointed, resumable.

**Launch command (HELD for CPU):**
```
.venv/bin/python -m benchmark.run_transfer_b4 --seeds 0 1 2 3 4 --threads 2
```
Optional follow-ups the director may add once results are in:
- a **surr_scale / lr micro-check on VALID** if the CTRL operating point on SSC is far from SHD's
  (the frozen config is carried from SHD; absolute acc is not the target, but a degenerate operating
  point would weaken the paired test);
- a **class-incremental SSC (or SHD) continual split** to test B4's homeostatic stabilization under
  sequential tasks (the `metrics.py` CL metrics are already defined) — a natural next transfer axis.

## 8. Deliverables (this pass)
- `benchmark/ssc_data.py` — loader (+ manifest writer).
- `benchmark/run_transfer_b4.py` — designed runner (ready; `--smoke` validated, scale run HELD).
- `tests/test_ssc.py` — 9 unit tests (shapes / determinism / hygiene), all pass.
- `benchmark/sscbench_manifest.json` — data manifest (urls/md5/sizes/counts).
- `benchmark/train.py` — one backward-compatible line: thread `n_out` (default 20 → SHD bit-exact;
  SSC passes 35). Verified: `tests/test_shdbench01_b4.py` still 14/14.
- This plan: `docs/research/SHDBENCH01_TRANSFER_PLAN.md`.

**Data NOT committed** (`git ls-files .research_data/` is empty; `.research_data/` gitignored).
Scoping only — no transfer verdict is claimed until the held ≥5-seed campaign runs.

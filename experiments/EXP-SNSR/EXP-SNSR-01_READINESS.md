# EXP-SNSR-01 — Readiness & Leakage Check (pre-pre-registration) — 2026-11-22

**Scope of THIS task (per directive §6 / SNSR_ASSESSMENT §7a).** Establish, *before* committing
compute, whether **EXP-SNSR-01** — held-out-**IDENTITY** optogenetic perturbation-response prediction
with a **FUNCTIONAL-connectivity twin** (the model-class pivot from the falsified linear-anatomy twin) —
is **READY to pre-register**, and surface any leakage / feasibility blocker. This is the cheap CPU
readiness gate, **NOT** the run. The twin is **not** fitted and the held-out eval is **not** executed
here (that is the gated run after pre-registration + adversarial review). No 4 TB download. Data
gitignored. No git commit.

**Verdict up front:** **GO — READY to pre-register**, conditional on the pre-registration encoding the
leakage constraints in §3. A leakage-safe held-out-identity functional-connectivity twin **is
constructible**. There is exactly **one** blocker *construction* (naive Funatlas row lookup / fitting
functional weights on the held identity's own stims) and it is **avoidable by design** — it must be
explicitly prohibited in the pre-reg. No data blocker: the amplitude+sign(+coarse-onset) substrate is
**already on disk** (zero re-fetch); a full temporal-kernel variant needs a bounded GB-scale
re-extraction, not the 4 TB raw.

---

## 1. Data — what EXP-CELEGANS01 used, and what is on disk NOW

**Source.** DANDI **001075** (Randi/Sharma/Dvali/Leifer 2023, *Nature*), version `0.240930.1859`,
CC-BY-4.0. Full set = **4.07 TB** (NEVER bulk-fetched). CELEGANS01 streamed only the small per-file
tables via `remfile`+`h5py` **partial reads** (`celegans_extract.py`): the `OptogeneticStimulusTable`,
NeuroPAL `labels`/`labels_confidences`, the PumpProbe ROI→NeuroPAL map, and the `GreenSignals`
trace table (~10 MB touched per file). Raw imaging never fetched.

**On disk now** (`experiments/EXP-CELEGANS01/cache/`, **20 MB total, gitignored**):

| Artifact | Content | Status |
|---|---|---|
| `trials.npz` | **98,340 per-trial rows**: `(animal, stim_id, resp_id, dff, onset, n_base, n_resp, power)`. **222 stim identities, 104 animals.** | ON DISK |
| `f_sub-*.json` | per-animal cached trial rows (104 files with rows) | ON DISK |
| `provenance.json` | 110 segmentation files listed (104 non-empty); summed NWB size 1.7 GB, but only partial-streamed | ON DISK |
| `frozen_twin.pkl` | the **falsified** linear-anatomy twin (α=0.95, w_gj=2.0) — do not reuse as model, keep as the incumbent-to-beat | ON DISK |

Per-trial response = **scalar `dff`** (amplitude **and** sign: ΔF/F over a fixed post-stim window) plus
**scalar `onset`** (time-to-half-peak; **100 % finite** across all 98,340 rows → coarse timing is fully
available). Pooled by identity → **26,419 (stim,resp) identity-pairs** (CELEGANS01 `dataset_stats`).

**What is NOT on disk:** the **full per-pair ΔF/F time series** (the response-window trace).
`trials.npz` stores only the two scalars (`dff`, `onset`), not the vector. A *full temporal-kernel*
(ExponentialConvolution rise/decay) twin therefore needs more than the current cache.

### Data subset + size to fetch

- **Phase-1 functional twin (amplitude + sign + coarse onset): NO FETCH.** Everything needed is in
  `trials.npz` (20 MB cache). **Recommended first scope** — matches CELEGANS01's own scored target
  (amplitude-rank Spearman), so the functional vs linear-anatomy comparison is apples-to-apples.
- **Optional temporal-kernel extension (full ΔF/F trace per pair):** bounded re-extraction, **NOT** the
  4 TB. Two options:
  - **(a) Re-stream response-window traces** via the proven `remfile`/`h5py` partial-read path
    (extend `celegans_extract.extract_file` to persist the `resp_mask` slice of `GreenSignals` per
    pair). Order-of-magnitude: ~10–20 MB touched × 110 files ≈ **~1–2 GB streamed**, cache tens–few-
    hundred MB. Deterministic, CPU, cacheable, gitignored.
  - **(b) `leiferlab/pumpprobe` processed Funatlas kernels** (GB-scale processed data). **Usable ONLY
    as a source of per-pair measured responses to be split train/held — NOT as a pre-built model**
    (see §3 leakage: the published Funatlas is built from *all* animals/identities).
- **No TB download under any option.** Recommend Phase-1 (on-disk) for pre-reg; flag temporal-kernel as
  an optional, bounded follow-on.

---

## 2. REUSABLE vs NEW inventory

**REUSE verbatim from CELEGANS00/01/02 (all reviewer-verified leakage-clean; CELEGANS01_REVIEW
check 1 = "No leakage path found"):**

| Component | Where | Reuse |
|---|---|---|
| Bounded extraction pipeline | `celegans_extract.py` | as-is (Phase-1); extend only for temporal traces |
| **Held-out-IDENTITY split** | `exp_celegans01.py` run()/`result_celegans01.json` | **144 identities in ≥2 animals; 29 held, 145 train, disjoint, seeded.** CELEGANS02 pattern: **reuse the committed `held_identities` read-only, do NOT redraw.** |
| Eligibility gates | `exp_celegans01.py` | in-Cook, ≥5 Cook response neurons, ≥2 animals (174 eligible / 144 ≥2-animal) |
| **Non-connectomic baselines** | `exp_celegans01.py` | **stimulus-only, empirical response-library, cell-class, fitted-statistical, degree-null + 60-draw degree-null ensemble.** All **train-only** calibrated. |
| Metric + stats | `exp_celegans01.py` | amplitude **Spearman** (primary), sign-accuracy (**flagged non-discriminative** — 79 % of pairs below 0.10 threshold; keep but do not rest conclusions on it), bootstrap over held identities, **paired decisive diffs** |
| Observation model | `celegans_extract.py` | ΔF/F windows (base 10 s / resp 20 s), **CONF ≥ 0.75** stim+resp, exclude the stimulated neuron & same-identity ROI, discard unlabeled ROIs |
| Connectome substrate | `celegans_connectome.py` | Cook 2019 loader (`cect`), `signed_weight`, GABA sign set, **`degree_preserving_shuffle`** (for the null ensemble), spectral-radius normalization |
| Cluster/animal controls | CELEGANS01 design | within- vs across-animal hold-out; **cluster bootstrap over subjects** (104 present); NeuroPAL conf gate; stim-neighbor co-activation flag |
| Incumbent-to-beat | `frozen_twin.pkl` | the falsified **linear-anatomy** twin (held amp 0.074, wide-grid 0.083) as the baseline the functional class must improve on; stimulus-only (0.129) as the bar |
| Extrasynaptic prior (optional) | CELEGANS02 (Bentley 2016 MA/NP layers) | available as an optional functional-edge feature; priced to **exactly 0** under the linear model — do not re-run the linear version |

**NEW for EXP-SNSR-01 — ONLY the model class (the functional-connectivity twin):**
Replace `celegans_connectome.propagate((I−αA)^−1 − I)` on raw Cook synapse counts with a twin whose
**edge sign / strength / (optional) temporal kernel are fit to the MEASURED responses**. Two
leakage-safe instantiations (see §3): **(A)** a parametric structure→function edge-weight model
`g(edge_features)→signed functional weight` fit on *training* stims, applied to the held identity's
*known* structural/molecular features, then propagated; **(B)** a measured-functional propagation graph
built from *training* identities, with the held identity's first hop via anatomy/`g`-imputed weights.
Everything in §2's table stays fixed — only the twin's `fit()` / weight construction changes.

---

## 3. LEAKAGE AUDIT (the crux)

**The structural fact that defines the risk.** In 001075, the *only* way to measure a neuron i's
**outgoing functional connectivity** is to **stimulate i**. The held-out-IDENTITY design holds out
*whole stimulated identities*, so a held identity **s\*** is **never stimulated in training** ⇒ its
outgoing functional edges `W_func[s*, ·]` are **fundamentally unmeasured** in the training data. This
cuts both ways:

- **It is what makes the naive functional twin a BLOCKER.** The Randi/Leifer **Funatlas is itself the
  measured response matrix**: entry (i→j) = response of j to stim of i. If the "twin" were a direct
  **Funatlas lookup** `W_func[s*, r]` (or any functional weight fit *using s\*'s own stimulations*),
  it would be **reading off the held-out answer** — pure intervention-response leakage. The published
  pumpprobe Funatlas is built from **all** animals/identities, so **any construction that indexes the
  pre-built atlas at the held row, or fits functional edges on the held identity's own stims, is
  INVALID.** This is the single blocker construction, and it must be **explicitly prohibited** in the
  pre-registration.

- **It is also what makes a leakage-safe twin constructible.** Because s\*'s own measurements are
  excluded by construction, a twin that predicts s\*'s effects **without them** is leakage-safe:
  - **(A) Parametric structure→function edge model.** Fit `g(edge_features) → signed functional weight`
    on **training stim identities' measured (i→j) responses**, where `edge_features` = Cook
    chem/gap, GABA sign, (optional) Bentley MA/NP, degree, etc. For held s\*, obtain
    `W_func[s*, j] = g(features of s*→j)` from s\*'s **known anatomy/molecular profile** — never from
    its measured responses — then propagate. s\*'s Funatlas row touches nothing but final scoring.
  - **(B) Measured-functional propagation graph.** Build the functional interaction graph from
    **training identities only** (edges among trained neurons), use anatomy or `g`-imputed weights for
    s\*'s first hop, and propagate downstream through the trained functional graph. s\*'s row excluded.

  Both mirror CELEGANS01/02's verified guards: held identities excluded from fitting, model selection,
  normalization, and sign thresholds; **freeze → serialize → reload with NO refit**; reuse the
  committed split rather than redrawing.

**LEAKAGE VERDICT: GREEN — a leakage-safe held-out-identity functional-connectivity twin IS
constructible.** Ready to pre-register, with these **mandatory pre-registered constraints**:
1. Functional weights fit on **training stim identities ONLY**; the held identity's own measured
   responses (its Funatlas/`trials.npz` rows as *stimulus*) are **excluded** from fitting, selection,
   normalization, thresholds.
2. The held identity's outgoing effect is predicted **only** from its known structural/molecular
   features + propagation through the trained functional graph — **never** a Funatlas lookup of its
   own row.
3. If pumpprobe kernels are fetched, they are treated as **per-pair measured responses to be split
   train/held**, never as a pre-built model.
4. Freeze + serialize + reload-no-refit; reuse the committed 29-held split read-only (CELEGANS02
   pattern); independent adversarial reviewer re-checks for intervention leakage.

**Feasibility honesty note (not a blocker, but pre-register it).** Because s\*'s *direct* functional
output is unmeasured, the functional twin's **first hop from s\*** is no better informed than the
anatomy twin (it must fall back to anatomy or `g`-imputed weights). The functional advantage can come
**only** from (i) better-characterized **downstream** propagation among trained neurons and (ii) a
learned structure→function correction `g` of anatomy's sign/strength errors. This **bounds** the
expected gain and keeps a **bounded, informative negative a fully valid outcome** — consistent with
CELEGANS01/02 and with Randi 2023 (predictive signal lives in measured functional, not anatomical,
connectivity). Pre-register the negative as publishable.

---

## 4. Compute / data estimate for the actual run

- **Compute: trivial, CPU, deterministic.** CELEGANS01 (full extract + fit + freeze + score +
  bootstrap) ran in **16.5 s**; CELEGANS02 (adds a 50-draw null ensemble) in **~623 s**. The functional
  twin is low-D per neuron (grid/regression fit over ~26 k training pairs). Expect **seconds–minutes**
  for the fit + held-out eval; **minutes** with a 50–60-draw null ensemble. **No GPU needed.**
- **Data: Phase-1 = 0 bytes fetched** (on-disk `trials.npz`). Optional temporal-kernel extension =
  **~1–2 GB** bounded partial-stream (option 3a) or GB-scale pumpprobe kernels (3b). **Never 4 TB.**
- **Footprint:** cache stays gitignored (`experiments/EXP-CELEGANS01/cache/` already ignored; a new
  `experiments/EXP-SNSR/cache/` would be added to `.gitignore` at run time). Only code + result JSON +
  this md are tracked.

---

## 5. GO / BLOCKED readiness verdict

**GO — READY to pre-register EXP-SNSR-01.**

- **Leakage:** GREEN. Leakage-safe held-out-identity functional-connectivity twin is constructible
  (§3, constructions A/B). The one blocker is a *construction* (naive Funatlas row lookup / fitting on
  the held identity's own stims), avoidable by the four mandatory pre-reg constraints.
- **Data:** GREEN. Amplitude+sign(+onset) substrate is on disk (zero fetch); temporal-kernel variant is
  a bounded GB-scale re-extraction, not the 4 TB. Report the subset + size above.
- **Reuse:** GREEN. Split, baselines, metric, observation model, controls, null ensemble all reusable
  verbatim; **only the twin's weight construction is new.**
- **Compute:** GREEN. CPU, deterministic, seconds–minutes.

**Still required before the run (the gate, not this task):** (1) a pre-registration encoding §3's four
constraints + the pre-registered metric/falsification (reuse CELEGANS00/01's), with the honest prior
that a bounded negative is valid; (2) independent adversarial (R2-level) review of the pre-reg; then
(3) the gated run. **Do NOT** run the twin or held-out eval, bulk-download, or treat behavioral/
dynamical resemblance as validation.

---

*Prepared for owner/director review. No twin fitted, no held-out eval run, no data downloaded this
task (cache inspected is pre-existing + gitignored). Builds on CELEGANS00/01/02 + their reviews; does
not duplicate them. No external contact. No git commit.*

```
git add experiments/EXP-SNSR/EXP-SNSR-01_READINESS.md
```

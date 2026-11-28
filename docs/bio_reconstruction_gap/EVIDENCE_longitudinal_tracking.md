# EVIDENCE — Longitudinal, same-neuron (same-individual-circuit) functional tracking

**Date:** 2026-11-19 · **Program:** OBRI Biological Reconstruction Gap Analysis · **Agent:** ORI evidence-search (verification only, no modeling)
**Question:** What ACCESSIBLE open datasets + techniques provide genuine **longitudinal, SAME-NEURON (or same-individual-circuit) functional tracking across days-to-weeks** — the data needed to test whether an *individual-specific functional checkpoint* persists and is recoverable?

**Scope / discipline.** Every paper verified via OpenAlex/Crossref; every dataset verified via its archive's HTTP API (DANDI / Dryad / figshare / Zenodo / Allen S3) with metadata-only or a single bounded request. **No bulk downloads.** The IBL00 distinction is applied throughout: genuine **SAME-NEURON chronic tracking** (the same cell re-identified across days by a registration method) is kept separate from **same-animal-but-fresh-recording** (acute re-insertion, new units each session).

Why this matters for OBRI (from the reviewed record): IBL01 showed individual-specific functional info is real but a frozen shared decoder does **not** transfer across animals; ALLEN01 showed individual-neuron info is partly recoverable **within a session** but cross-session was **DATA-BLOCKED** (one acute session/subject); NL03/NL04/AJILE12 showed week-apart transfer fails without recalibration; IBL00 confirmed IBL is acute (same-animal, **not** same-neuron). The missing ingredient is a dataset that re-identifies the **same neurons** across days so persistence/recoverability of an individual-specific functional state can actually be tested. This report finds the accessible ones.

---

## Verified table

| # | Dataset / method | Same-neuron chronic? (registration method) | Functional signal | Time span | Access + license (HTTP-verified) | Relevance to OBRI |
|---|---|---|---|---|---|---|
| 1 | **Allen Visual Behavior 2P (Ophys)** | **YES — optical.** "Container" = one imaging plane re-imaged across days, **one session/day**; the **same** segmented ROIs matched across sessions → `cell_specimen_id`. 3–11 sessions/container. | GCaMP6 ΔF/F calcium **+ learned task** (go/no-go image-change detection), running, licking, reward | days → weeks (3–11 daily sessions) | AllenSDK + `s3://visual-behavior-ophys-data` (NWB); anon S3 **HTTP 200, serves per-experiment NWB keys**. Allen Institute Terms of Use — free/open, **no DUA** | **HIGHEST.** Same cells + a *learned* behavior over days = direct substrate to test whether an individual-specific functional checkpoint (day *N*) persists / is recoverable at day *N+k*. |
| 2 | **Allen Brain Observatory — Visual Coding 2P** (de Vries et al. 2019, Nat Neurosci, `10.1038/s41593-019-0550-9`) | **YES — optical.** Each experiment container = same plane/same cells imaged in **3 sessions on different days** (A/B/C), cells matched across sessions. | GCaMP6 calcium to **passive** visual stimuli (gratings, natural scenes, natural movies) | days (3 sessions) | AllenSDK + `s3://allen-brain-observatory` (NWB); anon S3 **HTTP 200**. Allen Terms — open | HIGH. Large standardized passive-vision same-cell cross-day set; the drift benchmark reused by Deitch/Ziv (#5). No task. |
| 3 | **Marks & Goard 2021** — "Stimulus-dependent representational drift in primary visual cortex", Nat Commun `10.1038/s41467-021-25436-3` | **YES — optical.** Same V1 cells tracked at **7±1-day intervals over 5–7 weeks**; cross-session ROI registration = SURF automated feature-matching → displacement warp + **manual QC** per ROI (quality-graded). | GCaMP6 calcium to drifting gratings + naturalistic stimuli | up to ~7 weeks (5–7 sessions) | **Dryad `doi:10.25349/D9M606`, CC0**, ~14.5 GB; **HTTP 200**. Code on GitHub/Goard-lab | HIGH. Small, CC0, **explicitly chronic**; quantifies *stimulus-dependence* of same-cell stability — i.e. which functional signal persists vs drifts. Best immediately-scriptable substrate. |
| 4 | **UnitMatch** — van Beest et al. 2024, "Tracking neurons across days with high-density probes", Nat Methods `10.1038/s41592-024-02440-1` | **YES — electrophysiological.** Probabilistic matching of **sorted units across days** by waveform + spatial footprint (drift-corrected), **cross-validated**; chronic Neuropixels up to **235 days**, multi-region (ctx/HPC/striatum/SC). | Extracellular **spikes** (sorted single units) | days → ~8 months | Code **Zenodo `10.5281/zenodo` rec 12734237 (CC-BY)**; demo data **figshare `10.6084/m9.figshare.24305758` (CC-BY)**, mice 1–5; both **verified**. | HIGH. The **spike-resolution** same-neuron chronic route (complements calcium). Identity is probabilistic (false-pos/neg), but validated — honest about the registration uncertainty. |
| 5 | **Deitch, Rubin & Ziv 2021** — "Representational drift in the mouse visual cortex", Curr Biol `10.1016/j.cub.2021.07.062` | Uses dataset #2 (Allen Visual Coding, same-cell cross-day). | (same as #2) | minutes → days | Analysis **code: github.com/zivlab/visual_drift**; data = AllenSDK (#2) | MEDIUM. Published drift-quantification **pipeline** on the open Allen cross-day same-cell data — ready-made method, not a new dataset. |
| 6 | **Steinmetz et al. 2021** — "Neuropixels 2.0", Science `10.1126/science.abf4588` (green OA) | Demonstrates chronic probes that hold the **same units stable over weeks** — the hardware/registration basis for #4. | Extracellular spikes | weeks–months | Green OA paper; chronic tracked data now accessed through the UnitMatch ecosystem (#4) | MEDIUM. Enabling technology; cite #4 for the accessible tracked dataset. |

### Verified-but-NOT-usable-as-same-neuron-chronic (honest negatives)

| Dataset | Why it does **not** qualify |
|---|---|
| **Schoonover & Axel 2021** — "Representational drift in primary olfactory cortex", Nature `10.1038/s41586-021-03628-7` | Genuine chronic silicon-probe **same-unit** tracking in piriform over days–weeks, BUT data is **"available upon reasonable request"** — **not openly archived**. Access-blocked. |
| **BrainGate Dryad** (`10.5061/dryad.x0k6djj1h`, CC0; qualified in HBCI00) | Human, genuinely multi-day same-subject over years — but recordings are **per-channel threshold-crossings / spike-band power**, **NOT same-neuron identity**. Same-*array*, not same-*neuron*. |
| **AJILE12** (DANDI:000055, CC-BY; HBCI00/AJILE12 docs) | Human, multi-session per subject (same-individual chronic) — but **ECoG field potentials**, not single neurons. Same-individual-circuit at coarse grain only. |
| **IBL Brain-Wide Map** (IBL00/IBL01) | Same-animal multi-session but **acute** insertions → fresh units each session. Same-animal, **not** same-neuron. DATA-BLOCKED for chronic identity (established in EXP-IBL00). |

---

## Synthesis — the 3–5 most promising + accessible routes

**Ranked by (same-neuron fidelity × openness × task/behavior content):**

1. **Allen Visual Behavior 2P (Ophys) — flagship.** The only fully-open set that combines (a) the **same cells re-identified across days** (`cell_specimen_id` containers, 3–11 daily sessions) with (b) a **learned reward task**. This is the directly-usable substrate for OBRI's actual test: freeze an individual-specific functional readout at day *N* and ask whether it persists / is recoverable at day *N+k* on the **same identified neurons**. Open NWB via AllenSDK + anon S3 (verified). Confound to carry: GCaMP calcium is slow/nonlinear; ROI identity is optical, not electrophysiological.

2. **Marks & Goard (Dryad, CC0).** Small (~14.5 GB), CC0, **explicitly chronic** (7-day cadence, 5–7 weeks), with a published, careful cross-day registration (SURF + manual QC). Best **immediately-scriptable** route to quantify *what functional signal persists vs drifts* on the same cells and how stability depends on stimulus class — a direct measure of checkpoint persistence.

3. **UnitMatch chronic Neuropixels (figshare demo + Zenodo code, CC-BY).** The **spike-resolution** complement: tests whether a same-*unit* functional fingerprint persists across days–months. Crucial because it does **not** depend on calcium/optical ROI identity; registration is probabilistic and cross-validated, so uncertainty is quantifiable (not hidden). Demo data is bounded and open; full chronic sets are lab-held but the method + example are reproducible.

4. **Allen Visual Coding 2P + Deitch/Ziv pipeline.** Large standardized **passive-vision** same-cell cross-day data (#2) with a ready-made open drift-quantification codebase (#5). Ideal as the **drift baseline / method-validation** layer under routes 1–2 (no task, so it isolates stimulus-driven persistence from behavior).

5. **Honest human route: none at same-neuron grain.** For *human* individual-circuit persistence the open options are **same-individual, coarser-grain only** — BrainGate (same-array channels, CC0, years) and AJILE12 (same-individual ECoG, multi-session). Useful for same-individual-circuit persistence, **not** same-neuron.

## Honest blockers (load-bearing)

- **Human same-neuron chronic tracking is essentially unavailable in open data.** This is the core gap for OBRI's human individual-reconstruction goal. All strong open same-neuron chronic sets are **mouse visual cortex**; human open data tops out at same-*array*/same-*channel* (BrainGate) or same-*individual* ECoG (AJILE12).
- **"Same neuron" is a registration claim, not ground truth.** Optical (2P): ROI re-registration across days (landmark/activity-based, manual QC) — robust but it is *anatomical ROI identity under slow calcium*, not single-spike identity, and carries false-match risk. Ephys (UnitMatch): probabilistic waveform+footprint matching with nonzero false-pos/neg rates. Both are validated; neither is certain.
- **Representational drift is itself the finding.** Every strong dataset here was collected *to study drift* — the functional code is partly **non-stationary**. For OBRI this is not noise to dismiss: an "individual-specific functional checkpoint" must be **defined against drift** (the persistent component vs the drifting component), exactly the shared-vs-individual decomposition IBL01 began, now newly testable at **same-neuron, across-day** resolution.
- **Mouse visual cortex ≠ memory/engram content** (except the Visual Behavior task-learning axis). Persistence of a *task/reward* representation (route 1) is the closest open proxy to an individual-specific functional memory state.

## Sources (all verified this session)
- de Vries et al. 2019, Nat Neurosci — `10.1038/s41593-019-0550-9` (OpenAlex ✓)
- Marks & Goard 2021, Nat Commun — `10.1038/s41467-021-25436-3` (OpenAlex ✓); data Dryad `10.25349/D9M606` CC0 (API ✓)
- van Beest et al. 2024, Nat Methods (UnitMatch) — `10.1038/s41592-024-02440-1` (OpenAlex ✓); figshare `10.6084/m9.figshare.24305758` CC-BY (API ✓), Zenodo rec 12734237 CC-BY (API ✓)
- Deitch, Rubin & Ziv 2021, Curr Biol — `10.1016/j.cub.2021.07.062` (OpenAlex+Crossref ✓)
- Steinmetz et al. 2021, Science — `10.1126/science.abf4588` (OpenAlex ✓)
- Schoonover & Axel 2021, Nature — `10.1038/s41586-021-03628-7` (OpenAlex ✓; data request-only — NOT open)
- Allen S3 buckets `visual-behavior-ophys-data` and `allen-brain-observatory` — anon HTTP 200 (✓)

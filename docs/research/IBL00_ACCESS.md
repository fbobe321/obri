# IBL00 — IBL Brain-Wide Map: access verification, licensing, longitudinal suitability & feasible-experiment design

**Date:** 2026-11-17 · **PRD:** v2.3 Workstream A (International Brain Laboratory Brain-Wide Map) ·
**Milestone:** M1 (dataset access verified) · **Agent:** OBRI Agent A (recon) ·
**Evidence class:** `data_characterization` — **NO modeling result, NO decoding result, no biological fit claimed.** ·
**Method:** bounded metadata via ONE-api REST (remote mode, small limits). **No bulk download. Access controls NOT bypassed** (public read-only server + published public credentials).
**Artifacts:** `experiments/EXP-IBL00/ibl_access.json`, `experiments/EXP-IBL00/ibl_access_probe.py`, `experiments/EXP-IBL00/ibl_longitudinal_probe.py`.

## The question (PRD v2.3 Workstream A)
Exactly what IBL Brain-Wide Map (BWM) data is publicly accessible to OBRI, under what license, and does the data support a **cross-session functional-checkpoint** experiment — i.e. are there **genuinely repeated recordings from the SAME animal** (not different animals / different probe insertions dressed up as longitudinal continuity)? Then: design the strongest FEASIBLE experiment and its validation. **Access + suitability audit, not modeling.**

## Headline findings
- **Public access is PROVEN OPEN.** `ONE(base_url='https://openalyx.internationalbrainlab.org', username='intbrainlab', password='international', silent=True)` connects in **remote** mode and returns data. Bounded queries proved: **354 BWM sessions**, **547 BWM probe insertions**, **83 repeated-site insertions** (public `2022_Q4`/`2022_Q2` tags), and a sample session with **241 datasets** including `spikes.times/clusters/depths`, `clusters.metrics`, `channels.brainLocationIds_ccf_2017`, and `_ibl_trials.table.pqt` (choice/stimulus/feedback) + wheel + video pose. (ONE-api **requires** the username `intbrainlab`; password alone fails.)
- **License VERIFIED = CC-BY-4.0** (AWS Open Data registry + Nature 2025 paper + IBL data policy). Reuse/adaptation permitted **with attribution to IBL**; no redistribution beyond CC-BY; mouse data only → **no human PII** (mouse nicknames are animal IDs).
- **Anonymous AWS S3 route exists:** `s3://ibl-brain-wide-map-public` (`arn:aws:s3:::ibl-brain-wide-map-public`, us-east-1, **anonymous, not requester-pays**) — an alternative bulk route to the same objects ONE resolves.
- **LONGITUDINAL VERDICT = PARTIAL.** Same-animal **multi-session = YES** (strong); same-neuron **chronic tracking across days = NO**. See below — this is load-bearing for the experiment design.
- **Published baseline to reproduce:** IBL BWM (Nature 2025, doi:10.1038/s41586-025-09235-0) region-level **population decoding of stimulus/choice/feedback/movement** vs a pseudo-session null; plus the **repeated-site / reproducible-ephys** reproducibility benchmark.

## Longitudinal (repeated-measurement) analysis — the crux, never collapsed
| Level | IBL BWM public | Basis (verified) |
|---|---|---|
| same-animal, multiple sessions/days | **YES** | 87 of 115 probed subjects have >1 session AND >1 recording **day**; max **9 sessions/animal**; e.g. KS096 on 5 days (06-15,16,17,20,21), NR_0020 on 4 days (05-08..11), PL015 spanning Feb→Jul 2022. |
| same-animal, multiple probes in one day | **YES** | e.g. KS094 sessions carry `probe00`+`probe01`. |
| same-animal, **same location / same neurons across days** | **NO** | Recordings are **ACUTE** (fresh insertion per session, grid-tiling the brain — Nature 2025). Verified trajectory coords for KS096/KS094/NR_0020: **different stereotaxic coordinates each day** (e.g. NR_0020 05-08 probe00 is the repeated-site coord x=-2243,y=-2000; its other probes/days sit elsewhere, x≈-1900…-2839). **No cross-day unit identity.** |
| same coordinate across **different animals** (repeated site) | **YES — but CROSS-ANIMAL** | 83 insertions at the canonical coord (≈ -2243 AP, -2000 ML, 15°) across many animals. Reproducibility of a **location**, not re-identification of **neurons**. |

**Do NOT collapse these.** Different animals and different probe insertions are **not** longitudinal continuity. IBL BWM supports **population/representation-level** repeated measurement (same animal across days with *different* neurons; same location across *different* animals) — it does **not** support same-neuron, same-synapse persistence. A literal "checkpoint these neurons and recreate their state next day" experiment is **DATA-BLOCKED** on IBL (needs chronic recordings — a Program B/BCI dataset).

## Access routes (verified)
| Route | What | Credential | Verified |
|---|---|---|---|
| **ONE-api → openalyx** `https://openalyx.internationalbrainlab.org` | full metadata + dataset resolution; spikes/clusters/channels/trials/wheel/video | **public** (`intbrainlab` / `international`) | **PROVEN** (connect ok, 354 sessions / 547 insertions / 241-dataset session) |
| **AWS S3** `s3://ibl-brain-wide-map-public` | same objects, bulk | **anonymous** (no account, not requester-pays) | registry-verified (AWS Open Data) |
| repeated-site tag `2022_Q2_IBL_et_al_RepeatedSite` | 83 fixed-coordinate insertions across animals | public | **PROVEN** (83 insertions) |

**Scale note:** the public subset probed = **354 sessions / 547 insertions**; the **published** map = **454 sessions (≥400 trials) / 699 insertions / 139 mice / 621,733 units (75,708 well-isolated)**. A newer 2025 release tag exists (`docs.internationalbrainlab.org/notebooks_external/2025_data_release_brainwidemap.html`) — confirm the exact tag before a run. Access is proven; the full map is merely larger.

## Proposed FEASIBLE experiment — EXP-IBL01 (proposed; NOT run here)
**Cross-session functional-checkpoint stability of a region-level neural representation.**

- **Falsifiable hypothesis.** *H1:* a compact (low-dim) representational geometry of a task variable (stimulus side and/or choice) in a target region — or the repeated-site column — is **reproducible across sessions/animals**: a checkpoint (region-level decoder/subspace) fit on some sessions predicts the variable on **held-out** sessions/animals **above the pseudo-session null AND above stimulus-only / wheel-movement-only / population-average baselines**. *H0 (to reject):* cross-session generalization is no better than those baselines (representation is session-idiosyncratic → **not** a reusable checkpoint).
- **Checkpoint object.** `{low-dim representational subspace (PCA/demixed-PCA or CV linear decoder) + stability/uncertainty summary}` for a (region × session) population — a **compact neural-state representation**, explicitly **not** synaptic weights and **not** memory.
- **Cross-session scheme.** Leave-session-out and leave-animal-out. **T1:** repeated-site column (same coordinate, cross-animal) — cleanest same-region test. **T2:** same-animal multi-session (different neurons each day) — does within-animal representation transfer across days despite neuron turnover?
- **Partial-channel reconstruction.** Hold out random channels/units at test; measure recoverable task representation from the rest (**reconstruction of a missing recording channel — NOT a missing neuron/synapse**).
- **Held-out behavioral-condition generalization.** Fit on easy contrasts / one block bias; test on hard/zero contrast, opposite block, and the passive-replay stimulus block.
- **Baselines to beat.** Pseudo-session/impostor null (significance floor) · stimulus-only · wheel/movement-only (choice↔movement confound) · population-average/mean-rate · within-session CV ceiling (reference; gap = session idiosyncrasy).
- **Evidence ceiling.** `cross_session_biological_generalization` (a **decoding / state-estimation** result — the highest class attainable here). **NOT** causal validation (no perturbation), **NOT** individual-memory preservation, **NOT** synaptic-weight recovery, **NOT** mind-upload. *Decoding ≠ memory; reconstructed channel ≠ reconstructed neuron/synapse.*
- **Information barrier.** IBL BWM cannot speak to same-neuron cross-day persistence (acute) or synaptic weights (extracellular spikes only); session-/neuron-specific vs region-general is separable **only at the population level**.
- **Uncertainty.** Cross-session generalization with CIs from session/animal bootstrap + the pseudo-session null; separate measured vs inferred vs unidentifiable components; **preserve negative regions** (no stable representation is a result, not a bug).
- **Stopping conditions.** *success:* a pre-registered region beats the null and all baselines on held-out sessions (cross-animal repeated-site included), condition-generalization gap quantified. *null:* no region beats baselines → report "no reusable population-level functional checkpoint for these variables" (don't sweep regions to manufacture a hit). *data-blocked:* held-out region trial/unit yields below a pre-set power threshold → mark blocked. *scope:* never escalate decoding → memory/synapse/upload; **never split one recording into fake sessions** (PRD NL03).
- **Bounded data plan.** Pull ONLY `_ibl_trials.table.pqt` + `spikes.times/clusters/depths` + `clusters.metrics` + `channels.brainLocationIds` for a few repeated-site insertions and a few multi-day same-animal subjects. Cap < a few GB. **No** raw `ap.cbin`, **no** video, **no** whole-release pull.

## Blockers
1. **Same-neuron cross-day data does not exist in IBL BWM** (acute recordings) → literal same-neuron checkpoint-recreate is **data-blocked here**; feasible experiment is population/representation-level. Same-neuron chronic tracking needs a different dataset (chronic Neuropixels / BCI — Program B).
2. Public subset probed = 354/547 under the `2022_Q4` tag; full 454/699 release + 2025 tag may need the current release tag — verify before a run (bounding detail, not an access blocker).
3. ONE-api **requires** `username='intbrainlab'` (password alone fails with "No Alyx username").
4. Raw datasets are large (per-probe `ap.cbin` ~GB; full release ~TB) — stay bounded (spike tables + trials only).

## Sources
- IBL et al., *A brain-wide map of neural activity during complex behaviour*, **Nature** (2025), **doi:10.1038/s41586-025-09235-0** (acute recordings; 139 mice / 699 insertions / 454 sessions; distributed stimulus/choice/feedback/movement coding).
- AWS Open Data registry — *IBL Neuropixels Brainwide Map*: `s3://ibl-brain-wide-map-public`, **CC-BY-4.0**, anonymous. https://registry.opendata.aws/ibl-brain-wide-map/
- IBL reproducible-ephys / Repeated Site (reproducibility benchmark), tag `2022_Q2_IBL_et_al_RepeatedSite`.
- IBL data docs: https://docs.internationalbrainlab.org/notebooks_external/data_release_brainwidemap.html · data portal: https://data.internationalbrainlab.org
- ONE-api 3.6.2 (installed into `.venv`, NOT committed).

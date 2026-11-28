# FISH00 — Fish1.5 (larval-zebrafish CLEM) structure-to-function: access qualification, licensing & suitability recon

**Date:** 2026-11-18 · **PRD:** PRD_CAUSAL_TWIN Flagship B · **Milestone:** M1 (data-access qualification) ·
**Agent:** OBRI Agent (recon) · **Evidence class:** `data_characterization` — **NO modeling result, no biological
fit claimed.** · **Method:** metadata + source-code + BOUNDED sample reads only (no bulk download).
**Artifacts:** `experiments/EXP-FISH00/fish_qual.json`, `experiments/EXP-FISH00/fish_access_probe.py`.

## The question (PRD Flagship B / Scientific Gate 1)
Fish1.5 is a same-animal EM + calcium dataset, single-cell registered. The directive flags that programmatic
**CONNECTIVITY** access may require **AUTHENTICATION**. Before anything is promised end-to-end, qualify EXACTLY
what is **OPEN** vs **AUTH-GATED**, prove open access with a bounded read, and establish registration
reliability, a bounded circuit, a reproduce-baseline plan and a structure→function test. **Access verification,
not modeling.**

## Headline findings
- **The structure→function core is OPENER than feared.** The published **evidence-accumulation hindbrain
  circuit** — **301 proofread, reference-brain-mapped neurons/axons** — is distributed **OPEN (CC-BY-4.0) on
  Zenodo**, each carrying **morphology (SWC/OBJ) AND its synaptic connectivity** (`*_presynapses_mapped.csv`,
  `*_postsynapses_mapped.csv`: partner EM `root_id` + synapse centroid + size). **PROVEN** by a bounded
  extraction of a single member from `traced_axons_neurons.zip` (HTTP 206; ZIP64 central directory parsed; one
  presynapse CSV inflated → `576460752746252070 311.105 604.650 141.080 0.500`). **No CAVE token is required to
  run the bounded structure→function test on the released circuit.**
- **Functional calcium is OPEN and PROVEN.** `clem_zfish1_functional_data.h5` (589 MB) downloads anonymously
  (HTTP 206; valid HDF5 magic `\x89HDF`). Per-neuron ΔF/F to 4 visual stimuli + ANTs-registered centroids.
  Mirror deposit Zenodo 16893093 (`fish1.5_functional_data.h5`, identical size).
- **The functional↔EM single-cell link is EXPLICIT and OPEN.** `all_reconstructed_neurons.csv` (301 rows, in the
  manuscript repo) gives each proofread EM neuron a **`functional_id`** (the functional-ROI match, or
  `"not functionally imaged"`), plus **`functional classifier`** (e.g. `motion_integrator`),
  **neurotransmitter** (excitatory/inhibitory), **projection** (ipsi/contralateral), **hemisphere** (L/R), and
  the EM `nucleus_id`/`soma_id`/`axon_id`/`dendrite_id`. The same-cell registration is therefore **author-
  provided per cell**, not something we must re-derive — but its reliability must still be characterized
  (see §Registration reliability).
- **The FULL volume IS auth-gated (the crux).** Querying arbitrary synapses / the complete segmentation /
  meshes for any `root_id` goes through **CAVE** on a **private Zetta proofreading stack**
  (`datastack = lichtman_zebrafish_hindbrain`, `server = https://proofreading.zetta.ai`,
  CloudVolume `graphene://https://data.proofreading.zetta.ai/segmentation/api/v1/lichtman_zebrafish_hindbrain_001`).
  This needs a token **AND an account that an admin creates** — a NEW user must **email
  `boulangerweill@fas.harvard.edu`** to be provisioned (stronger than MICrONS self-serve Google-token). The
  Google form (`https://forms.gle/oCB8kjXzkWYQEbYL8`) grants **editing/proofreading** privileges; view-only is
  granted initially. **Recorded as a soft blocker — NOT bypassed.**

## OPEN vs AUTH-GATED access map (the crux)
| Component | Route | Credential | License | Status |
|---|---|---|---|---|
| **Functional calcium (ΔF/F, 4 stimuli, trials, ANTs-registered centroids)** | Zenodo 19231045 `clem_zfish1_functional_data.h5` (589 MB); mirror Zenodo 16893093 | **none (anonymous)** | CC-BY-4.0 | **OPEN — PROVEN** (HTTP 206, HDF5 magic) |
| **EM↔calcium single-cell identity table** (`functional_id`, functional class, E/I, projection, EM root_ids) | GitHub `jboulanger91/Zebrafish_CLEM` → `all_reconstructed_neurons.csv` (301 rows) | none | CC-BY (repo) | **OPEN — PROVEN** (header+rows read) |
| **Proofread circuit morphology + CONNECTIVITY** (301 neurons/axons: SWC/OBJ + pre/post synapse CSVs with partner root_ids) | Zenodo 19231045 `traced_axons_neurons.zip` (5.59 GB) | **none (anonymous)** | CC-BY-4.0 | **OPEN — PROVEN** (ZIP64 CD parsed; 1 synapse CSV inflated) |
| **Reference-brain registration field** (apply/invert ANTs warp between functional stack and EM/Z-Brain space) | Zenodo 19231045 `ANTs_dfield_inverse.nii.gz` (1.75 GB) | none | CC-BY-4.0 | **OPEN — PROVEN** (HTTP 206, gzip magic) |
| **FULL EM volume: live synapse query (any segment), complete ~62,745-cell segmentation, arbitrary meshes, ongoing proofreading** | CAVE `lichtman_zebrafish_hindbrain` @ `proofreading.zetta.ai` + CloudVolume graphene | **TOKEN + admin-created account** (email `boulangerweill@fas.harvard.edu`; form for editing) | CC-BY (per release site) | **AUTH-GATED — PROVEN gated** (CAVE_setup requires account+token; neuroglancer state is `middleauth+`, Gmail login) |
| EM imagery / neuroglancer browsing | `spelunker.cave-explorer.org/#!middleauth+https://global.daf-apis.com/...` | Gmail login (middleauth) | CC-BY | view-gated |

**Net verdict:** the bounded Flagship-B structure→function test on the **released evidence-accumulation circuit**
is **runnable NOW on OPEN data** (functional ΔF/F + same-cell `functional_id` + proofread synaptic connectivity +
ANTs field). **CAVE auth is required only to scale BEYOND the 301 released neurons** to the whole ~62,745-cell
volume or to re-query synapses for non-released segments. Do all open work now; prepare the exact auth step
(§Owner auth step) for the director if/when whole-volume scaling is justified.

## Same-animal pairing + identities (never collapsed)
| Level | Fish1.5 | Basis |
|---|---|---|
| same-animal | **YES** | one specimen `clem_zfish1`; 2P calcium then EM of the **same** larval zebrafish anterior hindbrain |
| same-tissue-volume | **YES** | functional stack registered (ANTs) into the EM/Z-Brain reference space |
| **same-neuron** | **YES (author-assigned)** | `functional_id` per proofread EM neuron = its matched functional ROI; functional class carried per cell |
| same-synapse (functional) | **NO** | synapses are **automatically PREDICTED** from EM (size-thresholded, `size>44`→valid) + proofread segmentation; **no functional measurement at individual synapses**; synaptic weight is **not measured** |

**Do NOT imply same-synapse functional data exists; do NOT substitute a generic connectome for this animal
without labeling; do NOT treat the independent whole-brain EM (a DIFFERENT fish, biorxiv 2025.06.12.659365) as
the same specimen.** The connectome is PREDICTED synapses on PROOFREAD skeletons, not a hand-validated synaptic
weight map.

## Registration reliability (make-or-break)
- **Mechanism (open, reproducible):** functional ROIs are imaged in **6 optical planes spaced 12 µm**; each
  neuron's `unit_centroid_ants_registered` warps the live-imaging centroid into the shared reference frame via
  the ANTs field. The authors then assign each proofread EM soma a `functional_id` (its functional ROI) — i.e.
  a **cross-modal image-registration + nearest-soma** match, NOT ground-truth 1:1 labeling.
- **What is OPEN to quantify it:** `ANTs_dfield_inverse.nii.gz` (the warp), `unit_centroid` vs
  `unit_centroid_ants_registered` (pre/post-warp centroids) in the functional h5, and the EM soma coordinates
  (SWC/OBJ, reference-mapped). This lets us compute, per matched cell, the **functional-ROI→EM-soma residual
  distance** and the **match ambiguity** (distance to the 2nd-nearest soma / local soma density).
- **Reliability GATE (must pass before any structure→function claim):** report the distribution of match
  residuals and the fraction of `functional_id` matches that are **unambiguous** (nearest soma clearly closer
  than alternatives at the local packing density). If a large fraction of matches are ambiguous at the inter-
  soma spacing, the structure→function test is **under-identified** → PRD stop-condition ("cell identities can't
  be aligned enough to test the claim"). This is a FALSIFIABLE prerequisite, not an assumption.
- **Honesty:** the preprint abstract (biorxiv 2025.03.14.643363) did not expose a single registration-error
  number to this bounded read; the per-cell residual must be **measured from the open artifacts**, not quoted.

## Bounded circuit candidate
**The anterior-hindbrain visual evidence-accumulation / motion-integration circuit** (paper: *Correlative light
and electron microscopy reveals synaptic motifs for evidence accumulation in larval zebrafish*,
biorxiv 2025.03.14.643363). Why it fits:
- **Functionally characterized:** driven by 4 visual stimuli — **left/rightward 100%-coherence random dots** and
  **left/right sine gratings** (optic-flow / motion-direction discrimination). Per-neuron trial-resolved ΔF/F is
  open.
- **Structurally resolved + labeled:** ~301 proofread neurons/axons with morphology + synaptic partners;
  `functional classifier` names classes incl. **`motion_integrator`**; E/I and ipsi/contralateral projection are
  tagged. The paper reports ~4 functional/morphological classes wired by recurrent excitation + interhemispheric
  and ipsilateral inhibition.
- **Bounded & same-animal:** a few-hundred-neuron circuit from ONE fish with both structure and function — the
  dataset's core strength.

## Reproduce-a-published-result plan (Scientific Gate 4)
**Target:** the directional **pre→post synaptic connectivity matrix between functional/morphological classes**
(the paper's `make_connectivity_matrices.py`). **All inputs are OPEN:** mapped synapse CSVs (partner root_ids) +
`all_reconstructed_neurons.csv` (class / E/I / hemisphere labels). Steps: (1) load the 301 reconstructed neurons
+ labels; (2) for each, read `*_pre/postsynapses_mapped.csv`, resolve partner `root_id`→neuron→class; (3) build
the class×class directed synapse-count matrix, split L/R and E/I; (4) check it reproduces the published motif
(recurrent excitation + interhemispheric/ipsilateral inhibition among motion integrators). Pure open-data
reproduction; no CAVE token; no training. Evidence class stays `data_characterization` until a held-out metric
is scored.

## Proposed structure→function test (Scientific Gate 3+5)
**Claim under test:** does REAL measured (proofread) structural connectivity improve prediction of **WITHHELD
biological calcium responses** of hindbrain neurons, beyond strong non-connectomic baselines?
- **Design — HELD-OUT RESPONSE, not held-out intervention.** Fish1.5 is **OBSERVATIONAL** (visual stimuli
  presented; calcium recorded; **no targeted single-neuron perturbation**). So the honest held-out axis is
  **held-out RESPONSES / stimulus conditions / neurons** — e.g. fit a connectivity-coupled response model on
  dots, predict withheld **sine-grating** responses (and/or hold out a subset of matched neurons entirely), or
  predict a neuron's response from its synaptic inputs' responses. **This is explicitly NOT the held-out-CAUSAL-
  INTERVENTION design of Flagship A (C. elegans optogenetics).** State this distinction in every report; do not
  claim causal validation from this dataset.
- **Primary metric:** per-neuron predictive R² / correlation on withheld responses, with bootstrap CIs over
  neurons; network-level: predicted vs measured class-pair response coupling.
- **Baselines the connectome must BEAT (equal fitting budget, held-out responses):** (1) stimulus-only (tuning
  from stimulus, no network); (2) **class-matched generic network** (same class composition + E/I, edges
  shuffled — tests whether SPECIFIC wiring, not just class statistics, adds info); (3) connectivity nulls
  (degree-preserving / weight-shuffled on the real graph); (4) population-average / nearest-functional-neighbor.
  Real measured connectivity is the test condition.
- **Falsification:** if real connectivity does **not** significantly exceed the class-matched and null networks
  on withheld responses (CIs overlap), the connectome adds no measurable predictive value here — a **preserved
  negative** (as valuable as a positive per PRD).
- **Identifiability pre-check (Gate 6):** the registration-reliability gate above; plus leakage control — an
  independent reviewer must confirm the held-out responses/neurons never touch model selection, normalization,
  or edge-weight tuning. **Calcium ≠ spikes** observation model noted; synapse size ≠ functional weight.

## Owner auth step (EXACT — only needed to scale beyond the 301 open neurons)
Analogous to the MICrONS CAVE-token flow, but requires an **admin-provisioned account first**:
1. **Email `boulangerweill@fas.harvard.edu`** requesting a CAVE account for the
   `lichtman_zebrafish_hindbrain` stack at `https://proofreading.zetta.ai` (state read/query use; cite the
   public release site). For proofreading/editing also submit `https://forms.gle/oCB8kjXzkWYQEbYL8`.
2. `pip install caveclient cloud-volume navis cloud-files` → in Python:
   `caveclient.auth.AuthClient(server_address="https://proofreading.zetta.ai").setup_token(make_new=True)`,
   then `auth.save_token(token="<TOKEN>", overwrite=True)`.
3. Verify: `CAVEclient("lichtman_zebrafish_hindbrain", server_address="https://proofreading.zetta.ai")`;
   `client.info.get_datastack_info()['synapse_table']`; CloudVolume
   `graphene://https://data.proofreading.zetta.ai/segmentation/api/v1/lichtman_zebrafish_hindbrain_001`.
**Director holds/obtains the credential; this session has none → not bypassed.** Do NOT promise whole-volume
end-to-end before this is granted.

## Blockers
1. **Whole-volume connectivity (~62,745 cells) + live synapse queries need an admin-created CAVE account** —
   director emails the owner (not self-serve). **The released 301-neuron circuit is OPEN and does not need it.**
2. **Registration reliability is unproven numerically** — must compute per-cell functional-ROI→EM-soma residual
   + ambiguity from the open ANTs field + centroids before any structure→function claim (falsifiable gate).
3. **Observational dataset** — no causal perturbation; ceiling is held-out-RESPONSE prediction, not causal
   validation. State vs Flagship A.
4. `traced_axons_neurons.zip` is 5.59 GB and `ANTs_dfield_inverse.nii.gz` 1.75 GB — stay bounded; pull only the
   circuit's members (per-member ZIP64 range extraction is proven to work), no bulk mirror.

## Sources
- Boulanger-Weill, Kämpf, Bahl et al., *Correlative light and electron microscopy reveals synaptic motifs for
  evidence accumulation in larval zebrafish*, biorxiv 10.1101/2025.03.14.643363 (v2/v3).
- Zenodo **10.5281/zenodo.19231045** "Zebrafish hindbrain functional and structural datasets" (CC-BY-4.0):
  `clem_zfish1_functional_data.h5`, `ANTs_dfield_inverse.nii.gz`, `traced_axons_neurons.zip`.
- Zenodo **10.5281/zenodo.16893093** (concept 16893092) "Functional data for the Fish1.5 dataset" (CC-BY-4.0).
- Release site: https://jboulanger91.github.io/fish1.5-release/ (tutorials, navigation-proofreading, gallery).
- Notebooks: https://github.com/jboulanger91/fish1.5-notebooks (`CAVE_setup.ipynb`,
  `download_mesh_and_synapses.ipynb`, `functional_responses.ipynb`, `scripts/extract_functional_data.py`).
- Manuscript pipeline: https://github.com/jboulanger91/Zebrafish_CLEM (`all_reconstructed_neurons.csv`,
  `make_connectivity_matrices.py`, `register_and_skeletonize.py`).
- CAVE: Dorkenwald et al. 2025, doi:10.1038/s41592-024-02426-z; datastack `lichtman_zebrafish_hindbrain`
  @ `https://proofreading.zetta.ai`.

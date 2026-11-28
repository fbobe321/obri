# P1 Dataset Inspection — Dryad 10.5061/dryad.w9ghx3g4v (Flavell copper-boundary)

**Agent:** OBRI Dataset-Intelligence Agent P1 (CPU-only, read-only, inspection-only)
**Date:** 2026-11-25 · **Owner directive:** Director Directive 2026-11-25 (Priority 1, first to inspect)
**Classification: `PARTIAL`** — metadata + file manifest fully reachable and rich; actual HDF5 *contents* could **not** be read from this environment (file downloads sit behind an Anubis anti-bot proof-of-work wall). Not `BLOCKED` (we have the manifest, per-worm identity, sizes, license, pipeline provenance), not `READY` (internal neural/behavioral channels of the `.h5` files are unverified by direct read).

---

## 0. Target as described
"Whole-brain calcium imaging in freely-moving *C. elegans* during aversive copper boundary encounters." Owner's flagged OBRI opportunity: predict a worm's neural + behavioral response as it approaches an aversive copper boundary — directly relevant to validating the **embodied digital worm** (`project_obri_digital_worm`). Caveat (owner): observational behavioral challenge, **NOT** an intermediate-neuron-silencing dataset.

## 1. Dedup — verified NEW (not a DUPLICATE)
Checked `docs/ri/DATASET_REGISTRY.json`, `experiments/EXP-WORM/FUNCTIONAL_MEASUREMENT_INVENTORY.md`, `docs/ri/D6_MAMMALIAN_VALIDATION.md`, and EXP-SNSR / EXP-WORM data sources. The DOI `10.5061/dryad.w9ghx3g4v` and string "copper" are **absent** from every registry/inventory.

Registry currently holds 11 C. elegans entries: `DANDI:001075`, `DANDI:000776`, `PORTAL:wormwideweb`, `PORTAL:wormid`, `RESOURCE:neuropal/cengen/connectome_*/wormbase/neuropeptide_connectome`.

Relationship to what OBRI already has:
- **Same lab + same acquisition pipeline as `DANDI:000776`** (Atanas et al. 2023, Cell; Flavell/WormWideWeb freely-moving whole-brain GCaMP). The Dryad abstract states imaging was "conducted as previously described in Atanas et al., 2023."
- **Distinct experiment**: aversive copper-boundary arenas; recordings dated 2023-03 → 2024-02 (post-date the 000776 paper). It is the *freely-moving behavioral-challenge* complement to — not a copy of — anything inventoried.
- **Different from the active held-out set `DANDI:001075`** (Randi/Leifer, *immobilized* single-neuron optogenetic stim). Different animals, different modality, different lab-condition. → No conflict with the running receptor-sign eval.

**Verdict: genuinely new dataset; register it as a new entry.**

## 2. Access test — metadata OPEN, data files PoW-BLOCKED
- Dryad REST API (`api/v2`) reachable, **HTTP 200**, no auth:
  - Dataset record: `id=183044`, `storageSize=320,032,093 B (~320 MB)`, `versionNumber=2`, `publicationDate=2026-04-15`, `license=CC0-1.0` (public domain), `relatedPublicationISSN=2692-8205`, related **preprint DOI `10.64898/2026.06.04.729906`** (bioRxiv-prefix, 2026). Authors: **Saba Baskoylu, Steven Flavell (MIT)**. Keywords: C. elegans, whole-brain imaging, GCaMP. `usageNotes`/`methods` fields empty on the Dryad record.
  - File manifest (`versions/436401/files`): **20 files**, each one worm, named `YYYY-MM-DD-NN-cudata.h5` ("cu" = copper), **9.40–11.38 MB each** (sum ≈ 200 MB; the 320 MB `storageSize` includes version history). *(Owner brief said ~27 worms / ~320 MB; the published v2 manifest shows 20 `.h5` files — noted discrepancy.)*
- **Blocker on the actual files:** every file-download route is gated:
  - `api/v2/files/{id}/download` → **HTTP 401** `"Unauthorized, must have current bearer token"`.
  - `/downloads/file_stream/{id}` (web route) → after seeding ALB cookies, returns **HTTP 200 but an HTML page `<title>Validating...</title>`** = an **Anubis v1.24.0 anti-bot proof-of-work challenge** (`/.within.website/x/cmd/anubis/`, algorithm "fast", difficulty 4). This is a JS/PoW bot-wall, not a rights restriction (data is CC0).
- **Decision:** I did **not** attempt to solve/bypass the Anubis challenge — the harness classifier flagged that path as a third-party-protection bypass, and it is out of scope for a read-only inspection. So **one worm's HDF5 group/dataset structure was not directly read.** Section 3 structure is therefore *inferred from the declared pipeline*, explicitly labelled.

**What would unblock a direct read:** (a) a browser/JS runtime that can solve the Anubis PoW and carry its cookie to `file_stream` (owner-side, interactive); or (b) a Dryad API bearer token on the download endpoint; or (c) owner downloads one `.h5` out-of-band and drops it in a scratch path for read-only `h5py` inspection. Any of these yields a full READY verification of the channels below.

## 3. What the data contains (STRUCTURE / PHYSIOLOGY / INTERVENTION / BEHAVIOR)
*Verified from metadata + manifest; internal channels **inferred** from the Atanas-2023 freely-moving pipeline (= `DANDI:000776`), pending a direct `.h5` read.*
- **Neural PHYSIOLOGY (primary):** whole-brain single-neuron GCaMP calcium traces, freely-moving, ~16-min recordings, per-neuron time series (expected dF/F or ratiometric GCaMP/RFP; ~100+ ROIs/worm, freely-moving frame rate typically ~1.4–1.7 Hz). **Calcium, not spikes.**
- **STRUCTURE / identity:** per-neuron identity labels for the subset resolvable by NeuroPAL (many ROIs unlabeled, per the 000776 convention). No wiring diagram in-file (connectome is external: already in OBRI registry).
- **BEHAVIOR (simultaneous):** locomotion velocity, body curvature / head angle, reversal state, feeding/pumping, and worm position/trajectory in the arena — the channels needed to locate the **copper boundary encounter** events.
- **INTERVENTION:** **none of the causal silencing kind.** The only "manipulation" is the environmental aversive stimulus (copper arena boundary). This is an **observational behavioral challenge** (owner's caveat confirmed) — contrast with `DANDI:001075`'s single-neuron optogenetic perturbations.

## 4. Individual-identity + batch metadata
- **Per-worm files:** yes — 20 individual HDF5 files, each a distinct animal, each dated (2023-03-30 … 2024-02-01), filename carries date + run index. Individual identity is at the **recording level** (one worm per file); neuron-level identity is partial (NeuroPAL subset), to be confirmed on direct read.
- **Conditions/repeats:** single declared condition (copper-bounded arena); repeats = the 20 animals across ~11 months of sessions. No multi-condition split visible in the manifest (no "control arena" files named) — to be confirmed inside the `.h5` metadata on a direct read.

## 5. NEW hypothesis this enables (beyond stim-only DANDI:001075)
OBRI's functional evidence to date is **stimulus-only / first-hop** (SNSR-01/02 on `DANDI:001075`, bounded-negative beyond first hop) and immobilized. This dataset enables a *behavioral, closed-loop, freely-moving* test that DANDI:001075 cannot:

> **H:** A biologically-constrained *C. elegans* sim (connectome + measured functional edges + published copper/nociceptive chemosensory input) can predict a **held-out** worm's reversal decision (timing + probability) and the whole-brain command/sensory neural response in the seconds around a **copper-boundary encounter**, driven only by the worm's boundary-relative copper exposure — i.e. the embodied digital worm transfers to a real aversive-navigation behavior it was never fit on.

This is the first freely-moving *behavioral-outcome* validation target for OBRI's worm line; all prior worm evidence was either immobilized-stim (001075) or embodied-sim-internal (digital-worm campaign, 292k evals) without a real aversive-navigation benchmark.

## 6. Size / processing / feasibility
- **Download:** ~200 MB for all 20 `.h5` (9–11 MB each) — trivially within CPU/laptop scale **once the Anubis wall is cleared**; a single worm is ~10 MB (a true small sample).
- **Compute:** CPU-only sufficient. 20 recordings × ~16 min × ~1.5 Hz ≈ a few thousand frames/worm; trace extraction already done (processed `.h5`). Analysis + sim rollouts are light.
- **Validation feasibility:** HIGH, *conditional on access*. Leave-one-worm-out across 20 animals gives a clean held-out split with a built-in mismatched-worm control.

## 7. Small-sample discipline
No bulk download performed. Only the metadata JSON (3.7 KB) and the file manifest (12.7 KB) were fetched. One 9.4 MB file fetch was attempted (smallest, `2023-12-11-01-cudata.h5`) and returned the Anubis challenge page, not data — so **zero bytes of actual neural data were retrieved**. Nothing committed except this report.

## 8. Held-out hygiene
- **No overlap with the active held-out set (`DANDI:001075` receptor-sign eval).** Different lab-condition (freely-moving vs immobilized), different animals, different modality (behavioral calcium vs optogenetic stim→response). Using this copper dataset does **not** touch or contaminate the running receptor-sign eval or its held-out data. ✅ (hard constraint honored).
- **Watch item (shared-pipeline leakage):** this dataset shares the *acquisition + trace-extraction pipeline* and lab with `DANDI:000776`. If OBRI ever promotes 000776 to a held-out/dev role, generic freely-moving dynamics learned from one could leak into the other. Recommend: register copper as its own entry and, if both are ever used, keep 000776 and copper on the **same side** of any split. Low immediate risk (000776 is "described", not an active eval).
- Animal-overlap with 000776 is unlikely (copper recordings are 2023–2024; the 000776 paper's recordings predate it) but should be confirmed against 000776 asset dates before co-use.

---

## Recommended executable biological experiment (ONE)

**EXP-WORM-CU01 — Held-out closed-loop prediction of the copper-boundary reversal + neural response.**

- **Task.** For a held-out worm, predict from a biologically-constrained sim: (i) the **reversal decision** (probability + latency) in the window around each copper-boundary encounter, and (ii) the **whole-brain neural response** of the reversal-command module (e.g. AVA/AIB/RIM) and nociceptive sensory neurons (e.g. ASH/ADL) across that window. The sim is driven **only** by the worm's measured trajectory → boundary-relative copper exposure; it is **not** given that worm's neural traces.
- **Model.** Connectome (OBRI registry) + measured functional edges (SNSR) + published copper/nociceptive chemosensory input mapping. Parameters frozen from independent sources and/or the other 19 worms — never from the held-out worm.
- **Held-out protocol (leave-one-worm-out, 20 folds).** For fold *k*: fit/calibrate on worms ≠ *k* (or freeze from external priors), then predict worm *k*'s boundary-encounter outcomes. Report held-out reversal-probability calibration + latency error, and neural-trace correlation for command/sensory classes.
- **Controls that make it leakage-safe.**
  1. **Mismatched-worm control:** predict worm A's boundary events using worm B's trajectory/exposure — must beat this, or the model is only capturing generic statistics.
  2. **Trajectory-only / behavior-null:** reversal-rate base-rate and a sensory-drive-only predictor, to show the circuit sim adds signal over the stimulus timeseries alone (the exact failure mode SNSR-02 found beyond first hop).
  3. **Identity-blind check:** restrict neural scoring to NeuroPAL-confirmed neurons only.
- **Why leakage-safe:** (a) the held-out worm's neural data is never in fitting; (b) copper input is computed from *observable* position-vs-boundary, not from neural signals; (c) it is modality/animal-disjoint from `DANDI:001075`, so it cannot contaminate or be contaminated by the running receptor-sign eval; (d) the mismatched-worm control catches trajectory-generic prediction masquerading as circuit prediction.
- **Payoff:** first real freely-moving *aversive-navigation* validation of the embodied digital worm — a genuinely new axis beyond stim-only/immobilized evidence.

---

## ACCESS INVESTIGATION (2026-11-25)

**Agent:** OBRI Dataset-Access Agent (CPU-only, read-only, network-permitting). **Owner directive:** find a LEGITIMATE OFFICIAL route to the copper dataset — do **NOT** bypass access controls or the Anubis anti-bot proof-of-work wall. Read-only metadata only; no bulk download; no account creation; no PoW-solving.

### VERDICT: **ACCESS-BLOCKED**
Every officially-reachable download route for this dataset is gated by either (a) a bearer token that can only be obtained via **account creation + ORCID login**, or (b) an **anti-bot wall** (Anubis proof-of-work / AWS WAF). No legitimate route exists that an automated, account-less, non-bypassing agent can execute. The clean unblock is **owner-side and human-interactive** (browser download, or owner-created API token). Nothing was bypassed; nothing bulk was downloaded.

### Routes investigated (all read-only)

1. **Dryad documented API — dataset/version/file `/download` endpoints.**
   - `GET /api/v2/datasets/doi%3A10.5061%2Fdryad.w9ghx3g4v/download` → **HTTP 401** `{"error":"Unauthorized, must have current bearer token"}` (`x-api-version: 2.1.0`). Same for `/api/v2/versions/436401/download` and per-file `/api/v2/files/{id}/download`.
   - **Is this token requirement specific to the copper dataset?** No — **CONTROL TEST**: an old, long-published CC0 dataset (`doi:10.5061/dryad.7rh4625`, internal id 93) returns the **identical 401** on its anonymous `/download`. So the Dryad API download endpoint now requires a bearer token **site-wide**; it is not an embargo or rights restriction on this specific dataset.
   - **Documented token flow** (per `datadryad/dryad-app/.../apis/api_accounts.md`): create a Dryad account via **ORCID login** → log in once → generate an API application → `POST https://datadryad.org/oauth/token` with `client_id/client_secret/grant_type=client_credentials` → 10-hour bearer token. This **is** a documented official method (not a bypass), **but it requires account creation + login**, which the owner's hard constraints bar the agent from doing. → Not agent-executable; viable only as an owner-side action.
   - Note: metadata + full file manifest remain anonymously reachable (HTTP 200) — 20 files `*-cudata.h5`, 9.4–11.4 MB each, file ids 4707115…; it is only the **bytes** that are gated.

2. **Dryad web download routes** (the frontend "Download" flow).
   - `GET /downloads/file_stream/4707115` and `GET /downloads/dataset/doi:10.5061/dryad.w9ghx3g4v` → **HTTP 403 Forbidden** from `awselb/2.0` to a plain client (AWS WAF), and per the P1 inspection, an **Anubis v1.24.0 proof-of-work challenge page** when ALB cookies are seeded. This is the intended **human-browser** path (a real browser solves the PoW automatically via JS — that is *not* a bypass, it is the designed flow). A headless/scripted solve of the PoW **would** be a bypass → explicitly out of scope; **not attempted**.

3. **Preprint data-availability statement** (DOI `10.64898/2026.06.04.729906`, "Deconstructing a behavioral state…", Baskoylu/Flavell).
   - Data-availability names **only** the Dryad DOI `10.5061/dryad.w9ghx3g4v` for the calcium/behavior data. **Code-availability** points to `https://github.com/flavell-lab/ANTSUN` — that is the **analysis pipeline code, not the data**. No OSF / Zenodo / figshare / lab-server mirror of the *data* is named.

4. **Flavell lab website** (`https://flavell.mit.edu/data/`).
   - Lists the dataset as "Baskoylu et al., 2026 — doi: 10.5061/dryad.w9ghx3g4v" with **no local copy and no direct download link**. (Other lab datasets on that page do point elsewhere — Harvard Dataverse, Zenodo, GEO — but the **copper dataset points only to Dryad**.) No lab mirror.

5. **Mirrors / aggregators / DataCite.**
   - DataCite record (`api.datacite.org/dois/10.5061/dryad.w9ghx3g4v`): `state=findable`, `url=https://datadryad.org/dataset/doi:10.5061/dryad.w9ghx3g4v`, **`contentUrl: null`**, license CC0-1.0, and the **only** related identifier is `IsCitedBy 10.64898/2026.06.04.729906`. **No `IsMirroredBy`, no alternate content location, no second archive.** Dryad is the sole copy of record.

### Minimal verification run (read-only, no bulk bytes)
- Metadata/manifest endpoints: HTTP 200 (confirms dataset is live, CC0, 20 `.h5`, ids known).
- `/download` endpoints: HTTP 401 on the target **and** on a known-published control → token requirement is site-wide, not a target-specific embargo.
- Web `file_stream`/`dataset` routes: HTTP 403 (AWS WAF) → anti-bot wall confirmed; **PoW not solved, nothing downloaded** (0 bytes of data retrieved).

### Recommended owner-side unblock (cleanest first)
1. **Human browser download (simplest, fully legitimate).** Owner opens `https://datadryad.org/dataset/doi:10.5061/dryad.w9ghx3g4v` in a normal web browser and clicks **Download dataset** (the Anubis PoW is solved automatically by the browser — intended human flow, not a bypass). Grab the ~200 MB zip, or a single ~10 MB `.h5` (e.g. smallest `2023-03-30-01-cudata.h5`, file id 4707115), and drop it into a scratch path (e.g. `experiments/EXP-WORM/datasets/_scratch/`, **not committed**) for read-only `h5py` inspection → promotes P1's classification from PARTIAL to READY.
2. **Owner-created Dryad API token (programmatic alternative).** Owner (not the agent) creates a Dryad account via ORCID, generates an API application, obtains a 10-hour bearer token, then `curl -H "Authorization: Bearer <token>" "https://datadryad.org/api/v2/datasets/doi%3A10.5061%2Fdryad.w9ghx3g4v/download" -o copper.zip`. Any valid account's token should retrieve this CC0 published dataset; this is the documented official method but requires the account step the agent is barred from.
3. **Author/lab request (last resort).** If both above are undesired, ask the Flavell lab (Baskoylu/Flavell, MIT) to provide the CC0 archive directly — but given CC0 + a live Dryad record, option 1 is almost certainly unnecessary to escalate that far.

**Bottom line:** the data is genuinely public (CC0, `findable`), but Dryad's current infrastructure gates all byte-level access behind a token (account) or an anti-bot PoW wall. There is **no automated, account-less, non-bypassing route** → **ACCESS-BLOCKED** for the agent; one human browser click (or an owner-issued token) unblocks it immediately.

---

### ≤8-line summary
1. **Reachable?** Metadata + manifest: YES (Dryad API HTTP 200, CC0). Data files: NO — gated by an **Anubis anti-bot proof-of-work wall** (not solved; out of scope). → **PARTIAL**.
2. **Contents:** 20 individual worms, one `cudata.h5` each (~9–11 MB), freely-moving whole-brain GCaMP + behavior (reversals/head-angle/velocity/feeding/position) during copper-boundary encounters; single condition; ~16-min recordings; neuron IDs = NeuroPAL subset. Internal channels inferred (Atanas-2023 pipeline), pending a direct `.h5` read.
3. **Interventions:** none of the silencing kind — observational aversive-boundary challenge (owner caveat confirmed).
4. **Classification: PARTIAL.**
5. **Best experiment:** EXP-WORM-CU01 — leave-one-worm-out held-out prediction of the copper-boundary reversal + command/sensory neural response from a biologically-constrained sim driven only by boundary-relative copper exposure; mismatched-worm + trajectory-null controls.
6. **New vs registry?** Genuinely NEW (DOI absent from registry); same Flavell/Atanas-2023 pipeline as `DANDI:000776` but a distinct copper experiment; disjoint from the held-out `DANDI:001075`.
7. **Held-out hygiene:** no conflict with the running receptor-sign eval; watch-item = shared-pipeline leakage with 000776 if ever co-used.
8. **To unblock a READY verdict:** a browser/JS PoW solve, a Dryad bearer token, or owner drops one `.h5` locally for read-only `h5py` inspection.

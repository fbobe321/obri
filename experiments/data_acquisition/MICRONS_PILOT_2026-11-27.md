# MICrONS minnie65 structural synapse-size pilot — access, license, prior-art, sample & design (2026-11-27)

**Agent:** OBRI data-acquisition + experiment-design (bounded, owner-authorized structural pilot) ·
**PRD context:** Program C (anatomy) / measurement-necessity line · **Evidence class:** `data_characterization`
— **no modeling result, no biological fit, no functional-efficacy claim.** · **Method:** public metadata +
bounded ~4 MB byte-range sample only (CPU+network; **no GPU, no bulk download, no auth bypass**).
**Artifacts (committed, small):** `experiments/EXP-MICRONS-PILOT/probe_sample.sh`,
`.../size_distribution_summary.json`, `.../microns_synapse_size_sample.csv` (~37 KB, 500 real rows).

## 0. Scope and the question (bind to this)
Does per-synapse **structural** information — the MICrONS `size` (cleft/PSD voxel count) and within-neuron
size heterogeneity — carry **useful predictive information about connectivity variation that cell-type
identity alone does not**, *without* assuming it establishes functional strength? This is the **structural
analogue** of the reviewed SynPhys weight result (cell type + available predictors explain only ~7% of
measured *functional* efficacy). **Synapse size is anatomy, not efficacy.** A positive here is STRUCTURAL
predictive information only; OBRI's own worm/C. elegans results warn that count/structure underperforms
functional reconstruction. Anatomical measurements are kept strictly separate from functional efficacy
throughout.

## 1. Access · license · prior-art · duplication verdicts

### Access — token-free path CONFIRMED (verdict: GO, bounded; real within-neuron extract needs owner action)
| Route | What | Credential | Verified today |
|---|---|---|---|
| **BossDB open-data S3** `bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie/minnie65/synapse_graph/` | `synapses_pni_2.csv` (**51,020,159,848 B ≈ 51 GB**, `Accept-Ranges: bytes`); gz `cave_exports/v{1078,1181,1300}/…_filtered_view.csv.gz` (~20 GB); `v1300/connections_with_nuclei.csv.gz` (~3 GB) | **none (anonymous)** | **PROVEN** (HEAD 200; ~4.2 MB range read 200/partial) |
| **CAVE info API** `global.daf-apis.com/info/api/versions` | version list `[2]` | none | **PROVEN** 200 (public) |
| **CAVE datastack / materialize** `minnie65_public` (targeted per-neuron synapse queries, cell-type, coregistration) | small targeted results | **free CAVE token** (Google + accept ToU) | **PROVEN gated** — `…/materialize/api/v2/datastack/minnie65_public/versions` → **HTTP 302** to Google sign-in; this session has no token (recorded as soft blocker, **not bypassed**) |

**The binding access fact for a within-neuron analysis:** token-free, the only route to per-synapse `size`
is the whole 51 GB CSV (gz ~20 GB). It is **ordered by synapse id and unindexed by `root_id`**; S3-Select is
anonymous-denied (per prior ANAT01). So **targeted "synapses of neuron X"** requires either (a) a **free CAVE
token** (small query results — the right tool) or (b) **one full ~20–51 GB scan** (a bulk download, forbidden
here). Everything else (schema, population size distribution, feasibility) is reachable token-free and bounded.

### License — CC-BY-4.0 (verdict: permissive, attribution required; no NC clause)
MICrONS minnie65 is **CC-BY-4.0** (microns-explorer.org/terms-and-conditions), independently verified in OBRI
`docs/research/ANAT00_MICRONS_ACCESS.md` (2026-11-17). Reuse permitted **with attribution**; **no
non-commercial restriction**; no PII (mouse data). BossDB open-data redistribution is under the same terms.
Attribution owed to: MICrONS Consortium (*Nature* 640:435–447, 2025, doi:10.1038/s41586-025-08790-w). *Caveat
carried from ANAT00:* some downstream mirrors (e.g. DANDI 000402) leave the `license` field null — the
governing license is the MICrONS terms page, not the mirror metadata.

### Prior-art — what is known vs. novel (verdict: the *descriptive* fact is PUBLISHED; the *OBRI test* is the novel slice)
- **ALREADY PUBLISHED (do not re-derive as if new):** per-synapse size varies widely and is **right-skewed /
  ~log-normal**; our sample reproduces this (log-sd≈1.11). Within-neuron / within-connection size
  heterogeneity, "binary + analog" axon→multi-synapse variation, and size↔(contact-count, functional)
  correlation on average are established: MICrONS flagship (*Nature* 2025) and the Ding et al. wiring-rule
  paper (doi:10.1038/s41586-025-08840-3); Dorkenwald et al. 2022 (cortical pyramidal synapse size,
  binary+analog); Bartol/Kinney 2015 (hippocampal synapse-size precision); Santuy et al. (cortical PSD-size
  distributions); Song 2005 / Barbour 2007 (log-normal weights). So **"synapse sizes are heterogeneous and
  log-normal" is NOT novel** and must be cited, not claimed.
- **NOVEL slice (what OBRI would add):** a **held-out, leakage-safe variance-partition** asking *how much of a
  connection's structural size is predictable from cell-type identity vs. how much is irreducibly
  connection-specific* — the structural mirror of the SynPhys weight R²≈0.07 number — with a **pre-registered
  null and leave-neuron-out CV**, and the **structural≠functional gap as a first-class, quantified caveat**.
  Per the SynPhys novelty assessment (`docs/OBRI_SYNPHYS_NOVELTY_ASSESSMENT_2026-11-27.md`), this class of
  *held-out variance-partition* number is "PARTIALLY-NOVEL": a quantification of a known qualitative fact, not
  a new concept. Treat any result as **confirmatory-quantitative, not discovery.**

### Duplication — not a repeat of the prior scout / ANAT line; ORKB record staged (verdict: distinct + register)
- Prior OBRI MICrONS work is **distinct**: `MANYSYN_SCOUT_2026-11-27.md` (ranked MICrONS #1 for a structural
  within-neuron analysis but ran **no sample**); `ANAT00` (access recon for *coregistration/functional↔EM*);
  `ANAT01/02` (like-to-like **functional**-similarity wiring rule + anatomy→activity, which hit the exact
  "synapse table is 51 GB token-free / needs a token" wall). **None pulled the `size` column or characterized
  its distribution.** This doc is the first to do so and the first to specify the **structural
  variance-partition** experiment. No existing `*MICRONS*PILOT*` doc.
- **ORKB:** this cloud container cannot reach ORKB Postgres (:5432 on .20); MICrONS is **absent** from the
  committed `experiments/data_acquisition/datasets_to_register.json`. A `register_orkb`-style dataset record
  (`MICRONS:minnie65_synapse_graph`) is **appended to that file** this commit for idempotent upsert on .20 —
  a SOURCE record, not a scientific claim.

## 2. Small representative sample (bounded, token-free)
Bounded **HTTP byte-range read** of bytes `0–4,200,000` (~4.2 MB) of the 51 GB `synapses_pni_2.csv` →
**27,769 real synapse rows** parsed. **v117 layout (16 cols), last column = `size`:**
`id, valid, pre_x,pre_y,pre_z, pre_supervoxel, pre_pt_root_id, post_x,post_y,post_z, post_supervoxel,
post_pt_root_id, ctr_x,ctr_y,ctr_z, size`. Full stats: `size_distribution_summary.json`; a 500-row extract:
`microns_synapse_size_sample.csv`.

### Per-synapse `size` (cleft voxels @ 8×8×40 nm) — population sample (N=27,769)
| mean | median | sd | CV | skew | p1 | p5 | p25 | p50 | p75 | p95 | p99 | min | max | log-mean | log-sd | size=0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6837 | 4364 | 7174 | **1.05** | **+2.31** | 204 | 480 | 2208 | 4364 | 8856 | 21708 | 33688 | 160 | 76556 | 8.315 | **1.107** | 0 |

**Shape:** strongly right-skewed, heavy-tailed, **~log-normal** (log-sd≈1.11) — consistent with published
cortical PSD-size distributions. No zero-size rows (detections are size-thresholded). A single neuron's output
synapses are expected to span this same broad, multiplicative range.

### Within-neuron structure — the sampling limitation, shown empirically
In a **contiguous** byte-range slice the synapses are essentially **one per presynaptic neuron** (27,445
distinct `pre_pt_root_id`; **mean 1.01 syn/pre-neuron, max 5**; only 23 pre-neurons reach ≥3). Convergence is
visible on the postsynaptic side (max 19 synapses onto one `post_pt_root_id`). **This empirically proves** that
the file's id-ordering makes token-free *within-neuron* grouping impossible from any bounded read — you must
scan the whole file (or query with a token) to assemble the thousands-of-synapses-per-neuron that power the
real analysis. So this sample **establishes the population `size` distribution and schema (feasibility GO)**
but **cannot itself show within-neuron multimodality / target-type dependence** — that is exactly what the real
run measures.

## 3. Storage footprint estimate (real analysis)
- **Token route (recommended):** targeted CAVE query of output+input synapses for ~50 neurons ≈ 50 × ~5,000
  syn × ~6 numeric cols ≈ **1.5 M values ≈ <30 MB** raw → a few MB parquet. Trivially bounded; **no bulk pull.**
- **Token-free route:** requires **one full ~20 GB (gz) / 51 GB (raw) scan** to filter target `root_id`s; the
  *output* is still <30 MB, but the *transfer* is a bulk download → **owner escalation required** (see §5).
- Cell-type / soma / layer metadata for the target neurons: token-gated CAVE tables (nucleus/cell-type) or the
  token-free nucleus CSV (~11 MB, per ANAT00) → **<15 MB**. **Total analysis inputs: a few tens of MB** once a
  token (or one sanctioned scan) provides the per-neuron synapse rows.

## 4. Data-processing + evaluation plan (the real experiment)
**Unit / target.** Aggregate the 337 M `synapses_pni_2` rows to **directed connections** (pre_root → post_root).
Per connection: `n_syn` (contact count), `size` summary (sum, mean, max, CV of its member synapses). Join
**cell class / subclass, layer, soma xyz** from the nucleus/cell-type tables. **Structural target variables
(kept DISTINCT, never mapped to an exact weight):** (a) per-synapse `size`; (b) per-connection `size_sum` and
`n_syn`. Contact count and size are separate variables; neither is called "synaptic weight/efficacy."

**Core question (structural variance-partition — the SynPhys mirror).** How much of the variance in a
connection's structural size is explained by **cell-type identity** (pre-subclass × post-subclass) vs. how much
is **irreducibly connection-specific**? Report **R²(type)** and the residual, exactly paralleling the
functional R²≈0.07 — but labeled **structural**.

**Does structure add beyond identity?** Nested models at **equal fitting budget**: (1) global mean →
(2) +pre/post **cell-type** → (3) +**ADP/proximity** (soma distance proxy; true axon-dendrite proximity needs
skeletons = token/compute) → (4) +**within-neuron structural features** (the source neuron's own size
mean/CV/percentiles). The test is whether (4) beats (2)/(3) on **held-out neurons**.

**Leakage-safe CV.** **Leave-neuron-out** (group = presynaptic `root_id`; and a second split grouping on
postsynaptic `root_id`) so no neuron appears in both train and test — never leave-synapse-out (within-neuron
correlation would leak). Cluster-bootstrap CIs **over neurons**.

**Pre-registered null (declare before the token/scan run).** (i) **Label-permutation**: shuffle `size` within
each cell-type-pair stratum → destroys genuine within-neuron structure, preserves type-level means; the added
R² from step (4) must exceed this null's 95th percentile. (ii) **Degree/size-matched configuration null** on the
connectivity graph. A positive = step (4) CI clears **both** nulls under leave-neuron-out.

**Hard caveats baked in (first-class, not footnotes).**
- **Structural ≠ functional.** `size` is cleft voxel count (anatomy); it is **not** PSP/PSC amplitude. A positive
  is **structural predictive information**, explicitly **not** a functional-efficacy result, and **not** a proxy
  "answer" to the SynPhys measurement-budget question.
- **OBRI's own prior warns structure underperforms function** (worm/C. elegans count-based connectome ≠
  functional reconstruction). Frame any positive as "structure carries *some* connection-specific information
  beyond type," never "structure reconstructs the connection."
- **Snapshot / single animal / single volume** → no causal, no cross-session, no memory/upload claim. Evidence
  ceiling: `retrospective_biological_fit` → `held_out_biological_prediction` (held-out neurons), no higher.
- Detection-size thresholding and merge/split segmentation error inflate size variance → report on proofread
  subsets and as a sensitivity analysis.

## 5. Owner escalation (decisions beyond "bounded structural pilot")
1. **Within-neuron run needs either a free CAVE token or one ~20 GB scan.** The bounded pilot cannot assemble
   many-synapses-per-neuron token-free (empirically shown in §2). **Decision for the owner:** (a) register once
   for a **free MICrONS CAVE token** (preferred — keeps every transfer tiny, no bulk download), or (b) sanction
   **one bounded ~20 GB gz scan** on owner-side infra (not this container). Until one is chosen, the real
   within-neuron analysis is **GO on design, BLOCKED on data assembly.**
2. **Scientific framing is confirmatory, not novel discovery** (prior-art §1) — size log-normality is known;
   the deliverable is a *held-out structural variance-partition*. Confirm this is worth a run given it is
   PARTIALLY-NOVEL and structural-only.

## Sources
- MICrONS Consortium, *Functional connectomics spanning multiple areas of mouse visual cortex*, **Nature**
  640:435–447 (2025), doi:10.1038/s41586-025-08790-w. · Ding et al., *A general wiring rule…*, Nature (2025),
  doi:10.1038/s41586-025-08840-3. · Dorkenwald et al. 2022 (binary+analog synapse size). · Bartol et al. 2015,
  eLife (synaptic size precision). · MICrONS terms (CC-BY-4.0): microns-explorer.org/terms-and-conditions.
- OBRI internal: `experiments/data_acquisition/MANYSYN_SCOUT_2026-11-27.md`;
  `docs/research/ANAT00_MICRONS_ACCESS.md`; `docs/research/ANAT01_ANAT02_RESULTS.md`;
  `docs/OBRI_SYNPHYS_NOVELTY_ASSESSMENT_2026-11-27.md`;
  `experiments/data_acquisition/SYNPHYS_WITHINCELL_PROBE_2026-11-27.md`.

*Scope honored: CPU+network only; public metadata + one ~4.2 MB bounded byte-range sample; no GPU, no bulk
download, no auth bypass, no outreach/purchase/publication. Committed artifacts total < 60 KB.*

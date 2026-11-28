# MANY-SYNAPSES-PER-NEURON data scout (supervisor, 2026-11-27)

**Driving question.** Does an *openly accessible* dataset exist that provides MANY synapses per neuron with a per-synapse **strength / efficacy** measurement (or a defensible proxy), enough to *properly power* the within-neuron measurement-budget / correlation analysis that open Allen SynPhys was too sparse for? (Open SynPhys: only ~46 presynaptic cells reach ≥3 measured synapses; within-cell ICC=0.285 is underpowered.)

**Bottom line.** For **FUNCTIONAL synaptic efficacy** measured per connection, the open-data landscape remains genuinely limited — no open dataset provides many (≥10) *functionally-measured* synapses per single neuron. For a **STRUCTURAL proxy** (synapse size / connection synapse-count), two large, openly accessible connectomes (MICrONS, FlyWire) provide thousands of synapses per neuron and *do* support a properly-powered within-neuron distribution analysis — **but this answers a different question** and must not be conflated with functional efficacy (see caveat below).

---

## Functional vs. structural — the distinction that governs this scout

- **Functional efficacy** = physiologically measured postsynaptic response amplitude (e.g. PSP/PSC amplitude in paired patch-clamp). This is the quantity our SynPhys within-cell probe analyzed. It directly reflects release probability × quantal size × receptor density under physiological conditions.
- **Structural proxy** = EM synapse cleft/PSD size (MICrONS `size`) or number of synaptic contacts per connection (FlyWire/hemibrain connection weight). These correlate with efficacy *on average across populations* but (a) are a single static snapshot, (b) conflate anatomical contact area/count with physiological gain, and (c) have never been shown to predict *per-connection* functional amplitude in the datasets below. A powered within-neuron analysis on a structural proxy answers **"how variable is a neuron's output synapse *anatomy*?"**, NOT **"how much of functional efficacy is inferable from a few measurements?"** The mission's measurement-budget question is fundamentally about the *functional* quantity. A structural result is a legitimate, distinct secondary result — not a substitute.

---

## Ranked candidate table

| Rank | Dataset | Access (endpoint tried → result) | Strength measure | Synapses/neuron | Verdict for *powered within-neuron efficacy* |
|---|---|---|---|---|---|
| 1 | **MICrONS minnie65** (cortical mm³) | CAVE `global.daf-apis.com/info/api/versions` → **HTTP 200**; synapse table `synapses_pni_2` (337 M synapses); free token or token-free archive "CAVE materialization v1718" / Zenodo static repos | **Structural proxy**: per-synapse `size` = cleft-segmentation voxel count (4×4×40 nm), correlates with (≠) synaptic surface area | **Thousands** per neuron (full output tree reconstructed) | **DOES (structural only).** Powered for a within-neuron *size-distribution* analysis. **DOES NOT** address functional efficacy. |
| 2 | **FlyWire FAFB** (whole adult fly brain) | Codex `codex.flywire.ai` → **HTTP 200**; `connections.parquet` (474 MB, 15,091,983 directed pairs ≥1 syn); CC-BY-4.0; open download | **Structural proxy**: synapse **count** per connection (connection weight) | Many partners/neuron; whole-brain | **DOES (structural only).** Powered for within-neuron weight-distribution. Count-proxy weaker than size; **NOT** functional. Note: prior OBRI C. elegans/worm work already found count-based connectome ≠ functional reconstruction. |
| 3 | **Janelia hemibrain** (fly central brain) | neuprint (open, CC-BY); synaptic-weight = contact count | Structural proxy (synapse count) | Many partners/neuron | **DOES (structural only).** Same class as FlyWire; redundant for this question. |
| 4 | **Allen SynPhys — FULL release** (175 GB) | `api.brain-map.org` well-known-file → **HTTP 200** (73 MB index); full DB documented | **Functional** (PSP amplitude) — the right quantity | **Same sparse per-cell counts as medium** | **DOES NOT.** The full/medium/small DBs differ only in inclusion of raw **time-series** (full adds short traces near stimulation); they contain the **same set of recorded connections**. No gain in synapses-per-cell. Our ≥3-synapse sparsity (~46 cells) is the ceiling. |
| 5 | **Patch-seq corpora** (Allen etc.) | known structure | Ephys + transcriptomics + morphology; connectivity typically **single-cell, not paired** | ~0 measured partners/cell | **DOES NOT.** No multi-partner functional connectivity. |
| 6 | Paired EM+physiology co-registered (fish, worm) | prior OBRI probes | Functional, but few partners/cell & small n | Sparse | **DOES NOT** (for *many*-synapse powering); already explored in CAUSAL-TWIN/digital-worm lines. |

---

## Honest verdicts

- **Functional efficacy, many synapses per single neuron, open access: no such dataset found.** Allen SynPhys is the frontier open functional-paired corpus, and its *full* 175 GB release does **not** add connections (only raw traces) — so it cannot relieve the per-cell sparsity. This **reconfirms** (does not merely re-assert) that the measured-functional-physiology frontier is genuinely data-limited for the within-neuron measurement-budget question, consistent with the SynPhys within-cell probe and the broader F-series measurement-wall findings.
- **Structural proxy, many synapses per neuron, open access: YES — MICrONS and FlyWire.** Both are openly reachable (verified HTTP 200) and provide thousands of synapses/neuron with a per-synapse structural measure. They enable a *distinct, well-powered* within-neuron **structural-heterogeneity** analysis (how variable is one neuron's output-synapse size/count distribution?). They do **not** answer the functional measurement-budget question, and OBRI's own worm/C. elegans results caution that count-based structure underperforms functional reconstruction.

## Top recommendation

1. **If the goal stays strictly functional** (measurement-budget for *efficacy*): **no new acquisition is warranted** — the open landscape is exhausted for *many-per-neuron functional* efficacy. Record this as a well-supported negative; escalate only via owner-side/licensed paired-recording corpora if a real acquisition is sanctioned.
2. **If a distinct structural sub-question is in scope** (worth ~1 bounded acquisition): **MICrONS minnie65 `synapses_pni_2` `size` column** is the single best target — largest n, genuine per-synapse metric (not just count), token-free archive available. Frame it explicitly as a **structural within-neuron heterogeneity** analysis, reporting the structural-vs-functional gap as a first-class caveat, never as a proxy "answer" to the efficacy question.

**Access methods actually probed:** Allen well-known-file download index (HTTP 200); CAVE global info API (HTTP 200, versions `[2]`); FlyWire Codex (HTTP 200). No auth was bypassed; no bulk data downloaded.

---
*Scope: CPU+network scout, no GPU, no bulk download, no data committed. Candidate access verified via public API probes + portal metadata on 2026-11-27.*

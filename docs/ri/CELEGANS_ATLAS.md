# C. elegans Whole-Nervous-System Reconstruction — Literature & Software Atlas (D2)

**Scope:** Verified core for the OBRI worm flagship (PRD `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md`, workstreams RI-1 broad discovery + RI-2 P1/P2/P3/P4 + RI-3 feed-in). This is a **quality-over-count verified core**, not an exhaustive survey. A sibling agent is deep-reviewing the Randi atlas + Creamer bridging model for the SNSR-02 prior-art gate; this atlas **catalogs** them and locates siblings/reuse.
**Author:** OBRI Scientific Discovery & Dataset-Verification agent · **Access date for all web checks:** 2026-11-22.
**DO NOT COMMIT** (director commits). Status not committed.

## Verification method & honesty rules
- Every consequential item carries a persistent ID (DOI / PMID / PMCID / repo URL / DANDI id) **verified this pass from a primary source** (Crossref REST, NCBI eutils, Europe PMC REST, DANDI REST API, GitHub REST API), unless explicitly marked *described (not re-verified this pass)*.
- Evidence tiers: **[PR]** peer-reviewed · **[PP]** preprint (not peer-reviewed) · **[SW]** software repo · **[DS]** dataset/portal · **[PRIOR-OBRI]** verified in a prior OBRI experiment doc, cited here.
- Availability tiers: **described** (publicly described) · **downloadable** (publicly fetchable) · **locally-verified** (we streamed/fetched + opened it in a prior OBRI pass).
- No fabricated papers, metrics, repo states, or novelty scores. Counts are quoted from the source; where a source did not state a number this pass it is marked *not verified this pass*.
- **Many-animals corpus ≠ a complete single-animal recording** — flagged per dataset.

---

## 1. Connectome-constrained / functional reconstruction models (the SNSR-relevant family)

### 1.1 [PR] Randi / Leifer signal-propagation atlas (2023) — the SNSR-01/02 data source
- **Randi F, Sharma A, Dvali S, Leifer AM.** "Neural signal propagation atlas of *Caenorhabditis elegans*." **Nature 623(7986):406–414 (2023).** DOI **10.1038/s41586-023-06683-4**. [verified: Crossref]
- **Content:** systematic single-neuron optogenetic stimulation + whole-brain calcium imaging with NeuroPAL identity, yielding a measured **signal-propagation / functional-connectivity atlas** (headline ~23,433 stimulated→responding identified neuron *pairs*). Shows anatomy (wiring) only **weakly** predicts the measured functional responses; extrasynaptic signaling helps close the gap.
- **= DANDI 001075** (see registry). **[PRIOR-OBRI]** `docs/research/CELEGANS00_QUAL.md` — we have **locally-verified** access (bounded streaming reads; both stim and response neuron identities resolvable per trial). SNSR-01 already beats a stimulus-only baseline on withheld identities (small, first-hop-concentrated positive — `OBRI_DIRECTOR_DECISION_2026-11-22_SNSR_PRIMARY.md`).

### 1.2 [PP] Creamer / Leifer / Pillow — "Bridging the gap" (THE critical prior-art item, and it is a PREPRINT)
- **Creamer MS, Leifer AM, Pillow JW.** "Bridging the gap between the connectome and whole-brain activity in *C. elegans*." **bioRxiv preprint**, DOI **10.1101/2024.09.22.614271**, **PMID 41040343 / PMCID PMC12485687**, version dated **2025-09-26**. [verified: NCBI eutils esummary — journal field = "bioRxiv (the preprint server for biology)"]
- **CORRECTION / flag for the gate:** the PRD lists this as the "2025 bridging model." The identifier **PMID 41040343 / PMC12485687 resolves to the bioRxiv PREPRINT, not a peer-reviewed journal article.** It must be cited as **[PP] not peer-reviewed** in the SNSR-02 prior-art gate. If a peer-reviewed version has since appeared it was **not found this pass** — the deep-review sibling should confirm before the gate treats it as a published baseline.
- **Why it gates SNSR-02:** it is a connectome-constrained dynamical model explicitly aimed at predicting neural interactions **including multi-hop propagation** — the same beyond-first-hop target as SNSR-02. REPRODUCE-FIRST / MODIFY is the likely correct gate posture; do not run SNSR-02 as "novel multi-hop" until this is read in full.

### 1.3 [PR] Citation-trace siblings (connectome-dynamics / global dynamics)
- **Yan G, Vértes PE, Towlson EK, Chew YL, Walker DS, Schafer WR, Barabási A-L.** "Network control principles predict neuron function in the *C. elegans* connectome." **Nature 550:519–523 (2017).** DOI **10.1038/nature24056**. [verified: Crossref] — control-theoretic structure→function prediction on the wiring diagram; a classic connectome-constrained-function baseline to beat/contextualize.
- **Kato S, Kaplan HS, Schrödel T, Skora S, Lindsay TH, Yemini E, Lockery S, Zimmer M.** "Global Brain Dynamics Embed the Motor Command Sequence of *Caenorhabditis elegans*." **Cell 163(3):656–669 (2015).** DOI **10.1016/j.cell.2015.09.034**. [verified: Crossref] — low-dimensional whole-brain dynamics; the reference point for "brain-state" manifolds that any dynamical reconstruction must reproduce.
- *Not exhaustively traced this pass:* further dynamical-model siblings (e.g. neural-interactome / eigenmode / RNN-of-connectome lines) remain for a targeted second pass — flagged, not fabricated.

---

## 2. Extrasynaptic / neuropeptide signaling (RI-2 P3)

### 2.1 [PR] The neuropeptidergic connectome
- **Ripoll-Sánchez L, Watteyne J, Sun H, Fernandez R, Taylor SR, Weinreb A, Bentley BL, Hammarlund M, Miller DM, Hobert O, Beets I, Vértes PE, Schafer WR.** "The neuropeptidergic connectome of *C. elegans*." **Neuron 111:3570–3589.e5 (2023).** DOI **10.1016/j.neuron.2023.09.043**, **PMID 37935195 / PMCID PMC7615469**. [verified: Crossref + Europe PMC]
- **Experimentally-supported vs computationally-inferred (from the verified abstract):** the network is built by *"integrating single-cell anatomical and gene-expression datasets with **biochemical analysis of receptor–ligand interactions**."* So the **ligand→receptor pairings are experimentally/biochemically grounded** (deorphanized GPCR–peptide biochemistry) and the **neuron-level expression** is measured (CeNGEN); the **edges between specific neurons are computationally inferred** from co-expression of a cognate ligand+receptor plus a diffusion/range assumption. It is explicitly a **"draft"** connectome.
- **Does it add connections conventional connectome models miss? YES.** The abstract reports the neuropeptide network has **"high connection density, extended signaling cascades, autocrine foci, and a decentralized topology"** with a large interconnected core — a wireless signaling layer absent from the synaptic/gap-junction wiring diagram. This directly motivates OBRI treating chemical/neuropeptide signaling as a distinct reconstruction layer (RI-5 layer 3), and is consistent with the Randi atlas finding that anatomy alone underpredicts function.
- *Not verified this pass:* the exact count of biochemically-determined peptide–GPCR pairs (companion deorphanization work, Beets et al.) — stated in the paper but not re-verified here; do not cite a number without checking.

---

## 3. Virtual-worm simulation frameworks (RI-2 P4) — reuse assessment, build nothing

All repo fields **verified via GitHub REST API on 2026-11-22**. "Last push" = `pushed_at`.

| Framework | Repo | Lang | License | Last push | Stars | Archived | Reuse signal |
|---|---|---|---|---|---|---|---|
| **OpenWorm** (umbrella stack) | `github.com/openworm/OpenWorm` | Python | MIT | 2026-11-18 | 3082 | no | **Actively maintained**; umbrella Dockerfile + project issues. Integration hub, not a single model. |
| **c302** (neural network model generator) | `github.com/openworm/c302` | Python | MIT | 2026-10-23 | 164 | no | **Active.** Generates multiscale NeuroML network models of the 302-neuron system; parameterizable cell/synapse models. **Top reuse candidate** for an anatomy+electrophysiology scaffold. |
| **Sibernetic** (body/fluid mechanics) | `github.com/openworm/sibernetic` | C/C++/OpenCL | NOASSERTION (license not SPDX-tagged) | 2026-11-18 | 391 | no | **Active.** PCISPH soft-body + fluid for locomotion/neuromechanics closed loop. Heavier dep (OpenCL); body+environment layer. |
| **ConnectomeToolbox** (`cect` on PyPI) | `github.com/openworm/ConnectomeToolbox` | Python | MIT | 2026-09-29 | 9 | no | **Active, small.** Readers for published connectomes incl. `Cook2019HermReader` and a `Randi_2023` reader → direct **structure↔function alignment** in one API. **[PRIOR-OBRI]** already used (`CELEGANS00_QUAL.md`). **Top reuse candidate** for the anatomy layer. |
| **BAAIWorm** (integrative brain+body+env, Nat Comp Sci 2024) | `github.com/Jessie940611/BAAIWorm` | Jupyter Notebook | Apache-2.0 | 2026-06-09 | 114 | no (created 2024-03-23) | Biophysically-detailed 302-neuron net + lifelike body in 3D env; paper **Zhao et al., Nature Computational Science 4:978–990 (2024)**, DOI **10.1038/s43588-024-00738-w** [verified: Crossref]. Research-grade code (notebooks), lighter maintenance than OpenWorm core. Closest published **whole-brain+body+environment** integration to OBRI's RI-5 ambition — study its assumptions before any replacement. |

**Biological-assumption caveats (all four model frameworks):**
- c302 / OpenWorm / BAAIWorm wire from a **generic reference connectome** (Cook 2019 / White 1986), **not the imaged animal** — across-individual anatomy substitution (same honesty boundary OBRI already enforces in `CELEGANS00_QUAL.md`).
- Cell/synapse biophysical parameters are **largely hand-tuned / literature-priored**, not fit to the Randi functional atlas → these sims are **mechanistic demonstrations, not validated predictors** of held-out neural responses. None is reported to pass a beyond-first-hop held-out causal-response test. That gap is exactly OBRI's SNSR question.
- Reuse feasibility: ConnectomeToolbox (`cect`) and c302 are pip-installable, MIT, pure-Python → **low-friction reuse now**. Sibernetic (OpenCL) and the full OpenWorm Docker stack are heavier. BAAIWorm is reusable as a reference implementation but is notebook-structured.

---

## 4. Identity / transcriptome / anatomy foundations (feed the registry)

- **[PR] NeuroPAL** — Yemini E, Lin A, Nejatbakhsh A, Varol E, Sun R, Mena GE, Samuel ADT, Paninski L, Venkatachalam V, Hobert O. "NeuroPAL: A Multicolor Atlas for Whole-Brain Neuronal Identification in *C. elegans*." **Cell 184(1):272–288.e11 (2021).** DOI **10.1016/j.cell.2020.12.012**. [verified: Crossref] — the deterministic multicolor landmark strain enabling **per-neuron identity** in both DANDI 001075 and 000776.
- **[PR] CeNGEN** — Taylor SR, Santpere G, Weinreb A, Barrett A, Reilly MB, Xu C, Varol E, Oikonomou P, Glenwinkel L, McWhirter R, … Miller DM. "Molecular topography of an entire nervous system." **Cell 184:4329–4347.e23 (2021).** DOI **10.1016/j.cell.2021.06.023**. [verified: Crossref] — single-neuron-resolution gene-expression atlas; the **expression substrate** the neuropeptide connectome is built on.
- **[PR] Anatomical connectomes:**
  - Cook SJ, Jarrell TA, Brittin CA, … Emmons SW. "Whole-animal connectomes of both *C. elegans* sexes." **Nature 571:63–71 (2019).** DOI **10.1038/s41586-019-1352-7**. [verified: Crossref] — the reference chemical+gap-junction wiring diagram (both sexes). **[PRIOR-OBRI]** adjacency `.xlsx` downloadable (HTTP 200, 4.19 MB, wormwiring.org, verified in `CELEGANS00_QUAL.md`).
  - Witvliet D, Mulcahy B, Mitchell JK, … Zhen M. "Connectomes across development reveal principles of brain maturation." **Nature 596:257–261 (2021).** DOI **10.1038/s41586-021-03778-8**. [verified: Crossref] — 8 isogenic connectomes across larval development; relevant to connectome-variability / individual-vs-reference substitution.

---

## 5. Evidence-tiered bottom line (what the field already knows → OBRI should act on)
1. **Anatomy under-predicts function** (Randi 2023, replicated framing in Yan 2017 control analysis) — a wiring diagram alone is insufficient; a **wireless neuropeptide layer with high connection density** (Ripoll-Sánchez 2023) is a first-class part of the circuit. OBRI's reconstruction must represent extrasynaptic signaling as a distinct, evidence-constrained layer, not a correction term.
2. **A connectome-constrained dynamical model aimed at multi-hop prediction already exists as a preprint** (Creamer/Leifer/Pillow 2025, bioRxiv — *not peer-reviewed*). SNSR-02's "beyond-first-hop" novelty claim is **at risk of duplication**; the correct gate posture is REPRODUCE-FIRST that baseline, then test what remains unknown.
3. **Mature, reusable, permissively-licensed software exists** — don't rebuild the anatomy/scaffold layers. `cect`/ConnectomeToolbox + c302 (both MIT, active) give connectome readers with a built-in Randi_2023 alignment; BAAIWorm (Apache-2.0) is the closest published brain+body+env integration.

## 6. Gaps / not-done-this-pass (honest)
- Peer-reviewed status of the Creamer bridging model: **confirmed preprint only this pass** — recheck for a journal version.
- Exact biochemically-determined peptide–GPCR pair count: in-paper but **not re-verified**.
- Second-pass citation tracing of additional dynamical-model siblings (neural-interactome / eigenmode / connectome-RNN lines): **not done** — flagged, not fabricated.
- WormBase release identifier: **WebFetch blocked (HTTP 403, bot protection)** — host exists, release number not captured this pass.

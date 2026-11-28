# B1 — Discriminating-Measurement FEASIBILITY VERIFICATION (gap-filling addendum)

**Date:** 2026-11-23 · **Author:** OBRI Research-Intelligence agent (CPU/web; verification only) ·
**Governing directive:** owner B1 targeted-verification pass (continue from `B1_ACQUISITION_PLAN.md`). ·
**Status:** targeted primary-source verification only. **DO NOT COMMIT (director commits). NO outreach, NO purchase, NO correspondence, NO experiment, NO bulk download.**

**What this is.** A narrow, non-duplicative addendum that fills the specific *feasibility* gaps flagged — but not verified — in `MODEL_DISCRIMINATION_MAP.md` (flag **M-3**) and `B1_ACQUISITION_PLAN.md §1.3/§2`: namely, **has the silencing arm of the causal-2-hop dissection actually been demonstrated**, and **is the stGtACR2 chloride-reversal caveat real and resolvable**. It does **not** re-summarize the registry papers (Randi, Creamer, Ripoll-Sánchez, SynPhys, MICrONS, Nandi) already carried there; it **adds verified facts** about demonstrated capability, newly-available data, and alternative producers. Every consequential claim carries a primary DOI/PMID; preprints are flagged; "not demonstrated / nothing new" is a valid honest entry. Access date **2026-11-23**; lit hosts (PubMed/PMC/Crossref/bioRxiv/journal) reachable.

**Honesty frame (carried).** `[MEASURED] ≠ [INFERRED] ≠ [IN-SILICO]`; *demonstrated-in-worm* ≠ *demonstrated-at-single-neuron-whole-brain-scale*; a resolvable caveat ≠ a solved integration. This pass reports **capability status**, not permission to run anything.

---

## 1. Headline verdicts (the three required answers)

1. **Silencing-capability verdict (the hard pre-condition):** **Single-neuron-TARGETED optogenetic silencing with whole-brain readout in *C. elegans* is NOT-DEMONSTRATED in the published literature.** The Randi/Leifer-class rig is demonstrated for single-neuron **STIMULATION (activation)** + whole-brain calcium only (Randi 2023, `10.1038/s41586-023-06683-4`). Neuronal *silencing* in worm **is** demonstrated — robustly — but only via **genetic/cell-type expression** of an inhibitory actuator (HisCl1, GtACR, or KCR) read out by **behavior or local calcium**, never by single-neuron optical targeting at whole-brain scale. So the causal-2-hop silencing arm is a genuine **new integration**, not an off-the-shelf capability.
2. **The stGtACR2 chloride-reversal caveat is REAL, has a PRIMARY SOURCE, and is now DE-RISKED by an opsin swap.** The sign-ambiguity (Cl⁻-conducting "inhibitory" opsins can *depolarize*, esp. at axon/terminal compartments where E_Cl is depolarized) is established by **Mahn et al. 2016, Nat Neurosci, `10.1038/nn.4266`, PMID 26950004** (peer-reviewed). It is **resolvable**: **potassium-selective channelrhodopsins (KCR/WiChR)** hyperpolarize regardless of intracellular [Cl⁻] and are **two-photon compatible** (Vierock 2022 `10.1126/sciadv.add7729`; Ott 2024 `10.1038/s41467-024-47203-w`), and KCRs are **validated as silencers in C. elegans** (Ott 2024). This removes the *biophysics* blocker behind flag M-3 — but see the condition-dependent worm caveat (row S4) and the un-closed integration gap (verdict 1).
3. **Newly-accessible discriminating dataset:** **NONE found** for C. elegans (same-animal perturbation+silencing, co-registered measured synaptic+extrasynaptic strengths, or paired connectome+conductance). All 2024–2026 worm whole-brain releases scanned are **observational activity** (non-discriminating). The one genuinely new mammalian release — **mouse multi-area functional connectomics, Nature 2025 `10.1038/s41586-025-08790-w`** — is MICrONS-class (EM-*predicted* weights, no causal silencing), i.e. the **same limitation already in `D6`**, not a new discriminator. **Honest "nothing new accessible."**

**Net effect on the B1 causal-2-hop plan:** feasibility **improves and sharpens, does not drop.** The plan's "adds a not-yet-demonstrated silencing arm" (B1 §1.3) **remains true**, but the risk is now **lower and more specific**: (a) the opsin-biophysics caveat (M-3) has a published solution — swap **stGtACR2 → WiChR/KCR**; (b) the two component capabilities exist separately in demonstrated, peer-reviewed form — 2-photon single-neuron optical targeting (Randi 2023) and worm-validated K⁺-selective silencing (Ott 2024) — so the pilot's true novelty is their **integration** (targeted inhibitory opsin + whole-brain imaging), an engineering/pilot risk on demonstrated parts, **not** an unsolved biophysics problem. This strengthens the "HIGH feasibility" claim in B1 §1.2 row 1 while keeping it honestly pilot-gated.

---

## 2. Discriminating-measurement feasibility table (verified this pass)

| Measurement (discriminator) | Demonstrated-feasibility status | Primary source(s) — DOI/PMID · PR/preprint | Newly-accessible dataset? |
|---|---|---|---|
| **Single-neuron STIMULATION + whole-brain calcium** (the base rig) | **DEMONSTRATED** | Randi/Leifer 2023, Nature, `10.1038/s41586-023-06683-4` (~23,433 head neuron pairs; 2-photon single-cell activation + spinning-disk whole-brain GCaMP + NeuroPAL) · **PR** | DANDI:001075 (already in registry) |
| **Single-neuron-TARGETED optical SILENCING + whole-brain readout** (the causal-2-hop silencing arm) | **NOT-DEMONSTRATED** (no published instance; rig above is activation-only) | — (absence verified via Randi 2023 scope + capability searches this pass) | none |
| **Cell-type/genetic SILENCING + functional readout** (worm, any opsin) | **DEMONSTRATED** (genetic promoter + bath/widefield; behavior / local Ca / ephys) | HisCl1: Pokala, Liu, Gordus & Bargmann 2014, PNAS, `10.1073/pnas.1400615111`, PMID 24550306 (titratable; verified by Ca imaging + ephys + behavior; "easily combined with optogenetics") · **PR**. GtACR in worm: Sci Rep 2019, `10.1038/s41598-019-44308-x` (potent, freely-moving) · **PR** | n/a (method, not dataset) |
| **GtACR Cl⁻-reversal / sign-ambiguity concern** | **CONFIRMED real, with primary source** | Mahn et al. 2016, Nat Neurosci 19:554–556, `10.1038/nn.4266`, PMID 26950004 (Cl⁻ depolarization / increased release at terminals) · **PR**. Worm-specific condition-dependence (even K⁺-selective): bioRxiv `2024.06.14.599090` · **PREPRINT** | n/a |
| **K⁺-selective silencing (de-risking opsin swap)** — avoids Cl⁻ ambiguity, 2P-compatible | **DEMONSTRATED in C. elegans (genetic/pan-neuronal), and 2P-capable** | Ott et al. 2024, Nat Commun, `10.1038/s41467-024-47203-w`, PMID 38658537 (KCR1/KCR2/WiChR silence worm neurons; behavioral readout; **pan-neuronal, no single-neuron targeting, no whole-brain imaging**) · **PR**. WiChR 1P/2P inhibition: Vierock 2022, Sci Adv, `10.1126/sciadv.add7729` · **PR** | n/a (tools) |
| **All-optical bidirectional control + VOLTAGE readout** (silencing-capable alternative; conductance-timing arm) | **DEMONSTRATED in worm, single-target / closed-loop (not whole-brain)** | All-optical closed-loop voltage clamp, Nat Commun 2023, `10.1038/s41467-023-37622-6` (bidirectional Vm steering incl. hyperpolarization + QuasAr voltage imaging) · **PR**; Cohen-lab Optopatch lineage (carried, B1 §3) | n/a |
| **Conductance voltage-clamp (identifiability discriminator, Pair b)** | **DEMONSTRATED method (worm patch) — but sparse, invasive, owner-gated** | Goodman/Lockery whole-cell patch of identified worm neurons (WormBook, carried B1 §3). No open worm VC dataset of the required kind exists | none new |
| **Co-registered MEASURED synaptic + extrasynaptic connection strengths** | **NOT-DEMONSTRATED (does not exist in any species)** — unchanged | carried: D4 #9; Ripoll-Sánchez 2023 `10.1016/j.neuron.2023.09.043` is inferred edges / measured vocabulary only | none new |

---

## 3. Task-2 scan — newly-available datasets (2024–2026), post-dating the completed review

**Result: no new DISCRIMINATING dataset became publicly accessible.** Scanned and excluded (all **observational activity**, no perturbation+silencing / no measured co-registered strengths):

| Checked (2024–2026) | What it is | Why it does NOT discriminate |
|---|---|---|
| DANDI:000692, DANDI:000541 | whole-brain GCaMP + NeuroPAL (spontaneous / chip) | observational activity; no targeted perturbation, no silencing |
| Unified community corpus — Cell Rep Methods 2024, `S2667-2375(24)00354-0` (bioRxiv `2024.04.28.591397`) | harmonized multi-lab whole-brain + neuron-ID corpus | aggregation of observational sets; adds ID robustness, not a discriminator |
| WormID-Benchmark — bioRxiv `2025.01.06.631621` · **PREPRINT** | benchmark for whole-brain neural-dynamics extraction | benchmark/tooling over existing observational data |
| **Mouse multi-area functional connectomics — Nature 2025, `10.1038/s41586-025-08790-w`** (pub 2025-04-09) | MICrONS-class co-registered EM + functional, >200k cells, ~0.5B synapses · **PR** | **mammalian, EM-*predicted* weights, no causal silencing dissection** — same limitation class as MICrONS already in `D6`; not a new measured/causal discriminator |

(Observational-only finding is consistent with `MODEL_DISCRIMINATION_MAP.md §3c`, which reached the same "nothing new lifts the block" conclusion for the plasticity-weight / extrasynaptic-function gaps; this pass extends that check forward to 2026-11 and to the silencing-capability axis.)

---

## 4. Task-3 — alternative producers/platforms (FLAG-ONLY, owner-gated; public method lineages, no relationship implied)

- **Randi/Leifer (Princeton)** — the **only** demonstrated single-neuron-stim + whole-brain-readout producer; would host the silencing-arm integration (activation already shown; silencing arm = the new capability).
- **Cohen (Harvard), and the all-optical closed-loop-VC lineage (`10.1038/s41467-023-37622-6`)** — a **silencing-capable, voltage-readout** all-optical route in worm (bidirectional Vm control + QuasAr). Complements the Leifer calcium rig with voltage timing; single-target / closed-loop, **not** whole-brain today.
- **Goodman (Stanford)** — whole-cell patch of identified worm neurons = the **conductance voltage-clamp** (Pair-b) producer; invasive, sparse, owner-gated.
- **Opsin-tool lineages (flag as tools, not circuit-data producers):** Govorunova/Spudich & Hegemann/Vierock (KCR/WiChR); Ott et al. 2024 (worm KCR validation) — the **de-risking opsin swap** source for M-3.

No producer besides Randi/Leifer has published the *integrated* causal-2-hop (targeted stim + targeted silencing + whole-brain readout) capability; the pieces are distributed across the lineages above. **No outreach performed or implied.**

---

## 5. Provenance / honesty footer

Verification only. **No experiment, no model run, no bulk download, no outreach, no correspondence, no purchase, no git commit (director commits this .md).** Primary-source checks, access **2026-11-23**: Randi/Leifer 2023 `10.1038/s41586-023-06683-4` (**PR**); Mahn 2016 `10.1038/nn.4266`, PMID 26950004 (**PR**); Pokala/Bargmann 2014 `10.1073/pnas.1400615111`, PMID 24550306 (**PR**); GtACR-in-worm Sci Rep 2019 `10.1038/s41598-019-44308-x` (**PR**); Ott 2024 `10.1038/s41467-024-47203-w`, PMID 38658537 (**PR**, bioRxiv `2024.01.14.575538`); Vierock 2022 `10.1126/sciadv.add7729` (**PR**); worm K⁺-ChR condition-dependence bioRxiv `2024.06.14.599090` (**PREPRINT**); all-optical closed-loop VC `10.1038/s41467-023-37622-6` (**PR**); mouse multi-area functional connectomics `10.1038/s41586-025-08790-w` (**PR**); unified corpus `S2667-2375(24)00354-0` (**PR**) + WormID-Benchmark bioRxiv `2025.01.06.631621` (**PREPRINT**). **Demonstrated-in-worm ≠ demonstrated-at-single-neuron-whole-brain-scale; a resolvable caveat ≠ a closed integration gap.** The causal-2-hop silencing arm remains a NEW, pilot-gated capability — now with its opsin-biophysics risk (M-3) retired by a published K⁺-selective route, and its remaining risk localized to integrating two individually-demonstrated capabilities.

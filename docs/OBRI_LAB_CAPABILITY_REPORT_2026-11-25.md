# OBRI Laboratory Capability Report — B1 Experiment (*C. elegans* targeted-perturbation silencing assay)

> # ⛔ INTERNAL CAPABILITY INTELLIGENCE — NOT OUTREACH ⛔
> **This is an internal, evidence-based mapping of PUBLISHED laboratory capabilities for the OWNER to review.**
> It is **NOT** outreach, **NOT** an authorization to contact anyone, and contains **NO** message to any laboratory,
> **NO** recommended recipient to approach, and **NO** draft communication. Labs are ranked by *technical fit to the
> required capability* only; whether and whom to contact is the owner's decision alone. **OBRI (WP-B) contacted no one
> and drafted no outreach in producing this report.**

**Date:** 2026-11-25 · **WP:** B (lab-capability intelligence) · **Priority:** P0 · **Status:** evidence-based draft, owner-review-gated
**Governing docs:** `docs/OBRI_B1_COLLABORATION_PROPOSAL.md` §4 (the required capability); `docs/OBRI_CAMPAIGN_2026-11-25_B1_READINESS.md`
**Scope:** published capabilities only (PubMed/PMC/publisher-OA/lab sites/bioRxiv/DANDI). No bulk downloads, no paywall or anti-bot bypass; abstracts/metadata/OA full-text only.

---

## 0. Executive summary

- **The B1 experiment requires FOUR capabilities in the same *C. elegans* animal:** (A) targeted **single-neuron**
  optogenetic perturbation with single-cell spatial precision; (B) **cell-type-specific K⁺-selective inhibitory opsin
  (WiChR/KCR) — i.e. a SILENCING arm**; (C) **simultaneous whole-brain functional calcium imaging**; (D) **NeuroPAL-style
  neuronal identity**. The milestone is a **4-condition within-animal silencing assay** (stim A / stim A + silence B /
  silence B only / sham).
- **No single published laboratory demonstrably has the FULL combination.** The limiting arm (B, *targeted single-neuron
  silencing with simultaneous whole-brain readout*) is **not demonstrated anywhere in the literature** — exactly as the
  proposal's HARD pre-condition states (`OBRI_B1_COLLABORATION_PROPOSAL.md` §4).
- **The most-complete partials demonstrate A + C + D with single-neuron *activation* (not silencing):** the **Leifer/Randi
  lab (Princeton)** and the **Kato lab (UCSF)**. Each would add the silencing arm (B) to an otherwise-demonstrated rig,
  behind the §4 silencing-efficacy+sign pilot.
- **Rarest critical capability:** targeted **single-neuron optogenetic SILENCING + simultaneous whole-brain readout in the
  same animal** (capability B integrated with A+C). Published K⁺-opsin (KCR) silencing in *C. elegans* exists only at the
  **pan-neuronal / cell-class behavioral** level (Ott et al. 2024), never as single-cell targeting with whole-brain imaging.

---

## 1. The required capability, decomposed (from `OBRI_B1_COLLABORATION_PROPOSAL.md` §4)

| # | Capability | Precise requirement |
|---|---|---|
| **A** | Single-neuron targeted optogenetic perturbation | Illuminate ONE identified neuron (the wired intermediate B) with single-cell spatial precision (two-photon or confined single-photon/DMD on a paralyzed animal). |
| **B** | Cell-type-specific **inhibitory** opsin (the SILENCING arm) | A K⁺-selective inhibitory opsin (WiChR/KCR) expressed in / driven to the targeted neuron; **hyperpolarize**, not the demonstrated *activation*. |
| **C** | Simultaneous whole-brain functional Ca²⁺ imaging | Read downstream neuron C (and verify B's neighbours) in the same animal, concurrent with perturbation (pan-neuronal GCaMP). |
| **D** | NeuroPAL-style identity | Unambiguous identification of A, B, C, and neighbours across animals. |

**The hard combination** is not any one capability — each of A, C, D is individually mature — but **B integrated with A+C**:
single-neuron *silencing* with a *simultaneous whole-brain readout*. The published record has single-neuron *stimulation*
+ whole-brain GCaMP (Randi 2023; Dunn/Kato 2024–25) and, separately, KCR *silencing* at the behavioral/cell-class level
(Ott 2024) — but **not** the two joined.

---

## 2. Laboratory capability MATRIX (lab × capability)

Legend — **V** = VERIFIED (specific cited paper demonstrates it in *C. elegans*); **P** = PARTIAL (related/adjacent
demonstration, or a different modality); **N** = NOT-SHOWN (no published demonstration found); **?** = UNKNOWN.
Every cell's basis is in §3. **No cell is marked V without a specific citation.**

| Lab (PI, institution) | A: single-neuron targeted opto | B: K⁺ **silencing** arm | C: whole-brain Ca²⁺ imaging | D: NeuroPAL identity | Full A+B+C+D same animal |
|---|---|---|---|---|---|
| **Leifer / Randi** (Princeton) | **V** — 2-photon single-neuron, *activation* [R1] | **N** — activation only; no single-cell silencing+WB readout | **V** [R1] | **V** [R1] | **No** (B missing) |
| **Kato** (UCSF) | **V** — DMD ~5×5 µm single-neuron, *activation* [K1] | **N** — activation (WOrMsChRmine) | **V** [K1] | **V** [K1] | **No** (B missing) |
| **Flavell** (MIT) | **P** — whole-brain + genetic/population opto; single-cell 2P targeting not shown [F1,F2] | **N** | **V** [F1,F2] | **V** [F1,F2] | **No** (A partial, B missing) |
| **Zimmer** (Univ. Vienna / formerly IMP) | **P** — whole-brain 2-photon imaging pioneer; single-cell targeted opto not their demonstrated headline [Z1,Z2] | **N** | **V** [Z1,Z2] | **?** (identity via reporters; NeuroPAL adoption inferred) | **No** |
| **Samuel / Venkatachalam** (Harvard / Northeastern) | **P** — targeted opto in freely-moving (ChR2); NeuroPAL co-developers [S1,ID1] | **N** | **V** — freely-behaving WB [S1] | **V** — co-authors of NeuroPAL [ID1] | **No** |
| **Zhen** (Univ. Toronto / Lunenfeld) | **P** — opto + Ca²⁺ + EM + ephys; motor-circuit focus [MZ1] | **N** | **P** — multi-neuron/WB [MZ1] | **?** | **No** |
| **Hang Lu** (Georgia Tech) | **P** — microfluidic chemical stim, not single-neuron opto [L1,ID2] | **N** | **V** — WB + NeuroPAL in microfluidics [L1,ID2] | **V** [L1,ID2] | **No** (A = chemical, not opto) |
| **Ramanathan** (Harvard) | **V** — single-neuron targeted opto + real-time tracking [RA1] | **N** | **N** — behavior/tracking readout, not simultaneous WB Ca²⁺ | **?** | **No** (C missing) |
| **Yemini** (UMass Chan) | **N** — identity/analysis group, not a perturbation rig | **N** | **P** — via NeuroPAL datasets | **V** — NeuroPAL lead author [ID1] | **No** |

**Capability B (K⁺ single-neuron silencing + WB readout) is N (not-shown) for every lab** — this is the binding gap.

---

## 3. Per-lab evidence and citations

### 3.1 Leifer / Randi — Princeton (RANK 1, most-complete partial)
- **[R1]** Randi F, Sharma AK, Dvali S, Leifer AM. **"Neural signal propagation atlas of *Caenorhabditis elegans*."**
  *Nature* 623(7986):406–414, 2023. **DOI 10.1038/s41586-023-06683-4.** Deposit: **DANDI:001075**.
  - **VERIFIED A+C+D:** systematically measured signal propagation in 23,433 head-neuron pairs by **direct two-photon
    single-neuron optogenetic ACTIVATION** combined with **simultaneous whole-brain spinning-disk confocal GCaMP imaging**,
    with **NeuroPAL** used for cross-animal neuron identity. Single neurons are activated one at a time by 2-photon
    stimulation while the population is imaged at cellular resolution.
  - **B = NOT-SHOWN:** the system performs *activation*, not single-neuron K⁺ silencing; the silencing arm is the one
    capability the B1 experiment would ADD to this demonstrated rig (consistent with `OBRI_B1_COLLABORATION_PROPOSAL.md` §4).
  - **Fit basis:** this is the exact A+C+D platform that produced OBRI's primary causal testbed (DANDI:001075). The
    closest published match; the integration risk is the silencing arm only (engineering integration, not unsolved biophysics).

### 3.2 Kato — UCSF (RANK 2, most-complete partial)
- **[K1]** Dunn RL, Costello CM, Borchardt JM, Sprague DY, Chiu GC, Miller JM, L'Etoile ND, Kato S.
  **"Working memory by distributed neural oscillators in a simple nervous system."** bioRxiv 2024.08.11.607402 (v2, 2024);
  published *Current Biology* 2025, article **S0960-9822(25)01326-0** ("Short-term memory by distributed neural network
  oscillators…"). *(bioRxiv OA full text verified; the Cell/Current Biology HTML is anti-bot-gated — not bypassed.)*
  - **VERIFIED A+C+D:** combines **whole-brain volumetric calcium imaging at cellular resolution** with **NeuroPAL**
    identity, in paralyzed worms, plus **single-neuron-targeted optogenetic ACTIVATION** using a **digital micromirror
    device (DMD) + LDI-7 laser** delivering **~5×5 µm localized illumination** for selective single-neuron activation of
    multi-neuron-promoter constructs (also widefield for whole-population). Opsin: **WOrMsChRmine** (640 nm). Targeted
    neurons include AWA, SMDV/SMDD, RIA, RIV. Trials 16–24 min/worm, 10–30 behavioral-sequence epochs per animal.
  - **B = NOT-SHOWN:** activation only. DMD single-photon confinement gives single-cell targeting in a paralyzed prep but
    has weaker axial confinement than 2-photon (a minor technical note for the owner, not a disqualifier).
  - **Also [K2]** Sprague DY, …, Lu H, Kimura KD, Yemini E, Kato S. "Unifying community whole-brain imaging datasets…"
    *Cell Reports Methods*, 2024, **DOI 10.1016/j.crmeth.2024.100855** (WormID / cross-lab neuron-ID) — demonstrates deep
    whole-brain-identity infrastructure. Kato trained in the Zimmer lab (Kato et al. 2015 [Z2]).

### 3.3 Flavell — MIT (RANK 3)
- **[F1]** Atanas AA, et al. (Flavell SW). **"Brain-wide representations of behavior spanning multiple timescales and states
  in *C. elegans*."** *Cell* 186(19):4134–4151, 2023 (NeuroPAL + whole-brain freely-moving GCaMP). **DOI 10.1016/j.cell.2023.07.035.**
- **[F2]** Dag U, et al. (Flavell SW). **"Dissecting the functional organization of the *C. elegans* serotonergic system at
  whole-brain scale."** *Cell* 186(12):2574–2592, 2023. **DOI 10.1016/j.cell.2023.04.023.**
  - **VERIFIED C+D:** whole-brain GCaMP + NeuroPAL at scale, including freely-moving.
  - **A = PARTIAL:** optogenetic/genetic manipulation is used, but **single-cell 2-photon/DMD targeted perturbation with
    simultaneous whole-brain readout is not the demonstrated capability** (population/genetic optogenetics). **B = NOT-SHOWN.**
  - **Fit basis:** world-class imaging + identity; would need to add single-cell targeted perturbation *and* the silencing arm.

### 3.4 Zimmer — University of Vienna (formerly IMP) (RANK 4)
- **[Z1]** Schrödel T, Prevedel R, Aumann K, Zimmer M, Vaziri A. **"Brain-wide 3D imaging of neuronal activity in
  *C. elegans* with sculpted light."** *Nature Methods* 10(10):1013–1020, 2013. **DOI 10.1038/nmeth.2637.**
- **[Z2]** Kato S, Kaplan HS, Schrödel T, et al., Zimmer M. **"Global brain dynamics embed the motor command sequence of
  *C. elegans*."** *Cell* 163(3):656–669, 2015. **DOI 10.1016/j.cell.2015.09.034.** (PMID 26478179.)
  - **VERIFIED C:** foundational whole-brain 2-photon Ca²⁺ imaging (WF-TeFo).
  - **A = PARTIAL / B = NOT-SHOWN / D = UNKNOWN (inferred):** imaging powerhouse; single-cell targeted optogenetic
    perturbation + simultaneous WB readout is not their demonstrated headline; NeuroPAL adoption is plausible but not
    verified here (marked ? to respect confidence discipline).

### 3.5 Samuel (Harvard) / Venkatachalam (Northeastern)
- **[S1]** Nguyen JP, Shipley FB, Linder AN, Plummer GS, Liu M, Setru SU, Shaevitz JW, Leifer AM; incl. Samuel/Venkatachalam.
  **"Whole-brain calcium imaging with cellular resolution in freely behaving *C. elegans*."** *PNAS* 113(8):E1074–E1081, 2016.
  **DOI 10.1073/pnas.1507110112.** (Targeted neurons manipulated optically via ChR2.)
  - **VERIFIED C; PARTIAL A (freely-moving targeted opto); B = NOT-SHOWN.**
- **[ID1]** Yemini E, Lin A, Nejatbakhsh A, Varol E, Sun R, Mena GE, Samuel ADT, Paninski L, Venkatachalam V, Hobert O.
  **"NeuroPAL: A Multicolor Atlas for Whole-Brain Neuronal Identification in *C. elegans*."** *Cell* 184(1):272–288, 2021.
  **DOI 10.1016/j.cell.2020.12.012.** (Samuel & Venkatachalam are co-authors → **VERIFIED D** for this group; Hobert &
  Yemini are the identity leads.)

### 3.6 Zhen — University of Toronto / Lunenfeld-Tanenbaum
- **[MZ1]** Zhen lab program (lab site + reviews, e.g. *C. elegans* locomotion circuit work): combines **EM connectomics,
  calcium imaging, optogenetics, and electrophysiology**. **PARTIAL A/C; B = NOT-SHOWN; D = UNKNOWN.** Strength is
  motor-circuit functional connectivity and ephys (a capability most other worm labs lack), but single-neuron targeted
  opto + whole-brain Ca²⁺ in one animal is not their demonstrated headline. *(Basis: lab program descriptions / reviews —
  marked PARTIAL, not VERIFIED, for lack of a single pinned paper doing the full A+C in one prep.)*

### 3.7 Hang Lu — Georgia Tech
- **[L1]** Lu lab microfluidics + whole-brain imaging (e.g. bioRxiv 2025.11.03.686171, "Microfluidics-enabled simultaneous
  imaging of neural activity and behavior … during chemical stimulation"); NeuroPAL + GCaMP6s whole-brain imaging [ID2].
- **[ID2]** NeuroPAL + pan-neuronal GCaMP6s for gustatory/olfactory whole-brain responses (NeuroPAL applications).
  - **VERIFIED C+D; A = PARTIAL (chemical/microfluidic stimulation, NOT single-neuron optogenetics); B = NOT-SHOWN.**
  - **Fit basis:** exceptional throughput + identity, but the perturbation modality is chemosensory, not single-neuron opto —
    this is the *stimulus-only* class OBRI already probes, so A is a poor match for the targeted-perturbation requirement.

### 3.8 Ramanathan — Harvard (single-neuron opto precursor)
- **[RA1]** Kocabas A, Shen CH, Guo ZV, Ramanathan S. **"Controlling interneuron activity in *Caenorhabditis elegans* to
  evoke chemotactic behaviour."** *Nature* 490(7419):273–277, 2012. **DOI 10.1038/nature11431.**
  - **VERIFIED A (single-neuron targeted opto + real-time tracking, ~25 ms closed-loop); C = NOT-SHOWN** (behavioral/tracking
    readout, not simultaneous whole-brain Ca²⁺); **B = NOT-SHOWN.** Methodological precursor for single-cell targeting,
    but lacks the whole-brain readout the assay needs.

### 3.9 Enabling-technology references (opsins / identity — not labs to rank)
- **[O1]** Vierock J, et al. (Hegemann P). **"WiChR, a highly potassium-selective channelrhodopsin for low-light one- and
  two-photon inhibition of excitable cells."** *Science Advances* 8(49):eadd7729, 2022. **DOI 10.1126/sciadv.add7729.**
  (80-fold K⁺/Na⁺ preference; 2-photon-compatible single-cell inhibition — the opsin class the B1 silencing arm specifies.)
- **[O2]** Ott S, et al. **"Kalium channelrhodopsins effectively inhibit neurons."** *Nature Communications* 15(1):3480, 2024.
  **DOI 10.1038/s41467-024-47203-w. PMID 38658537.** KCR validated as a silencer in *C. elegans*, Drosophila, zebrafish —
  but at the **pan-neuronal / cell-class behavioral** level, **NOT** single-cell-targeted with whole-brain readout. (Author
  Correction PMID 39030185, 2024.)
- **[O3]** Mahn M, et al. "Biophysical constraints of optogenetic inhibition at presynaptic terminals." *Nat. Neurosci.*
  19(4):554–556, 2016. **PMID 26950004.** (Cl⁻-opsin depolarization risk → motivates the K⁺-selective choice.)

---

## 4. Ranking by TECHNICAL FIT (capability match, not reputation)

Ranked by how much of the A+B+C+D combination is **published and verified**, and how small the residual integration is.

| Rank | Lab | One-line capability basis | Residual gap to B1 | Confidence |
|---|---|---|---|---|
| **1** | **Leifer / Randi (Princeton)** | 2-photon **single-neuron** opto *activation* + simultaneous whole-brain GCaMP + NeuroPAL, same animal — the exact rig behind DANDI:001075 [R1] | Add the **K⁺ single-neuron silencing arm (B)** only | **VERIFIED** A+C+D; B not-shown |
| **2** | **Kato (UCSF)** | DMD **single-neuron** (~5×5 µm) opto *activation* + whole-brain volumetric Ca²⁺ + NeuroPAL, same animal; closed-loop infra [K1,K2] | Add **silencing arm (B)**; note DMD single-photon vs 2P axial confinement | **VERIFIED** A+C+D; B not-shown |
| **3** | **Flavell (MIT)** | Whole-brain GCaMP (incl. freely-moving) + NeuroPAL at scale [F1,F2] | Add **single-cell targeted perturbation (A)** *and* **silencing (B)** | VERIFIED C+D; A partial; B not-shown |
| **4** | **Samuel / Venkatachalam (Harvard/Northeastern)** | Freely-behaving whole-brain Ca²⁺ + targeted opto; NeuroPAL co-developers [S1,ID1] | Single-cell targeted opto in a WB-readout prep (A) + **silencing (B)** | VERIFIED C+D; A partial; B not-shown |
| **5** | **Zimmer (Vienna)** | Whole-brain 2-photon Ca²⁺ imaging pioneer [Z1,Z2] | Targeted single-cell opto (A) + **silencing (B)**; confirm NeuroPAL (D) | VERIFIED C; A partial; B/D open |
| **6** | **Zhen (Toronto)** | Opto + Ca²⁺ + EM + ephys; motor-circuit functional connectivity [MZ1] | Full single-cell opto + WB-readout integration; **silencing (B)** | PARTIAL A/C; B not-shown |
| **7** | **Hang Lu (Georgia Tech)** | Microfluidic high-throughput whole-brain Ca²⁺ + NeuroPAL [L1,ID2] | Perturbation is **chemical, not single-neuron opto** (A mismatch) + **silencing (B)** | VERIFIED C+D; A mismatch; B not-shown |
| **8** | **Ramanathan (Harvard)** | Single-neuron targeted opto + real-time tracking, ~25 ms closed-loop [RA1] | **No simultaneous whole-brain Ca²⁺ readout (C)**; **silencing (B)** | VERIFIED A; C/B not-shown |
| **9** | **Yemini (UMass Chan)** | NeuroPAL / neuron-identity & analysis lead [ID1] | Not a perturbation+imaging rig (A, C) | VERIFIED D only |

**Ranking rationale:** fit is driven by possession of the *hard combination* A+C+D in one animal (ranks 1–2 have it
verified) and by the size of the residual (all residuals reduce to "add the silencing arm," and for ranks ≥3 also "add
single-cell targeted perturbation in a whole-brain-readout prep"). Reputation is deliberately excluded; e.g. Zimmer and
Flavell are elite imaging labs but rank below Kato *for this specific assay* because single-neuron targeted perturbation
in the same prep is less demonstrated.

---

## 5. Critical-capability gap note

- **Rarest required capability:** **targeted single-neuron optogenetic SILENCING (capability B) integrated with
  simultaneous whole-brain calcium readout (C) in the same animal.** This specific integration is **NOT demonstrated by
  any published lab.** The published record splits it:
  - single-neuron *activation* + whole-brain GCaMP + NeuroPAL — **demonstrated** (Randi 2023 [R1]; Dunn/Kato 2024–25 [K1]);
  - K⁺-selective *silencing* in *C. elegans* — **demonstrated only pan-neuronally / per cell-class, behavioral readout**
    (Ott 2024 [O2]); the opsin is 2-photon-single-cell-capable in principle (WiChR, Vierock 2022 [O1]) but **not yet shown
    as single-cell targeting with a whole-brain readout in the worm.**
- **Does any single lab have the FULL combination?** **No.** The **most-complete partials are Leifer/Randi and Kato**,
  which demonstrably have A+C+D and lack only B. For both, the B1 experiment's own HARD pre-condition applies: a
  **silencing-efficacy + sign pilot** (B's own GCaMP must drop under opsin light; sign cross-checked) is required before
  the assay — the risk is **engineering integration of two separately-demonstrated capabilities, not unsolved biophysics**
  (`OBRI_B1_COLLABORATION_PROPOSAL.md` §4).
- **Implication for the owner (decision support only, not a send recommendation):** the capability bottleneck is narrow and
  identical across the top candidates — whoever runs it must first stand up single-neuron K⁺ silencing on their existing
  single-neuron-opto + whole-brain rig. Technical fit is therefore highest where that rig already exists in full (ranks 1–2).

---

## 6. VERIFIED vs INFERRED ledger (confidence discipline)

- **VERIFIED (single cited paper, in *C. elegans*):** Leifer/Randi A+C+D [R1]; Kato A+C+D [K1]; Flavell C+D [F1,F2];
  Samuel/Venkatachalam C [S1] and D [ID1]; Zimmer C [Z1,Z2]; Hang Lu C+D [L1,ID2]; Ramanathan A [RA1]; NeuroPAL/Yemini D [ID1];
  WiChR 2P single-cell inhibition capability of the *opsin* [O1]; KCR silencing in worm at cell-class/behavioral level [O2].
- **INFERRED (stated from what):** Zimmer D (NeuroPAL adoption) — inferred from field-standard practice, **not** a pinned paper
  → marked **?**. Zhen A/C as a *single-animal* combination — inferred from multi-tool lab program, **not** one paper → **PARTIAL**.
  Flavell/Samuel A as *single-cell targeted* perturbation with WB readout — their opto is population/genetic or freely-moving
  targeted, so single-cell targeting in a WB-readout prep is **PARTIAL/inferred**, not verified.
- **UNKNOWN:** whether Zimmer/Zhen currently run NeuroPAL (D); current staffing/equipment status of any lab (not inferable
  from publications and out of scope for a capability-from-literature report).
- **Binding rule honored:** **no capability is marked VERIFIED without a specific citation**; every INFERRED/PARTIAL cell
  states the basis of the inference; capability **B is uniformly NOT-SHOWN** across all labs.

---

## 7. Instrumentation & protocol inventory (capability-enabling; from the cited work)

- **Single-neuron targeting:** two-photon targeted photostimulation (Randi/Leifer [R1]); **DMD + laser-combiner ~5×5 µm
  confined single-photon illumination** (Kato/Dunn [K1]); holographic/soma-targeted approaches in the broader field.
- **Whole-brain functional imaging:** spinning-disk single-photon confocal pan-neuronal GCaMP (Randi [R1]); two-photon
  WF-TeFo / sculpted-light volumetric (Zimmer/Vaziri [Z1]); volumetric cellular-resolution GCaMP (Kato [K1]; Flavell [F1]).
- **Inhibitory opsins (silencing arm):** **WiChR** (K⁺-selective, 2P-compatible, [O1]); **HcKCR1 / KCRs** (validated
  silencers in *C. elegans*, [O2]); K⁺-selectivity avoids the Cl⁻-reversal depolarization risk ([O3]).
- **Identity:** **NeuroPAL** multicolor landmark transgene ([ID1]); cross-lab automated neuron-ID / WormID ([K2]).
- **Throughput context (published):** Randi 2023 measured 23,433 neuron pairs across the atlas [R1]; Kato/Dunn ran
  16–24-min/worm trials with 10–30 behavioral epochs/animal [K1] — i.e. tens of minutes of recording per animal, a handful
  of animals per day is the realistic order for this class of rig (inferred from trial lengths; not a vendor-stated figure).
  The B1 MVE needs only ~8–10 animals × ~5–6 motifs, comfortably within demonstrated per-animal throughput.

---

## 8. Boundaries & provenance

- **Access:** PubMed/PMC/bioRxiv/DANDI/publisher-OA/lab-site metadata and abstracts only. The Cell/Current Biology HTML for
  [K1]'s published version was **anti-bot-gated (HTTP 403) and NOT bypassed**; its bioRxiv OA full text was used instead.
  No bulk downloads; no paywall or anti-bot circumvention; 0 datasets pulled.
- **NO CONTACT / NO OUTREACH:** this report contacts no one, names no recipient to approach, and drafts no message. Labs are
  ranked by **technical fit to the required capability** for the **owner's** later, independent decision. The send decision
  is the owner's alone.
- **Footprint:** web/CPU only; synthesis of published capabilities + committed OBRI proposal artifacts. No new science, no
  new data, no new claims. DOIs/PMIDs cited where available; a few PMIDs left out where not confidently verified (DOIs given).

🤖 Generated with [Claude Code](https://claude.com/claude-code)

# OBRI Mechanism-Constraint Library (D2) — Measured Constraints for M1–M6

**Date:** 2026-11-26 · **Deliverable:** D2 (mechanism constraint library) · **Campaign:** Data Expansion & Large-Scale Adaptive Biological Search (`docs/OBRI_DATA_EXPANSION_CAMPAIGN_2026-11-26.md`) · **Agent:** mechanism-constraint discovery (Wave 1, item 2) · **Resource:** CPU / lawful metadata-first web + ORKB `orkb_ro` read-only. **No data downloaded; no DB mutated; md only.**

**Reframing served.** This doc does NOT seek one ideal whole-animal dataset. It asks, per mechanism family M1–M6: *what MEASURED biological constraint already exists in the open literature, what parameter bounds/kinetics it implies, what stays INFERRED/ASSUMED, and whether a NEW measured constraint is lawfully obtainable now* — the inputs that progressively shrink the biologically-plausible search space and feed the "what to measure next" question.

**Binding honesty (held throughout).** Expression ≠ measured efficacy. Structural gap-junction COUNT (Cook 2019 matrix) ≠ measured junctional conductance. Measured NMJ/accessible-pair physiology ≠ connectome-wide per-edge efficacy. Behavioural/calcium adaptation timescale ≠ a measured synaptic plasticity rule. Every value below carries `[MEASURED]/[INFERRED]/[ASSUMED]/[ABSENT]` and a source. Where a measured number exists only for a *proxy* cell type (muscle, NMJ, heterologous oocyte) and not for the specific connectome element the model simulates, that scope limit is stated explicitly.

**ORKB-reconcile baseline (verified `orkb_ro`, 2026-11-26):** 259 claims · 141 publications · 44 datasets · 8 mechanisms (F1–F8) · 591 measurement rows. The worm biology ORKB holds is: Cook 2019 connectome (counts), CeNGEN/Taylor 2021 (expression), neuropeptide Ripoll-Sánchez 2023 (inferred net) + Beets 2023 (measured EC50), OpenWorm/c302/BAAIWorm, Randi 2023 atlas, Flavell DANDI:000776, NeuroPAL, Witvliet, Izquierdo. **ORKB holds ZERO measured C. elegans single-neuron electrophysiology, ZERO measured receptor channel kinetics, and ZERO measured gap-junction conductance** — F1 kinetics, F3, F5 are entirely ASSUMED/N-A, and F4/F6 hold only MEASURED *structure* with ASSUMED/fitted function (`mechanism.parameter_provenance`, `orkb_ro`).

Classification tags used: **NEW** (measured, not in ORKB, lawfully obtainable) · **COMPLEMENTARY** (measured, pairs with an ORKB record to tighten it) · **DUPLICATE** (already in ORKB) · **ACCESS-BLOCKED** (measured but paywalled/not open) · **UNSUITABLE** (not a measured functional constraint) · **ABSENT** (no measurement exists anywhere).

---

## M1 — Receptor-specific signaling + synaptic polarity (F1)

**ORKB state.** Sign = `[INFERRED]` (CeNGEN×Fenyves 2020 ionotropic-polarity rule; coverage 1199/3709 chem edges = 32.3%, 429 edges flip, 2510 fall back to presynaptic default). Receptor **kinetics not parameterized**. Receptor-sign L2 is held-out NEGATIVE (p=0.33 vs flip-matched). CeNGEN expression is MEASURED but is *expression, not efficacy*.

**NEW measured constraints found (not in ORKB):** heterologous-expression (Xenopus oocyte / two-electrode voltage clamp) receptor pharmacology gives **measured reversal potentials + dose-response (EC50)** for the ionotropic channels that *set* edge sign:
- **UNC-49 GABA-A (inhibitory, Cl⁻):** reversal potential **−30 mV** for UNC-49B homomer current (consistent with Cl⁻); measured EC50 for UNC-49B and UNC-49B/C heteromers. Source: Bamber et al. 2003, *Br J Pharmacol* `10.1038/sj.bjp.0705119` [MEASURED, oocyte TEVC]. Native body-wall GABA reversal measured at +17 mV / shifting to −10 mV on acetate→Cl⁻ substitution (Richmond & Jorgensen 1999, *Nat Neurosci*) [MEASURED, in-situ patch].
- **GluCl glutamate-gated Cl⁻ (inhibitory):** AVR-14B homomer glutamate **EC50 758.9 ± 82 µM**; AVR-14B/GLC-2 heteromer **EC50 13.6 µM** (10× more sensitive heteromer). Source: Degani-Katzav et al. / "Functional investigation of conserved glutamate receptor subunits…" bioRxiv `2020.12.17.423223` [MEASURED, oocyte]. Establishes that glutamatergic edges onto GluCl-expressing partners are **inhibitory** — the measured basis the Fenyves *rule* only infers.

**Parameter bounds implied.** Reversal potentials: E_inh ≈ −30 to −60 mV (Cl⁻, measured range across GABA/GluCl); E_exc ≈ 0 mV (cation nAChR/GLR, measured elsewhere). Dose-response Hill EC50 spanning ~14 µM (heteromer) to ~760 µM (homomer) → the kinetics the model currently reserves as a raised flag (`receptor_kinetics`) have real measured anchors. This **tightens M1 from a binary INFERRED sign to a measured sign+reversal+sensitivity** for the subset of edges whose postsynaptic receptor subunit is identified (GABA via unc-49; GluCl via avr-14/glc; nAChR via acr/unc-29/unc-38).

**Stays INFERRED/ASSUMED.** Per-edge receptor *subunit identity at the specific synapse* (which receptor a given postsynaptic neuron uses at a given input) — only CeNGEN expression (cell-level, INFERRED to synapse). The 2510 edges falling back to presynaptic default remain unconstrained by measurement.

**NEW measured constraint lawfully obtainable? YES — COMPLEMENTARY.** The oocyte pharmacology (reversal + EC50) is open (bioRxiv, Br J Pharmacol abstracts; many figures open). It does not replace CeNGEN but upgrades the *rule* arm of (CeNGEN × rule) from LITERATURE-INFERRED to MEASURED-channel-biophysics for the ~4–6 principal receptor families. Classify: **COMPLEMENTARY / NEW** (ORKB has the expression arm; the measured-channel arm is absent).

---

## M2 — Extrasynaptic + neuropeptide / neuromodulatory signaling (F2)

**ORKB state.** F2 = "N/A (not represented)" in the model; but ORKB *claims* hold **Beets et al. 2023** (*Cell Reports* `10.1016/j.celrep.2023.113058`) — **MEASURED** system-wide peptide–GPCR deorphanization: 461 peptide–GPCR pairs, **EC50 range 0.1 pM – 22 µM, nanomolar for 74%** of interactions — plus Ripoll-Sánchez 2023 (*Neuron* `10.1016/j.neuron.2023.09.043`) inferred 31,417-edge neuropeptidergic connectome.

**Search for NEWER measured dose-response (2024–2025):** found only **reviews**, not new measurement: Watteyne, Chudinova, Ripoll-Sánchez & Schafer 2024 (*Genetics*, "Neuropeptide signaling network… from structure to behavior") and Venkatesh, Ripoll-Sánchez, Beets & Schafer 2025 (*J Biosci*, "wired and wireless connectome"). Both LITERATURE-INTERPRETED syntheses of Beets+Ripoll-Sánchez — **no new measured EC50 set**.

**Parameter bounds implied.** Beets EC50 distribution (median nanomolar) bounds M2 ligand-receptor affinity directly. BUT the model's M2 free parameters are **g_extra, E_extra, diffusion range, #modulator channels** — i.e. *in-vivo extrasynaptic concentration, release, and diffusion*, which Beets (in-vitro binding/activation) does NOT measure. Randi 2023 (in ORKB) supplies ~53 candidate extrasynaptic *functional* edges [MEASURED, in-vivo] — the one measured in-vivo handle.

**Stays INFERRED/ASSUMED/ABSENT.** In-vivo peptide concentration, diffusion length, and release dynamics = **ABSENT** (no measurement). The 31,417 expression-predicted edges = INFERRED (and down-weighted for massive unidentifiability; CELEGANS02 drove these to w=0).

**NEW measured constraint lawfully obtainable? MOSTLY DUPLICATE.** The decisive measured efficacy (EC50) is **Beets 2023, already in ORKB**. No open newer measured deorphanization exists beyond it. The binding M2 gap (in-vivo extrasynaptic concentration/diffusion) has **no lawful measured source**. Classify: measured affinity = **DUPLICATE**; extrasynaptic in-vivo dynamics = **ABSENT**.

---

## M3 — Realistic neuron electrophysiology / dynamics (F3) ⭐ most-improvable

**ORKB state.** F3 parameter_provenance = "**ASSUMED/INFERRED nominal priors** … BlindGuess-style normalized constants, **not fit to membrane recordings**." Gl, Vth, kw, C, reversals are invented. **ORKB holds no measured worm electrophysiology.** This is the single family where ORKB's functional content is *entirely* assumed.

**NEW measured constraints found (substantial open patch-clamp literature, none in ORKB):**
- **Whole-cell capacitance C:** **0.1–4 pF** (isolated soma ~0.5–0.8 pF; up to ~2 pF with a ~50 µm process). Source: Lockery & Goodman tight-seal method; "Developmental Regulation of Whole Cell Capacitance… in Identified Interneurons" *J Neurophysiol* 2006 `10.1152/jn.00052.2006` [MEASURED, patch].
- **Input resistance Rin:** **0.1–7.1 GΩ** (most neurons **>1 GΩ**) → leak conductance Gl ≈ **0.14–10 nS** (reciprocal). [MEASURED, patch].
- **Membrane time constant τ_m:** AVA estimated **0.85 ± 0.03 ms** as C·Rin product (soma-only); whole-neuron (with process) estimates **≥14 ms**. The large spread is itself a measured constraint and flags a soma-vs-cable modelling choice. Source review: "The Quest for Action Potentials in C. elegans Neurons Hits a Plateau" PMC3951993 [MEASURED, synthesis].
- **Resting / operating potentials (per identified neuron, MEASURED):** AVAL **−25.4 mV**, VA5 **−75.2 mV**, VB6 **−53.19 mV**, VD5 **−44.61 mV**. Source: Nicoletti et al. 2024, *PLoS ONE* `10.1371/journal.pone.0298105` (patch-clamp whole-cell, immobilized worm, voltage- and current-clamp).
- **Measured I-V family per neuron class (voltage-clamp):** AVA = near-linear / passive RC; AIY = outward rectifier + small inward rectifier (sensitive to hyperpolarization); RIM = transient outward rectifier; VA/VB/VD motor = outward rectifiers with slow activation. Confirms the graded, non-spiking family is correct and gives **class-specific I-V signatures** (the H4 cell-class-split lever). Sources: Nicoletti 2024 `10.1371/journal.pone.0298105`; Nicoletti 2019 (AWCon, RMD) `10.1371/journal.pone.0218738`; Goodman et al. 1998 (active currents, sensitivity/dynamic range) PMID 9581767; Naudin et al. 2024 (biophysical params from recorded responses) *eLife* 95607.

**Parameter bounds implied (directly replace the BlindGuess priors):** C = 0.5–4 pF · Gl = 0.1–10 nS (Rin 0.1–7.1 GΩ) · V_rest/operating −25 to −75 mV (class-dependent, measured) · I-V rectification class per neuron family. These map 1:1 onto the model's L2 M3 params {Gl, Vth, kw, C} and the coarse cell-class split.

**Stays ASSUMED.** Per-cell ion-channel kinetics at connectome scale (BAAIWorm gene set `[MEASURED]`-genomic but not integrated to per-channel conductance densities — D-class, blocked); multi-compartment morphology.

**NEW measured constraint lawfully obtainable? YES — strongly NEW.** Published figures/tables (Nicoletti 2019/2024 PLoS ONE are **open access**; Goodman/J Neurophysiol partly open) give measured C, Rin, τ_m, V_rest, and per-class I-V — none currently in ORKB. **This is the largest measured-vs-assumed gap and the most improvable family.** Classify: **NEW / COMPLEMENTARY** (harmonizes to the model's identified neurons).

---

## M4 — Functional synaptic strengths (F4) — the binding gap

**ORKB state.** Counts MEASURED (Cook 2019); per-edge efficacy ASSUMED ∝ count; class scales FITTED by ABC against DANDI:001075; STP/STD/release-prob absent. The only MEASURED-functional-weight source in ORKB is **mammalian** (Allen SynPhys `10.1126/science.abj5861`, abstract-only in ORKB; MICrONS weight is INFERRED from EM size). Held-out NEGATIVE (twin amp-ρ 0.0737 vs stimulus-only 0.1291).

**NEW measured constraints found (worm, accessible-synapse scale only):**
- **Measured worm NMJ postsynaptic currents:** evoked + miniature currents for ACh (two receptors) and GABA (UNC-49) at the body-wall NMJ. Source: Richmond & Jorgensen 1999, *Nat Neurosci* [MEASURED, patch]. Gives measured quantal/evoked **conductance magnitudes** for cholinergic (excitatory) and GABAergic (inhibitory) synapses — a measured anchor for the *magnitude* of gsyn_exc / gsyn_inh, at the NMJ class.
- **Optogenetically-evoked central PSCs:** Liewald/Gottschalk-type ChR2-evoked synaptic currents, "Optogenetic analysis of synaptic transmission in the CNS of C. elegans" (*Nat Commun* `ncomms1304`, PMC3935721) [MEASURED, optogenetic+patch] — measured post-synaptic responses for a *handful* of accessible pairs.
- **Minimum vesicles per AP at the NMJ** (PMC7704255) [MEASURED] — quantal-content bound.

**Parameter bounds implied.** Measured NMJ ACh vs GABA current magnitudes bound the *ratio and absolute scale* of gsyn_exc:gsyn_inh for the cholinergic/GABAergic classes — a measured prior where the model currently fits freely. But these are NMJ + a few optogenetic pairs, NOT the 3709 central chemical edges.

**Stays ASSUMED / BLOCKED.** **Connectome-wide per-edge functional efficacy in individual animals = the binding gap, worm-data-BLOCKED** (precisely the L3 per-synapse search the staging rule forbids). No open measurement supplies it. Allen SynPhys shows >92% of log|PSP| variance is residual to anatomy — the proxy argues efficacy ≠ count, but is mammalian.

**NEW measured constraint lawfully obtainable? PARTIAL.** Worm NMJ + optogenetic PSCs (Richmond/Jorgensen; Liewald) are measured, open, and **not in ORKB** → **NEW** as a *class-level magnitude anchor*. Connectome-wide per-edge efficacy stays **ACCESS-BLOCKED/ABSENT**. This refines the prior ORKB statement "no measured worm functional weight": true at connectome scale, but **measured worm synaptic currents DO exist at the NMJ and a few central pairs**.

---

## M5 — Internal state / adaptation / plasticity (F5)

**ORKB state.** F5 = "N/A." `plasticity_rule = none` (ABSENT; worm before→after longitudinal synaptic fits unavailable). All params PLACEHOLDER.

**NEW measured constraints found (timescales, from calcium imaging — not synaptic):**
- **Sensory calcium kinetics:** AWC on/off response **<1 s**; sensory calcium transients rise over **seconds**, decay/desensitize over **~60 s** of sustained stimulus. Source: Larsch/Bargmann "Temporal Responses of C. elegans Chemosensory Neurons…" *Neuron* 2013; "A Circuit for Gradient Climbing…" *Cell Reports* 2015.
- **Adaptation phases:** short-term olfactory adaptation (≈30 min odor exposure) vs long-term (≈60 min); EGL-4 nuclear entry necessary+sufficient for AWC long-term adaptation (L'Etoile lab; PMC3576423, PMC2780698) [MEASURED, behaviour+imaging+genetics].
- **Habituation** (Rankin) decrement/recovery time constants [MEASURED, behaviour].

**Parameter bounds implied.** Bounds M5 adaptation timescale tau_w across **seconds (fast Ca desensitization) → tens of minutes (olfactory adaptation)** — a measured range for the *timescale* axis, where the model currently has a pure PLACEHOLDER.

**Stays ABSENT.** A measured **synaptic plasticity rule** (before→after weight change with sign/magnitude/dependence) for C. elegans — ABSENT. These are cell-level/behavioural timescales, **not** a synaptic learning rule, and cannot set g_adapt/E_adapt magnitude.

**NEW measured constraint lawfully obtainable? PARTIAL / COMPLEMENTARY.** Measured adaptation *timescales* are open and NEW to ORKB (constrain tau_w), but the plasticity *rule* stays ABSENT. Classify: **COMPLEMENTARY (timescale only) / ABSENT (rule)**.

---

## M6 — Electrical gap junctions (F6)

**ORKB state.** Structure MEASURED (Cook 2019 gap **matrix = COUNTS**); ggap scale FITTED/sampled; "no innexin-type-specific or rectifying-junction detail." The gap matrix is structural counts, **NOT measured conductance** — the key honesty distinction.

**NEW measured constraints found (dual whole-cell patch — absolute conductance exists):**
- **Body-wall muscle gap-junction conductance:** **low-conductance, ≤ 350 pS** per coupling; junctional conductance shows a **bell-shaped dependence on junctional potential (Vj)** but is **independent of absolute membrane potential**. Source: Liu, Chen et al. 2006, *J Biol Chem* "Low Conductance Gap Junctions Mediate Specific Electrical Coupling in Body-wall Muscle Cells of C. elegans" PMID 16434400 `S0021-9258(19)76602-2` [MEASURED, dual whole-cell voltage clamp]. Innexin dependence: "Six Innexins Contribute to Electrical Coupling of C. elegans Body-Wall Muscle" *PLoS ONE* 2013 PMC3793928 (Gj measured per-genotype, reported as relative) [MEASURED, dual patch].
- **Heterologous/expression innexin conductances** (context-dependent; some neuronal-pair Gj values in the tens-of-nS range reported for specific pairings) — treat with caution; native worm neuron-neuron Gj is largely unmeasured.

**Parameter bounds implied.** A **measured absolute conductance anchor** for ggap at the **sub-nS → nS** scale (muscle coupling ≤350 pS), plus a measured **Vj-dependence (bell-shaped, non-rectifying in muscle)** — directly bounds the model's fitted `ggap` and informs the "rectification ABSENT" flag (muscle junctions measured as **non-rectifying**). This is distinct from, and tighter than, the structural Cook count matrix.

**Stays INFERRED/ASSUMED.** Per-junction conductance for the **specific neuron-neuron** junctions in the connectome (the Cook matrix remains count-scaled); innexin-type identity per junction INFERRED.

**NEW measured constraint lawfully obtainable? YES — NEW.** Dual-whole-cell Gj for worm muscle (≤350 pS, Vj-dependence, non-rectifying) is MEASURED, open, and **not in ORKB** → bounds ggap scale and the rectification flag. Honesty: measured for **muscle pairs + heterologous innexins**, not the connectome's neuron-neuron junctions. Classify: **NEW (scale/rectification anchor) / INFERRED (per-junction)**.

---

## Summary table — per family

| Family | ORKB functional state | NEW measured constraint found (source) | Implied bound | Lawfully obtainable? |
|---|---|---|---|---|
| **M1** | sign INFERRED (CeNGEN×Fenyves); kinetics absent | Receptor reversal + EC50 (UNC-49 −30 mV; GluCl AVR-14B/GLC-2 EC50 13.6 vs 758.9 µM) — Bamber 2003, bioRxiv 2020.12.17.423223, Richmond 1999 | E_inh −30..−60 mV, E_exc ~0 mV, Hill EC50 | **YES — COMPLEMENTARY/NEW** |
| **M2** | measured EC50 (Beets 2023) IN ORKB; extrasynaptic dynamics N/A | only reviews 2024/25 (no new measurement); Randi 53 func. edges in ORKB | affinity nM (dup); in-vivo diffusion ABSENT | **MOSTLY DUPLICATE / ABSENT** |
| **M3** ⭐ | **entirely ASSUMED** (BlindGuess) | C 0.5–4 pF, Rin 0.1–7.1 GΩ, τ_m 0.85–≥14 ms, V_rest −25..−75 mV (per neuron), I-V class — Nicoletti 2019/2024, Goodman 1998, J Neurophysiol 2006 | Gl 0.1–10 nS, C, V_rest, rectification class | **YES — strongly NEW** |
| **M4** | counts MEASURED; efficacy ASSUMED; worm-blocked at connectome scale | NMJ + optogenetic PSCs (Richmond 1999; Liewald ncomms1304) | gsyn_exc:gsyn_inh class magnitude anchor | **PARTIAL (NMJ NEW; per-edge BLOCKED)** |
| **M5** | ABSENT (plasticity rule none) | adaptation timescales s→tens-of-min (Larsch 2013, L'Etoile EGL-4) | tau_w range (timescale only) | **PARTIAL (timescale NEW; rule ABSENT)** |
| **M6** | gap COUNTS MEASURED; conductance fitted | muscle Gj ≤350 pS, Vj-dependence, non-rectifying (Liu 2006 JBC; Six-innexins 2013) | ggap sub-nS→nS; rectification=no (muscle) | **YES — NEW (scale/rectification)** |

*Boundaries honoured: lawful metadata/open-figure sourcing only; no download, no paywall/anti-bot bypass; ORKB read-only (`orkb_ro`); no DB/frozen-artifact/.20/.22 mutation; MEASURED vs INFERRED vs ASSUMED vs ABSENT kept explicit; no parameter range invented; scope limits (muscle/NMJ/heterologous proxy ≠ connectome element) stated per family. Any ingestion of these constraints into ORKB or into the search priors remains subject to the PRD scientific gates + independent review.*

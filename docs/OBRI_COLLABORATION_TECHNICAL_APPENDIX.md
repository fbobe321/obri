# OBRI Collaboration Technical Appendix — Biological Data Requirements + Technical Briefing

> # ⛔ DO-NOT-SEND — INTERNAL DRAFT — NO RECIPIENT ⛔
> **This is an internal technical briefing for the OWNER to review. It is NOT outreach, contains NO message to any
> laboratory, names NO recipient to approach, and has NO send capability. OBRI has contacted no one.** Whether, whom,
> and how to approach anyone — and whether contact is appropriate at all — is the owner's decision alone. No external
> release is implied by anything written here. Lab names appearing below are **capability citations** (published method
> lineage), not addressees.

**Date:** 2026-11-25 · **Companion to:** `docs/OBRI_RESEARCH_ROADMAP_2026-11-25.md` (WP-I).
**Consolidates (all committed, reviewed):** `B1_COLLABORATION_PROPOSAL` §1–§7 + `_REVIEW`; `B1_MEASUREMENT_REQUIREMENTS`;
`B1_RISK_REGISTER`; `B1_READINESS_CHECKLIST`; `B1_SCIENTIFIC_VERIFICATION`; `OBRI_LAB_CAPABILITY_REPORT_2026-11-25` (WP-B).
**No new science, no new numbers.** Every figure traces to a reviewed source, cited inline.

**Evidence vocabulary:** `[MEASURED]` / `[INFERRED]` / `[MODEL-PREDICTED]`. **Identifiability ≠ reconstruction;
sensitivity ≠ reconstruction; prediction ≠ reconstruction; calcium ≠ spikes.**

---

## 1. The scientific gap, in one paragraph

OBRI has built competing, independently-grounded computational models of the same real *C. elegans* signal-propagation
circuit that **no existing open measurement can distinguish**, because the open record (DANDI:001075, Randi/Leifer)
contains single-neuron *stimulation* but **no silencing of the wired intermediate neuron**. On the polysynaptic
(≥2-hop) stratum where the models differ, they are statistically tied on the open data (SNSR-02 beyond-first-hop
Δ_DEEP = +0.0095, CI [−0.0074, +0.0279], includes 0; explicit-2-hop term β selected 0.0). A single narrow experiment —
within each animal, stimulate A while optogenetically **silencing** the connectome-wired intermediate B, and read C —
would supply the missing contrast. The ask is a **laboratory capability, not a dataset**.

---

## 2. Minimum biological measurements (M1–M7)

The decision is a **two-class existence test**: first-hop-only functional **twin** (predicts silencing B leaves C's
A-evoked response intact, **f≈0**) vs **connectome-propagation class** (predicts B carries the signal, **|f|≈1**).

| # | Measurement | Why minimal (what breaks without it) |
|---|---|---|
| **M1** | Targeted single-neuron **silencing** of the wired intermediate B (soma-targeted, 2P single-cell precision) | The entire missing axis. Without it, a measured A→C response cannot be decomposed into direct/diffuse vs A→B→C routing. |
| **M2** | Same-animal readout of C's A-evoked response in **two conditions** (B intact / B silenced) | `f = ΔC/R` is a **within-animal** contrast — it is what cancels the across-animal idiosyncrasy term. |
| **M3** | A-stimulation held **fixed** across conditions (2P single-cell on A) | `f` is defined relative to the same A drive; drift confounds ΔC. |
| **M4** | Cell identity for A, B, C **and B's physical neighbours** (NeuroPAL-style) | Motifs are identity-specific (24 unique A, 22 B, 19 C). Neighbour ID is needed for the off-target control. |
| **M5** | Silencing-efficacy readout: **B's own GCaMP must drop** under opsin light (η) | η scales the propagation signal; without it, f≈0 is uninterpretable (true twin vs failed silencing). |
| **M6** | Independent **sign cross-check** on the silencing direction | A K⁺/Cl⁻ sign error can invert every `f` (Mahn 2016 Cl⁻-reversal risk). |
| **M7** | Off-path **degree-matched control neuron D** silenced (expect f_D≈0) | Separates pathway-specific ΔC from a generic perturbation artifact. |

**M1–M4** deliver the model-separating contrast; **M5–M6** are the HARD pre-condition gate; **M7** is the
identifiability control. **M1–M7 together are the minimum.**

---

## 3. The 4-condition within-animal assay (the MVE)

| Condition | Manipulation | Readout |
|---|---|---|
| 1 | stimulate A, B intact | A-evoked response at C → `R` (measured baseline) |
| 2 | stimulate A, B **silenced** | A-evoked response at C → `ΔC` |
| 3 | silence B, no A-stim | tonic-drive subtraction (B's standing drive to C) |
| 4 | sham / no-opsin | light-artifact / off-target control |

- **Perturbation:** targeted single-neuron optogenetic silencing of B with a **K⁺-selective inhibitory opsin
  (WiChR / KCR)** — hyperpolarizes regardless of E_Cl, 2-photon-compatible (Vierock 2022; Ott et al. 2024, KCR validated
  as a silencer in *C. elegans* so far pan-neuronal/behavioral). K⁺-selective avoids the Cl⁻-opsin depolarization risk
  (Mahn et al. 2016).
- **Readout:** whole-brain functional calcium (GCaMP) in the **same animal**, with NeuroPAL identity.
- **Scale:** **~8–10 animals × ~5–6 of the 27 pre-registered PRIMARY motifs** (>0.99 pooled G3 power), with
  efficacy-contingent escalation (η∈[0.4,0.5)→N≈15; η<0.4→N≈20 or defer).

---

## 4. The required laboratory capability (the heart of the ask)

Four capabilities, **all in the same *C. elegans* preparation**:
1. **Targeted single-neuron optogenetic perturbation** — single-cell spatial precision (e.g. 2-photon).
2. **Cell-type-specific K⁺-selective inhibitory opsin (WiChR / KCR) — the SILENCING arm.**
3. **Simultaneous whole-brain / circuit functional calcium imaging** — read C, verify B's neighbours, same animal.
4. **NeuroPAL-style cell identity** — unambiguous A, B, C, and neighbour ID across animals.

**The binding gap (WP-B):** capabilities A, C, D are each mature and are **VERIFIED together with single-neuron
*activation*** — the exact rig lineage behind DANDI:001075. **Capability B — targeted single-neuron *silencing*
integrated with a simultaneous whole-brain readout — is demonstrated by NO published laboratory.** K⁺-opsin silencing in
the worm exists only pan-neuronally / per cell-class (behavioral readout). The published record splits the two halves
but has never joined them. The residual integration for the most-complete partial rigs reduces to **"add the K⁺
single-neuron silencing arm."**

**HARD PRE-CONDITION (a gate, not an afterthought):** a **silencing-efficacy + sign pilot** before any assay — B's own
GCaMP must drop under the opsin light (efficacy η), and an independent sign cross-check must confirm hyperpolarization.
The true risk is **engineering integration of two separately-demonstrated capabilities, not unsolved biophysics.**

---

## 5. What a successful result WOULD and would NOT establish (binding honesty)

**It WOULD:** deliver the first **measured-perturbation existence test of anatomical A→B→C signal flow**
(model-independent, 27 pre-registered motifs); provide a **held-out falsification** of the first-hop-only functional
twin against the connectome-propagation class (G3); and begin — on the parallel-path subset — to **test** whether
targeted measurements can constrain otherwise-ambiguous synaptic parameters (G2).

**It would NOT, by itself:** demonstrate whole-nervous-system reconstruction or whole-brain emulation; **recover
biological synaptic weights** (the G2 "~100–300×" is **simulation-only feasibility on OBRI's own forward model** — honest
over-27 median SNR ≈0.4, at threshold, prior-spread dependent; **sensitivity ≠ reconstruction**); finely discriminate
*within* the propagation class (the structural null, Sale & Richardson, and the fitted LDS are not separated by this
experiment — corr(f_SR, f_null)=0.73 over PRIMARY); or **positively confirm the twin** from an f≈0 outcome (the test is
asymmetric: |f|≈1 falsifies; f≈0 fails to falsify, never confirms).

---

## 6. Data specification (what a collaborating lab would deliver)

The deliverable is a **structured dataset, not a conclusion**, so OBRI's committed pipeline can run the pre-registered
analysis on arrival (`B1_MEASUREMENT_REQUIREMENTS` §4):
- **Per experiment:** strain/opsin construct ID, opsin class (K⁺-selective), driver + expression-specificity validation,
  GCaMP variant, NeuroPAL line, rig (2P targeting spec, imaging rate).
- **Per animal (N≈8–10, or 15–20 under escalation/G2):** animal ID; NeuroPAL identity map (neuron name ↔ ROI) with
  confidence; motifs assayed.
- **Per motif × condition × trial (≥8 trials/condition):** A/B/C/D identities in the Cook-connectome namespace;
  condition ∈ {1–4}; trial-level C response (ΔF/F time series or settled amplitude); B's own GCaMP (η); neighbour-of-B
  activity (off-target); stim parameters + timestamps.
- **Format:** per-trial tidy table (CSV/Parquet) keyed by (animal, motif, condition, trial) + per-animal NeuroPAL
  identity table + machine-readable manifest; ΔF/F convention + baseline window stated explicitly; raw traces retained;
  no proprietary-only formats.

**Pre-registration anchor:** the 27 PRIMARY motifs, the GO/BOUNDED-NEGATIVE rule, and the sign-aware `mean|f|` estimator
are **frozen** (`relay_motifs_v4.json`, byte-reproducible) before any measurement — motif selection cannot be tuned to
the result.

---

## 7. OBRI's ready contribution + hardest components for a lab

**OBRI brings (built, committed, reviewed):** the frozen falsifier-motif list; a four-model prospective prediction
framework; the >0.99-power MVE design; the simulation-only identifiability harness; and a sign-aware analysis pipeline
ready to run on results the moment they exist. Additional compute is not OBRI's constraint; the missing biological
measurement is.

**Hardest for a lab (integration risk, hardest first — `B1_MEASUREMENT_REQUIREMENTS` §2):** (1) single-neuron silencing
+ whole-brain readout as an integrated rig (not yet demonstrated); (2) verified silencing efficacy η in a graded,
non-spiking neuron; (3) single-cell optical isolation in the packed nerve ring; (4) cell-type-specific opsin restricted
to B; (5) sustained A-stim stability over interleaved trials; (6) NeuroPAL identity at scale (most mature).

---

## 8. Risk register (top exposures — `B1_RISK_REGISTER`)

| ID | Risk | Residual | Note |
|---|---|---|---|
| **R1** | Capability does not exist / cannot be integrated (silencing + whole-brain readout undemonstrated) | **HIGH** | The single biggest risk; OBRI cannot de-risk it internally — the efficacy+sign pilot is the gate. |
| **R2** | Biological false f≈0 from compensation / parallel re-routing | **HIGH** | Intrinsic to the asymmetry; a BOUNDED-NEGATIVE cannot separate "twin correct" from "re-routed." |
| **R3** | Low silencing efficacy η collapses MVE power | MEDIUM | Closed by the efficacy-contingent N-escalation rule. |
| **R4** | Sign inversion (K⁺/Cl⁻ reversal) inverts every f | LOW–MED | K⁺-selective opsin + pilot sign cross-check + sign-agnostic mean|f| endpoint. |
| **R6–R8** | G2 identifiability is prior-defined / simulation-only / over-read externally | MEDIUM–LOW | Scoped as a simulation-only hypothesis; both medians (1.38 over 19 / 0.4 over 27) + prior-dependence stated. |

**The two gating risks (R1 feasibility, R2 interpretability) are inherent to the question and are honestly surfaced;
neither is fully closable before the pilot.**

---

## 9. Capability lineage (published method citations — NOT addressees)

Per WP-B, ranked by *technical fit to the required capability only* (reputation excluded). These are published-capability
citations for the owner's decision support; **no recipient is recommended and no contact is implied.**
- **Most-complete partials (A+C+D verified with single-neuron *activation*; residual = add the silencing arm B):** the
  Leifer/Randi rig (Princeton; the exact platform behind DANDI:001075) and the Kato rig (UCSF; DMD single-neuron +
  whole-brain volumetric + NeuroPAL).
- **Enabling opsin technology:** WiChR (Vierock 2022, K⁺-selective, 2P-compatible); KCR (Ott 2024, validated silencer in
  *C. elegans* at pan-neuronal/behavioral level); Cl⁻-reversal caution (Mahn 2016).
- **No single published lab has the full A+B+C+D combination** — capability B (single-neuron silencing + simultaneous
  whole-brain readout) is uniformly not-shown.

---

## 10. Pre-send gate (owner-only; NOT an OBRI action)

Before any contact — **owner decision alone:** (a) owner selects recipient and confirms contact is appropriate; (b) owner
writes the message; (c) the hard silencing-efficacy + sign pilot is agreed as gate #1 with any lab. **None of these is an
OBRI action under DO-NOT-SEND.** No message to any laboratory exists; the owner-gated draft (if ever written) is the
owner's, not OBRI's.

---

*Internal technical briefing only. DO-NOT-SEND. No recipient, no outreach, no external release. No new science or
numbers; every figure traces to a committed, reviewed source. Reconstruction-unproven and identifiability≠recovery
stated plainly; the 100–300× figure flagged simulation-only. CPU-only; no protected artifact touched.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)

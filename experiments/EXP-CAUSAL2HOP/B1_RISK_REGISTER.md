# B1 — Risk Register & Explicit Uncertainty (WP-A)

**Date:** 2026-11-25 · **Companion to:** `B1_SCIENTIFIC_VERIFICATION.md`, `B1_MEASUREMENT_REQUIREMENTS.md`.
Every risk is tied to a verified artifact finding. Likelihood/Impact are qualitative (L/M/H). "Residual" = after the proposal's stated mitigation. No outreach; internal.

---

## 1. Risk table (ranked by residual exposure)

| ID | Risk | L | I | Mitigation in proposal | Residual | Verified against |
|---|---|---|---|---|---|---|
| **R1** | **Capability does not exist / cannot be integrated.** Single-neuron silencing + whole-brain readout in *C. elegans* is **not demonstrated** (only stim+GCaMP is). The entire experiment is gated on a new integration. | M | H | Hard silencing-efficacy + sign **pilot** as a gate before any experiment; framed as engineering-integration not biophysics | **HIGH** — the single biggest risk; the project cannot de-risk it itself (needs the lab) | §4; `COLLABORATION_PACKAGE_DRAFT.md §4` |
| **R2** | **Biological false f≈0 from compensation / parallel re-routing.** The signal re-routes around silenced B; looks like "twin favored" when propagation is real. | M | H | Asymmetric framing (f≈0 only *fails to falsify*, never confirms); BOUNDED-NEGATIVE labeled a class statement; acute-vs-sustained windows | **HIGH** — intrinsic to the asymmetry; a BOUNDED-NEGATIVE cannot separate "twin correct" from "re-routed" | POWER.md §5; §2-G3, §6 |
| **R3** | **Low silencing efficacy η collapses MVE power.** Stress-test: at N8·M4, power <0.8 once η≲0.4 **and** σ_f≳0.6; need η>0.49 at the smallest design. | M | M | Efficacy pilot (B-GCaMP must drop) | **MEDIUM** — needs the recommended **efficacy-contingent N escalation** (new) to be fully controlled | `B1_SCIENTIFIC_VERIFICATION.md §4` (recomputed) |
| **R4** | **Sign inversion.** K⁺/Cl⁻ reversal or driver error inverts every f. | L | H | K⁺-selective opsin (hyperpolarizes regardless of E_Cl); independent sign cross-check in pilot; sign-agnostic mean\|f\| endpoint | **LOW–MED** — mitigated if pilot sign-check is enforced | §4; Mahn 2016 |
| **R5** | **Off-target silencing of B's neighbours → spurious f>0.** Packed nerve ring. | M | M | Sparse/cell-specific driver; soma-targeting; NeuroPAL neighbour check; off-path control D (f_D≈0) | **MEDIUM** — reported, not assumed away; D-control converts it to a measured quantity | POWER.md §4; §4 controls |
| **R6** | **G2 identifiability is prior-defined, not measured.** Whole "signal" is the spread of f across an imposed lognormal weight prior; scales ~linearly (ratio σ0.5/σ1.0 = 0.623); at threshold at σ1.0; needs ≥1.6–2.7× fold true uncertainty. | H | M | G2 scoped as simulation-only *hypothesis*, secondary, not the milestone; both medians (1.38/0.4) + prior-dependence stated | **MEDIUM** — correctly bounded; risk is of external over-read, not internal overclaim | `B1_PERTURBATION_REVIEW.md` Claim 1c; recomputed |
| **R7** | **Sensitivity ≠ reconstruction.** Shuffle null f-spread (0.178) > true-topology (0.120): wrong weights move f *more* than true ones. f *constrains* an aggregate routing-share; it does not identify individual conductances. | H | M | Stated explicitly as a binding guardrail; "identifiability≠reconstruction" | **LOW** (as a claim) — honestly disclosed; the payoff is correspondingly bounded | `B1_PERTURBATION_FEASIBILITY.md` Step 7; review Claim 3 |
| **R8** | **External over-read of G2 magnitude.** "~100–300× more weight-identifiable" / "median SNR near 1" lifted out of context reads as near-reconstruction. | M | M | Over-27 median 0.4 + prior-dependence now in §2-G2; count 10/27 kept as lead | **LOW–MED** — residual is the two set-labeling imprecisions (F-A, F-B) below | Review F1; recomputed |
| **R9** | **Provenance mislabel: corr(f_SR,f_null)=0.947.** Is the 46-candidate-set value; PRIMARY-set value is 0.73. Could be read as PRIMARY. | L | L | — (not caught by prior review) | **LOW** — qualitative claim holds (S&R≈null at every grouping); recommend relabel | `B1_SCIENTIFIC_VERIFICATION.md` F-A (recomputed) |
| **R10** | **Provenance mislabel: median f_twin=+0.0006** is candidate-set; PRIMARY median is +0.0002. | L | L | — | **LOW** — both ≈0; max\|f_twin\|=0.024 (PRIMARY) is the load-bearing figure | F-B (recomputed) |
| **R11** | **Within-class non-discrimination.** Structural null, S&R, and the real LDS are not separated by this experiment (corr≥0.73, ≈0.95 on candidate set). A positive licenses only "wired path carries signal," not "model X beats Y." | H | L | Stated in §6 as a would-NOT | **LOW** — honestly scoped; intended asymmetry | §6; `FINAL_REVIEW.md` |
| **R12** | **Forward-model validity.** The routing-share interpretation and saturating-vs-linear ordering are properties of the graded recurrent simulator, not validated biophysics; 8/27 motifs give undefined simulated f. | M | M | Three model variants probe model-dependence (direction robust, magnitude not); simulation-only banner | **MEDIUM** — affects G2 only; G3 rests on the measured meas_AC + parameter-free null, not the simulator | `B1_PERTURBATION_FEASIBILITY.md` model-dependence |
| **R13** | **Scoped, not absolute, data exhaustion.** "No open measurement distinguishes the models" is scoped to datasets under current requirements, not a proof all public data are exhausted. | L | M | Stated explicitly as a distinction (exhaustion is SCOPED) | **LOW** — honestly hedged | §7; director distinction 1 |

---

## 2. The single biggest risk

**R1 — the required capability (single-neuron silencing + simultaneous whole-brain readout in *C. elegans*) is not yet demonstrated, so the whole experiment is gated on a new engineering integration that OBRI cannot de-risk internally**, compounded by **R2** (a BOUNDED-NEGATIVE f≈0 cannot distinguish a correct first-hop-only twin from signal that simply re-routed around the silenced node). R1 is the gating feasibility risk; R2 is the gating interpretability risk. Both are correctly surfaced in the proposal; neither is fully closable before the pilot.

---

## 3. Uncertainties that remain open (not risks — unknowns)

- **True biological graded-weight uncertainty (fold-spread).** The G2 verdict lives or dies on whether it is ≥1.6–2.7×. Unknown until measured; the proposal does not assume it.
- **Realized η and σ_f in the actual preparation.** Drive the MVE's true power (stress-test §4). Unknown until the pilot.
- **Whether the ΔF/F readout reliability clears the ceiling (~0.3–0.4 estimate, not a universal bound).** The overnight work names readout reliability as the binding design variable; it is an estimate under assumptions.
- **Coverage of the simulated forward model** (8/27 undefined-f motifs): a better forward model would widen G2 coverage; irrelevant to G3.

---

## 4. Net

The register contains **no BLOCKER and no evidence of inflation** in the load-bearing claims. The dominant exposures (R1, R2) are feasibility/interpretability risks inherent to the question and are honestly stated. The one actionable statistical gap is **R3**, closable with the recommended efficacy-contingent N rule. The two provenance mislabels (R9, R10) are cosmetic and should be corrected for external-facing precision.

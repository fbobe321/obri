# EXP-CAUSAL2HOP — Independent adversarial review (director directive req. 6)

**Date:** 2026-11-22 · **Reviewer role:** INDEPENDENT (did not write the proposal) · **Scope:** causal
identifiability, experimental feasibility, scientific novelty of the same-animal causal two-hop dissection.
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md`.
**Materials reviewed:** `PROPOSAL.md`, `PREDICTIONS.md`, `POWER.md`, `causal2hop_predict.py`,
`causal2hop_power.py`, `predictions.json`; `EXP-SNSR/EXP-SNSR-02_RESULT.md`, `snsr01_twin.py`,
`snsr02_hopstrat.py`, `CREAMER_LDS_REPRO.md`. Empirical probes run against `predictions.json` and the
cached Cook connectome `EXP-CELEGANS01/cache/frozen_twin.pkl`.

## VERDICT: **CHANGES-REQUIRED**

The experiment is **scientifically real, novel, and worth doing**, and the FAMILY-1 minimum-viable
experiment is sound in principle. But three claims as currently written would not survive external review,
and one identifiability hole is uncontrolled. None is fatal; all are fixable without redesign. **Proceed to a
DRAFT (do-not-send) collaboration package, but scope it to FAMILY-1 as the primary claim and apply the fixes
below first.** Do NOT carry the "discriminates three biological models" headline or the FAMILY-2 sign-flip
motif into any outreach until MAJOR-1/-2 are addressed.

---

## 1. The two director flags — adjudicated

### FLAG 1 — Is the twin's f≈0 a FAIR competing hypothesis, or a CONSTRUCTION ARTIFACT? → **BOTH, and the proposal must say so.**

I probed the twin directly over all 10,421 feasible motifs in `predictions.json`.

- **Globally the twin is NOT literally incapable of f>0:** `twin_frac` ranges min −0.46 to max +11.67; 531 motifs
  have |f|>0.05, 44 have |f|>0.2, 2 have |f|>0.5. So the structural claim "the twin can NEVER express 2-hop
  dependence" is **false as stated**.
- **But in the regime the experiment actually operates in, it is effectively incapable.** Restricting to
  **unique-intermediate, well-measured, selectable** motifs (`n_inter=1`, |ΔF/F(A→C)|≥0.05, ≥10 animals, n=34),
  `twin_frac` lies in **[−0.030, +0.031]** — **not one exceeds |0.1|**. Every one of the 44 motifs with |f|>0.2
  is **unselectable**: median measured |ΔF/F| = 0.022 (below the 0.04 floor), median 3 animals. Those large f
  values are the numerical blow-up of `f = ΔC/R` when the baseline R is near zero (the 11.67 case has R=−0.018,
  3 animals) — **not** genuine motif-specific 2-hop predictions.
- On the eight pre-registered FAMILY-1 motifs the twin predicts f ∈ {−0.011 … +0.004}; LDS ∈ {0.92…1.51}; null
  ∈ {0.96…1.00}. Confirmed against `predictions.json`.

**Adjudication.** On the *selected* motifs the twin's f≈0 is a **structural near-certainty**, not a learned
per-motif inference. Mechanistically: the twin's W is a **dense** g-imputed matrix — the `bias` coefficient
gives *every* ordered pair (including A→C, which is non-monosynaptic in anatomy) a nonzero weight, so a direct
A→C term plus ~300 alternative paths survive the removal of a single node B. `f≈0` is forced regardless of the
underlying biology. So "f≈0 favours the twin" **is near-tautological on these motifs** — the director's concern
is correct.

**However this is not disqualifying**, because the near-tautology faithfully encodes the twin's *actual*
biological claim, independently established in EXP-SNSR-02: the twin has **no demonstrated beyond-first-hop
routing skill** (Δ_DEEP CI includes 0; explicit-2-hop β selected 0.0; deep responses collapse to the
stimulus-only grand mean). The twin as a hypothesis genuinely asserts "C's A-evoked response is
diffuse/first-hop/direct, not routed through a specific wired intermediate." The experiment legitimately tests
that claim.

**What must change (MAJOR-1):** the experiment's honest content is **"is there ANY specific wired 2-hop causal
routing?" (a twin-falsification / existence test), NOT "discriminate three biological models."** On FAMILY-1
the LDS and null are **nearly identical** (both f≈1 — the proposal itself concedes "LDS vs null barely differ
here"), so FAMILY-1 is a **two-way** contrast: {diffuse/direct} vs {connectome-masked structural propagation}.
Genuine three-way separation lives only in FAMILY-2, which is weaker and data-limited (below). The "three
models" framing must be demoted from headline to FAMILY-2-conditional.

One further asymmetry to state (MINOR-3): observing f≈1 **cleanly falsifies** the twin (it structurally cannot
produce f≈1 on these motifs), but observing f≈0 only **fails to falsify** it — any diffuse/direct model yields
f≈0. So decision-rule branch 2 should read "connectome-masked structural propagation **falsified as a class**
(favours extrasynaptic/direct routing)," not "TWIN favoured." The inference is a class claim, not positive
support for the specific twin.

### FLAG 2 — The LDS is a PROXY (SNSR-01 α=0.95 LinearAnatomyIncumbent), not the reproduced Creamer LDS. Does it undermine the proposal? → **Not for FAMILY-1; YES for FAMILY-2.**

- **FAMILY-1 does NOT depend on the proxy.** The discriminating prediction there is f≈1, and the **NULL** —
  which is *not* a proxy, but an exact structural computation (`share_B = 1` for a unique intermediate) —
  already carries f≈1. The proxy LDS merely agrees. So the primary milestone reduces to a robust **two-way**
  claim (twin/diffuse vs connectome-masked) that **stands even if the LDS proxy is wrong**. FAMILY-1/MVE can
  proceed without the real Creamer LDS. This should be stated explicitly in the proposal.
- **FAMILY-2 is entirely proxy-dependent and the proxy is NOT a defensible stand-in.** The
  `LinearAnatomyIncumbent` is a *different model class* from Creamer's: a single all-orders matrix inverse
  `(I−αA)⁻¹` with `sign(pre)·chem + w_gj·gap` weights at α=0.95, versus Creamer's EM-fit latent
  linear-Gaussian **state-space** model with per-neuron opto-input gains, fit gap weight, diagonal process/
  emission covariances, and a Kalman smoother. Nothing guarantees their FAMILY-2 predictions coincide. The
  headline FAMILY-2 discriminator — the **sign-flip** motif #10 RMEL→OLLR→RMER (proxy LDS −0.27 vs null
  +0.375), billed as "the maximally clean discriminator" — is a property of the **proxy**, and could vanish or
  reverse under the real LDS. **Using motif #10 (or any FAMILY-2 LDS-vs-null claim) in outreach on the strength
  of the proxy is not defensible.**

**Recommendation (BLOCKER for FAMILY-2 / outreach-LDS claims; not for FAMILY-1):** before any collaboration
package asserts LDS-vs-null discrimination or names the sign-flip motif, **regenerate the FAMILY-2 silencing
predictions from the REAL fitted Creamer LDS.** The reproduction (`CREAMER_LDS_REPRO.md`) shows the repo clone
is on disk (gitignored `experiments/EXP-SNSR/external/`), the headline reproduced (STAM relative-corr 0.81,
AVER 0.92 exact), and the blocker is only the continuous-data adapter + an input-masking refit — the already-
scoped ~3–5 engineer-day sub-experiment. Do that, recompute `f` by the same node-removal operator on the
fitted LDS W, and only then claim FAMILY-2. FAMILY-1 does not wait on this.

---

## 2. Causal identifiability — the hole the controls do NOT close

The control battery (non-intermediate D, tone-subtraction, parallel-pathway pairing, multi-latency, sham/
no-opsin, NeuroPAL neighbour checks, sign control) is thoughtful and addresses the named additive threats
(generic perturbation, tonic drive, redundancy, compensation, off-target co-recruitment). **But it controls
only ADDITIVE confounds. It does not control a MULTIPLICATIVE / state-dependent one, and that one is prevalent
in the selected set.**

**MAJOR-4 — gain/recurrence interaction (biases toward a false f>0, i.e. against the twin).**
Silencing B does two things the design conflates: (a) it removes B's contribution to the A→B→C feedforward
route (what the experiment wants), and (b) it changes C's *operating point / gain* and **unclamps any B↔C
recurrent loop**. The tone control (cond 3: silence B, no stim A) subtracts B's **additive baseline** drive to
C. It cannot subtract a **multiplicative interaction**: if silencing B shifts C's excitability so that C
responds differently to its *non-B* (direct/parallel) inputs when A is stimulated, ΔC is nonzero without the
A→B→C route carrying anything. The off-path control D tests *generic* perturbation but, being off-path, does
**not** probe B's *specific* non-feedforward coupling to C, so it cannot isolate this.

This is not hypothetical: I checked the eight FAMILY-1 motifs against the Cook connectome — **6 of 8 have a
reciprocal C→B edge** (RMER→RMEV→RMEL, M3R→NSMR→I2L, M3L→I1L→I3, RMDVL→AUAL→AWBL, AVEL→RMGL→URXL,
URXL→RICL→AWBR all have B↔C; only AVJR→AVHL→AWBR and OLLL→AVER→AVDL are feedforward-only). With A stimulated,
the B↔C loop is engaged differently than at the cond-3 baseline, so the subtraction is incomplete. A clean f≈1
could therefore reflect loss of B↔C recurrence/gain rather than feedforward A→B→C routing — a false positive
for the connectome-masked hypothesis.

**Fix:** pre-register a reciprocal-loop stratification (analyse the 2 feedforward-only motifs separately, and/or
add feedforward-only motifs to the MVE), and add a gain probe (e.g. a second, non-B input that drives C, tested
under B-intact vs B-silenced — if its gain changes, a multiplicative component is present and f is not purely
feedforward). At minimum, state this confound explicitly and down-weight recurrent-B↔C motifs. The owner caveat
("supports causal involvement, does not prove the route") already covers the *overclaim*, but the decision rule
currently treats f≥0.5 as "wired path carries the causal signal," which this confound can manufacture.

Lesser identifiability points:
- **MINOR-4 — individual wiring variability.** "Unique intermediate" is a property of the *Cook reference*
  connectome; the imaged animal may have off-Cook parallel routes, so a true f<1 is possible even when the
  reference says unique. This erodes the clean f≈1 prediction (null/LDS direction) but not the twin's f≈0, so it
  does not break the two-way contrast. Disclosed as the L1-block caveat; acknowledge its effect on the contrast.
- Silencing-sign risk feeds identifiability too (see MAJOR-3): if stGtACR2 does not reliably *reduce* B's
  synaptic output (or transiently excites it), ΔC is uninterpretable regardless of the controls.

---

## 3. Feasibility & power

**Power — SOUND.** Pilot noise constants (σ_w≈0.09, ICC≈0.15 as a conservative midpoint between median 0.066 /
mean 0.216, design effect carried) are reasonable and empirically grounded. The key finding — per-motif power is
driven by the response magnitude R, with MDE₈₀≈0.033 so R≥~0.05 is required — is correct and is enforced in
selection (|ΔF/F|≥0.04). Pooled discrimination of f=1 vs f=0 is robustly powered (>0.99 even at N=10×M=5), and
remains >0.99 under a doubled σ_f, so the conclusion is not knife-edged. The binding constraint being **motif
selection, not sample size**, is the right read. Caveats to add:
- **MINOR-1:** power is computed only for the two extreme hypotheses (f=1 vs f=0). The proposal's own redundancy
  and compensation controls predict biology may deliver **intermediate** f (0.3–0.6), which the decision rule's
  f̄≥0.5 threshold can land as inconclusive, and for which power is not characterised. Restricting FAMILY-1 to
  `n_inter=1` motifs (where f→1 is the clean expectation) mitigates this and should be the committed MVE.
- **MINOR-2:** the endpoint is the ratio f=ΔC/R (unstable at small R — the same blow-up that produced the
  spurious twin f>11), but the power is computed on ΔC. Pre-commit a ratio-robust estimator or model ΔC with R
  as a covariate rather than per-animal f.

**Experimental feasibility — the SILENCING ARM is the real risk, and it is overstated (MAJOR-3).**
The proposal's "reuses demonstrated technology" and the POWER.md specificity section establish only the
**stimulation** arm and **spatial** targeting (2P single-neuron excitation + whole-brain GCaMP + NeuroPAL is
demonstrated on this rig by Randi 2023; 2P is spatially restricted to ~one soma). But:
- **2P single-neuron stGtACR2 SILENCING with whole-brain readout is NOT demonstrated on the Leifer C. elegans
  rig.** Soma-targeted 2P GtACR2 inhibition is demonstrated in **mouse** neocortex; the C. elegans rig has shown
  single-neuron 2P *activation*, not inhibition. The silencing arm is a genuine **new capability**, not a reuse.
- **The GtACR chloride-reversal / axonal-excitation caveat is unresolved for C. elegans.** stGtACR2 (Mahn 2018)
  *reduces* axonal excitation but does not eliminate it, and the authors state the axonal Cl⁻ reversal "needs
  further investigation." C. elegans neurons are small, largely isopotential, graded (mostly non-spiking), with
  their own Cl⁻ handling — so whether stGtACR2 reliably *reduces synaptic output* (versus failing to silence, or
  transiently depolarising) is not established. If the silencing sign/efficacy is wrong, every f inverts.

**Fix (pre-condition to outreach, per the owner's specificity pre-condition):** add a **silencing-verification
readout** — B's own GCaMP must drop under the opsin light (direct efficacy), and an independent cross-check of
silencing sign (e.g. a HisCl1/chemogenetic or hyperpolarisation control) in a pilot — before the single-neuron
stGtACR2 capability is assumed. Reword "reuses demonstrated technology" to "reuses the demonstrated stimulation/
imaging rig; **adds a not-yet-demonstrated single-neuron silencing arm** whose efficacy and sign require pilot
validation." This is exactly the kind of de-risking the collaborators (Leifer/Randi) would expect to see
flagged honestly.

---

## 4. Novelty / prior art — **PASS**

- **The intervention appears novel.** Randi 2023 (the atlas) does single-neuron **stimulation**, one at a time,
  no intermediate silencing. Creamer 2024/25 (bioRxiv→PMC; PRX Life 2025 follow-up) builds **observational**
  connectome-constrained multi-hop models (incl. explicit "strictly two-hop" maps) and argues multi-hop
  connections contribute — but from the stimulation/STAM atlas, **not** from a causal silencing of the
  intermediate. I found no prior C. elegans study that silences the wired intermediate B while stimulating A and
  reading C to decompose the A→C response. The **same-animal causal 2-hop dissection is new**, and it targets
  precisely the decomposition existing data cannot make (the EXP-SNSR-02 tie).
- **The model-discrimination framing is the novel scientific contribution** — reframed per MAJOR-1 as "does any
  specific wired 2-hop route carry causal signal, adjudicating diffuse/direct vs connectome-masked accounts that
  the observational atlas cannot separate."
- **Context to carry honestly:** Creamer already reports the connectome-constrained LDS captures causal
  (STAM) interactions well and that multi-hop matters — i.e. the field's prior leans toward f≈1 (connectome-
  masked), making the twin's f≈0 the likely-to-be-falsified hypothesis. That is fine (the test is still
  informative and pre-registered either-way), but the package should not present the outcome as open 50/50.

---

## 5. Minor / correctness notes

- `causal2hop_predict.py` fits the twin and LDS proxy **in-sample on all stim identities** — correct for
  *prospective prediction generation* (we want the best in-sample model's forecast for the new experiment) and
  clearly labelled; it is not a held-out eval, so no leakage concern. Good.
- The NULL's f is a structural-share path count, while twin/LDS f are propagation ratios `(I−αA)⁻¹` — an
  apples-to-oranges basis, but defensible (the null is structure-only by definition) and disclosed.
- The silencing operator (zero B row+column, recompute the resolvent) is a reasonable node-removal model; note
  it assumes complete silencing, which MAJOR-3 flags as not yet guaranteed in vivo.

---

## 6. Required changes (checklist)

**BLOCKER (for FAMILY-2 / any LDS-vs-null outreach claim only):**
- **B-1:** Regenerate FAMILY-2 silencing predictions (esp. the sign-flip motif #10) from the **real fitted
  Creamer LDS** (clone on disk; ~3–5 day sub-experiment) before claiming LDS-vs-null discrimination. FAMILY-1
  does not wait on this.

**MAJOR:**
- **M-1 (Flag 1):** Reframe the headline from "discriminate three biological models" to "existence of specific
  wired 2-hop causal routing (twin falsification)." Make explicit that FAMILY-1 is a **two-way** test (LDS≈NULL
  there) and that the twin's f≈0 on selectable motifs is structural. Reword branch-2 as a class claim
  ("connectome-masked propagation falsified"), not "TWIN favoured."
- **M-2 (Flag 2):** State that FAMILY-1 does **not** depend on the LDS proxy (the exact null carries f≈1); scope
  the MVE/primary claim accordingly.
- **M-3 (feasibility):** Correct the "reuses demonstrated technology" overclaim for the silencing arm; add a
  single-neuron stGtACR2 **efficacy + sign** pilot validation (B's own GCaMP must drop; cross-check sign) as a
  pre-condition, given no C. elegans-rig demonstration and the Cl⁻-reversal caveat.
- **M-4 (identifiability):** Add a gain/recurrence control — stratify out or separately analyse the 6/8
  reciprocal-B↔C FAMILY-1 motifs, and probe multiplicative gain — because tone-subtraction cannot remove a
  state-dependent B↔C interaction that manufactures false f>0.

**MINOR:** M-1 asymmetry wording (§1); intermediate-f power + f̄≥0.5 threshold (MINOR-1); ratio-estimator
stability (MINOR-2); individual-wiring erosion of the clean contrast (MINOR-4).

## 7. Disposition

**CHANGES-REQUIRED → then proceed to a DRAFT, do-not-send collaboration package scoped to FAMILY-1.** The core
measurement is novel, the FAMILY-1 MVE is powered and sound once reframed as a two-way existence test, and it
does not depend on the LDS proxy. The package must (i) carry the reframed claim (M-1/M-2), (ii) present the
single-neuron silencing arm honestly as a new, pilot-gated capability with the Cl⁻-reversal caveat (M-3), (iii)
include the gain/recurrence control (M-4), and (iv) defer every FAMILY-2 / LDS-vs-null assertion until the real
Creamer LDS predictions are regenerated (B-1). No outreach, no commit (director commits).

# EXP-CAUSAL2HOP — Independent adversarial RE-review of PROPOSAL_v2 (the gate before the collaboration package)

**Date:** 2026-11-23 · **Reviewer role:** INDEPENDENT (did not write or repair the proposal) · **Scope:** verify
each v1 CHANGES-REQUIRED item is *genuinely* closed, adjudicate the new selection-circularity risk the reframe
introduces, and check no new flaw was created by the repair.
**Materials:** `PROPOSAL_v2.md`, `relay_motifs.json` + `relay_motifs_gen.py`, `REVIEW.md` (v1),
`TWIN_VS_LDS_DIVERGENCE.md`, `CREAMER_LDS_PREDICTIONS.md`, `SALE_RICHARDSON.md`, `POWER.md`, `PREDICTIONS.md`,
`PROPOSAL.md` (v1), `lds_predictions.json`, `predictions.json`, `sale_richardson_predictions.json`.
**Probes:** regenerated `relay_motifs.json` from `relay_motifs_gen.py` (byte-identical to committed); re-derived
measured-response, null-carried, disinhibition-sign, and Cook/gap-reciprocity statistics directly from
`lds_predictions.json` and the frozen Cook connectome `EXP-CELEGANS01/cache/frozen_twin.pkl`.

## VERDICT: **CHANGES-REQUIRED** (1 BLOCKER, 3 MAJOR, 1 MINOR)

The repair is real and substantial. Three of the five v1 items (**M-1, M-3, B-1**) are **genuinely closed**, not
cosmetically. The reframe to an asymmetric twin-falsification test is honest and well-argued, the real fitted
Creamer LDS replaces the proxy, and the proxy sign-flip is retired. **But the repair introduced a new,
collaboration-blocking flaw** (the power/selection floor is now computed on the wrong quantity), and the reframe's
own key risk — selection on the LDS's own predictions — is under-disclosed and leaves M-2's intent partially
regressed. None is fatal; all are fixable without a redesign, and a defensible experiment survives inside the
current data. **Do NOT advance to the collaboration package until the BLOCKER and the three MAJORs are fixed.**

Reproducibility: `relay_motifs_gen.py` regenerates `relay_motifs.json` byte-identically (N=59, 16 disinhibition,
corr(f_twin,f_LDS)=−0.0235, medians match). Selection logic in code matches the committed rule. Good.

---

## 1. The KEY new risk — selection circularity / bias — adjudicated

**Finding: OK-in-principle (conditions on models, not data) but a MAJOR as written (under-disclosed, and it
partially regresses M-2).**

The 59 motifs are selected where the real LDS predicts `|f_LDS|>0.5` on the LDS's own connectome while the twin
predicts `|f|<0.1`. Reasoning through the three sub-questions:

- **(a) Power to falsify vs biasing the answer.** The selection conditions **only on model predictions**; the wet
  silencing experiment has never been run, so selection **cannot bias which answer the biology returns** — it only
  locates motifs with *power* to falsify the twin. The biology remains free to return `f≈0` everywhere (twin
  survives) or `f` large (twin falsified). That is the legitimate reading, and it holds.
- **The legitimacy is conditional, and the condition fails on most of the set.** The reading is clean **only where
  the falsifying prediction is carried by a model-INDEPENDENT fact** — the exact structural null (unique relay ⇒
  removing B removes the 2-step path ⇒ `f≈1`), which is M-2's whole point. I checked: **only 25 / 59 motifs have
  `|f_null|>0.5`** (the null-carried, proxy-independent set); the fully class-unanimous core (LDS, S&R, null all
  large and same sign) is **21**. On the **other 34 / 59** — including **12 of the 16 disinhibition motifs** —
  **only the LDS predicts a large effect**; the exact null and S&R predict `f≈0` (or the opposite sign). On those
  34, the sole reason to expect a large biological effect is that *one fitted preprint model* predicts one.
- **(b) The honest-experimentalist objection has teeth on those 34.** "You only tested motifs your preferred model
  says are informative" is answerable for the 25 null-carried motifs (the falsifier is a parameter-free structural
  fact, not the LDS) but **not** for the 34 LDS-only motifs. There, if the biology agrees with the null/S&R (`f≈0`),
  the twin is simply not falsified and the motif had no real power — it only looked powerful through the LDS's eyes.
- **(c) The defensible pre-registration.** The primary existence-test set should be the **model-independent**
  subset: unique/dominant-intermediate motifs where the **exact null** gives `f≈1` AND twin `≈0` AND the **measured**
  response clears the power floor (§2). `f_LDS` and the disinhibition motifs should be **reported as secondary**
  predictions, not used as the selection gate. That removes the circularity objection from the headline claim while
  keeping the LDS/disinhibition structure as a bonus.

**Consequence for M-2.** PROPOSAL_v2 §7 states M-2 ("FAMILY-1 does not depend on the LDS") is closed, but the
**primary pooled set is selected on `|f_LDS|>0.5`** — a model-dependent gate. M-2's *letter* is met (the α=0.95
proxy is gone) but its *spirit* (the existence test rests on the proxy-independent exact null) holds only on 25/59.
This is **MAJOR-1**, below.

---

## 2. NEW FLAW introduced by the repair — power/selection floor on the wrong quantity (**BLOCKER**)

This is the most serious finding and it is a regression from v1.

- `POWER.md` §2a is explicit: per-motif power is driven by the **measured** response `R = |ΔF/F(A→C)|`, with
  MDE₈₀≈0.033, so "**selection must require a detectable R**" and weak-response motifs (`R<0.035`) are
  "individually underpowered even at N=20." v1 (`PROPOSAL.md` §3b, `PREDICTIONS.md`) correctly selected on the
  **measured** `|ΔF/F(A→C)| ≥ 0.04` (MVE rows at ≥0.07).
- **v2's `relay_motifs_gen.py` applies the R≥0.05 floor to `R_lds` — the LDS *model's* integrated A-evoked
  response — NOT to the measured `|ΔF/F|`.** The two are essentially **uncorrelated**: `corr(|meas_AC|, |R_lds|) =
  0.14`.
- Result on the 59: **median measured `|ΔF/F| = 0.030`** (below the 0.04–0.05 floor); only **15/59 ≥ 0.05**,
  **24/59 ≥ 0.04**, and **35/59 < 0.04** — i.e. **more than half the relay set is underpowered by the proposal's
  own per-motif criterion**, and `f=ΔC/R` will be ratio-unstable on them (the exact small-R blow-up MINOR-2 warned
  of, now re-admitted through the back door). 20/59 have measured `|ΔF/F| < 0.02`.
- Therefore PROPOSAL_v2 §5's headline — "**Binding constraint = the R≥0.05 selection … not sample size — already
  enforced in selection**" — is **false as implemented.** The binding measured-R constraint is *not* enforced; a
  model surrogate that does not track the measured response was enforced instead. An experimentalist reading the
  package will pull measured ΔF/F in five minutes and find median 0.03.

**Fix (BLOCKER):** re-select the primary set on the **measured** `|ΔF/F(A→C)| ≥ 0.05` (restore the v1 floor),
intersect with the null-carried/model-independent criterion (§1c), and recompute the MVE motif list and the §5
power table on that set. Keep `R_lds` only as a secondary routing-strength annotation. The experiment survives —
there *are* ~24 measured-powered motifs and ~9 that are both measured-powered and null-carried — but the current
59-motif set and the "already enforced" power claim cannot go into outreach.

---

## 3. v1 items — genuinely closed or not

| v1 item | Status | Evidence |
|---|---|---|
| **M-1** asymmetric reframe (`f≈1` falsifies; `f≈0` fails-to-falsify, not positive confirmation) | **GENUINELY CLOSED** | §0, §1, §5-branch-2, §6(iii) all state the asymmetry explicitly; `D≈|f_propagation|`; branch-2 is a class statement with the compensation caveat, not "twin favoured." Twin is pinned (max `|f_twin|`=0.078 over 59, all <0.1). |
| **M-2** ratio-robust endpoint; FAMILY-1/existence carried by the EXACT null, proxy-independent | **PARTIALLY CLOSED → MAJOR-1** | Ratio-robust `|f|≤1.2` gate present and applied. But the primary pooled set is selected on `|f_LDS|>0.5`; only 25/59 null-carried. "Does not depend on the LDS" is overstated for the full set (see §1). |
| **M-3** opsin silencing-efficacy+SIGN pilot as HARD pre-condition; GtACR Cl⁻ caveat; "new capability not on the Leifer rig" flag | **GENUINELY CLOSED** | §4 row 1 marks it a **gate**: B's own GCaMP must drop (efficacy) + independent sign cross-check (HisCl1/hyperpolarisation); Cl⁻-reversal-in-graded-neurons caveat stated; v1's "reuses demonstrated technology" reworded to "adds a not-yet-demonstrated single-neuron silencing arm requiring pilot validation." |
| **M-4** feedforward-only at selection + gain/recurrence probe | **PARTIALLY CLOSED → MAJOR-3** | Gain probe + reciprocal-loop stratification registered (good). Feedforward cut enforced in code (`lds_edge(C,B) is not False` → exclude; verified). BUT enforced on the **LDS thresholded mask only**; in the Cook connectome (the biology) **14/59 retain a reverse C→B channel** (see §4). |
| **B-1** real fitted Creamer LDS used; v1 proxy sign-flip retired | **GENUINELY CLOSED** | §3 + `CREAMER_LDS_PREDICTIONS.md`: `f_lds_real` from `connectome_constrained.pkl`, silencing operator validated exactly vs repo `calculate_stams` (max|diff|=0); proxy motif #10 sign-flip (−0.270→+0.009) explicitly dropped; all FAMILY-2/sign-flip outreach claims retired (§1, §3, §6). |

---

## 4. Disinhibition motifs & Cook/gap recurrence — are they robust, or artifacts?

**Disinhibition (16 motifs) — a real signal but MIS-FRAMED as "the cleanest discriminators" (MAJOR-2).**
PROPOSAL_v2 §2 calls the 16 `f_LDS<−0.5` motifs "the cleanest discriminators." They are in fact the **most
model-dependent** part of the set:
- On **12 of 16**, the exact null and S&R predict the **OPPOSITE sign** (large *positive* `f`: silencing B *lowers*
  C), e.g. `AWBL→AVHR→AVJR` f_LDS −0.576 vs f_null +0.737; `ASGL→AIML→AVJL` −0.537 vs +1.000;
  `OLLL→ADEL→SAADR` −1.183 vs +1.000. The "propagation class {LDS, S&R, null}" does **not** agree here — it is
  internally contradictory, carried by the LDS alone.
- As a **twin-falsification** signal they retain power (any large signed effect falsifies the twin), so they are
  **not artifacts**. But they are LDS-only predictions, several also measured-underpowered (**6/16 have measured
  `|ΔF/F|<0.04`**), and calling them the *cleanest* inverts the robustness ordering.
**Fix:** relabel as an **LDS-specific secondary discriminator** (and note the sign is exactly the kind of release
a loss-of-tonic-inhibition / gain effect can also produce — tie to M-4).

**M-4 residual — Cook/gap recurrence (MAJOR-3).** "Feedforward-only (all 59)" is true only on the LDS mask. On the
Cook connectome (the substrate closest to the real animal): **14/59 have a reverse C→B channel** — **5 via directed
chemical C→B**, **9 via a B↔C gap junction** (gap junctions are intrinsically bidirectional and are an electrical
recurrence path *directly* relevant to a hyperpolarising silencer). So the gain/recurrence confound M-4 targets is
**present in the biology on ~24% of the set**, not eliminated. The registered gain probe + stratification is the
correct mitigation, but it must be presented as covering these 14 motifs, not as a backstop for a zero that only
holds on the sparser LDS mask. Disclose the count and the gap-junction channel explicitly.

---

## 5. What is correctly disclaimed (credit where due)

- **Within-propagation-class non-discrimination:** correctly and repeatedly disclaimed. `corr(f_SR,f_null)=0.989`
  verified on the 59 (proposal says 0.989); §1/§6 state no "model X beats Y," FAMILY-2 retired. Good.
- **Reconstruction / prediction≠reconstruction / necessity≠correlation:** carried throughout (§6). Good.
- **PREPRINT flags** on Creamer LDS and Sale & Richardson, and the S&R "presence-validated, silencing is an
  extrapolation" caveat: present and honest.
- **Animal-count claims** verified exactly: 40/59 have ≥8 animals, 25/59 ≥10 (proposal §5). Observational-equivalence
  contingency correctly does not trigger (corr(f_twin,f_LDS)≈0).

---

## 6. MINOR — pooled-endpoint sign coherence

§5's primary endpoint pools the relay set and fires when "`|f̄|` large (silencing **or** disinhibition)." But the
set mixes **43 positive** and **16 negative** `f` predictions; a signed pooled mean partially cancels (signed mean
f_LDS 0.358 vs mean|f| 0.726). "`|f̄|`" is ambiguous between |mean f| and mean|f|, and pooling opposite-sign
*predictions* into one mean is incoherent. **Fix:** pre-commit a sign-aware estimator — pool per-motif `|f|`, or
stratify the primary contrast by predicted sign (silencing vs disinhibition) — and state it in the decision rule.

---

## 7. Required changes (checklist)

**BLOCKER:**
- **RB-1:** Re-select the primary/MVE set on the **measured** `|ΔF/F(A→C)| ≥ 0.05` (restore v1's floor), not on the
  model `R_lds`. 35/59 current motifs are underpowered by the proposal's own MDE; `corr(|meas|,|R_lds|)=0.14`.
  Recompute the MVE list and §5 power table. Correct the false §5 claim that the binding R constraint is "already
  enforced in selection."

**MAJOR:**
- **M-1 (selection circularity / M-2 regression):** Make the **model-independent, null-carried, measured-powered**
  subset the PRIMARY existence test; demote `f_LDS` and disinhibition to SECONDARY. Correct §7/§2's claim that M-2
  ("does not depend on the LDS") is closed — it holds on only 25/59.
- **M-2 (disinhibition framing):** Relabel the 16 disinhibition motifs as an **LDS-specific secondary** signal, not
  "the cleanest discriminators"; disclose that null/S&R predict the opposite sign on 12/16 and 6/16 are
  measured-underpowered.
- **M-3 (Cook/gap recurrence):** Disclose that 14/59 "feedforward-only" motifs retain a reverse C→B channel in Cook
  (5 chemical, 9 gap-junction); scope the gain probe/stratification to cover them; flag the gap-junction channel as
  especially relevant to an electrical silencer.

**MINOR:**
- **m-1:** Specify a sign-aware pooled estimator for the primary endpoint (don't average opposite-sign predictions).

## 8. Disposition

**CHANGES-REQUIRED → repair the measured-R selection (BLOCKER) and the three MAJORs, then the collaboration package
is clearable.** The core measurement is novel, M-1/M-3/B-1 are genuinely fixed, the asymmetric twin-falsification
framing is honest, and a defensible powered-and-model-independent subset (~9 motifs null-carried + measured-powered,
~24 measured-powered total) exists inside the current data. But the headline power claim is false as implemented, the
primary set is selected on one preprint model's predictions (under-disclosed), and the feedforward and disinhibition
framings overstate cleanliness. These are exactly the points an external collaborator (Leifer/Randi) would probe
first, so they must be fixed before outreach. No outreach. No commit (director commits).

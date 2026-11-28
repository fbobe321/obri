# EXP-CAUSAL2HOP — Independent adversarial RE-review of PROPOSAL_v3 (final gate before the collaboration package)

**Date:** 2026-11-23 · **Reviewer role:** INDEPENDENT (did not write or repair the proposal) · **Scope:** verify
each v2 CHANGES-REQUIRED item (1 BLOCKER `RB-1`, 3 MAJOR `M-1/M-2/M-3`, 1 MINOR `m-1`) is *genuinely* closed by
the v3 repair, that no new flaw was introduced, and that the surviving experiment is honest and defensible.
**Materials:** `PROPOSAL_v3.md`, `relay_motifs_v3.json`, `relay_motifs_gen_v3.py`, `REVIEW_v2.md`, `POWER.md`,
`lds_predictions.json`, `predictions.json`, `relay_motifs.json` (v2), frozen Cook connectome
`EXP-CELEGANS01/cache/frozen_twin.pkl`, `Creamer_LDS_2024/models/connectome_constrained.pkl`.
**Probes (recomputed from committed data, not from the writeup):** regenerated `relay_motifs_v3.json` from the v3
generator; re-derived the measured-response floor, the null-carried / disinhibition / Cook-reciprocity statistics,
and the model-independence of the PRIMARY *selection* directly from the raw predictions + connectome.

## VERDICT: **CHANGES-REQUIRED** (1 MAJOR, 2 MINOR)

Four of the five v2 findings — **RB-1, M-2, M-3, m-1** — and all three kept-closed items (asymmetric
twin-falsification, opsin efficacy/sign pilot gate, real fitted LDS) are **genuinely closed**, verified by exact
recomputation. The repair is real and substantial; the generator is byte-reproducible. **But the central repair —
M-1 model-independence — is only *partially* closed.** The PRIMARY set is still drawn through an LDS gate
(`|f_LDS|>0.5`, selection rule #5), so the headline claim that PRIMARY "does not depend on the LDS" and "removes the
'you only tested motifs your preferred model likes' objection" is **overstated**: all 8 PRIMARY motifs are
LDS-endorsed, and **19 genuinely model-independent, measured-powered, feedforward-in-both falsifiers are discarded
solely because the LDS disagrees** (many of them stronger than the 8 kept). This is the same flaw-class the v2 M-1
MAJOR targeted, incompletely closed, and it is exactly what an external collaborator (Leifer/Randi) checks first.
**The fix is narrow, requires no new data, and *strengthens* the proposal** (it also dissolves the thin-N concern),
but it must be made before outreach. Not clean → not PASS.

**Reproducibility:** `relay_motifs_gen_v3.py` regenerates `relay_motifs_v3.json` **byte-identically** (N=21, PRIMARY
8, SECONDARY 13, disinhibition 9, Cook-reverse 7 = 2 chem + 5 gap, corr(f_twin,f_LDS)=−0.2496, median measured
|ΔF/F|=0.0873). Per-motif `f_null`/`f_twin`/`f_LDS` match `lds_predictions.json` exactly (0 mismatches); every
`cook_rev_chem`/`cook_rev_gap` flag matches a fresh recomputation from the frozen connectome (0 mismatches). Good.

---

## 1. v2 findings — genuinely closed or not (recomputed)

| v2 finding | Status | Evidence (recomputed) |
|---|---|---|
| **BLOCKER RB-1** — power floor on the MEASURED `\|ΔF/F(A→C)\|`, not `R_lds` | **CLOSED** | Generator line 144 floors on `x["meas_AC"]` (measured), `R_lds` demoted to annotation. The v2 committed set (`relay_motifs.json`, N=59) has **median measured \|ΔF/F\|=0.0295**, only 15/59 ≥0.05, **35/59 <0.04** — the v2 set was genuinely underpowered, confirming RB-1 was a real blocker. The v3 set has **median 0.0873**, all 21 ≥0.05, **all 8 PRIMARY ≥0.05** (min 0.054), 5 of 8 ≥0.07. On a shared candidate pool, `corr(\|meas\|,\|R_lds\|)≈0.18` (proposal says 0.14) — the two quantities are genuinely decoupled, so the old floor really did not track power. **FIXED.** |
| **MAJOR M-1** — model-independent PRIMARY; `f_LDS` demoted | **PARTIALLY CLOSED → reopened as MAJOR (§2)** | PRIMARY = null-carried (`\|f_null\|>0.5`, min 0.571) AND measured-powered AND feedforward-in-Cook — all verified, and all 8 are genuinely model-independent *falsifiers per motif*. **But** the relay set they are drawn from still requires `\|f_LDS\|>0.5` (rule #5), so PRIMARY ⊂ {LDS-endorsed}. The genuinely model-independent null-carried + measured-powered + feedforward-both set is **27, not 8** (see §2). "Does not depend on the LDS" is overstated. |
| **MAJOR M-2** — disinhibition → LDS-specific SECONDARY | **CLOSED** | Relabelled LDS-SPECIFIC SECONDARY (§4). Recomputed: **9 disinhibition** (`f_LDS<0`) in the set → **2 PRIMARY** (via the null, sign-agnostic endpoint), **7 SECONDARY**. On **all 9** disinhibition motifs the structural null and S&R predict the **opposite, non-negative** sign (0 exceptions) — so they are correctly described as the *most* model-dependent stratum, not "the cleanest." **FIXED.** |
| **MAJOR M-3** — Cook/gap recurrence disclosed, excluded from PRIMARY, probe scoped | **CLOSED** | Recomputed on the frozen connectome: v2 pool **14/59 (5 chem, 9 gap)**; v3 set **7/21 (2 chem, 5 gap)** — exact match to the proposal. All 7 Cook-reciprocal motifs are in SECONDARY (0 in PRIMARY); PRIMARY is feedforward in **both** masks. Gain/recurrence probe scoped to all flagged motifs (§4, §5). **FIXED.** |
| **MINOR m-1** — sign-aware estimator | **CLOSED** | `primary_endpoint` commits **mean\|f\|** over PRIMARY (no signed pooling) + separate excitatory-drop (`f_LDS>0`, n=6) / disinhibition (`f_LDS<0`, n=2) strata. §5 states it. **FIXED.** |

**Kept-closed items (recheck): all intact.** Asymmetric twin-FALSIFICATION framing (§0/§1; `f≈1` falsifies, `f≈0`
fails-to-falsify, not confirmation; twin pinned — **max \|f_twin\|=0.0297** over the 21, median +0.0007). Opsin
efficacy+SIGN pilot as a **HARD PRE-CONDITION gate** (§5 control table row 1; GtACR Cl⁻-reversal caveat; "adds a
not-yet-demonstrated single-neuron silencing arm"). Real fitted Creamer LDS (B-1): `f_LDS` = `f_lds_real` from
`connectome_constrained.pkl` (provenance verified, 0 mismatches); proxy sign-flip (motif #10) retired; LDS used only
as a SECONDARY annotation.

---

## 2. The one unresolved finding — M-1 residual: PRIMARY is still LDS-gated (**MAJOR**)

**Finding.** `relay_motifs_gen_v3.py` builds the "measured-powered relay set" (the 21) with selection rule **#5
`|f_lds_real|>0.5`** applied to *every* motif (lines 150), then defines PRIMARY as that set ∩ {null-carried,
feedforward-Cook}. So **every PRIMARY motif also satisfies `|f_LDS|>0.5`** — PRIMARY is the LDS-endorsed subset of
the model-independent motifs, not the model-independent set itself.

**Recomputation (dropping *only* rule #5, keeping all other gates incl. null-carried, measured ≥0.05, feedforward in
both masks, twin<0.1, stability, n≥6):**

- Genuinely model-independent PRIMARY-eligible set: **27 motifs** (vs the 8 committed).
- The **19** extra motifs are excluded **solely because `|f_LDS|≤0.5`**, i.e. because the LDS — the demoted,
  preprint, SECONDARY-annotation model — happens to predict a small effect. Yet on all 19 the parameter-free
  structural null predicts a large effect (**all `|f_null|>0.5`**, many =1.0), the twin is pinned
  (**max `|f_twin|`=0.0205**), they are feedforward in both masks, measured `|ΔF/F|` **0.055–0.312** (11 of 19 at
  ≥0.07 vs only 5 of the 8 kept), 11 of 19 with ≥8 animals. Several are **stronger** primary candidates than the
  three kept PRIMARY motifs that sit at the 0.054–0.055 floor (e.g. `CEPVR→IL2VR→RMEL` meas 0.312, f_null 0.914;
  `AVAL→RIMR→RMDL` meas 0.197, f_null 0.668; `OLLL→CEPDL→IL1DL` meas 0.118, f_null 0.938).

**Why it matters (not cosmetic).** The null is itself a propagation-class member, so a null-carried motif *already*
has "a propagation member predicting strong routing" (rule #5's stated rationale) without the LDS. Requiring
`|f_LDS|>0.5` on top is redundant for the PRIMARY definition and re-couples the headline set to the preprint model
the repair was meant to demote. Consequently:

- §2's "this removes the 'you only tested motifs your preferred model likes' objection from the headline claim" is
  **false as implemented** — all 8 PRIMARY motifs are motifs the preferred (LDS) model likes.
- §5 decision-point-1 "this verdict does not depend on the LDS or S&R" is true of the *per-motif falsifying
  prediction* but **not of the set selection**, which passes through an LDS gate.
- §7's "M-1 FIXED: PRIMARY = null-carried + measured-powered + Cook-feedforward" omits the de-facto fourth
  condition, `|f_LDS|>0.5`.

An external experimentalist reading selection rule #5 next to these claims will see the contradiction in minutes.

**Required change (narrow, no new data, strengthening).** Move `|f_LDS|>0.5` out of the common relay-set filter and
into the **SECONDARY-LDS-specific** definition only (where it belongs — an LDS-specific motif *needs* `|f_LDS|>0.5`).
Define PRIMARY directly as **null-carried + measured-powered + feedforward-in-both** (→ ~27 motifs), and re-state the
model-independence claims accordingly. This resolves the circularity *and* removes the thin-N limitation (below) at
once. The 8 currently-listed PRIMARY motifs remain valid — they are a subset of the corrected set — so nothing in the
committed analysis is wrong, only under-inclusive and mis-described.

---

## 3. Honest bottom line

**Is the MVE genuinely powered on the primary set?** **Yes on the committed 8, but the set is under-scoped.** At the
0.05 floor the 8 PRIMARY motifs meet the MVE (≥6 motifs; animal counts 15,13,10,8,6,6,6,6; all measured ≥0.05), the
twin-vs-null contrast is large (twin `f≈0`, max |f_twin|=0.030; mean |f_null|=0.906 → Δf≈0.9), and POWER.md gives
>0.99 pooled power at ~10 animals × 5–6 motifs for a Δf≈1 contrast — the math holds. **However** the margin is thin
and partly self-inflicted: at the stricter ≥0.07 floor only **5** PRIMARY remain (just under the nominal 6-motif
MVE), and 3 of the 8 sit at the 0.054–0.055 floor with only 6 pilot animals. The genuinely model-independent set is
**27** (11 at ≥0.07), so fixing §2 both removes the circularity and makes the MVE comfortable rather than marginal.
No PRIMARY motif "fails on closer inspection" — the 2 disinhibition ones are legitimate null-carried, sign-agnostic
falsifiers — but N=8 is thinner than the data supports.

**Is it honestly scoped?** **Yes, with the one overstatement in §2.** It is explicitly a twin-FALSIFICATION
existence test on a reduced model-independent set, NOT the 59-panel (honest reduction disclosed), NOT within-class
discrimination (`corr(f_SR,f_null)=0.970` verified, "no model X beats Y," FAMILY-2 retired), NOT reconstruction
(§6; prediction≠reconstruction, necessity≠correlation, calcium≠spikes, L1 identity-block). The asymmetry
(`f≈0` fails-to-falsify, not confirmation) is carried throughout. The residual overclaim is the model-independence
of the *selection* (§2), per §2 above.

**Is it defensible to an external experimentalist?** **Mostly — after the §2 fix.** The genuinely hard points are
now disclosed and handled: the new single-neuron inhibitory-opsin arm is flagged as a not-yet-demonstrated capability
behind a HARD efficacy+sign pilot gate; the Cook/gap recurrence (incl. the gap-junction channel relevant to a
hyperpolarising silencer) is disclosed and excluded from PRIMARY with a scoped gain probe; the measured-response
floor is restored; the reduced N is disclosed. The **one** point that would not survive first contact is the
"model-independent selection" claim while rule #5 gates on the model — fix it (and prefer the 27-motif
model-independent set) and the package is clearable.

---

## 4. MINOR items (fix in the package; non-blocking)

- **m-a (sub-count error).** §2 SECONDARY and §4 state "of these **10 LDS-specific**, **7** are disinhibition." Recomputed:
  only **5** of the 10 LDS-specific are disinhibition. The "7" is the number of disinhibition motifs **in SECONDARY
  overall** (5 LDS-specific + 2 null-carried-but-Cook-reciprocal). All other counts (9 disinhibition, 2 PRIMARY,
  7 SECONDARY, 10 LDS-specific, 3 Cook-reciprocal) are correct; fix the attribution.
- **m-b (uninformative column).** `R_sr` renders as `0.0000` for all 21 motifs in `relay_motifs_v3.json` — a rounding
  artifact (the S&R resolvent is scaled by `α/ρ` with ρ=763.9, so the raw A→C response is ~1e-4). The `f_SR` *ratios*
  are computed from the unrounded value and are valid (and match f_null at corr 0.970), but an `R_sr=0` column in an
  outreach artifact invites a "your S&R response is zero" misread. Annotate the scale or drop the column.

---

## 5. Disposition

**CHANGES-REQUIRED — one MAJOR (close the M-1 residual: remove `|f_LDS|>0.5` from the PRIMARY selection path, adopt
the ~27-motif model-independent null-carried + measured-powered + feedforward-in-both set, and correct the
"does-not-depend-on-the-LDS" wording) plus two MINORs.** The fix needs no new data, no new fitting, no redesign, and
strengthens the experiment. Everything else is genuinely closed and independently verified: RB-1, M-2, M-3, m-1, the
asymmetric framing, the opsin pilot gate, and the real fitted LDS. Once the §2 selection and wording are corrected
the collaboration package is clearable. No commit (director commits). No outreach.

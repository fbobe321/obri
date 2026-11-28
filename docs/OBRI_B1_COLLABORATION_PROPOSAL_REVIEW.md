# OBRI B1 Collaboration Proposal — Independent Adversarial Review

**Date:** 2026-11-25 · **Reviewer role:** INDEPENDENT adversarial (did NOT write or consolidate the proposal,
author the causal-2hop package, the perturbation-feasibility study, or the B1 initiative). ·
**Target:** `docs/OBRI_B1_COLLABORATION_PROPOSAL.md` (commit 68fa537). ·
**Governing constraints:** `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`. ·
**Sources cross-checked (all committed):** `experiments/EXP-CAUSAL2HOP/PROPOSAL_v4.md`, `FINAL_REVIEW.md`,
`COLLABORATION_PACKAGE_DRAFT.md`, `B1_INITIATIVE_REVIEW.md`; `experiments/EXP-WORM/B1_PERTURBATION_FEASIBILITY.md`
+ `B1_PERTURBATION_REVIEW.md`; `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_PERTURBATION_FEAS.md`;
`docs/OBRI_OVERNIGHT_B1_DERISK_REPORT_2026-11-25.md`. ·
**Mode:** analysis only; CPU; read-only. Did not edit the proposal (the director applies fixes). No outreach;
nothing launched; DO-NOT-SEND stands; md deliverable only.

---

## VERDICT: **CHANGES-REQUIRED** (0 BLOCKER · 1 MAJOR · 4 MINOR)

The proposal is, overall, an honestly-framed, well-sourced consolidation. It does **not** claim biological
reconstruction is achieved or likely; it frames the twin test as an asymmetric twin-**FALSIFICATION** (not
symmetric discrimination, not reconstruction); it scopes G2 as a simulation-only *hypothesis* (not a result);
it states identifiability≠recovery and sensitivity≠reconstruction explicitly; the lab-capability ask is correct;
the hard silencing pilot is stated as a gate; DO-NOT-SEND is intact with no named recipient and no send-text; and
every headline figure traces to a committed, reviewed source with no new numbers invented.

It is **not CLEAR** for one substantive reason: the G2 presentation carries the *favorable* identifiability
magnitude (~100–300×; "median SNR hovers near 1"; "10 of 27") but **omits two of the three REQUIRED corrections**
that `B1_PERTURBATION_REVIEW.md` (SOUND-WITH-CORRECTIONS) attached to that figure **"before promotion into the B1
proposal."** This proposal *is* that promotion, so the omission is in scope. The fixes are small (add two numbers
/ one caveat); no redesign, no new computation. After them, the proposal is collaboration-ready.

Severity tags: **BLOCKER** (must fix before use) · **MAJOR** · **MINOR**. There are **no BLOCKERs**.

---

## Line-anchored findings

### [MAJOR] F1 — G2's ~100–300× / SNR figures omit two REQUIRED feasibility-review corrections (overclaim-by-omission on the most spin-prone number)

**Where:** §2-G2, lines 106–118 (esp. 106–110, 116, 118); §5 line 222–223; §8.4 lines 299–300; §6 line 247.

**Quoted problem text (line 106–110):**
> "OBRI's forward-model simulations find the **targeted-perturbation endpoint is ~100–300× more weight-identifiable
> than the passive (observation-only) endpoint** … at a realistic design (`N15×k8`), **10 of 27 motifs** cross
> identifiability SNR ≥ 1 at the perturbation endpoint vs **0 of 27** at the passive endpoint…"

and (line 118):
> "The review also flagged that the central magnitude is best stated as a median over the 19 motifs with a defined
> response, not all 27."

**The gap.** `B1_PERTURBATION_REVIEW.md` attached **three** required corrections to exactly these figures
(review §"Required corrections", lines 239–249). The proposal carries **one** (the 19-vs-27 caveat, verbally, at
line 118) and **omits the other two**, both of which push against the headline:

1. **The honest over-27 median (~0.4) is never shown.** The review (Claim 1b, lines 83–93; summary line 276)
   states the headlined "median SNR 1.38 over the 27 PRIMARY motifs" is actually a median over the **favorable 19**
   with a defined response; **over all 27 it is ~0.4** — a 3.5× inflation from the label; 7 of the 8 dropped motifs
   are the low-SNR sole-relay stratum. The review's required fix is to **"report the over-27 median (~0.4)
   alongside."** The proposal states the 19-vs-27 caveat *in words* but **never gives the ~0.4 figure** (confirmed
   absent by text scan). A skeptical external reader sees "median SNR hovers near 1" (line 116) + "10 of 27" and
   reads the favorable number as typical.
2. **The prior-spread dependence is not foregrounded.** The review (Claim 1c, lines 95–103; Claim 5, lines
   196–220; required correction #2, lines 242–245) establishes that the entire G2 "signal" is **the spread of a
   model output `f` across a lognormal weight prior the authors chose**, scaling ~linearly with it: the verdict sits
   **right at threshold at σ1.0** and requires true graded-weight uncertainty of **≥ ~1.6–2.7× fold** for the
   perturbation endpoint to be identifiable at N15·k8 — "a *smaller* plausible-weight prior would push most motifs
   below SNR 1." This is the single strongest skeptic/funder objection in the feasibility review, and it is **absent
   from the proposal** (no "prior", "lognormal", "fold", "1.6", "2.7" — confirmed by scan).

**Why MAJOR not MINOR.** The feasibility review made these "required **before** promotion into the B1 proposal";
this document is that promotion and could reach an external lab, where "~100–300× more weight-identifiable" lifted
out of context reads as a near-reconstruction claim. The omission is honest-by-direction elsewhere but here it
foregrounds the most favorable framing of the one number most prone to be over-read.

**Specific fix (director applies).** In §2-G2: (a) after "10 of 27 motifs cross SNR ≥ 1 … (`B1_PERTURBATION_FEASIBILITY.md §summary`)",
add the honest over-27 median: *"median SNR over all 27 PRIMARY is ~0.4 (the 1.38 figure is a median over the 19
motifs with a defined simulated response; 7 of the 8 excluded are the low-SNR sole-relay stratum)
(`B1_PERTURBATION_REVIEW.md` Claim 1b)."* (b) Add one sentence foregrounding prior-dependence: *"The identifiability
'signal' is the spread of the modeled `f` across an imposed lognormal weight prior and scales ~linearly with it;
the verdict sits at threshold at σ=1.0 and requires true graded-weight uncertainty ≥~1.6–2.7× fold
(`B1_PERTURBATION_REVIEW.md` Claim 1c, Claim 5)."* Keep "10 of 27 vs 0 of 27" as the lead — the review confirms the
**count** is honest (uses `nansum`); do not weaken it.

---

### [MINOR] F2 — §8.4 mis-paraphrases which figures the review flagged (conservative-direction inaccuracy)

**Where:** §8.4, lines 299–300.

**Quoted problem text:**
> "Where the feasibility review flagged that '~100–300×' and **'10/27'** are best stated as a median over the 19
> motifs with a defined response, both the figure and that caveat are carried as-is."

**Problem.** The review explicitly says **"10/27 and 0/27 are honest"** and should be **kept as the lead**
(`B1_PERTURBATION_REVIEW.md` Claim 1b, lines 88–93; required correction #1, line 241). Only the SNR *magnitude*
(1.38) and the ~100–300× *ratio* are the 19-medians. Lumping "10/27" into the "state as a 19-median" caveat is
inaccurate (conservative direction — it under-sells an honest count), and it is the hook the proposal uses to claim
the correction is "carried as-is" while actually omitting the ~0.4 figure (see F1).

**Fix.** Reword to: *"the review flagged that the SNR **magnitude** ('median 1.38', '~100–300×') is a median over
the 19 defined-response motifs (over-27 median ~0.4); the **count** 10/27 vs 0/27 is honest and kept as the lead."*
Then actually carry the ~0.4 per F1.

---

### [MINOR] F3 — "first measured-perturbation anatomy→function bridge **on a whole nervous system**" is a consolidation-level superlative not verbatim in the sources

**Where:** §0 line 44–46; §6 line 236–237.

**Quoted problem text (§0):**
> "A successful result would give the **first measured-perturbation anatomy→function bridge** on a whole nervous
> system…"

**Problem.** The cited sources characterize the experiment as a **"model-independent twin-falsification existence
test"** on 27 motifs (`PROPOSAL_v4.md §6`; `COLLABORATION_PACKAGE_DRAFT.md §7`). "anatomy→function bridge on a
whole nervous system" is a new, grander significance framing introduced in consolidation; a skeptical external
scientist reads "bridge on a whole nervous system" as more than a 27-motif, two-class existence test — i.e. as the
beginnings of a whole-NS reconstruction, which the proposal elsewhere (correctly) denies (§6 line 245). It is
heavily hedged ("would **not**, by itself, demonstrate whole-nervous-system reconstruction") so it is not an
overclaim as written, but it is the phrase most likely to be lifted out of context into outreach.

**Fix.** Soften to the sourced framing, e.g. *"the first **measured-perturbation test of anatomy→function
propagation** in a whole-brain-imaged nervous system (a 27-motif twin-falsification existence test)"* — preserving
the "whole-brain readout" fact without implying a whole-NS bridge is built.

---

### [MINOR] F4 — the MVE (§3, ~8–10 animals) is powered for G3 but below the feasibility study's G2 power point; "begins to test G2" should say the MVE does not power G2

**Where:** §3 lines 156–174 (MVE + power); §2-G2 lines 119–123; §8.3 lines 295–298.

**Problem.** The milestone's ">0.99 power at ~8–10 animals × 5–6 motifs" (lines 167–168) is the twin-vs-null (G3)
contrast only (`PROPOSAL_v4.md §5`). The feasibility study's own G2 identifiability is evaluated at **N15×k8** and
even there sits at threshold (median SNR ~0.65–1.38 over 19; ~0.4 over 27), and its named missing measurement for
G2 is **"~15–20 animals"** on the **parallel-path subset** (`B1_PERTURBATION_FEASIBILITY.md` Step/"exact missing
measurement", lines 288–289). So the ~8–10-animal MVE, drawn from the full 27 PRIMARY (incl. sole-relay motifs),
does **not** power G2. The proposal is honest that G2 is only "begun" and that the director "may wish … to
over-sample `n_inter ≥ 2`" (§8.3), but it never states that G2's feasibility power point (N~15–20, at threshold)
is **above** the MVE, risking the inference that the milestone tests G2.

**Fix.** In §2-G2 or §3, add: *"Note the MVE's ~8–10 animals powers G3, not G2: the feasibility study evaluates G2
identifiability at N15·k8 (at threshold) and names ~15–20 animals on the parallel-path subset as the G2
measurement; the MVE 'begins' G2 only if its motifs over-sample `n_inter ≥ 2`, and does not power it."*

---

### [MINOR] F5 — scope "n_inter ≥ 2" per the feasibility review's required tightening (partial-routing-share, `f` bounded away from 1)

**Where:** §2-G2 lines 109–110, 121–123; §3 line 174; §6 line 241; §8.3 lines 297–298.

**Problem.** The proposal scopes G2 identifiability to "multi-intermediate (parallel-path, `n_inter ≥ 2`) motifs."
`B1_PERTURBATION_REVIEW.md` required correction #3 (Claim 2, lines 130–155; line 246) tightens this: **~1/3 of
`n_inter ≥ 2` motifs saturate to `f≈1` and are NOT identifiable**; the operative predictor is **"B carries a
partial routing share (`f` bounded away from 1),"** not the parallel-path *count*. The proposal partially captures
this with "graded-weight-dependent routing share" (line 109–110) but keeps the looser `n_inter ≥ 2` label and does
not state the ~1/3 saturation caveat.

**Fix.** Where `n_inter ≥ 2` defines the G2 subset, add the review's tightening: *"specifically the parallel-path
motifs where `f` is bounded away from 1 (B a partial, not sole, route); ~⅓ of `n_inter ≥ 2` motifs still saturate
to `f≈1` and are weight-insensitive (`B1_PERTURBATION_REVIEW.md` Claim 2)."*

---

## Pass/fail on the seven required checks

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | No overclaim / honesty (TOP) | **PASS with 1 MAJOR** | Reconstruction denied (§0 l.44–46; §6 l.244–254; guardrails §7). Asymmetric twin-FALSIFICATION preserved (§2-G3 l.137–147; §3 l.160–165; §7 l.268–269). identifiability≠recovery + sensitivity≠reconstruction stated (l.247, 254, 264–265). No "measured weights will succeed" (§7 l.262–263). **MAJOR F1**: G2 magnitude omits over-27 median ~0.4 + prior-spread caveat required by `B1_PERTURBATION_REVIEW.md`. |
| 2 | Every figure traces to a committed reviewed source; no new numbers | **PASS** | 27 PRIMARY, MVE ~8–10×5–6, >0.99 power, max\|f_twin\|=0.024/median+0.0006, mean\|f_null\|=0.828/min0.507, corr(f_SR,f_null)=0.947 (correct v4 value, not superseded 0.97), ~100–300×, 10/27 — all match `PROPOSAL_v4.md`/`FINAL_REVIEW.md`/`B1_PERTURBATION_FEASIBILITY.md`. No invented motif/model/number. (F3 is a *qualitative* significance phrase, flagged MINOR.) |
| 3 | Narrow + measurable milestone, pre-registered GO/BOUNDED-NEGATIVE, powered | **PASS** | §3: ONE MVE (G1 4-condition assay, ~8–10×~5–6 of 27 PRIMARY), explicit "NOT fund the whole initiative" (l.153), frozen GO / BOUNDED-NEGATIVE rule (l.160–165), >0.99 power for G3. (G2-power nuance = MINOR F4.) |
| 4 | Faithful to G1/G2/G3; G2 honest (secondary hypothesis, not dropped, not inflated) | **PASS** | All three present (§2). G2 = "a HYPOTHESIS … supported by simulation-only feasibility … NOT a demonstrated result" (l.102–103), secondary (l.122–123). §8.2 matches the director adjudication: G1+G3 = one experiment; full G2 deferred to acquisition add-ons fix-(a)/fix-(b); motifs serve G3 with optional `n_inter≥2` over-sampling (l.288–298). Consistent with `B1_INITIATIVE_REVIEW.md` de-bundling + `OBRI_OVERNIGHT_B1_DERISK_REPORT`. |
| 5 | Lab-capability ask (collect, not share) | **PASS** | §4 "The LAB CAPABILITY required," 4 capabilities to COLLECT, "not for anyone to share existing data" (l.180–182). Matches director distinction 3. |
| 6 | DO-NOT-SEND preserved; no recipient/send-text | **PASS** | Banner §top l.3–8; §4 recipient = placeholder (l.201–205). Text scan: no "Dear/Sincerely/Leifer/Princeton/@/email". Named FLAG-ONLY candidate lives only in `COLLABORATION_PACKAGE_DRAFT.md §6`, not here. "Randi 2023" appears solely as a method-lineage **citation** (prior demonstrated stim+GCaMP rig), not an addressee — consistent with the already-cleared package. |
| 7 | Hard pre-conditions stated | **PASS** | §4 silencing-efficacy + SIGN pilot as "a gate, not an afterthought" (l.193–199); Cl⁻-reversal risk (Mahn 2016) + K⁺-opsin de-risk; "not demonstrated in the literature"; "B's own GCaMP must drop … sign must be confirmed." Also guardrail §7 l.270–272. |

---

## Honesty-audit summary

**The proposal is honest about the two load-bearing boundaries.** On **reconstruction-unproven**: it states
plainly and repeatedly that a successful result "would **not**, by itself, demonstrate whole-nervous-system
reconstruction or recover all biological synaptic weights" (§0 l.45–46), dedicates §6 to a WOULD/would-NOT split,
and lists "No whole-brain-emulation / reconstruction claim" as a binding guardrail (§7). No sentence implies
biological reconstruction is achieved or likely; no mind-uploading/WBE claim appears (the milestone is explicitly
"NOT 'fund the mind-uploading initiative'", §3 l.153). On **identifiability ≠ recovery**: it is explicit — "the
feasibility study shows the endpoint *constrains* the weight field, not exact-weight recovery" (§7 l.264–265),
"**sensitivity ≠ reconstruction**" (§2-G2 l.116–117; §6 l.247), and the closing line "identifiability ≠
reconstruction" (l.254); the ~100–300× is labeled "**simulation-only feasibility modeling on OBRI's own forward
model — NOT recovery of biological weights**" (§2-G2 l.112–113, §6 l.247). The asymmetric twin-FALSIFICATION frame
(`|f|≈1` falsifies; `f≈0` fails to falsify, never confirms) is preserved consistently and is **not** presented as
symmetric multi-model discrimination or as reconstruction.

**The single residual honesty gap** is directional, not categorical: the G2 identifiability *magnitude* is shown at
its most favorable (1.38 / ~100–300× / "near 1") without the two counterweights the feasibility review required
before this promotion — the honest over-27 median (~0.4) and the fact that the whole "signal" is defined by an
imposed weight prior and sits at threshold (needs ≥~1.6–2.7× fold uncertainty). That is a soft overclaim-by-omission
on the proposal's most externally-sensitive number (F1), correctable with two added figures and one sentence. It
does **not** rise to a reconstruction claim and does **not** make G2 read as a demonstrated result — G2's "hypothesis,
not result; simulation-only" framing is intact — which is why this is CHANGES-REQUIRED, not BLOCKER.

**No commit of any experiment; no outreach; nothing launched; DO-NOT-SEND stands. The proposal was not edited — the
director applies fixes.**

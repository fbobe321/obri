# EXP-FISH15-CLEM · DIRECTOR WORTH-IT ASSESSMENT — is unlocking Fish1.5 CLEM worth the owner's access effort?

**Status:** DESIGN / FEASIBILITY ASSESSMENT ONLY. No gated-data fetch, no CAVE auth, no bulk download,
no build, no run, no data committed (md only). This informs an **owner GATE decision**; it is not itself
a reconstruction. All dataset numbers are from OBRI's prior FISH00/FISH01 work (metadata + bounded OPEN
range-reads already performed and reviewed) and the cited publications. Access controls respected
throughout; no paywall/anti-bot bypass.

**The one director-level question:** given OBRI's hard-won lessons, if the owner spends the access effort
to unlock Fish1.5 (CAVE account for the whole ~62k-cell volume + the authors' per-ROI registered
coordinates), would the resulting experiment **clear the DECISIVE-POWER bar for a PIVOT-ALIGNED result**
— *measured biological function · individual-specific/same-animal reconstruction · causal prediction* —
that OPEN data cannot deliver? Or would it also land underpowered/inconclusive?

**Verdict (one line, detail in §4):** **WORTH-UNLOCKING = NO for a PIVOT-DECISIVE result; MARGINAL /
LOW-PRIORITY for a bounded correlational increment.** Fish1.5 is genuinely the single best *same-animal
co-registered EM+calcium* asset OBRI has identified, and its unlock is cheap — but at **N = 1 animal,
OBSERVATIONAL-only, with PREDICTED (size≠weight) synapses**, it cannot support the individual-specificity
control or the causal-intervention axis that define the pivot. Its ceiling is a cleaner *same-animal
held-out-RESPONSE structure→function correlation* (a better-controlled SNSR-01), not the causal +
individual-specific result the pivot calls decisive. The real pivot-aligned forward path remains **B1**
(owner-gated targeted-perturbation / measured-weight acquisition).

---

## 0. What FISH01 already established (build on this; do not redo it)

Prior OBRI Fish work, already run and independently reviewed — this assessment **extends** it:

- **EXP-FISH00** (`experiments/EXP-FISH00/fish_qual.json`, commit b5257a0) — data-access qualification.
  Confirmed by bounded OPEN reads: the released **301-neuron anterior-hindbrain evidence-accumulation
  circuit** (functional ΔF/F + author-assigned `functional_id` + proofread synaptic connectivity + the
  ANTs registration field) is **RUNNABLE_NOW_OPEN** (CC-BY-4.0, Zenodo 19231045); the **whole ~62,745-cell
  volume + live synapse queries are AUTH_GATED** behind an admin-created CAVE account on
  `lichtman_zebrafish_hindbrain @ proofreading.zetta.ai` (email `boulangerweill@fas.harvard.edu`). Flagged
  up front: **OBSERVATIONAL** (passive visual stimuli, no perturbation) → ceiling is held-out-RESPONSE, not
  causal; synapses are **PREDICTED (size-thresholded), size ≠ functional weight**; calcium ≠ spikes;
  same-animal/same-neuron YES, same-synapse-functional NO.

- **EXP-FISH01** (`experiments/EXP-FISH01/{exp_fish01.py,result_fish01.json}`, commit da31f9b; independent
  review `docs/research/FISH01_REVIEW.md` d9d2a70 — **STOP STANDS, exploratory negative stands, no
  BLOCKER/MAJOR, every number reproduced from cache**) — the first-result run on the OPEN 301-circuit:
  - **STEP-0 registration-reliability GATE did NOT pass** within the bounded budget: aligned soma residual
    median **5.33 µm ≈ inter-soma NN spacing 6.51 µm** (ratio **0.82**); strict-unambiguous-match fraction
    **0.40** on an n=10 subsample (pass rule needed n≥20 **and** frac≥0.6; failed both arms). The limiter:
    only a crude **Umeyama similarity** surrogate (scale 0.836) was affordable, **not** the real nonlinear
    ANTs warp — so 5.33 µm is a pessimistic **upper bound**. The gate can only *withhold* a claim, never
    manufacture one → the structure→function test was recorded **EXPLORATORY / gate-blocked**
    (`claim_accepted=False`).
  - **STEP-1 held-out-RESPONSE prediction (exploratory):** predict a held imaged neuron's 4-stimulus
    amplitude vector from its imaged presynaptic partners (n=70 testable). **real-connectivity r = 0.025**,
    CI **[−0.156, 0.183]**; class-matched-null median −0.001, **p(null ≥ real) = 0.357**; **weight-shuffle
    null median 0.028 > real 0.025**. i.e. a **weak, underpowered NEGATIVE** — real connectivity shows no
    advantage even over its own weight-shuffle — which does **not** license "connectome has no value."
  - Gate-4 class×class connectivity motif reproduced (registration-independent): 709 directed in-circuit
    edges, recurrent MI→MI excitation + contralateral inhibition, consistent with the paper.
  - **Honest ceiling:** held-out RESPONSE (same-animal), observational; **NOT** causal, NOT memory/identity,
    NOT synaptic-weight recovery. The paired whole-brain EM (biorxiv 2025.06.12.659365) is a **DIFFERENT
    fish** with no co-registered calcium.

**FISH01's own "Next for Fish" note:** get the authors' per-ROI registered coords (or budget the full ANTs
warp) to settle the gate at full sample, then CAVE-auth the whole volume to make unimaged partners testable.
**That note is exactly the unlock this assessment is evaluating** — and the decisive-power lens below is the
discipline FISH01 did not yet apply to it.

---

## 1. The pivot-aligned question Fish1.5 *could* answer that OPEN data cannot

OBRI's pivot moved the mission from "reconstruct missing recordings" (correlational) to **"predict
biological responses to WITHHELD causal interventions, individual-specifically, from measured function."**
Three axes must all be cleared for a result to be *pivot-decisive*: **(A) measured function · (B)
individual-specific / same-animal · (C) causal prediction** — on data OPEN sets cannot deliver.

Fish1.5's **one genuinely unique asset** — not present in any OBRI open set — is **same-animal,
same-neuron, co-registered EM STRUCTURE + functional CALCIUM at single-cell resolution.** Why the open
sets cannot match this:

| open set | why it is not same-animal co-registered structure+function |
|---|---|
| **DANDI:001075** (C. elegans, the SNSR/CELEGANS testbed) | function is same-animal, but the connectome is **Cook 2019 — a DIFFERENT set of animals**. Structure↔function is an **across-animal, name-indexed substitution**, not the same tissue. |
| **DANDI:000776** (Flavell) | whole-brain function, **no EM / no connectome** at all. |
| **Hydra** (Lovas & Yuste) | **no neuron identity, rank-~3 ensemble code** → NO-GO-TO-BUILD (`EXP-HYDRA-INDIV/DESIGN.md`). |

So the single reconstruction claim Fish1.5 *could* make testable that open data cannot: **"does the
SAME-ANIMAL, same-tissue measured connectome predict held-out functional responses better than a generic
/ class-matched network — with the across-animal-connectome confound that SNSR-01 carries REMOVED?"** That
is a real, unique, correlational increment. **But it clears only axis (A) and the same-animal half of (B);
it structurally cannot clear the individual-specificity control (one animal) or axis (C) (no
perturbation).** §4 is where that caps the verdict.

---

## 2. Real dataset structure (metadata + FISH00/FISH01 + cited publications; no gated fetch)

Specimen **`clem_zfish1`** — larval zebrafish (Danio rerio), anterior hindbrain. Sources: Zenodo
**10.5281/zenodo.19231045** (CC-BY-4.0) descriptor + OBRI's bounded OPEN reads (FISH00/FISH01);
**Boulanger-Weill et al.**, *"Correlative light and electron microscopy reveals synaptic motifs for
evidence accumulation in larval zebrafish"* (preprint **10.1101/2025.03.14.643363**;
`jboulanger91.github.io/fish1.5-release`).

| quantity | value (as found) | source |
|---|---|---|
| **N animals** | **N = 1** (`clem_zfish1`). The CLEM volume is **one** larval zebrafish — same-animal EM+function is N=1 by construction. A second, **independent whole-brain EM** fish exists (biorxiv 2025.06.12.659365) but is a **DIFFERENT animal with NO co-registered calcium** at this resolution. | FISH00 `same_animal:true`, `specimen_id`; FISH01 honesty block |
| EM cell bodies, whole volume | **~62,745** (AUTH-GATED; CAVE) | FISH00 |
| Functionally imaged, whole volume | **~15,017** (functional H5; centroids are gated at bounded budget) | FISH00 |
| **Proofread reconstructed neurons (OPEN)** | **301** (SWC/OBJ + `presynapses_mapped.csv` + `postsynapses_mapped.csv`) | FISH00 / FISH01 |
| Imaged+matched within the 301 circuit | **97** (`functional_id` assigned); **70** testable with an imaged presynaptic input | FISH01 counts |
| Functional recording | **ΔF/F, dt = 0.5 s, 160 samples (~80 s)**, 6 optical planes (12 µm spacing); stimulus ON ~20–60 s | FISH00 hdf5 schema |
| Stimulus conditions | **4 PASSIVE visual stimuli**: left/right random-dot motion (100% coherence) + left/right sine gratings | FISH00 |
| **Perturbation / causal data?** | **NONE.** Purely OBSERVATIONAL sensory-evoked activity. No optogenetic/ablation/neuron-targeted intervention. | FISH00, FISH01 `design_axis` |
| Connectome nature | **PREDICTED** synapses (size-thresholded, `size>44→valid`) on proofread skeletons. **Synapse size ≠ functional weight.** | FISH00 `same_vs_same` |
| Registration | ANTs cross-modal warp of functional centroids into the EM reference + author-assigned `functional_id` (nearest-soma). **No published single reliability number**; FISH01 measured residual ≈ inter-soma spacing. | FISH00, FISH01 STEP-0 |

**Two facts govern the whole verdict: N = 1 animal, and ZERO perturbation data.** Both are properties of
the dataset, not of the budget — **no unlock changes either.**

---

## 3. Apply the hard-won design discipline (the reasons OBRI's prior individual-function lines failed)

Pre-registering the nulls/controls a Fish1.5 experiment would need, against each lesson OBRI paid for:

1. **Geometry-vs-function confound (Flavell, `EXP-INDIV-FUNC`):** a unit's "predictability" came from
   shared population geometry, not individual function (Δ_pop ≤ 0). → A Fish1.5 held-out-RESPONSE test must
   beat a **population-average / shared-latent** predictor, not just chance. FISH01's population-average
   baseline (r_pop = 0.011) already sits on top of the real r (0.025) — the confound is live here too.

2. **Across-animal ceiling (CELEGANS / B1-FEAS):** across-animal reliability r≈0.11 vs intra-animal r≈0.61
   — idiosyncrasy ≈4.5× the reproducible signal. Fish1.5's **strength** is that it sidesteps this
   (same-animal), but its **cost** is that it cannot *measure* individual-specificity — see control #4.

3. **Low-rank-null trap (Hydra, NO-GO-TO-BUILD):** a held-out neuron predictable from a rank-~3 shared code
   gives a confounded "positive." → The decisive null is **class-matched + weight-shuffle + low-rank
   shared-latent**, all of which must be beaten. FISH01 already shows the **weight-shuffle null (0.028) ≥
   real (0.025)** on the open circuit — the exact Hydra-class warning sign.

4. **The individual-specificity control is UNDEFINED at N = 1 (fatal to axis B).** The decisive control for
   an *individual-specific* claim (Hydra GO-(ii), the C. elegans r=0.61/0.11 signature) is the
   **mismatched-animal** contrast: the same model must do *worse* on a foreign animal's held-out neurons.
   **With one co-registered animal there is no foreign animal to run it on.** The second EM fish has no
   matched calcium; across-fish neuron correspondence in hindbrain is not stereotyped/named the way
   C. elegans is. So "individual-specific reconstruction" is **not identifiable in Fish1.5** — only
   "same-animal structure→function prediction," a strictly weaker claim.

5. **Decisive-power requirement (SNSR-03 retired; `EXP-SNSR-03_REVIEW.md`):** a build is correctly RETIRED
   when **every live outcome routes to the same forward action** / the decisive estimand is unidentifiable
   or INCONCLUSIVE at the available N. This is the bar the verdict must meet.

6. **The registration gate is the *entry* gate (FISH01 STEP-0).** Even the correlational test cannot be an
   accepted claim until single-cell functional-ROI↔EM-soma matching is shown unambiguous (residual ≪
   inter-soma spacing on n≥20). FISH01 failed it with a similarity surrogate; the unlock (author coords /
   full ANTs warp) is what would settle it.

---

## 4. THE DECISIVE-POWER VERDICT

### WORTH-UNLOCKING for a PIVOT-DECISIVE result: **NO.**

Score Fish1.5 (even fully unlocked: CAVE whole-volume + settled registration) against the three pivot axes:

| pivot axis | Fish1.5 fully unlocked | binding reason |
|---|---|---|
| **(A) measured function** | **YES** | same-animal ΔF/F is measured function. |
| **(B) individual-specific / same-animal** | **HALF** — same-animal YES; **individual-SPECIFIC NO** | **N=1** → the mismatched-animal control (control #4) cannot be run → the specificity claim is unidentifiable. |
| **(C) causal prediction** | **NO** | **observational-only**; held-out RESPONSE, never held-out INTERVENTION. The pivot's defining move (correlational → causal) cannot be made here. |

Both failing axes are **structural dataset properties (N=1, no perturbation), which no access unlock
changes.** On top of that, two intrinsic ceilings persist after any unlock: synapses are **PREDICTED
(size ≠ weight)** — so even a clean positive is a structure→function *correlation*, not measured-weight
reconstruction — and **calcium ≠ spikes**. And FISH01's own exploratory run already leans **negative**
(real r=0.025 ≤ weight-shuffle null 0.028; p(class-null ≥ real)=0.357) — the connectivity signal in the
observational, predicted-synapse regime is near the noise floor before any registration fix.

**Every live outcome of a fully-unlocked Fish1.5 held-out-RESPONSE experiment routes to the same place
(the SNSR-03 retirement pattern):**
- *Clean positive* → "same-animal structure predicts held-out responses above class/weight/low-rank nulls"
  = a **cleaner, same-animal SNSR-01** — still correlational, still N=1, still predicted-synapse. It does
  **not** cross into causal or individual-specific territory. Scientifically real, but **not the
  pivot-decisive result OPEN data can't deliver** — it is the *same evidence class* as SNSR-01, with the
  across-animal confound removed.
- *Bounded negative* → "same-animal measured connectivity adds no held-out-RESPONSE value above nulls" —
  reinforces the mission's standing conclusion (wiring diagram insufficient; the signal is in measured
  functional/molecular layers), consistent with the 3 CELEGANS negatives.
- *Inconclusive* (the FISH01-observed tendency, r≈0.025 with CI straddling 0) → "open/observational ceiling
  binds" — again the standing conclusion.

None of the three branches yields a causal or individual-specificity-controlled result. So as a bid for a
**pivot-decisive** result, unlocking Fish1.5 does **not** earn its keep. **This is a disciplined NO, and it
tightens (does not contradict) the Hydra doc's hand-off** — Hydra correctly named Fish1.5 as the *best
remaining same-animal asset*, but the harder-won decisive-power lens shows that "best remaining" still
falls below the pivot bar at N=1 / observational.

### WORTH-UNLOCKING for a BOUNDED CORRELATIONAL INCREMENT: **MARGINAL / LOW-PRIORITY (only if explicitly scoped).**

There is exactly one honest reason to unlock anyway, and it must be labeled as what it is — **not** a
reconstruction, **not** pivot-decisive: Fish1.5 is the **only** way to ask *"does SAME-ANIMAL, same-tissue
measured connectivity beat the across-animal-connectome confound that SNSR-01's positive carries?"* That
question is unique to this dataset and the unlock cost is low. If — and only if — the owner wants that
specific correlational increment, the pre-registered decisive design is:

- **The experiment.** On the registration-settled circuit scaled by the CAVE whole-volume connectome
  (so a held imaged neuron is predicted from **all** its anatomical inputs, incl. previously-unimaged
  partners — the FISH01 n=70 limiter lifts), run the leave-one-neuron-out held-out-RESPONSE test:
  real same-animal connectivity vs **population-average + class-matched + weight-shuffle + rank-d
  shared-latent** nulls. CPU-scale (FISH01 ran bounded on CPU); **design → independent review → freeze →
  run — NOT an immediate GPU launch.**
- **Entry gate (hard):** STEP-0 registration must pass (n≥20 matched, residual < 0.5× next-soma distance,
  unambiguous frac ≥ 0.6) on the author per-ROI coords / full ANTs warp. If it fails again → STOP (FISH01
  conclusion stands).
- **GO rule:** real-connectivity amp-correlation beats **all four** nulls with an animal-free cluster
  (bootstrap over neurons) CI excluding 0 **and** a pre-registered MDE reached. Reading: "same-animal
  structure→function prediction above the across-animal/generic confound" — **correlational, bounded,
  explicitly not causal/not individual-specific.**
- **BOUNDED-NEGATIVE-DECISIVE rule:** place a tight upper bound (< pre-set δ_equiv) on the real-vs-null
  gap → "same-animal measured connectivity adds no held-out-RESPONSE value above the confound" — a clean,
  decision-relevant negative.
- **Minimal owner access to provide:** (1) **CAVE account + token** on `lichtman_zebrafish_hindbrain @
  proofreading.zetta.ai` (email `boulangerweill@fas.harvard.edu` via the authors' Google form; ~a few min,
  acceptance-of-terms not a purchase — same pattern as `docs/biological_pivot/OWNER_DATA_UNLOCKS.md`); and
  (2) the **authors' per-ROI ANTs-registered functional coordinates** (or sign-off to spend the budget to
  apply the OPEN `ANTs_dfield_inverse.nii.gz`, 1.75 GB, to settle STEP-0). Nothing requires purchase; all
  CC-BY.
- **Honest ceiling even on GO:** held-out RESPONSE, same-animal, **correlational**. NOT causal, NOT
  individual-specific (N=1), NOT measured-weight (predicted synapses), NOT memory/identity, calcium≠spikes.

**Priority call:** because the best case is "cleaner SNSR-01" and FISH01's exploratory run already leans
negative, this increment is **low-priority** relative to B1. Unlock it only if the owner specifically values
the same-animal-vs-across-animal confirmation; do **not** unlock it expecting a pivot-decisive result.

### Why B1 is then the real forward path

The pivot-aligned axes Fish1.5 cannot clear — **causal prediction (C)** and **individual-specificity (B)**
— are exactly what **B1** targets: owner-gated **targeted-perturbation / measured-weight acquisition**
(`EXP-WORM/B1_FEASIBILITY_STUDY.md`: property-addition, noise-ceiling, model-expansion), where an actual
intervention or a measured functional weight — not a passive sensory response on predicted synapses — is
the held-out quantity. Both the **SNSR-03 review** ("the forward path is the owner-gated B1 causal-2-hop
acquisition in every branch") and the **Hydra NO-GO** independently route here. Fish1.5's bounded
correlational unlock is a *complement* to SNSR-01, not a substitute for B1 — and the owner's pivot-decisive
spend belongs on B1.

---

## 5. Discipline / what was and was NOT done

Metadata + literature + OBRI's own prior reviewed artifacts only. **No gated-data fetch, no CAVE auth, no
bulk download, no paywall/anti-bot bypass, no build/run, no data committed** (md only). All dataset
structure rests on FISH00/FISH01 (already-performed bounded OPEN reads, independently reviewed) + the cited
Boulanger-Weill et al. publication; where whole-volume structure can't be confirmed without the gated data,
that is stated and the verdict rests on the cited publications + FISH01's prior findings. **Finding/
designing ≠ a result.** This informs an owner GATE decision; it is not itself a reconstruction.

*Sources: Zenodo 10.5281/zenodo.19231045 (CC-BY-4.0); Boulanger-Weill et al. preprint 10.1101/2025.03.14.643363
(`jboulanger91.github.io/fish1.5-release`); independent whole-brain EM biorxiv 2025.06.12.659365 (different
fish). Prior OBRI work: `experiments/EXP-FISH00/fish_qual.json`, `experiments/EXP-FISH01/` (+ `docs/research/
FISH01_REVIEW.md`), `experiments/EXP-HYDRA-INDIV/DESIGN.md`, `experiments/EXP-SNSR/` (SNSR-01 RESULT,
SNSR-03 REVIEW, SNSR_ASSESSMENT), `experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md`,
`docs/biological_pivot/OWNER_DATA_UNLOCKS.md`.*

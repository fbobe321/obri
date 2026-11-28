# BWSI-06B — Release-Signature Recoverability: candidate catalogue + in-silico recovery design & power pre-test

**OBRI / BWSI Phase II refinement EXP-BWSI06B (P0).** 2026-11-17. `.venv/bin/python`.
Part A machine-readable: `experiments/EXP-BWSI06B/release_signature_catalogue.json`.
Part B code + result: `experiments/EXP-BWSI06B/exp_bwsi06b_power.py`,
`experiments/EXP-BWSI06B/result_bwsi06b_power.json`. Tests: `tests/test_bwsi06b.py`.
Builds on **BWSI-05** (`docs/research/BWSI05_PRESERVATION_MATRIX.md`, sources S01–S27),
**BWSI-06** (`docs/research/BWSI06_LIVING_TO_PRESERVED_DESIGN.md`), and the **BWSI-08**
scope-correction note (`docs/BWSI08_CHECKPOINT_SCHEMA.md` §scope-correction). Mirrors the
method-validation discipline of **PL17** (recovery/power/FPR) and **HUM10** (identifiability).

> **Honesty boundary (load-bearing, read first).** This document **FRAMES AN OPEN QUESTION**.
> BWSI-04 showed an *irreducible-release-variance assumption in our MODELS* prevents recovery;
> BWSI-05 showed release probability has *no demonstrated static structural correlate in the
> current literature*. **Neither establishes that REAL biological release probability lacks a
> recoverable molecular/structural signature.** Part A is **literature synthesis (external)**;
> Part B is **in-silico method validation on synthetic, LABELED data**. **Neither establishes
> that real release IS recoverable OR that it is NOT.** `e3_biological = not_evaluable`;
> **Question A is DATA-BLOCKED**; **no mind-upload claim**. Every effect size in Part B is
> **ASSUMED and flagged** — no biological effect size is asserted as known; no DOI or biological
> number is invented (all 12 new DOIs verified via Crossref 2026-11-17). This is **design +
> method validation**, **not** authorization to run wet-lab experiments, **not** outreach
> (collaborator/correspondence stays owner-gated).

---

## 0. The reframe (why this document exists)

BWSI-06 (§5 M2) carried release-probability recovery as a **"designed hard negative"** — expected
to fail. The director/user scope-correction (BWSI-08) is load-bearing: **that framing over-reads
BWSI-04/05.** The right framing is the **PRIMARY RECOVERABILITY HYPOTHESIS**:

> *Can the functional information stored in a real synapse — specifically its presynaptic release
> probability Pr — be measured after preservation, via a molecular/structural signature?*

This is the central OBRI question, and it is **open**. The release null (no recoverable signature)
is the **fallback outcome**, not the premise. Part A shows the null is **untested** by cataloguing
real Pr-correlated, preservation-survivable candidate signatures. Part B builds and pre-validates
the statistic that would **test** recoverability, and maps the regime where a real signal — if it
exists — is detectable vs hopeless.

---

## Part A — Candidate release-signature catalogue (literature-grounded)

Full records (per-feature: living Pr-correlation + direction, post-preservation measurability +
modality, preservation evidence, UNKNOWN/risk, classification, verified citations) are in
`release_signature_catalogue.json`. **12 new release-specific DOIs verified via Crossref
2026-11-17**; 10 preservation anchors reused from BWSI-05's verified set. Pr-correlation
**directions** are from title/abstract scope; specific **quantitative effect sizes are tagged
PENDING-fulltext and not asserted as known**.

### A.1 Classification summary

| Signature | Living Pr-correlation (direction; VERIFIED) | Post-preservation modality | Preservation evidence | Class |
|---|---|---|---|---|
| **Active-zone AREA** | Pr **scales with AZ size** (Holderith 2012); AZ area ↔ docked#/RRP (Schikorski & Stevens 1997) | EM/FIB-SEM, SDS-FRL, array tomo | morphology recoverable but **prep-dependent value** (S02/S03); cryo near-native | **PLAUSIBLY-RECOVERABLE** |
| **Ca_v2.1 NUMBER / AZ** | Ca_v2.1# scales with AZ & Pr (Holderith 2012; Karlocai 2021; Rebola 2019) | **SDS-FRL** (same ~1-gold/receptor modality as S11) | receptor/channel count recoverable at single-synapse scale (S11) | **PLAUSIBLY-RECOVERABLE** |
| **Munc13-1 release-site count** | weight set by #Munc13-1 assemblies (Sakamoto 2018); site variability → Pr heterogeneity (Karlocai 2021) | SDS-FRL / STED / ExM / array tomo | protein identity+count retained (S05/S07/S09, S11) | **PLAUSIBLY-RECOVERABLE** |
| **RIM content / nanoclusters** | RIM tethers Ca_v, sets Ca_v density + docking + Pr (Kaeser 2011; Han 2011); RIM1 nanocolumn (Tang 2016) | SDS-FRL / ExM / STORM | scaffold identity/location retained (S05/S07/S09) | **PLAUSIBLY-RECOVERABLE** |
| **Ca_v2–sensor COUPLING distance** | tight coupling → high Pr (Nakamura 2015; Rebola 2019; Liu & Kaeser 2019) | SDS-FRL double-label, cryo-ET, STORM | positions measurable but **nm geometry at resolution edge**; fixation distorts (S02) | MEASURABLE-BUT-UNVALIDATED |
| **Bassoon / ELKS / RIM-BP scaffold** | indirect (AZ cytomatrix; Südhof 2012) | array tomo / ExM / MAP | identity/location retained (S05/S07/S09) | MEASURABLE-BUT-UNVALIDATED |
| **Cleft geometry / nanocolumn alignment** | tunes quantal efficacy (Tang 2016); periodic cleft complexes (Zuber 2005) | cryo-ET, STORM/ExM | **cryo-only** near-native; chem fixation collapses ECS ~6× (S02) | MEASURABLE-BUT-UNVALIDATED |
| **Docked / RRP vesicle COUNT** | docked = primed/releasable (Imig 2014; Schikorski & Stevens 1997) | EM/FIB-SEM (HPF for native) | **docked state TRANSIENT, refills in ms** (S17 Kusick; S15 Watanabe); chem alters counts (S02) | **LIKELY-LOST** |
| **SNARE / Synaptotagmin / Syntaxin levels** | weak as static level; Pr needs assembly/conformation (Jahn & Fasshauer 2012) | array tomo / ExM / MAP | identity/level retained; **assembly/conformation NOT** (U3) | **LIKELY-LOST** |
| **Postsynaptic AMPAR number** *(control)* | postsynaptic factor (quantal size), **not** a release signature | SDS-FRL (S11), SEP-GluA1 | strongest structure→weight bridge that survives (S11) | PLAUSIBLY-RECOVERABLE *(covariate)* |

### A.2 Top PLAUSIBLY-RECOVERABLE release signatures (the set BWSI-06 should measure)

1. **Active-zone area** — Holderith et al. 2012 (Nat Neurosci 15:988–997, doi 10.1038/nn.3137):
   *Pr scales with the size of the active zone*; the single strongest, most directly-stated
   AZ-size↔Pr result, with co-scaling Ca_v2.1 number.
2. **Ca_v2.1 (P/Q) channel number per AZ** — same Holderith 2012; Karlocai et al. 2021
   (eLife 10:e67468, doi 10.7554/eLife.67468); Rebola et al. 2019 (Neuron 104:693–710,
   doi 10.1016/j.neuron.2019.08.014). Countable by the exact SDS-FRL modality already validated
   for single-synapse receptor counting (BWSI-05 S11).
3. **Munc13-1 release-site count** — Sakamoto et al. 2018 (Nat Neurosci 21:41–49,
   doi 10.1038/s41593-017-0041-9): *synaptic weight set by Munc13-1 supramolecular assemblies*;
   Karlocai 2021: between-site Munc13-1 variability underlies release heterogeneity.
4. **RIM content / nanoclusters** — Kaeser et al. 2011 (Cell 144:282–295,
   doi 10.1016/j.cell.2010.12.029) and Han et al. 2011 (Neuron 69:304–316,
   doi 10.1016/j.neuron.2010.12.014): RIM determines Ca_v density and vesicle docking.

**The honest point.** Each of these is (a) a **count/identity/area** quantity — the class
BWSI-05 shows preservation *does* retain (Rows B, D, F) — and (b) **Pr-correlated in living
tissue**. What is missing for **every** candidate is the decisive same-synapse step: no study has
measured one of these on preserved tissue and **validated it against that synapse's withheld
living Pr** (BWSI-05 U1/U2/U7). The **docked-vesicle transience** result (U2, S15/S17) is the
strongest a-priori case for LIKELY-LOST, but it applies to the **dynamic docked state**, *not* to
the **static release-site capacity** (AZ area, Ca_v number, Munc13-1/RIM count) — which is why the
blanket "release is a designed null" framing is an over-read. **The release null is UNTESTED.**

---

## Part B — In-silico recovery-analysis design + power pre-test (the non-blocked contribution)

### B.1 The recovery statistic (what a real experiment would compute)

Multivariate OLS of **withheld living Pr** on the **preserved candidate signatures** plus the
**postsynaptic factor** `q` (receptor count — itself recoverable, S11), fit on a **TRAIN** split
and scored on **DISJOINT TEST** synapses by **held-out partial Spearman ρ(pred, Pr | q)**.
Controlling for `q` in both the regression and the score enforces *"predicts Pr **beyond** the
postsynaptic/size confound."* The signature model must beat **two baselines**: population-average
(ρ = 0) and **anatomy-only** (AZ area + `q`). Decision rule: **reject the release null iff the
held-out statistic exceeds τ = 0.95 quantile of the statistic under the NULL** (no signature
carries Pr information) — nominal one-sided **FPR = 0.05 by construction**. Leakage guards mirror
BWSI-04/PL17: disjoint train/test synapses, confound controlled, τ calibrated on independent null
draws, and **size-tracking decoy signatures** included so the test cannot be fooled by "big
synapse" structure.

### B.2 The synthetic generator (LABELED; all effect sizes ASSUMED)

Per synapse: latent standardized true Pr `zPr`, and postsynaptic factor `q` correlated with `zPr`
at an **ASSUMED** anatomical ρ_pq = 0.3. Of K = 6 candidate signatures, **m = 3 are PLANTED**
(partial loading `a` on `zPr` beyond `q`, plus a size cross-loading) and 3 are **decoys** (load on
`q`/size only — zero Pr information). Preservation + measurement model: each signature keeps a
fraction **`f`** of its variance (the rest replaced by noise) and gets measurement noise **`σ`**,
so the effective partial correlation with Pr attenuates to **≈ `a`·√`f` / √(1+`σ`²)**. The sweep
asks: *if real Pr has a pre-preservation signature of strength `a`, measured with noise `σ`,
surviving preservation at fraction `f`, can the design detect it, and at what N?* **Every one of
`a`, `f`, `σ`, ρ_pq is an ASSUMPTION** standing in for the unknown biology BWSI-06 would measure.

### B.3 Results (deterministic; seed 20261117; runtime ≈ 38 s; B = 300 draws/cell)

**Power surface — assumed partial effect `a` × synapse count N** (reference σ = 0.3, f = 0.6;
FPR calibrated, surface mean 0.056, range 0.023–0.103):

| `a` \\ N | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|
| **0.1** (very weak) | 0.07 | 0.10 | 0.10 | 0.27 | 0.50 |
| **0.2** (weak) | 0.10 | 0.19 | 0.50 | 0.81 | 0.99 |
| **0.3** (moderate) | 0.31 | 0.49 | **0.89** | 0.98 | 1.00 |
| **0.5** (strong) | 0.55 | 0.93 | 1.00 | 1.00 | 1.00 |
| **0.7** (very strong) | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 |

**Minimum N for 80% power** (reference σ, f): `a`=0.7 → N≈50; `a`=0.5 → ≈100; `a`=0.3 → ≈200;
`a`=0.2 → ≈600; **`a`=0.1 → not reached by N=1200 (hopeless at this σ,f).**

**Power vs preservation-survival fraction `f`** (the recoverability axis; `a`=0.3, N=200, σ=0.3):
f=0.1 → **0.18**, f=0.25 → 0.43, f=0.5 → 0.83, f=0.75 → 0.94, f=1.0 → 0.99. **This is the decisive
axis:** even a genuine moderate living signal (`a`=0.3) becomes **undetectable (power ≈ FPR floor)
once preservation scrubs it below ~25% survival**, and becomes reliably detectable above ~50%.

**Power vs measurement noise `σ`** (`a`=0.3, N=200, f=0.6): σ=0.1 → 0.85, σ=0.3 → 0.86, σ=0.6 →
0.82, σ=1.0 → 0.63, σ=1.5 → 0.33. Moderate imaging noise is tolerable; heavy noise (σ≳1) erodes
power faster than it inflates FPR.

### B.4 Feasibility verdict

- **Feasible (power ≥ 0.8):** assumed partial effect `a` ≳ 0.3 **and** preservation-survival
  `f` ≳ 0.5 at the achievable single-preparation scale (N ≈ 100–300 synapses, within BWSI-06 §13's
  3–5 preps × ~100 synapses). For `a` ≈ 0.5 (strong), N ≈ 100 suffices; for `a` ≈ 0.2 (weak),
  N ≈ 600 (multi-preparation) is required.
- **Hopeless (power ≈ FPR floor):** assumed `a` ≲ 0.1 **or** preservation-survival `f` ≲ 0.25 —
  i.e. a weak living signature, **or** a real signal that preservation largely destroys. In this
  regime the design **cannot distinguish recoverable from null**, so a null result there is
  **"not detectable at this N," not "proven absent"** — it bounds ρ from above.
- **Calibration:** realized FPR tracks the nominal 0.05 across the surface; the null statistic is
  centred at ≈0 (controlling for `q` removes the size confound); planted-vs-null medians separate
  cleanly in the feasible regime (e.g. reference `a`=0.3,N=200: planted median 0.31 vs null 0.00).

**Whether REAL Pr sits in the feasible or the hopeless regime is DATA-BLOCKED** — it depends on the
true biological `a` (unknown, = what BWSI-06 measures) and the true per-signature preservation
survival `f` (unknown; BWSI-05 bounds it only qualitatively: count/identity high-f, transient
docked-state low-f). This pre-test establishes only that **the statistic works and the design has
power where a recoverable signal of plausible strength would live.**

---

## 3. What this does / does not establish

**Does:** (A) catalogue, from verified literature, the release-site signatures that correlate with
Pr in living tissue and belong to the preservation-survivable count/identity/area class — showing
the release null is **untested**, not proven, and naming the four best PLAUSIBLY-RECOVERABLE
candidates (AZ area, Ca_v2.1 number, Munc13-1 release-site count, RIM content). (B) specify and
**pre-validate** the recovery statistic (held-out partial-ρ, baseline-beating, leakage-guarded) and
map its power surface over assumed effect size, measurement noise, preservation-survival, and N.

**Does not:** answer **Question A**. Part A is external literature (correlation in *living* tissue
≠ recoverable from the *same preserved* synapse). Part B is synthetic method-validation with
**ASSUMED** effect sizes — it **proves neither recoverability nor the null**. `e3_biological =
not_evaluable`; Question A **data-blocked**; **no OBRI biological-validity claim; no mind-upload
claim.** Not authorization for wet-lab experiments; collaborator/correspondence remains owner-gated
(drafts only, not sent).

**Highest-value next step (unchanged from BWSI-08, now sharpened):** measure the four
PLAUSIBLY-RECOVERABLE signatures on preserved tissue against the **same synapse's withheld living
Pr** (the BWSI-06 Tier-1 pipeline), framed as the **primary recoverability test** with the null as
the fallback. The power pre-test says this is **feasible at single-preparation N if the true living
signature is moderate (ρ ≳ 0.3) and preservation retains ≳ half of it** — and quantifies exactly
how a null result must be reported (an upper bound on ρ, not a proof of absence).

---

## QUALIFICATIONS from independent review #2 (director, 2026-11-17; see `BWSI06B_REVIEW.md` [218c469])
The in-silico method validation reproduces and is leak-free (FPR 0.056; genuine hopeless regime =
anti-triviality), but the step from *"the statistic works"* to *"feasible at single-preparation N"*
**needs three qualifications** — the min-N surface in §B is a **BEST CASE**:
1. **Co-measurement is not a demonstrated capability (MAJOR).** SDS-FRL is **terminal** (solubilizes
   the unfractured membrane / digests the tissue → a 2-D replica), so the presynaptic release
   signatures (AZ face area + Caᵥ2.1 + Munc13-1 + RIM) can plausibly be multiplexed on **one replica**
   — that is the realistic unit — but the postsynaptic AMPAR count `q` (opposite cleft leaflet) and any
   EM-only signature **cannot** be added on the *same* synapse, and the per-synapse **co-registration to
   that synapse's prior living Pr is an open, undemonstrated challenge** (fragmented, landmark-poor
   replicas; Holderith 2012 itself bridged AZ-area↔Pr at the **population** level, not a per-synapse
   co-measured vector).
2. **The design is therefore forced toward population-level / AZ-area-bridged inference** for anything
   beyond the presynaptic replica subset — which breaks the per-synapse partial-correlation unit the
   power surface assumes, lowers effective per-synapse information, and means **the co-measured N the
   curves assume is not actually obtained**. (This is an *under-propagated* known risk — BWSI-06 §3/R1
   already flags single-synapse re-ID as unestablished — not a hidden error.)
3. **Latent-size confound (MAJOR).** The sim partials only the *measured* postsynaptic factor `q`; a
   latent synapse-size variable plausibly drives signatures, Pr, AND `q`, so residual size-mediated
   covariance is read as recovered Pr → **apparent per-synapse recovery is inflated; the real min-N is
   larger** than the surface states.
Minor: the effective-ρ label omits a √(1−ρ_pq²)≈0.95 factor (~5% optimistic, descriptive only); the
"anatomy-only" baseline is a planted column, not a pure confound baseline. **Net: the catalogue and the
powered-test *structure* stand; the single-preparation feasibility numbers are an optimistic ceiling,
and the realistic path is the presynaptic multiplexed-SDS-FRL subset + population-level bridging unless
the same-synapse re-ID/co-registration problem is solved — exactly the methods reality a wet-lab
collaborator must resolve.**

# FLY_PLASTICITY_DATA — data-availability audit for OBRI PRD v2.1 (PL03)

**Date:** 2026-11-13 · **Owner:** biological-literature/data agent · **Blocks:** EXP-PL03
(held-out biological plasticity prediction) · **Rule audited against:** PRD v2.1 §3 data-access
rule + §13 safeguards.

> **Headline (honest bound):** Of the four v2.1 reference papers, **none provides publicly
> retrievable raw/source quantitative data** as of this audit. Three state "available on
> reasonable request"; the fourth (Stahl) *advertises* a Dryad deposit that is **verified NOT
> publicly accessible** (registered DOI, zero published versions, downloads 401, landing 404).
> **Therefore a genuine RAW-data held-out biological plasticity test is NOT achievable from the
> public record for any of the four.** PL03 must be **summary-qualified** (digitized-from-figure
> or published scalar summaries), or gated on a successful data request to a corresponding author.
> This is a *valid, bounding result* — it defines exactly what PL03 can and cannot claim.

Verification method: WebFetch of the PMC/eLife/eNeuro/J-Physiol full texts for the Data
Availability statements; eLife + Dryad + DANDI JSON APIs probed with
`.venv/bin/python` (urllib range/HEAD/GET); nothing downloaded in bulk.

---

## Per-paper verdicts

### 1. Davidson, Kaushik & Hige 2023 — eNeuro (THE PL03 priority)
"Dopamine-Dependent Plasticity Is Heterogeneously Expressed by Presynaptic Calcium Activity
across Individual Boutons of the Drosophila Mushroom Body." doi 10.1523/ENEURO.0275-23.2023 ·
eNeuro 10(10) · PMC10616905.

- **Data-access verdict: PLOT-ONLY / ON-REQUEST.** Data-availability statement (verbatim):
  *"All data generated in this work will be shared on reasonable request to the corresponding
  author."* No DANDI/Zenodo/figshare/Dryad/GEO/OSF/GitHub deposit. Extended Data Figs 2-1, 5-1,
  6-1 are **EPS plots**, not data files. No per-bouton source tables.
- **What is measured (the v2.1 "bidirectional magnitude-dependent" target):** in compartment
  **γ5** (also β′2; γ4/γ2/γ1pedc/peduncle as controls), after **odor↔PAM/PPL1-DAN pairing**:
  individual KC **presynaptic boutons** split by initial response strength — **strongly
  responding boutons DEPRESS, weakly responding boutons POTENTIATE** (Ca²⁺); and **Ca²⁺ ≠
  ACh-release** (release measured separately). Sensors: GCaMP6f/6s, jGCaMP7f (Ca²⁺), ACh3.0
  (release). DANs: PAM (VT-006202-LexA), PPL1 (VT-45661-LexA).
- **N / conditions:** per-bouton Ca²⁺ **263 paired boutons (N=10 flies)** vs **222 odor-only
  boutons (N=11)**; ACh release γ5 N=14; MBON-γ5β′2a N=12; bulk KC Ca²⁺ N=11; genetic controls
  N=11. Conditions = paired / odor-only / reversal / genetic control. Key stats: γ5 ACh-release
  depression p=0.0020; MBON depression p=0.0004.
- **Extractable targets & fidelity:** the signature strong-depress/weak-potentiate split, the
  Ca²⁺-vs-ACh divergence, and neighboring-compartment divergence are **digitizable only from
  the figure scatter/bar plots** (summary fidelity) — raw per-bouton traces are not public.
- **Held-out candidates:** odor-only vs paired; reversal; untargeted control compartments;
  strong-vs-weak bouton partition.
- **LIMITATION (decisive for PL03):** PL03's pivotal target (why strong boutons depress & weak
  potentiate; Ca ≠ ACh) exists **only as published plots** in the public record. A raw held-out
  test requires either (a) a data request to corresponding author **Toshihide Hige** (UNC), or
  (b) figure digitization — which risks the PRD §13 trap of "crediting signs/trends used to pick
  the rule." **Cannot be a genuine raw held-out biological test from public data alone.**

### 2. Stahl et al. 2022 — eLife (compartment-graded bidirectional ACh release)
"Associative learning drives longitudinally graded presynaptic plasticity of neurotransmitter
release along axonal compartments." eLife 11:e76712 · PMID 35285796 · PMC8956283.

- **Data-access verdict: ADVERTISED DEPOSIT, VERIFIED NOT PUBLIC (effectively plot-only).**
  Paper + eLife metadata state: *"Raw data have been deposited to Dryad under
  https://doi.org/10.5061/dryad.dfn2z353h."* **This deposit does not resolve to data:**
  - `doi.org/10.5061/dryad.dfn2z353h` → HTTP **404**; Dryad landing pages → **404**.
  - Dryad API `datasets/doi:10.5061/dryad.dfn2z353h` → internal id **82163**, message
    *"Identifier cannot be viewed. Either you lack permission to view it, or it is missing
    required elements."*; **versions count = 0**.
  - Download endpoint → **401 Unauthorized** (bearer token required); Dryad title search → **0
    hits**. eLife API attaches **no** per-figure source-data files.
  → The DOI was registered but the dataset is unpublished/embargoed/withdrawn. See
  `data-manifests/stahl2022_dryad.yaml`.
- **What is measured:** GRAB-ACh **CS+:CS- release ratio** per γ compartment (γ1→γ5, β′1, α/β).
  **Appetitive** conditioning → potentiation proximal (γ1–γ3) grading to **depression distal
  (γ5)**, linear along the axon; **aversive** reverses sign in γ2–γ3. Potentiation requires
  Ca_V2.1 (cacophony). N=27 appetitive, 27 aversive, 12 perturbation flies.
- **Extractable targets & fidelity:** the γ1→γ5 **sign gradient** + appetitive↔aversive
  **reversal** = the best-STRUCTURED held-out shape among the four, but currently only at
  **digitized compartment-mean ± error** fidelity (figures) unless the Dryad deposit is unlocked.
- **LIMITATION:** the one paper that *claims* raw deposit has an **inaccessible** deposit → raw
  held-out test blocked pending a Dryad-curator / author (S.M. Tomchik) request.

### 3. Handler et al. 2019 — Cell (timing-dependent sign; DopR1/DopR2)
"Distinct Dopamine Receptor Pathways Underlie the Temporal Sensitivity of Associative Learning."
Cell 178(1):60–75.e19 · PMID 31230716 · doi 10.1016/j.cell.2019.05.040.

- **Data-access verdict: PLOT-ONLY / ON-REQUEST.** Data/Code statement (verbatim):
  *"Customized MATLAB and Python scripts, C software, CAD files, and data in this paper are
  available upon request to the Lead Contact."* No repository/accession.
- **What is measured:** KC-axon (MB) plasticity whose **sign is set by odor↔DA relative
  timing** — forward (odor→DA) vs reverse (DA→odor) pairings yield **opposing** depression/
  potentiation; **DopR1 (→ synaptic depression) and DopR2 (→ potentiation)** couple to distinct
  second messengers, giving a bidirectional timing-tuning curve. Trial-by-trial write/reverse of
  learned odor attraction.
- **Extractable targets & fidelity:** the **plasticity-sign-vs-timing-offset curve** and the
  DopR1/DopR2 dissociation are **digitizable from figures only** (summary fidelity).
- **LIMITATION:** raw imaging not deposited; timing-tuning curve available only as published
  plots + on-request. Supplies the "timing sets the sign" constraint at summary level.

### 4. Yamada et al. 2024 — J Physiol (cAMP/cGMP bidirectional LTP/LTD; clean ephys)
"Cyclic nucleotide-induced bidirectional long-term synaptic plasticity in Drosophila mushroom
body." doi 10.1113/JP285745 · PMID 38488688 · PMC11068490.

- **Data-access verdict: PLOT-ONLY / ON-REQUEST — but clean, low-dimensional scalar summaries.**
  Statement (verbatim): *"All original data generated in this work are fully available to be
  shared upon reasonable request to the corresponding author."* No repository/accession.
- **What is measured:** **whole-cell voltage-clamp** at **KC → MBON-γ1pedc** output synapses
  (+ G-Flamp1 cAMP imaging). **LTD:** DA+KC-activation ≈ **−55% EPSC, PPR +91%**;
  forskolin+KC ≈ **−61% EPSC, PPR +72%** (cAMP/PKA, presynaptic). **LTP:** sGC agonist
  BAY 41-2272 + KC (×3) ≈ **+78% EPSC, PPR −25%** (cGMP, presynaptic). N = 5–7 per condition.
  Forskolin alone insufficient → requires **coincident KC activation**.
- **Extractable targets & fidelity:** the effect sizes are **few, scalar, and well-defined**
  (mean ± SEM EPSC %, PPR direction) — usable **without digitization ambiguity** as *justifiable
  published summaries* per §3. The PPR change pins the **presynaptic locus** (a mechanistic
  cross-check independent of EPSC magnitude).
- **LIMITATION:** raw traces not deposited; but unlike the imaging papers, the published
  summaries are precise enough to serve as direct scalar targets without figure digitization.

---

## PRD v2.1 §3 compliance note
Per §3: plotted/summarized results are **not** treated here as raw quantitative targets. Every
target above is explicitly labeled **digitized-from-figure (summary)** or **published-scalar
(summary)**. No raw trace is claimed as available. The §13 safeguard against "crediting signs/
trends used to pick the rule" is a live risk specifically for Davidson bouton digitization.

## Recommendation — PL03 first held-out target
**A genuine raw-data held-out biological plasticity prediction is NOT achievable from public
data for any of the four papers. PL03 must be qualified as summary-level** unless a data request
succeeds. Within that constraint:

1. **PRIMARY achievable held-out test (summary-qualified): Yamada 2024 cAMP/cGMP bidirectionality
   at KC→MBON-γ1pedc.** Fit the circuit's local rule on the **cAMP/LTD arm** (DA+KC and
   forskolin+KC → depression + PPR↑), then **predict, on the held-out cGMP/LTP arm, both the SIGN
   (potentiation) and the PPR DIRECTION (decrease)** — a cross-condition, cross-second-messenger
   prediction not used in fitting, plus the coincidence requirement (cyclase alone insufficient).
   This is the cleanest falsifiable held-out target because the targets are precise scalars (no
   digitization), it is explicitly bidirectional, and the PPR gives an independent presynaptic-
   locus check. It is **summary-qualified**, not raw.
2. **Best-STRUCTURED held-out shape, if a deposit/request unlocks data: Stahl 2022 γ1→γ5
   compartment sign-gradient + appetitive↔aversive reversal.** Richest geometric constraint, but
   the advertised Dryad deposit is currently inaccessible → pursue via Dryad curator / S.M.
   Tomchik before relying on it.
3. **Aspirational / pivotal but public-data-blocked: Davidson 2023 bouton-level
   strong-depress/weak-potentiate + Ca≠ACh.** Keep as PL03's headline ambition, but it is
   achievable only (a) via a data request to T. Hige, or (b) at digitized-summary fidelity with
   an explicit §13 caveat. **Do not present a Davidson-based PL03 result as a raw held-out
   biological test from public data.**

**Bottom line for the fleet:** PL03 is runnable now only as a **summary-level** prediction test
(recommend the Yamada cAMP→cGMP sign+PPR cross-arm prediction as target #1). Upgrading PL03 to a
**raw** held-out biological test requires unlocking the Stahl Dryad deposit or obtaining
on-request data from Davidson/Handler/Yamada corresponding authors. Until then, every PL03 claim
must carry the "summary-level, not raw-trace-validated" qualifier.

## Manifests created by this audit
- `data-manifests/stahl2022_dryad.yaml` — Stahl 2022 advertised Dryad deposit; records the
  verified NOT-PUBLIC status (id 82163, 0 versions, 401/404) and what it would contain if unlocked.

# EXP-SNSR-02 — MANDATORY PRIOR-ART & CRITICAL-REVIEW CHECK (PRD v1.0 §5 gate)

**Date:** 2026-11-22 · **Access date for all web sources below:** 2026-11-22 · **Agent role:** OBRI
Scientific Prior-Art & Critical-Review (independent of the SNSR-02 builder/director). **Status:**
prior-art gate deliverable. **No commit (director commits). SNSR-02 was NOT run.**

This document gates the EXP-SNSR-02 run per `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` §5
(and the §10 immediate-application note that SNSR-02 is held until prior-art clears/redirects it).
All metrics/claims below are verified against primary sources with quoted passages; DOIs/PMIDs/URLs
+ access date recorded. Preprint vs peer-reviewed status is distinguished explicitly. No papers,
metrics, or availability were fabricated; where a source was paywalled I used the open-access
mirror and say so.

---

## GATE DECISION (headline)

> **DECISION: MODIFY** (with a scoped REPRODUCE-FIRST-for-context sub-task). **SNSR-02 is NOT
> duplicative and is NOT blocked**, but it must be modified **before freeze** to cite and position
> against the Creamer–Leifer–Pillow connectome-constrained dynamical model (bioRxiv 2024/2025,
> PMC12485687), narrow its novelty claims to what that work does **not** do, and add that model as
> the **strongest-available published baseline/context target**. The data is on-disk and the run
> is well-powered; the only blocker is a prior-art-positioning gap, not a scientific or data gap.

**One-paragraph reason.** The single critical item — "Bridging the gap between the connectome and
whole-brain activity in C. elegans" (Creamer, Leifer, Pillow; **bioRxiv preprint, NOT
peer-reviewed**, PMID 41040343 / PMC12485687, DOI 10.1101/2024.09.22.614271, v3 2025-09-26) — fits
a **connectome-constrained latent linear dynamical system on the exact same DANDI-001075 data**
and already establishes two things SNSR-02 must not re-claim as novel: (i) the **specific
connectome structure helps** (relative correlation **0.92** to measured STAMs vs a shuffled-identity
connectome that performs poorly, and a fully-connected model that does **no better**), and (ii)
**multi-hop signaling contributes substantially to the model's own predicted interactions** (their
"direct STA" vs full-STA decomposition). **However, it does NOT answer SNSR-02's precise question.**
It holds out **whole animals, not stimulated neuron identities**; it does **not stratify held-out
accuracy by hop distance**; it uses **no stimulus-only and no first-hop-only baseline**; and its
multi-hop evidence is an **in-model decomposition**, not a **held-out generalization test** that the
model predicts *measured* ≥2-hop responses better than a first-hop/stimulus-only model. SNSR-02's
held-out-**identity** + **hop-stratified** + **fan-out-preserving deep-scramble-null** framing is
therefore genuinely novel and complementary — but running OBRI's weak M0–M3 ladder while ignoring
the field's strongest connectome-constrained model on the same data would reproduce exactly the
prior-art gap this gate exists to catch. Hence **MODIFY**, not GO; not BLOCK.

**Should the 2025 model become an SNSR-02 baseline? YES** — as the strongest published
connectome-constrained comparator. Reproduce it in **its own** (held-out-animal) regime for context
using its public code, and evaluate it under SNSR-02's held-out-**identity** + hop-stratified
protocol **where tractable**; if a full LDS re-fit in the held-out-identity regime is out of scope,
SNSR-02 must at minimum cite it, position its novelty against it, and must **not** claim general
novelty for "a connectome-constrained model captures multi-hop interactions."

---

## 1. VERIFIED SOURCE SUMMARIES

### 1A. CRITICAL ITEM — Creamer, Leifer & Pillow (connectome-constrained dynamical model)
- **Title:** *Bridging the gap between the connectome and whole-brain activity in C. elegans.*
- **Authors:** Matthew S. Creamer, Andrew M. Leifer, Jonathan W. Pillow.
- **Venue / status:** **bioRxiv PREPRINT — NOT peer-reviewed.** PubMed PubType = `Journal Article`,
  `Preprint`; PubMed `fulljournalname = "bioRxiv : the preprint server for biology"`. Version 3,
  dated **2025-09-26**. **DOI 10.1101/2024.09.22.614271** (a bioRxiv DOI). **PMID 41040343 /
  PMC12485687.** (Source: NCBI eutils esummary, PMID 41040343, accessed 2026-11-22;
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12485687/ .) **Treat as a strong preprint, not settled
  literature.**
- **Model:** connectome-constrained latent **linear dynamical system (LDS)**,
  `x_i^t = w_i^T x^(t-1) + h_i·u_i^t + ε_i^t`, with the weight vector forced to **zero for all
  neuron pairs lacking an electrical or chemical synapse** ("only 9.4% of all possible pairwise
  connections"). Latent/observed split with a **Kalman filter–smoother** and **EM** fitting;
  connectome = **sum of synapse counts from three adult + one L4 connectome**.
- **Training data:** the **Randi et al. 2023 optogenetic + whole-brain calcium dataset** (same
  source as DANDI-001075 that SNSR-01/02 use), "110 separately recorded animals," 156 head neurons,
  single-neuron two-photon optogenetic stimulation every 30 s.
- **Predicts:** neural-activity trajectories; **stimulus-triggered-average magnitudes (STAMs)**;
  pairwise correlations; and the **activity of held-out/masked neurons** via posterior inference.
- **Multi-hop (the decisive detail):** YES, the model **represents** multi-hop propagation and the
  authors **quantify** it — but as an **in-model decomposition**, not a held-out hop-stratified
  generalization test. Quoted: *"To show the magnitude of these multi-hop effects, we additionally
  calculated the 'direct STA' which is an STA generated by a version of the model that only includes
  the synaptic connection directly between the chosen pair of neurons."* And: *"The model predicts
  that multi-hop signaling is prevalent even between neurons that are directly connected"* (search
  snippet, biorxiv v3). This compares the **full model to a direct-only variant on the same data** —
  it is **not** a measurement that held-out ≥2-hop responses are predicted better than a
  first-hop-only/stimulus-only baseline.
- **Evaluation design:** **held out by ANIMAL** — "trained the model on an 80-animal training set
  and evaluated it on a 30-animal held-out test set." Plus a **within-animal masked-neuron**
  reconstruction (mask a recorded neuron's activity, infer it; bilateral partner also held out as a
  control). **Does NOT hold out a stimulated neuron identity** (every identity can be a stimulus in
  training, just in other animals) and **does NOT stratify accuracy by hop distance.**
- **Baselines / nulls:** **shuffled-identity connectome**, **fully-connected (unconstrained) model**,
  and **raw synapse-count correlation**. **No stimulus-only baseline, no first-hop-only baseline, no
  fan-out-preserving deep-scramble null.**
- **Headline metrics:** model STAMs **relative correlation 0.92** to measured STAMs (raw corr ~0.15
  vs the data's own ~0.16 reproducibility ceiling); held-out masked-neuron reconstruction **mean
  corr 0.30** (best AVER 0.92); **fully-connected model "performed no better"**; shuffled connectome
  "performed poorly." (The 0.92 is a **relative** (ceiling-normalized) correlation, not an absolute
  r — important when quoting.)
- **Reproducibility artifacts:** **public code** — `https://github.com/Nondairy-Creamer/Creamer_LDS_2024`;
  learned weight matrix released as a supplemental CSV; data = the published Randi 2023 set.

### 1B. Randi, Sharma, Dvali & Leifer — the measured atlas (the data SNSR uses)
- **Title:** *Neural signal propagation atlas of Caenorhabditis elegans.* **Nature, 2023 —
  PEER-REVIEWED.** **DOI 10.1038/s41586-023-06683-4**, **PMID 37914938 / PMC10632145**,
  open-access, 163 citations (Europe PMC core record, accessed 2026-11-22).
- **Scale/method (verified):** *"We survey 23,433 pairs of neurons—the majority of the possible
  pairs in the head"* (113 wild-type animals, 66% of head pairs). *"We activated each single neuron,
  one at a time, through two-photon stimulation, while simultaneously recording the calcium activity
  of the population."* Confirms the **~23,433** figure and the optogenetic+calcium modality.
- **Key structure–function conclusion (central to OBRI's whole C. elegans line):** *"there was
  fairly poor agreement between anatomy-based model predictions and our measurements"*; extrasynaptic
  (dense-core-vesicle / neuropeptide) signaling explains discrepancies (53 candidate purely
  extrasynaptic pairs via `unc-31`). They note kernel-based simulations that "better predict
  spontaneous activity than anatomy does," and that the propagation map is "a **lower bound** on the
  number of functional connections." **Takeaway: the anatomical connectome alone predicts measured
  function poorly** — the prior that frames OBRI's SNSR-01 bounded positive and SNSR-02's honest-prior
  negative.
- **DANDI-001075 confirmation:** DANDI dandiset **001075** = **"Neural signal propagation atlas of
  Caenorhabditis elegans,"** contact **Leifer, Andrew M.**, 223 assets, ~4.07 TB
  (https://api.dandiarchive.org/api/dandisets/001075/ , accessed 2026-11-22). Title + contact +
  modality match Randi 2023 exactly; SNSR docs independently cite "DANDI-001075,
  Randi/Sharma/Dvali/Leifer 2023, Nature." **Confirmed: Randi 2023 is the source of DANDI-001075,
  which SNSR-01 and SNSR-02 use.**

### 1C. Lighter citation-trace — other connectome-constrained held-out multi-hop models
- The Creamer preprint is the **only** peer-reviewable work found that fits a connectome-constrained
  dynamical model to DANDI-001075 and discusses held-out + multi-hop prediction. Citation/keyword
  tracing (Europe PMC, WebSearch over Randi-2023/Creamer citing works, accessed 2026-11-22) surfaced:
  - `github.com/rohit-ravi2/neural-control` — titled "Predicting causal response maps in the
    *C. elegans* whole-brain perturbation atlas from neuron identity vs the connectome." **Directly
    on-point by title, but the repo returns HTTP 404 (private or removed; verified via GitHub API,
    2026-11-22) and is an informal, non-peer-reviewed project.** Contents **cannot be verified**, so
    it does **not** affect the gate; flag for re-check if it becomes public.
  - Connectome-constrained latent models exist for **other** systems (e.g. the ICLR-2022
    Pillow-group connectome-constrained latent dynamics for the fly visual system; various fly
    connectome circuit models). These are **not** C. elegans held-out multi-hop response-prediction
    and are context only.
- **No peer-reviewed work was found that performs SNSR-02's exact test** (held-out-**identity** +
  hop-stratified held-out accuracy vs stimulus-only AND first-hop-only, with a fan-out-preserving
  deep-scramble null) on DANDI-001075.

---

## 2. DIRECT COMPARISON — SNSR-01 / SNSR-02 vs the published work

| Dimension | Randi 2023 (Nature, peer-reviewed) | Creamer–Leifer–Pillow (bioRxiv **preprint**) | OBRI SNSR-01 (run, reviewed) | OBRI SNSR-02 (design, this gate) |
|---|---|---|---|---|
| Data | DANDI-001075 (its own deposit) | Randi 2023 / DANDI-001075 | DANDI-001075 (on-disk cache) | same on-disk cache |
| Model class | measured atlas + kernel sims | connectome-constrained **latent LDS** (EM/Kalman) | functional-connectivity twin `(I−αA)^{-1}−I`, g-map fit | **ladder M0–M3** (stim-only, first-hop-only, propagation twin, explicit-2-hop) |
| Held-out unit | wild-type animals (measurement) | **held-out ANIMAL** (+ masked-neuron reconstruction) | **held-out stimulated IDENTITY** (29 held) | **held-out stimulated IDENTITY** (29 held) |
| Hop-stratified held-out accuracy | no | **no** | no (aggregate only; +0.0225) | **YES — DEEP (≥2-hop) scored in isolation** (the core) |
| Stimulus-only baseline | n/a | **no** | **yes** (0.129 bar) | yes |
| First-hop-only baseline | no | **no** | no | **yes (M1, α→0 limit)** |
| Multi-hop handling | measures structure–function mismatch; extrasynaptic | **in-model** direct-vs-multihop decomposition (not held-out) | α=0.3 ⇒ shallow; wiring-specific ~+0.01 | **held-out test** whether ≥2-hop is predicted beyond first-hop |
| Connectome-specificity null | anatomy-vs-function comparison | shuffled-identity connectome; fully-connected | degree-null ensemble (**weak — MINOR-4**) | **fan-out-preserving deep-scramble null** (fixes MINOR-4) |
| Uncertainty calibration | — | — | — | **split-conformal per-stratum coverage** |
| Headline result | anatomy predicts function **poorly** | **0.92 relative** corr; connectome-specific; multi-hop contributes | small bounded **positive** (+0.022 over stim-only), first-hop | honest prior: **likely bounded beyond-first-hop negative** |
| Status | peer-reviewed | **preprint** | run + independently reviewed VALID-POSITIVE | **not run** |

**What SNSR-02 ADDS that the published work does not do:**
1. **Held-out-IDENTITY generalization** (a neuron never stimulated in training; its first hop is
   g-imputed) — Creamer holds out **animals**, so every identity's stimulation is seen in training.
   This is a strictly harder, different generalization axis.
2. **Hop-stratified held-out accuracy** (DEEP ≥2-hop scored in isolation; d=2 vs d≥3) — neither
   Randi nor Creamer reports held-out accuracy as a function of graph hop distance.
3. **A first-hop-only baseline (M1) and a stimulus-only baseline** as the bars the deep claim must
   clear — Creamer uses neither; its shuffled/fully-connected comparisons do not isolate the deep hop.
4. **A fan-out-preserving deep-scramble null** that freezes each stimulus's monosynaptic out-row and
   scrambles only interior wiring — strictly more targeted than Creamer's identity-shuffle and than
   SNSR-01's weak degree-null (MINOR-4), because it holds first-hop fixed and attacks only polysynaptic routing.
5. **Leakage discipline** around the measured functional atlas (held identity's own row never enters
   fit/selection/normalization/threshold/interval-widths) + conformal per-stratum uncertainty.

**What SNSR-02 must NOT claim as novel (already shown by Creamer on the same data):**
- "A connectome-constrained model captures multi-hop interactions" — **shown in-model** (direct-vs-multihop).
- "The specific connectome structure (not just sparsity) helps predict responses" — **shown**
  (0.92 vs shuffled-poor; fully-connected no better).

---

## 3. THE DECISIVE GATE QUESTIONS — answered

**Q1. Does the 2025 model (or any published work) ALREADY answer SNSR-02's question — does a
connectome-constrained model predict held-out multi-hop / beyond-first-hop responses better than
stimulus-only / first-hop baselines?**
**No — not the specific question.** Creamer 2025 shows (a) the connectome helps overall (0.92
relative corr; shuffled poor; fully-connected no better) and (b) multi-hop contributes to the
model's **own** predicted interactions. But it **(i)** holds out **animals, not stimulated
identities**, **(ii)** does **not** stratify held-out accuracy by hop distance, **(iii)** uses
**no** stimulus-only or first-hop-only baseline, and **(iv)** its multi-hop result is an **in-model
decomposition, not a held-out generalization test**. No peer-reviewed work performs SNSR-02's exact
test. (Randi 2023 is a measured atlas and finds anatomy predicts function **poorly**, supporting
SNSR-02's honest-prior negative.)

**Q2. Is SNSR-02 novel, partially-duplicative, or duplicative?**
**Partially-duplicative in spirit, genuinely novel in test.** It overlaps the general theme
("does connectome/propagation structure help predict perturbation responses, including multi-hop")
that Creamer already addresses on the same data — so it is **not** a clean greenfield question. But
its held-out-**identity** + **hop-stratified** + **first-hop-only/stimulus-only-baseline** +
**fan-out-preserving-null** + **conformal-uncertainty** design is a distinct, more stringent
generalization test that no published work has run. **Not duplicative.**

**Q3. Is the published model a stronger baseline SNSR-02 should reproduce/compare against (vs only
M0–M3)?**
**Yes.** The Creamer LDS is a materially stronger and more principled connectome-constrained model
than OBRI's M2 `(I−αA)^{-1}` twin — fitted latent dynamics, EM/Kalman, explicit multi-hop,
public code, same data. SNSR-02's current M0–M3 ladder **omits the field's strongest model**, so a
"twin beats our own weak first-hop ladder" claim would be prior-art-blind. The Creamer model should
become the **strongest-available baseline/context target** — with the honest caveat that its native
regime (held-out animal, in-model multi-hop) differs from SNSR-02's (held-out identity, held-out
hop-stratified accuracy), so a drop-in comparison requires adaptation and is itself part of what
makes SNSR-02 novel.

---

## 4. REQUIRED MODIFICATIONS before freeze (concrete)

SNSR-02 may proceed to freeze→review→gated-run **after** the design doc (`EXP-SNSR-02_DESIGN.md`)
is updated to:

1. **Cite and position against Creamer–Leifer–Pillow (PMC12485687, bioRxiv preprint)** in §1–§2 and
   §10: state explicitly that it already establishes, on the same DANDI-001075 data, (a) the
   connectome-specific structure helps (0.92 relative corr; shuffled poor; fully-connected no better)
   and (b) in-model multi-hop contribution. Flag it as a **preprint**, not peer-reviewed.
2. **Narrow SNSR-02's novelty claims** to exactly: held-out-**identity** generalization,
   **hop-stratified held-out accuracy**, **first-hop-only + stimulus-only baselines**, the
   **fan-out-preserving deep-scramble null**, and **conformal per-stratum uncertainty** — the tests
   Creamer does **not** perform. Remove/avoid any general claim that "capturing multi-hop" is itself novel.
3. **Add the Creamer LDS as the strongest-available baseline** (REPRODUCE-FIRST, scoped for context):
   - **Required (low cost):** run the **public code**
     (`github.com/Nondairy-Creamer/Creamer_LDS_2024`) in **its own held-out-animal regime** to
     confirm the 0.92-relative / fully-connected-no-better / shuffled-poor / mean-0.30 held-neuron
     claims reproduce; record versions + commit hash. This is a bounded reproduction (authorized by
     PRD §constraints) and anchors the baseline honestly.
   - **Target if tractable (higher cost, not a hard blocker):** evaluate the Creamer model (or a
     faithful LDS re-fit) under **SNSR-02's held-out-identity + DEEP-stratum** protocol as an
     **added rung above M2/M3**. If a full LDS re-fit in the held-out-identity regime is out of
     scope/time, SNSR-02 must say so explicitly and frame its result as "beyond-first-hop
     held-out-**identity** generalization — a test Creamer 2025 does not perform," **without**
     claiming superiority over Creamer's model in Creamer's regime.
4. **Keep the honest-prior framing and the Randi-2023 anchor** (anatomy predicts function poorly;
   extrasynaptic signaling) — these strengthen, not weaken, the expected bounded-negative and should
   be cited as prior support for H0.

**Not required / explicitly out of scope for the gate:** no new data (DANDI-001075 on-disk;
SNSR-02 §7 power is adequate — 3,534 held ≥2-hop instances, all 29 identities); no change to the
leakage plan, strata, or GO rule beyond adding the Creamer baseline/positioning.

---

## 5. SOURCES (with access date 2026-11-22)

- Creamer MS, Leifer AM, Pillow JW. *Bridging the gap between the connectome and whole-brain activity
  in C. elegans.* **bioRxiv preprint** (NOT peer-reviewed), v3 2025-09-26. DOI 10.1101/2024.09.22.614271;
  PMID 41040343; PMC12485687. https://pmc.ncbi.nlm.nih.gov/articles/PMC12485687/ ;
  https://www.biorxiv.org/content/10.1101/2024.09.22.614271v3.full.pdf ; code
  https://github.com/Nondairy-Creamer/Creamer_LDS_2024 . (Metadata via NCBI eutils esummary PMID 41040343.)
- Randi F, Sharma AK, Dvali S, Leifer AM. *Neural signal propagation atlas of Caenorhabditis
  elegans.* **Nature (2023), peer-reviewed.** DOI 10.1038/s41586-023-06683-4; PMID 37914938;
  PMC10632145 (open access). https://pmc.ncbi.nlm.nih.gov/articles/PMC10632145/ . (Metadata via
  Europe PMC REST core, DOI query.)
- DANDI dandiset 001075, *Neural signal propagation atlas of Caenorhabditis elegans* (contact Leifer AM;
  223 assets, ~4.07 TB). https://api.dandiarchive.org/api/dandisets/001075/ .
- Citation trace: Europe PMC + WebSearch over Randi-2023/Creamer-citing works; `rohit-ravi2/neural-control`
  GitHub repo = **HTTP 404 / inaccessible** (GitHub API, 2026-11-22) — informal, non-peer-reviewed,
  contents unverifiable.

*Prior-art & critical-review only. No experiment was run; no SNSR-02 held-identity accuracy was
computed or viewed; no git commit (director commits). Where a source was paywalled (Nature HTML) the
open-access PMC mirror was used; this is stated. Preprint vs peer-reviewed status is distinguished
throughout.*

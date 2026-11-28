# EXP-CAUSAL2HOP — Collaboration Package **DRAFT**

> # ⛔ DRAFT — DO-NOT-SEND — OWNER-REVIEW-GATED ⛔
> **This is an internal document for the OWNER to review and decide whether/how to use. It is NOT outreach.**
> OBRI has contacted no one and has no send capability. No external contact of any kind is authorized by this
> document. Any approach to any laboratory is the owner's decision alone. Contains **no draft message to any lab.**

**Date:** 2026-11-23 · **Priority:** P0 · **Status:** collaboration-package DRAFT (synthesis of committed artifacts only)
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md` (GO on developing the experiment;
external outreach HELD for explicit owner approval). **Cleared proposal:** `PROPOSAL_v4.md` (independent RE-review
`REVIEW_v3.md` closed; 1 MAJOR + 2 MINOR repaired) + `relay_motifs_v4.json`.
**Honesty frame (enforced):** PREDICTION, not reconstruction; prediction ≠ reconstruction; necessity ≠ correlation.
The two dynamical propagation models (Creamer LDS, Sale & Richardson) are **PREPRINTS**, flagged throughout.

---

## 1. The proposition

OBRI holds **competing, independently-grounded computational models of the same real C. elegans circuit that
existing open measurements cannot distinguish.** On one side, the **SNSR functional twin** — a first-hop-only,
dense g-imputed model, **held-out-validated** (EXP-SNSR-01: held-identity amplitude-Spearman 0.1515) — predicts
that silencing a wired intermediate leaves the downstream response essentially unchanged. On the other side, the
**connectome-propagation class** predicts that the wired intermediate carries the causal signal (`|f|≈1`). On the
27 PRIMARY motifs this camp is defined by a **parameter-free structural degree/path-count null**, corroborated by
the **Sale & Richardson** parameter-free path operator [PREPRINT] (which ≈ the null). **Important honesty point:**
the reproduced **Creamer connectome-constrained latent LDS** [PREPRINT] — though it is a real, independently-fit
model — is a **corroborating secondary only, NOT part of the `f≈1` camp on these motifs**: the real fitted LDS is
**split and often predicts `f≈0`, like the twin** (median f_LDS ≈ +0.02, 11/27 negative). So the measurable
disagreement the experiment exploits is between the twin and the **structural-null-defined propagation class** —
**not** between the twin and the LDS, which largely agree here. *(Accurately reproducing the published LDS does not
make it biologically correct; what the experiment tests is whether a connectome-propagation signal exists at all,
against the first-hop-only twin.)*

These models are **statistically tied on the exact stratum that would matter** — the ≥2-hop (polysynaptic)
stratum — on every measurement in the open record (DANDI:001075). EXP-SNSR-02: beyond-first-hop
Δ_DEEP = +0.0095, CI [−0.0074, +0.0279] (**includes 0**); the explicit-2-hop amplitude term β selected **0.0**.
The public data cannot separate them because it is (i) pooled across ~113 distinct animals by identity (not
same-animal), (ii) slow saturating GCaMP calcium (~1.7 s), and (iii) **single-neuron stimulation with no silencing
of the intermediate node** — so a measured A→C response cannot be decomposed into "direct/diffuse" vs "through the
wired path A→B→C," which is precisely where the models differ.

**This is the owner's watched milestone: two independently-grounded models of a real nervous system that existing
measurements cannot tell apart, plus a specific experiment that would tell them apart, plus the computational
framework ready to analyze the result.**

## 2. The discriminating experiment

On connectome-relay motifs A→B→C (B a genuine wired single relay; the measured A-evoked response at C clears the
power floor): **silence the connectome-wired intermediate B while stimulating A, and read C**, across **27
pre-registered, model-independent PRIMARY motifs** (`relay_motifs_v4.json`).

- **A large silencing effect `|f|≈1` FALSIFIES the first-hop-only functional twin** and supports the
  connectome-propagation class.
- **`f≈0` fails to falsify the twin** (a class statement carrying a compensation/parallel-path caveat — **not**
  positive confirmation).

The test is **intentionally asymmetric — a twin-FALSIFICATION existence test, NOT symmetric multi-model
discrimination, and NOT reconstruction.** The twin's `f≈0` is a structural near-tautology on these motifs
(max `|f_twin|` = 0.024 over the 27 PRIMARY), so observing `|f|≈1` structurally cannot be produced by the twin.
The per-motif falsifying prediction **and** the large-effect selection of the PRIMARY set are both carried by the
**parameter-free structural null** — no fitted model supplies a *large-effect prediction* at either step, so the
headline verdict does not depend on either preprint. *(Full-transparency disclosure: two conservative, **remove-only**
touches of the fitted LDS remain in the common eligibility filter — a ratio-stability gate `|f_LDS|≤1.2` that only
EXCLUDES motifs, and the LDS anatomical mask used to help define "B is a wired relay." Neither supplies a large-effect
prediction and neither can inflate the PRIMARY set; they only make it more conservative.)*

## 3. OBRI's computational contribution

- **A pre-registered, leakage-safe falsifier-motif list** — 27 model-independent PRIMARY motifs (null-carried
  `|f_null|>0.5`, measured-powered `|ΔF/F|≥0.05`, feedforward in **both** the LDS and Cook masks, twin-pinned
  `|f_twin|<0.1`), frozen before any new measurement, byte-reproducibly regenerated
  (`relay_motifs_gen_v4.py` → `relay_motifs_v4.json`).
- **A four-model prospective prediction framework with reproducible code** — the SNSR twin, the real fitted Creamer
  LDS (silencing operator validated **exactly** against the repo's own `calculate_stams`, max|diff|=0), the Sale &
  Richardson operator (reproduced from the paper's Methods), and the structural null, each giving a per-motif `f`.
- **Power / MDE analysis** (`POWER.md`): all 27 PRIMARY clear `|ΔF/F|≥0.05` (16 at ≥0.07); pooled twin-vs-null
  contrast Δf≈0.8 gives **>0.99 power at ~8–10 animals × 5–6 motifs** after the design effect.
- **An analysis pipeline ready to run on results the moment they exist** — the sign-aware `mean|f|` endpoint with
  pre-committed excitatory-drop / disinhibition strata, the mixed-effects estimator, and the pre-registered
  decision rule, all committed.
- **The controls and the leakage-safe pre-registration** itself (§4 below).

## 4. Precise measurements requested

**Assay:** single-neuron 2-photon optogenetic **stimulation** of A + whole-brain **GCaMP** imaging + **NeuroPAL**
identity, **plus a soma-targeted single-neuron inhibitory-opsin silencing arm for B.**
**Design (4 conditions/motif, within-animal, interleaved):** (1) stim A, B intact → R; (2) stim A, B silenced → ΔC;
(3) silence B, no stim A (tonic-drive subtraction); (4) sham / no-opsin. **Scale:** ~8–10 animals × the 27 motifs
(the MVE needs only ~6 motifs; the set is comfortably over-powered).

**HARD PRE-CONDITION — silencing-efficacy + SIGN pilot.** The single-neuron inhibitory-opsin arm is a **new
capability not yet demonstrated on the Leifer rig** (only single-neuron stimulation + whole-brain GCaMP has been —
Randi 2023). Targeted single-neuron silencing + whole-brain readout in C. elegans is **NOT-demonstrated in the
literature** (verified — `docs/ri/B1_DISCRIMINATING_MEASUREMENT_VERIFICATION.md`); it is a genuine **integration**
of two separately-demonstrated capabilities. Before anything else: **B's own GCaMP must drop** under the opsin light
(efficacy), **and** an independent sign cross-check must confirm the direction. The **Cl⁻-conducting-opsin reversal
concern is real** (Mahn et al. 2016, Nat Neurosci, PMID 26950004 — "inhibitory" Cl⁻ opsins can depolarize where
E_Cl is depolarized), **but has a published de-risking:** swap to **K⁺-selective channelrhodopsins (WiChR/KCR)**,
which hyperpolarize regardless of [Cl⁻] and are 2-photon-compatible (Vierock 2022; Ott et al. 2024, Nat Commun,
PMID 38658537 — KCR validated as a silencer in C. elegans, though so far pan-neuronal/behavioral). So the pilot's
true risk is **engineering integration (targeted K⁺-opsin + 2P + whole-brain imaging), not unsolved biophysics.**
This pilot is a gate, not an afterthought.

**Controls (each a named identifiability threat):** a **non-intermediate control D** (silence a degree-matched
off-path neuron; expect `f_D≈0` — "silencing anything perturbs C"); a **gain/recurrence probe** scoped to every
Cook-reciprocal motif (a second non-B input driving C, B-intact vs B-silenced — detects multiplicative/recurrent
components, relevant to the bidirectional gap-junction channel a hyperpolarizing silencer can engage);
**acute-vs-sustained** windows (homeostatic re-routing; acute is primary); **sham/no-opsin + NeuroPAL** neighbour
check (light co-recruitment of B's neighbours).

## 5. Honest caveats — what this is NOT

- **Twin-falsification only.** `f≈1` falsifies the twin; `f≈0` only *fails to falsify* it (asymmetric) — an `f≈0`
  outcome is informative (favours diffuse/direct/first-hop routing), **not a failure and not twin-confirmation.**
- **No within-propagation-class discrimination.** The structural null, Sale & Richardson, and the real LDS are
  **not** finely separated by this experiment (`corr(f_SR, f_null) = 0.947` on the v4 PRIMARY set). A positive outcome licenses "the wired
  2-hop path carries causal signal (twin falsified)," **not** "model X beats model Y." The earlier proxy-based
  FAMILY-2 sign-flip discriminator was retired (the α=0.95 proxy manufactured a sign-flip the real fitted LDS does
  not reproduce: motif RMEL→OLLR→RMER proxy −0.270 → real LDS +0.009).
- **Preprints flagged.** Creamer LDS and Sale & Richardson are bioRxiv preprints; their causal *silencing* readings
  are extrapolations beyond what their authors validated (Creamer: reproduced; S&R: validated for response-
  *presence* AUC 0.60–0.63, not silencing).
- **Prediction ≠ reconstruction; necessity ≠ correlation.** This is model discrimination on the polysynaptic
  stratum, not synaptic-parameter identification. `f` is `[INFERRED]` for the preprint models on across-animal
  calcium (calcium ≠ spikes; the L1 across-animal identity substitution persists). Network compensation and
  parallel pathways are explicitly controlled, not assumed away.
- **No within-class sign verdict** is drawn from the disinhibition motifs (the release sign is LDS-only and
  non-adjudicated); 11 of the 27 PRIMARY are disinhibition-sign but are PRIMARY via the sign-agnostic `mean|f|`
  endpoint carried by the **null's** large positive `|f_null|`, not the LDS.

## 6. Candidate producer (owner-gated — FLAG ONLY)

The experiment is the natural fit for the **Leifer / Randi lab (Princeton)** — the demonstrated single-neuron
2-photon optogenetic + whole-brain GCaMP + NeuroPAL C. elegans platform (Randi 2023, Nature
`10.1038/s41586-023-06683-4`; DANDI:001075). The silencing arm is the one capability the proposed experiment adds
to that demonstrated rig, and it is gated behind the §4 pilot.

**Flag only. No draft message to this or any lab is written in this document. Whether and how to initiate contact
is the owner's decision.** Candidate labs are public method lineages; inclusion implies no relationship and no
endorsement; affiliations/PIs must be re-confirmed by the owner before any approach.

## 7. THE SPECIFIC COLLABORATION REQUEST (finalized for owner approval — ⛔ DO-NOT-SEND)

*This is the concrete request the owner would be authorizing if they decide to proceed. It is NOT a message and has
not been sent; no wording for any lab is drafted here.* Post-review status: the final pre-outreach review
(`FINAL_REVIEW.md`) returned **PREDICTIONS SURVIVE — WITH CORRECTIONS** (now applied); both owner concerns resolved
(twin f≈0 = fair asymmetric falsification target, max|f_twin|=0.024; Creamer LDS = real published model, silencing
validated bitwise against `calculate_stams`).

- **What would be asked of the producing lab (Leifer/Randi-class rig):** run the pre-registered 4-condition,
  within-animal silencing assay (stim A / stim A + silence B / silence B only / sham) on **~8–10 animals × ~6 of the
  27 PRIMARY motifs** (the comfortably-powered MVE), with **single-neuron 2-photon stimulation + a single-neuron
  K⁺-selective inhibitory opsin (WiChR/KCR) on B + whole-brain GCaMP + NeuroPAL**, preceded by the **hard
  silencing-efficacy+sign pilot** (§4).
- **What OBRI contributes (ready now):** the frozen, leakage-safe 27-motif pre-registration; the four-model
  prospective prediction framework + reproducible code (twin, real Creamer LDS, Sale & Richardson, structural null);
  the sign-aware mixed-effects analysis pipeline ready to run the moment results exist; the power/MDE analysis; and
  the controls.
- **Exactly what the experiment would establish (and NOT):** whether a connectome-propagation signal exists at all
  on the ≥2-hop stratum (`|f|≈1` **falsifies** the held-out-validated first-hop-only twin; `f≈0` fails to falsify
  it). It would **NOT** discriminate the twin from the Creamer LDS (they largely agree here), would **NOT** finely
  separate within the propagation class (corr(f_SR,f_null)=0.947), and would **NOT** reconstruct synaptic parameters.
- **The owner's decision:** (a) authorize initiating contact with a named lab, (b) first seek more feasibility
  de-risking on the silencing-integration pilot, or (c) hold. **OBRI has composed no outreach and will not until
  explicitly authorized.** The Eon software-contribution route remains separately owner-gated (demonstrates
  computational value; complementary, not a substitute).

---

**Provenance / footprint.** Synthesis from committed artifacts only (`PROPOSAL_v4.md`, `relay_motifs_v4.json`,
`REVIEW_v3.md`, `CREAMER_LDS_PREDICTIONS.md`, `TWIN_VS_LDS_DIVERGENCE.md`, `SALE_RICHARDSON.md`,
`docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md`, `docs/ri/B1_ACQUISITION_PLAN.md`). **No new computation,
no new data, no bulk download (0 bytes pulled), no outreach, no draft message to any lab, no commit (director
commits).** External LDS code/models remain gitignored. **DO-NOT-SEND — owner-review-gated.**

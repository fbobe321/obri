# EXP-CAUSAL2HOP — Pre-registered proposal **v2** (repaired, honest): same-animal causal two-hop **twin-falsification** test

**Date:** 2026-11-23 · **Priority:** P0 · **Status:** pre-registration (REVISED, for independent RE-review) ·
computation only. **NO external outreach; NO new data; NO commit (director commits).**
**Supersedes:** `PROPOSAL.md` (v1). **Addresses:** `REVIEW.md` (CHANGES-REQUIRED: M-1 … M-4, B-1, minors).
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md` (repair-and-resubmit).
**Synthesizes:** `REVIEW.md`, `CREAMER_LDS_PREDICTIONS.md` (B-1: real fitted LDS), `TWIN_VS_LDS_DIVERGENCE.md`
(the 59 relay discriminators, selected on the LDS's own connectome), `SALE_RICHARDSON.md` (a *validated*
f≈1 occupant), and the committed predictions `predictions.json` / `lds_predictions.json` /
`sale_richardson_predictions.json` + the regenerated **`relay_motifs.json`** (`relay_motifs_gen.py`).

> **Frozen before any new measurement.** Motif targets, conditions, controls, endpoint, decision rule below are
> committed here. **Headline framing (repaired per M-1): this is a twin-FALSIFICATION existence test, NOT a
> symmetric three-way model discrimination.** PREDICTION, not reconstruction; prediction ≠ reconstruction;
> necessity ≠ correlation. The two dynamical models (Creamer LDS, Sale & Richardson) are **PREPRINTS**, flagged
> throughout. `[MEASURED]` = Cook topology / NeuroPAL identity / stim identity; `[INFERRED]` = every model's `f`.

---

## 0. The experiment in one sentence

On connectome-relay motifs A→B→C — selected so B is a genuine wired single relay on the LDS's own connectome —
silence the intermediate B while stimulating A and read C: a **large silencing effect `f≈1` FALSIFIES the
first-hop-only functional twin and supports the connectome-propagation class**; `f≈0` is consistent-with-but-
cannot-confirm the twin (an intentionally **asymmetric** test), and the experiment does **not** finely
discriminate the propagation models from one another.

---

## 1. Reframe (M-1): a twin-FALSIFICATION test, not three-way discrimination

**The repaired claim.** v1 billed this as "discriminates three biological models." The independent review
(`REVIEW.md` FLAG-1/M-1) and the subsequent real-model computations show that framing does not survive, for a
structural reason:

- **The twin's `f≈0` is a near-tautology on the selectable motifs, not a learned per-motif inference.** The SNSR
  functional twin has a **dense g-imputed `W`**: a direct A→C term plus ~300 alternative paths survive removal of
  any single node B, so `f = ΔC/R ≈ 0` is *forced* regardless of the biology. On the clean relay set the twin is
  pinned at `f≈0` (median `+0.001`, 98.7 % of clean motifs `|f|<0.1`). This faithfully encodes the twin's
  **actual** biological claim — independently established in EXP-SNSR-02 (Δ_DEEP CI includes 0; explicit-2-hop
  β selected 0.0): *"C's A-evoked response is diffuse / first-hop / direct, not routed through a specific wired
  intermediate."*

- **Therefore the test is asymmetric and must be stated as such.** Observing `f≈1` **structurally cannot** be
  produced by the twin on these motifs → it **falsifies** the twin and supports connectome propagation. Observing
  `f≈0` is produced by *any* diffuse/direct model → it **fails to falsify** the twin but is **positive support
  for no specific model** (a class statement, with a compensation caveat). `D ≈ |f_propagation|`.

**The two hypothesis classes (committed).**

| Class | Members | Prediction on relay motifs | Validation status |
|---|---|---|---|
| **Diffuse / first-hop / direct** | SNSR functional **twin** (first-hop-only, β=0) | **`f≈0`** (no specific wired routing) | **SNSR-01 held-out-validated** |
| **Connectome propagation** | real fitted **Creamer LDS**; **Sale & Richardson** path model; **structural degree-null** | **`f` large** (B the wired relay carries the signal) | LDS: reproduced PREPRINT; S&R: presence-validated PREPRINT (silencing = extrapolation); null: structural-only |

**What the test does NOT do (committed scope).** It does **not** finely discriminate *within* the propagation
class. On the relay set the three propagation members are close in aggregate (`f_SR ≈ f_null`, corr **0.989** on
`relay_motifs.json`; the real LDS routes strongly where selected but its agreement with S&R/null is partial, and
the propagation members disagree on individual motifs — e.g. AVDR→FLPR→AVEL `f_LDS −0.67` vs `f_SR/f_null +0.10`).
A positive outcome therefore licenses **"the wired 2-hop path carries causal signal (twin falsified),"** not
"model X beats model Y." The v1 FAMILY-2 "sign-flip discriminator" is **retired** (see §2, B-1).

---

## 2. Primary motif set (M-2): the connectome-relay discriminators

**The repaired selection — "better intervention = correct SELECTION, not a new intervention class."** v1's motifs
were ported from the Cook/`frozen_twin` connectome; most were **missing an edge in the LDS's own mask**, so B was
not the LDS's wired relay and `f_LDS→0` (the apparent "collapse-to-twin" of `CREAMER_LDS_PREDICTIONS.md`). The
fix (`TWIN_VS_LDS_DIVERGENCE.md`) is to **select motifs on the LDS's own connectome**, where B genuinely is the
wired relay. This is the reconciliation: the real LDS predicts `f≈0` on unique-intermediate motifs that have a
**direct A→C LDS edge or a missing relay edge** (B is not the LDS's relay), but `f` large where **B is the
genuine wired relay** — the relay motifs are the discriminating set.

**Committed selection rule (frozen; regenerated by `relay_motifs_gen.py` → `relay_motifs.json`):**
1. **both** A→B and B→C present in the **LDS's own** dynamics mask (do not port Cook motifs);
2. ratio-robust **R ≥ 0.05** LDS A-evoked response at C (POWER.md MDE₈₀≈0.033);
3. **stability gate `|f_LDS| ≤ 1.2`** (M-2: excludes the small-R `f=ΔC/R` blow-up MINOR-2 flagged);
4. **twin `|f| < 0.1`** (the twin predicts no routing — a discriminator), and **`|f_LDS| > 0.5`** (real LDS
   predicts strong routing);
5. **feedforward-only** — **no reverse C→B edge** in the LDS mask (M-4, excludes B↔C recurrence at selection time);
6. **n_animals ≥ 6** (power-clean).

**Result: `N = 59` relay discriminators** (16 are **disinhibition**, `f_LDS<−0.5`: silencing B *raises* C — a
large signed 2-hop effect the dense-W twin structurally cannot produce, the cleanest discriminators). Endpoint is
**ratio-robust** (`|f|≤1.2` stability gate + report ΔC with R as covariate per MINOR-2). `corr(f_twin,f_LDS) =
−0.02` on the set — the twin and the real LDS are **not observationally equivalent** under silencing (the
honest-STOP observational-equivalence contingency does **not** trigger).

**Relay-motif table (top rows by animal count; full 59 in `relay_motifs.json`).** `f_twin` = SNSR twin,
`f_LDS` = real fitted Creamer LDS, `f_SR` = Sale & Richardson, `f_null` = structural null, `R` = LDS A-evoked
response at C, `n` = animals.

| A → B → C | R | **f_LDS** | f_twin | f_SR | f_null | n | note |
|---|--:|--:|--:|--:|--:|--:|---|
| URXL→RIAL→RMDVR | +0.127 | **+1.022** | −0.003 | +0.940 | +0.940 | 21 | strong routing, class-agree |
| AWBR→RIAR→RMDVR | +0.316 | **+0.723** | +0.007 | +0.860 | +0.860 | 17 | |
| AVDR→FLPR→AVEL | +0.063 | **−0.665** | +0.001 | +0.095 | +0.096 | 17 | **disinhibition**; LDS≠SR/null |
| AVDR→ADAL→AVEL | +0.063 | **+0.654** | +0.005 | +0.013 | +0.014 | 17 | LDS routes, SR/null do not |
| AWBL→RIAL→RMDVL | +0.183 | **+0.617** | +0.000 | +0.955 | +0.954 | 17 | |
| AVDR→ADLL→AWBL | +0.160 | **+0.739** | +0.024 | +0.994 | +1.000 | 15 | |
| AWBL→ASHL→AVDL | +0.352 | **+0.549** | +0.024 | +0.953 | +1.000 | 15 | |
| AWBL→AVHR→AVJR | +0.119 | **−0.576** | +0.030 | +0.714 | +0.737 | 14 | **disinhibition** |
| AWBR→RIAR→RMDVL | +0.200 | **+0.543** | +0.007 | +0.818 | +0.814 | 14 | |
| URXR→RIAR→RMDVR | +0.349 | **+1.053** | +0.002 | +0.745 | +0.744 | 12 | |
| AWBR→ASHR→AVDL | +0.339 | **+0.535** | −0.009 | +0.836 | +0.844 | 13 | |
| AVEL→RIML→RMDR | +0.601 | **+0.905** | +0.001 | +0.475 | +0.475 | 11 | |
| AVHL→ASHR→AVDR | −0.112 | **−0.991** | +0.002 | +0.027 | +0.027 | 10 | **disinhibition**; LDS≠SR/null |

Medians over the 59: `f_twin +0.001`, `f_LDS +0.619`, `f_SR +0.354`, `f_null +0.369`. The twin sits at ~0 on
**every** row; the propagation class is large wherever its member routes B. (Rows where `f_LDS` is large but
`f_SR`/`f_null` ≈0, or vice versa, are exactly why the test cannot separate the propagation members — only the
twin-vs-class contrast is clean.)

---

## 3. What is validated vs extrapolated (honest, per model)

| Model | What it is | Validation status | Role here |
|---|---|---|---|
| **SNSR functional twin** | first-hop-only functional model, dense g-imputed `W`, β=0 beyond hop 1 | **SNSR-01 held-out-validated**; SNSR-02 confirms no beyond-first-hop skill | the hypothesis to be **falsified** (`f≈0`) |
| **Creamer LDS** (real, fitted) | EM/Kalman-fit connectome-constrained linear-Gaussian **state-space** model; `connectome_constrained.pkl` | **reproduced PREPRINT** (STAM rel-corr 0.81, AVER 0.92; silencing operator validated **exactly** vs repo `calculate_stams`, max\|diff\|=0) | propagation member; `f_LDS` is `[INFERRED]` |
| **Sale & Richardson** path model | parameter-free Katz/resolvent `R=(I−0.1·A/ρ)⁻¹−I` on the Cook connectome | **presence-validated PREPRINT** (AUC 0.60–0.63 vs Randi atlas); its **silencing `f_SR` is a causal EXTRAPOLATION** (they validated presence-ranking, not node-removal) | propagation member; a *validated* occupant of the `f≈1` camp |
| **Structural null** | degree/path-count share, `(I−αA)⁻¹` structure-only | **structural-only** (no fitting, no functional data) | propagation member; carries the exact-null `f≈1` on unique relays |

**B-1 is resolved (not a dead end).** The real fitted Creamer LDS *can* express node-silencing cleanly (operator
validated exactly). Its lessons, carried honestly: (i) the α=0.95 masked-linear **proxy** of v1 **systematically
overstated** the LDS silencing effect and **manufactured** the FAMILY-2 sign-flip (motif #10 RMEL→OLLR→RMER:
proxy `−0.270` → real LDS `+0.009`); every proxy-based FAMILY-2 / sign-flip claim is **dropped**. (ii) The real
LDS is **not** a guaranteed `f≈1` ally on ported motifs; it joins the propagation class only on the LDS's-own-
connectome relay motifs (§2) — which is precisely why selection, not a new intervention, is the repair.

---

## 4. Controls (M-3 + M-4 + originals; each a named identifiability threat)

| Control | Threat | Pre-committed form | Status |
|---|---|---|---|
| **M-3 silencing-efficacy + SIGN pilot (HARD PRE-CONDITION)** | the single-neuron inhibitory-opsin arm is a **NEW capability** (only *stimulation* demonstrated on the Leifer C. elegans rig; soma-targeted 2P GtACR shown in **mouse**, not worm); GtACR Cl⁻-reversal unresolved in small graded (mostly non-spiking) neurons → sign/efficacy could invert every `f` | **before any outreach:** B's **own GCaMP must drop** under the opsin light (direct efficacy), **and** an independent sign cross-check (e.g. HisCl1/chemogenetic or hyperpolarisation control) in a pilot. Reword v1's "reuses demonstrated technology" → **"reuses the demonstrated stimulation/imaging rig; adds a not-yet-demonstrated single-neuron silencing arm requiring pilot validation."** | **gate** |
| **M-4 feedforward-only + gain probe** | silencing B also **unclamps B↔C recurrence** / shifts C's gain (a multiplicative confound the additive tone-subtraction cannot remove) → false `f>0` | **selection excludes reverse C→B edge** (all 59 motifs feedforward-only on the LDS mask). **Additionally** pre-register a reciprocal-loop stratification and a **gain probe**: a second non-B input driving C, tested B-intact vs B-silenced — if its gain changes, a multiplicative component is present and `f` is not purely feedforward. | **built into selection** + registered probe |
| Non-intermediate control **D** | "silencing *anything* perturbs C" (generic effect) | silence a degree-matched neuron **D NOT on an A→·→C path**; expect `f_D≈0`; ΔC must be specific to on-path B | original, kept |
| Silencing-tone (cond. 3) | B's tonic/baseline drive to C (disinhibition) | silence B **without** stimulating A; subtract; report the stim-A-evoked component only | original, kept |
| Multi-latency / compensation | homeostatic re-routing restores C | read ΔC at acute vs sustained windows; **acute** pre-committed as primary | original, kept |
| Sham / no-opsin (cond. 4) + NeuroPAL | silencing light co-recruits B's neighbours | sham light to opsin-free tissue + a no-opsin animal; NeuroPAL-verify neighbour activity unchanged | original, kept |
| Direction/sign | `f` sign artifacts | report ΔC **sign**; the 16 disinhibition relay motifs are pre-registered signed targets | original, kept + strengthened |

**Design (4 conditions per motif, within animal, interleaved):** (1) stim A, B intact → `R`; (2) stim A, B
silenced → ΔC; (3) silence B, no stim A (tone); (4) sham/no-opsin. Platform: Leifer 2P single-neuron
**stimulation** of A + whole-brain GCaMP + NeuroPAL (Randi 2023), **plus the pilot-gated soma-targeted inhibitory
opsin** silencing arm for B.

---

## 5. Decision rule + power (frozen)

**Primary endpoint:** per-motif ratio-robust fractional silencing effect `f = ΔC/R` (ΔC modelled with R as
covariate; `|f|≤1.2` stability gate), estimated across animals with a mixed-effects model (random intercepts for
animal and motif; non-intermediate control D as the null anchor). Primary contrast pools the relay set, after
subtracting the D / tone / sham controls (a result that fails any control is **inconclusive**, not positive).

**Pre-committed decision (before data):**
1. **relay-pooled `|f̄|` CI excludes `f_D` AND `|f̄|` large** (silencing or disinhibition) → **the wired 2-hop path
   carries causal signal; the first-hop-only twin is FALSIFIED**; the connectome-propagation class is supported.
   (SNSR-02's bounded-negative is *explained*: the twin's deep collapse is a real failure to route.)
2. **relay-pooled `f̄ ≈ 0` / CI includes `f_D`** → **consistent-with-the-twin** (diffuse/first-hop/direct) — but a
   **class statement, not positive confirmation**, carrying the network-compensation caveat (M-4) and the
   individual-wiring caveat (MINOR-4: "relay" is a Cook/LDS-reference property; the imaged animal may carry
   off-reference parallel routes, which can depress a true `f` even when B is wired).
3. **No** FAMILY-2 within-propagation-class verdict is drawn (retired per B-1). Decision on `f` magnitude + sign;
   no post-hoc motif/model/endpoint change after freeze.

**Power.** Pooled discrimination of `f` large vs `f≈0` is robustly powered (>0.99 even at N≈10 animals × ~5
motifs, and >0.99 under doubled σ_f; POWER.md). **Minimum viable experiment: ~8–10 animals × 6 relay motifs.**
The relay set supports it: of the 59, **40 have ≥8 animals and 25 have ≥10** in the pilot atlas. **Binding
constraint = the R≥0.05 selection** (response magnitude drives per-motif power, MDE₈₀≈0.033), not sample size —
already enforced in selection. Intermediate-`f` outcomes (0.3–0.6) remain characterised as inconclusive, not
mis-scored (MINOR-1).

---

## 6. Scope — what v2 does and does NOT license

- **Licenses:** a **twin-falsification existence test** — does *any* specific wired 2-hop route carry causal
  signal, adjudicating diffuse/direct vs connectome-masked propagation, which the observational Randi/Creamer
  atlas cannot separate. Novel intervention (no prior C. elegans study silences the wired intermediate B while
  stimulating A and reading C); PASS on prior art.
- **Does NOT license:** (i) finely discriminating the propagation models from each other (`f_SR≈f_null` corr
  0.989; LDS agreement partial) — no "model X beats Y" claim, no FAMILY-2 sign-flip (retired, B-1); (ii)
  reconstruction — this is **model discrimination on the polysynaptic stratum, not reconstruction**; `f` is an
  `[INFERRED]` property of PREPRINT models on across-animal calcium (calcium ≠ spikes; L1 identity-block persists);
  **prediction ≠ reconstruction; necessity ≠ correlation**; (iii) any positive confirmation of the twin from an
  `f≈0` outcome (the asymmetry, §1).
- **SNSR-02 reconciliation (carried):** "2-step paths carry most predictive info" (Sale & Richardson, by **AUC /
  response-presence**, in-sample structural) and "β_2hop = 0" (SNSR-02, held-out **amplitude** beyond a
  degree-preserving null) are **both true on different axes** — presence vs amplitude, in-sample structural vs
  held-out fitted. S&R's own result (2-hop path-count alone AUC 0.601 ≈ full 0.603) is exactly the degree
  structure SNSR-02's null absorbs. No contradiction.

---

## 7. Readiness for independent RE-review

All five CHANGES-REQUIRED items are addressed in-text: **M-1** (reframe to asymmetric twin-falsification; §1),
**M-2** (FAMILY-1 does not depend on the LDS proxy; ratio-robust relay selection; §2, §5), **M-3** (silencing-arm
honesty + efficacy/sign pilot as a hard pre-condition; §4), **M-4** (feedforward-only selection + gain/recurrence
probe; §4), **B-1** (real fitted Creamer LDS; proxy sign-flip retired; §3). Minors folded in (ratio estimator,
intermediate-`f` power, individual-wiring caveat). Honest asymmetry preserved; PREPRINTs flagged; no overclaim.

**Provenance / footprint.** Synthesis + regeneration from **committed predictions only**: `relay_motifs_gen.py`
→ `relay_motifs.json` (reads `lds_predictions.json`, the frozen Cook connectome for the S&R `f_SR`, and the LDS
binary mask read-only for the reverse C→B edge). **No new fitting, no new wet-lab data, no bulk download**
(0 bytes pulled), **no outreach, no commit** (director commits). External LDS code/models remain gitignored.

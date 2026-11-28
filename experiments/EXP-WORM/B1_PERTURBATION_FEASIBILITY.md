# B1 Targeted Perturbation-Endpoint Weight-Identifiability Feasibility Study

**Work package B1-PERTURB-FEAS · P0 · CPU-only · 2026-11-25**
**Status: COMPLETE — carries a CONSEQUENTIAL FEASIBILITY CONCLUSION (MODIFY) flagged for independent adversarial review before any promotion into the B1 collaboration proposal.**

> ⚠️ **INTERNAL FEASIBILITY / DESIGN STUDY ONLY. NOT BIOLOGICAL EVIDENCE. NOT OUTREACH.**
> The silencing arm is **SIMULATION-ONLY**: single-neuron silencing of an intermediate neuron with
> whole-brain readout is **not present in the open DANDI:001075 atlas** (stimulation-only). Every
> perturbation endpoint `f` here is produced by the project's forward model, **not measured**. This
> study evaluates whether a targeted-perturbation B1 experiment is worth *proposing*, before any
> outreach or funding. It composes no message to any lab and implies no funding. CPU-only
> (`venv-eworm`). The **frozen receptor-sign run** (`.22`/`.21`, `gpu/outputs/addprop/`,
> `worm_addprop_run.py`) was confirmed running and **NOT touched** (read-only). No data committed.

---

## Why this exists (owner instruction; addresses Q3 of the B1 feasibility review)

`B1_FEASIBILITY_STUDY.md` (B1-FEAS) found that adding a measured **graded per-edge synaptic-weight**
field is **underpowered for GLOBAL PASSIVE held-out prediction**: through the project's saturating
graded recurrent forward model, the post-noise discriminability of true-weights-vs-shuffle collapses
to ≈0.008 (same-animal) / ≈0.001 (across-animal), invariant to sample size. Its **independent
adversarial review** accepted that headline *but scoped it* and raised **Q3**:

> *"the study tests ONLY the global passive amp-Spearman endpoint … it does NOT test
> perturbation-response, within-individual-contrast, or high-leverage single-motif endpoints, which
> are precisely the designs that can make a specific measured weight informative even when
> whole-network passive prediction is poor. This is the most under-covered question in the study."*

The owner authorized this bounded study (Director Decision 2026-11-25) to answer exactly that:

> **PRIMARY QUESTION — Do connection-specific synaptic strengths become more IDENTIFIABLE / predictive
> when evaluated through a TARGETED CAUSAL PERTURBATION (stimulate A, silence intermediate B, read
> downstream C) than through GLOBAL PASSIVE activity?**

Code (committed; outputs gitignored): `validation/b1_perturbation/perturbation_identifiability.py`.
Reproduce: `external/venv-eworm/bin/python validation/b1_perturbation/perturbation_identifiability.py`
(≈11 min CPU, deterministic seeds). It reuses the EXP-CAUSAL2HOP motif set + endpoint and the B1-FEAS
calibrated noise model.

---

## Step 1 — Motif selection (predefined, biologically-justified; reused verbatim)

We take the **27 PRIMARY motifs** of `EXP-CAUSAL2HOP/relay_motifs_v4.json` **unchanged**. Selection
rule (model-independent PRIMARY gate, from that file, repaired through `REVIEW_v3.md`):

- **MEASURED** `|ΔF/F(A→C)| ≥ 0.05` (above the causal-2hop MDE₈₀ ≈ 0.033 power floor);
- `A→B→C` **feedforward in BOTH masks** (LDS signed-propagation **and** Cook connectome; no reverse
  `C→B` chem or gap);
- **null-carried**: the parameter-free structural degree/path-count null predicts a large silencing
  effect `|f_null| > 0.5` (these are the highest-structural-leverage relays);
- `≥ 6` animals contribute the measured `A→C` readout; twin `|f| < 0.1`.

All 27 are present in the Cook hermaphrodite connectome (24 unique A, 22 unique B, 19 unique C). This
is a **PREDEFINED** rule (not tuned here), so the selection does not require owner input and is not
circular w.r.t. the weight question. We additionally **stratify by `n_inter`** (number of parallel
wired intermediates between A and C), which turns out to be the decisive axis (Step 6).

## Step 2 — Primary endpoint (precise definition)

Reused from `causal2hop_predict.py`:

```
f = ΔC / R ,   ΔC = resp_C(stim A) − resp_C(stim A, B silenced) ,   R = resp_C(stim A)
```

`f` = fraction of C's A-evoked response abolished by silencing the wired intermediate B. Silencing =
**complete node removal** (zero B's row AND column in `chem` and `gap`), recompute the forward
response. The **passive comparator** endpoint is the amplitude `|R| = |resp_C(stim A)|` (no silencing)
— the quantity whose graded-weight footprint B1-FEAS found swamped by noise.

## Step 3 — Within-individual contrast, and the honest data status

The silencing contrast is **within one preparation**: `R` and `R_silenced` are read in the *same*
animal, so `ΔC` **cancels the across-animal idiosyncrasy term** that caps the B1-FEAS across-animal
regime (review Q3(c)). This is the design's structural advantage — *but it is only realizable with a
measurement the open data does not contain.* **DANDI:001075 is stimulation-only**: it has the measured
`R = A→C` response (real, per-motif `meas_AC`), but **no single-neuron silencing of B with whole-brain
readout**, so `R_silenced` — and therefore every `f` in this study — is **SIMULATION-ONLY**. The exact
missing biological measurement is named in the GO/MODIFY/NO-GO section.

## Step 4 — Models: saturating default + ≥1 justified alternative

Forward model = the project graded recurrent net (`gpu/worm_infer.Forward`: sigmoid graded release,
chem exc/inh + gap, RK2-settled tail-mean) on the **real 302-neuron Cook connectome**. Three variants
(`PARAMS = [Gl, gsyn_exc, gsyn_inh, ggap, Vth, kw]`):

| model | params | rationale |
|---|---|---|
| **saturating** (default) | `[0.20,0.80,0.80,0.30,0.0,0.20]` | project mid-prior; sharp sigmoid (saturating) — the B1-FEAS model. |
| **near_linear** (alt.) | `[0.20,0.80,0.80,0.30,0.0,0.50]` | widest-prior slope `kw=0.5` → release ≈ linear over the operating range (**less saturating**); review Q1: less compression of weight heterogeneity. |
| **near_critical** (alt.) | `[0.08,1.20,1.20,0.60,0.0,0.15]` | high recurrent gain (low leak, high gsyn/ggap) → near instability; review Q1: *"a model near instabilities/bifurcations could AMPLIFY per-edge weight differences."* (checked stable, no NaN.) |

**Plausible-weight ensemble:** per-chem-edge lognormal multiplier `exp(σ·N(0,1))` on the count
connectome (same device as B1-FEAS `realistic_sizing`), `σ ∈ {0.5, 1.0}` bracketing the count→
functional-weight conversion uncertainty (fold-spread 1.6×/2.7×). Each of 16 draws = one "plausible
worm"; the spread of `f` across draws is how much plausible graded weights move the endpoint — the
**signal** an experiment would resolve.

## Step 5 — Realistic noise, propagated to the perturbation endpoint

B1-FEAS calibrated (DANDI:001075, read-only): readout `σ_w` = **0.057** (median) / 0.089 (mean) ΔF/F;
intra single-trial `r=0.61`. Because the silencing is a within-animal contrast, idiosyncrasy cancels
in `ΔC`; delta-method propagation to `f`:

```
Var(f) ≈ (σ_w² / (k·R²))·(2 + f²)   per animal, k trials/condition      (measurement)
       ⊕ ICC_f·f²  between animals (fraction varies across animals, ICC≈0.15, causal2hop)
SE(mean f over N animals) = sqrt[(Var_meas + Var_bio)/N]
```

`R = meas_AC` is **MEASURED/real** per motif (0.05–0.31 ΔF/F); `f` and its weight-spread are
simulation-only. The passive comparator carries the across-animal idiosyncrasy that does **not**
cancel: `Var(|R|) = σ_w²/k + ICC·R²` (the B1-FEAS pooled regime). Three realistic experiment sizes:
MVE `N10×k8`, mid `N15×k8`, expanded `N20×k16` (the causal-2hop POWER.md ranges).

## Step 6 — THE CRUX: are plausible weights experimentally distinguishable at the perturbation endpoint?

Identifiability SNR = **(plausible-weight spread of the endpoint) / (measurement SE at N×k)**. SNR ≥ 1
⇒ an experiment of that size resolves differences among plausible weights (weights identifiable).

**Perturbation endpoint `f` vs passive endpoint `|R|`, median over the 27 PRIMARY motifs:**

| model (σ) | endpoint | SNR N10·k8 | SNR **N15·k8** | SNR N20·k16 | **#identifiable (SNR≥1) / 27**, N15·k8 |
|---|---|---|---|---|---|
| saturating (1.0) | **perturbation** | 1.13 | **1.38** | 1.63 | **10** |
| saturating (1.0) | passive | 0.004 | 0.005 | 0.006 | **0** |
| saturating (0.5) | perturbation | 0.73 | 0.90 | 1.12 | 9 |
| near_linear (1.0) | perturbation | 0.54 | 0.66 | 0.90 | 8 |
| near_critical (1.0) | perturbation | 0.53 | 0.65 | 0.81 | 9 |
| *(any model)* | passive | ≈0.00 | ≈0.00 | ≈0.00 | **0** |

**Result:** the perturbation endpoint is **~100–300× more weight-identifiable** than the passive
endpoint. At a realistic `N15×k8`, **10 of 27 motifs** cross SNR ≥ 1 at the perturbation endpoint
(median SNR ≈ 0.65–1.38 depending on model); at the passive endpoint **0 of 27** do (median SNR ≈ 0.005
— reproducing the B1-FEAS "graded weights invisible to passive prediction" headline in this harness).
The direction is **model-independent** (every model: perturbation ≫ passive); the magnitude is
model-dependent (saturating strongest, SNR 1.38; near_linear / near_critical ≈ 0.65).

**Where the identifiability lives — the mechanism (decisive).** Stratifying by parallel-path count:

| stratum | count | median perturbation SNR (N15·k8) | median `f` | median weight-spread `σ_f` |
|---|---|---|---|---|
| **sole relay** `n_inter = 1` | 11 | **0.10** | ≈0.95–0.99 | ≈0.00–0.03 |
| **multi-intermediate** `n_inter ≥ 2` | 16 | **1.75** | 0.26–0.88 | 0.12–0.33 |

The split is mechanistic and interpretable:
- **Sole-relay motifs**: B is the only A→C path, so silencing B abolishes the response **structurally**
  (`f ≈ 1`) *regardless of graded weight values* → tiny weight-spread → **NOT weight-identifiable**
  (these motifs discriminate *model class*, as the causal-2hop twin-falsification intends, but they do
  not identify *weights*).
- **Multi-intermediate motifs**: `f` = B's **routing share** among parallel paths, which is a direct
  function of the *relative graded weights* → large weight-spread (SNR up to **4.75**, e.g. AVER→RIMR→
  RMDL) → **weight-identifiable**. These are exactly the motifs where graded weight *magnitude* matters.

So the honest answer to the primary question is **YES, but specifically for parallel-path motifs**:
targeted perturbation makes graded weights identifiable **where the endpoint is a routing-share**
(n_inter ≥ 2), and does **not** rescue weight identifiability where the endpoint saturates to `f≈1`
(sole relays). Coverage caveat: **8 of 27** motifs give an undefined `f` because the forward model
produces ≈0 simulated response at C (below floor) — identifiability is assessed on the **19/27** with a
defined simulated response.

## Step 7 — Controls (reused causal-2hop + measured_constraint null taxonomy)

- **Structural (degree-matched off-path D).** For each motif we silence a neuron **D** matched to B in
  total degree but **off the A→B→C path** (not a common intermediate, no A→D or D→C edge). Result:
  `f_D` median = **−0.001** (saturating σ1.0) with negligible weight-spread (≈0.002) — silencing an
  off-path neuron abolishes **none** of C's response. The perturbation effect is **pathway-specific,
  not generic**. (One control motif, RMDVL→SAAVL→AVAL, shows an `f_D` ratio artifact from a
  near-zero denominator — a division blow-up, not a real effect; the median is robust.)
- **Parameter-matched shuffle null.** A matched edge-shuffle of the weight field (same lognormal
  marginal, scrambled topology) gives `f` weight-spread **0.178 ≥** the true-topology 0.120. **Honest
  consequence:** `f` is sensitive to weight heterogeneity *generically* — so the endpoint being
  weight-**sensitive** (necessary for identifiability, and ≫ passive) does **not** by itself prove the
  *specific true weights* are **reconstructable**; it proves `f` *constrains* the weight field. The
  parallel-path routing-share is what is constrained, and a weak/strong-path degeneracy remains.
- **Sign / model nulls** are carried by the three forward variants (Step 4) and by the structural
  null `f_null` that defines the PRIMARY set.

---

## Passive-vs-perturbation sensitivity contrast (summary of Steps 6–7)

| | PASSIVE `|R|` (B1-FEAS endpoint) | PERTURBATION `f` (this study) |
|---|---|---|
| weight-spread of endpoint | ≈0.0001 (swamped) | 0.12–0.33 (multi-intermediate) |
| noise regime | across-animal idiosyncrasy does **not** cancel | within-animal contrast **cancels** idiosyncrasy |
| identifiable motifs (N15·k8) | **0 / 27** | **10 / 27** (concentrated in n_inter ≥ 2) |
| median SNR (N15·k8) | ≈0.005 | 0.65–1.38 (model-dependent) |

The perturbation endpoint wins on **both** levers the review predicted: a **larger weight-footprint**
(routing-share vs diffuse whole-network ranking) and **lower noise** (idiosyncrasy cancels in the
within-individual difference).

## Model-dependence (saturating vs alternative)

Unlike the passive endpoint — where the saturating nonlinearity *compressed* weights (B1-FEAS Q1) — at
the **perturbation** endpoint the saturating model gives weights the **largest** leverage on `f`
(median SNR 1.38) and the more-linear / near-critical variants give **less** (≈0.65). The routing-share
`f` is apparently *more* weight-sensitive when the release function saturates (competition among
parallel paths is sharpened). The qualitative verdict (perturbation ≫ passive; identifiability in
parallel-path motifs) holds in **all three** models; only the magnitude moves. This is a genuine
model-dependence and is stated as such — not a universal constant.

---

## GO / MODIFY / NO-GO — include targeted graded-weight measurement in the B1 proposal?

### Recommendation: **MODIFY** (flagged for INDEPENDENT ADVERSARIAL REVIEW before promotion)

**Include a targeted graded-weight-measurement component in the B1 collaboration proposal, but SCOPED**:
tie it to the **perturbation (silence-B) endpoint** on the **multi-intermediate (parallel-path,
`n_inter ≥ 2`) motif subset**, with a **within-individual** design — **not** as a global-passive
property-addition (which B1-FEAS correctly rejected), and **not** on the sole-relay motifs (where `f`
saturates and is weight-insensitive).

**Why MODIFY and not GO:**
1. **Simulation-only.** Every `f` is model-generated; the silencing arm is absent from the open data.
   This is design evidence that the endpoint *could* make weights identifiable — **not** biological
   proof that it does.
2. **Partial, model-dependent identifiability.** Median perturbation SNR hovers near 1 (0.65–1.38);
   only ~10/27 (≈10/19 with defined `f`) motifs clear SNR ≥ 1 at `N15×k8`, concentrated in the
   parallel-path subset; magnitude depends on the forward model.
3. **Sensitivity ≠ reconstruction.** The shuffle null shows `f` responds to weight heterogeneity
   generically, so measuring `f` *constrains* the weight field but does not demonstrate exact-weight
   recovery; the parallel-path degeneracy must be handled in the inference.

**Why MODIFY and not NO-GO:**
- The SNR advantage over passive is **large and model-independent in direction** (0/27 → 10/27), the
  off-path control is clean (`f_D ≈ 0`), and the best parallel-path motifs reach SNR 2–5 — a real,
  exploitable weight signal the passive endpoint entirely lacks. Discarding graded-weight measurement
  on the strength of the *passive* B1-FEAS result alone would be the over-generalization the review
  warned against. This study supplies the missing endpoint and **retains graded weights as a
  component**, exactly as the review's binding caution directed.

### The EXACT missing biological measurement (contrast is NOT data-supported)

The open DANDI:001075 atlas supports only the measured `A→C` response `R`. The perturbation contrast
requires, in the **same preparation**:
- **single-neuron inhibitory-opsin silencing of the intermediate B** (soma-targeted, e.g. stGtACR2 via
  a cell-specific driver, with 2P single-cell targeting — the **B1-A pilot capability**), **while**
- **stimulating A** (2P single-cell), **and**
- **whole-brain GCaMP readout with NeuroPAL identity** (to read C and verify B's physical neighbours
  are unperturbed), **with ≥8 trials/condition in each of ~15–20 animals** on the parallel-path motif
  subset.

Until that measurement exists, the `f`-distributions here remain simulation-only and no biological
identifiability claim can be made.

---

## Honesty record / boundaries

- **Simulation-only silencing; real-data noise + response anchors.** `f` is forward-model output; the
  noise `σ_w`, intra-reliability, and per-motif `R = meas_AC` are read-only from DANDI:001075. No
  biological validation of any `f`; no biological conclusion; no outreach; no funding implied.
- **Coverage.** 8/27 motifs have undefined simulated `f` (model response ≈0 at C); the identifiability
  verdict rests on the 19/27 with a defined response. A forward model that better reproduces the
  measured `A→C` responses would widen coverage.
- **Reliability ceiling.** The B1-FEAS corrected ceiling ≈0.3–0.4 is an estimate under specific
  assumptions, **not a universal maximum**; it is not used as a hard bound here.
- **Limits of the simulator.** The routing-share interpretation and the saturating-vs-linear ordering
  are properties of the graded recurrent model, not validated biophysics. The shuffle null shows the
  weight-sensitivity is partly generic.
- **No data committed** — code + this md only; the sweep JSON is a gitignored run artifact. The frozen
  receptor-sign run (`worm_addprop_run.py`, `gpu/outputs/addprop/`) was confirmed running and NOT
  touched; CPU-only (`venv-eworm`, `torch.set_num_threads`), no GPU used.

---

## ≤8-line summary

1. **Motifs:** the 27 EXP-CAUSAL2HOP **PRIMARY** relays, reused verbatim (predefined rule: measured
   `|ΔF/F(A→C)|≥0.05`, feedforward in LDS+Cook, structural-null-carried `|f_null|>0.5`, ≥6 animals);
   stratified by parallel-path count `n_inter`.
2. **Perturbation-endpoint identifiability (CRUX):** plausible graded weights ARE distinguishable above
   calibrated noise at the perturbation endpoint for **10/27 motifs** (median SNR 0.65–1.38) at
   `N15×k8` — vs **0/27** at the passive endpoint (median SNR ≈0.005): a **~100–300× SNR gain**.
3. **Where:** identifiability concentrates in **multi-intermediate motifs** (`n_inter≥2`, median SNR
   **1.75**, up to 4.75) where `f` is a graded-weight-dependent routing share; **sole-relay motifs**
   (`n_inter=1`) saturate to `f≈1` and are weight-**insensitive** (median SNR 0.10).
4. **Passive vs perturbation:** perturbation wins on both predicted levers — larger weight-footprint
   (routing share) and lower noise (within-individual silencing cancels animal idiosyncrasy).
5. **Model-dependence:** direction (perturbation ≫ passive) holds in all three models; magnitude is
   model-dependent — saturating strongest (1.38), near_linear/near_critical ≈0.65.
6. **Data status:** the silencing contrast is **SIMULATION-ONLY** (not in DANDI:001075); missing
   measurement = **single-neuron inhibitory-opsin silencing of B + 2P stim of A + whole-brain
   GCaMP/NeuroPAL readout, ≥8 trials × ~15–20 animals** (the B1-A capability).
7. **Controls:** off-path degree-matched D silencing `f_D≈0` (pathway-specific); shuffle null shows
   weight-**sensitivity** is partly generic → `f` *constrains* weights, does not prove exact
   reconstruction.
8. **Recommendation: MODIFY** — include targeted graded-weight measurement, scoped to the
   perturbation endpoint on parallel-path motifs in a within-individual design; NOT a global-passive
   property-addition. **Feasibility/design only; flagged for independent adversarial review before
   promotion; nothing sent, no biological conclusion.**

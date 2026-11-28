# RECON-B2-GENERALIZE — cross-stimulus / cross-cell generalization of the all-active model-class reconstruction (DESIGN + PRE-REGISTRATION, v2 post-review)

**Status: DESIGN + PRE-REGISTRATION + bounded DATA-ONLY feasibility. NOT SCORED. v2 —
independent design review resolved (GO-WITH-QUALIFICATION → all 5 conditions applied,
re-frozen).** Frozen manifest: `b2gen_manifest.json`. Feasibility (model-free):
`b2gen_feasibility.json`. Review: `B2GEN_DESIGN_REVIEW.md` (commit `b03e3da`). Original
freeze `8b15032`; this is the re-freeze. Builds on the CONFIRMED result
(`EXP-NEURON-RECON/allactive/CONFIRM_RESULT.md`, commit `9001986`; prereg `67fd348`).

## 0. Review resolution (v2) — GO-WITH-QUALIFICATION conditions 1–5

1. **[BLOCKER — RESOLVED, outcome (a)] Is the ramp withheld from the all-active too?**
   **YES — ramp features were NOT used in the Allen all-active training objective**, so the
   ramp is genuinely withheld for BOTH model classes and the asymmetric all-active-vs-AdEx
   primary is fair (no re-scope needed). Triple evidence (manifest `all_active_provenance`):
   (i) every cell's shipped `fit.json` `fitting.sweeps` records **Long Square sweeps only**
   (no ramp/short-square/ramp-to-rheobase in any of the 19); (ii) **Nandi et al. 2022** (Cell
   Reports, All-active Workflow standardizing Gouwens et al. 2018 Nat Commun 9:710;
   PMC9793758): all-active models are trained on **1-s DC long-square** features, and
   *"we evaluated it on novel (i.e., not included in the training/optimization) current
   stimuli"* — **ramp and noise are explicitly held out from optimization**; (iii) this is the
   same held-out status that made the CONFIRMED noise result fair. Residual caveat recorded:
   `fitting.sweeps` is the pipeline's representative sweep, not a full objective dump — the
   published long-square-only spec is the primary evidence (fit.json is consistent with it).
2. **Scoring specs frozen** (`scoring_specs`): identical ramp_window/first-spike extraction +
   spike detection (−20 mV/2 ms) for model and data (the new runner *imports* the feasibility
   function); a frozen model-non-spiking rule (cap at ramp-max current + flag); a per-model
   simulated **step-vs-ramp rheobase diagnostic** to decompose Δerr into calibration vs
   accommodation. The static-step CI-separated beat is a **mandatory gate** (keeps this a
   model-class test, not an excitability re-measure).
3. **Decision rule hardened** (§7 below): leave-one-out robustness to **each** dominant-shift
   cell independently (321707905, 483020137); shift-stratified readout (accommodation-strong
   |shift|≥20 pA = {321707905, 354190013, 386049446, 483020137} vs weak); dual honest-negative
   wording incl. the high-signal-cell-depletion caveat.
4. **3-cell model timing arm moved OFF the critical path** (claim-free; run only if cores
   free) — the defensible timing finding is already model-free (3/19 reliable). Cuts ~⅓ of the
   deferred all-active ramp-sim load.
5. **Real freeze commit** recorded in the manifest (`freeze` block): original `8b15032`,
   review `b03e3da`, re-freeze = this v2 commit.

---

## 1. What is already established (the platform)

`CLM-NEURON-ALLACTIVE-RECON-CONFIRMED` (GO-WITH-QUALIFICATION, independent review
`CONFIRM_REVIEW.md`): on 11 NEW non-Htr3a Allen mouse-cortical cells, the shipped
biophysical multi-compartment **all-active model CLASS** out-reconstructs a
long-square-refit reduced **AdEx** on held-out **frozen-noise** spike timing
(gamma, Δ=3 ms): **+0.152, cell-bootstrap 95% CI [+0.061, +0.263], 10/11 positive**,
surviving a long-square-refit-matched control. Explicitly **MODEL-CLASS / morphology
fidelity, NOT individual specificity (0%)**; timing-Γ only; single-cell somatic.

Two prior lessons are carried forward as hard constraints:
- **B1 reduced-AdEx negative + operating-point lesson** (`CONTROL_RESULT.md`): the
  single-neuron "own beats within-type template" advantage was an **excitability /
  operating-point artifact** — Γ conflates spike **rate/count** with **timing** under
  a rheobase-scaled stimulus. Any timing comparison across differently-exciting models
  is invalid without an **operating-point (spike-count) match**.
- Individual single-neuron functional identity in this data lives in **excitability**,
  not reconstructable fine timing beyond cell type.

## 2. Scientific question (the generalization gap)

> Do the reconstructed all-active models (NEVER re-fit) predict biological responses on
> a **fully withheld protocol class** better than the reduced AdEx — i.e. does the
> model-class reconstruction advantage **generalize out-of-protocol** — and does any
> generalization **separate model-class from individual-specific** structure?

The confirmed result is one protocol pair (fit long-square → test noise). B2 asks whether
the *same frozen models* transfer to a **third, dynamically distinct** stimulus class they
were never fit to.

## 3. Protocol audit (TASK 1 — real inventory, h5py/AllenSDK verified, not assumed)

All 19 confirm-eligible NWBs opened via `loader.Cell`. Per-cell protocol inventory saved
in `b2gen_protocol_inventory.json`. Presence across the 19 cells:

| protocol | cells | total sweeps | median/cell | role |
|---|---|---|---|---|
| **Long Square** | 19/19 | 446 | 22 | **fit domain** (already used; passive + spiking) |
| **Ramp** (24 pA/s, 0→800 pA, 33 s) | **19/19** | 55 | 3 | **WITHHELD test protocol (chosen)** |
| Short Square | 19/19 | 271 | 15 | first-spike latency ultra-precise (SD~0.05 ms) → Γ saturates, weak discriminator |
| Noise 1 / Noise 2 | 19/19 | 65 / 65 | 4 / 3 | already exhausted (fit / test in CONFIRM) |
| Square – 2 s Suprathreshold | 15/19 | 159 | 11 | step regime (≈ long-square); robustness only |
| Ramp to Rheobase | 10/19 | 24 | 2 | partial coverage; secondary |
| Short Square – Triple / Hold -60/-70/-80 | 11/19 … 1/19 | — | — | sparse; not used |

**Ramp** is the only fully-withheld protocol present in **all 19 cells** that probes a
**qualitatively different dynamical regime** (slow suprathreshold drive over tens of
seconds → spike-frequency adaptation / dynamic threshold accommodation), distinct from
both the 1-s long-square fit steps and the fast frozen-noise. The 3 ramp sweeps/cell are
**identical-slope repeats** (verified: 24 pA/s, 33.0 s, 800 pA max), enabling a
model-free reliability floor.

## 4. Feasibility (TASK 5 — bounded, DATA-ONLY, model-free, ran now)

`b2gen_feasibility.py` computed, per cell, the **same reliability statistic the B1/CONFIRM
pipeline computes before any fit** (safe pre-freeze): inter-repeat pairwise Γ ceiling
(Δ=3 ms, CI_lo>0 gate) for timing, and the per-repeat SD of the current-at-first-spike
for excitability. CPU-light (no sim); `nice`-d so as not to oversubscribe the 4 cores
saturated by RECON-B1c. Results (`b2gen_feasibility.json`):

| endpoint | reliability-valid cells | non-Htr3a | verdict |
|---|---|---|---|
| **Ramp rheobase** (current at 1st spike), cv<0.10 | **15/19** | **8** | **well-powered** |
| Ramp rheobase defined (any cv), ≥2 spiking reps | 16/19 | 9 | primary pool |
| Full-ramp spike-timing Γ (CI_lo>0) | **3/19** | 3 | **underpowered** |
| Early-ramp Γ (CI_lo>0) | 2/19 | 2 | underpowered |

**Two findings that set the design:**
1. **Ramp spike TIMING is biologically unreproducible.** Only 3/19 cells reach a
   reliability-valid Γ ceiling; spike COUNT varies 88–120 across *identical* repeats and
   first-spike time by >1 s (e.g. 321707905). Most cells' inter-repeat ramp Γ is ≈0 or
   degenerate. **Cross-protocol fine spike-timing cannot be a primary endpoint** — the
   *data* do not support it (exactly the "honest about which endpoints the data support"
   discipline). This is itself a scoped finding: the regime where the CONFIRMED timing
   advantage *cannot* be tested cross-protocol because the biology is not timing-reliable.
2. **Ramp EXCITABILITY is highly reproducible** (rheobase cv 0.5–13%, 15/19 cv<0.10) and
   carries real dynamic content: the **ramp−step rheobase shift** varies in sign and
   magnitude by cell (+81 pA for fast-spiking Pvalb 321707905; −62 pA for Nr5a1
   483020137; ≈0 for Rorb 479179020) — a genuine **dynamic-accommodation** signature a
   point model must get right to predict. This is the well-powered cross-protocol channel.

3 cells are **ramp-unusable** and excluded by data-only rule (frozen): 330080937 &
333785935 (Pvalb, **0 ramp spikes**), 478107198 (only 1 ramp sweep → no reliability pair).

## 5. Endpoints (TASK 2 — data-supported) and baselines (TASK 3)

### PRIMARY — Ramp dynamic-rheobase prediction (excitability; well-powered)
- **Observable** `I*` = injected current (pA) at the FIRST ramp spike (= ramp rheobase).
  `I*_obs` = mean over the cell's ramp repeats (reliability SD + per-cell MDE frozen).
  `I*_model` = current at the first spike of the model's **ramp simulation**.
- **Per-cell** `err_model = |I*_model − I*_obs|` (pA).
- **Primary contrast** `Δerr = err(AdEx-LS) − err(all-active)` (>0 ⇒ all-active generalizes
  better). Subgroup = **non-Htr3a excitability-primary (n=9)**; mean Δerr with
  **cell-grouped bootstrap 95% CI** (10k, seed 20261127).
- **Mandatory gate (review §2):** the all-active must **also beat the static-step-rheobase**
  simple baseline CI-separated. This is what makes the primary a **model-class dynamic-
  accommodation generalization** test, not a bare excitability/absolute-rheobase re-measure.
- **Per-model step-vs-ramp diagnostic (frozen, review §5d):** each model's *simulated* step
  rheobase is reported beside its *simulated* ramp rheobase, decomposing Δerr into
  absolute-rheobase **calibration** vs genuine ramp−step **accommodation** components.
- **Floor**: per-cell rheobase MDE = 1.96·SD/√n_rep; |Δerr| below the cell's MDE = within
  biological noise. **Power caveat (review §3):** ~2 of 9 cells have |shift|≤MDE and
  contribute Δerr≈0; n=9-with-near-zero-shift-cells is low power for the 7/9-positive clause,
  so a true-but-small advantage can land DOES-NOT-GENERALIZE/UNDERPOWERED (preserved negative).

### Baselines
- **Passive floor** — RC, no spikes (trivial null: predicts no ramp spiking).
- **Static-step-rheobase (SIMPLE, key)** — predict `I*_ramp = long-square step rheobase`
  (NO accommodation). A model earns credit **only** by capturing the ramp−step shift
  (pre-computed per cell). Caveat: step rheobase sits on the coarse LS amplitude grid
  (~20–40 pA); it is the models' own fit target, so it is the honest reference.
- **AdEx-LS (STRONG)** — reduced single-compartment AdEx fit on long-square (CONFIRM
  Option-A params, **reused verbatim** from `allactive/ckpt_ls_control`), the point-neuron
  contrast. Both model classes are fit on long-square; neither ever sees the ramp.
- **Donor all-active** — same-cre-line held donor all-active (individual-vs-class, below).

### SECONDARY A — individual vs model-class (own vs same-type donor)
Does the cell's **own** all-active predict its ramp rheobase better than a same-cre-line
**donor** all-active? Pre-registered expectation from the CONFIRMED model-class-not-
individual result: **own ≈ donor** (type-level). A large own>donor gap would be new
evidence of individual-specific generalization (would trigger re-review).

### OFF CRITICAL PATH — operating-point-matched ramp timing (CLAIM-FREE; review §4)
The 3-cell model timing arm is **moved off the critical path**. The only defensible timing
finding — *cross-protocol fine spike timing is not reliably testable in this data* — is
**already established model-free** by the feasibility pass (3/19 reliability-valid; data
self-ceiling only 0.06–0.15), with no NEURON sim. A 3-cell model comparison inside a
[0, ~0.12] band is uninformative. **Do not dispatch it in the primary ramp-sim batch**; run
only if cores are free after the primary sims, bearing **no claim, not even directional**
(removes ~⅓ of the deferred load). **If run**, the **mandatory operating-point (spike-count)
match** is carried forward from `CONTROL_RESULT` (ramp COUNT varies 88–120 across identical
repeats → raw Γ conflates rate with timing): per-repeat count-match by bisection on input
gain with the B1 quality gate `|Nm−Nd| ≤ max(2, 0.10·Nd)` (data count varies, so match
per-repeat then average; fallback = median-count repeat), **plus** the rate-robust
count-conditioned coincidence index, with **no timing statement for any unmatched sweep**.

## 6. No-leakage / fairness (carried forward)
- Fit domain = long-square ONLY (both classes); test domain = Ramp ONLY. Disjoint
  protocols, disjoint sweep numbers. Neither model is **ever** fit, tuned, or selected on
  the ramp. Models are reused byte-for-byte from the CONFIRMED experiment (shipped Allen
  all-active; `ckpt_ls_control` AdEx-LS) — B2 adds **zero** refit.
- All-active ramp simulation uses the same build (`run_allactive.build_model`, NEURON
  9.0.2, dt 0.025 ms, truncated axon, 1 s zero-current preroll) over the full ramp window —
  a **new ramp-windowed runner** is the only new sim code (the existing `sim_sweep`
  hardcodes the noise epoch); it reuses `build_model` verbatim and changes only the clip
  window and tstop. **This is the deferred heavy CPU step** (ramp ≈ 6.8 M samples / 34 s →
  ~1.4 M NEURON steps/sweep × ~48 spiking sweeps).
- Htr3a reported separately (not in the primary), per the CONFIRM reviewer's wording rule.

## 7. Decision rule (frozen in `b2gen_manifest.json`, applied by the scorer post-review)
Primary subgroup = **non-Htr3a excitability-primary (n=9)**; need_pos = ⌈0.7·n⌉ = 7.
- **GENERALIZES** iff n≥5 AND mean Δerr>0 AND cell-bootstrap 95% CI lower bound>0 AND
  ≥7/9 cells individually positive AND the all-active **also** beats the static-step-rheobase
  simple baseline (CI-separated) AND **leave-one-out robust to dropping EACH of the two
  dominant-shift cells independently** (321707905 +81 pA, 483020137 −62 pA) — the Δerr CI
  **and** the static-step beat must each stay separated>0 with either removed (review §6.1).
  A positive resting on one cell does **not** qualify.
- **Shift-stratified readout (report):** Δerr and the static-step comparison reported
  separately for accommodation-**strong** (|shift|≥20 pA: 321707905, 354190013, 386049446,
  483020137) vs **weak** cells. The signal must live in the strong stratum; a weak-only
  signal is an absolute-rheobase-calibration artifact, not accommodation generalization.
- **DOES NOT GENERALIZE** iff n≥5 but CI includes 0 / mean≤0, or the static-step beat or
  either dominant-cell LOO fails. **Honest reading states BOTH** (review §6.2, a negative is
  ambiguous between them): (1) the model-class advantage is **protocol-specific** (noise, not
  the slow-ramp accommodation regime); AND (2) **selection caveat** — the ramp-usable pool is
  CONFIRM non-Htr3a (11) minus the two highest-signal Pvalb cells (330080937 ΔΓ +0.599,
  333785935 +0.315) excluded data-only for 0 ramp spikes, so a negative is also consistent
  with "the strongest cells are absent from the ramp-usable set." Do not over-attribute.
- **UNDERPOWERED** iff n<5 (or near-zero-shift dilution realized post-bootstrap).
A positive, a null, and a negative are all pre-registered outcomes. **No ORKB/strong claim
is registered by this file.** A negative is a publishable scoping of the CONFIRM claim.

## 8. Compute posture (TASK: do not oversubscribe)
4 cores saturated by RECON-B1c (load ≈ 4.0). Everything here is DATA-ONLY (h5py reads +
bootstrap), ran `nice -n 19`. The 2 idle GPUs are not useful for NEURON (CPU-bound), so no
GPU pilot. **Heavy all-active ramp sims are NOT started**; they wait for the supervisor to
dispatch after B1c frees CPU and after this design passes review. B1c and its frozen files
were not touched.

## 9. Hand-off / status
**Independent design review COMPLETE** (`B2GEN_DESIGN_REVIEW.md`, `b03e3da`):
GO-WITH-QUALIFICATION. **All 5 conditions resolved and re-frozen (v2, §0).** The blocker is
cleared with documented provenance (ramp NOT in the all-active training objective →
asymmetric primary is fair). **Ready for the supervisor to dispatch the deferred ramp
NEURON sims once B1c frees CPU.** Dispatch batch = all-active + AdEx-LS ramp sims + the
per-model step-rheobase diagnostic (+ donor all-active for SECONDARY A); the 3-cell timing
arm is OFF the critical path (optional, claim-free). The new ramp-windowed runner must
import the feasibility extraction function (identical spike detection/first-spike rule).
Then the scorer applies the frozen rule. No ramp model score exists in the tree yet.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

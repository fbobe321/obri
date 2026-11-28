# B1 Targeted-Perturbation Weight-Identifiability (B1-PERTURB-FEAS) — Independent Adversarial Review

**Date:** 2026-11-25 · **Reviewer role:** INDEPENDENT adversarial (did NOT author B1-PERTURB-FEAS,
B1-FEAS, EXP-CAUSAL2HOP, the B1 initiative, or the receptor-sign run). ·
**Target:** `experiments/EXP-WORM/B1_PERTURBATION_FEASIBILITY.md` (B1-PERTURB-FEAS, 8aae503) + code
`validation/b1_perturbation/perturbation_identifiability.py`. ·
**Context read:** `B1_FEASIBILITY_STUDY.md` + `B1_FEASIBILITY_REVIEW.md` (the passive predecessor and
its review — Q3), `EXP-CAUSAL2HOP/relay_motifs_v4.json` + the reused `f` endpoint,
`OBRI_DIRECTOR_DECISION_2026-11-25_B1_PERTURBATION_FEAS.md`. ·
**Mode:** CPU-only, `OMP_NUM_THREADS`/`torch.set_num_threads` = **2** (did not contend with the frozen
GPU workers' CPU). **Read-only** w.r.t. the frozen receptor-sign run (`.22/.21`,
`gpu/outputs/addprop/` — confirmed two live workers present and untouched throughout; its
`partial_result.json` continued to be written by its own process). I re-ran the gitignored synthetic
script in `venv-eworm`; it wrote only gitignored `validation/b1_perturbation/outputs/`. **No
biological conclusion of my own; nothing launched; no outreach; md deliverable only.**

---

## VERDICT: **SOUND-WITH-CORRECTIONS**

The headline **reproduces exactly and is robust**: at the perturbation endpoint, plausible graded
weights are distinguishable above calibrated noise for **10/27 motifs** (SNR ≥ 1) vs **0/27** at the
passive endpoint, concentrated entirely in the parallel-path (`n_inter ≥ 2`) subset. I independently
re-ran the script with LOW threads and got the committed numbers to the digit across all four
model/σ configurations, and the 10-vs-0 result **survives** the two most consequential stress tests
(a corrected delta-method factor; the ICC between-animal term swept 0.066→0.30). The **MODIFY**
recommendation — include a targeted graded-weight measurement, *scoped to the perturbation endpoint
on parallel-path motifs in a within-individual design* — is **scientifically justified as a
design-prioritization conclusion**, provided three corrections are made and the framing is held to
"the perturbation endpoint CONSTRAINS (does not reconstruct) relative weights."

The corrections all push one way: the study's **reported central magnitudes are inflated by a
labeling choice** ("median over the 27 motifs" is really a median over the favorable 19 with a
defined response), and the **"signal" is defined entirely by an imposed weight prior** rather than
measured. Neither overturns the 10-vs-0 comparison; both must be stated plainly before this informs a
real acquisition-priority decision.

Severity tags: **BLOCKER** (must fix before use) · **MAJOR** · **MINOR**. There are **no BLOCKERs**.

---

## What I reproduced vs could not

**Reproduced exactly** (re-ran `perturbation_identifiability.py`, `venv-eworm`, 2 threads, STEPS=150,
n_draws=16, σ∈{0.5,1.0}; deterministic seeds; wall 281 s):

| config | f_median | fD_median | pert SNR (N15·k8) | #id pert/pass | doc |
|---|---|---|---|---|---|
| saturating σ0.5 | +0.824 | −0.003 | **0.90** | **9/0** | ✓ 0.90, 9/0 |
| saturating σ1.0 | +0.827 | −0.001 | **1.38** | **10/0** | ✓ 1.38, 10/0 |
| near_linear σ1.0 | +0.864 | −0.000 | **0.66** | **8/0** | ✓ 0.66, 8/0 |
| near_critical σ1.0 | +0.819 | −0.002 | **0.65** | **9/0** | ✓ 0.65, 9/0 |

Also reproduced: the stratum split (sole-relay `n_inter=1` median SNR **0.10**; multi `n_inter≥2`
median **1.75**); **all 10 identifiable motifs are `n_inter≥2`**; off-path control `fD_median=−0.001`
with spread 0.0022 (clean, pathway-specific); shuffle null `f`-spread **0.178 > true 0.120**; passive
weight-footprint median **0.0001** (swamped); passive SNR max over motifs **0.046**, median 0.005.

**Independently derived beyond the doc:** per-motif SNR vs `n_inter` and vs `σ_w/R`; the stratum of
the 8 undefined-`f` motifs; median-SNR recomputed over all 27 (NaN→0); the corrected delta-method
factor; ICC sensitivity (0.066/0.15/0.30); prior-spread scaling (σ0.5 vs σ1.0 signal ratio).

**Could not do (scope/CPU, flagged honestly):** validate any `f` biologically (the silencing arm is
absent from open data — the study's own central caveat); run a genuinely biophysical forward model
(reasoned from the three provided variants instead); resolve the weight-degeneracy the shuffle null
exposes (out of scope — it would require the real measurement).

---

## Claim 1 — The crux: ~100–300× more weight-identifiable; 10/27 vs 0/27

**Finding: the 10-vs-0 result and the order-of-magnitude advantage REPRODUCE and are ROBUST. Two
corrections to the *reported magnitude* are required; neither overturns the comparison.**

**1a — the comparison is real and large [reproduced].** The perturbation endpoint's weight-footprint
(`σ_f` median 0.120) exceeds the passive amplitude's weight-footprint (0.0001) by ~1200×, *before any
noise*. This is the decisive lever: even if the passive endpoint were granted the same within-animal
noise treatment, its signal is ~10³× too small, so 0/27 passive is not an artifact of the
within-vs-across noise contrast — it fails on the signal side. The "~100–300×" SNR-ratio figure is
therefore directionally safe (it is 1–2 orders of magnitude under every scenario I ran).

**1b — "median SNR 1.38 over the 27 PRIMARY motifs" is actually a median over 19 [MAJOR].** 8/27
motifs have an undefined `f` (forward model gives ≈0 response at C). `np.nanmedian` drops them, so the
Step-6 table figure labeled "median over the 27 PRIMARY motifs" is a median over the **19 defined**.
Recomputed over all 27 (undefined counted as non-identifiable, SNR→0) the median SNR is **0.395**, not
1.38 — a **3.5× inflation from the label**. Critically, **7 of the 8 undefined motifs are sole-relay
(`n_inter=1`)**, i.e. exactly the low-SNR stratum; excluding them lifts the median. This does **not**
touch the headline **count** (the `#identifiable` cells use `nansum`, so **10/27 and 0/27 are honest**
and the 10-vs-0 contrast stands), and the study *does* say elsewhere "assessed on the 19/27" and
reports "≈10/19". But the Step-6 median column and the derived "median SNR 0.65–1.38" / "~100–300×"
should be relabeled "median over motifs with a defined simulated response (19/27)", and the over-27
median (~0.4) shown alongside, or a skeptic will read 1.38 as typical when the typical PRIMARY motif
(including the saturating/null-response ones) is well below 1.

**1c — the "signal" scales ~linearly with the imposed lognormal prior spread [MAJOR, framing].** The
numerator `σ_f` is the spread of `f` across 16 lognormal weight draws; it is a direct function of the
assumed `σ`. Measured: median signal ratio σ0.5/σ1.0 = **0.624** over defined multi motifs (≈ the
fold-spread ratio), and the headline drops from 10/27 (median 1.38) at σ1.0 (2.7× fold) to 9/27
(median 0.90) at σ0.5 (1.6× fold). So the identifiability verdict sits **right at threshold** and a
*smaller* plausible-weight prior would push most motifs below SNR 1. The "signal an experiment would
resolve" is **prior-defined, not measured** — the study brackets it (σ∈{0.5,1.0}) but should foreground
in the verdict that the result requires the true graded-weight uncertainty to be at least ~1.6–2.7×
fold for the perturbation endpoint to be identifiable at N15·k8.

**1d — delta-method factor is mis-derived, but conservatively [MINOR].** The code/doc use
`Var(f) ≈ (σ_w²/(k·R²))(2 + f²)`. Propagating `f = ΔC/R = 1 − R_sil/R` with independent readout noise
on `R` and `R_sil` (and the shared-`R` covariance) gives `(σ_w²/(k·R²))(2 − 2f + f²)`. The code omits
the `−2f` covariance term, so it **overstates** measurement variance (for `f>0`) and **understates**
SNR. Correcting it *raises* the count to **11/27** (median 1.42). So the error is in the conservative
direction and does not threaten the headline — but it is wrong, signals the delta derivation was not
checked, and should be fixed. First-order delta validity itself is fine for the identifiable motifs
(all have `R = meas_AC ≥ 0.055` bounded away from 0; `σ_w/R` for the 10 identifiable is 0.18–1.03,
and the saturation that produces `f≈1` lives in the forward *model*, not in the noise propagation —
the readouts `R`,`R_sil` remain additive-noise ΔF/F quantities). The small-`R` motifs where delta is
weakest all have large SE → SNR≪1 → excluded, so the weak region does not generate false positives.

**1e — ICC term is robust and conservative [MINOR].** The between-animal `f`-variance `var_bio =
ICC·f²` is booked entirely as noise, though it partly reflects genuine across-animal weight
differences (a mild double-count that depresses SNR). Swept: ICC 0.066 → 12/27 (median 1.83); 0.15 →
10/27 (1.38); 0.30 → 10/27 (median exactly 1.00). The **count is stable at 10–12/27** across the
measured ICC range; only the median magnitude moves. For high-`f` motifs (e.g. CEPVR→IL2VR→RMEL,
f=0.83) `var_bio` dominates `var_meas` ~9×, so those sit near threshold — but they are not what the
positive verdict leans on.

*Verdict (Claim 1):* **crux reproduces; 10-vs-0 robust.** Corrections: (i) relabel the median-SNR /
"~100–300×" figures as medians over the 19 defined-response motifs and show the over-27 median (~0.4);
(ii) foreground the prior-spread dependence (result is at threshold and needs ≥~1.6–2.7× fold weight
uncertainty); (iii) fix the delta factor (conservative). **MAJOR-with-corrections; headline stands.**

## Claim 2 — Mechanism: routing-share (multi-intermediate) vs saturation (sole relay)

**Finding: the mechanism is REAL and reproduces, but `n_inter ≥ 2` is NECESSARY, not SUFFICIENT — the
operative predictor is "B carries a partial routing share (f meaningfully below 1)," which the clean
stratum story obscures.** [MINOR→MAJOR for scoping precision]

Sole relays saturate: the defined `n_inter=1` motifs have `f` = 0.95–1.03 with `σ_f ≈ 0` → median SNR
0.10, **0/11 identifiable** — exactly as claimed (silencing the sole path abolishes C structurally,
weight-independent). Multi-intermediate motifs where `f` is a mid-range routing share
(0.20–0.60) reach SNR 2–5 (e.g. AVER→RIMR→RMDL f=0.26, SNR 4.75; OLQVR→RIH→URYVR 4.04;
SAAVL→RIMR→RMDL 3.48). **But within `n_inter≥2` the split is heterogeneous: only 10 of 15 defined
multi motifs clear SNR 1.** Five multi-intermediate motifs are NOT identifiable because their `f`
still saturates to ≈0.95 (AVAL→RIMR→RMDL `n_inter=3`, f=0.95, SNR 0.30; FLPL→ADEL→RIVR f=0.95, SNR
0.39) or because `σ_f≈0` despite mid `f` (URYVL→RIH→BAGL f=0.86, σ_f=0.000, SNR 0.00). So the real
identifiability predictor is **"B carries a partial routing share,"** which correlates with but is not
equivalent to the parallel-path *count*. The MODIFY scopes to "`n_inter≥2`," which over-includes ~⅓ of
that subset; it should scope to "parallel-path motifs where the silencing fraction `f` is bounded away
from 1 (B is a partial, not sole, route)." Direction is **model-independent** (near_linear multi
median 1.44, near_critical 1.69; sole ≈0 in all); magnitude model-dependent (saturating strongest).
One wrinkle: in near_critical not all identifiable motifs are multi (one sole relay crosses) — a minor
exception to the clean split. The claim that saturation *sharpens* routing competition (saturating
gives weights the *largest* leverage on `f`, opposite to the passive endpoint) is borne out and is a
genuine, interesting model-dependence, correctly flagged as such.

*Verdict (Claim 2):* mechanism **sound and model-robust in direction**; tighten the scope from
"`n_inter≥2`" to "partial-routing-share motifs (`f` bounded away from 1)," since ~⅓ of `n_inter≥2`
motifs saturate and are not identifiable.

## Claim 3 — Sensitivity ≠ reconstruction (the honesty line)

**Finding: handled HONESTLY. The study does not over-claim reconstruction.** [no correction]

The shuffle null is the strongest internal admission: a matched edge-shuffle (same lognormal marginal,
scrambled topology) produces a *larger* `f`-spread (**0.178**) than the true topology (**0.120**). The
study reports this and draws the correct conclusion: `f` is weight-**sensitive generically**, so a
measured `f` **constrains** the weight field (and dwarfs the passive endpoint) but does **not** prove
the *specific* true weights are recoverable; a weak/strong-path degeneracy remains. The MODIFY is
scoped accordingly ("constrains, degeneracy must be handled in inference"; "not exact-weight
recovery"). A skeptic could push further — that wrong-topology weights move `f` *more* than true ones
means the endpoint, taken alone, is a poor discriminator of the true weight configuration — but the
study does not claim otherwise; it claims detection/constraint of a routing-share, scoped to a
within-individual design, which is defensible. **This line is the study's strongest feature.** The one
improvement: state explicitly that `shuffle > true` means the endpoint is at best a *constraint on an
aggregate routing-share*, not an identifier of individual conductances, and that the acquisition's
payoff is correspondingly bounded (see Claim 5).

## Claim 4 — Simulation-only honesty + the named missing measurement

**Finding: appropriately hedged; the named missing measurement is correct and necessary.** [no
correction]

Every `f` is forward-model output; only `R=meas_AC` (per-motif amplitude anchor, 0.055–0.312 ΔF/F),
`σ_w`, and the reliabilities are real/read-only from DANDI:001075 — the study states this repeatedly
and prominently (banner, Step 3, honesty record). Single-neuron silencing of an intermediate with
whole-brain readout is genuinely absent from the stimulation-only open atlas, and the recommendation
is **MODIFY, not GO**, explicitly because the endpoint is simulated. The named missing measurement —
single-neuron inhibitory-opsin silencing of B (soma-targeted stGtACR2, cell-specific driver, 2P
single-cell targeting) + 2P stim of A + whole-brain GCaMP/NeuroPAL readout, ≥8 trials/condition ×
~15–20 animals, on the parallel-path subset — is exactly the within-individual contrast the design
requires, and the trials/animals match the B1-FEAS calibrated-noise regime (k≥8 to reach the readout
ceiling; N~15–20 for between-animal `f`-variance). It is correctly tied to the B1-A pilot capability.
**No correction**, beyond: the required N/k should be derived from a *pre-registered MDE at the
corrected (over-27) median SNR and a defended weight-prior*, not from the favorable 19-median (ties to
Claim 1b/1c and to pre-condition #4 of the predecessor review).

## Claim 5 — Strongest objection a skeptic/funder would raise

> *"You have shown that a simulation is internally sensitive to its own imposed parameters. The entire
> 'signal' is the spread of a model output `f` across a lognormal weight prior YOU chose (and it
> scales ~linearly with that choice — halve the prior and the verdict falls to threshold); the
> endpoint `f` is never measured (single-neuron silencing + whole-brain readout is not in the open
> data); the forward model is unvalidated biophysics; and your own shuffle null shows WRONG-topology
> weights move `f` MORE than the true ones, so the endpoint detects 'weights matter' but cannot
> identify WHICH weights. The 'median SNR 1.38' you headline is a median over the favorable 19 of 27
> motifs — over all 27 it is ~0.4 — and only ~10 motifs clear threshold, scoped post hoc to a
> parallel-path subset, ~⅓ of which saturate anyway. So you are proposing a costly single-neuron-
> silencing acquisition on the strength of a triple-conditional (imposed prior AND faithful model AND
> an unavailable measurement) whose honest payoff is a degenerate *constraint* on an aggregate
> routing-share for ~10 circuits."*

**The defensible claim the study actually earns** (and should foreground): *relative to the GLOBAL
PASSIVE endpoint OBRI already uses — which carries essentially zero graded-weight footprint (0/27) —
a targeted within-individual silencing contrast on parallel-path motifs is categorically more
weight-sensitive (10/27, concentrated and mechanistically interpretable), making it the DESIGN worth
proposing IF a graded-weight measurement is acquired at all, and identifying WHERE (partial-routing-
share motifs) it would pay off.* That is a legitimate **design-prioritization** conclusion (which
endpoint, which motifs, which design), not a biological identifiability claim — and the MODIFY is
worded as the former. The objection does not defeat MODIFY; it bounds it, and the study already
accepts most of it (simulation-only, prior-defined signal, constraint-not-reconstruction). The
residual gap the study should close is Claim 1b/1c: stop leading with the 19-median magnitude, and
state the prior-spread precondition in the recommendation itself.

---

## Is the MODIFY scientifically justified?

**Yes, as a design-prioritization recommendation, with the three Claim-1 corrections.** Including a
targeted graded-weight measurement **scoped to the perturbation (silence-B) endpoint, on parallel-path
motifs where B carries a partial routing share, in a within-individual design** is justified because:
(a) the perturbation endpoint's weight-footprint exceeds the passive endpoint's by ~10³× *before
noise* and 10/27 vs 0/27 *after* calibrated noise — a real, reproduced, model-robust-in-direction
advantage the passive endpoint entirely lacks; (b) the off-path control is clean (`fD≈0`,
pathway-specific); (c) the recommendation is correctly NOT a GO, NOT a global-passive property-addition
(which B1-FEAS rightly rejected), and NOT on sole-relay motifs; (d) the missing measurement is named
precisely and the whole thing is held as simulation-only design evidence. It is **not** justified as
any statement that graded weights are *reconstructable* (the shuffle null forbids that), and its
quantitative case must be re-stated at the honest over-27 median and under a defended weight prior.

**Required corrections before promotion into the B1 proposal:**
1. **[MAJOR]** Relabel every "median SNR over the 27 PRIMARY motifs" and the "~100–300×" figure as
   medians over the **19 defined-response motifs**; report the over-27 median (~0.4) alongside; note
   7/8 undefined motifs are sole-relay. (Count 10/27 vs 0/27 is already honest — keep it as the lead.)
2. **[MAJOR]** Foreground that the signal scales ~linearly with the imposed lognormal prior; the
   verdict is at threshold at σ1.0 and needs true graded-weight uncertainty ≥ ~1.6–2.7× fold. Put the
   σ-sensitivity in the recommendation, and derive any proposed N/k from a pre-registered MDE under a
   *defended* prior, not the favorable 19-median.
3. **[MAJOR→scoping]** Tighten "`n_inter≥2`" to "parallel-path motifs where `f` is bounded away from 1
   (partial routing share)" — ~⅓ of `n_inter≥2` motifs saturate and are not identifiable.
4. **[MINOR]** Fix the delta-method factor to `(2 − 2f + f²)` (current `(2 + f²)` is conservative:
   corrects to 11/27).
5. **[MINOR]** Note the ICC term partly double-counts weight-driven between-animal variance as noise
   (conservative); the count is stable at 10–12/27 over ICC 0.066–0.30.

**Credit where due:** the script is deterministic and reproduced to the digit at LOW threads; the
SYNTHETIC / simulation-only banners are prominent and honest; the shuffle null is reported *against*
the study's own interest (sensitivity ≠ reconstruction); the off-path control is clean; the three
forward-model variants genuinely probe model-dependence; the missing biological measurement is named
precisely; the frozen receptor-sign run was not touched; CPU-only; no data committed. The core — a
within-individual silencing contrast on partial-routing-share motifs is categorically more
weight-sensitive than the global passive endpoint — **is real.**

---

## Summary (≤8 lines)

1. **Verdict: SOUND-WITH-CORRECTIONS** (no BLOCKERs). The MODIFY — include targeted graded-weight
   measurement scoped to the perturbation endpoint, parallel-path motifs, within-individual — is
   justified **as a design-prioritization conclusion**, with the corrections below.
2. **10-vs-0 / SNR advantage REPRODUCED exactly** at LOW threads across all four configs (sat σ1.0:
   1.38, 10/0; σ0.5: 0.90, 9/0; near_linear 0.66, 8/0; near_critical 0.65, 9/0); passive 0/27.
3. **Model-robust in DIRECTION** (perturbation ≫ passive in all three models; magnitude
   model-dependent) and **robust to** the corrected delta factor (→11/27) and ICC 0.066–0.30 (10–12/27).
4. **"Sensitivity ≠ reconstruction" handled HONESTLY** — shuffle null (0.178 > true 0.120) is reported
   against interest; MODIFY scoped to "constrains, not reconstructs"; simulation-only + named missing
   measurement (B1-A pilot) correct and necessary.
5. **Most important correction:** the headline "median SNR 1.38 over the 27 motifs" is a median over
   the favorable **19** (7/8 excluded motifs are sole-relay); over all 27 it is **~0.4**. Relabel it,
   keep 10/27-vs-0/27 as the lead, and foreground that the signal scales ~linearly with the imposed
   weight prior (at threshold at σ1.0). Review only — launched nothing, approached no one, drew no
   biological conclusion; frozen run untouched; CPU-only; no data committed.
</content>
</invoke>

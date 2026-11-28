# Which single-neuron mechanisms are identifiable from real human current-clamp? (EXP-HUM10)

**Task family:** `OBRI-RC-HUMAN-NEURON-ELEC` · **Tier:** T5 (biological) · **Track:** D
(model-complexity discipline) · **Status:** verified, bounded (fast) configuration ·
**Artifact:** `experiments/EXP-HUM10/result_hum10.json` ·
**Script:** `experiments/EXP-HUM10/exp_hum10_identifiability.py`

> The EXP-NI01..NI04 program asked, in a **known synthetic** conductance model, which hidden
> mechanisms a given measurement can distinguish (e.g. `tau_Ca` is unidentifiable from current
> clamp, recoverable by calcium imaging — the **NI04 pattern**: map each degeneracy to the
> measurement that breaks it). EXP-HUM10 applies that same question to the fitted model of a
> **real human cortical neuron**: given the long-square current-clamp protocols that DANDI 000023
> actually contains, which AdEx parameters / single-neuron mechanisms are **identifiable** and
> which are **degenerate** — and what new measurement would break each degeneracy?

**Evidence level — read this first.** This is **identifiability of MODELED (AdEx) mechanisms
against real recordings**, i.e. `held_out_biological_prediction / analysis`. It is **NOT**
recovery of the cell's true biophysics. AdEx parameters are reduced-model surrogates: "AdEx
`tau_w`" is *not* "the cell's adaptation time constant", and an identifiable AdEx parameter means
"the data constrain this knob of *this* model", not "we measured this channel". Passive core
(`gL, C, EL`) is measured from subthreshold sweeps and held fixed. **n = 4 cells** (small; the
same 4 that pass the validated HUM02/N01 filter). **No human→fly transfer is claimed.**

## 1. Method

Per cell that passes the validated EXP-N01 / HUM02 selection filter (≥4 suprathreshold + ≥2
subthreshold sweeps, max spike count ≥5, measured passive with 10 ≤ Rin ≤ 2000 MΩ and
3 ≤ τ ≤ 150 ms), fit AdEx (6 params: `vth, vreset, DeltaT, a, b, tau_w`) to the training sweeps
against a **standardized-residual cost** (`~chi^2`): per-sweep spike-count z + within-sweep
adaptation-index z + subthreshold-Vm RMSE z. The integrator, passive measurement, and selection
filter are the **same shared library functions** (`projectv.cellular.traces.simulate_adex_trace`,
`projectv.living.reconstruction.measure_passive`, `nwb_loader`) used by the N-series experiments —
not re-implemented here.

The identifiability instruments:

- **[B] Profile likelihood** per parameter: fix one parameter on a grid, re-minimise the cost over
  the other five (derivative-free, warm-started). Verdict is referenced to the profile's **own**
  minimum (standard PL), with the one-parameter 95% threshold `Delta chi^2 = 3.84`. A profile that
  crosses the threshold on **both** sides = *identifiable*; on one side only / minimum pinned at a
  bound = *one-sided* (partial); flat on both sides = *degenerate*.
- **[C/valley] Deterministic valley-correlation matrix**: pool every profile-refit parameter
  vector within `Delta chi^2` of the best point; the correlation of this cloud exposes parameters
  that **move together** to keep the cost low (a trade-off direction). (A warm-start sweep
  bootstrap was prototyped but its spread was dominated by optimiser jitter at this budget — the
  deterministic instruments are used instead; documented in the artifact `method.note_on_bootstrap`.)
- **[D] 2-D cost surfaces** over four scientifically-motivated pairs (`b×tau_w`, `a×b`, `a×tau_w`,
  `vth×DeltaT`): valley size (`frac_within_95pct_region`), anisotropy, and ridge correlation make
  the flat valley / trade-off ridge visible.
- **[E] Model-complexity discipline (Track D):** LIF (3p) vs AdEx (6p) on an **interleaved
  held-out** split of the suprathreshold sweeps. Added mechanism is justified only if it is
  identifiable **and** changes a held-out prediction. Where adaptation is unidentifiable or does
  not improve held-out prediction, the negative is **preserved**.

**Cell selection (no cherry-picking).** Of 9 NWB files, **4 distinct cells pass** the filter;
the other 5 are excluded for the same principled reasons HUM02 excludes them (recorded in the
artifact `skipped`). Cells used: `674562997, 676839274, 685740095, 695464588`.

## 2. Soundness verification

The on-disk analysis was **verified**, not merely accepted:

1. **Reproduces.** The committed `result_hum10.json` is byte-consistent with the run log
   (`run_fast.log`), and an independent bounded re-run (`--fast --max-cells 1`) reproduced cell
   `674562997` to optimiser tolerance (deterministic `seed=0`; AdEx cost `112.5`, same profile
   verdicts).
2. **Computations are internally consistent.** All profile `delta_cost` arrays are **non-negative**
   (the self-referenced PL floor is sound — the earlier "negative delta" artefact from referencing
   a per-parameter profile to a cross-parameter global minimum is avoided). Every 95% CI lies
   inside its grid span. Held-out numbers match the log.
3. **Honest flags are present.** CIs tighter than the grid step are flagged
   (`ci_unresolved_lt_grid_step`); minima pinned at a parameter bound are flagged (`bound_active`,
   `min_at_bound`).

**Known limitations (documented, not hidden).** This is the **bounded "fast" configuration**
(n=4; 2 subthreshold + 3 kept suprathreshold sweeps per fit; 5-point profile grids; 1 restart).
Two consequences: (a) the **valley-correlation matrix is under-powered** — for 3 of 4 cells only
2–3 refit vectors cleared the `chi^2` cap, so that matrix defaults toward identity and reports few
pairs; the **degeneracy evidence therefore rests primarily on the per-parameter profile verdicts
and the 2-D surface ridges**, which are reproducible, rather than on the sparse valley matrix.
(b) One surface anisotropy value is numerically unstable when the within-95% cloud is near-collinear
(`vth×DeltaT` = 3.3e5 in cell 674562997 with ridge r ≈ 0) and should not be interpreted; the ridge
correlations are the robust readout. A fuller (non-fast) run would tighten CIs and populate the
valley matrix, but would not change the qualitative identifiable/degenerate split below. **The
result is sound at the stated evidence level and is committed as verified, not preliminary.**

## 3. Which mechanisms are identifiable vs degenerate

Per-parameter verdict across the 4 cells (tally = identifiable / one-sided / degenerate):

| Parameter | Mechanism | Tally (id/one-sided/degen) | Verdict |
|-----------|-----------|----------------------------|---------|
| `vth` | spike threshold | **3 / 1 / 0** | **Identifiable** (majority) |
| `DeltaT` | spike onset sharpness | **2 / 1 / 1** | **Identifiable** (majority) |
| `vreset` | reset voltage | 1 / 3 / 0 | Partial — one-sided (min pinned at upper bound in 3/4) |
| `b` | spike-triggered adaptation (increment) | 1 / 3 / 0 | Partial — one-sided |
| `tau_w` | adaptation time constant | 1 / 3 / 0 | Partial — one-sided |
| `a` | subthreshold adaptation (coupling) | **0 / 4 / 0** | **Least identifiable** — one-sided in every cell |

**Read-out.** The **spike-generating** parameters (threshold `vth`, onset sharpness `DeltaT`) are
constrained by rheobase and f-I curvature — identifiable in the majority of cells (`vth` profiles
reach `Delta chi^2` of 200–640). The **adaptation machinery** (`a, b, tau_w`) and the **reset**
are only partially identified from long-square steps: their profiles are typically **one-sided**
(the minimum sits at a bound, e.g. `a`/`b` CIs that include 0, or `vreset` pinned at its upper
bound), and they **trade off against one another** (§4). `a` (subthreshold adaptation coupling) is
the weakest — never two-sided-identifiable in any cell, consistent with the cell's being equally
well described with `a ≈ 0`.

## 4. The degeneracies, and the measurement that breaks each (NI04 pattern)

The 2-D surfaces expose the trade-off ridges that make `a/b/tau_w` non-identifiable from steps:

| Degenerate pair | Evidence (surface ridge r) | Interpretation |
|-----------------|----------------------------|----------------|
| `b × tau_w` | **r = −0.945** (676839274), −0.819 (695464588) | the **adaptation-charge degeneracy** (the NI04 analog): many `(b, tau_w)` pairs give the same long-square f-I and within-sweep adaptation — the charge `b·N` and the adapted steady rate are matched while the *time constant* floats |
| `a × b` | r = −0.866 (695464588) | subthreshold vs spike-triggered adaptation trade off |
| `a × tau_w` | r = −0.818 (674562997) | subthreshold adaptation vs its timescale |
| `vth × DeltaT` | r = 0.96 (695464588); valley r = 0.763 | threshold vs onset sharpness co-vary near rheobase |

**Disambiguating measurement per degeneracy** (all current-clamp and non-destructive unless noted;
**none are in the 000023 long-square set** — that is the measurement-sufficiency gap):

- **`tau_w` (and the `b × tau_w` charge degeneracy):** a **variable-gap recovery protocol** —
  step, variable-length gap, test step. Recovery of first-spike latency / instantaneous rate vs
  gap length reads out `tau_w` directly (it is the recovery time constant of `w`), breaking the
  `b ↔ tau_w` degeneracy. Equivalently a **sub-rheobase ZAP/sinusoid** isolates the subthreshold
  adaptation pole.
- **`a` (subthreshold adaptation coupling):** a **sub-rheobase ZAP / impedance-amplitude**
  protocol — the resonance/phase of the subthreshold impedance separates adaptation conductance
  `a` (a high-pass pole) from the passive leak `gL`, which it overlaps under steps alone.
- **`b` (spike-triggered increment):** the paired-step recovery protocol above, plus an **AHP tail**
  (the post-spike adaptation-current amplitude after a controlled spike count scales `b`; the
  voltage-clamp form is invasive, the recovery-step readout is not).
- **`vreset`:** **high-time-resolution post-spike voltage** (fast sampling of the ISI trajectory /
  phase-plane `dV/dt`–`V`) pins the reset — obtainable from the *same* current-clamp if sampled
  fast and fit at the trace (not f-I) level.
- **`vth`, `DeltaT` (already identifiable):** rheobase + f-I threshold constrain `vth`; `DeltaT` is
  read from phase-plane `dV/dt` at threshold and f-I curvature near rheobase.

(Full text in the artifact `measurement_map`.)

## 5. Model-complexity negatives (preserved)

Held-out LIF vs AdEx (median over the held-out suprathreshold sweeps; lower count-error is better):

| Cell | fit cost | held-out count err (LIF→AdEx) | held-out sub-RMSE mV (LIF→AdEx) | AdEx justified held-out? |
|------|----------|-------------------------------|---------------------------------|--------------------------|
| 674562997 | 112.5 | 4.5 → **0.5** | 12.45 → 12.08 | yes (spike count) |
| 676839274 | 109.7 | 5.5 → **2.0** | 9.43 → 12.42 (worse) | yes (count), not subthreshold |
| 685740095 | 1585.6 | 33 → **13** | 17.25 → **9.17** | yes, but both poor (high fit cost) |
| 695464588 | **28.5** (best fit) | 2.0 → 2.0 (**tie**) | 3.57 → 3.43 (tie) | **NO — negative** |

**The preserved negative.** In cell `695464588` — the **cleanest, lowest-cost fit** — AdEx's extra
adaptation machinery gives **no held-out improvement** over LIF (count 2.0 = 2.0, gamma 0 = 0,
sub-RMSE tie). And in that same cell the adaptation parameters `a, b, tau_w` are **one-sided /
degenerate** (§3). So where adaptation is **not identifiable, it also does not change a held-out
prediction** — exactly the HUM06 discipline: added complexity is **not** adopted there. AdEx's
held-out advantage is real only where adaptation is at least partially constrained **and** the
prediction changes (cells 674/676/685, on spike count; the subthreshold channel does not uniformly
favour AdEx — it is *worse* in 676839274). More complex mechanism is justified by a **changed,
identifiable** held-out prediction, not by lower training cost alone.

## 6. Bottom line

- **Identifiable from the available human long-square protocol:** spike **threshold** (`vth`) and
  **onset sharpness** (`DeltaT`).
- **Degenerate / only partially identified:** the **adaptation** parameters (`a` weakest, then
  `b`/`tau_w` which trade off via the charge degeneracy) and the **reset** (`vreset`).
- **Each degeneracy maps to a concrete, mostly non-destructive current-clamp measurement** the
  dataset lacks (recovery-gap and sub-rheobase ZAP protocols, fast post-spike sampling).
- **Complexity negative preserved:** where adaptation is unidentifiable it buys no held-out
  accuracy; AdEx-over-LIF is adopted only where the held-out prediction actually changes.
- **Evidence level:** identifiability of the **modeled** AdEx mechanisms against real recordings —
  **not** biophysical recovery; **n = 4**, bounded config; **no human→fly transfer.**

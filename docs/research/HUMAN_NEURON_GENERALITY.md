# Does the AdEx-over-LIF advantage generalise? (EXP-HUM02b)

**Task family:** `OBRI-RC-HUMAN-NEURON-ELEC` · **Tier:** T5 (biological) · **Status:** validated,
local evaluator · **Artifact:** `experiments/EXP-HUM02b/result_multicell.json`

> EXP-HUM02 showed, on **one** human cortical neuron (DANDI 000023, cell 676839274), that AdEx
> beats LIF on a genuinely novel high-drive **extrapolation** condition while the two are
> indistinguishable on in-range **interpolation**. The project lead's caution was explicit: *a
> single high-drive protocol on a single cell does not establish that AdEx is generally more
> faithful than LIF.* EXP-HUM02b tests whether that held-out advantage **generalises across
> multiple, independently-recorded human neurons and their distinct long-square protocols.**

This is **held-out biological prediction**, not mechanistic reconstruction. **E3 is
`not_evaluable` for every cell and every candidate** — these are real neurons whose true
biophysics (channels, morphology, kinetics) is unknown.

## 1. Method (reuses the validated EXP-HUM02 machinery, unmodified)

The scored task, the amplitude-disjoint train / E1-interpolation / E2-extrapolation split, the
candidates (LIF, AdEx, resting-null), the measured passive core, the trace simulators, and the
held-out leakage check are all imported from `obri_rc.tasks_human` / `projectv.*` — **not
re-implemented**. The multi-cell runner (`experiments/EXP-HUM02b/run_multicell.py`) points
`tasks_human.pick_cell` at a one-file directory per cell, so each cell is scored by the *same*
task used in EXP-HUM02.

- **Conditions (as in HUM02):** **E1 = interpolation** (held-out sweeps whose amplitudes lie
  strictly *inside* the trained range); **E2 = extrapolation** (the highest-amplitude sweep,
  strictly *above* every training amplitude — a genuinely novel drive).
- **Fit objective:** passive core measured from subthreshold sweeps; spiking params fit to the
  **spike counts** of suprathreshold *training* sweeps. Candidates never see held-out voltage.
- **Added N2 candidate — HH:** a conductance-based Hodgkin-Huxley rung (`projectv.cellular.
  hh_neuron`, NEURON backend), same spike-count objective. See §4 — it is **documented-unstable**
  on these high-Rin human cells and does **not** provide a competitive comparison.

**Cell selection (no cherry-picking).** We use the *exact* validated EXP-HUM02 `pick_cell`
filter: ≥4 suprathreshold + ≥2 subthreshold sweeps, max spike count ≥5, and a sane **measured**
passive (10 ≤ Rin ≤ 2000 MΩ, 3 ≤ τ ≤ 150 ms). Of 9 NWB files, **4 distinct cells pass**; the
other 5 are excluded for the *same* principled reasons HUM02 excludes them (degenerate passive
Rin≈0, no subthreshold sweeps so passive is an un-measured fallback, or too little firing). The
excluded set is recorded in the artifact (`skipped`).

## 2. Per-cell held-out results (LIF vs AdEx)

Each cell has its own protocol (amplitude range, step duration, Rin). "spkMAE" = held-out
spike-count mean-absolute-error; nRMSE = voltage normalised RMSE (both **lower is better**).

| Cell | train → E1 / E2 (pA) | E1 nRMSE (LIF→AdEx) | E1 spkMAE (LIF→AdEx) | E2 nRMSE (LIF→AdEx) | E2 spkMAE (LIF→AdEx) |
|------|----------------------|--------------------|---------------------|--------------------|---------------------|
| 674562997 | {80,160} → 120 / 240 | 0.510 → 0.549 | 10.0 → 10.0 | 0.748 → **0.664** | 12.0 → 17.0 (**LIF**) |
| 676839274 *(HUM02 cell)* | {130,210} → 140,170 / 290 | 0.530 → 0.568 | 7.67 → 7.67 | 0.855 → **0.719** | 26.5 → **3.5** |
| 685740095 | {390,480} → 400,440 / 560 | 0.906 → **0.702** | 100 → **45.3** | 0.954 → **0.783** | 117 → **58** |
| 695464588 † | {260,350} → 270,310,330 / 430 | 0.327 → 0.341 | 1.67 → 1.67 | 0.747 → **0.620** | 21.0 → **5.0** |

Bold = the better model on that metric. † **leakage flag:** cell 695464588 has a
**stimulus-current-only** overlap — the 270 pA amplitude was recorded twice (once firing →
held-out, once not → training), so the *input current* of one held-out sweep also appears in
training. The held-out **voltage never leaks**, and an input-only overlap is **identical for LIF
and AdEx**, so the AdEx-vs-LIF *contrast* is unaffected. We still report a leak-clean sensitivity
aggregate (§3) so no conclusion depends on this cell.

## 3. Across-cell aggregate (does it generalise?)

AdEx "advantage" = improvement over LIF (positive ⇒ AdEx better); CI95 is a 5000-sample
bootstrap over the per-cell advantages. Tally counts cells where AdEx wins / ties / loses (tie
tolerance: nRMSE 0.02, spkMAE 0.5).

| Condition · metric | Verdict | Tally (AdEx/tie/LIF) | Mean advantage | CI95 | CI excl. 0 |
|--------------------|---------|----------------------|----------------|------|-----------|
| **E1 · nRMSE** | LIF wins on most cells | 1 / 1 / 2 | +0.028 | [−0.038, +0.144] | no |
| **E1 · spkMAE** | AdEx wins or ties (never loses) | 1 / 3 / 0 | +13.7 | [0.0, +41.0] | no |
| **E2 · nRMSE** | **AdEx wins on ALL cells** | **4 / 0 / 0** | **+0.130** | **[+0.098, +0.160]** | **yes** |
| **E2 · spkMAE** | AdEx wins on most cells (mixed) | 3 / 0 / 1 | +23.3 | [+2.0, +48.3] | yes |

**Leak-clean sensitivity** (3 cells, dropping 695464588): the picture is unchanged — **E2
nRMSE: AdEx 3/0/0, CI95 [+0.085, +0.171] (excludes 0)**; E2 spkMAE AdEx 2/0/1, CI95 [−5.0,
+59.0] (now includes 0 with only 3 cells); E1 nRMSE still LIF-leaning (1/0/2); E1 spkMAE AdEx
1/2/0.

### What generalises, and what does not

- **The headline generalises.** The adaptation advantage on the **voltage waveform at novel
  high drive (E2 nRMSE)** holds on **every** cell tested (4/4; 3/3 leak-clean), with a bootstrap
  CI that **excludes zero** in both aggregates. This is the signal the benchmark is designed to
  expose — two model families that look equal in-range are told apart by a genuinely novel
  condition — and it is **not** an artifact of the single HUM02 cell.
- **Spike-count control at high drive mostly generalises, but is cell-dependent.** AdEx's
  adaptation holds firing in check on 3/4 cells (dramatically on 676839274: spkMAE 26.5→3.5),
  but on cell **674562997 LIF is actually better** on E2 spike count (12 vs 17) — AdEx's fitted
  adaptation *over*-suppressed firing there. Honest mixed result: the *direction* is consistent
  but the magnitude and even the sign of the spike-count benefit vary by cell.
- **Interpolation (E1) buys nothing from adaptation** — consistent with HUM02. On in-range
  voltage, LIF is as good or marginally better (E1 nRMSE LIF-leaning, 2/4 cells); E1 spike counts
  are mostly ties. Added mechanism earns its keep only out-of-distribution.

## 4. The HH (N2) rung — documented-unstable, not competitive

HH was added as requested, with the same spike-count objective, but on these high-input-
resistance human cells with **squid (classic HH) kinetics** it does not give a usable
conductance comparison (a known limitation already flagged in `hh_neuron.py` / EXP-N01/N02):

- On cell 674562997 the fit **never engages firing** (0 model spikes vs 20 bio on training) — a
  flat-gradient failure of the spike-count objective.
- On the other 3 cells HH fits but **massively over-fires** (train model spikes 74 vs 33, 98 vs
  8, 70 vs 6), and its held-out voltage nRMSE is **≥ ~0.95 and often > 1.0** (worse than the
  signal's own std) on all four cells — uniformly worse than both LIF and AdEx.

**Conclusion for N2:** HH with non-human kinetics is not a faithful rung here; we **keep LIF vs
AdEx as the comparison of record** and report HH as an honest negative. (Per-cell HH numbers are
in the artifact.)

## 5. Verdict

**The AdEx-over-LIF held-out advantage GENERALISES across human neurons for the condition it was
designed to test — functional generalisation to novel high drive — on the voltage waveform
(E2 nRMSE: 4/4 cells, bootstrap CI excludes zero; robust to dropping the leak-flagged cell).**
The spike-count benefit at high drive generalises in direction on most cells but is
cell-dependent (one cell favours LIF). Within the trained amplitude range (E1), adaptation
confers no advantage — LIF is equal or marginally better. The claim "adaptation improves
fidelity" survives multiple independent cells **specifically as an extrapolation / out-of-
distribution statement**, not as a blanket claim.

## 6. Caveats

- **N = 4 cells** (3 leak-clean) — the most that pass the validated quality filter in this local
  DANDI 000023 subset. Bootstrap CIs on 4 values are wide; treat the spike-count aggregates as
  indicative, not definitive.
- **Protocol is narrow:** all cells use long-square current steps; "multiple protocols" here
  means different *amplitude ranges / step durations / Rin per cell*, not different stimulus
  *families* (no ramps/noise). Generalisation to other stimulus families is untested.
- **E3 remains `not_evaluable`** — no mechanistic credit for any model on any cell. Predicting a
  held-out trace is electrical predictive fidelity, not recovery of the cell's biophysics.
- **One cell (695464588) carries a stimulus-current-only leakage flag;** the conclusion is shown
  robust with it dropped.
- **HH** uses non-human kinetics and is reported as unstable/non-competitive, not as a tuned
  conductance baseline.

## 7. Reproduce

```
.venv/bin/python experiments/EXP-HUM02b/run_multicell.py            # -> result_multicell.json
.venv/bin/python experiments/EXP-HUM02b/run_multicell.py --no-hh    # LIF/AdEx only (fast)
.venv/bin/python -m pytest tests/test_hum02b.py -q
```

Files: `experiments/EXP-HUM02b/run_multicell.py` (multi-cell runner + HH candidate + aggregate),
`experiments/EXP-HUM02b/result_multicell.json` (artifact), `tests/test_hum02b.py`. Task
machinery reused from `obri_rc/tasks_human.py` (EXP-HUM02).

# EXP-NEURON-RECON — ALL-ACTIVE INDIVIDUAL-SPECIFICITY (PRE-REGISTRATION)

**Frozen BEFORE any operating-point-matched donor score is read.** Decision rule,
cells, donor structure, matching rule and verdict mapping are fixed here; the
matched-control scoring (`indiv_donor_run.py` + `indiv_score.py`) runs only after
this file and `indiv_manifest.json` are committed.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

---

## QUESTION (the sharpest open question after B1 / B1b)

B1 (reduced single-compartment AdEx): individual single-neuron timing is
**excitability / operating-point**, NOT reconstructable fine timing beyond cell
type — a within-type donor placed at the recipient's operating point predicts
held-out frozen-noise as well as the cell's own model
(`CLM-NEURON-RECON-INDIV-NEGATIVE`). B1b/CONFIRM: the richer **all-active model
CLASS** out-reconstructs the reduced AdEx (`CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`)
— but that is **model-class / morphology fidelity**, explicitly **not**
individual specificity (all-active is Allen's shipped per-cell-TYPE feature fit).

**OPEN:** Does the all-active model carry **INDIVIDUAL** spike-timing information
that the reduced model could not — i.e., once the known excitability confound is
removed, does the recipient's **own** all-active model beat a **within-type
donor** all-active model at predicting the recipient's held-out frozen-noise
timing? This replicates the B1 operating-point-matched control (`CONTROL_RESULT.md`)
at the all-active level.

## CELLS & DONOR STRUCTURE (frozen — `indiv_manifest.json`)

The 28-cell all-active corpus (9 B1 discovery + 19 CONFIRM), each with (a) a
shipped Allen all-active fit, (b) a reliability-valid held-out Noise-2
(bootstrap ceiling CI lower bound > 0, as used by B1/CONFIRM), (c) grouped by
coarse cre line. A recipient is **eligible** iff its cre group has >= 1 other
all-active cell (a within-type all-active donor). Donors are restricted to the
all-active corpus (we must simulate the donor's all-active model).

| cre | eligible recipients (n) |
|---|---|
| Htr3a | 10 |
| Nr5a1 | 8 |
| Pvalb | 4 |
| Rorb | 3 |
| Scnn1a | 2 (Tg3 + Tg2, grouped as "Scnn1a") |
| **total** | **27** |

Excluded: **313862167** (Sst) — the only Sst all-active cell, no within-type
donor. (Counted, not dropped for outcome.) Rorb pools Rorb-IRES2-Cre /
Rorb-IRES2-Cre-D; Scnn1a pools Tg3/Tg2 — subtype heterogeneity noted as a caveat.

Within a group, every ordered (recipient, donor) pair with donor != recipient is
scored; the recipient's template = mean over all its within-type all-active donors.

## SHARED-WAVEFORM FACT (verified before freeze)

Every cell's Noise-2 stimulus is the **same** pink-noise waveform scaled only by
a cell-specific (rheobase) amplitude: epoch+preroll Pearson correlation to a
reference = **1.00000 for all 28 cells** (`_indiv_prep.json`; amplitudes span
~10x, epoch-std s_R in [0.020, 0.203] nA). This is exactly the rheobase-scaling
the B1 control identified as the confound source, and it makes the matched
control tractable: driving a donor's all-active model with recipient R's stimulus
at gain g is **identical** to driving the donor with the common waveform at
epoch-amplitude `A_eff = s_R * g`. We carry the common shape with the donor's own
clip (identical shape) rescaled to A_eff, so ONE amplitude-response map per donor
serves every recipient it is a within-type donor for (sims cached across
recipients). This is an exact numerical equivalence, not an approximation.

## METRIC & LEAKAGE (identical to the own-model all-active ckpts)

- Primary metric: gamma coincidence factor Γ (Jolivet–Kistler, **Δ = 3.0 ms**),
  `adex.gamma_factor`, epoch **[10, 21] s**, full-rate data spikes
  (`run_allactive.data_spikes_epoch`), spike threshold −20 mV / refractory 2 ms,
  NEURON dt 0.025 ms, 1 s zero-current pre-roll. Donor Γ uses the **same** R data
  spikes and the **same** metric as R's own-model all-active ckpt — full parity.
- All-active is Allen's **shipped** fit (NOT refit to noise); held-out Noise-2 is
  seed-disjoint from any fit data. Suprathreshold Vm is **not** a pass channel.
- Γ_own(R) is read verbatim from the committed `allactive/ckpt/{R}.json`
  (mean gamma_allactive over R's predict Noise-2 sweeps) — already computed in
  B1b/CONFIRM; this experiment adds only the donor (raw + matched) scores.

## AMENDMENT (pre-score, before any Δ_matched was read): rising-limb count match

During the matched-control run, the first scored donor–recipient pair revealed
that the all-active spike **count is NON-MONOTONE in input gain**: at high drive
the biophysical model enters **depolarization block** and fires FEWER spikes
(e.g. donor 474267418 on recipient 464188580: ~245 spikes at gain 1, falling to
~38 at gain 8). The B1 control's monotone bisection (valid for AdEx) is therefore
invalid here — it would grab the depol-blocked descending-limb gain. **Before any
Δ_matched value was scored or read** (no donor checkpoint had been written; the
run was stopped at the first progress line), the matching algorithm was corrected
to match Nd on the **RISING (non-depol-blocked) limb** of the donor's count-vs-gain
curve — the physiological operating point the recipient's own model also occupies.
Implementation: build one donor-global count-vs-A_eff curve (geometric grid,
cached and shared across the donor's recipients), take the curve peak (rising limb
= below peak), and for each recipient find/refine the rising-limb crossing of Nd by
bisection within [0.2·s_R, 8·s_R] to tolerance. The **intent and decision rule are
unchanged** (match donor to recipient's spike COUNT; primary = Δ_matched CI
separation); only the gain-search is corrected to actually achieve a physiological
count match. Flags: matched / undershoot_at_peak (donor cannot reach Nd before
block) / overshoot_at_min / residual_mismatch. The depol-block curve + peak count
are recorded per donor for transparency.

## THE MANDATORY OPERATING-POINT (EXCITABILITY) CONTROL

For each recipient R and each within-type donor D, rescale the donor's input
gain g (multiplicative scalar on R's stimulus; A_eff = s_R·g) so the donor's
all-active model fires R's **DATA spike COUNT** Nd (mean over R's Noise-2 sweeps),
by bisection on g ∈ **[0.2, 8.0]** (count monotone non-decreasing in g), ≤ 16 new
integrations per recipient (cached across recipients), stop at exact count or
A_eff-bracket width < 1e-4. "matched" iff **|Nm − Nd| ≤ max(2, 0.10·Nd)**. Then
re-score Γ. Γ_own scoring is unchanged (own all-active model, R's literal stim).
This hands each donor a free per-recipient gain DOF fit to R's exact count — a
**generous / conservative** correction that can only HELP the donor template;
a surviving own-advantage is therefore meaningful, its disappearance is strong.
(Exactly the B1 `CONTROL_RESULT.md` method, lifted to the all-active model class.)

## ENDPOINTS

- **Γ_own(R)** — R's own all-active model on R's held-out Noise-2 (from ckpt).
- **Γ_donor_raw(R)** — mean over donors of D's all-active Γ at g=1 (R's literal
  stimulus). Context only (carries the excitability confound).
- **Γ_donor_matched(R)** — mean over donors of D's all-active Γ after the spike-
  count match to R. **DECISIVE.**
- **Δ_raw = Γ_own − Γ_donor_raw** (secondary), **Δ_matched = Γ_own − Γ_donor_matched** (PRIMARY).

## DECISION RULE (FROZEN)

Primary = Δ_matched, pooled over the 27 eligible recipients, cell-grouped
bootstrap 95% CI (10k, seed 20261127).

- **POSITIVE** (first individual-specificity signal in the program) iff
  `mean(Δ_matched) > 0` AND bootstrap 95% CI **lower bound > 0** (CI-separated
  from 0). → the all-active model carries genuine individual timing the reduced
  AdEx could not.
- **NEGATIVE** (confirms TYPE-only at the all-active level, like B1) iff the CI
  **includes 0** (advantage collapses under the match). → all-active
  individual-specificity is still excitability / type.
- Per-type n reported for **UNDERPOWERED** context; robustness = drop the single
  most dominant recipient (|Δ_matched| largest); report Δ_raw for contrast and
  match quality (flags, gain distribution). No endpoint switching, no
  metric-shopping; a negative is preserved exactly as the result.

Outputs: `allactive/indiv/{donor}.json` (per-donor raw+matched trains/Γ, raw
gitignored under `allactive/indiv/` is **committed as scored JSON**, no raw ephys),
`allactive/results_indiv.json`, `allactive/INDIV_RESULT.md`. Code + md + manifest
+ scored json committed; raw ephys never committed. CPU/NEURON, ≤ 4-way.

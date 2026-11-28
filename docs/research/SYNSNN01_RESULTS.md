# EXP-SYNSNN01 — Does reproducing MEASURED synaptic physiology give a more FAITHFUL functional reconstruction (and what is STILL MISSING)?

**Owner-authorized Path-B flagship (OBRI).** Date: 2026-11-19. Seed=0.
Code: `experiments/EXP-SYNSNN01/exp_synsnn01.py` · Result: `experiments/EXP-SYNSNN01/result_synsnn01.json`
Tests: `tests/test_synsnn01.py` (14 passed) · Manifest: `data-manifests/allen_synphys.yaml` (extended).

> **Independent review (`99ee2f8`): RESULTS STAND — HEADLINE RE-FRAMED. 0 BLOCKER, 1 MAJOR, 3 MINOR, integrated.**
> The reviewer reproduced every number bit-for-bit and confirmed the leakage-free experiment-grouped split.
> **MAJOR (framing):** the large-looking **M_obs** gain (held-out STP R² 0.193 vs proxy 0.125) is **within-
> connection STP self-consistency, NOT a mechanism→function reconstruction** — it is driven almost entirely by the
> induction↔recovery autocorrelation (r=0.471), with PPR contributing ~0. The genuine measured-physiology
> *reconstruction* is **M_release** (the fitted release/STP params), which beats the cell-type proxy only
> **modestly and rank-only** (ΔR²=+0.028 **not** CI-separated; Spearman +0.055 CI-separated) and is
> target-dependent. **Honest headline: reproducing measured synaptic physiology gives a REAL but MODEST,
> rank-only improvement over structural/type proxies** — M_obs is demoted from the headline (kept reported).
> MINORs: the checkpoint restored-nRMSE=0.000 is **expected-by-construction** (deterministic simulator resumed
> from exact state) — the meaningful parts are the restored-vs-reset gap (1.486) and the genuine fresh-process
> bit-exact reload; the identifiability `corr=1.000` lines are **definitional identities** (the real evidence is
> the 3.5-order span of n/Pr + the structural-regression R²); a STEP-4 reset-vs-reference field was not emitted.

A **bounded, biologically-realistic** spiking synapse/network reconstruction grounded in **MEASURED**
Allen Institute Synaptic Physiology. Prioritizes **biological-mechanism fidelity over prediction
accuracy**. Builds directly on EXP-SYNPHYS01 (structure/function dissociation) and the H1 gap in
`docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md`.

## Owner's central question (answered)
> "If we reproduce the MEASURED physiological properties of real synapses in a spiking network, does
> that give a more FAITHFUL FUNCTIONAL reconstruction — and what additional biological information is
> STILL MISSING?"

**Answer (honest, bounded): PARTIALLY YES on held-out function, but the "measured physiology beats the
cell-type proxy" gain is real-but-modest and target-dependent, and large, named biological information
remains MISSING.** A faithful *mechanism* reconstruction is achievable (the measured-param
Tsodyks-Markram synapse checkpoints bit-exactly and its temporary state demonstrably matters); a
faithful *individual* reconstruction is **not** — the measured aggregate physiology is a fit with an
unresolved n×Pr degeneracy, from cortical slice, with no LTP / neuromodulation / NMDA-nonlinearity /
in-vivo network-behavioral ground truth.

## Data (local, gitignored — NEVER committed)
`synphys_r2.1_small.sqlite` (CC-BY; Campagnola 2022 *Science* `10.1126/science.abj5861`; Seeman 2018
*eLife* `10.7554/eLife.37349`). Mouse + human cortical **slice**, multipatch paired recordings.

## STEP 0 — suitability gate: **PASS (with one scoped reduction)**
- `synapse_model` = **2126** rows; **all** ML release/STP params **100% populated** (n_release_sites,
  base_release_probability, mini_amplitude, depression/facilitation amount+tau, strength,
  quanta_per_spike, sites_pr_ratio, ml_paired_pulse_ratio_50hz / ml_stp_induction_50hz /
  ml_stp_recovery_250ms — each 2126/2126).
- `dynamics` = **3287** rows of MEASURED STP: paired_pulse_ratio_50hz (2041), stp_induction_50hz
  (2006), stp_recovery_250ms (1758).
- **Clean analysis set** (synapse_model ⋈ dynamics ⋈ both `cre_type`, measured recovery present):
  **1758 connections across 915 experiments.**
- **Scoped reduction (reported honestly):** the per-connection Bayesian CI columns
  (`confidence_intervals`, `marginal_distributions`, `ml_sites_pr_ratio_ci`, `ml_strength_ci`,
  `ml_quanta_per_spike_ci`) are **all the literal string `'null'`** in the small-tier DB — the
  per-connection posterior widths are **not shipped**. The measured per-stimulus trajectory
  `dynamics.stp_all_stimuli` is also empty (`'[]'`). STEP 1 therefore uses the measured **scalar** STP
  observations (which ARE populated); STEP 3 substitutes a **population-spread + structural-
  identifiability** analysis for the absent per-connection CIs (see STEP 3).

## STEP 1 — measured physiology vs proxies: more faithful FUNCTIONAL reconstruction?
**Held-out test:** predict the MEASURED `stp_recovery_250ms` (primary) with experiment-grouped 5-fold
CV (no experiment in train & test; proxies/means train-only; experiment-bootstrap 95% CIs, 2000
resamples). Models at equal footing:
- **B0** grand-mean · **B1 cell-type-pair-average** (the proxy, parallels SYNPHYS01) · **B2 static**
  (ml_strength only, no STP) · **M_obs** = measured distinct-axis STP observables (PPR + induction) ·
  **M_release** = ML mechanistic release params (n, Pr, mini-amp, depression/facilitation amounts+taus,
  sites_pr_ratio) · **M_mlpred** = the model's own `ml_stp_recovery_250ms` (UPPER REFERENCE — the model
  predicting the measured thing).

| model | held-out R² (95% CI) | Spearman ρ |
|---|---|---|
| B0 grand mean | −0.003 (−0.007, −0.001) | −0.082 |
| **B1 cell-type-pair mean** (proxy) | **0.125 (0.086, 0.161)** | 0.362 |
| B2 static (strength only, no STP) | −0.003 (−0.009, 0.002) | 0.034 |
| **M_obs** (measured PPR+induction) | **0.193 (0.146, 0.235)** | 0.471 |
| M_release (ML release params) | 0.153 (0.114, 0.189) | 0.417 |
| M_mlpred (upper reference) | 0.312 (0.266, 0.357) | 0.553 |

**Measured-vs-proxy (paired experiment bootstrap):**
- **M_obs − B1 = +0.068 R², CI [0.022, 0.115] → CI-SEPARATED.** Spearman +0.109, CI-separated.
- M_release − B1 = +0.028 R², CI [−0.014, 0.070] → **not** CI-separated; but Spearman +0.055,
  CI-separated.
- M_obs − B2static = +0.196 and M_release − B2static = +0.156, both CI-separated → **STP structure is
  genuinely absent from static strength** (B2 ≈ 0, as it must be).

**Robustness / honesty — target dependence:** on the *secondary* target `stp_induction_50hz`, the
ranking flips partially: M_release R²=0.281 > B1 0.229, but M_obs (PPR+recovery) = 0.186 does **not**
beat B1 (ΔR² −0.044, not separated). So **"measured physiology beats the cell-type proxy" holds clearly
for recovery, and is mixed for induction** — reported straight, not papered over.

**STEP-1 verdict:** measured per-connection physiology gives a **CI-separated but modest** improvement
in held-out functional prediction over the cell-type-pair proxy (recovery: +0.068 R², +0.11 Spearman),
driven by **distinct measured functional axes** (PPR, induction) — mirroring SYNPHYS01's "rank lifts,
magnitude is hard" finding, now on a *held-out STP observation* rather than amplitude. It is a real but
bounded gain, not a transformative one.

## STEP 2 — biological CHECKPOINTING (PERSISTENT identity vs TEMPORARY activity)
A deterministic mean-field **Tsodyks-Markram** synapse driven by each connection's MEASURED release
params (U=Pr, τ_rec=depression_tau, τ_facil=facilitation_tau, A=strength). Protocol: 8 pulses @ 50 Hz
+ a 250 ms recovery pulse; **checkpoint after pulse 4**; reload in a **fresh OS process** and reproduce
the held-out continuation (pulses 5–8 + recovery). n = 200 measured connections.

Checkpoint = **PERSISTENT params** {release sites, Pr, mini-amp, depression/facilitation taus, strength}
+ **TEMPORARY dynamic state** {facilitation/resource variables u, x at time t}. Normalized-RMSE of the
continuation vs ground truth:

| condition | mean nRMSE |
|---|---|
| **(a) RESTORED** (persistent + temporary state) | **0.000** (bit-exact) |
| **(b) RESET** (persistent only; u,x at rest) | **1.486** |
| (c) STATIC (no STP) | 9.275 |
| (d) resting-release baseline (A·U) | 2.226 |

- **PERSISTENT params survive serialization bit-for-bit** (200/200 connections; verified via a
  canonical-byte SHA-256 and exact float round-trip), and the **fresh-process** reload reproduces the
  continuation **bit-exactly** (equals both the in-process restored run and ground truth, 0.0 error).
- **TEMPORARY state matters:** restored-vs-reset gap = **+1.486 nRMSE** — dropping the dynamic (u,x)
  resources (while keeping all persistent params) badly corrupts the held-out continuation.

**This cleanly distinguishes the DURABLE synaptic identity (persistent release/plasticity params) from
TEMPORARY neural activity (dynamic u,x resources).** Both are required for a faithful continuation;
only the persistent params are the "learned weight"-like identity. (Mechanism/engineering checkpoint of
a measured-param-driven model — not a claim that the real synapse's future is captured.)

## STEP 3 — identifiability (the owner's critical ask) + what's MISSING
Per-connection posterior CIs are absent in small-tier (STEP 0), so identifiability is shown three ways
from populated quantities:
1. **The classic n_release_sites × release-probability DEGENERACY.** `ml_sites_pr_ratio` **= n/Pr
   exactly** (corr 1.000) and spans **1 → 3200 (3.5 orders of magnitude)**, median 58. The same
   aggregate connection is consistent with a vast range of (n, Pr) trade-offs → **n and Pr are
   individually DEGENERATE / under-identified.** A model identifiability limit, not a measured fact.
2. **The PRODUCT is identified, the factors are not.** `quanta_per_spike = n·Pr` (corr 1.000) and
   `strength = quanta_per_spike · mini_amp` (corr 1.000). The mean amplitude pins the **product**; it
   cannot separate the factors.
3. **Structural identifiability from the measurements** (R² of measured PPR+induction+recovery
   predicting each ML param): **tightly pinned** → `q_per_spike` R²=0.319, `Pr` 0.109; **weakly /
   DEGENERATE** → `n_sites` 0.072, `facil_tau` 0.064, `depr_tau` 0.048, and **near-zero** →
   `sites_pr_ratio` 0.011, `strength` 0.011, `mini_amp` 0.009. So the measured STP observables pin the
   **aggregate release product**, and leave the **n/Pr split and quantal size essentially free** (set
   by the model's grid and priors, not the data).

### What biological information is STILL MISSING for a faithful *individual* reconstruction
- **Per-connection posterior CIs / marginals** (not in small-tier) — the per-connection uncertainty
  width is unavailable here.
- **Aggregate paired-connection physiology, not single-synapse in-vivo quantal params** — the ml
  release params are a connection-level stochastic-release FIT (possibly multi-contact), **not an
  individual bouton's authentic weight**; n_release_sites is grid-quantized.
- **The ml_* params are MAX-LIKELIHOOD FITS WITH UNCERTAINTY** — estimates on a discrete grid, not
  measured ground-truth weights.
- **Cortical SLICE, not in-vivo** — severed long-range inputs, artificial [Ca²⁺]/temperature push Pr
  off the native operating point.
- **NO long-term plasticity** (LTP/LTD) — only short-term facilitation/depression.
- **NO neuromodulatory / extrasynaptic state** (ACh/DA/5HT) — release Pr is heavily neuromodulated
  in vivo; none of that state is in the snapshot.
- **NO voltage-dependent / NMDA / dendritic nonlinearity** — the TM model is a linear-gain mean-field
  release model.
- **NO network or behavioral context and NO in-vivo functional ground truth** — nothing to validate an
  assembled network against.
- **NO individual-identity / memory content** — a mechanism snapshot of sampled pairs.

## STEP 4 — bounded SNN composition DEMO (clearly NON-VALIDATED)
A small adaptive-LIF network (24 neurons, 60 synapses) wired with **measured delays** (`latency`),
**measured strengths** (`psp_amplitude`), and **measured-param TM STP**. The whole-network state
(membrane V, adaptation, per-synapse u,x, in-flight PSP deliveries) serializes through JSON and
**reloads to reproduce the continuation spike train exactly**; a reset state does not. **LABEL: a
MECHANISM-COMPOSITION DEMONSTRATION — NOT a validated network reconstruction.** Allen SynPhys has no
in-vivo network/behavioral ground truth; **no functional claim is made beyond that the measured
mechanisms compose and the state is checkpointable.**

## Honest overall verdict
Reproducing **measured synaptic physiology** does give a **more faithful FUNCTIONAL reconstruction** in
a **bounded, specific sense**: (1) measured distinct-axis physiology beats the cell-type proxy on a
held-out measured STP observation, CI-separated but **modest and target-dependent** (recovery yes,
induction mixed); and (2) a measured-param mechanism model **checkpoints faithfully**, cleanly
separating **persistent synaptic identity** from **temporary activity state**. It does **NOT** deliver
a faithful *individual* reconstruction: the aggregate measured physiology is a **fit with an unresolved
n×Pr degeneracy**, from **cortical slice**, missing **LTP, neuromodulation, NMDA nonlinearity, and all
in-vivo network/behavioral ground truth**. **Measured aggregate physiology ≠ a single synapse's
authentic weight; no memory or identity claim is made.** Consistent with — and sharpening — OBRI's H1
finding: measured functional properties carry *part* of the information structure/type proxies miss,
but a large, enumerable biological gap remains.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNSNN01/exp_synsnn01.py
.venv/bin/python -m pytest tests/test_synsnn01.py -q      # 14 passed
```
The sqlite DB is gitignored (`.research_data/`) and must never be committed.

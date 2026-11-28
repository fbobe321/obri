# RECON-B1b — REFIT-MATCHED MODEL-CLASS CONTROL (result)

**Does the all-active advantage over the reduced AdEx SURVIVE a control that
removes the AdEx's noise-protocol home-field?** Required by the independent
result review of `ALLACTIVE_RESULT.md` to turn a *shipped-fit* comparison into a
clean MODEL-CLASS test. **VERDICT: YES — it survives, and in fact strengthens.**

CPU only, pure-python AdEx (no NEURON, no GPU, no downloads). Date 2026-11-27.
seed=20261127. Code: `allactive/refit_control.py` (reuses `loader.Cell`, `adex.*`,
and the B1 helpers `load_ls/load_noise/score_noise` verbatim; raw/ckpt gitignored).
Result JSON: `allactive/results_refit_control.json`.

---

## 1. The problem (from the review)

B1b compared **Allen's shipped all-active** model (feature-optimized on
**long-square**, NOT refit to the noise data) against a reduced AdEx **refit on
this cell's Noise-1 sweeps**, then scored held-out **Noise-2**. The AdEx therefore
had a **noise-protocol home-field** (fit on the same noise family as the test),
yet all-active still won on the 7 non-Htr3a cells. That asymmetry blocked the
claim "biophysical MODEL CLASS > reduced class." This control removes it.

## 2. Controls run (both; A is primary)

Everything frozen from B1/B1b is **reused verbatim**: splits
(`frozen_manifest_full.json`), the Γ metric (Jolivet–Kistler, Δ=3.0 ms,
chance-normalized), epoch **[10,21] s**, data spikes, per-cell **MDE** and
reliability ceiling (`results_full.json`), and the **all-active Γ**
(`results_allactive.json`, **no NEURON re-run**). **Only the AdEx fit-data family
changes.**

- **Option A — protocol-matched (PRIMARY).** Refit the reduced AdEx on the cell's
  **LONG-SQUARE** sweeps (the exact B1 Split-A recipe: passive C,gL,EL from the
  hyperpolarizing LS steps; spiking {VT,ΔT,a,b,τw,Vreset} by maximizing Γ on the
  rheobase→moderate LS steps; **same DE seed/popsize=6/maxiter=8**), then score
  held-out **Noise-2** Γ. Now **both** models are cell-specific and fit on
  long-square; **neither sees any noise data** → clean model-class comparison on
  held-out noise.
- **Option B — generic/population AdEx (SECONDARY).** The B1 **within-cre-line
  population template**: mean held-out Γ over the same-cre-line **donor** AdEx
  models (each fit on its *own* Noise-1; the held cell's noise is never used).
  A leave-one-cell population AdEx — removes the held cell's per-cell-noise-refit
  advantage. Reused verbatim from `results_full.json` (`gamma_template_mean`).

## 3. Per-cell (held-out Noise-2 Γ; Δ = all-active − control)

| cell | cre-line | Γ all-active | Γ AdEx **noise-fit** (B1b) | Γ AdEx **LS-fit** (A) | Γ **template** (B) | Δ noise (B1b) | **Δ A** | **Δ B** | MDE | AA %ceil |
|---|---|---|---|---|---|---|---|---|---|---|
| 313862167 | Sst | 0.241 | 0.214 | 0.188 | 0.159 | +0.027 | **+0.053** | +0.082 | 0.129 | 44% |
| 314642645 | Rorb | 0.171 | 0.074 | 0.041 | 0.032 | +0.097 | **+0.130** | +0.139 | 0.045 | 143%※ |
| 318808427 | Nr5a1 | 0.146 | 0.144 | 0.062 | 0.080 | +0.002 | **+0.084** | +0.066 | 0.072 | 23% |
| 321906005 | Nr5a1 | 0.180 | 0.080 | 0.109 | 0.144 | +0.100 | **+0.071** | +0.036 | 0.121 | 81% |
| 382982932 | Nr5a1 | 0.518 | 0.145 | 0.108 | 0.108 | +0.373 | **+0.410** | +0.410 | 0.152 | 95% |
| 396608557 | Pvalb | 0.702 | 0.578 | 0.036 | 0.278 | +0.124 | **+0.666** | +0.424 | 0.050 | 86% |
| 473020156 | Rorb | 0.122 | 0.077 | 0.013 | 0.022 | +0.045 | **+0.109** | +0.100 | 0.090 | 54% |
| **473943881** | **Htr3a** | 0.108 | 0.195 | 0.085 | 0.166 | −0.087 | **+0.023** | −0.058 | 0.103 | 19% |
| **478110866** | **Htr3a** | 0.064 | 0.142 | 0.062 | 0.067 | −0.078 | **+0.002** | −0.003 | 0.049 | 12% |

Under the matched control the AdEx's held-out Noise-2 Γ **drops** for almost every
cell (it no longer trains on the noise family): e.g. Pvalb 396608557 0.578→**0.036**,
Nr5a1 318808427 0.144→0.062. So the B1b comparison had the asymmetry running
**against** all-active — the noise home-field was *helping the AdEx and masking*
the all-active advantage. ※314642645's >ceiling is the known noisy-low-ceiling
artifact (ceiling 0.119, MDE 0.045); treat its win cautiously (unchanged from B1b).

## 4. Aggregate (cell-bootstrap 95% CI, seed=20261127, 10k resamples)

| subgroup | n | Δ noise B1b (ref) | **Δ A (LS-fit)** | **Δ B (template)** |
|---|---|---|---|---|
| **all 9 (pre-registered)** | 9 | +0.067 CI[−0.008,+0.159] **(incl. 0)**, 7/9 | **+0.172 CI[+0.057,+0.321] SEP, 9/9** | +0.133 CI[+0.037,+0.244] SEP, 7/9 |
| **non-Htr3a (7)** | 7 | +0.110 CI[+0.042,+0.205] SEP, 7/7 | **+0.218 CI[+0.083,+0.390] SEP, 7/7** | +0.180 CI[+0.077,+0.296] SEP, 7/7 |
| excit+Pvalb (6) | 6 | +0.124 CI[+0.046,+0.231] SEP, 6/6 | +0.245 CI[+0.094,+0.438] SEP, 6/6 | +0.196 CI[+0.079,+0.322] SEP, 6/6 |
| Htr3a (2) | 2 | −0.082 CI[−0.087,−0.078], 0/2 | +0.013 CI[+0.002,+0.023], 2/2 | −0.031 CI[−0.058,−0.003], 0/2 |

The noise-fit reference reproduces B1b exactly (+0.067, CI includes 0). **Under
both matched controls the all-9 CI now separates from zero** (A +0.172, B +0.133)
and the **non-Htr3a subgroup is clearly separated under both** (A +0.218, B +0.180,
7/7 positive).

**Robustness (drop the dominant cell, as the review did for B1b).** Non-Htr3a
Option A is carried partly by the two large-Δ cells, so we drop them: drop Pvalb
396608557 → +0.143 CI[+0.073,+0.254] **SEP** (n=6); drop Pvalb **and** 382982932
→ +0.089 CI[+0.066,+0.114] **SEP** (n=5, 5/5 positive). Option B drop-dominant →
+0.139 CI[+0.064,+0.252] **SEP**. The **sign structure (all 7 non-Htr3a positive)**
is robust to removing the magnitude-dominant cells.

## 5. Honest caveats

1. **Magnitude is inflated by two cells** (Pvalb 396608557 Δ_A=+0.666 and Nr5a1-L2/3
   382982932 Δ_A=+0.410): the LS-fit AdEx transfers especially poorly to noise for
   the fast-spiking Pvalb (Γ 0.036). The robust, claim-bearing part is the **sign
   structure**, not the point magnitude (see §4 drop-dominant).
2. **Htr3a stays the equivocal subgroup.** Option B (population) keeps both Htr3a
   negative (−0.031); Option A nudges them marginally positive (+0.013) only because
   the LS-fit AdEx is *also* handicapped there — both values are trivially small and
   within MDE. All-active is **not** a clear winner on Htr3a under any control.
3. **Still model-class / morphology fidelity, NOT individual specificity** (the
   all-active is Allen's own fit, not refit to these recordings; individual
   specificity stays 0%). Timing Γ only, not suprathreshold Vm amplitude (M2/B1
   discipline). Single-cell, somatic, frozen-noise; mouse cortical; NEURON-9 timing.
4. **Cre-line split remains post-hoc** (n=2 Htr3a). Not an established cre-line
   effect.

## 6. VERDICT — does the model-class advantage SURVIVE the refit-matched control? **YES.**

Removing the AdEx's noise-protocol home-field (fit it on the same long-square
family the all-active was fit on — Option A; or use a population AdEx that never
sees the held cell's noise — Option B) does **not** shrink the all-active
advantage — it **grows**. The B1b all-9 Δ (+0.067, CI incl. 0) rises to **+0.172
(Option A, CI [+0.057,+0.321]) / +0.133 (Option B, CI [+0.037,+0.244])**, both now
**separated from zero**, and the **non-Htr3a subgroup is clearly separated under
both controls** (**+0.218 / +0.180, 7/7 positive, robust to dropping the dominant
cell(s)**). The B1b win was therefore **NOT** the AdEx's noise home-field — that
home-field was masking, not creating, the gap.

This is a **clean model-class comparison on held-out noise** (both models
cell-specific and fit on long-square, neither seeing noise), so it now supports the
**stronger "biophysical MODEL CLASS > reduced class" wording for the non-Htr3a
subgroup** — still **post-hoc/subgroup** and still **pending the pre-registered
cre-line confirmation on NEW cells** before any ORKB/strong claim. **Htr3a** is
unresolved (population control keeps it negative). No ORKB claim registered.

**Scope.** Single-cell, somatic, frozen-noise spike timing; model-class fidelity,
not individual specificity; mouse cortical; NEURON-9 timing. Not a circuit,
in-vivo, longitudinal, identity, or consciousness claim.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

## SUPERVISOR FINALIZE (2026-11-27)
Model-class advantage SURVIVES + STRENGTHENS the refit-matched control (the AdEx noise home-field was masking it). This is OBRI's FIRST robust reconstruction positive that survived its decisive control (B1 collapsed; B2 bounded). Claim upgraded: the biophysical multi-compartment (morphology-based) model class out-reconstructs the reduced AdEx on held-out frozen-noise spike timing for NON-Htr3a cortical cells (Option-A non-Htr3a Δ+0.218 CI[+0.083,+0.390] 7/7; robust to dropping dominant cells +0.089 CI[+0.066,+0.114] 5/5). STILL: subgroup/post-hoc (n=2 Htr3a), magnitude partly carried by 2 cells (sign structure is the robust part), model-class/morphology fidelity NOT individual-specificity (0%), timing-only. One gate remains for a STRONG/ORKB claim: pre-registered cre-line confirmation on NEW cells (esp. more Htr3a). LAUNCHED.

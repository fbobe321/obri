# EXP-NEURON-RECON (B1) — OPERATING-POINT-MATCHED TEMPLATE CONTROL

**Decisive control for the adversarial-review NO-GO. VERDICT: SCOPED NEGATIVE on the strong claim.**
The individual single-neuron "own-fit AdEx beats within-type template" advantage is
**excitability / operating-point-driven, NOT reconstructed individual spike-TIMING beyond cell type.**

CPU only, pinned venv `experiments/EXP-MAMM-NEURON01/external/venv/bin/python` → NEURON 9.0.2.
Seed 20261127. Date 2026-11-27. Wall 164 s. **No AdEx parameters were re-fit** — the own + donor
noise-fit params are reused verbatim from the committed full-run checkpoints (`ckpt_full/*_noisefit.json`);
this control only re-scores held-out Noise-2 Γ after an operating-point match. Code: `control_runner.py`.
Raw scored output `control_results.json` is gitignored (regenerable from `ckpt_full/`).

---

## 1. The confound (from the independent adversarial review → NO-GO)

The headline full-run positive — own-fit AdEx beats a **within-type (same-cre-line) donor template** on
held-out frozen-noise Γ, mean **Δ = +0.066, 95% CI [0.014, 0.133]**, 8/9 cells positive — may be an
**EXCITABILITY / OPERATING-POINT artifact** rather than reconstructed timing. The Allen frozen-noise
stimulus is **rheobase-SCALED** (cell-specific amplitude, ~4× spread across cells). A within-type **donor**
AdEx, fit at the *donor's* operating point, therefore fires a grossly wrong spike **COUNT** when driven by
the *recipient's* differently-scaled stimulus — often **ZERO** (e.g. in the full run, donors 314822529 &
320654829 scored Γ=0.000 on Rorb recipients; 473943881 & 475585413 scored Γ=0.000 on Htr3a 478110866,
because they never crossed threshold). Γ conflates spike **rate/count** with **timing**, so the donor's
zero/low count — pure excitability mismatch — drags the template down and inflates "own − template". The
review's crude probes already eroded it (firing-donors-only CI → [−0.006, 0.118]; drop-Pvalb + firing-only
→ +0.014 [−0.014, 0.040]).

## 2. The control (pre-stated matching rule)

For each recipient cell, each held-out Noise-2 sweep, and each within-type donor model, **rescale the
donor's input gain** `g` (multiplicative scalar on the stimulus — the exact inverse of the per-cell
rheobase amplitude-scaling) so the donor AdEx fires the **recipient's spike COUNT** `Nd`:

> bisection on `g ∈ [0.2, 8.0]` (spike count is monotone non-decreasing in `g`), ≤25 integrations,
> stop at exact count or bracket width < 1e-3, pick the `g` whose count is closest to `Nd`
> (ties → `g` closest to 1.0). "matched" iff `|Nm − Nd| ≤ max(2, 0.10·Nd)`.

Then re-score Γ. **Own-fit scoring is unchanged** (own model, raw stimulus `g=1`). This removes the
excitability/operating-point advantage and isolates any **residual individual-TIMING** advantage.

**Match quality:** all **97/97** donor-sweeps matched within tolerance; gains moderate (min 0.20,
**median 1.15**, max 4.19) — no pathological high-gain extrapolation. After matching, donor-template Γ
rises to sensible positive values comparable to own (e.g. Pvalb matched-template Γ=0.612 vs own 0.578).

**This match is GENEROUS / conservative toward the template** — it hands each donor a free per-cell,
per-sweep gain DOF fit to the recipient's exact count. It can only *help* the template. A surviving
own-advantage would therefore be meaningful; its disappearance is strong.

**Two endpoints:** **E1** = Γ (metric unchanged) after count-match. **E2** (rate-robust cross-check) =
count-conditioned, chance-corrected coincidence index `CI = (nc/Nd − p0)/(1 − p0)`, `p0 = 2·Δ·Nm/T` on
the same count-matched trains (per-data-spike normalization; differs from Γ's `0.5(Nd+Nm)` form).

## 3. Per-cell table (operating-point-matched)

| cell | cre | L | Γ own | Γ tmpl RAW | **Γ tmpl matched** | Δ RAW | **Δ matched (E1)** | Δ CI matched (E2) | med gain |
|---|---|---|---|---|---|---|---|---|---|
| 313862167 | Sst | 4 | 0.214 | 0.159 | 0.200 | +0.055 | **+0.013** | −0.033 | 1.28 |
| 314642645 | Rorb | 4 | 0.074 | 0.032 | 0.130 | +0.041 | **−0.056** | −0.083 | 2.27 |
| 318808427 | Nr5a1 | 2/3 | 0.145 | 0.080 | 0.079 | +0.064 | **+0.066** | +0.052 | 0.85 |
| 321906005 | Nr5a1 | 4 | 0.080 | 0.144 | 0.116 | −0.064 | **−0.035** | −0.033 | 1.26 |
| 382982932 | Nr5a1 | 2/3 | 0.145 | 0.108 | 0.122 | +0.036 | **+0.023** | +0.088 | 0.78 |
| **396608557** | **Pvalb** | 5 | 0.578 | 0.278 | **0.612** | **+0.300** | **−0.034** | −0.039 | 1.46 |
| 473020156 | Rorb | 4 | 0.077 | 0.022 | 0.153 | +0.055 | **−0.076** | −0.079 | 2.12 |
| 473943881 | Htr3a | 2/3 | 0.195 | 0.166 | 0.095 | +0.029 | **+0.100** | +0.091 | 0.37 |
| 478110866 | Htr3a | 5 | 0.142 | 0.067 | 0.161 | +0.074 | **−0.019** | −0.043 | 1.43 |

Operating-point matching lifts the template on **7/9** cells (the two exceptions, 318808427 & 473943881,
already had near-count-matched donors). The dominant **Pvalb 396608557** is decisive: its RAW Δ=+0.300
(the single cell responsible for half the full-run mean) **flips to −0.034** — its matched template (0.612)
now slightly *beats* own (0.578). Its +0.30 was **entirely excitability/operating-point**, not timing.
Only **4/9** cells remain positive after matching (was 8/9).

## 4. Aggregate (cell-bootstrap 95% CI, seed 20261127)

| endpoint | mean Δ | 95% CI | CI-separated from 0? | n positive | sign-test p (1-sided) |
|---|---|---|---|---|---|
| **RAW (full run, reference)** | +0.0656 | [0.0144, 0.1327] | **yes** | 8/9 | 0.020 |
| **E1 — Γ, operating-point-matched** | **−0.0021** | **[−0.0360, 0.0356]** | **NO** | 4/9 | 0.746 |
| **E2 — CI, operating-point-matched** | **−0.0087** | **[−0.0482, 0.0353]** | **NO** | 3/9 | 0.910 |
| E1 — matched, **drop dominant Pvalb** | +0.0019 | [−0.0364, 0.0422] | NO | 4/8 | 0.637 |
| E2 — matched, drop dominant Pvalb | −0.0050 | [−0.0489, 0.0431] | NO | 3/8 | 0.855 |

**The full-run advantage (+0.066) collapses to ≈ 0 (−0.002) once the operating point is matched**, with a
CI that straddles zero symmetrically. Both endpoints agree; the primary-metric (Γ) and the rate-robust
cross-check (CI) give the same verdict. The drop-dominant-Pvalb robustness agrees (≈ 0, CI crosses zero).
If anything the point estimate is marginally **negative** (the generous per-donor gain DOF slightly favors
the template). There is **no CI-separated residual individual-timing advantage.**

## 5. HONEST VERDICT — SCOPED NEGATIVE (confound confirmed; strong claim closed)

**Does a residual CI-separated individual spike-TIMING advantage survive the operating-point match?
→ NO.**

Once each within-type donor is gain-scaled to fire the recipient's own spike count on the recipient's
held-out frozen-noise stimulus — removing the excitability/operating-point difference that the
rheobase-scaled Allen stimulus injects — the own-fit advantage **vanishes**: mean Δ = **−0.002, 95% CI
[−0.036, 0.036]** (Γ) and **−0.009 [−0.048, 0.035]** (rate-robust CI), 4/9 and 3/9 cells positive, sign
tests non-significant, robust to dropping the dominant Pvalb cell. The adversarial review's NO-GO is
**confirmed**: the full-run "own > within-type template" positive (Δ=+0.066, CI[0.014,0.133]) was
**largely an excitability / operating-point artifact of Γ conflating spike rate/count with timing under a
cell-scaled stimulus**, concentrated in (but not limited to) the one high-firing Pvalb cell.

**The demoted, honest record (what IS supported):** at the **single-compartment somatic reduced-AdEx**
level, individual neurons within a cre-line differ **mainly in excitability / operating point** (rheobase,
f–I gain) under cell-scaled stimuli — **not** in reconstructable fine spike-**timing** beyond cell type.
A within-type donor, once placed at the recipient's operating point, predicts the recipient's held-out
frozen-noise spike timing **as well as the recipient's own-fit model** (Δ ≈ 0). This is itself informative:
it bounds where single-neuron functional individuality lives in this model class and data (excitability,
not somatic fine timing), and it sharpens B1.

**Scope & caveats.** Single-compartment, somatic, reduced AdEx; frozen-noise spike timing; 9 reliability-
valid cells, 4 cre-lines; frozen-noise near the fitted drive regime only. This neither establishes nor
refutes individual timing specificity at finer model resolution (multi-compartment / all-active — the
pre-registered **deferred ceiling**, still the key follow-up) or in other preparations. It is the honest
**closure of the strong single-neuron reconstruction claim** at this level.

**Promotion.** NONE. This is the honest negative that closes the strong claim; **no ORKB claim is
registered** and nothing is promoted. (Had a residual survived, it would have required a short
re-review before any scoped promotion — it did not.)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

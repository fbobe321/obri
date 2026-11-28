# EXP-SYNTH-EPG — Is connectome-based EPG reconstruction CAPABLE of beating simple baselines, or only DATA-limited? (in-silico ground truth)

**Date:** 2026-11-15 · **PRD:** v2.2 supplemental P0 (Track-A flagship, in-silico) · **Builds on:** EXP-NEWDATA01/02 (real-data NEGATIVE: the connectome EPG predictor loses to the raw cue and is **drive-limited**).
**Evidence level:** `synthetic_validation` / **in-silico capability + measurement-sufficiency**. **This is NOT a biological claim.** Every quantity has known ground truth; the two generative choices (ER receptive fields; per-fly plastic offset) are **ASSUMPTIONS**, documented and sensitivity-checked. No external data used.

> **One-line result.** With a fully-known synthetic ground-truth EPG fly, the **frozen** connectome pipeline + baselines + metric (reused unchanged) **CAN** express a decisive win: at **L0 full-knowledge** the connectome recurrent predictor reaches **17.3° MAE** vs **raw-cue 79.8°** (gap **+62.6°** CI[59.3,65.8]) and **low-pass 73.0°** (gap **+55.7°** CI[50.8,60.6]) — so the real-data failure is **NOT a pipeline/metric bug and not a fundamental incapacity** in this regime; it is **DATA-limited**. The **measurement-sufficiency frontier** is unambiguous: the **per-fly plastic offset / registration dominates** (removing it, L3, costs **+38.5°** CI[10.4,68.0] and pushes the connectome back to chance, 57.5°), while ER receptive fields cost **+1.6°** and calcium SNR **+0.2°**. **BUT** this capability is **bounded by the compressed FlyWire ER→EPG routing**: against a *faithful full-circle* heading compass the connectome drive **LOSES even at L0** (76.2° vs raw 63.8°, low-pass 19.2°) — a **routing/extraction limit no ancillary measurement lifts**. The verdict therefore brackets: **capable (data-limited) if the true drive lies within the connectome channel; routing-limited if the true compass is more faithful than the compressed channel can express.**

---

## 1. Why in silico, and what it answers
The real-data result (EXP-NEWDATA02) showed the connectome ER→EPG predictor loses to a raw-cue baseline and is **drive-limited** — but with real data we had to **assume** ER receptive fields (RFs) and could not separate *"the connectome approach is fundamentally incapable"* from *"it is only missing measurements."* That separation **is** answerable in silico with known ground truth. We build a synthetic EPG system, then run the **unchanged** real pipeline + baselines + metric under a **measurement-degradation ladder**, each level removing exactly one thing the public data lack.

**Strict reuse (no metric invented to flatter the connectome).** Predictor + baselines = `EXP-NEWDATA02/recurrent_model.py` (`run_recurrent`, `feedforward`, `lowpass_cue`, `scramble_C`); metric + registration + LOFO-τ + bootstrap = `EXP-NEWDATA02/run_recurrent.py` (`scored_mae`, `register`, `circ_mae`, `cue_kinematics`, `lofo_tau`, `boot_ci`, `boot_paired`); connectome scaffold = `EXP-NEWDATA01` via `build_connectome`. The **only** thing that changes per ladder level is *what the pipeline knows* (its `con` dict) and *how the synthetic target is measured/registered* — never the model, nulls, or metric.

## 2. The ground-truth generative fly (synthetic; assumptions labelled)
`experiments/EXP-SYNTH-EPG/generative_fly.py`. Scaffold = FlyWire ER→EPG routing `W_er`, EPG ring-phase embedding θᵢ (51 EPG), Mexican-hat EPG↔EPG coupling — imported read-only. The ground-truth fly is itself a connectome ring attractor (the hypothesis-consistent fly). This **shares wiring with the reconstruction pipeline → biases TOWARD the connectome**, so a *failure* at L0 is especially damning and a *success* is an **upper bound** on capability (stated as a caveat).

- **ASSUMPTION 1 — ER receptive fields ψ\*ⱼ.** For a coherent compass, ERs tuned to nearby azimuths must route to nearby EPG phases, so the true RF is a **smooth monotonic function of each ER's connectome target phase**: `ψ*ⱼ = anchorⱼ − a_warp·sin(anchorⱼ − φ₀)`. `a_warp` = how far real visual tuning departs from the topographic connectome prediction (the key unknown the ER-RF measurement would supply). Swept {0.0, 0.3, 0.5, 0.7}; primary 0.5.
- **ASSUMPTION 2 — per-fly plastic offset α_f.** Formed by a **degenerate ER→EPG line-attractor** plasticity rule (Fisher/Wilson 2019 *"experience remaps visual input"*; Kim 2019): any global cue↔bump offset is an equilibrium, so the remap **locks to the fly's arbitrary seed** and consolidation arrests the drift. **It forms and stabilizes** (epoch-to-epoch drift 11.7°→0.32°/epoch) and is **scattered across flies** (offset resultant **0.394**, cf. NEWDATA01's measured 0.155) — reproducing the across-fly ill-posedness in silico. α_f enters as an **arbitrary global rotation of the measured bump frame** (the plastic remap **and** the per-session-arbitrary PB-ROI origin — the NEWDATA01 blocker).
- **Observation model.** EPG bump → von Mises population rate → synthetic GCaMP via `projectv/living/calcium_obs.py` (fixed, documented params; GCaMP kernel + Hill saturation + Poisson photon noise + 9.18 Hz integrate-and-sample). Measured bump = population-vector readout over the known ring phases (the pipeline's own readout principle; faithful to 0.4° on clean data, whereas the real k-harmonic ROI-Fourier readout injects a ~50° artifact on this coarse synthetic axis and was therefore not used as the synthetic readout).
- **Generator dynamics** = scalar circular low-pass (τ_true=0.25 s) — **deliberately NOT** the pipeline's recurrent attractor, to reduce circularity.

## 3. The measurement-degradation ladder (`run_ladder.py`)
Each level removes one thing the **public** data lack; cue-poor/cue-rich epochs, per-fly registration, LOFO-τ, nulls and bootstrap are the frozen NEWDATA02 machinery.

| level | what is removed | connectome knows |
|---|---|---|
| **L0 FULL** | nothing | true ER RFs ψ\*, per-fly offset (per-fly registration), clean calcium |
| **L1 −ER RFs** | ER receptive fields | forced onto the topographic **anchor** (NEWDATA02's assumption) |
| **L2 +noise** | clean calcium | + GCaMP Poisson noise + 9.18 Hz sampling on the target |
| **L3 −offset** | per-fly registration | single **shared** (sign,offset) across flies |

### Primary world (`compass='connectome'`, a_warp=0.5): cue-poor held-out MAE (deg; 8 synthetic flies, bootstrap)
| level | connectome_recurrent | feedforward | raw_cue | low-pass | scrambled |
|---|---|---|---|---|---|
| **L0 full** | **17.3 [15.0,20.3]** | 22.3 | 79.8 | 73.0 | 18.9 |
| L1 −ER RFs | 18.8 | 25.9 | 79.8 | 73.0 | 21.4 |
| L2 +noise | 19.0 | 26.0 | 79.8 | 72.9 | 21.5 |
| **L3 −offset** | **57.5 [28.3,88.9]** | 59.7 | 82.6 | 82.2 | 58.2 |

**CAPABILITY (L0, paired bootstrap):** connectome beats raw-cue by **+62.6° [59.3,65.8]** and low-pass by **+55.7° [50.8,60.6]** → **YES**. (It also edges scrambled-recurrence by only **+1.7° [1.4,2.0]** — as in the real data, the **ring topology adds almost nothing**; the connectome win is carried by the **drive**, i.e. RFs+routing, not recurrence.)

### Measurement-sufficiency frontier (marginal cost of each missing measurement, connectome_recurrent)
| missing measurement | marginal MAE cost (deg) | 95% CI |
|---|---|---|
| ER receptive fields (L0→L1) | **+1.6** | [1.1, 2.1] |
| clean-calcium SNR (L1→L2) | +0.2 | [0.0, 0.3] |
| **per-fly offset registration (L2→L3)** | **+38.5** | **[10.4, 68.0]** |

→ **The per-fly plastic offset / registration DOMINATES** the frontier by ~24×. Removing it collapses the connectome to chance (57.5°), exactly reproducing NEWDATA01's across-fly NEGATIVE in silico. ER receptive fields cost little **here** because, inside the connectome channel, the topographic anchor is already a near-optimal RF proxy for a connectome-generated compass (a regime-specific result — see §5).

### Sensitivity of the L0 verdict to the ER-RF warp assumption
| a_warp | connectome_recurrent | raw_cue | low-pass | beats raw & low-pass? |
|---|---|---|---|---|
| 0.0 (anchor = truth) | 20.7 | 78.2 | 69.0 | **yes** |
| 0.3 | 18.9 | 79.1 | 70.5 | **yes** |
| 0.5 | 17.3 | 79.8 | 73.0 | **yes** |
| 0.7 | 15.6 | 80.7 | 74.5 | **yes** |

The capability verdict is **robust** across the assumed warp; the margin grows with the non-linearity the connectome drive can invert but the baselines cannot.

## 4. The bounding world — is the connectome drive ROUTING-limited? (`compass='faithful'`)
The FlyWire ER→EPG channel, as extracted by this pipeline (anchor circular-mean resultant **0.635** — anchors cluster in a ~half-circle), produces a **compressed** bump (static cue→bump range ≈ 100°, feedforward cue-tracking ceiling ≈ 60°; **recurrence worsens coverage**). So we stress-test against a **faithful full-circle compass** (what a real EPG bump is — it sweeps 360° tracking heading), giving the pipeline its **best** drive (true RFs):

**Faithful world, L0:** connectome_recurrent **76.2°** vs raw-cue **63.8°** and low-pass **19.2°** → **connectome LOSES even at L0** (raw−connectome **−12.4° [−17.6,−6.6]**; low-pass−connectome **−57.0°**). With full knowledge and clean data, the compressed connectome channel **cannot** reconstruct a faithful compass. This is the **profound, preserved** half of the answer: if biology's compass is more faithful than the connectome channel can express, the bottleneck is the **ER→EPG routing/readout extraction itself**, which **no ER-RF or offset measurement fixes.**

## 5. The capability verdict — bracketed (what this does and does not show)
- **Capability EXISTS in principle (data-limited regime).** The frozen pipeline + metric **can** produce a large, bootstrap-significant connectome win when the data match the connectome channel. This **rules out a pipeline/metric bug** as the cause of the real-data negative and shows the approach is **not fundamentally incapable**.
- **The dominant missing measurement is the per-fly plastic offset / cross-fly registration** (+38.5°), not ER RFs (+1.6°) or SNR (+0.2°). This **quantitatively confirms and sharpens** the real-data diagnosis and `CX_DATA_DISCOVERY.md`: the across-fly absolute test is blocked by the **biologically-arbitrary per-fly remap** (Fisher 2019), which is **not a stored file awaiting retrieval** — it is per-fly latent. The **within-fly** test (NEWDATA02's regime, which *does* register per-fly) is the correct ceiling; there the connectome's residual handicap is the **drive**, and the relevant missing measurement is **ER RFs** (whose value is larger the more real visual tuning departs from the topographic anchor — §3 sensitivity; it is small only when the compass is itself connectome-shaped).
- **Capability is BOUNDED by routing compression.** Against a faithful compass the connectome drive loses at L0 → a deeper **routing/extraction** limit. Which regime is real is an empirical question about the **fidelity of the ER→EPG routing extraction** (anchor resultant 0.635 may itself be an artifact of the synapse-weighted circular-mean anchor, or a genuine diffuseness of ER→EPG).

### Which single measurement most closes the real-data gap?
- For the **across-fly absolute** test: **per-fly offset / cross-fly PB-ROI registration** — but it is **per-fly plastic and not a universal constant**, so it is the *fundamental* (likely unobtainable) blocker, not a quick unlock. Confirms the honest across-fly NEGATIVE should stand.
- For the **within-fly connectome-specific** drive: **ER visual receptive fields** — valuable in proportion to how far real tuning departs from the topographic anchor; and, upstream of both, a **direct check of ER→EPG routing fidelity / RF coverage** (does the real channel cover the full azimuth circle, or is it compressed as extracted?). If compressed, improving the drive **extraction** matters more than any single external dataset.

## 6. Honest caveats (all apply)
- **SYNTHETIC / in_silico only — NOT biology.** The ground-truth ER RFs and per-fly offset are **assumptions**; the main conclusions are sensitivity-checked to them (§3) and bracketed by two generative worlds (§4).
- **Partial circularity (acknowledged).** The ground truth is itself a connectome ring attractor sharing `W_er`/θᵢ with the pipeline → biases toward the connectome; the L0 win is thus a *necessary-condition* capability check and an **upper bound**, not proof of a biological win. The negative half (faithful world; L3) is the load-bearing, bias-resistant result.
- **No fitting-to-win; frozen baselines untouched; negatives preserved.** The L3 collapse and the faithful-world loss were **not** massaged away; the single global τ was LOFO-selected and granted identically to every variant.
- **Across-fly offset scatter** at N=8 flies has resultant 0.394 (finite-sample; the mechanism is uniform-seeded). Bounded compute: 8 synthetic flies × 4000 frames = **32k synthetic frames**, pure-numpy, 1 thread, **~340 s**; no external data, nothing downloaded.

## 7. Reproduce
```bash
cd <repo-root>
.venv/bin/python experiments/EXP-SYNTH-EPG/run_ladder.py   # -> experiments/EXP-SYNTH-EPG/results.json
# generative_fly.py (ground-truth fly: ER RFs + plasticity + GCaMP), run_ladder.py (degradation ladder)
```
All numbers above are in `experiments/EXP-SYNTH-EPG/results.json` (committed; synthetic only, no raw data).

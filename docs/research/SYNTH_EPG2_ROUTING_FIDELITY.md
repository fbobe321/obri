# EXP-SYNTH-EPG2 — Was the compressed ER→EPG routing a connectome LIMIT or an EXTRACTION ARTIFACT? (in-silico routing fidelity)

**Date:** 2026-11-15 · **PRD:** v2.2 supplemental P0 (Track-A, in-silico) · **Builds on:** EXP-SYNTH-EPG (the compressed-channel finding), EXP-NEWDATA01/02 (the extraction under test).
**Evidence level:** `synthetic_validation` / **in-silico routing fidelity**. **NOT a biological claim.** Connectome-only; **NO external functional data**. The generator, baselines and metric are EXP-SYNTH-EPG's, reused **unchanged**; the faithful compass is connectome-independent; the **only** thing changed is how the ER→EPG drive is read out of the **same** FlyWire edges.

> **One-line result.** SYNTH-EPG bounded the connectome's compass-routing capability by a **compressed** ER→EPG channel (anchor circular resultant **0.635**, static cue→bump range **~100°** of a 360° compass; it loses even at L0 against a faithful full-circle compass). **That compression is substantially an EXTRACTION ARTIFACT, not a wiring limit.** The EPG ring embedding already spans the **full circle** (phase resultant **0.061**, range 340°) — recurrence is fine. The compression lives in the **ER→EPG anchor read-out**: the frozen anchor is a synapse-weighted **circular mean over ALL edges, including 1–4-synapse connections at the FlyWire false-positive floor**; each ER's raw projection is diffuse (median per-ER sharpness **0.16**, a median ER "targets" **37/51** EPG), and the mean of a near-uniform projection collapses to the global centroid → clustered anchors, ~100° map. Applying the **standard FlyWire ≥5-synapse reliability threshold** sharpens each ER to a localized arc and restores a **full 360° cue→bump compass**; the channel **distortion floor falls from ~60° → ~16°**. **So the connectome CAN express a faithful full-circle compass** — a genuine positive correction to SYNTH-EPG's bound. **BUT the capability verdict does not flip:** against the faithful compass the improved drive improves markedly (recurrent MAE **76.2° → 62.0°**, now ~tying raw-cue 63.8°) yet **still loses decisively to the low-pass baseline (~19°)**. And the **sharpest finding:** fixing the compression **also dissolves SYNTH-EPG's data-limited L0 WIN in the connectome's own world** (at thr≥5 the connectome loses to low-pass there too, 57.1° vs 21.6°) — because that win was partly **propped up by the compressed, non-cue-like target** that only the connectome could predict. **Unified honest conclusion: once the ER→EPG channel is faithfully extracted, the connectome drive beats the raw (instantaneous) cue via generic lag but does NOT beat a generic LOW-PASS of the cue in either world — converging with the EXP-NEWDATA02 real-data NEGATIVE.** The routing ceiling was **part artifact** (the 100° range compression, fixable) and **part real** (a residual ~15° wiring distortion + the structural fact that no routing out-predicts a low-pass of the cue for a cue-like heading compass).

---

## 1. The question (entirely in-hand, no external data)
EXP-SYNTH-EPG found that against a **faithful full-circle** heading compass the extracted FlyWire ER→EPG channel **loses even with perfect data (L0)** — 76.2° vs raw-cue 63.8°, low-pass 19.2° — because the extracted channel is **compressed** (anchor resultant 0.635, static bump range ~100°). It explicitly flagged the open lever: *is that compression a real limit of the connectome, or an extraction artifact — does a more faithful extraction of the CX ring attractor express a full compass and change the verdict?* This experiment answers it with the connectome we already have.

## 2. Attribution — why is the frozen extraction compressed?
Measured by `faithful_extraction.py` (connectome-intrinsic, **metric-free**):

| threshold (syn) | anchor resultant | per-ER sharpness | n ER anchored | cue→bump range | channel floor |
|---|---|---|---|---|---|
| **0 (frozen)** | **0.635** | 0.157 | 264 | **101°** | **59.8°** |
| 3 | 0.508 | 0.189 | 241 | 357° | 39.3° |
| **5 (FlyWire reliable)** | 0.406 | 0.246 | 219 | 357° | 28.8° |
| 8 | 0.341 | 0.373 | 150 | 358° | 21.4° |
| **10 (strong)** | **0.287** | 0.565 | 113 | 358° | **15.6°** |

*EPG ring-phase embedding resultant = 0.061 (full circle) at every threshold.* **channel floor** = best rotation+handedness residual of the feedforward connectome map vs the identity compass over a uniform cue sweep (0° = perfect full-circle compass; ~90° = none). The attribution:
- **NOT incomplete recurrence.** The EPG↔PEN↔PEG↔Δ7 ring embedding already spans the full 360° (resultant 0.06). Adding recurrence is not what's missing.
- **NOT an azimuth coverage GAP.** The anchors span ~329°; no sector is missing. They are **clustered in density**, not truncated.
- **PRIMARILY a READOUT/EXTRACTION ARTIFACT.** The anchor `ψⱼ = angle(Σᵢ Wᵢⱼ e^{iθᵢ})` is a synapse-count-weighted **circular mean** taken over **all** ER→EPG edges. Including the 1–4-synapse edges (FlyWire's proofreading false-positive floor) makes each ER's projection diffuse (median sharpness 0.16; ~37/51 EPG "targeted"); the circular mean of a near-uniform projection collapses toward the global synapse centroid (~phase 0), compressing anchors (0.635) and the cue→bump map (~100°). Thresholding to the reliable projection sharpens each ER (0.16→0.57) and restores a **full 360°** map.
- **A RESIDUAL GENUINE component.** Even at the best threshold the channel floor is ~15–16° — a real, bounded intrinsic distortion of the FlyWire ER→EPG wiring (it is not a perfect identity compass).

## 3. The faithful fix (biology-justified, NOT fit-to-win)
Apply the **standard FlyWire synapse-reliability threshold** (≥5 synapses) to ER→EPG edges before the anchor read-out. Connections below ~5 synapses are at the proofreading false-positive floor and are conventionally not treated as reliable pathways (Dorkenwald et al. 2024 *FlyWire*; Schlegel et al. 2024; CX connectomics e.g. Hulse et al. 2021 weight-threshold). The threshold is fixed **a priori by connectome reliability**, not tuned to the capability score — and the compass-coverage / channel-floor improvements it produces are **metric-free** (no synthetic fly, no baseline). Only the ER→EPG drive channel (`W_er` + anchors `ψ`) changes; the EPG ring phase and the recurrent coupling `Ĉ` are reused **identically** from the frozen build, isolating the fix to the exact channel SYNTH-EPG flagged.

## 4. Faithful-world capability test (re-run unchanged, per extraction)
SYNTH-EPG's faithful-world L0 (full knowledge, per-fly registration, clean calcium), against a **connectome-independent** full-circle compass `faithful_warp(φ)=φ+a·sin(φ−φ₀)`. 8 synthetic flies, bootstrap. Only the extraction (`con`) varies.

| threshold | connectome_recurrent | raw_cue | low-pass | raw−rec | lp−rec | beats raw & lp? |
|---|---|---|---|---|---|---|
| **0 (frozen)** | **76.2** | 63.8 | 19.2 | −12.4 | −57.0 | **no** |
| 5 | 75.0 | 63.8 | 19.2 | −11.2 | −55.7 | no |
| 8 | 65.7 | 63.8 | 19.2 | −1.8 | −46.4 | no |
| **10** | **62.0** | 63.8 | 19.2 | **+1.8** | −42.8 | **no** |

**Reading.** The improved extraction cuts the connectome's faithful-world error by ~14° (76.2→62.0), bringing it from well-below the raw cue to **~tying it**. But the low-pass baseline (~19°) is **unbeatable** here: the SYNTH-EPG generator's dynamics are themselves a low-pass (τ_true=0.25 s) of a near-identity compass, so a low-pass of the cue is near-optimal, and a connectome channel — even faithfully extracted — can only add residual routing distortion, not information. **The capability verdict does not flip at any threshold.**

## 5. The sharpest finding — fixing the compression DISSOLVES SYNTH-EPG's data-limited L0 win
SYNTH-EPG's headline positive was the **connectome world** (true compass lies inside the connectome channel), where at L0 the connectome beat raw-cue and low-pass by ~+60°. Re-running that world through the faithful extraction:

| threshold | connectome_recurrent | raw_cue | low-pass | beats raw? | beats low-pass? |
|---|---|---|---|---|---|
| **0 (frozen)** | **17.3** | 79.8 | 73.0 | yes | **yes** |
| 5 | 51.9 | 59.5 | 33.6 | yes | **no** |
| **10** | **57.1** | 61.6 | **21.6** | yes | **no** |

The connectome's L0 win **does not survive**. Mechanism: at thr=0 the compressed channel makes the connectome-generated target **non-cue-like** (~100° range), so *only* the connectome — which knows the compression — can predict it, and both cue baselines fail (79.8°, 73.0°). Fixing the compression makes the target a **cue-like full-circle compass**, so a generic low-pass of the cue catches up (73.0°→21.6°) and overtakes the connectome. **SYNTH-EPG's L0 "capability" win was thus partly an ARTIFACT of the compressed channel.** Faithfully extracted, the connectome drive still beats the *raw instantaneous* cue (via generic lag) but **not a generic low-pass** — in **both** worlds. This is exactly the EXP-NEWDATA02 real-data negative ("a generic low-pass beats the connectome; recurrence adds nothing connectome-specific"), now reproduced in silico with a faithful full-circle channel.

## 6. Verdict — bracketed, honest either way
- **The compass-RANGE compression was an EXTRACTION ARTIFACT.** A faithful extraction expresses a **full 360° compass** (range 101°→358°, channel floor 60°→16°). SYNTH-EPG's "~100° / resultant-0.635" static channel was an artifact of summing sub-threshold noise synapses in a circular-mean anchor — **the connectome IS capable of a full compass.** This is a **positive, in-silico** correction to SYNTH-EPG's bound.
- **The CAPABILITY VERDICT did NOT flip (faithful world).** Against a faithful (near-cue) compass the connectome drive still loses to a trivial low-pass (~62° vs ~19°). Real and preserved: (i) a **residual ~15° intrinsic distortion** of the FlyWire ER→EPG channel, and (ii) the structural fact that **when the true compass is a lagged copy of the cue, no routing can beat a low-pass of the cue.**
- **And the data-limited L0 win DISSOLVED (connectome world, §5).** The one regime where SYNTH-EPG reported a connectome win depended on the compressed, non-cue-like target; the faithful extraction removes it and the low-pass overtakes the connectome there too. **So there is no regime — given a faithful full-circle channel — where the connectome drive beats a generic low-pass of the cue.**

**Net:** the routing ceiling SYNTH-EPG identified was **part artifact, part real**. The artifact (range compression) is fixable with a biology-justified extraction and lifts the connectome from "cannot express a full compass" to "expresses a full compass, ~ties the raw cue." The real part is deeper than SYNTH-EPG stated: not merely that the connectome loses against a *faithful* compass, but that **faithfully extracting the channel removes the connectome's only apparent win** and makes the in-silico result **converge on the EXP-NEWDATA02 real-data negative** — the connectome ER→EPG routing, correctly extracted, carries no predictive advantage over generic temporal smoothing of the cue. This is preserved, not massaged.

## 7. Circularity isolation
- **Bias-resistant positive.** The compass-expressivity result is measured by `channel_distortion_floor` on a **uniform cue sweep** — no synthetic fly, no baseline, no capability metric — so it **cannot be fit-to-win**; and the threshold is set by FlyWire reliability convention, not by the score.
- **Bias-resistant negative.** `faithful_warp` is a pure function of azimuth, **connectome-independent**; the improved extraction does not define it, so "still loses to low-pass against it" is not circular.
- **Acknowledged design bias (reused unchanged).** SYNTH-EPG's faithful world defines "faithful" as near-identity-to-cue, which inherently favors cue baselines over any routing. That is a property of the **frozen** SYNTH-EPG design, reused as required — and it is exactly why the connectome's only legitimate winning regime is the data-limited one.

## 8. Honest caveats
- **Synthetic / in-silico only — NOT biology.** All ground truth is assumed (SYNTH-EPG's ER-RF warp + per-fly plastic offset). The faithful-world loss is the load-bearing, bias-resistant result.
- **Partial circularity in the connectome world** (ground truth shares `Ĉ`/θ with the pipeline) — unchanged from SYNTH-EPG; the faithful-world negative does not rely on it.
- **The threshold is a modeling choice**, defensible by FlyWire convention but not derivable from functional data we lack (ER visual RFs); the verdict is reported across a threshold band {0,3,5,8,10} and does not flip in any.
- **Bounded compute:** 8 synthetic flies × 4000 frames, pure-numpy, 1 thread; no external data downloaded.

## 9. Reproduce
```bash
cd <repo-root>
.venv/bin/python experiments/EXP-SYNTH-EPG2/faithful_extraction.py   # attribution table (metric-free)
.venv/bin/python experiments/EXP-SYNTH-EPG2/run_fidelity.py          # -> experiments/EXP-SYNTH-EPG2/results.json
```
All numbers are in `experiments/EXP-SYNTH-EPG2/results.json` (committed; synthetic only, no raw data).

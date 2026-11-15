# EXP-NEWDATA01 — Held-out EPG activity prediction from the FlyWire connectome (DANDI 000289)

**Date:** 2026-11-14 · **PRD:** v2.2 Program D / §8 · **Nature:** OBRI's **first** held-out
biological **ACTIVITY**-prediction test for the fly program, on NEW public data (DANDI 000289,
Wilson lab; CC-BY-4.0), streamed only. · **Evidence:** `held_out_biological_prediction`
**(QUALIFIED / PARTIAL)** — within-individual held-out above connectivity-scrambled + shuffled-cue
nulls; the strict across-fly test is **data-blocked** (preserved honestly, not forced positive).

> **One-line result.** The FlyWire central-complex connectome, with **zero parameters fit to the
> calcium**, reproduces the EPG ring-attractor's structure (Mexican-hat coupling) and its real
> ER→EPG routing predicts **held-out (within-fly) measured EPG bump phase** from the labeled visual
> cue **above scrambled-connectivity (+7.4°, 95% CI [+5.1,+10.1]) and shuffled-cue (+10.0° [+7.2,
> +12.9]) nulls** — but it does **not** beat the trivial raw cue (−12.2° [−17.4,−7.5]), and the
> pre-committed **across-fly absolute test is at chance because the public PB-midline ROI frame is
> not co-registered across flies** (an external data blocker, not a model failure).

## 1. What was run (pre-committed design, SPEC.md)
- **Data (streamed, nothing bulk-downloaded):** DANDI 000289, EPG compass neurons imaged in the PB
  (GCaMP7f, 9.18 Hz), with the visual-cue azimuth co-recorded at the imaging rate. **30 flies**, the
  smallest session each; only the processed `RoiResponseSeries` (ROIs) + cue `SpatialSeries` were
  read (3–5 HTTP range requests/session). Raw movie never touched; nothing committed.
- **Forward model (FIXED; connectome-only; never sees the test fly's calcium).** From FlyWire 783
  (`external/shiu` edges + `data/raw/flywire` annotations) we extract the heading subcircuit
  (**51 EPG**, **278 ER** ring neurons, 42 Δ7, 42 PEN, 20 PEG, 17 EL; Dale signs from predicted NT)
  and build the **feedforward** predictor: cue azimuth φ(t) → ER cue-evoked activity (each ER tuned
  to its connectome target phase ψⱼ) → real **ER→EPG** synapse matrix → phase of the EPG-ring input
  landscape = predicted bump phase θ̂(t). The feedforward map has **no dynamical free parameter**.
  (A connectome-derived recurrent ring-attractor, `forward_model.RingModel`, is provided as an
  exploratory secondary; the feedforward map is the reported predictor.)
- **Measured target.** Bump phase = angle of the **k=2 spatial Fourier harmonic** across the
  PB-midline ROIs. k=2 was fixed **cue-blind** (it is the dominant spatial harmonic in every one of
  the 30 flies — the PB two-bump structure). The ROI series is literally *"DF/F associated with each
  of the coordinates of the PB midline"*, i.e. an ordered spatial axis — ordering-aware, needs no
  per-glomerulus label.
- **Held-out + nulls + CIs.** Leave-one-fly-out; the only free quantities are a global circular
  (offset, handedness), calibrated on the other flies, granted equally to every null. Nulls:
  degree-preserved **scrambled ER→EPG** (ER azimuth tuning ψⱼ held fixed from the real connectome),
  scrambled-all, **shuffled-cue**, **drive-blind**; reference = raw-cue passthrough. 2000-sample
  bootstrap CIs across flies.

## 2. The connectome reproduces the ring attractor (unfitted structural validation)
Derived purely from FlyWire edges + Dale signs, with **no fit**:
- **Effective EPG↔EPG coupling is a Mexican-hat:** local (|Δphase|<22°) mean **+1921**, distal
  (>158°) mean **−163** → local excitation (via PEN/PEG, cholinergic) + ~180°-offset inhibition (via
  Δ7, glutamatergic). This is the textbook ring-attractor connectivity, emergent from the connectome.
- **The EPG ring embedding** (leading Fourier modes of the recurrent coupling) spreads 51 EPGs
  around the full circle.
- **The real ER→EPG routing tracks the cue:** feeding a rotating cue through the real wiring recovers
  cue azimuth at **MAE 59.7°** vs **85.2° ± 2.8°** for degree-preserved scrambles (n=20; chance 90°).
  So the connectome's ER→EPG wiring carries genuine cue→EPG-phase information.

## 3. Held-out prediction of MEASURED EPG activity

### 3a. Pre-committed primary — across-fly leave-one-fly-out (absolute phase): **NEGATIVE (blocked)**
| model | held-out MAE (deg), 95% CI | vs real (null−real) |
|---|---|---|
| real connectome | 92.3 [87.3, 97.2] | — |
| scrambled ER | 91.6 [88.2, 95.6] | −0.6 [−5.3, +3.3] |
| shuffled cue | 91.2 [87.9, 94.9] | −1.1 [−6.5, +3.7] |
| drive-blind | 90.7 [87.0, 95.0] | −1.6 [−7.1, +2.9] |
| raw-cue reference | 90.7 [81.6, 100.3] | −1.5 [−8.2, +5.6] |

Everything — including the **raw cue** — sits at chance (90°). **Cause (diagnosed, not assumed):**
the per-fly best cue→bump offset is **uniformly scattered** across flies (resultant length **0.155**,
≈0) and handedness splits ≈2:1. The public NWB's PB-midline ROI extraction has an **arbitrary
per-session origin and handedness**, so measured bump phase is defined only up to a per-fly
rotation+flip. A single shared registration therefore cannot align flies — **independent of any
model**. The strict across-fly absolute-phase test is **data-blocked** (missing cross-fly ROI
registration), exactly the prerequisite SPEC.md flagged as the non-trivial one.

### 3b. Secondary — within-fly held-out TIMEPOINTS (per-fly frame absorbs the blocker)
Calibrate (offset, sign) on odd timepoints, test on even (and vice-versa); this isolates the
connectome routing from the frame blocker. Weaker than across-fly (within-individual), labeled as
such.

| model | held-out MAE (deg) | circular corr | paired MAE gap vs real |
|---|---|---|---|
| **real connectome** | **70.2 [66.1, 74.0]** | +0.180 [+0.096, +0.268] | — |
| raw-cue reference | 58.1 [50.3, 65.0] | +0.255 [+0.132, +0.377] | **−12.2 [−17.4, −7.5]** (raw better) |
| scrambled ER | 77.7 [74.4, 80.5] | +0.205 [+0.152, +0.262] | **+7.4 [+5.1, +10.1]** → real better |
| shuffled cue | 80.2 [77.0, 82.9] | −0.001 | **+10.0 [+7.2, +12.9]** → real better |

- Robustness (signal-bearing flies, within-fly raw-cue MAE < 75°, **n=24**): real **68.0** vs
  scrambled-ER **76.8**, gap **+8.8° [+6.0, +11.7]** → real better. Stable from 16→30 flies.
- **Honest tempering:** the advantage over scrambled is on the pre-committed **MAE** (better offset
  generalization) but **not on the offset-invariant circular correlation** (real +0.180 ≈ scrambled
  +0.205). And the connectome model **does not beat the raw cue**. So the connectome's specific
  routing carries **real but partial/compressed** azimuth information (consistent with its 60°
  feedforward tracking and the concentrated ER anchors) — it clears the connectivity-scrambled and
  shuffled-cue nulls on held-out *measured activity*, but adds no predictive value beyond "a
  topographic cue signal exists."

## 4. Interpretation (what this does and does not show)
- **Shows:** (i) the connectome reproduces the EPG ring attractor's Mexican-hat structure with no
  fit; (ii) its real ER→EPG routing predicts **held-out measured EPG bump phase** above
  scrambled-connectivity and shuffled-cue nulls (within-fly, bootstrap CIs exclude 0) — a genuine,
  if modest, connectome→activity signal on a *measured* target, the regime FLY11 recommended
  (stimulus-locked sensory-entry, not free-behaviour differential).
- **Does not show:** a connectome advantage over the trivial cue, nor an across-fly absolute
  prediction (blocked by ROI-frame registration), nor anything beyond this one circuit.

## 5. Honest caveats (all apply)
- **Different individual than the connectome ⇒ R2–R3** (cell-class/columnar), never R4.
- **Visual → central complex, not taste → SEZ.** A different sensory channel of the same test class;
  **does NOT** address mushroom-body plasticity (BV01 / PL10 / PL13 / DopR) — still public-data-blocked.
- **Fixed forward model, not fit.** Canonical ring-attractor constants a priori; nothing tuned to
  000289 (tuning to manufacture a positive was explicitly avoided — the connectome under-performs the
  raw cue and we report that).
- **ER azimuth anchor = connectome target phase** (topographic assumption): the public data lack ER
  visual receptive fields, so the absolute azimuth↔ER mapping is assumed, not measured. This caps
  achievable coverage (ER anchors are concentrated).
- **Smallest sessions, bounded compute.** Shortest/noisiest sessions used; SNR heterogeneous (per-fly
  cue-decode MAE 14–87°). Stream-only; raw never committed.
- **The across-fly NEGATIVE is preserved**, not overturned; the within-fly positive is explicitly the
  weaker, within-individual claim.

## 6. The exact blocker (for a future agent)
To upgrade to the strict across-fly held-out activity prediction, obtain the authors' **cross-fly PB
ROI registration** (consistent PB-midline origin + L/R handedness per session) — e.g. from the
linked analysis code (`IsSupplementTo`) — and, ideally, **ER visual receptive fields** to replace the
topographic ER-anchor assumption. Both are external-data prerequisites, not model changes.

## 7. Reproduce
```bash
cd <repo-root>
.venv/bin/python experiments/EXP-NEWDATA01/verify_000289.py          # evoked-signal verification
.venv/bin/python experiments/EXP-NEWDATA01/probe_roi_ordering.py     # ROI = PB-midline coordinates
.venv/bin/python experiments/EXP-NEWDATA01/stream_flies.py           # cache ROI+cue (30 flies) -> /tmp
.venv/bin/python experiments/EXP-NEWDATA01/run_prediction.py         # -> experiments/EXP-NEWDATA01/results.json
# connectome_ring.py (subcircuit + Mexican-hat + ring embedding), forward_model.py (fixed model)
```
All numbers above are in `experiments/EXP-NEWDATA01/results.json` (committed; no raw data).

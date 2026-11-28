# OBRI Data-Sufficiency / Measurement-Gap Matrix — 2026-11-28

**WP-E deliverable. The standing gap map that tells ACQUISITION what to chase.** For each reconstruction
objective: what we HOLD (measured), what is same-individual, what is inferred/modeled, what can be evaluated
independently, what remains UNMEASURED, which missing measurement most limits prediction accuracy, whether a
public source could supply it, and the cheapest informative next measurement. Dataset ids cross-link
`experiments/data_acquisition/datasets_to_register.json`.

> **SYNC NOTICE (binding):** synchronized with `RECON_SCOREBOARD.md` and `ORKB_SYNC_2026-11-28.md`.
> **Refresh all three as campaign results land** (live front: RECON-B1c-individual, R2).

Provenance tags: **[measured]** held biological data · **[inferred]** derived · **[modeled]** model fit.

---

## 1. Objective matrix

### Objective A — INDIVIDUAL NEURON (single-cell dynamics)
| Field | State |
|---|---|
| System / dataset | Mouse cortical neurons — **ALLEN:CellTypes** + **ALLEN:celltypes_allactive_confirm30** |
| Measured variables HELD | patch-clamp intrinsic ephys (rheobase, R_in, τ, sag, AP shape, f-I slope), morphology (SWC), frozen-noise Noise-2 spike trains, Allen shipped all-active + GLIF fits [measured] |
| Same-individual? | **YES** — each cell's ephys+morphology+noise are from the same cell; this is OBRI's cleanest same-individual substrate |
| Inferred / modeled params | all-active conductance densities = Allen's per-cell-TYPE optimizer fit (NOT per-individual tuned to that cell's noise); AdEx params = own-fit [modeled] |
| Independently evaluable | **YES** — held-out Noise-2 (seed-disjoint), reliability-gated; R1 CONFIRMED (model-class), R2 (B1c, biophysical axis) in progress (~9/27) |
| Individual-specificity evidence (two axes) | **(1) Biophysical-ephys axis:** reduced-AdEx individual timing = **SCOPED NEGATIVE** (excitability, 0853a61); transcriptomic TYPE explains ~2/3 of individual ephys-feature variance, residual individual structure below trial variance = **weak negative** (molectype, DANDI:000008, 8e9ae0f) — converges with B1. B1c (richer all-active model class) is the open test. **(2) Data-driven-tuning axis (DISTINCT):** longitudinal tracked HD cells (DANDI:001676) show a **real, replicated, MODEST** shape-beyond-PD identity signal (existence replicated 2 subj/6 cohorts z=16–80, HD-driven not artifact; **magnitude NOT-CONFIRMED**, 8f30748) = identity PERSISTENCE, not biophysical reconstruction |
| UNMEASURED | within-individual fine-timing determinants beyond type (dendritic channel distribution, true per-cell conductances); whether individual timing exists below the type level |
| Missing measurement most limiting accuracy | **per-individual (not per-type) biophysical fit** — all-active is a type-level fit, so R1 is model-class not individual. NOTE: this is **CPU-bound, not GPU-bound** — a true per-cell NEURON refit is ~300–400 CPU-hr (GPU param-ident pilot deferred its per-cell leg for exactly this reason, 06dfd6d); GPU is NOT the bottleneck |
| Public source could supply? | Partially — Allen holds raw NWB sweeps + SWC to attempt per-cell refits (held); a true individual signal may simply be absent (B1 says it's excitability). DANDI:000294 companion "fits" are bound-midpoint INIT templates, not fits (c30c2f4) — do NOT count them as per-cell fits |
| Cheapest informative next measurement | **(running) RECON-B1c** matched-control already uses held data — no new acquisition needed to answer the individual question at this model class. Data-driven axis: **RECON-R2-richer-fingerprint** (richer graded-amplitude/multi-feature) is the one reviewer-sanctioned magnitude-lift analysis on 001676 |

### Objective B — SYNAPSE (per-connection functional efficacy / plasticity)
| Field | State |
|---|---|
| System / dataset | Mammalian cortex multipatch — **ALLEN:SynPhys** r2.0 |
| Measured variables HELD | per-connection PSP/PSC amplitude, Tsodyks–Markram STP (U, τ_rec, τ_fac), release prob, electrical coupling; ~2,094 measured synapses [measured] |
| Same-individual? | Per-connection yes (each connection's STP is its own); NOT assembled into a same-animal circuit |
| Inferred / modeled params | TM fit per connection [modeled] |
| Independently evaluable | **YES** — withheld-regime (4 s recovery) held-out; R4a BOUNDED POSITIVE, reviewed |
| UNMEASURED | per-connection resolution (95% of connections sub-MDE → aggregate-only); frequency-axis extrapolation (→100 Hz NEGATIVE); C. elegans transfer (none) |
| Missing measurement most limiting accuracy | **more repeats / lower-noise per connection** (to lift 95% of connections above their own reliability floor) |
| Public source could supply? | Yes-ish — larger paired-recording corpora exist; SynPhys full 175 GB adds only raw traces, NOT new connections |
| Cheapest informative next measurement | **RECON-B2-generalize** on a larger paired-recording corpus to test per-connection resolvability + cross-modality transfer |

### Objective C — SMALL CIRCUIT (multi-neuron collective rhythm)
| Field | State |
|---|---|
| System / dataset | Crab (Cancer borealis) STG pyloric CPG — **ZENODO:23765467** (Schneider 2024) |
| Measured variables HELD | PD/LP/PY spike times, cycle period, phase onsets/offsets, #spikes, spike freq (336 prep×condition rows) [measured]; textbook (population-canonical) connectome |
| Same-individual? | Rhythm/phases are per-prep (same animal); **connectome is population-canonical, NOT per-prep wired** |
| Inferred / modeled params | phase prediction from connectome + rest-of-circuit state [modeled] |
| Independently evaluable | **YES** — leave-one-prep-out + shuffled-connectome null; R4b NEGATIVE (fails the null), result-review pending |
| UNMEASURED | **per-prep measured intrinsic conductances + synaptic strengths** (the connectome does not contain them); intracellular Vm; IC/VD neurons (readout is 3-node extracellular) |
| Missing measurement most limiting accuracy | **richer readout + per-prep synaptic/intrinsic measurement** — 3-node extracellular makes the connectome non-identifiable from the shuffle |
| Public source could supply? | **NO (open)** — entire Schneider deposit is 3-cell extracellular; richer ≥4-cell intracellular STG is owner-gated (Marder-lab contact), not an open pull |
| Cheapest informative next measurement | owner-gated richer-readout STG (IC/VD + intracellular); B3 negative preserved until then |

### Objective D — WORM (whole-brain, individual + causal)
| Field | State |
|---|---|
| System / dataset | *C. elegans* — **DANDI:000981** (chemosensory, 47 NWB, 82 GB), **DANDI:001075** (optogenetic stim-atlas), Cook2019 connectome + CeNGEN |
| Measured variables HELD | whole-brain GCaMP calcium (identities via NeuroPAL), chemosensory + optogenetic stimulus-response, population chemical connectome + gap junctions [measured] |
| Same-individual? | Within a recording yes; **every open worm recording = single session** (cannot separate persistent individual biology from in-session state) |
| Inferred / modeled params | connectome-constrained LDS weights = **EM-fitted, NOT measured**; receptor sign = inferred from expression [inferred/modeled] |
| Independently evaluable | **YES** — R0 masked held-neuron (0.9203) + R3 held-out stim first-hop (+0.0225 CI[0.005,0.041]) |
| UNMEASURED | **per-edge measured synaptic efficacy** (no open worm archive); coupling strength; neuromodulator/extrasynaptic; longitudinal same-individual across time+states |
| Missing measurement most limiting accuracy | **per-edge measured efficacy on the same worm** — the #1 binding-gap lever; without it, count-connectome ≈ random on function |
| Public source could supply? | **NO** — no open worm per-edge efficacy archive; owner-gated collaboration only |
| Cheapest informative next measurement | DANDI:001075 full causal set is held/owner-gated; per-edge efficacy requires a sponsored collaboration (no open pull) |

### Objective E — WHOLE-SYSTEM (end-to-end nervous system)
| Field | State |
|---|---|
| System / dataset | Flagship target *C. elegans* herm; structural proxy **MICRONS:minnie65_synapse_graph** (mouse EM) |
| Measured variables HELD | whole-brain dynamics (R0 reproduced); MICrONS EM structural synapse graph (~337M synapses, cleft **size** = STRUCTURAL, **NOT** functional efficacy) [measured, structural] |
| Same-individual? | MICrONS = single animal EM but anatomy-only; no same-individual function at system scale |
| Inferred / modeled params | everything functional at system scale is modeled/inferred [modeled] |
| Independently evaluable | Only at component scale so far (R0–R4); no system-level held-out reconstruction exists |
| UNMEASURED | measured per-edge efficacy at system scale; same-individual longitudinal function; neuromodulatory state |
| Missing measurement most limiting accuracy | **measured per-edge functional weights** (MICrONS gives structural size as a *proxy* only; F2 says structural magnitude is the realistic lever but not a resolver) |
| Public source could supply? | Structural proxy YES (MICrONS, needs free CAVE token for per-neuron queries); functional efficacy NO (open) |
| Cheapest informative next measurement | MICrONS structural-size → efficacy-proxy pilot (CAVE token, owner-gated) as a stand-in while measured efficacy stays unavailable |

---

## 2. Top-3 highest-value missing measurements (ranked — feeds the acquisition queue)

1. **Per-edge MEASURED synaptic efficacy on the SAME specimen** (worm per-edge efficacy; Objective D/E).
   The #1 binding-gap lever across every scale: count-connectome ≈ random on function; R4a shows measured
   efficacy is exactly what *enables* reconstruction. **No open archive — owner-gated collaboration.**
   (queue: `RECON-worm-efficacy`, owner_gated.)
2. **Longitudinal same-individual recordings across time + brain states** (Objective A/D; resolves R2
   individual-specificity). **STATUS CHANGED — open substrate FOUND at the mammalian tracked-cell level:**
   DANDI:001868 (ICMS chronic 2P, 250 cells tracked across 8 sessions) and **DANDI:001676** (Peyrache chronic
   1P HD cells, CellReg-tracked, graded tuning, 2 subjects) are now in-hand and already drove the R2
   EXPLORATORY result. This **REFUTES the standing "longitudinal = owner-gated" gap** for mammalian tracked
   cells (001868 is an R2 measurement-ceiling: binary-only in the tracked session; 001676 is the proper
   graded+longitudinal+tracked substrate). **Still UNMET:** *C. elegans* single-neuron longitudinal tracking
   across time/states (no open worm substrate), and a bigger-magnitude mammalian fingerprint.
   (queue: `ACQ-longitudinal` → RESOLVED_OPEN_SUBSTRATE_FOUND; `RECON-R2-richer-fingerprint` queued.)
3. **Richer-readout small-circuit intracellular recordings** (IC/VD + intracellular Vm in STG; Objective C;
   makes the connectome identifiable and could overturn the R4b negative's readout caveat). **Owner-gated
   (Marder-lab); data-walled on the open Schneider deposit.** (queue: `RECON-CPG-richer`, owner_gated.)

**Common structure:** the top frontier items are **measured functional params / same-individual data that no
open archive supplies** — DATA-blocked at the worm/system scale and for the *C. elegans* longitudinal case.
BUT the picture is now mixed, not uniformly data-blocked: **mammalian longitudinal tracked-cell data is no
longer owner-gated** (001868/001676 in-hand, item 2 above). Where the question is a per-individual biophysical
fit, the limiter is **CPU, not data and not GPU** (per-cell NEURON refit ≈ 300–400 CPU-hr; GPU param-ident
pilot deferred its per-cell leg for this reason, 06dfd6d; B1c itself saturates 4 cores). The one open
functional-efficacy lever remains the **MICrONS structural-size efficacy proxy** (CAVE token), which F2 marks
as a realistic-but-partial stand-in, not a resolver.

## 3. What IS sufficient today (so acquisition does not re-chase it)
- Single-neuron intrinsic + morphology + frozen-noise (**ALLEN:CellTypes** / all-active): benchmark-ready,
  same-individual — R1/R2 run on held data, no new acquisition needed.
- Per-connection mammalian STP (**ALLEN:SynPhys**): sufficient for R4a aggregate; full 175 GB adds only
  raw traces, not new connections → do NOT fetch for connection count.
- Worm whole-brain dynamics + causal stim (**DANDI:000981/001075**): benchmark-ready for R0/R3-affordable.

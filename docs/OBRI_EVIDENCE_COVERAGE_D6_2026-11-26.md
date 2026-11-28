# OBRI Evidence-Coverage Matrix (D6) — M1–M6 Measurement Status

**Date:** 2026-11-26 · **Deliverable:** D6 (evidence coverage matrix) · **Campaign:** Data Expansion (`docs/OBRI_DATA_EXPANSION_CAMPAIGN_2026-11-26.md`) · **Pairs with:** D2 (`docs/OBRI_MECHANISM_CONSTRAINTS_D2_2026-11-26.md`). CPU/web + ORKB `orkb_ro` only; no data, no DB mutation.

**Columns (evidence status per mechanism parameter).**
- **directly-measured** — a measurement exists for *this exact quantity in C. elegans* (patch value, EC50, Gj, Vrest).
- **indirectly-constrained** — measured, but only via a *proxy* (muscle/NMJ/heterologous oocyte/cross-species) or at a coarser grain than the model element (class not per-edge).
- **inferred** — derived by rule/expression/model, not measured (CeNGEN×Fenyves sign; Ripoll-Sánchez edges).
- **assumed** — BlindGuess/placeholder/convention; no biological anchor.
- **unidentifiable** — even with data in principle, the parameter is not recoverable at the relevant grain (across-animal ceiling ρ≈0.11; 31,417 free neuropeptide edges).

Each cell names the **load-bearing source** and whether it is **in ORKB** (✓) or **NEW** (°, lawfully obtainable, not yet ingested).

---

## Master matrix (M1–M6 × evidence status)

| Family / parameter | directly-measured | indirectly-constrained | inferred | assumed | unidentifiable |
|---|---|---|---|---|---|
| **M1 receptor sign** | — | receptor **reversal/EC50** (UNC-49 −30 mV; GluCl EC50 13.6/758.9 µM) ° Bamber 2003, bioRxiv 2020.12.17.423223 | **edge sign** CeNGEN×Fenyves ✓ (32.3% cov) | 2510 fallback-default edges | per-edge receptor subunit identity |
| **M1 receptor kinetics** | heterologous Hill/EC50 ° | — | — | kinetics flag reserved (model) | in-vivo per-synapse kinetics |
| **M2 peptide–GPCR affinity** | **EC50 0.1 pM–22 µM** Beets 2023 ✓ | — | — | — | — |
| **M2 extrasynaptic in-vivo** | — | Randi 53 functional extrasyn. edges ✓ | 31,417 Ripoll-Sánchez edges ✓ | g_extra/E_extra/diffusion (model) | **31,417 free edges** (massive) |
| **M3 capacitance C** | **0.5–4 pF** ° J Neurophysiol 2006 | — | — | — | — |
| **M3 input R / Gl** | **0.1–7.1 GΩ (>1 GΩ typ.)** ° Goodman/Lockery | — | — | BlindGuess Gl ✓(model) | — |
| **M3 V_rest (per neuron)** | **−25.4 / −75.2 / −53.2 / −44.6 mV** ° Nicoletti 2024 | — | — | normalized reversals ✓(model) | — |
| **M3 I-V / rectification class** | **per-class I-V** ° Nicoletti 2019/2024 | — | — | uniform 9 scalars ✓(model) | — |
| **M3 per-cell ion channels** | — | BAAIWorm gene set (genomic) ° | — | — | per-channel densities (connectome scale) |
| **M4 synapse counts** | **Cook 2019 counts** ✓ | — | — | — | — |
| **M4 per-edge efficacy** | — | NMJ+optogenetic PSCs ° (Richmond 1999; ncomms1304); Allen SynPhys ✓ (mammalian) | efficacy ∝ count ✓(model) | class scales FITTED ✓ | **per-edge functional weight, individual animal (binding gap, BLOCKED)** |
| **M4 STP / release prob** | min-vesicle/AP ° (PMC7704255) | — | — | STP absent (model) | per-edge release stats n·Pr·q |
| **M5 adaptation timescale** | **Ca kinetics <1 s; adapt 30–60 min** ° Larsch 2013, L'Etoile | — | — | tau_w placeholder ✓(model) | — |
| **M5 plasticity rule** | — | — | — | rule=none ✓(model) | before→after synaptic Δ (longitudinal, ABSENT) |
| **M6 gap junction counts** | **Cook 2019 gap matrix (counts)** ✓ | — | — | — | — |
| **M6 junctional conductance** | **muscle Gj ≤350 pS, non-rectifying** ° Liu 2006 JBC; Six-innexins 2013 | neuron-neuron Gj via muscle/heterologous proxy ° | innexin-type per junction (model) | ggap scale FITTED ✓ | per-neuron-junction conductance (connectome scale) |

Legend: **✓** = in ORKB · **°** = NEW / lawfully obtainable, not yet in ORKB · **—** = none at this status.

---

## Per-family roll-up (dominant status + the measurement that would move it)

| Family | Dominant current status | Best NEW measured lift available | Residual hard wall |
|---|---|---|---|
| **M1** | inferred (sign) | → indirectly-measured (reversal+EC50 per receptor family) ° | per-edge receptor identity (unidentifiable from expression alone) |
| **M2** | measured affinity (ORKB) + inferred network | none new (reviews only) | in-vivo extrasynaptic concentration/diffusion (ABSENT); 31,417-edge unidentifiability |
| **M3** | **assumed (fully)** | → **directly-measured** C, Rin, Vrest, I-V class ° — largest single lift | connectome-scale per-cell channel densities |
| **M4** | measured structure / assumed+blocked function | → indirectly-measured class magnitude (NMJ/optogenetic PSC) ° | per-edge efficacy in individual animal (BLOCKED — the binding gap) |
| **M5** | assumed / absent | → indirectly-measured adaptation timescale ° | a measured synaptic plasticity rule (ABSENT) |
| **M6** | measured structure (counts) / fitted conductance | → directly-measured conductance **scale + rectification** (muscle proxy) ° | per-neuron-junction conductance (connectome scale) |

---

## Coverage headline

- **No family has directly-measured per-EDGE FUNCTIONAL values at connectome scale** (unchanged, binding). M4 per-edge efficacy and M6 per-junction conductance remain the two unidentifiable walls; M2's 31,417 edges are a third (massive unidentifiability).
- **Three families can move from `assumed`/`inferred` to `measured` (directly or indirectly) with lawful, open, already-published data NOT yet in ORKB:** M3 (biggest — fully assumed → directly measured C/Rin/Vrest/I-V), M6 (fitted → measured scale/rectification), M1 (inferred sign → measured reversal/EC50). M4 and M5 move partially (class-level / timescale-only). M2 is already at its measured ceiling in ORKB (Beets).
- **Honesty invariants preserved:** CeNGEN expression ≠ measured efficacy (M1); Cook gap *counts* ≠ measured *conductance* (M6); NMJ/muscle/heterologous proxy ≠ connectome element (M1/M4/M6); calcium/behavioural adaptation timescale ≠ synaptic plasticity rule (M5).

*Boundaries honoured: `orkb_ro` read-only; lawful open-source only; no download/DB/artifact mutation; MEASURED/INDIRECT/INFERRED/ASSUMED/UNIDENTIFIABLE kept explicit with per-cell provenance; proxy scope limits named. Ingestion/promotion subject to PRD gates + review.*

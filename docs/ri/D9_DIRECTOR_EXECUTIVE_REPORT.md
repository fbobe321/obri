# D9 — OBRI Director Executive Report (PRD v1.0, 2026-11-22)

Synthesis of the scientific-intelligence pass (D2 atlas, D3 audit, D5 architecture, the SNSR-02 prior-art gate + Creamer LDS reproduction) and this session's experimental results — all independently reviewed, all provenance preserved. Answers the 8 required questions on **verified source evidence**, not novelty scores.

## 1. What important science did OBRI previously overlook?
The **Creamer–Leifer–Pillow connectome-constrained latent LDS** (bioRxiv 10.1101/2024.09.22.614271, **preprint**) — on the *same* DANDI-001075 data OBRI uses — already shows (i) the specific connectome structure helps and (ii) multi-hop signaling contributes (as an in-model decomposition). We were building the SNSR line without positioning against the field's strongest connectome-constrained model. The **prior-art gate caught this before compute was spent.** Also under-weighted: the **neuropeptidergic "wireless" extrasynaptic network** (Ripoll-Sánchez 2023) — a dense signaling layer absent from the synaptic connectome.

## 2. Which existing projects duplicate prior work?
**Only one material active duplication:** EXP-SNSR-02 vs the Creamer LDS (same data) — now **contained** by the MODIFY (SNSR-02 narrowed to the held-out-IDENTITY + hop-stratified test Creamer does not perform). Softer: the CELEGANS01/02/03 linear-twin negatives **reproduce a published conclusion** (anatomy under-predicts function; Randi 2023, Yan 2017) — duplicating a *finding*, not a method; their value is as the internal controls that justified the functional-connectivity pivot. Latent: the embodied/virtual-worm ambition would duplicate OpenWorm/c302/BAAIWorm — correctly held at INTEGRATE/build-nothing. **The dominant portfolio issue is data-blockage, not duplication** (D3: 8 projects PAUSE/data-gated).

## 3. What published methods should we reproduce?
The **Creamer LDS — DONE** this session (bounded reproduction from shipped models, 0 bytes downloaded: structure-helps 0.81 ≫ shuffled 0.23; masked-held AVER 0.92 exact; the 0.92 relative-STAM scalar honestly not matched → 0.81, ceiling normalization). It is the strongest published connectome-constrained baseline and is now cited as such. **No other standalone reproduction is warranted now.**

## 4. Which accessible datasets materially accelerate the mission?
Verified (D2/RI-3): **DANDI 001075** (Randi interventional atlas — the executable held-out testbed, in use); **DANDI 000776** (Flavell — **streamable <1 GB**, NeuroPAL identity + simultaneous behavior — unblocked the individual neural→behavior *prediction* path, though underpowered at N=38 with a geometry confound). INTEGRATE tooling: **cect** (ships Cook-2019 + Randi-2023 readers — one-API structure↔function), **c302**, **BAAIWorm**. **Allen SynPhys + Dürst** are the only open *measured functional-weight* sources (mammalian/cross-species — anchor the measurement spec, not worm values). **The gap:** no open archive pairs *measured* functional synaptic weights with whole-circuit function in one preparation.

## 5. What biological mechanisms have we omitted?
Mapped in D5 (6 layers, 4/6 load-bearing data-blocked): the **neuropeptide/extrasynaptic "wireless" layer** (now first-class L3); **graded vs spiking** electrophysiology nuance (C. elegans largely non-spiking — our SNN work is engineering, not worm-faithful); **per-connection NT/receptor identity**; **adaptive/persistent state** (no open longitudinal worm before→after data). None of these is reconstructable from current open data.

## 6. What is the highest-value experiment available now?
**Sharpened — and sobering — by this session's milestone result.** EXP-SNSR-02 tested whether a richer model class captures **beyond-first-hop** interactions on existing open data: it does **not** (deep Δ +0.0095, CI incl 0; explicit-2-hop β selected 0.0). So *"a better model on current open data"* is largely exhausted for the primary question. The honest answer: **there is no fully-autonomous experiment on current open data that resolves the primary mission's binding uncertainty.** The best *available bounded autonomous* options are secondary: (a) **Flavell behavior-prediction** with the geometry-matched surrogate null (D#4b) if re-powerable; (b) a **mammalian method-transfer inventory + smallest-credible test** (D6, RI-7) to check the reconstruction *methodology* generalizes; (c) applying the hop-stratified framework to a second organism. **The true highest-value experiment is owner-gated** (requires measured data — §7).

## 7. What remains fundamentally unknown?
- Whether the connectome + measured functional responses are **sufficient** to predict **beyond-first-hop** individual responses — SNSR-02 says *not* with current open data/models.
- **The single highest-value missing measurement (D5):** co-registered **MEASURED** synaptic **and** extrasynaptic/neuropeptidergic (release × receptor) connection strengths, in the same preparation, cross-registered to a Randi-style stim→whole-brain-response assay. Three independent OBRI lines converge on it (the CAUSAL-TWIN negatives; the BWSI release-factor gap; the inferred-wireless-edges finding).
- Whether worm reconstruction methods **transfer to mammals** (untested — RI-7).
- Whether individual neural *function* is recoverable beyond position/anatomy (V3 Allen = under-controlled *lead*; needs a retinotopic-RF control Allen VB lacks).

## 8. Recommended changes to the research program
1. **Accept the reframing:** the binding constraint is **measured data, not models.** Stop chasing richer models on existing open data for the beyond-first-hop question — SNSR-02 settled it.
2. **#1 escalation (owner-gated):** pursue acquisition/collaboration for **co-registered measured synaptic + extrasynaptic connection strengths** (the §7 measurement). This is the mission's rate-limiting step. (Deng/Boyden alignment noted; owner-gated.)
3. **Keep SNSR-01** as the bounded first-hop positive — do not over-invest in widening it on open data.
4. **Next autonomous bounded work:** Flavell behavior-prediction (D#4b re-powered geometry-null) + the mammalian validation inventory (D6) — both test the *methodology*, not a doomed open-data reconstruction.
5. **INTEGRATE, don't build:** cect / c302 / BAAIWorm / the reproduced LDS for the architecture layers (D5).
6. **Portfolio hygiene:** RETIRE the one tested dead-end (CELEGANS02 expression-predicted linear augmentation); PAUSE the 8 data-blocked lines with their blocking measurement named; preserve all negatives and review history.
7. **Keep the prior-art gate + provenance-backed evidence registry as standing capability (D8)** — it caught a real duplication *and* a director data-integrity error this session.

---
### This session's reviewed scorecard (all gated; corrections made in both directions)
| result | verdict | note |
|---|---|---|
| EXP-SNSR-01 (C. elegans first-hop held-out) | **VALID bounded POSITIVE** | the one real primary-mission positive; first-hop-localized |
| EXP-SNSR-02 (beyond-first-hop) | **BOUNDED-NEGATIVE** | advantage does NOT extend deep (milestone answered) |
| V3 Allen individual re-id | **VALID-BUT-FRAGILE** | beats expression-scale only, not position; under-controlled lead |
| CL flagship B2+B4 (owner-want-#1) | **NEGATIVE** | no net-outperformance; B4-alone is the win |
| Metaplasticity vs B4 (CL) | **VALID-BOUNDED (near-fragile)** | small replay=0-only edge; no multiple-comparison survival |
| B2-aware-B4 "synergy" | **SELECTION-ARTIFACT** | not real; B4 additively mitigates B2 |
| B4×B1, B4×B3, B2×B4 n=16 | **NEGATIVES** | preserved |
| Flavell D#4 | **UNDERPOWERED NO-GO** | geometry-confound floor; redesign queued |

**Bottom line:** OBRI has one bounded, honest, reviewed primary-mission positive (SNSR-01, first-hop), a precise negative localizing it (SNSR-02), a reproduced field baseline (LDS), a verified evidence base (D2/D3/D5), and a strong **working hypothesis: the mission is data-limited more than model-limited.** Success this session = better scientific decisions and honest localization of what is and isn't known — exactly the PRD's acceptance criterion.

> **⚠️ OWNER CAUTION (2026-11-22, `OBRI_DIRECTOR_DECISION_2026-11-22_ADVANCE_BIORECON.md`):** "data-limited, not model-limited" is a **working hypothesis, NOT established universally.** Models may ALSO be inadequate; without sufficiently informative measurements we often cannot distinguish the two. The way to resolve it is the authorized crux question: **what is the smallest new dataset that distinguishes currently-indistinguishable competing reconstructions?** — a discriminating measurement tells us which limit binds. B1 acquisition planning is built around this.

> **Cross-species corroboration (D6, `D6_MAMMALIAN_VALIDATION.md`):** the single biggest *mammalian* data block is the **same** measurement-specification gap — co-registered MEASURED synaptic + extrasynaptic connection strengths paired with whole-circuit function in one preparation — that §7 named for the worm. The data-limit is **species-general, not a worm artifact.** D6 also confirms the mammalian methodology-transfer track is partly validated already (EXP-SYNPHYS01 on Allen SynPhys measured weights) with a ready bounded single-neuron leg (EXP-MAMM-NEURON01, prior-art gate = REPRODUCE-FIRST/MODIFY, owner-gated). This strengthens recommendation §8.2 — the #1 escalation is a species-general measurement, de-risking its value.

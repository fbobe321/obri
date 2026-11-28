# ORKB Primary Source — Wave 7: Izquierdo–Beer C. elegans neuromechanical / embodied models

**Source #7** in the owner's primary-source sequence (Shiu → Randi → Creamer → neuropeptide →
CeNGEN → OpenWorm → **Izquierdo** → mammalian). This is a **MODEL / LITERATURE layer** (like
OpenWorm/c302/BAAIWorm, Wave 6) — evolved brain-body-environment simulations of the worm, **not
measured biology**. The honesty payload is the **CONSUMES-vs-ASSUMES-vs-VALIDATES** trace and the
authors' **own non-identifiability caveats**, which converge with OBRI's negative worm results.

Ingested with the reusable, idempotent primary-source pipeline (`orkb/ingest_izquierdo.py` →
`orkb/ingest_shiu2024.py`, reused **verbatim**) + seed `orkb/seed/izquierdo_primary_source.json` +
acceptance `orkb/acceptance_izquierdo.py`. Metadata + extracted facts only (no model code, no
simulation outputs; model software is METADATA-only, 0 bytes bulk-ingested).

## Papers used + access route (lawful / OA only)

| # | Paper | Venue | PMCID | Access route | Status |
|---|-------|-------|-------|-------------|--------|
| 1 | Izquierdo & Beer 2013, *Connecting a connectome to behavior: an ensemble of neuroanatomical models of C. elegans klinotaxis* | PLoS Comput Biol 9(2):e1002890 | **PMC3567170** | NCBI E-utilities **efetch** (db=pmc), full text | **OPEN ACCESS, CC-BY** ✓ |
| 2 | Izquierdo & Beer 2018, *From head to tail: a neuromechanical model of forward locomotion in C. elegans* | Phil Trans R Soc B 373:20170374 | PMC6158225 | **Abstract only** (Europe PMC public abstract) | **NOT OA** (isOpenAccess=N; publisher disallows full-text XML download). Full text **NOT fetched / NOT bypassed**; ingested LITERATURE-INTERPRETED (abstract-only) and flagged in-record. |
| 3 | Olivares, Izquierdo & Beer 2018, *Potential role of a ventral nerve cord central pattern generator in forward and backward locomotion in C. elegans* | Network Neuroscience 2(3):323–343 | **PMC6145852** | NCBI E-utilities **efetch** (db=pmc), full text | **OPEN ACCESS, CC-BY** ✓ |
| 4 | Olivares, Izquierdo & Beer 2021, *A Neuromechanical Model of Multiple Network Rhythmic Pattern Generators for Forward Locomotion in C. elegans* | Front Comput Neurosci 15:572339 | **PMC7930337** | NCBI E-utilities **efetch** (db=pmc), full text | **OPEN ACCESS, CC-BY** ✓ |

**No paywall or anti-bot control was bypassed.** The head-to-tail 2018 paper's non-OA status was
verified two ways: Europe PMC `isOpenAccess=N / license=none`, and an efetch probe returning *"The
publisher of this article does not allow downloading of the full text in XML form."* It is ingested
**abstract-only**; its claim carries the source anchor `PMC6158225 ABSTRACT (full text NOT in PMC OA
subset; abstract-only)`. The 2021 Olivares paper is used as the fully-OA representative of the
forward-locomotion neuromechanical model family.

## 0-MEASURED honesty check (the whole point)

A model paper contributes **no measured biology**. Provenance breakdown of the 13 claims
(verified live via read-only `orkb_ro`):

- **MODEL-PREDICTED: 3** (simulated results — `CLM-IZQ-KLINOTAXIS-VALIDATES`,
  `CLM-OLIVARES-VNC-CPG-EXISTENCE`, `CLM-OLIVARES-LOCOMOTION-CONSISTENCY`)
- **LITERATURE-INTERPRETED: 10** (architecture / assumptions / limitations readings)
- **MEASURED: 0** ✓

## Consumes-vs-assumes dependency trace

Every Izquierdo–Beer model **CONSUMES the same measured substrate OBRI consumes** — the C. elegans
wiring diagram (White 1986 / Varshney 2011 / Jarrell 2012 / Cook 2019) and the Haspel & O'Donovan
(2011) repeating-unit statistics derived from it — but **ASSUMES / evolves exactly the quantities
OBRI treats as the binding reconstruction gap**, which the authors themselves label "unknown":

| Model | CONSUMES (measured) | ASSUMES / OPTIMIZES (evolutionary search, not measured) | VALIDATES (qualitatively) | Authors' non-identifiability caveat |
|-------|--------------------|--------------------------------------------------------|---------------------------|-------------------------------------|
| **Klinotaxis** (2013) | connectome topology — minimal ASE→AIY/AIZ→SMB/SMD circuit mined by breadth-first search; "constrained to known neuroanatomy" | "The strength and polarity of the connections are still unknown" → signs/weights from the best **evolved** network; per-neuron τ/bias evolved; electrical-synapse nature unknown | emergent sinusoidal turning-bias relationships of real worms "not explicitly [selected] for"; "semi-automated hypothesis generator" | **"The result of evolutionary optimization is not a unique model, but rather an ensemble of possible models … the underconstrained nature of optimization"** |
| **Forward locomotion** (head-to-tail 2018; Olivares VNC 2018 & 2021) | repeating VNC unit (Haspel & O'Donovan) + key interunit gap junctions mapped onto hermaphrodite + male reconstructions (Varshney/Jarrell/Cook) | "which chemical synapses are excitatory or inhibitory and their strengths, the strengths of the gap junctions, and the intrinsic physiological properties of the motorneurons" are **unknown** (34 params 2018 / 44 free params 2021), evolved; signs fixed **only** for neuromuscular junctions | ensembles reproduce observations not fit to (wave λ/frequency; posterior undulation persists under anterior paralysis; gap-junction over-coupling impairs); existence proof of a VNC CPG. **Deliberately excludes** proprioception, A/B pacemakers, descending command input | **"many other circuit configurations may also be consistent with the observed neuroanatomy"** (2018; 110-solution ensemble, 4 dorsal-core sign patterns); **"a massively under-constrained problem"** (2021) |

Linked to F-matrix cells: **F1** (synaptic sign / receptor-sign — "polarity … unknown"/"which synapses
are excitatory or inhibitory … unknown"), **F3** (realistic neuron dynamics — evolved τ/biases/physiology),
**F4** (functional synaptic weights — evolved strengths ≠ counts), **F7** (embodiment / sensorimotor —
closed brain-body-agar loop). Linked to **EXP-WORM** (biofidelity program).

## Convergence with OBRI's negative worm results

`CLM-IZQUIERDO-VS-OBRI-CONVERGENCE` (LITERATURE-INTERPRETED, negative) `supports`:

- **`CLM-WORM-RECEPTORSIGN-NOGO`** — inferred receptor-sign does not beat matched-random on held-out
  prediction; the count-based connectome under-determines sign/weight/dynamics.
- **`CLM-WORM-CONVERGENT-NEGATIVE-SCOPED`** — the SCOPED worm convergent-negative (wiring counts
  insufficient).

The Izquierdo–Beer models **independently re-derive** OBRI's central claim: because the connection
signs, weights, and physiology are *unknown* and must be set by evolutionary search, the result is an
*ensemble of degenerate solutions*, not a recovered ground truth — i.e. **measured functional
dynamics/signs/weights, not the count-based connectome, are the binding reconstruction gap**. This is
a convergent *reading* of published models, NOT a new measurement; nothing is promoted beyond
LITERATURE-INTERPRETED.

## Counts (live ORKB on .20), before → after

| Table | Before | After | Δ |
|-------|-------:|------:|--:|
| publication | 134 | 138 | +4 |
| claim | 235 | 248 | +13 |
| claim_relationship | 150 | 188 | +38 |
| source_ref | 1476 | 1502 | +26 |
| dataset | 39 | 41 | +2 |
| model | 8 | 10 | +2 |

- **Idempotent:** a 2nd ingest run reported the same `{pub 4, ds 2, model 2, claim 13, rel 38}` and
  added **0 rows** (counts unchanged at 138 / 248 / 188 / 1502 / 41 / 10).
- **Non-destructive:** all writes are content-hash-gated UPSERT-by-canonical-id; relationships +
  source_refs are NOT-EXISTS-guarded. No existing rows deleted/overwritten; frozen
  EXP-WORM-RECEPTORSIGN fits, the .22 controller, .20 forge-train, and the DB listener untouched.

## Acceptance + read-only confirmation

`orkb/acceptance_izquierdo.py` — **all 7 tests PASS (exit 0)** on .20:
(a) 4 publications present; (b) 0 MEASURED leakage + both provenance types + 13 claims; (c) consumes-vs-assumes
+ non-identifiability recorded with sources; (d) 2 model resources + 2 captured models; (e) convergence links
resolve (F1/F3/F4/F7 + EXP-WORM + receptor-sign NO-GO + SCOPED convergent-negative); (f) OA full-text section
anchors + abstract-only paper correctly flagged; (g) idempotency witness — every seed relationship resolves to
exactly one row.

Live read-only (`orkb_ro`) confirmation:
- provenance breakdown `MODEL-PREDICTED=3, LITERATURE-INTERPRETED=10` (0 MEASURED);
- `CLM-IZQUIERDO-VS-OBRI-CONVERGENCE` resolves to the receptor-sign NO-GO, the SCOPED convergent-negative,
  F3, and the two non-identifiability claims;
- `orkb_ro` **cannot write** (`ERROR: permission denied for table claim`).

## Reproduce

```bash
# on .20, ORKB venv; repo orkb/*.py synced to /tmp/orkb_ingest (+ seed/)
cd /tmp/orkb_ingest
ORKB_PRIMARY_SRC=seed/izquierdo_primary_source.json ${ORKB_DATA_DIR}/pgenv/bin/python ingest_izquierdo.py
ORKB_PRIMARY_SRC=seed/izquierdo_primary_source.json ${ORKB_DATA_DIR}/pgenv/bin/python acceptance_izquierdo.py
```

Commit scope: code + md + seed JSON only (no DB data, no secrets, no DSN).

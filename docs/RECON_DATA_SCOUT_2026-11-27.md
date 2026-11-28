# OBRI / EXP-RECON-01 — New-Reconstruction-Test Data Scout (2026-11-27)

**Workstream A2 (continuous biological-data acquisition).** CPU + light network only; no GPU, no bulk
download (discovery + metadata + §A3 gate only), bounded. Commits: this markdown + one staged
acquire-queue JSON (metadata only). Companion: `docs/DATA_INVENTORY_2026-11-27.md`,
`experiments/data_acquisition/datasets_to_register.json`,
`experiments/data_acquisition/MANYSYN_SCOUT_2026-11-27.md` (sibling scout, same day).

## Mandate

Find the single best NEW, openly-accessible dataset that opens a **genuinely distinct** reconstruction
test — *not* a variation of the two reconstruction tests already established:

- **B1 / EXP-NEURON-RECON** — *single-neuron* reconstruction on **Allen Cell Types** (intrinsic
  ephys + morphology per cell). Scoped negative: individual signal is excitability, not reconstructable timing.
- **B2 / EXP-CIRCUIT-RECON** — *2-neuron synaptic-transmission* reconstruction on **Allen SynPhys**
  (per-connection measured STP τ_rec). Review-cleared bounded **positive**.

Target the next scale/modality that supports a held-out reconstruction: a **defined multi-neuron circuit
with simultaneous activity + known connectivity**; dendritic/multi-compartment recordings; paired/triplet
patch beyond SynPhys; or a tractable invertebrate circuit (STG, leech, Aplysia, Drosophila).

---

## Ranked candidate table

| Rank | Dataset (source) | Reconstruction test it enables | Distinct from B1/B2? | Access / license / size | Held / dup? |
|---|---|---|---|---|---|
| **1** | **Crab (*Cancer borealis*) pyloric CPG — Schneider et al. 2024, eNeuro** (Zenodo 23765467) | **Multi-neuron defined-circuit held-out reconstruction**: simultaneous extracellular `lvn`/`pdn`/`pyn` → PD, LP, PY spike times per prep × modulatory condition (336 rows); predict a *withheld* pyloric neuron's phase/timing from the rest + the **textbook-fixed pyloric wiring** (AB⇄PD electrical pacemaker; AB/PD→LP,PY,IC,VD glutamatergic/cholinergic inhibition; LP→PD,IC,VD; PY→LP). | **YES — a complete small circuit's collective ongoing rhythm from a known, undisputed connectome.** B1 = single-cell intrinsic; B2 = *isolated* pair synaptic amplitude. Neither tests whether a whole wiring diagram reconstructs multi-neuron collective dynamics. | **CC-BY-4.0, open, no token.** Zenodo REST→S3. **16.0 GB total / 10 files**, but analyzed phase + spike-time tables are **8.3 MB** and the smallest raw *network* set is **585 MB**. | **NOT held, NOT a duplicate.** Inventory holds only worm (DANDI) + mammalian (Allen/SynPhys/MICrONS). No crustacean/STG/CPG data on disk. |
| 2 | **CRCNS `cai-1` / 12-patch multineuron** (up-to-12 L5 pyramidal, biocytin-reconstructed connectivity; Perin-style) | Multi-neuron microcircuit with reconstructed wiring | **Weakly** — paradigm is *connection-probing* (evoke one, record EPSPs): a scaled-up B2, not simultaneous ongoing dynamics. | CRCNS account; free-for-research; moderate | Not held; B2-class (near-duplicate paradigm) |
| 3 | **CRCNS `ret-1` retina** (Zhang/Asari/Meister; 61-electrode MEA, mouse RGCs) | Population held-out prediction: predict a withheld RGC from the simultaneously-recorded population + stimulus | **Partly** — distinct modality (sensory population), but connectivity is *statistical coupling*, not a **known wiring diagram** → weaker "known connectivity" leg | CRCNS account; **70 MB** (16 MATLAB sessions) | Not held |
| 4 | **DANDI:000294** (patch-clamp + HD-MEA, 2 neurons, eCode protocols) | Multimodal single-neuron model fit | **No** — 2-neuron multimodal = **B1-adjacent** | CC-BY-4.0, open, NWB | Not held; B1-class |
| 5 | **Allen OpenScope Dendritic Coupling — DANDI:000336** (soma + apical-dendrite simultaneous 2P calcium, 16 mice) | Compartmental (dendro-somatic) reconstruction | **YES** in principle (multi-compartment), but calcium ≠ voltage and no anatomical wiring | CC-BY-4.0 but **EMBARGOED until 2028-03-10**; **42.2 TB** | Not accessible (gated + bulk) |

Also screened and rejected as duplicative/out-of-scope: FlyWire/MICrONS/hemibrain (structural connectomes,
no simultaneous physiology; covered by the sibling MANYSYN scout), DANDI:000037 (soma+dendrite over days —
compartmental but 2P-calcium, no wiring), full Allen SynPhys 175 GB (B2, no gain — per MANYSYN scout).

---

## §A3 lightweight gate — applied to #1 (metadata only, 0 bulk bytes)

- **Source:** Zenodo **10.5281/zenodo.23765467** — *Extracellular and intracellular recordings from the
  crab (Cancer borealis) pyloric circuit under neuropeptide comodulation; data for Schneider, Cronin, Daur,
  Bucher, Nadim (2024), eNeuro 11(9) ENEURO.0167-24.2024, doi 10.1523/ENEURO.0167-24.2024.* NJIT (Nadim/Bucher labs).
- **Accessibility:** **CC-BY-4.0**, open, **no token / no auth** (verified via Zenodo REST API
  `/api/records/23765467`, 2026-11-27). No PII (invertebrate). Route: Zenodo REST → file `.../content` S3.
  `SHA256SUMS.txt` published for integrity.
- **Format:** ZIP archives of Axon `.abf` + Spike2 `.smrx` raw traces, plus **analyzed `.xlsx`/`.mat`
  tables** (`NetworkVariability_subset_fixedFrqs_20230221.xlsx` = 336 prep×condition rows of PD/LP/PY cycle
  period, phase, #spikes, spike frequency, from steady-state `lvn`/`pdn`/`pyn` extracellular recordings) +
  `raw_file_index.csv` (row→raw-file map) + paper PDF + MATLAB scripts. The analyzed tables already carry
  the per-neuron spike-timing needed to prototype the held-out test **without any raw bytes**.
- **Dedup:** **NOT a duplicate.** Grep of `docs/` + `experiments/data_acquisition/` + `orkb/` finds no
  crustacean/STG/pyloric dataset held; the inventory is worm (DANDI 000981/000692/000776) + mammalian
  (Allen Cell Types / SynPhys / MICrONS) only. New species, new scale, new paradigm.
- **Size:** 16.0 GB full / 10 files. **Bounded pilot = `Schneider2024_analyzed.zip` (8.34 MB) + README +
  `raw_file_index.csv` + `SHA256SUMS.txt` (<9 MB total).** Optional raw tier =
  `…network_set1_low-mid_Figs2-4.zip` (585 MB, smallest raw network set, 72 `.abf`, N=15). **Excluded:**
  `…LP_single-neuron…zip` (7.8 GB — isolated-LP f-I/rebound = **B1-adjacent**, redundant with Allen) and the
  high/mid network sets (4.0 + 3.5 GB — defer until the pilot proves the test).

**Verdict: PASS.** ✅ **RECOMMEND to supervisor** (do NOT self-download): acquire the **<9 MB analyzed +
metadata pilot** via the resumable `experiments/data_acquisition/acquire.py` queue
(`acquire_queue_stg_pyloric.json`, suggested budget ≤600 MB), with size+sha256 verification against the
published `SHA256SUMS.txt` and catalog append; pull the 585 MB raw network set only if raw traces are needed.

## Recommendation

**Acquire-next: the crab pyloric-CPG dataset (Zenodo 23765467), to open EXP-CIRCUIT-RECON-MULTI — a
defined multi-neuron circuit held-out reconstruction.** This is the first in-reach test of whether a
**complete, undisputed wiring diagram** reconstructs the *collective ongoing dynamics* of a small circuit —
the question OBRI's convergent worm/zebrafish negatives (CAUSAL-TWIN, digital-worm, EXP-WORM-CHEMO) framed
as the anatomy→function binding gap, but here in a system where the connectome is **not** the uncertainty
(textbook-fixed) and the readout is identified multi-neuron spike timing, not population calcium. It is
genuinely orthogonal to B1 (single-cell excitability) and B2 (isolated-pair synaptic amplitude), small,
clearly licensed (CC-BY-4.0), and lawfully open.

### Honesty invariants (restated)
- The network readout is **extracellular identified-neuron spike timing/phase** (PD/LP/PY), not full
  intracellular membrane potential of every cell — ideal for a *timing/phase* held-out test, not a
  voltage-trace reconstruction. State this scope explicitly in any experiment.
- The pyloric connectome is **population-canonical** (textbook), not measured per-preparation; the test is
  "does the species-standard wiring reconstruct this animal's rhythm," not individual-specific wiring
  (individual-specificity stays at the scoreboard's 0%).
- "Staged in a queue / available on Zenodo" = **IDENTIFIED, not ACQUIRED.** No bytes are held until the
  supervisor runs the bounded download and the catalog records verified size+sha256.
- A compartmental (dendritic) reconstruction test remains the one clearly-distinct modality with **no**
  small open substrate found — the best candidate (Allen OpenScope 000336) is embargoed to 2028 and 42 TB.
  That frontier is, for now, owner-gated/bulk; the multi-neuron circuit test (above) is the open one.

---
*Scope: CPU + network scout, no GPU, no bulk download. Candidate access verified via Zenodo REST API +
portal metadata + README/file-index inspection on 2026-11-27. No auth bypassed; no bulk data committed.*

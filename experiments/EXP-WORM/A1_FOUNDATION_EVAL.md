# EXP-WORM A1 — Foundation Evaluation (HANDS-ON, actual-run results)

**Campaign:** P0 Digital Worm · Track A1 → milestone **M1** ("get at least one published neural
sim RUNNING locally, or document a reproducible blocker").
**Date:** 2026-11-23 · **Author:** OBRI engineering agent (hands-on).
**Box:** Linux 6.8, Python 3.12.3, 4 cores, 251 GB RAM, ~3.9 TB free. Java OpenJDK **21.0.13**. `uv` 0.x.
No internet needed beyond the initial clones + pip/PyPI + jNeuroML jar (bundled by pyNeuroML).
**All clones/venvs/sim-data under `experiments/EXP-WORM/external/` (gitignored, UNCOMMITTED).** This `.md`
is the only committed artifact (director commits). **Nothing claimed here as "runs" was not actually run.**

> **BOTTOM LINE: M1 is MET — and over-met.** Five targets were taken hands-on; **four RAN on CPU**
> producing real output, **one is a documented hard blocker.** The central neural piece (c302) and a
> second detailed neural model (BAAIWorm/eworm) both produce per-neuron **membrane-potential traces**; a
> complete **closed-loop neuromechanical body that evolves forward crawling** (Izquierdo & Beer 2018)
> runs in pure CPU C++; and the connectome (incl. the neuropeptide "wireless" layer) is pulled
> **programmatically** via `cect`. Only **Sibernetic** is blocked (OpenCL is GPU-only on this box; GPU
> is off-limits by policy).

---

## 1. Actual-results table (what REALLY happened, not advertised features)

| # | Target | License | Cloned | Deps installed | Tests/readers pass | Reproduction RAN | What it PRODUCED (evidence) | Speed | Integ. 1–5 |
|---|--------|---------|:---:|:---:|:---:|:---:|---|---|:---:|
| 1 | **c302** (neural, NeuroML2) | MIT | ✅ | ✅ (uv venv, py3.12) | ✅ (SpreadsheetDataReader) | ✅ **FULL WIN** | conductance/graded network + **Vm traces** w/ chem+GJ propagation; full 302-neuron net sims too | 3-neuron 400 ms = ~1.6 s compute; **full 302-neuron 50 ms = 61 s** | **1** |
| 2 | **cect / ConnectomeToolbox** (connectome source; owmeta proxy) | MIT | n/a (pip) | ✅ | ✅ | ✅ | **302 identified neurons; 3709 chemical + 2196 gap-junction edges; 31417 neuropeptide edges; neuron→muscle** — all programmatic, identity-keyed | instant (cached) | **1** |
| 3 | **BAAIWorm / eworm** (detailed NEURON neural) | Apache-2.0 | ✅ | ✅ (NEURON 9.0.2, torch-cpu) | ✅ (modfiles compile) | ✅ **neural RAN** | 136-cell detailed multicompartment circuit; **Vm traces −64→+16 mV** for 8 command interneurons | 100 ms sim in **0.69 s**; build 136 cells in 0.56 s | **3** |
| 3b| **BAAIWorm / MetaWorm** (body+env, closed loop) | Apache-2.0 | ✅ | ❌ | — | ❌ **BLOCKED** | needs **Nvidia Optix 7.0 + CUDA + GPU** (ray-traced 3D physics) | — | 5 |
| 4 | **Sibernetic** (body/fluid PCISPH) | NOASSERTION | ✅ | ❌ (not built) | — | ❌ **BLOCKED (documented)** | OpenCL on box is **GPU-only** (sole ICD `nvidia.icd`); no CPU OpenCL runtime (POCL/Intel); GPU off-limits | — | 5 |
| 5 | **Izquierdo & Beer 2018** `edizquierdo/RoyalSociety2018` (connectome→body→crawl, closed loop) | *(no LICENSE file; paper CC via RSTB; code public)* | ✅ | ✅ (g++ only) | n/a | ✅ **closed-loop RAN** | full neuromechanical sim **evolving forward crawling**; best distance **0.0072→0.031 m** over 6 gens (target 0.011 m) | ~13 s/generation (96 indiv × 50 s sim), pure CPU | **2** |

Integration difficulty: **1 = pip-install-and-go**, 5 = blocked/needs GPU or heavy native build.

---

## 2. Concrete evidence per target

### 2.1 c302 — THE M1 WIN (connectome-constrained graded neural sim with Vm traces) ✅

- **Install:** `uv venv` (py3.12) → `uv pip install .` pulled **pyneuroml 1.3.25, cect 0.3.5, pylems
  0.6.9, wormneuroatlas 0.0.7.3, jNeuroML 0.14.0 (bundled jar)**. Clean. `jnml`/`pynml` on PATH.
  (Note: system `python3 -m venv` is broken on this box — `ensurepip` missing — so **use `uv venv`**.)
- **Generate (parameters_C = conductance-based / graded, the biologically-correct default for the
  mostly-non-spiking worm):**
  `c302 WormC parameters_C -cells '[AVBR,VD3,DB4]' -cellstostimulate '[AVBR]' -paramoverride '{unphysiological_offset_current:5pA}' -duration 400`
  → wrote `WormC.net.nml` (3 `GenericNeuronCell` populations, Boyle-Cohen Ca/K_fast/K_slow/leak
  conductances) + `LEMS_WormC.xml` in **1.3 s**.
- **Simulate:** `pynml LEMS_WormC.xml -nogui` → jNeuroML **40000 steps, 400 ms, dt 0.01 ms in 1.6 s**;
  wrote `WormC.dat` (30001×4) **+ a PNG** (`c302_out/c302_WormC_traces.png`).
- **Real propagation observed** (this is the key — not just an isolated cell):
  - **AVBR** (stimulated 5 pA): Vm → **+34 mV** regenerative event (span 84 mV).
  - **VD3** (glutamatergic *chemical* post-synaptic of AVBR): depolarizes to −31.5 mV (span 27 mV).
  - **DB4** (coupled to AVBR by *gap junction*): span 12 mV electrotonic.
  → the network transmits across **both** a chemical synapse and a gap junction, keyed to the real
  connectome.
- **Full scale, honestly measured:** `c302 FullC parameters_C -duration 50` generated the **full
  302-neuron** net (1.3 MB .nml). `pynml LEMS_FullC.xml -nogui` → **5000 steps / 50 ms in 61 s** of
  jLEMS compute, output `FullC.dat` = 5001×303 (time + 302 Vm). So the full graded connectome **runs**
  but is slow (~1.2 s compute per ms-sim) under the jNeuroML backend — for longer runs switch to the
  **NEURON** backend (`pynml … -neuron`, not benchmarked here) or a reduced-cell subnetwork.
- **Parameter honesty (verified in the generated LEMS header):** every biophysical parameter is tagged
  **`SRC: BlindGuess, certainty 0.1`** (e.g. `leak_erev=-50mV`, `ca_conc_decay_time=11.59ms`). This is
  the hands-on confirmation of D5's L2 claim: **c302 params are `[INFERRED]`/hand-tuned, not fit** — a
  mechanistic demonstrator, not a validated predictor.
- **Gotcha recorded:** CLI list/dict args take **bare** tokens (`[AVBR,VD3]`, `{k:v}`) — wrapping inner
  quotes (`["AVBR"]`, `{"k":"v"}`) makes c302 ingest literal quotes → **0 cells / empty traces** (hit
  this first, diagnosed, fixed).

### 2.2 cect — programmatic connectome incl. the wireless layer ✅ (Target-2 need, met)

`owmeta`/`pyopenworm` itself is **NOT installed** (c302 prints "owmeta not installed! Proceeding
anyway…" and falls back to the bundled `cect` spreadsheet reader). But **`cect` is the modern,
maintained replacement and fully covers the need**:

- `Cook2019HermReader.get_instance().read_data()` → **302 nodes, 5905 connections**, split
  **3709 `Generic_CS` (chemical) + 2196 `Generic_GJ` (gap junction)**, each identity-keyed
  (`pre_cell`,`post_cell`,`number`,`synclass`); `get_neuron_to_muscle_conns()` → neuron→muscle edges.
- `RipollSanchezShortRangeReader` → **302 cells, 31417 neuropeptide edges** — the **L3 "wireless"
  extrasynaptic layer is available programmatically today** (also `WormNeuroAtlasExtSynReader`,
  `RipollSanchezLongRangeReader`, `WitvlietDataReader` for developmental variability — all shipped).
- Verdict: **L1 (anatomy, chem+GJ) + L3 structure (neuropeptide) are a pip-install away and RUN.**

### 2.3 BAAIWorm — eworm neural RAN on CPU ✅ ; MetaWorm body is GPU-blocked ❌

- **eworm** = NEURON multicompartment model (realistic morphology; 23 C. elegans ion-channel `.mod`
  files: `unc2, egl19, shk1, shl1, slo1/2, kqt3, kcnl, irk…`). **No GPU refs in any eworm Python.**
- **Ran it (CPU):** fresh `uv venv` → `NEURON 9.0.2, torch 2.15.0+cpu, xlrd==1.2.0` (pin matters — see
  gotcha), `seaborn, pymp-pypi, networkx`. `nrnivmodl` **compiled all 23 mechanisms in 6.9 s** (under
  NEURON 9 despite the repo pinning 8.0.0). `python eworm/network/test.py` →
  - built a **136-cell detailed circuit** (full locomotion motor pool DA/DB/DD/VA/VB/VD + AS + command
    interneurons AVA/AVB/AVE/PVC) in 0.56 s,
  - **simulated 100 ms in 0.69 s**, and (verified separately from the cached circuit) output **real Vm
    traces**: 8 interneurons, Vm **−64 → +16 mV** (active depolarizations), shape (8, 200).
- **Gotcha:** `xlrd` **must be 1.2.0** (2.x dropped `.xlsx`; the adjacency matrix is `.xlsx`). Also
  needs `torch` (used only by the data-factory input generator), `pymp-pypi`, `seaborn`.
- **MetaWorm (body + 3-D env, the closed loop)** requires **Nvidia Optix 7.0.0 + CUDA 11.4 + a GPU**
  (ray-traced physics/visualization, C++/Boost build). **Blocked** on this CPU-only, no-grab-GPU box —
  not attempted (would rabbit-hole). So BAAIWorm gives a **detailed neural model that runs**, but **not
  closed-loop out of the box** here.

### 2.4 Sibernetic — documented hard blocker ❌ (a valid M1 negative)

- C++/**OpenCL** PCISPH soft-body + fluid; build needs `freeglut3-dev/libglew-dev` + an OpenCL SDK.
- **The blocker is runtime, not source:** the box's only OpenCL ICD is **`/etc/OpenCL/vendors/nvidia.icd`**
  (`libOpenCL.so` present via CUDA). There is **no CPU OpenCL runtime** (no POCL, no Intel). So
  Sibernetic's kernels can execute **only on the NVIDIA GPU**, which is **off-limits** by the campaign's
  CPU-only / don't-grab-GPUs rule. Installing POCL (CPU OpenCL) would be the unblock but is a native-build
  rabbit-hole and outside M1 scope. **Not built; blocker reproduced and documented.** (Prefer
  RoyalSociety2018 for the body layer — see §2.5.)

### 2.5 Izquierdo & Beer 2018 (RoyalSociety2018) — closed-loop body RAN ✅ (director add-on)

- Self-contained **pure C++** (no OpenCL, no GPU, no deps beyond `g++`/pthread). Files map 1:1 to the
  6 capabilities: `NervousSystem`, `Muscles`, **`StretchReceptor` (sensory feedback)**, `WormBody`
  (soft-body neuromechanics), `Worm`, `TSearch` (evolutionary search).
- **Built** with `make` in **3.9 s** (one harmless C++17 `register` warning). `./main` with the default
  `#define EVOLVE`:
  - ran the **full neuromechanical forward-locomotion evaluation** (ventral-cord motor connectome
    DB/VB/DD/VD + head, embedded in a physical body with stretch-receptor proprioceptive feedback),
  - in an **80 s time-box completed ~6 generations** (pop 96, each individual a 50 s sim), writing
    `fitness.dat`: best distance-traveled **0.0072 → 0.031 m**, already **above the 0.011 m speed
    target by gen 3** — i.e. **individuals that actually crawl forward**.
- **Integration note:** this is the **recipe c302 lacks** — connectome → *working* body movement with
  sensory feedback, carrying an evolved parameter ensemble (search over the unknown physiology under a
  kinematics objective). Runner-up body model per the director: **Boyle/Berri/Cohen 2012** (+ its
  viscosity-sweep validation protocol) — not evaluated this pass (flagged, not fabricated).
- **Caveat:** it embeds its **own** reduced ventral-cord motor model, **not** c302/cect weights — the
  nervous-system parameters are evolved, not taken from the measured connectome. Coupling it to a
  cect-derived connectome / c302 dynamics is the A2 integration work, not free.

---

## 3. What RUNS today vs what's BLOCKED (per the 6 required capabilities)

| Required capability | RUNS today with… | Status |
|---|---|---|
| Identified neurons | `cect` Cook2019 (302, NeuroPAL-keyed) | ✅ RUNS |
| Chemical + electrical connectivity | `cect` (3709 CS + 2196 GJ) | ✅ RUNS |
| Graded-potential dynamics | **c302** `parameters_C` (Boyle-Cohen conductance, Vm traces) | ✅ RUNS |
| Neuron → muscle | `cect` neuron→muscle edges; c302 `-Muscles`/`c302_Muscles`; RoyalSoc muscles | ✅ RUNS (structure + NMJ) |
| Body movement | **RoyalSociety2018** (crawls, CPU) ; BAAIWorm MetaWorm (GPU-blocked); Sibernetic (GPU-blocked) | ✅ RUNS (RoyalSoc) |
| Sensory feedback | **RoyalSociety2018** `StretchReceptor` (proprioception, closed loop) | ✅ RUNS |

**Every one of the 6 capabilities has at least one component that RAN on this CPU box.** The two
physics-heavy body sims (BAAIWorm MetaWorm, Sibernetic) are GPU-blocked, but the body/sensory
capability is nonetheless satisfied by RoyalSociety2018, which is lighter and ran cleanly.

---

## 4. Recommendation for A2 — smallest practical combo that RUNS today

**Primary A2 foundation (all parts verified running on this box):**

1. **L1 anatomy + L3 wireless structure = `cect`** (MIT, pip). Programmatic identity-keyed chem+GJ
   (Cook2019) and neuropeptide (RipollSanchez) matrices. *Verified: 302 / 3709 / 2196 / 31417.*
2. **L2 graded dynamics + L1→L2 scaffold = `c302` parameters_C** (MIT, pip, jNeuroML). *Verified: Vm
   traces with chem+GJ propagation; full-302 net also sims (slow on jLEMS — use the NEURON backend or a
   subnetwork for long runs).* This is the **M1 anchor.**
3. **L5 body + sensory closed loop = `RoyalSociety2018`** (C++, `g++` only — no GPU). *Verified:
   evolves forward crawling with stretch-receptor feedback.* **Choose this over Sibernetic/MetaWorm for
   the body layer** precisely because it needs no GPU and ran out of the box.
4. *Optional richer neural dynamics* = **BAAIWorm/eworm** (Apache-2.0, NEURON, CPU). *Verified: 136-cell
   detailed multicompartment Vm traces.* Heavier (NEURON mechanism build, pinned deps) → use only if
   multicompartment/realistic-channel detail is needed beyond c302's single-compartment graded cells.

**Explicitly NOT in the A2 critical path (blocked here):** Sibernetic and BAAIWorm-MetaWorm (both need
the off-limits GPU). Keep them as "future, if a CPU OpenCL runtime (POCL) or a sanctioned GPU is
provisioned."

**Minimal closed-loop prototype (A3) wiring — the honest smallest loop that could run today:**

```
cect (connectome: chem+GJ, identity-keyed)
   └─> c302 parameters_C  ──(graded Vm of motor neurons DB/VB/DD/VD)──┐
                                                                      │  NMJ / muscle drive
   RoyalSociety2018 WormBody + Muscles  <───────────────────────────┘
        │  (soft-body neuromechanics -> posture/curvature)
        └─> StretchReceptor  ──(proprioceptive feedback)──> back into the neural drive
```

- **The one real integration cost:** RoyalSociety2018 runs its *own* evolved ventral-cord model; c302/
  cect carry the *measured connectome*. A3 must build the **adapter** that drives RoyalSoc's muscles
  from c302 motor-neuron Vm (NMJ map) and feeds stretch-receptor state back as c302 input — i.e. a
  Python/C++ bridge at the L2↔L5 interface (exactly D5's "L5 ⟷ L2/L6" contract). Both endpoints RUN;
  the bridge is the new code.
- **Alternative all-in-one:** BAAIWorm already *is* this loop (eworm↔MetaWorm) — but its loop is
  **GPU-blocked** on MetaWorm, so it is **not** the shortest runnable path on this box.

---

## 5. Honest limits / not-done-this-pass

- **owmeta/pyopenworm** not installed/tested directly — `cect` covered the connectome need; a dedicated
  owmeta pull was not attempted (cect is the maintained path; flagged, not fabricated).
- **c302 full-302 sim** only run for 50 ms (61 s compute); **not** a long behavioral run, and **not**
  benchmarked on the NEURON backend (which should be much faster) — noted as the next speed step.
- **BAAIWorm MetaWorm / Sibernetic** not built (GPU blockers) — documented, not rabbit-holed, per time
  discipline.
- **RoyalSociety2018** run from **random** genotypes (no evolved `best.gen.dat` ships), so the observed
  crawl is early-evolution, not the paper's optimum; a full evolve to the paper's gait was **not** run
  (would be hours). Boyle 2012 runner-up body model **not** evaluated.
- All biophysics in c302/eworm remain **`[INFERRED]`/hand-tuned** (verified in c302's LEMS header) —
  these are **mechanistic demonstrators, not validated predictors** of held-out neural responses
  (consistent with D5 §2 L2/L5 and the CELEGANS01/02 negatives). Nothing here changes OBRI's standing
  honesty boundary: **a running sim ≠ a reconstructed worm.**

## 6. Provenance footer

All five repos cloned to `experiments/EXP-WORM/external/` (gitignored, uncommitted; `git check-ignore`
confirmed). Two uv venvs (`venv-c302` 912 MB, `venv-eworm` 1.2 GB) + sim outputs likewise ignored.
Every "RUNS" above corresponds to a command actually executed this session with the quoted output.
Disk used by clones+venvs ≈ 3.6 GB (of 3.9 TB free). **M1: MET** (c302 ✅, and 3 more targets ✅).

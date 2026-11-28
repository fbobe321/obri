# EXP-WORM A3 — Minimal Complete Closed Loop (MEASURED connectome → body → sensory → back)

**Campaign:** P0 Digital Worm · Track A3 → milestone **M3** (closed-loop embodiment).
**Date:** 2026-11-23 · **Author:** OBRI engineering agent (hands-on, actual-run).
**Box:** Linux 6.8, Python 3.12, CPU-only (no GPU grabbed). Loop runs under the verified A1
`venv-eworm` (torch 2.15.0+cpu); the one-off connectome/NMJ export runs under `venv-c302` (cect).
**Committed artifacts:** the code under `closedloop/` + this `.md`. **Clones/venvs/sim-data/outputs are
gitignored and UNCOMMITTED** (`external/`, `data/`). Nothing below is claimed to "run" that was not
actually executed this session with the quoted output.

> **BOTTOM LINE — M3 IS MET.** The loop RUNS end-to-end and the loop CLOSES: the **measured Cook-2019
> connectome** (NOT RoyalSoc's evolved CPG) drives body-wall muscles through the **measured NMJ map**,
> the body physically MOVES under that drive, and the resulting **body curvature re-enters the same
> connectome** as proprioceptive current — proven numerically, not just structurally. **M4 is NOT
> claimed:** under the default **[INFERRED]/BlindGuess** parameters the connectome does **not** produce
> coordinated forward crawling. It drives the muscles into **near-saturated co-contraction → high-
> spatial-frequency body buckling** (no propagating wave), robustly across a 3×3 drive sweep. That is
> the expected, valuable negative that motivates parameter inference (Track B / C-GPU).

---

## 1. Architecture (what is wired to what)

```
 environment ──tonic drive──> command interneurons AVBL/AVBR
      ▲                                   │
      │                         ┌─────────▼──────────────────────────────┐
      │                         │  NERVOUS SYSTEM  (closedloop/connectome_ns.py)
      │                         │  graded-potential membrane model on the
      │                         │  MEASURED Cook-2019 connectome: N=302,
      │                         │  3709 chemical + 2196 gap edges, GABA sign-split.
      │                         │  Exponential-Euler, fixed dt, seeded, tensor-shaped.
      │                         └─────────┬──────────────────────────────┘
      │                    motor-neuron graded output a=σ((V-Vth)/kw)  (B,302)
      │                                   │
      │                 ┌─────────────────▼─────────────────┐
      │                 │ NMJ BRIDGE (closedloop/bridge.py)  │  MEASURED neuron→muscle map
      │                 │ A_D=(a·nmj_dorsal)/Σ, A_V=(a·nmj_ventral)/Σ   (cect read_muscle_data)
      │                 └─────────────────┬─────────────────┘  body-wall muscles MD*/MV*, 24 rows
      │                                   │  dorsal/ventral activation per segment (B,24)∈[0,1]
      │                 ┌─────────────────▼─────────────────┐
      │                 │ BODY (closedloop/body.py)         │  minimal neuromechanical body:
      │                 │ 24-segment viscoelastic rod,      │  autograd elastic+bending forces,
      │                 │ muscle-commanded curvature,       │  overdamped ANISOTROPIC drag
      │                 │ resistive-force thrust (C⊥/C∥=40) │  (it physically moves)
      │                 └─────────────────┬─────────────────┘
      │             body curvature / stretch read-out (B,23)
      │                 ┌─────────────────▼─────────────────┐
      └─────────────────┤ PROPRIOCEPTIVE BRIDGE (bridge.py) │  curvature → external current
   NEW sensory          │ DB(+)/VB(−) AP-tiled + DVA(mean)  │  into MEASURED proprioceptive cells
   observation          └───────────────────────────────────┘  (Iext port of the NS)
```

**Biological-grounding requirement (load-bearing) — satisfied.** The controller in the loop is the
**measured cect/c302 connectome** (Cook 2019 chemical + gap matrices, loaded via the committed
`EXP-CELEGANS01/celegans_connectome.load_cook`, identical ordering to the C-GPU track), **not**
RoyalSociety2018's evolved ventral-cord CPG. Replacing the evolved controller with the measured
connectome is exactly the point of the experiment, and that is what runs.

**Deliberately swappable interfaces** (so richer models drop in without touching the loop):
- **NS** — `ConnectomeNS` exposes a tensor-shaped, seedable, checkpointable state `V:(B,N)`, an
  `Iext` input port, and an `activations()` read-out. It uses the **same dynamics and the same
  `chem[pre,post] / gap / sign` tensors** as the C-GPU batched runner (`gpu/worm_batch_sim.py`), so a
  **fitted / batched parameter set from Track B drops in unchanged** (coordination point, not a block).
- **Body** — `WormBody` exposes `set_muscle_activation → step → curvature()/stretch()/com()`; a
  Boyle-2012 or RoyalSoc port would expose the same contract.
- **Bridges** — the NMJ map and the proprioceptive map are explicit data structures.

---

## 2. The bridge (the new code)

### 2.1 Motor: connectome → muscle, via the MEASURED NMJ map
- Source: `cect` `Cook2019HermReader.read_muscle_data()` → chemical (`Generic_CS`) edges onto body-wall
  muscles `MDL/MDR/MVL/MVR 01..24`. Exported to `data/loop_data.npz` by `closedloop/export_loop_data.py`
  (the only cect-dependent step). **956 chemical NMJ edges kept; 81 neurons innervate dorsal muscles,
  104 innervate ventral.** L+R quadrants are summed into a planar dorsal/ventral × 24-row layout;
  muscle row *r* drives body segment *r*.
- Drive: per-muscle activation is the **NMJ-weighted mean of presynaptic graded activations**,
  `A_D = (a·nmj_dorsal)/Σnmj_dorsal`, bounded in [0,1]. No trajectory is hard-coded — muscle activation
  is a pure function of the connectome's motor output.

### 2.2 Proprioceptive: body curvature → sensory current back into the connectome
- C. elegans proprioception is carried by the **B-type motor neurons (DB/VB)** (stretch-sensitive
  processes, Wen et al. 2012) and the **stretch-receptor interneuron DVA** (Li et al. 2006). We tile
  **DB1–7 (dorsal-sensing, +)** and **VB1–11 (ventral-sensing, −)** along the body by index, inject the
  **local segment curvature** as external current, and inject **whole-body mean curvature into DVA**.
- The gain is a nominal **[INFERRED]** constant. The neuron→segment tiling is an anterior-posterior
  assignment of the measured proprioceptive cell classes, **not** a measured synapse-level stretch map —
  stated plainly, and swappable.

### 2.3 Environment entry
- `env_cells` (default **AVBL/AVBR**, the canonical forward-command interneurons) receive a constant
  tonic current = the "environment / go-forward context" input. Swappable for a chemosensory gradient.

---

## 3. What actually runs

One-off (cect, `venv-c302`):
```
python closedloop/export_loop_data.py
# -> N=302 chem=3709 gap=2196 GABA=26 ; NMJ chem edges=956 (dorsal 81 / ventral 104 neurons)
# -> data/loop_data.npz   (gitignored)
```
The loop (torch, `venv-eworm`):
```
python closedloop/run_closed_loop.py --duration 50 --dt 0.02 --out ../data/loop_run_seed0.json
```
Runs clean on CPU. **Speed: ~800 integration steps/s, ~16× faster than the sim's own normalized time**
(50 time-units in ~3.1 s wall; N=302 NS + 24-segment body, exponential-Euler NS + autograd body forces).
Deterministic: two identical invocations give byte-identical closure/displacement numbers. Checkpointing
verified (saves NS `V:(1,302)` + body `p:(1,25,2)` at a chosen step).

**Integrator note (engineering):** the first run with explicit Heun at dt=0.01 went **NaN** — the
conductance-based model is stiff (hub neurons have large total conductance). Switched the NS to
**exponential-Euler** (freezes conductances over the step, integrates the leaky ODE exactly) → stable,
bounded between reversal potentials, and allows dt=0.02. This is a numerical fix, not parameter tuning.

---

## 4. Evidence the loop CLOSES (the signal chain, with numbers)

**(A) The signal chain, one snapshot** (`loop_run_seed0.json`, t=25.2, default params):

| stage | quantity | value |
|---|---|---|
| 1. NS motor output | Vm of DB1,DB4,VB3,VB6,DD2,VD5 (normalized) | 28.6, 29.0, 20.8, 22.5, 29.9, 29.9 |
| 2. NMJ → muscle | mean dorsal / ventral activation A_D / A_V | **0.993 / 0.987** |
| 3. muscle → body pose | curvature profile rms / min / max (rad/node) | 1.98 / −2.65 / +2.99 |
| 4. pose → sensory | proprioceptive current into DB1,DB2,DB3,VB1,VB2,VB3,DVA | −0.76, −0.06, −5.45, +0.76, −0.32, +0.06, −0.33 |

Stage 4 is computed **from** the stage-3 body curvature and is added to `Iext` on the **next** NS step —
so the body's state re-enters the same nervous system. The chain is neural output → muscle → body pose →
sensory input → back into the NS.

**(B) Closure proof (information actually re-enters, not just code structure).** The runner carries a
parallel, **identically-seeded OPEN-loop** copy of the NS that gets the **same environment drive but no
proprioception**. Their membrane states **diverge**: late-time `‖V_closed − V_open‖ = 1.16` (seed 0,
duration 50). Divergence is **> 0 iff prop_gain > 0** — with the feedback gain set to 0 the two
trajectories stay identical (`closed=False`), confirming the metric detects **genuine information flow
from body to brain**, not a trivially-always-true structural claim. **This is the M3 criterion met.**

---

## 5. Honest baseline behaviour (default [INFERRED] params)

**The connectome does NOT crawl.** With the nominal BlindGuess priors it drives nearly all motor neurons
toward saturation, so **both** dorsal and ventral muscles co-contract near-maximally
(A_D≈A_V≈0.99 above), and the body **buckles into a high-spatial-frequency fold pattern** rather than an
alternating traveling wave:

- **~8 body "waves"** of curvature sign-change (a real crawl carries ~1–1.5), curvature rms ≈ **2.0 rad**
  (extreme folding), and **traveling-wave consistency ≈ 0** (no propagating phase — the pattern does not
  travel head-to-tail).
- There **is** net displacement (seed 0, dur 50: ~16 body-lengths of incoherent drift) because anisotropic
  drag converts *any* thrashing into some net translation — **this is a physics artifact, NOT crawling.**
  The traveling-wave and curvature metrics are what separate "moved" from "crawled"; by those, it did not
  crawl.

**Robustness of the negative (not an artifact of one cranked setting).** A 3×3 sweep over
`env_amp ∈ {0,2,6}` × `prop_gain ∈ {0,2,4}` gives the **same verdict in every cell**: pattern =
"buckling / high-spatial-frequency thrash", 6.5–8.3 body waves, traveling-wave consistency ≈ 0.0–0.06,
modest net displacement. No setting yields a coordinated wave. **No neural parameters were tuned to chase
locomotion** — only body spring/drag constants and the coupling gains were set, and the body was
independently verified (below) to be mechanically capable of locomotion, so the failure is attributable to
the **untuned connectome dynamics**, which is the intended finding.

**Body sanity check (the physics substrate is not the bottleneck).** Driven by an *imposed* sinusoidal
traveling muscle wave (bypassing the connectome), the same body produces clean net translation that
**reverses with wave direction** (−0.092 vs +0.088 body-displacement) and **scales with amplitude**
(gain 0.6→1.2 gives −0.092→−0.37), i.e. genuine resistive-force locomotion, numerically stable (max strain
0.2%). So the body *can* crawl given a coordinated wave; the measured connectome under [INFERRED] params
simply does not supply one.

---

## 6. M3 vs M4 — stated plainly

- **M3 (loop closes) — MET.** Measured connectome → measured NMJ → moving body → proprioceptive feedback →
  same connectome, deterministic, checkpointable, with a numerical proof that the sensory signal re-enters.
- **M4 (biological behaviour) — NOT claimed, NOT achieved.** No coordinated crawl; the [INFERRED] params
  give buckling. A running loop ≠ a reconstructed worm. This is consistent with A1's parameter-honesty
  finding (c302 `SRC: BlindGuess, certainty 0.1`) and OBRI's standing honesty boundary.

---

## 7. Recommended first parameter-inference target (the gated next step)

The failure mode is **specific and diagnostic**: motor-neuron **saturation / dorsoventral co-contraction**
with no traveling wave. The highest-value first inference target is therefore the **small set of
dynamics parameters that govern excitability and the dorsoventral alternation**, fit to a **locomotion /
kinematics objective** (NOT to held-out neural recordings, which stay locked for M5):

1. **Graded-release threshold `Vth` and slope `kw`, and leak `Gl`** (set the operating point so motor
   neurons are not pinned at saturation) — the most likely single fix for the co-contraction.
2. **`gsyn` / `ggap` balance** and the **GABAergic (DD/VD) inhibitory gain** — the D-class cross-inhibition
   is what should enforce dorsoventral *alternation*; strengthening it is the candidate mechanism for
   turning buckling into an alternating wave.
3. **Proprioceptive feedback gain + AP phase** — Boyle-2012 shows proprioception can *sustain* the wave;
   fit this jointly.

This is a low-dimensional fit (≈4–8 parameters) over a differentiable/kinematic objective — exactly the
**GPU-batched parameter-inference** unit the C-GPU track is built for (shared connectome, per-element
params, the identical dynamics in `connectome_ns.py` ↔ `gpu/worm_batch_sim.py`). It is **gated** (Track B /
C-GPU), and must be fit to locomotion kinematics, never to the locked neural eval (M5).

---

## 8. Files (committed) & provenance

Committed code: `closedloop/export_loop_data.py` (cect → npz), `closedloop/connectome_ns.py` (graded NS),
`closedloop/body.py` (neuromechanical body), `closedloop/bridge.py` (NMJ + proprioceptive bridges),
`closedloop/run_closed_loop.py` (the loop). **Gitignored/uncommitted:** `data/loop_data.npz` (exported
connectome+NMJ), `data/loop_run_*.json` (traces), checkpoints, and the `external/` clones/venvs.
Every number above corresponds to a command actually executed this session.

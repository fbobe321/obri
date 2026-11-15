# SYNTH-EPG3 — Path integration: the connectome ring attractor where it *should* matter

**Evidence label:** `synthetic_validation` / in-silico. **NOT a biological claim.** Connectome-only;
no external functional data. Frozen SYNTH-EPG / EPG2 / NEWDATA01-02 files reused read-only.

## Why this experiment exists

The EPG arc converged on a **cue-tracking negative**. On CUE-TRACKING tasks (NEWDATA02 real data;
SYNTH-EPG / EPG2 in silico) the EPG bump just follows the instantaneous visual cue, so **no
connectome routing out-predicts a generic low-pass of the cue** — the cue *is* the answer. SYNTH-EPG2
named the one untested regime where a ring attractor *should* earn its keep: **PATH INTEGRATION** —
maintaining heading when the target **diverges** from the instantaneous cue (darkness / self-motion),
where there is no cue to smooth. EXP-SYNTH-EPG3 builds that regime in silico and asks the
bias-resistant question with the load-bearing null that the whole arc has been missing.

## The task (circularity firewall)

- **True heading** `h(t) = wrap(∑ ω(s)·dt)` is a pure **integral of synthetic self-motion** ω(t),
  defined with **no reference to the connectome** or to any model under test. It is the
  connectome-independent ground truth the EPG bump must track.
- The **visual cue** `c(t) = h(t) + sensory noise` is present only in **light** epochs; during
  **darkness** it is absent (NaN). So the target **diverges** from the instantaneous cue — a
  cue-smoother *must* fail in darkness.
- The **self-motion observation** `ω_obs(t) = ω(t) + proprioceptive noise` is available **always**
  (the efference/proprioceptive signal PEN neurons integrate). It is the only signal carrying heading
  in darkness.

Models are registered (sign, offset) on **light** frames and scored on **darkness** frames (the frozen
arc's register-on-cue-rich / score-on-cue-poor protocol). Held-out = leave-one-trajectory-out for all
free params; bootstrap over 8 synthetic trajectories.

## Models

| model | what it is | free scalars (held-out) |
|---|---|---|
| **connectome ring attractor** | phase reduction of the ring attractor carrying the **FlyWire PEN heading-dependent velocity gain** `g_conn(ψ)` | `c_vel`, `kappa_cue` |
| **generic leaky integrator** (load-bearing null) | *identical update*, **uniform** velocity gain (no wiring) | `g_vel`, `kappa_cue` |
| raw cue / low-pass cue | cue only, hold last value in darkness | (lp) `tau` |
| drive-blind | constant | — |
| scrambled connectome | `g_conn(ψ)` **permuted** around the ring (specific-layout null) | `c_vel`, `kappa_cue` |

The connectome and generic integrators are **the same code** (`pi_models.generic_integrator`
delegates to `connectome_integrator` with a flat gain); the *only* difference is whether the
velocity gain is the FlyWire `g_conn(ψ)` or uniform. This isolates exactly one thing: **does the
specific wiring's heading-gain shape help?**

### Where the connectome velocity gain comes from (and why a phase reduction)

The PEN (P-EN) neurons are the connectome's angular-velocity integration hardware
(`EPG→PEN→EPG`, split by left/right side). Extracted read-only from the same FlyWire signed matrix,
the raw left/right PEN output shift is **+5°/−6°** — a real L/R asymmetry. The full-population
attractor was probed directly: the frozen `Chat` coupling **is** a clean ring operator (maps a bump
to a sharp output at the same phase, resultant **0.99**), but at the frozen operating point it
sustains only a **broad** bump, and the raw per-PEN drive is dominated by incoherent per-neuron
structure the attractor discards. The quantity the attractor *actually* integrates is the
**tangential (rotation) component** of the PEN drive — the standard neural-field phase reduction
`dψ/dscale = Σ driveᵢ·sin(φᵢ−ψ)/R`. Measuring *that* (connectome-intrinsic, **metric-free** — no
task, no baseline, no MAE, so it cannot be fit-to-win, parallel to SYNTH-EPG2's channel-distortion
floor) gives the clean result below. The phase reduction grants the connectome its **best shot**: it
is not crippled by the separate, documented bump-sharpening limit.

**`g_conn(ψ)` is a coherent integrator with a heading-dependent gain** (robust across FlyWire
reliability thresholds):

| threshold | coherent-sign fraction | gain std/mean | gain range (mean=1) |
|---|---|---|---|
| thr 0 | 1.00 | 0.63 | [0.04, 1.79] |
| thr 3 | 1.00 | 0.62 | [0.04, 1.75] |
| thr 5 | 1.00 | 0.64 | [0.00, 1.82] |
| thr 8 | 0.89 | 0.81 | [−0.30, 2.08] |

Coherent-sign ≈ 1.0 ⇒ the wiring **rotates the bump the correct direction at every heading** — it is
a genuine integrator. But the gain varies **~0.04× to ~1.8×** around the ring (std/mean ≈ 0.64), and
this **does not wash out with reliability thresholding** (it worsens at high thresholds). That
heading-dependent gain is the specific-wiring signature a generic uniform integrator does not have.

## Results (darkness MAE, deg; chance = 90; 8 trajectories, bootstrap CI95)

| model | darkness | deep darkness | light | all |
|---|---|---|---|---|
| **connectome ring attractor** | **44.6** [36.8, 53.0] | 48.9 | 4.3 | 35.0 |
| **generic leaky integrator** | **4.6** [4.1, 5.1] | 4.9 | 1.9 | 4.0 |
| scrambled connectome | 25.0 | 27.0 | 3.6 | 20.0 |
| low-pass cue | 69.4 | 75.7 | 4.2 | 54.0 |
| raw cue | 69.0 | 74.7 | 4.7 | 53.8 |
| drive-blind | 80.8 | 80.7 | 71.3 | 78.5 |

**(i) Connectome vs cue baselines in darkness — YES, it beats them.**
raw−connectome = **+24.3°** CI[15.0, 34.6]; lowpass−connectome = **+24.8°** CI[15.3, 35.3].
With no cue to smooth, the cue baselines collapse toward chance (~69-81°); the connectome integrates
self-motion and stays at ~45°. **This is the first regime in the entire EPG arc where the
ring-attractor computation beats cue-tracking.** Integration matters here, exactly as SYNTH-EPG2
predicted.

**(ii) Connectome vs the GENERIC integrator (load-bearing) — NO. Generic wins decisively.**
generic−connectome = **−40.0°** CI[−48.6, −32.3]; i.e. connectome−generic = **+40.0°** CI[32.3, 48.6]
(deep darkness: +44°; overall: +31°; even in light the generic edges it, +2.3°). The FlyWire PEN
wiring integrates **coherently** (correct direction everywhere) but its **heading-dependent gain
distorts the integral**, and no single calibration `c_vel` can flatten a gain that swings 45× around
the ring (the connectome's selected config, `c_vel=0.75, kappa_cue=8.0`, leans on maximal
cue-re-anchoring and a reduced velocity gain — and still cannot compensate).

**Specific layout is even worse than a shuffle of its own gains.** The scrambled-connectome null
(same gain multiset, randomly re-placed around the ring) scores **25°** — *better* than the real
**44.6°**. The real FlyWire arrangement has spatially *correlated* low-gain regions (sustained
under-integration over a heading sector); permuting decorrelates them. So the specific wiring not
only fails to beat the generic class, its specific *layout* underperforms a random rearrangement of
its own gains.

**Cue-conflict (secondary).** With lying cues in some light epochs, darkness MAE: connectome 50.9,
generic 21.7 (generic−connectome −29.2° CI[−34.8, −23.5]). Both integrators are pulled by the false
cue on re-anchor, but the ordering is unchanged: generic ≫ connectome.

## Verdict

In the path-integration regime (target diverges from the cue):

1. **The connectome ring attractor beats the cue baselines in darkness** — the first connectome-value
   regime in the arc; the ring-attractor *computation* (integrate self-motion) genuinely matters when
   the cue is gone.
2. **It does NOT beat a generic leaky integrator — it loses to it, decisively.** The specific FlyWire
   PEN wiring confers **no path-integration advantage**; its heading-dependent gain even **adds
   geometric distortion** a uniform integrator avoids. **The value is the integrator ARCHITECTURE
   CLASS (any ring attractor integrates), not the specific FlyWire wiring.**

This converges with the arc-wide honest conclusion: across cue-tracking (NEWDATA02 / SYNTH-EPG /
EPG2) *and* now path integration, **no result requires the specific connectome wiring** — a generic
computation of the matched class (low-pass for cue-tracking; uniform integrator for path integration)
equals or beats it. What the connectome supplies is the *class* of computation, not a wiring-specific
edge.

## Honesty / circularity flags

- **True heading is connectome-independent** (a pure ω integral); the connectome has to *discover* the
  right velocity gain from its wiring + one granted calibration. No circularity.
- **Matched free params:** the generic null gets the same input ω_obs, the same cue, and the same
  number of free scalars, selected the same held-out way. The connectome's heading-gain **shape** is a
  metric-free extraction, **not fit to the task**.
- **Best shot given, result preserved either way:** the connectome was tested via the phase reduction
  (its cleanest integrator form) and across reliability thresholds; the negative is robust, not an
  artifact of a crippled mechanism. A connectome *win* would have been reported just as readily.
- **Documented limitation:** at the frozen operating point the full population attractor sustains only
  a broad (not sharp) bump; the heading-gain non-uniformity may partly reflect the non-uniform EPG
  ring embedding. Both are genuine properties of the extraction the whole arc uses; neither rescues a
  specific-wiring advantage.

## Files (EXP-SYNTH-EPG3)

- `path_integration_task.py` — synthetic self-motion trajectory + light/dark schedule (connectome-independent target).
- `pi_models.py` — connectome `g_conn(ψ)` extraction + phase-reduced integrator; generic integrator (uniform-gain twin); cue baselines; scrambled-gain null.
- `run_pi.py` — held-out + bootstrap runner; writes `results.json`.
- `../../tests/test_synth_epg3.py` — circularity-firewall + coherent-but-nonuniform-gain guards.

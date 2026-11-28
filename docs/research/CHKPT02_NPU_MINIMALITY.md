# The minimal per-neuron (NPU) checkpoint from the HUM10 identifiability map (EXP-CHKPT02)

**Project:** OBRI Biological Checkpoint Project (`docs/CHECKPOINT_PROJECT.md`) —
milestone **C4** (per-unit NPU minimality) and the **C5** bridge (biological-measurement
spec). · **Status:** verified, bounded (fast) configuration ·
**Artifact:** `experiments/EXP-CHKPT02/result_chkpt02.json` ·
**Script:** `experiments/EXP-CHKPT02/exp_chkpt02_npu_minimality.py` ·
**Tests:** `tests/test_chkpt02.py`

> **Evidence level — read this first.** This is **synthetic / in-silico**: the
> identifiability of a **MODELED** neuron's checkpoint (an AdEx fit), **NOT** biological
> validity, **NOT** recovery of the cell's true biophysics, and **NO mind-uploading
> claim**. The "neuron" is the AdEx NPU (EXP-N01/N02, EXP-HUM10) fit to real human
> patch-seq (DANDI 000023); the committed EXP-HUM10 fit is reused **read-only** as the
> full checkpoint (verified to reproduce its stored cost, 112.6 ≈ 112.5). The primary
> readout is held-out I/O of the ablated NPU **vs its own full-checkpoint output** (pure
> checkpoint sufficiency); held-out-vs-biology is a secondary generalisation check.
> **n = 4 cells** (the same HUM10 cells; small). **No human→fly transfer.**

## 1. Question and hypothesis

What is the **minimal per-neuron checkpoint** — which parameters + state, at what
precision — needed to reconstruct a single neuron's input/output behaviour on **held-out
inputs** (here: held-out long-square current steps, the same interleaved split as HUM10)?

The NPU's full checkpoint is
`{passive core gL,C,EL}` (measured from subthreshold, fixed) `+ {vth, vreset, DeltaT,
a, b, tau_w}` (the 6 AdEx params) `+ state {V, w}`.

**Hypothesis (from HUM10 + NI04):** a minimal checkpoint needs only the **identifiable**
parameters (`vth, DeltaT`) + the state that affects held-out I/O; the **degenerate**
parameters (`a, b, tau_w, vreset`), which by definition do not change held-out behaviour,
need not be stored.

## 2. Method (baseline-disciplined)

Reconstruction uses **no-refit checkpoint semantics**: a checkpoint stores values and is
replayed; there is **no training data at restore time** (that is the point of a
checkpoint), so a dropped parameter is replaced by a default/coarse value, **not**
re-fit. All metrics aggregate **worst-case over the held-out sweeps on which the full
checkpoint actually fires** (a silent held-out sweep cannot probe a spike-shaping
parameter, and two empty spike-trains score Γ=1 trivially).

- **Round-trip (C1).** Reconstruct the full checkpoint in a fresh NPU; held-out I/O vs
  the biological trace.
- **Per-param random-reinit** (baseline discipline): draw one param uniformly in its
  physiological bounds, keep the rest; does held-out I/O vs full survive?
- **Precision frontier:** quantise each param; smallest #bits over its physiological
  range that still reproduces held-out I/O (Γ≥0.95 vs full, count-error 0).
- **Mechanism-group drop:** adaptation off (`a=b=0`), vs full and vs biology (ties to
  HUM10 §5 LIF-vs-AdEx).
- **Charge-degenerate pair:** quantise `b` and `tau_w` to ~3 bits each (the `b×tau_w`
  ridge) — does I/O survive?
- **Population default (C5):** replace a param by the across-cell canonical value
  (`vth, vreset` applied **EL-relative**) — does I/O survive? (→ must it be measured
  *per-neuron*?). The canonical default must **beat** random-reinit (paired).
- **State:** mid-trajectory restore of `{V, w}` vs dropping the fast state V,
  the slow state w, or both (rest-start re-equilibration).

## 3. Headline result — the identifiability split is a PRECISION ALLOCATION, not a drop list

The naive hypothesis — "**drop** the HUM10-degenerate params from the checkpoint" — is
**false under no-refit checkpoint semantics**, and this is a **preserved negative**:
dropping the adaptation mechanism (`a=b=0`) **breaks** held-out I/O in **every** cell
(worst held-out count-error vs full = **6, 33, 30, 8**), and even zeroing `a` alone
breaks it. The HUM10 degeneracy is a **joint-refit** property (parameters trade off while
*re-minimising the cost*); it does **not** license deleting a parameter from a checkpoint
that is reconstructed **without** data to let the others compensate.

What the identifiability split **does** determine is **how many bits each knob needs**
(median over cells, over each param's physiological range):

| Param | HUM10 verdict | Precision (median bits) | Pop-default I/O survives | Role in minimal checkpoint |
|-------|---------------|-------------------------|--------------------------|----------------------------|
| `vth` | **identifiable** | **10** (10–16) | 0/4 | indispensable, **high precision**; measure per-neuron |
| `DeltaT` | **identifiable** | **8** (6–16) | 0/4 | indispensable, high precision; measure per-neuron |
| `vreset` | degenerate | **1** (1 in all 4 cells) | **3/4** | **near-free** (1 bit); a canonical EL-relative value suffices |
| `a` (sub-adapt) | degenerate (weakest) | 8 | 0/4 | contributes little (group/`a`-drop still shift I/O w/o refit) |
| `b` (spike-adapt) | degenerate | 9 | 0/4 | **charge-degenerate pair** with `tau_w` → compresses to ~3 bits |
| `tau_w` | degenerate | 8 | 0/4 | charge-degenerate pair with `b` → compresses to ~3 bits |

The HUM10 identifiable/degenerate map thus becomes a **bit-allocation rule**: spend most
bits on the spike-generating params `vth, DeltaT`; spend **~1 bit on `vreset`** (its
held-out I/O is essentially flat — the clearest "degenerate ⇒ cheap" result, 1 bit in all
4 cells); and store the adaptation machinery as a **coarse identified combination**, not
as independent high-precision params.

**The charge-degenerate pair compresses.** Where adaptation is needed, quantising
`b` and `tau_w` to **3 bits each (6 bits)** recovers held-out I/O well in 2/4 cells
(worst count-error 2 and 1 for cells 676839274, 685740095) and partially in the other two
(error 4) — i.e. the degenerate `b×tau_w` direction carries little information, so the
pair needs far fewer than its ~17 individual bits.

**Round-trip (C1).** The full checkpoint reproduces HUM10's held-out AdEx numbers (median
count-error 0.5 / 1.0 / 13 / 1.0; the high-error cell 685740095 is HUM10's high-fit-cost
cell — its reconstruction is honestly poor, not hidden).

## 4. State — which state must be checkpointed (C4)

For a **rest-start** held-out input (the standard long-square protocol) the state is
`(V=EL, w=0)` by construction, so **no state need be checkpointed** — it re-equilibrates.

For a **mid-trajectory** restore, state is **not** free, and which variable dominates is
**regime-dependent** (a MEASURED finding that overturns the naive "only the slow state
matters" guess, **negative preserved**):

- In all 4 human fits, accumulated adaptation at the mid-step checkpoint is **small**
  (`w_c` ≈ 0.3–3.6 pA), so **dropping w barely changes the continuation** (Γ vs full =
  1.00, 1.00, 0.98, 1.00) while **dropping the fast membrane state V (→EL) breaks it**
  (Γ ≈ −0.1): here the **fast** state V is the indispensable one.
- In a strongly-adapting regime (large `b`, high rate) `w` accumulates (e.g. 104 pA in a
  synthetic check) and then **w** dominates. So the minimal state is: checkpoint the
  **fast V**, and checkpoint **w only to the extent adaptation has accumulated**
  (negligible for these weakly-adapting human fits at these drives).

## 5. The minimal NPU checkpoint + its size

Per-neuron minimal checkpoint for reproducing long-square-step held-out I/O of the
modeled neuron:

- **Passive core** `gL, C, EL` — indispensable (subthreshold I/O), ~7 bits each ≈ **21 bits**
  (identifiable from subthreshold sweeps).
- **Spike core** `vth` (~10 b) `+ DeltaT` (~8 b) `+ vreset` (~1 b) ≈ **19 bits**.
- **Adaptation** — `a` ≈ 0 bits; the `b, tau_w` pair as a coarse identified combination
  ≈ **6 bits** where adaptation is needed, **0 bits** where HUM10 shows no held-out
  benefit.
- **State** — rest-start: **none**; mid-trajectory: fast V (+ w if strongly adapting).

**Total ≈ 40–46 bits** per neuron, versus **~384 bits** for the 6 AdEx params stored as
float64 (**~9×** smaller) — essentially all of the saving comes from **not** storing the
degenerate knobs at full precision (`vreset` 64→1 bit; the adaptation pair 128→6 bits).

## 6. The biological-measurement spec it implies (C5 — the bridge, data-blocked)

The minimal checkpoint states exactly which per-neuron quantities a real recording would
have to **measure** to populate a valid behaviour-reproducing NPU checkpoint:

- **MUST measure per-neuron:** the **passive core** (`gL, C, EL`, from subthreshold
  sweeps); **`vth`** (rheobase + f-I) and **`DeltaT`** (phase-plane `dV/dt` at threshold,
  f-I curvature) — the identifiable params survived **no** population default (0/4).
- **NEED NOT measure precisely / per-neuron (for the step-I/O class):** **`vreset`** (a
  canonical EL-relative value sufficed in 3/4 cells, 1 bit); **`a`** individually; and
  **`b, tau_w` only as a coarse combination**, not two independent high-precision values.

**Caveat (scope of "need not measure").** This is **relative to the long-square-step
held-out input class**. If the held-out inputs include the recovery-gap / sub-rheobase
ZAP protocols that HUM10 identifies as the measurements that *break* the adaptation
degeneracies, then adaptation becomes identifiable **and** affects I/O, and it re-enters
the checkpoint. **The minimal checkpoint is defined with respect to the input
distribution it must generalise over.**

**Biological-validity gap (explicit, data-blocked).** This establishes which **model**
quantities a recording must pin to reproduce a *modeled* neuron's behaviour; it does
**not** establish that the real cell *is* an AdEx neuron. That needs independent
identifiability of the real cell's mechanisms (HUM10's disambiguating protocols), which
DANDI 000023 lacks.

## 7. Negatives preserved

1. **"Drop the degenerate params" is false** under no-refit checkpoint semantics
   (adaptation-off breaks held-out I/O in all 4 cells) — the degeneracy is a *refit*
   property, not a checkpoint-deletion licence. The correct minimality axis is
   **precision**, not presence.
2. **Adaptation is indispensable per-cell** exactly where HUM10 §5 found AdEx-over-LIF
   held-out benefit — preserved, not papered over.
3. **State: the fast V (not the slow w) is the indispensable mid-trajectory state** in
   these weakly-adapting human fits — opposite of the naive guess; reported as measured.
4. **Cell 685740095** reconstructs poorly (held-out count-error 13) — HUM10's
   high-fit-cost cell; the negative is surfaced, not hidden.

## 8. Limitations

- **n = 4**, bounded "fast" HUM10 config; AdEx is a reduced model (surrogate params).
- Bit counts are over each param's **physiological bound range** at a strict
  (Γ≥0.95, Δcount=0) tolerance; a looser tolerance or a different range changes the
  absolute bits (the **relative** ordering vth/DeltaT ≫ vreset is the robust readout).
- Held-out input class = long-square steps only (see §6 caveat).
- AdEx has no Ca²⁺ state; a Ca/SK NPU (EXP-NI04 `ca_sk_neuron.py`) would add a slow Ca
  state whose checkpoint-necessity (calcium-imaging-identifiable per NI04) is a natural
  extension.
- **Synthetic / in-silico throughout; no biological-validity or mind-uploading claim.**

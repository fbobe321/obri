# EXP-MAMM-NEURON01 — INDEPENDENT VALIDATION of the PROPOSED E2 experiment

**Date:** 2026-11-23 · **Reviewer role:** OBRI independent adversarial reviewer (CPU; read / analyze /
recompute only — **no build, no fit, no NEURON run, no git commit**; director commits this .md). **Did NOT
author the artifact under review.**

**Mandate (owner, 2026-11-23):** the E2-restructured mammalian experiment "should remain a PROPOSED
experiment until its **noise model, novelty, and measurement requirements are independently validated**."
This document is exactly that validation — a GO/NO-GO on whether E2 is a *sound, non-trivial, decision-ready
PROPOSED experiment*. It does **not** authorize a run; the run stays owner-gated.

**Targets read + verified against source:** `M3_E2_RESTRUCTURE_RECOMMENDATION.md`,
`M3_PREREGISTRATION.md` (E2 §1), `M3_PREREG_REVIEW.md` (the prior review: MAJOR-4 noise floor + "mostly-
foregone"), `M2_REANCHOR.md` (timing-only scope; σ source). Machinery read in source:
`EXP-NI02/exp_ni02_measurement_requirements.py` (`dprime`, `BIO_COUNT_CV`), `EXP-NI03/exp_ni03_conductance_vc.py`
(`_dprime_counts`, `vc_slow_relaxation`), `EXP-NI04/exp_ni04_calcium_identifiability.py` (`dprime_obs`,
`min_wrong > 3.0`).

---

## VERDICT: **NEEDS-CHANGES** (not yet decision-ready; concrete, bounded fixes below). **Thin-risk is real:** if, once the honest per-protocol timing σ is specified, the design cannot articulate a *plausible route to a NON-UNIFORM per-conductance partition*, E2 collapses to **TOO-THIN-TO-PROPOSE** (NI03 re-derived in a wrapper) and should be closed, not run.

The E2 restructuring is the right *direction* — a measurement-sufficiency / per-conductance identifiability
claim is more defensible than E1's beat-the-weak-baseline claim, and the honest-negative framing is sound.
But on the three things the owner named, E2 as written is **not yet validated**:

- **Noise model — PARTLY FIXED, PRIMARY CHANNEL STILL BROKEN.** The restructure fixes the *latency* floor
  (28 ms is defensible for `time_to_first_spike`) but leaves the **primary van Rossum channel with no
  dimensionally-valid noise floor**, and it mis-describes the fix as a one-line "floor" swap when the reused
  `dprime()` is a *multiplicative count-CV* estimator with a *count* floor. **BLOCKER-1 / MAJOR-1.**
- **Novelty — NOT ESTABLISHED; FOREGONE-RISK CONFIRMED.** The "VC resolves it" half of E2 is *literally*
  NI03 imported (d′≈199 is NI03's slow-Na number, cited not recomputed). The genuinely non-trivial half — a
  **non-uniform per-conductance partition** on the real cell from *timing* — is **named but not pre-committed
  as the non-triviality bar**, and the restructure's own honest prior (all-degenerate, wide intervals) plus
  the inflated 28 ms σ point to the **foregone** outcome. **BLOCKER-2 (the #1 risk).**
- **Measurement requirements — HONEST ON OWNER-GATING, WRONG ON MONOLITHICITY.** "Conductance VC, owner-
  gated, not in the open Allen CC set" is correct and honestly owned, and single-cell scope is honestly
  owned. But VC is treated as a *single* resolver when different degenerate conductances need *different*
  measurements — and NI04 already supplies a **cheaper non-destructive** resolver (Ca imaging) for the
  Ca/SK channel. **MAJOR-2.**

Recommendation: **do not present E2 to the owner as decision-ready yet.** It is decision-ready after the four
pre-commitments in §5 — *and only if* those pre-commitments can be met with a defensible σ that leaves E2 a
plausible non-trivial (non-uniform) outcome. If they cannot, the honest call is to close the mammalian
single-neuron leg on the M2-ceiling + prereg + this validation, exactly as the restructure's §5 fallback
already contemplates.

---

## 1. NOISE MODEL — verified against `dprime()`, not prose

### What the restructure claims
`M3_E2_RESTRUCTURE_RECOMMENDATION.md` §3.1 (and `M3_PREREGISTRATION.md` §1 E2 + the inline director flag at
line 105): replace `BIO_COUNT_CV = 0.014` with "the measured FIT-split TIMING σ (≈28 ms from the Core-2
repeats) as the d′ noise floor," which "likely shifts the verdict toward *more* degenerate conductances (the
honest direction)."

### (a) Is ≈28 ms a defensible timing-noise floor? — **YES for latency, NOT for van Rossum.**
`M2_REANCHOR.md` §2 (z-table, row `time_to_first_spike`): σ = **28.4 ms**, computed as the **Core-2
identical-stimulus repeat SD** of `time_to_first_spike` on the 110 pA repeat group {37,47,48,49,50} (n=5),
FIT-split only. That is a legitimate *measured* absolute timing-repeat σ **for the latency observable
specifically**. Defensible for a latency d′.

**But E2 names TWO timing observables** (`M3_PREREGISTRATION.md` §1 E2 / pre-committed observables):
`time_to_first_spike` (latency, ms) **and the van Rossum distance (τ=10 ms), which the GO rule makes
PRIMARY** ("the GO decision rests on van Rossum"). The van Rossum distance is **not in milliseconds** — it is
a filtered-spike-train L² distance in count-like (≈√spikes) units. **28 ms is dimensionally meaningless as a
van Rossum noise floor.** The correct floor for the primary channel is the *van Rossum distance between
identical-stimulus Core-2 repeats* — a different number, in van Rossum units, which `M2_REANCHOR.md` does
**not** report. The restructure fixed the secondary (latency) channel and left the **primary (van Rossum)
channel with no valid floor.** **→ BLOCKER-1.**

Also: the 28 ms σ is explicitly "inflated by near-rheobase latency jitter" (`M2_REANCHOR.md` §2–3). Using the
rheobase-inflated *pooled* σ is conservative (large σ → small d′ → more "degenerate"), i.e. honest in
direction — **but** it is the single worst choice for giving E2 any resolving power (see BLOCKER-2): it tends
to force *all-degenerate*, the foregone outcome. The defensible floor is the **per-protocol-class, non-near-
rheobase latency repeat σ**, pre-committed, not the inflated pooled 28 ms.

### (b) Does the fix flow through `dprime()` correctly? — **NO. It is not a constant swap; it is a unit/estimator change.** (MAJOR-1)
Source (`exp_ni02_measurement_requirements.py:78–80`):
```python
def dprime(ca, cb):
    sigma = max(BIO_COUNT_CV * 0.5 * (abs(ca) + abs(cb)), 0.5)
    return abs(ca - cb) / sigma
```
Three facts this makes concrete, none of which the "use 28 ms as the floor" prose captures:
1. **The inputs `ca, cb` are spike COUNTS.** Every call site passes `count(sim, ...)` (lines 115, 126,
   149–151, 164). `dprime_obs` (NI04) and `_dprime_counts` (NI03) are likewise **count**-based. **There is no
   timing-based d′ anywhere in NI02/03/04** (grep-confirmed: no `time_to_first_spike`, `latency`, or
   `van_rossum` in any of the three modules). So "feed a timing divergence into `dprime()`" requires rewiring
   the *observable* from counts to timing — a new code path, not an inherited one. The restructure/prereg do
   not state this.
2. **The denominator is a *multiplicative* CV (σ ∝ mean), not an absolute σ.** The primary term is
   `0.014·0.5·(|ca|+|cb|)`; the `0.5` is an *absolute floor in COUNT units*. "28 ms" is an **absolute** σ.
   Swapping `0.014 → 28` would make σ = `28·0.5·(|ca|+|cb|)` = 14×(sum of values) — nonsense. The only
   coherent fix replaces the whole denominator with an absolute timing σ: `d′ = |Δt| / σ_timing`. The
   restructure's phrase "use 28 ms as the **floor**" conflates the `max(…, floor)` clamp with the σ itself.
3. **It happens to "work" for latency only by a fragile coincidence.** If one literally swaps the floor
   (`max(0.014·0.5·(|ca|+|cb|), 28.0)`) and feeds *latencies* (~30–54 ms), the CV term is
   `0.014·0.5·(29+54.2) = 0.58` ≪ 28, so the floor dominates and σ≈28 → a correct latency d′. **But the same
   literal swap on the van Rossum channel** (values O(1)) gives σ = `max(0.014·0.5·2, 28) = 28`, so
   `d′ = ΔvR/28 ≈ 0`, declaring **every** conductance degenerate by pure dimensional mismatch — a *spurious*
   verdict in the opposite direction. **→ the primary channel is broken either way until a van-Rossum-specific
   σ is specified.** The prereg must freeze the exact timing-d′ *formula and observable*, not a constant.

### (c) Direction of the corrected floor — **CONFIRMED toward more-degenerate (honest).** (recomputed)
Using the M2 latency numbers (`M2_REANCHOR.md` §2: model 29.0 ms, recorded 54.2 ms):
- **As-written bug** (count CV on latency inputs): σ = `max(0.014·0.5·(29+54.2), 0.5)` = **0.58 ms**;
  d′ = 25.2 / 0.58 = **43.4** ≥ 3 → **IDENTIFIABLE (spurious)**.
- **28 ms floor:** σ = 28 ms; d′ = 25.2 / 28 = **0.90** < 3 → **DEGENERATE** (matches M2 z=0.89).
- **Inflation factor ≈ 48×.** The bug inflates timing d′ by ~48× and spuriously declares conductances
  identifiable; the fix flips the illustrative conductance identifiable→degenerate. The restructure's
  directional claim (toward more-degenerate = honest) is **correct and recomputation-confirmed.**

**Noise-model verdict:** the *diagnosis* (count CV is wrong) and the *direction* (more degenerate) are right,
and the latency floor is defensible. But the fix is **under-specified and the primary (van Rossum) channel is
left without a valid floor** — so the E2 verdict is **not validly computable as currently specified.** This
is **NEEDS-CHANGES**, not VALIDATED, on the noise model.

---

## 2. NOVELTY vs NI03 — the decisive risk. **NOT established; foregone-risk CONFIRMED.** (BLOCKER-2)

### What NI03 already gives (verified in source)
`exp_ni03_conductance_vc.py`: for a **single** mechanism — the slow-Na inactivation gate `s` of a *toy* HH
point neuron (`conductance_neuron.HHParams`, **not** the Allen cell) — CC spike-count d′ sits at the noise
floor (`cc_rms`, "cf. EXP-NI02 ~2") while VC current d′ = `abs(amp_pA)/5.0` is large (cited ≈199; a prior-run
stdout, not statically re-verifiable, and not load-bearing here). Conclusion NI03 *already* owns:
**"CC cannot resolve this conductance; VC can."** NI04 extends the same shape to a hidden Ca state
(`min_wrong > 3.0` rule; CC cannot pin τ_Ca; AHP-VC tail **or Ca imaging** resolves it).

### What E2 adds — and where it collapses into NI03
- **The "VC resolves it" half of E2 is NI03, imported.** `M3_PREREGISTRATION.md` §1 E2 ("the measurement-
  that-would-resolve-it") names VC isolation "with its d′ advantage **via NI03**," reusing `vc_slow_relaxation`
  / `_dprime_counts`. E2 does **not** independently compute a resolving-measurement d′ on the Allen cell's
  conductances — it **cites NI03's toy slow-Na number**. This half is **foregone**.
- **The only genuinely non-trivial half is the per-conductance IDENTIFIABILITY partition on the real cell
  from TIMING** — "which specific conductances of *this* cell are degenerate under *this cell's* CC timing
  protocols." NI03 (one mechanism, toy model, *count* observable) does **not** give this. In principle this is
  real added content: a *latency* observable is sensitive to subthreshold/approach-to-threshold conductances
  (leak, Ih, Nap, Na activation, Km) and comparatively *insensitive* to spike/AHP/adaptation conductances
  (SK, Kv3, Ca) — so a **NON-UNIFORM** partition is *physically plausible* and is not predictable from NI03.

### Why it is at serious risk of being FOREGONE (the adversarial case, confirmed)
1. **The restructure names the deliverable but pre-commits no non-triviality CRITERION.** §2.1/§3.2 say E2
   "must demonstrate a per-conductance, per-cell resolution not already implied by NI03" and "pre-commit what
   counts as a non-trivial E2 result" — **but never state the bar.** Without a falsifiable criterion, the
   owner cannot evaluate whether a run yields new science.
2. **The honest prior is all-degenerate — which is NI03's qualitative conclusion generalized.** The
   restructure itself (§2.3) and the prior review (MINOR-4b) note that σ ≈ 28 ms forces **wide** equivalent-
   set intervals, making "all conductances degenerate, all resolved by VC" the likely outcome. That outcome =
   NI03 ("CC degenerate, VC resolves") re-stated per-conductance on one real cell — **thin; a measurement-spec
   restatement, not a new result.**
3. **The chosen noise floor actively defeats non-triviality.** With a 28 ms (rheobase-inflated) latency floor,
   only a conductance that shifts latency by > 3σ ≈ **84 ms** reads "identifiable." That is an enormous shift;
   essentially nothing clears it → the partition degenerates to *uniform* (all-degenerate) → foregone. The
   noise-model choice (§1) and the novelty outcome are the **same coin**: the only σ under which E2 can produce
   a *non-uniform* (non-trivial) partition is a defensible, *tighter*, per-protocol timing σ — not the
   inflated pooled 28 ms.

**Novelty verdict:** E2 is **non-trivial beyond NI03 ONLY IF** it (i) pre-commits that a **non-uniform**
per-conductance partition (≥1 identifiable AND ≥1 degenerate from CC timing), or a per-conductance resolving-
measurement map that **differs across conductances**, is the bar; **and** (ii) uses a timing σ under which that
is achievable. As written it pre-commits neither, and its stated prior + chosen σ point to the **foregone**
all-degenerate outcome. This is the owner's #1 risk and it **lands**. **NEEDS-CHANGES, thin-leaning.**

---

## 3. MEASUREMENT REQUIREMENTS — honest on owner-gating, wrong on monolithicity. (MAJOR-2)

- **VC as THE resolver, owner-gated — HONEST and correct.** `M3_E2_RESTRUCTURE_RECOMMENDATION.md` §4:
  conductance VC recordings are "**not present in the open Allen current-clamp data; owner-gated new data**,"
  the mammalian analogue of the worm's measurement bottleneck. Correct — the Allen cell (486239338) data is
  CC long-square; there is no per-conductance VC isolation in the open set. Honestly owned. ✓
- **But VC is NOT a single monolithic resolver — and this is under-specified.** NI03 shows VC resolves the
  *slow-Na* gate (by dwelling at v_half without firing). NI04 shows the *Ca/SK* state needs a **different**
  measurement — an **AHP-VC tail** protocol **or non-destructive Ca imaging** — not the NI03 VC-conditioning
  protocol. Other plausible degenerate conductances (Ih, Km) need yet other measurements (e.g. Ih VC with
  Cs⁺/ZD7288 pharmacology). The restructure collapses all of this to "conductance VC (d′≈199 per NI03)," which
  is the **slow-Na-specific** number. The actual deliverable — a per-conductance **resolving-measurement
  MAP** — must name the *appropriate* measurement per conductance. (Note: a map with genuinely *different*
  resolvers per conductance would itself be the non-trivial result of §2 — so this gap and the novelty gap
  coincide.)
- **A cheaper resolver exists and is omitted.** NI04 explicitly flags **Ca imaging** as a **non-destructive /
  optical** resolver for the Ca/SK channel — cheaper and less invasive than VC. The restructure's blanket
  "owner-gated VC" overstates the cost for the subset of degenerate conductances that imaging resolves. The
  measurement-requirements section is therefore **not fully/honestly characterized**: VC is not uniformly THE
  cheapest or only resolver.
- **Single-cell scope — HONESTLY owned.** §3.3: verdict is specific to cell 486239338; leave-out-cell is
  **data-blocked at 3 V1 Cux2 cells (one is the M2 anchor)**, not merely "exploratory." Matches
  `M3_PREREG_REVIEW.md` MAJOR-2/3 and `M2_REANCHOR.md`. ✓

---

## 4. FINDINGS (severity-ranked, with code citations / recomputed numbers)

| # | Sev | Finding | Evidence |
|---|---|---|---|
| **B-1** | **BLOCKER** | **Primary (van Rossum) channel has no valid noise floor.** 28 ms is a *latency* repeat SD (ms); van Rossum distance is in √spike-like units. Literal floor-swap makes every conductance trivially degenerate on the primary channel (`ΔvR/28≈0`). | `M3_PREREG.md` §1 E2 ("GO rests on van Rossum"); `M2_REANCHOR.md` §2 (σ is `time_to_first_spike`-specific); van Rossum units |
| **B-2** | **BLOCKER** | **Novelty not established / foregone-risk (owner's #1 risk).** "VC resolves" half = NI03 cited verbatim; non-trivial half (non-uniform per-conductance partition) is *named but not pre-committed*, and the stated prior + 28 ms σ force the foregone all-degenerate outcome. | `M3_E2_RESTRUCTURE.md` §2.1/§2.3/§3.2; `M3_PREREG.md` §1 E2 (VC "via NI03"); `M3_PREREG_REVIEW.md` MINOR-4b; NI03 is one mechanism / toy model / count observable |
| **M-1** | **MAJOR** | **Noise-fix mis-described as a constant swap.** `dprime()` is multiplicative count-CV with a count floor; inputs are counts, not timing (no timing-d′ exists in NI02/03/04). Correct fix = new timing observable + absolute σ denominator, frozen explicitly. | `exp_ni02…py:78–80`; grep: no `time_to_first_spike`/`van_rossum` in NI02/03/04 |
| **M-2** | **MAJOR** | **Resolving measurement treated as monolithic VC; cheaper/non-destructive resolver (Ca imaging) omitted; per-conductance map under-specified.** Different degenerate conductances need different measurements. | NI04 §3 (AHP-VC tail *or* Ca imaging); `M3_E2_RESTRUCTURE.md` §4 |
| **m-1** | MINOR | **28 ms σ is rheobase-inflated** → conservative/honest but self-defeating for novelty (forces all-degenerate). Pre-commit the per-protocol, non-near-rheobase latency σ. | `M2_REANCHOR.md` §2–3 |
| **m-2** | MINOR | **"Split-conformal" overstates the guarantee** under the leave-out-protocol-class distribution shift; relabel as *empirical* coverage (restructure §2.4 already concedes this; ensure prereg text follows). | `M3_PREREG.md` §1 E2 calibration; `M3_PREREG_REVIEW.md` MINOR-4a |
| ✓ | — | **Verified sound:** count CV is the wrong floor (diagnosis correct); corrected floor moves verdict toward degenerate (recomputed 43.4→0.90, 48× inflation); VC honestly owner-gated; single-cell scope honestly owned; all cited machinery exists as described. | §1(c), §3 |

---

## 5. RECOMMENDATION — what makes E2 decision-ready (and the line past which it is TOO-THIN)

E2 is **NEEDS-CHANGES — not decision-ready as written.** It becomes a decision-ready PROPOSED experiment the
owner can evaluate once these four pre-commitments are made in the prereg **before any freeze/run**:

1. **Fix the primary channel (B-1 / M-1).** Freeze the exact timing-d′ *formula and observable*:
   `d′ = |Δobservable| / σ_observable` with an **absolute** σ per observable — a measured **van Rossum repeat
   σ** (identical-stimulus Core-2 repeats, in van Rossum units) for the primary channel, and the latency
   repeat σ for the latency channel. Do **not** inherit `BIO_COUNT_CV=0.014` or the count `max(…,0.5)` floor
   into the timing path; state that `dprime()`'s count inputs are replaced by timing observables.
2. **Pre-commit the non-triviality bar (B-2, the decisive one).** State explicitly: *E2 is non-trivial iff it
   returns a **NON-UNIFORM** per-conductance partition (≥1 identifiable AND ≥1 degenerate from CC timing) or a
   per-conductance resolving-measurement map whose named measurement **differs across conductances**.* State
   up front that an **all-degenerate** outcome, while a valid honest negative, is **largely foregone from NI03
   + the timing floor** and is therefore thin — so the owner is deciding whether the *non-uniform* result is
   plausibly reachable.
3. **Use a σ that permits resolution (m-1 ↔ B-2).** Pre-commit the **per-protocol-class, non-near-rheobase**
   timing σ, not the rheobase-inflated pooled 28 ms. If the only defensible σ is so large that the partition
   is forced uniform (all-degenerate), then by this reviewer's criterion E2 is **TOO-THIN-TO-PROPOSE** — say
   so and stop.
4. **Make the resolving-measurement MAP per-conductance (M-2).** For each degenerate conductance name the
   *appropriate* measurement (VC isolation / AHP-VC tail / **Ca imaging** / Ih pharmacology), with its own d′
   basis — not a blanket "VC, d′≈199 per NI03." Flag the non-destructive (imaging) options as the cheaper
   resolvers where they apply.

**Explicit GO/NO-GO for the owner:** as it stands, **do not treat E2 as decision-ready.** After pre-
commitments 1–4, E2 is decision-ready **iff** the design team can show (pre-commitment 2+3) that a
**non-uniform** partition is plausibly reachable under a defensible σ. If they cannot, the disciplined call is
**NO-GO / close the mammalian single-neuron leg** on the M2-ceiling (`M2_REANCHOR.md`) + prereg + prereg
review + this validation — which is exactly the honest-closure fallback the restructure's §5 already names,
and which this validation now supplies the evidence to choose. The decisive evidence (per-conductance VC /
imaging) sits behind the same owner-gated measurement wall as the flagship worm track either way.

---

## 6. PROVENANCE / HONESTY FOOTER

Review / analysis ONLY. **CPU. No build, no fit, no NEURON run, no scoring, no git commit** (director commits
this .md). All cited NI02/03/04 modules were read in source and confirmed to contain the cited functions /
constants; **it was verified by grep that no timing-based d′ (`time_to_first_spike` / `latency` /
`van_rossum`) exists anywhere in NI02/03/04** — every d′ is count-based — which is the basis of M-1 / B-1. The
48× inflation and the 43.4→0.90 flip were recomputed by hand from `dprime()` (`exp_ni02…py:78–80`) using the
`M2_REANCHOR.md` §2 latency numbers (29.0 / 54.2 ms); they are illustrative of the *mechanism*, not a claim
about any specific conductance. The NI03 "d′≈199" magnitude is a prior-run stdout, not statically re-
verifiable and not load-bearing for this verdict. No numbers were fabricated; where a value could not be
verified statically it is marked as such. **No result reframed to look positive:** E2's *direction* is right
and its honest-negative framing is sound, and this review says so — but the primary noise channel is
unspecified, the novelty bar is un-pre-committed and foregone-leaning, and the resolving-measurement map is
monolithic, so E2 is **NEEDS-CHANGES, thin-risk**, not VALIDATED.

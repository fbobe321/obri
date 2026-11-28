# EXP-PARAM-IDENT — Independent Pilot Review (WP-C gate)

**Reviewer:** independent, LLM/analysis-only (no heavy CPU, no GPU re-train). **Date:** 2026-11-28.
**Target:** commit `3984790` — DESIGN.md, REVIEW_REQUEST.md, extract_genomes.py, pilot_degeneracy.py,
genome_matrix.json, pilot_results.json.
**Method:** audited committed artifacts; recomputed the cheap statistics from `genome_matrix.json`
on CPU (60×42 linear algebra + 2000-perm null = sub-second). Did **not** re-run GPU or NEURON.

---

## VERDICT

- **(a) Record the descriptive degeneracy finding — GO, with tightened scope.**
- **(b) Stage the CPU-heavy per-cell surrogate leg — MODIFY: keep it DEFERRED (do not launch now);
  pre-register numeric gates and verify a compute window/fleet before any launch.**
- **Cell-type confound — adequately handled for the headline (it pushes in the conservative
  direction), NOT fatal. But the compensatory-pair list must stay labelled as hypotheses, never
  recorded as biology.**

**Single most important reason:** the stat is real but the *effect is small* and the population is a
mix of distinct cell types, so the only defensible claim is a **descriptive upper bound on fit-space
covariation** — which the agent already makes. The science payload (per-cell degeneracy) does not
exist yet and its enabling leg is correctly gated on a fidelity check that is not yet numerically
pre-registered.

---

## 1. Statistical validity — REPRODUCES; null is the right null

Recomputed from `genome_matrix.json`:

| quantity | pilot | my recompute |
|---|---|---|
| participation ratio (observed) | 23.127 | **23.127** (exact) |
| column-shuffle null mean ± sd | 24.78 ± 0.49 | **24.80 ± 0.49** |
| z vs null | −3.35 | **−3.46** (rng-dependent) |
| p(null ≤ obs), 2000 perms | 0.0 | **5e-4** |
| n PCs for 90% / 95% var | 25 / 29 | **25 / 29** |

The column-shuffle null is **the correct null** for "no cross-parameter covariation": it preserves
each parameter's marginal and the sample size n while destroying inter-column structure. I confirmed
it is well-calibrated by an independent check — an iid-Gaussian 60×42 matrix gives PR ≈ 24.8, matching
the shuffle null. (The null sits at ~24.8, not the full dim 42, purely because n=60 is close to p=42;
the shuffle handles this finite-sample bias correctly, which a naive "compare to 42" would not.)
Participation ratio is a sound effective-dimensionality measure and the n90/n95 cuts tell the same
story. **The test is valid and reproduces.**

**One wording flaw to fix (headline honesty):** the *magnitude* is small — eff-dim falls from 24.8 to
23.1, i.e. **1.67 dims, ~7%**. The z is large only because the null SD is tiny (0.49). So
`pilot_results.json`'s `interpretation` field ("**markedly** below ... a low-dim fit manifold") is an
over-statement and contradicts the more honest DESIGN §7 text ("only **mildly** compressed; most of
the 42 parameters carry largely independent information across cells"). **MODIFY: make the JSON
interpretation match the DESIGN text — "small but statistically robust covariation; NOT a low-dimensional
manifold."**

## 2. The cell-type confound (the big one) — handled, not fatal

The 60 are distinct cells of varied Cre-type/layer, not repeated fits of one cell. Pooled cross-cell
covariation therefore = (within-type compensation) + (systematic between-type differences). Pooling a
heterogeneous population generally **inflates** apparent covariation (ecological/Simpson-type effect),
so true per-cell degeneracy is ≤ the observed covariation. The agent's **UPPER-BOUND framing is in the
conservative direction** and is honest: it cannot over-state per-cell degeneracy, and the measured
effect is already small. The confound would be **fatal only to a claim the pilot does not make** — that
neurons *are* compensatory/degenerate, or that the specific compensatory pairs are biology.

- The headline ("modest covariation; ~25 PCs for 90% var; mostly independent across cells; upper bound")
  is meaningful and survives the confound.
- **The compensatory pairs (e.g. apic.e_pas↔soma.g_pas r=−0.53) are NOT trustworthy as per-cell
  compensation** — they are equally consistent with cell-type covariation. The agent correctly files
  them as "to be tested per-cell on the surrogate," i.e. hypotheses. That must remain explicit in any
  recorded finding. **Do not promote any pair to a biological compensation claim from this leg.**

## 3. Param scaling / units — within-class claim is valid; no cross-class leak in the headline

I confirmed `soma.gbar_NaV` is log10-transformed and is the tightest among the **log-conductance class**
(log10 std 0.126 ≈ 1.35×). The "tightest-pinned conductance" claim is made only within the log class and
is valid. The loosely-constrained end of the full spread list (cm, e_pas in mV, Ra in Ω·cm) is dominated
by **units**, not biology — e.g. apic.Ra std ≈ 33 is Ω·cm magnitude, not identifiability — and the agent
explicitly flags cross-transform-class comparison as invalid. I checked the headline does **not** leak a
cross-class comparison: it says NaV is tightest *among conductances* and Ra/e_pas are loose *axial/passive*
params (a within-"linear-class" statement), which is defensible. No units artifact leaks into the headline.
Caveat worth stating: "tightest-pinned" here is descriptive of the fitted population (NaV must sit in a
narrow band to spike), not a measurement-identifiability result — that distinction should be kept.

## 4. Leakage — correctly scoped, no reconstruction claim

The pilot reads only shipped `*_allactive_fit.json` genomes — **no held-out recordings, no NEURON, no
prediction** — so held-out leakage is structurally impossible. The pilot makes **no biological
reconstruction claim**; it is correctly scoped as fit-space (parameter-space) analysis. Confirmed.

## 5. Staging the CPU-heavy leg — DEFER is correct; add pre-registered gates before any launch

The full per-cell leg is **NEURON-sample-gen-bound (~300–400 CPU-h), not GPU-bound (<2 GPU-h)**, and the
4 cores are saturated by RECON-B1c; fleet SSH-dispatch is unverified. **Deferring is the right call and
is well-justified** — launching now would starve B1c for a leg whose payload is not yet gated. Do **not**
launch now.

Before the per-cell leg may run, **MODIFY the gate to be numeric and pre-registered** (DESIGN §3 gate 5
and §6.5 currently say only "a pre-registered R²" with no number):

1. **Surrogate-fidelity gate:** a specific held-out R² threshold **per feature** (Γ, f–I, subthreshold),
   on NEURON samples never used in training, fixed *before* sample-gen. No degeneracy/active-selection
   number is trustworthy until the surrogate passes it. Suggest ≥0.9 on the Γ/timing channel that B1b
   actually validated, with lower channels reported but not used for the headline.
2. **Degeneracy-direction stability control:** pre-register that near-null directions must be stable
   under re-fit/seed (DESIGN §3 wrong-model control) — an artifact of one optimisation run is not biology.
3. **Compute/fleet precondition:** launch only in a verified B1c-free CPU window **or** after SSH-auth
   fleet dispatch is actually verified (not assumed). State which, before starting.

Only after (1)–(3) are met should the degeneracy / active-measurement-selection analysis be treated as
trustworthy.

---

## Bottom line

A clean, honest, correctly-scoped pilot: the statistic reproduces exactly, the null is sound, the
cell-type confound is disclosed and sits in the conservative direction, and no biological/reconstruction
claim is made. Record it as a **descriptive fit-space finding** (small-but-significant population
covariation; soma gbar_NaV tightest-pinned conductance; compensatory pairs as hypotheses only), after
fixing the "markedly/low-dim manifold" wording in the JSON. **Keep the CPU-heavy per-cell leg deferred**
and do not launch it until the numeric fidelity gate + stability control are pre-registered and a
B1c-free window / verified fleet exists.

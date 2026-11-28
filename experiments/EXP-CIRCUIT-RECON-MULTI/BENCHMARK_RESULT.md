# EXP-CIRCUIT-RECON-MULTI (B3) — BENCHMARK RESULT

**Workstream B3 — defined multi-neuron circuit reconstruction.** Does the textbook-FIXED crab
(*Cancer borealis*) pyloric connectome, plus the observed state of the remaining measured neurons,
reconstruct a **withheld** neuron's held-out phase on unseen preparations/conditions — **beyond the
canonical rhythm** (grand-/condition-mean) and a **shuffled-connectome null**, within the circuit's
reliability ceiling?

- **Date run:** 2026-11-27 · CPU-only · `.venv/bin/python3` (pandas 2.3.3, numpy 2.3.5, scipy 1.18.1)
- **Data (held, gitignored):** `NetworkVariability_subset_fixedFrqs_20230221.xlsx` (in
  `Schneider2024_analyzed.zip`), Schneider et al. 2024 *eNeuro*, Zenodo 10.5281/zenodo.23765467,
  CC-BY-4.0. SHA-256 `e3915578c506…`. Cohort **set3 = 25 preps × 6 conditions = 150 rows** (140 complete
  per phase target).
- **Runner:** `run_b3.py` · **Frozen pre-registration:** `frozen_manifest.json` + `DESIGN.md` **REV2**.
- **Status: CONSEQUENTIAL — NOT promoted. No ORKB claim.** Flagged for independent result review +
  mandatory prior-art re-confirm.

> **Honesty invariants (binding):** reconstruction ≠ function ≠ whole-system ≠ identity/consciousness.
> `[bio-measured]` phase targets vs model-derived predictions. No "proved". The scoped negative is preserved.
> The model is **given the rest of the circuit's observed state** → this is **collective-consistency /
> missing-node completion**, NOT ab-initio rhythm generation from wiring alone.

---

## 1. Frozen pre-registration (obeyed exactly — REV2)

**Model = connectome-constrained phase-consistency model.**
- **FIXED (never fit):** topology + synapse signs of the textbook pyloric diagram among the 3 measured
  neurons {PD, LP, PY} — AB/PD pacemaker (phase ref `phaseOn_PD ≡ 0`); `PD→LP`, `PD→PY`, `LP→PD`, `PY→LP`
  (all inhibitory); absent among measured: `LP→PY`, `PY→PD`; IC/VD carried as unobserved latents.
  **Predictor-derivation rule (fixed):** for a withheld neuron *i*, an incoming inhibitory edge *j→i*
  contributes the presynaptic **offset** `phaseOff_j` (release at presynaptic burst end); an outgoing
  inhibitory edge *i→k* contributes the postsynaptic **offset** `phaseOff_k` (collective-consistency:
  the downstream neuron's offset reflects *i*'s onset). `phaseOn_PD (≡0)` and own-neuron features dropped.
- **FIT (shared, few params):** a small number of scalar coupling weights + intercept **per target**,
  sign-constrained ≥ 0, fit **once across the training preps/conditions** — NOT per-prep, NOT per-condition
  (population-canonical, matching the connectome's status).
- **PRIMARY split** = leave-one-**PREP**-out (all 6 conditions in training; condition-mean well-defined).
  **SECONDARY split** = leave-one-**CONDITION**-out ("unseen-neuromodulator", judged vs grand-mean +
  shuffled-null only; condition-mean ≡ grand-mean there by construction).
- **Decisive success bar:** connectome beats **BOTH** (a) condition-mean **AND** (b) shuffled-connectome
  null (≥ 30 topology/sign shuffles; here 200), CI-separated and beyond the inconclusive band.
  Unconstrained regression from the other neurons' phases = **CEILING** (context, not a bar). Grand-mean = floor.
- **Inference:** prep-grouped cluster bootstrap **B = 5000** (resample the 25 preps). **Inconclusive band
  = ±0.02** (aggregate cluster-bootstrap CI half-width; frozen) — any positive is **aggregate-only, below
  per-(prep,condition) detection**. **Reliability floor ≈ 0.131–0.15 is a set1-derived proxy** (set2/set3
  have **zero** within-(prep,condition) repeats; recomputed set1 `phaseOn_PY` within-(base-prep,condition)
  pooled SD = 0.149).
- **`phaseOff_PY` pre-labeled UNDERPOWERED** (not promotable). **`phaseOn_PY` = strongest/clearest primary.**

---

## 2. PRIMARY — leave-one-PREP-out (RMSE, cycle fraction; lower = better)

| target | N | connectome | cond-mean *(bar a)* | grand-mean *(floor)* | ceiling | Δ vs cond-mean, cluster-boot 95% CI | beats shuffled-null? *(bar b)* |
|---|---|---|---|---|---|---|---|
| **`phaseOn_PY`** (PRIMARY) | 140 | **0.0948** | 0.1491 | 0.1637 | 0.0946 | **−0.0542 [−0.0710, −0.0350]** ✓ | **NO** — 47% of shuffles tie/beat; column-set rank **2/3** |
| `phaseOn_LP` | 140 | 0.0785 | 0.1078 | 0.1215 | 0.0741 | −0.0297 [−0.0476, −0.0090] ✓ | **NO** — column-set rank **2/3** (beaten 0.0739 < 0.0785) |
| `phaseOff_LP` | 140 | 0.1157 | 0.1319 | 0.1653 | 0.0946 | −0.0159 [−0.0399, **+0.0110**] ✗ (crosses 0) | **NO** — column-set rank **3/3** (worst) |
| `phaseOff_PY` *(underpowered)* | 140 | 0.0823 | 0.0915 | 0.1003 | 0.0823 | −0.0093 [−0.0191, **+0.0009**] ✗ | NO — column-set rank 2/3 |

Pearson *r* (connectome pred vs measured): `phaseOn_PY` 0.74, `phaseOn_LP` 0.75, `phaseOff_LP` 0.71,
`phaseOff_PY` 0.55.

### The decisive structural bar — shuffled-connectome null (the point of the test)
- **Topology/sign shuffle (200 shuffles of the subgraph):** for `phaseOn_PY`, the real connectome beats
  the *median* shuffle (Δ −0.0416 [−0.0537, −0.0289]) **but 47% of shuffles tie or beat it** — the real
  wiring sits in the middle of the shuffle distribution, **not its upper tail**. It is **not CI-separated
  from the null**.
- **Column-granularity shuffle (every 2-column predictor subset, best sign; prep-out):** the connectome-
  *implied* predictor set is **never uniquely best**:

  | target | connectome-implied set | best alt set | connectome rank |
  |---|---|---|---|
  | `phaseOn_PY` | {phaseOff_PD, phaseOff_LP} = 0.0942 | {phaseOn_LP, phaseOff_LP} = **0.0937** | 2 / 3 (tie) |
  | `phaseOn_LP` | {phaseOff_PD, phaseOff_PY} = 0.0785 | {phaseOff_PD, phaseOn_PY} = **0.0739** | 2 / 3 (beaten) |
  | `phaseOff_LP` | {phaseOff_PD, phaseOff_PY} = 0.1157 | {phaseOn_PY, phaseOff_PY} = **0.0899** | **3 / 3 (worst)** |

  The margin over condition-mean is carried by the **adjacent neuron's phase** generically (any pair
  containing `phaseOff_LP` reconstructs `phaseOn_PY`); the **specific textbook wiring prescription adds
  nothing identifiable**, and for `phaseOff_LP` it actively mis-prescribes.

---

## 3. SECONDARY — leave-one-CONDITION-out (unseen-neuromodulator; vs grand-mean + shuffled-null only)

| target | connectome | grand-mean (≡cond-mean) | Δ vs grand, CI | vs shuffled-null |
|---|---|---|---|---|
| `phaseOn_PY` | 0.0937 | 0.1695 | −0.0765 [−0.0975, −0.0558] ✓ | 48% of shuffles tie/beat — **NO** |
| `phaseOn_LP` | 0.0768 | 0.1259 | −0.0488 [−0.0674, −0.0360] ✓ | 23% tie/beat |
| `phaseOff_LP` | 0.1213 | 0.1768 | −0.0558 [−0.0893, −0.0213] ✓ | 24% tie/beat |
| `phaseOff_PY` *(underpow.)* | 0.0828 | 0.1036 | −0.0204 [−0.0319, −0.0104] ✓ | 10% tie/beat |

The circuit **re-phases** under unseen neuromodulator combinations and that shift is partly recoverable
from co-recorded phases — but, as in the primary split, the structural payoff is not specific to the real
wiring on the strongest target (`phaseOn_PY`: 48% of shuffles match it).

---

## 4. HONEST VERDICT — NEGATIVE / INCONCLUSIVE for connectome-sufficiency (pre-registered both ways)

**The pre-registered primary claim requires `phaseOn_PY` (prep-out) to beat BOTH the condition-mean AND the
shuffled-connectome null, CI-separated, beyond the ±0.02 band. It beats condition-mean (Δ −0.054
[−0.071, −0.035]) but FAILS the shuffled-connectome null (47% of shuffles tie/beat; connectome-implied
column set ranks 2/3, merely tying a non-connectome set). → NEGATIVE / INCONCLUSIVE.**

What is established vs not:
- **[ESTABLISHED] Real prep/condition deviation signal exists and is recoverable** from co-recorded phases:
  the connectome model (and generic coupling) beats the canonical **condition-mean** baseline CI-separated on **2 of 4**
  targets (`phaseOn_PY`, `phaseOn_LP`; beyond the inconclusive band). [CORRECTED per independent result-review 3971f34:
  all 4 beat by point estimate and are CI-separated vs GRAND-mean, but the `phaseOff_LP` and `phaseOff_PY`
  condition-mean CIs cross 0 — the earlier "3 of 4" was a grand-/condition-mean conflation. Correction is
  conservative: it reduces the connectome's credit on the FAVORABLE sub-claim, so the decisive negative stands.] The pyloric rhythm genuinely shifts across
  animals and neuromodulators, and that shift is not noise — it lives in the co-phases (ceiling RMSE
  ≈ 0.07–0.11 vs condition-mean ≈ 0.09–0.15). The connectome model essentially **reaches the ceiling**
  (0.0948 vs 0.0946 on `phaseOn_PY`): it captures ~all of the *linearly recoverable* deviation.
- **[ESTABLISHED, scoped-negative] That recovery is GENERIC phase coupling, not the specific textbook
  connectome.** The real wiring does **not** separate from the shuffled-connectome null, and its
  column-level predictor prescription is never uniquely best (worst of three for `phaseOff_LP`). The
  decisive structural bar is **not passed** on any target. So **connectome-sufficiency does NOT extend to
  prep/condition-specific collective-dynamics deviations** beyond what generic triphasic coupling already
  supplies.
- **[context] 3-node limit (REV2-pre-flagged):** with only PD/LP/PY measured (and `phaseOn_PD ≡ 0`), the
  shuffle space is small and partly re-confirms the textbook order — one reason the shuffled-null is weak
  here. Both shuffle variants (topology and column) agree, so the negative is robust *within this readout*,
  but discriminability is inherently limited; a richer readout (IC/VD, intracellular) could change it.

**Biological interpretation.** This is the biological restatement of OBRI's convergent **anatomy→function
binding gap** (Prinz, Bucher & Marder 2004 degeneracy; the CAUSAL-TWIN / digital-worm / EXP-WORM negatives;
synthetic F2): a **shared, population-canonical** wiring diagram reconstructs the **canonical rhythm and the
average neuromodulatory shift**, but it cannot set the **individual prep/condition deviation** of the
collective rhythm beyond generic coupling — that would require the **measured intrinsic conductances and
synaptic strengths** the diagram does not contain. Matches the pre-committed expectation (DESIGN §5).

**Scope / what this is NOT:** phase/timing of 3 identified extracellular neurons only; population-canonical
(not individual) wiring; collective-consistency completion, not ab-initio generation; crustacean STG only;
reliability floor is a set1 proxy; `phaseOff_PY` underpowered. No promotion, no ORKB claim.

---

## 5. Prior-art re-confirm (mandatory gate — NOT fully dischargeable offline)

Per DESIGN §5: phase-coupled oscillator modeling of the pyloric rhythm is **REPRODUCE** (Hooper;
Mamiya & Nadim; Soto-Treviño; Marder & Bucher reviews — claim no method novelty). The **MODIFY** contribution
is the *held-out connectome-sufficiency reconstruction test with a shuffled-connectome null and canonical-phase
bars*. Schneider et al. 2024 characterizes phase **variability** under neuropeptide comodulation on this
dataset; the DESIGN's inspection found it does **not** frame this held-out leave-one-prep-out
connectome-sufficiency reconstruction with a shuffled-null. **This run does not change that status and the
mandatory ORKB / independent prior-art pass remains an open gate** (no network access here) — a reviewer must
confirm Schneider 2024 + the pyloric phase-model literature do not already report this exact held-out test
before any external framing. Given the **negative** verdict, no novelty claim is at stake regardless.

---

## 6. Provenance / reproduce

```
.venv/bin/python3 experiments/EXP-CIRCUIT-RECON-MULTI/run_b3.py   # ~50s CPU; writes results.json
```
Deterministic (seed 20231127). Frozen pre-registration committed in `frozen_manifest.json` **before** any
fit. Raw data gitignored (`data/raw/`); committed: `run_b3.py`, `frozen_manifest.json`, `results.json`,
this file. Every number above is reproduced by the runner.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

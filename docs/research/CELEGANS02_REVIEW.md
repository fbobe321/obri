# CELEGANS02 — Independent Review

**Experiment reviewed:** EXP-CELEGANS02 — Does the Bentley 2016 EXPRESSION-PREDICTED extrasynaptic (monoamine + neuropeptide) connectome close the gap left by CELEGANS01's falsified synaptic twin? (CAUSAL-TWIN Flagship A follow-up)
**Reviewer role:** OBRI Independent Reviewer (CAUSAL-TWIN §Scientific-Gates + PRD v2.3 §9). Did NOT implement; adversarial scrutiny; modified no experiment/test/results/PRD/scoreboard file.
**Date:** 2026-11-18 · **Env:** `.`, `.venv/bin/python`
**Inputs read:** `experiments/EXP-CELEGANS02/{exp_celegans02.py, celegans02_extrasyn.py, result_celegans02.json}`, `tests/test_celegans02.py`, `docs/research/CELEGANS02_RESULTS.md`, `experiments/EXP-CELEGANS01/{exp_celegans01.py, celegans_connectome.py, result_celegans01.json}`, `data-manifests/bentley2016_extrasynaptic.yaml`, reused CELEGANS01 cache (read-only).

## Bottom line

**The honest NEGATIVE STANDS, and it is in fact a STRONGER negative than a tie.** When the Bentley-2016 expression-predicted monoamine + neuropeptide layers are added to the linear propagation twin and their global weights are fit on the training interventions, the optimizer drives both to **exactly zero** (`w_ma = w_np = 0`). I independently reproduced this from CELEGANS01's cache and confirmed it is a **real training optimum, not a wiring bug**: the layers are genuinely loaded, binary, name-indexed to Cook, non-empty, and **do** change predictions when their weights are forced positive (max |P−P₀| up to 0.025) — yet every nonzero extrasynaptic weight **monotonically worsens** the training objective, so `w=0` is the strict global argmax. The augmented twin is therefore byte-identical to CELEGANS01's synaptic-only twin (amp-Spearman **0.0737**, reproduced exactly) and still loses to stimulus-only (**0.129**).

**One required correction (MAJOR), no BLOCKER.** The committed result JSON's verdict `closes_gap_to_stimulus_only = true` **contradicts the experiment's own honest headline** ("Does it CLOSE the gap? **NO**"), its own paired decisive test, and the parent CELEGANS01 result for the identical twin. The prose RESULTS doc is honest; the machine-readable verdict must be reconciled.

**My pytest result:** `tests/test_celegans02.py` → **12 passed** (matches the 12/12 claim; the strong computational leakage + frozen-no-refit test ran because the gitignored cache is present locally).

| Question | Severity | One-line |
|---|---|---|
| 1 Is `w_ma=w_np=0` real, not a wiring bug? | **OK** | Real optimum. Layers wired in (ΔP up to 0.025); objective strictly worsens as weights rise; `w=0` is the strict global argmax. |
| 2 Is the "null is uninformative at w=0" explanation correct? | **OK** | Correct and honestly labeled. Each shuffle also refits to `w=0`; p=1.0 is a degenerate tie of identical models; writeup explicitly warns against misreading it. |
| 3 Scope / honesty framing | **OK** | Correctly a negative for the TESTED MODEL + DATASET; all required qualifiers present; no overclaim either direction. |
| 4 Leakage / comparability | **OK** | No leakage; reuses CELEGANS01's EXACT 29 held identities (byte-identical); frozen no-refit reload. |
| — Committed verdict self-contradiction | **MAJOR** | `closes_gap_to_stimulus_only=true` contradicts the honest NO; reconcile the JSON. |

---

## Q1 — Is the `w_ma=w_np=0` result REAL, not a wiring bug? OK

This is the central question, and the answer is a clean **yes, it is real**. I traced `AugmentedTwin._P` → `A_total = cc.signed_weight(names, chem, gap, w_gj) + w_ma·MA + w_np·NP` → `cc.propagate`, and independently reproduced the fit from CELEGANS01's cache.

**The layers are genuinely loaded and name-indexed** (not empty, not all-zeros):

- Monoamine matrix: 302×302, **1952** nonzero unique directed pairs, binary; neuropeptide: **7078**, binary. Both name-indexed onto the Cook 2019 cell list (an example MA edge maps to real Cook names).

**The layers genuinely enter `A_total` with nonzero effect** (ruling out a silent "term multiplied by an all-zeros matrix" failure). At the committed `α=0.95, w_gj=2.0`, forcing extrasynaptic weights positive changes the propagation operator:

| forced weights | max \|P − P₀\| |
|---|---|
| w_ma=0.5 | 0.0062 |
| w_ma=2.0 | 0.0251 |
| w_np=0.5 | 0.0033 |
| w_np=2.0 | 0.0133 |
| w_ma=2.0, w_np=2.0 | 0.0252 |

**`w=0` is the strict global optimum of the training objective**, not a tie and not a silent default. Sweeping the full registered grid (α×w_gj×w_ma×w_np) on TRAINING pairs with the exact objective `0.5·sign_acc + 0.5·amp_ρ`:

| | α | w_gj | w_ma | w_np | train objective |
|---|---|---|---|---|---|
| **global argmax** | 0.95 | 2.0 | **0.0** | **0.0** | **0.40676** |
| best with any extrasyn weight on | 0.95 | 0.5 | 0.5 | 0.0 | 0.40120 |

The best model that uses *any* extrasynaptic structure is **0.0056 worse**. At the winning `α=0.95, w_gj=2.0` the objective **monotonically decreases** as either weight rises (0.40676 at (0,0) down to 0.38279 at (2,2)). So the optimizer does not merely find extrasynaptic structure *unhelpful* — under this linear, unsigned, single-global-scalar instantiation it finds it actively **harmful** to the fit and prices it to exactly zero. That is a stronger, cleaner negative than a tie.

The committed frozen pickle reloads (no refit) to `α=0.95, w_gj=2.0, w_ma=0, w_np=0, thr=0.00201` and reproduces held amp-Spearman **0.073732**, matching the committed JSON to 6 digits.

**Verdict:** the zero-weight is a genuine training optimum, independently confirmed. Not a wiring bug.

## Q2 — Is the "extrasynaptic-null ensemble is uninformative at w=0" explanation correct? OK

The result reports `null_max = null_mean = augmented = 0.0737`, `nulls≥augmented = 50/50`, `p ≈ 1.0`. The stated reason is correct on both legs, and I verified the second one directly:

1. At `w_ma=w_np=0` the augmented twin **is** the synaptic-only twin — the extrasynaptic term is multiplied by zero, so shuffling the layers cannot change any prediction. (Trivially true.)
2. The per-draw full refit **independently drives each shuffled model to `w=0` as well.** I refit the first 5 of the 50 shuffles (seed+1000): **every draw** returns `α=0.95, w_gj=2.0, w_ma=0, w_np=0` and collapses to the exact same synaptic-only twin.

So the null ensemble is a comparison of **identical models**; `p=1.0` is a degenerate tie that carries no information about extrasynaptic structure. **Crucially, the writeup does NOT misread this.** `CELEGANS02_RESULTS.md` has a dedicated section "Why the extrasynaptic-null comparison is UNINFORMATIVE here," explicitly states the models are identical by construction, and warns: *"The null ensemble must NOT be read as extrasynaptic structure was tested against chance and tied."* Correct and honest.

## Q3 — Is the scope / honesty framing correct? OK

The claim is correctly scoped as a **negative for the tested MODEL + DATASET**, explicitly **not** "extrasynaptic signaling is biologically unimportant." The one-line verdict says so verbatim, and the RESULTS doc enumerates every qualifier a reviewer would demand:

- Bentley 2016 is **expression-predicted** (receptor+ligand gene coexpression), **not measured** connectivity or weights — stated in the doc, the JSON `honesty` block, and enforced by `test_extrasynaptic_expression_predicted_not_measured_LABELED`.
- Signs are **not measured**; forced **unsigned positive** modulatory magnitude (explicit default).
- A **single global scalar per layer** is coarse (cannot express receptor-/cell-pair-specific modulation).
- **Linear**, non-state-dependent propagation.
- **n=29** power limit.
- Grid is **non-negative and bounded** `{0, 0.5, 1, 2}`.
- Framed as *localizing* (not dismissing) the extrasynaptic hypothesis, consistent with Randi/Leifer 2023.

No overclaim in either direction. The negative is reported straight.

## Q4 — Leakage / comparability: OK

- **Held identities excluded from training pairs** (`train_ids = eligible − held`), with hard asserts that held ⊆ eligible and held ⊥ train.
- **Excluded from layer-weight SELECTION**: the α/w_gj/w_ma/w_np grid and the sign threshold are fit on `train_pairs` only.
- **Normalization** divides the weight matrix by its spectral radius — a property of the fixed Cook+Bentley structural prior, not of any held response. No leakage.
- **Frozen reload, no refit**: the twin is pickled and reloaded via `AugmentedTwin.load` before scoring held identities; determinism verified.
- **Apples-to-apples**: reuses CELEGANS01's EXACT committed 29 held identities. I rebuilt the split from cache (eligible=174, train=145, held=29) and confirmed the held set is **byte-identical** to CELEGANS01's committed JSON and disjoint from train.

The connectome "knows" the held neuron's anatomical wiring — this is by design (the experimenter knows which neuron is stimulated); the withheld quantity is the biological *response*, which touches nothing but final scoring.

---

## The one correction the director must apply (MAJOR, does not overturn the negative)

**`verdicts.closes_gap_to_stimulus_only = true` in `result_celegans02.json` contradicts the experiment's own honest conclusion.**

- The RESULTS doc headline: *"Does it CLOSE the gap to stimulus-only? **NO** — the augmented twin is identical to synaptic-only and still loses to stimulus-only."*
- The paired decisive comparison `augmented_vs_stimulus_only_amp`: Δ = **−0.055**, CI [−0.116, +0.006], **beats = false**.
- The augmented twin is **byte-identical** to the synaptic-only twin, which the parent CELEGANS01 declared falsified with `twin_beats_stimulus_only = false`.

The `true` arises only from an over-lenient `reaches_stim` definition in `exp_celegans02.py`:

```
reaches_stim = (aug_mean >= stim_mean)  OR  (aug_ci_upper >= stim_ci_lower)   # 0.111 >= 0.097 -> True
closes_gap   = (not augmented_loses_to_stim) AND reaches_stim                  # True AND True  -> True
```

i.e. it fires on **mere CI overlap** even though the point estimate (0.074) is far below stimulus-only (0.129). CI-overlap is the wrong test for "closes the gap." The embedded `interpretation` string repeats the error (`...closes_gap_to_stimulus_only=True`).

**Why MAJOR, not MINOR:** the prose doc is honest, so the headline negative is safe. But any scoreboard/aggregator consuming the JSON verdict would read the **opposite** of the finding on the **primary registered question**. CELEGANS01's analogous verdict was clean (`twin_beats_stimulus_only=false`); CELEGANS02 regressed by introducing this contradictory field. **Recommended fix:** set `closes_gap_to_stimulus_only=false` (and fix the interpretation string) to match the paired decisive test, the doc, and the parent; or, if the lenient semantics are intended, rename the field to reflect CI-overlap and add an explicit `closes_gap=false`. The defensible value is **false** — the augmented twin is identical to a twin already found to lose to stimulus-only.

## Minor notes (none block the verdict)

1. **`edges_name_indexed_to_cook` reports RAW edgelist rows, not unique pairs.** JSON says MA=2626 / NP=8931; the binary matrices have 1952 / 7078 unique directed pairs (the CSVs carry multiple ligand/receptor rows per pair that binarize to one). Immaterial (w=0) but could overstate layer density — label it, or also report unique-pair counts.
2. **Self-loops in the extrasynaptic layers.** MA has 12, NP has 43 diagonal self-edges that would enter the propagation operator when w>0; the shuffle forbids *creating* new self-loops but leaves existing ones. Immaterial here; flag for the registered signed/weighted follow-up.
3. **n=29 power.** `augmented_vs_stimulus_only_amp` CI grazes 0 → "fails to beat," not "proven strictly worse." The doc already states this; keep it crisp (and consistent with the MAJOR fix).
4. **Strong leakage test skips without the local cache** (bounded CI). On a clean checkout only structural flags are asserted. Acceptable; I ran it with the cache present (passed).

## What I verified myself (log)

- `pytest tests/test_celegans02.py -q` → **12 passed** (incl. the strong computational leakage + frozen-no-refit check; local gitignored cache present).
- Rebuilt the reused split from the CELEGANS01 cache: eligible=174, train=145, held=29; **held ⊥ train**; held set **byte-identical** to CELEGANS01's committed JSON.
- Loaded Bentley MA/NP: binary, name-indexed to Cook, nonzero (1952 / 7078 unique directed pairs). Confirmed forcing `w_ma`/`w_np` > 0 **changes** P (max |ΔP| up to 0.025) → layers are wired in.
- Full training-grid sweep: global argmax `α=0.95, w_gj=2.0, w_ma=0, w_np=0` (obj 0.40676); best-with-extrasyn 0.40120; objective strictly decreases as extrasyn weight rises → **`w=0` is a real optimum**.
- Reloaded the committed frozen pickle (no refit) → held amp-Spearman **0.073732**, matching the JSON.
- Refit 5 shuffled-extrasynaptic nulls → **all** collapse to `w=0` (identical synaptic-only twin) → confirms the `p=1.0` null is a degenerate tie of identical models.
- Confirmed `cache/` gitignored, no bulk data committed, and **no git drift** to any experiment/test/results/doc/manifest.

**Verdict: the honest NEGATIVE STANDS; the zero-weight is a REAL training optimum (layers genuinely wired in, extrasynaptic structure actively worsens the training fit); the vacuous-null explanation is CORRECT and honestly labeled; scope/honesty framing is CORRECT. No BLOCKER. One MAJOR: reconcile the contradictory `closes_gap_to_stimulus_only=true` verdict in the committed JSON with the honest NO. Four MINOR.**

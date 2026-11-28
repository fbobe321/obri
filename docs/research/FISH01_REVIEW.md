# FISH01 — Independent Review

**Experiment reviewed:** EXP-FISH01 — Fish1.5 (clem_zfish1) same-animal structure→function; registration-reliability gate + Gate-4 reproduction + (gate-blocked) held-out-RESPONSE prediction (PRD_CAUSAL_TWIN Flagship B).
**Reviewer role:** OBRI Independent Reviewer (CAUSAL-TWIN §Scientific-Gates + PRD v2.3 §9). Did NOT implement; adversarial scrutiny; did not edit the experiment, result JSON, tests, scoreboard, PRDs, or any other experiment.
**Date:** 2026-11-18 · **Env:** `.`, `.venv/bin/python` · **Commit under review:** `da31f9b` (scoreboard `ca2774f`).
**Inputs read:** `experiments/EXP-FISH01/{exp_fish01.py, result_fish01.json}`, `tests/test_fish01.py`, `docs/research/FISH01_RESULTS.md`, `data-manifests/fish15_zenodo19231045.yaml`, `docs/SCOREBOARD.md` (row 109).

## Bottom line

**The gate-STOP STANDS, and the exploratory held-out-response NEGATIVE STANDS exactly as labeled.** The registration-reliability gate correctly refuses to certify single-cell structure→function within the bounded budget; the held-out-response prediction test is honestly recorded as EXPLORATORY/gate-blocked (`claim_accepted=False`), and its preserved weak negative (real connectivity r=0.025 does not beat the class-matched null; 35.7% of nulls ≥ real) is correctly scoped and not overstated into "the connectome has no value."

**No BLOCKER, no MAJOR. Four MINORs, none of which change the verdict.** I reproduced every committed number exactly from the local `/tmp/fish01_cache` artifacts (gate residual, unambiguous fraction, Gate-4 counts, and the real-vs-null prediction numbers), confirmed `8/8` pytest pass myself, and found no git drift to any protected file.

| Check | Severity | One-line |
|---|---|---|
| 1 Gate-STOP honest (not too strict / not too lenient) | **OK** | STOP is conservative and non-cherry-picked; fails on n<20 budget AND 0.40 ambiguity; surrogate is pessimistic → cannot hide a positive. |
| 2 Exploratory negative labeled + leakage-free | **OK** | `claim_accepted==gate_passed` enforced & tested; no self-loops; held-out excluded; fixed window; nulls at equal budget; class-matched null is a fair labeled generic. |
| 3 Honesty boundary (observational / predicted-synapses / calcium≠spikes / different-fish) | **OK** | All boundaries present in code, JSON, RESULTS, and scoreboard; no mind-upload/memory/identity creep. |
| 4 Sample provenance of the n=10 gate subsample | **MINOR** | Deterministic lowest-fid prefix (blind to residual, good) but a convenience sample, not spatially random — state this. |
| 5 STOP is primarily budget-determined (n<20) | **MINOR** | Gate can't pass at n=10 regardless of quality; keep "budget-limitation, not bad-registration" framing crisp (RESULTS already mostly does). |
| 6 Weight-shuffle null exceeds real | **MINOR** | wnull median 0.028 > real 0.025 — note it so the negative is not read as surprising. |
| 7 Scoreboard row status | **MINOR** | Row 109 still says "PENDING INDEPENDENT REVIEW" — director should flip to reviewed. |

---

## What I reproduced myself (log)

- `pytest tests/test_fish01.py` → **8 passed** (I ran it; I did not trust the 8/8 claim). All 8 are real assertions (gate present+enforced, gate pass-rule strictness on a synthetic borderline input, no self-loops, held-out-value-exclusion on a synthetic ring, real-vs-null computed, Gate-4 present, no bulk data committed).
- Re-ran `registration_gate`, `directed_counts`, `gate4_matrix`, `prediction_test` on the committed `/tmp/fish01_cache` artifacts (`cells.json`, `dff.json`, `func_centroids.jsonl`). **Every committed number reproduced to full precision:** scale 0.8357, aligned residual median 5.328 µm, inter-soma spacing 6.514 µm, residual/spacing 0.8179, nearest 8/10, unambiguous 0.40, gate_passed False; Gate-4 709 edges / 990 synapses, MI→MI exc 21, into-MI inh 152 vs exc 48, contra 410 vs ipsi 106; prediction n_imaged 97, testable 70, real r 0.025427, pop-avg 0.010898, class-null median −0.001063, p(null≥real) 0.35667, beats_baselines False. **No self-loops in the directed graph.**
- Confirmed the n=10 gate subsample is **exactly the 10 lowest functional_ids** among the 97 cells with a digit `functional_id` and an EM soma (cached fids `[476,615,665,785,1234,1252,1308,1556,1587,1799]` == lowest-10 of 97). It is a deterministic ascending-fid prefix, **blind to residual quality → not cherry-picked**.
- `git status` on `experiments/EXP-FISH01/`, `tests/test_fish01.py`, `docs/research/FISH01_RESULTS.md`, `docs/SCOREBOARD.md` → **clean** (no drift). Cache `/tmp/fish01_cache` is gitignored and uncommitted (manifest-declared).

## Check 1 — Is the gate-STOP honest? OK

The gate pass rule is `passed = (n ≥ 20) and (frac_unambiguous ≥ 0.6)` (`exp_fish01.py:254`). At n=10 the gate **cannot** pass on sample size alone, and separately `frac=0.40 < 0.6`. Three adversarial angles:

- **Too strict (surrogate under-fits the true ANTs warp)?** The alignment is a 7-param global Umeyama similarity (scale 0.836), an explicit **crude surrogate** for the authors' 1.75 GB nonlinear `ANTs_dfield_inverse.nii.gz` warp (out of budget). A nonlinear warp would only *shrink* residuals, so the 5.33 µm residual is an **upper bound** → the gate is **pessimistic**. Crucially this pessimism is in the honest direction: it can only *withhold* a claim, never manufacture one. It cannot be hiding a positive, because the independent prediction test — which does not use the centroids at all — is already a **negative**.
- **Too lenient (claiming "same brain" on 10 cells)?** No. The experiment claims only (a) the `functional_id → neuron_<N>` h5 indexing is correct and (b) the two artifacts are the *same brain related by ~similarity* — both justified by residuals collapsing 400 µm → 5.33 µm under a 7-param fit. It explicitly does **not** certify each cell's assignment as unambiguous; that is exactly what is STOPPED. The distinction is drawn correctly in both JSON and RESULTS.
- **Cherry-picked sample / used to avoid a reportable result?** No. The subsample is the deterministic lowest-fid prefix (verified), blind to residual. And nothing reportable is suppressed: the registration-independent **Gate-4 connectivity reproduction is reported** (709 edges, the published MI recurrent-excitation + interhemispheric-inhibition motif), and the prediction test **is reported** as an exploratory negative. The STOP withholds only the *validated single-cell structure→function* label, which the evidence does not support.

**Verdict:** The "BORDERLINE/UNDER-IDENTIFIED → STOP" call is the correct, disciplined outcome — neither too conservative (it still reports the weaker honest claims) nor masking a real claim (the prediction test is negative regardless of the gate).

## Check 2 — Exploratory negative: labeled and leakage-free? OK

- **Enforcement traced.** `main()` sets `pred["status"] = "ACCEPTED" if gate["gate_passed"] else "EXPLORATORY_GATE_BLOCKED"` and `pred["claim_accepted"] = bool(gate["gate_passed"])` (`:416-417`). With `gate_passed=False` this yields `EXPLORATORY_GATE_BLOCKED` / `claim_accepted=False`. `test_registration_gate_enforced` asserts `claim_accepted == gate_passed` and, when failed, `status == "EXPLORATORY_GATE_BLOCKED"` and `claim_accepted is False`. The gate genuinely gates the claim.
- **No held-out-value leakage.** `directed_counts` excludes self-loops (`t != cid`) → a neuron is never among its own predictors (verified: no self-loops). `predict(j, inputs[j])` uses only partners i≠j. The population-average baseline `np.mean([amp[i] for i in imaged if i != j])` excludes j. The class-matched null `cm(j)` draws replacements from `by_class[cls(i)]` with `x != j`. The response window `WIN = slice(40,120)` is fixed a-priori (asserted in the test), not fit.
- **Baselines fair / equal budget.** The class-matched null preserves edge **count** and synapse **weights**, shuffling only the *identity* of each presynaptic partner within its functional class — a fair "labeled generic" that isolates connectome-specific information beyond class. Real r=0.025 sits inside the null (median −0.001, p97.5=0.177; **35.7%** of nulls ≥ real) and `beats_baselines = (r_real > p97.5(cmnull)) and (r_real > r_pop)` = False. Honest.
- **70/97 testable stated honestly.** Only 70 of 97 imaged neurons have ≥1 *imaged* presynaptic partner; RESULTS flags that most partners are unimaged so any connectome signal they carry is **untestable** here. The negative is explicitly scoped: "no advantage at this bounded scale with this simple model, not that the connectome has no predictive value in principle" — mirroring the CELEGANS01 scoping discipline. Not overstated.

## Check 3 — Honesty boundary: OK

All required boundaries are present and consistent across `exp_fish01.py` (honesty block), `result_fish01.json`, `FISH01_RESULTS.md`, the manifest, and the scoreboard row:
- **Observational, not causal** — `design_axis`, docstring, RESULTS headline, scoreboard ("held-out RESPONSES/neurons, NOT held-out interventions").
- **Synapses PREDICTED, size ≠ functional weight** — honesty "not" block ("NOT synaptic-weight recovery … synapses PREDICTED, size!=weight").
- **calcium ≠ spikes** — present.
- **Different-fish not collapsed** — the independent whole-brain EM `biorxiv 2025.06.12.659365` is flagged as a DIFFERENT fish in both honesty block and manifest (`different_fish_not_collapsed`).
- **No mind-upload / memory / identity creep** — "NOT memory/identity … NOT mind-upload" present; no such language anywhere.
- **CAVE-auth volume NOT used, no bulk download, no large data committed** — provenance flags + manifest `auth_gated_NOT_used`; `test_no_bulk_data_committed` enforces no `.h5/.hdf5/.zip/.nii/.swc` and <1 MB per committed artifact.

## MINOR findings (do not block)

1. **Gate subsample is a fid-ordered prefix (MINOR-4).** The n=10 centroids are the lowest-10 functional_ids, selected by `for fid in sorted(fids)` under a 90 s budget — deterministic and **blind to residual quality** (good, not cherry-picked), but it is a *convenience* sample, not a spatially-random one; regional packing-density correlation with low fids is unquantified. Recommend stating "lowest-fid prefix, blind-to-residual" explicitly so readers do not assume spatial randomness.
2. **STOP is primarily budget-determined (MINOR-5).** Because the rule requires n≥20, the gate cannot pass at n=10 *regardless* of unambiguity; the 0.40 fraction is secondary. The honest reading is "insufficient independent sample within budget," not "registration is bad." RESULTS largely frames it this way; keep that crisp and avoid any reading of "40% unambiguous" as evidence the authors' registration is poor.
3. **Weight-shuffle null exceeds real (MINOR-6).** `weight_shuffle_null_r_median = 0.0284 > real 0.0254` — real connectivity does not beat even its own weight-shuffle. This strengthens (not weakens) the negative; worth a one-line note so it is not read as an anomaly.
4. **Scoreboard status (MINOR-7).** Row 109 still reads "PENDING INDEPENDENT REVIEW [da31f9b]." Director should update it to reflect this review (gate-STOP and exploratory negative both STAND).

*(Already adequately disclosed, not scored as a defect:* the Umeyama similarity is fit **in-sample** on the same 10 pairs it is evaluated on, giving a mild *optimistic* bias to the residual — RESULTS notes "fit on the same points → mild downward bias." This partially offsets the global-vs-nonlinear pessimism; net direction is small and ambiguous. No action required.)*

## Corrections for the director (none block the verdict)

1. Flip scoreboard row 109 from "PENDING INDEPENDENT REVIEW" to reviewed: **gate-STOP STANDS; exploratory negative STANDS as labeled; no BLOCKER/MAJOR.**
2. Optionally add to RESULTS §Limitations one clause: the n=10 gate subsample is the **lowest-functional_id prefix** (deterministic, blind-to-residual, but not spatially random), and the gate fails the n≥20 budget guard **independently** of the 0.40 ambiguity fraction.
3. Optionally note in the prediction table that the weight-shuffle null median (0.028) itself exceeds real (0.025).

**Verdict: the registration gate-STOP STANDS and the exploratory held-out-response NEGATIVE STANDS exactly as labeled (`claim_accepted=False`). Honesty boundaries intact. No BLOCKER, no MAJOR; four MINORs. pytest 8/8 (reviewer-run); all committed numbers reproduced from cache.**

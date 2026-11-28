# NLRAW_REVIEW — Independent Review of EXP-NLRAW01 & EXP-NLRAW02

**Reviewer:** independent (did NOT run the experiments). Adversarial-but-fair.
**Date:** 2026-11-19. **Scope:** OBRI NL-DATA01 Phase C — two PROVISIONAL Neuralink
Compression-Challenge raw-data experiments. **Mode:** read-mostly; this review commits only
`docs/research/NLRAW_REVIEW.md` + `experiments/EXP-NLRAW_REVIEW/findings.json`. No experiment,
result, test, or scoreboard file was modified (verified clean after a deterministic re-run).

Review covers Phase E (scientific critique, reproduced from the local data where possible) and
Phase D (targeted prior-art / novelty with verified citations).

---

## Top-line verdicts

| Experiment | Verdict | Novelty |
|---|---|---|
| **EXP-NLRAW01** (signal characterization) | **RESULTS STAND** — sound, honestly labeled, refs verified | **Textbook / not novel** (not claimed novel) |
| **EXP-NLRAW02** (information retention, OWNER PRIORITY) | **RESULTS STAND & reproduce bit-for-bit; leakage-controlled; honesty strong** — but **headline NOVELTY is OVERSTATED** | **Low / not differentiated** |

**Novelty verdict (overall): LOW / NOT DIFFERENTIATED.**
**Partnership recommendation: MODIFY (bordering NO-GO for a "novel contribution" framing).**

No **BLOCKER**. Two **MAJOR** (both novelty / framing, not correctness). Five **MINOR**.

---

## Phase E — scientific critique

### 1. Test suites — actual result
```
.venv/bin/python -m pytest tests/test_nlraw01.py tests/test_nlraw02.py -q
=> 22 passed (11 + 11) in ~0.7 s
```
**All pass.** Caveat (MINOR m2): the suites run in **0.69 s** and **never open the zip** — they
assert the committed result JSONs for internal consistency + required labels, plus synthetic
numeric safeguards on the helper functions. "11 passed" is a **consistency/label guard, not a
numeric reproduction** of the pipeline on real data. The real numbers must be (and were, below)
reproduced by running the experiment scripts.

### 2. Reproduced headline numbers (from the local zip / deterministic re-run)

- **Native 10-bit — CONFIRMED INDEPENDENTLY (not via their code).** I counted distinct `int16`
  levels over all 743 files: **exactly 1,023** (= 2¹⁰ − 1). Range −32768…32767; adjacent step
  ≈ 64 (956 gaps = 64, 64 gaps = 65) → a uniform 10-bit grid across full scale (65535 / 1022 ≈
  64.06). Mean per-file entropy **6.27 bits/sample** (doc: 6.29 on test-eval halves). Matches.
- **R² ladder — CONFIRMED (deterministic re-run reproduces every value bit-for-bit).**
  raw→lossless = 0 (bit-exact); raw→events full-waveform R² = **0.068**; best spike-shape R² =
  **0.655**; events→counts waveform R² negative at all bin widths (−0.03…−0.10); events→counts
  spike-shape R² = **0.0**.
- **Equal-bit hybrid — CONFIRMED (re-run reproduces exactly).** At matched 16 bits/event,
  **ΔR² = +0.1132, bootstrap 95% CI [+0.0558, +0.1656]** (excludes 0); P=4 near-tie ΔR² = −0.0097.
  `split_hash 9b9a42be6516bf36` stable; 120 train / 80 test disjoint.

The experiment is fully deterministic (seed=0); a fresh run overwrote the result JSON with a
byte-identical file, which I then restored. **Nothing failed to reproduce.**

### 3. Leakage audit — PASS (no leakage found)

- **Disjoint split:** `perm[:120]` train / `perm[120:200]` test; disjointness asserted in code.
  (543/743 files go unused — a bounded-compute choice; MINOR m5.)
- **Held-out time:** per-file detection σ (robust MAD) is fit on the **first** half and detection
  + all metrics run on the **second** half — in both the TRAIN fit loop and the TEST eval loop.
- **TRAIN-only fits:** mean template, PCA shape basis, PCA-coefficient quantizer ranges, and the
  amplitude quantizer range are all fit on **TRAIN files only**, then applied to TEST. No test
  data enters any fit or normalization.
- **Equal-bit comparison is bit-accounting-fair:** same detected events, same shared ISI-timing
  cost, matched **per-event payload** (16 bits both). Crucially, the R7 **shape** sweep uses only
  the per-event PCA coefficients — the 0.42 bits/sample power-envelope is **excluded** from the
  shape ΔR² and is used only for the separate PSD/background-power claim. So the headline ΔR² is
  not inflated by envelope bits.

**One honest caveat on fairness (MINOR m1):** the R4 comparator **saturates** — a single
amplitude scalar cannot consume more than ~10 bits, so R4 is flat at ~0.655 for every P ≥ 8 while
R7 keeps gaining with more PCA coefficients. The ΔR² is therefore really *"per-event SHAPE coding
is more bit-efficient than amplitude-only coding"* — a fair and real question, but calling P=16 an
"equal budget head-to-head" slightly flatters R7, because R4 cannot spend the budget. The doc does
show the saturating sweep table and preserves the P=4 near-tie, so this is a framing nit, not a rig.
(Also MINOR m4: `budget_within_tolerance` is trivially true — both sides equal `ev_rate × 16` by
construction — so that "check" cannot fail.)

### 4. Is the hybrid advantage honestly scoped? — YES

Both required scoping points are present in NLRAW02:
- (i) For pure **waveform** preservation, the simple baselines already suffice **because the data
  is natively 10-bit** — lossless (R1, ~2.24×, bit-exact) and 10-bit uniform quantization
  (RMSE ≈ 0.6 ADU, PSD log-corr ≈ 1.000) preserve essentially everything measurable. The verdict
  and `preserved_negatives` state the hybrid is **not** a blanket win and does not need to beat
  them there.
- (ii) The hybrid helps **specifically at the sparse event budget** and **needs > 1 PCA
  coefficient** (P=4 / K=1 is a near-tie / slight loss, explicitly preserved as a negative).

No overstatement of the *hybrid tradeoff* itself. (The overstatement is about *novelty* — see
Phase D / MAJOR below, which is a different axis.)

### 5. Honesty boundary — CONFIRMED (stated, not violated)

Entropy/reconstruction-error ≠ biological information/cognition; PROVISIONAL (two byte-identical
mirrors = internal consistency, official source 404, no official checksum); single-channel int16
ADU (µV unknown); candidate threshold crossings ≠ sorted neurons — **all explicitly stated** in
both docs and the result JSON, and in the provenance manifest. Data is gitignored, not tracked,
not redistributed (verified: `git check-ignore` hits; no `.wav`/`.zip` tracked; SHA re-verified).
**Honesty is the strongest part of this work.**

---

## Phase D — prior-art / novelty (verified citations only)

**Verified via Crossref / public Neuralink challenge materials (2026-11-19):**

- **Neuralink Compression-Challenge spec** — the public N1 spec explicitly states **1024
  electrodes @ ~20 kHz @ 10-BIT resolution**, **lossless**, **>200×** target. (Quoted in public
  mirrors, e.g. the `n1-codec` README; corroborated by press, CBC.)
- **Nason et al. 2020**, *A low-power band of neuronal spiking activity dominated by local single
  units improves the performance of brain–machine interfaces*, **Nature Biomedical Engineering**,
  DOI `10.1038/s41551-020-0591-0` — spiking-band power vs threshold crossings; what reduced
  representations retain/discard.
- **Trautmann et al. 2019**, *Accurate Estimation of Neural Population Dynamics without Spike
  Sorting*, **Neuron**, DOI `10.1016/j.neuron.2019.05.003` — threshold-crossing representations,
  waveform-shape vs rate, information retained without sorting.
- **PLOS ONE 2014**, *Strategies for High-Performance Resource-Efficient Compression of Neural
  Spike Recordings*, DOI `10.1371/journal.pone.0093779` — **PCA spike-waveform feature
  compression at fixed bits/spike** (e.g. a few PCA coefficients × N bits) for implants; the
  modern PCA-compression recording ASIC literature (e.g. 28 nm event-driven recorders) operates
  at exactly the "~4 PCA coeffs × 6 bits = 24 bits/spike" point R7 occupies.

### Mapping each NLRAW headline to the literature

1. **"Data is natively 10-bit" (labeled NEW).** **Already DOCUMENTED** by Neuralink's own
   challenge spec (10-bit ADC). The empirical 1,023-level count is a clean *confirmation* of a
   published fact — valuable as verification, **not a discovery**. → **MAJOR M1** (the "NEW" label
   is misleading for a partnership contribution).
2. **"Information lost raw → events → counts."** **Established** iBCI / spike-sorting result
   (Nason 2020 on spike-band vs threshold crossings; Trautmann 2019 on what threshold-crossing
   reps keep; broad iBCI decoding reviews). Not novel.
3. **"Equal-bit PCA shape coding beats amplitude-only."** **Established** in implant
   spike-compression (PLOS ONE 2014 and the PCA-compression ASIC line). Per-event PCA shape
   coefficients as a compact, bit-efficient spike representation is the *standard rationale* of
   that field. Not a new method.

### What (if anything) is genuinely new

Only the **packaging**: a predeclared, leakage-controlled, reproducible head-to-head
quantification (with a bootstrap CI over held-out files) of the information ladder and the
equal-bit shape-vs-amplitude tradeoff **on this specific provisional corpus**. That is good
verification/engineering hygiene — **not** a differentiated scientific contribution.

**Novelty verdict: LOW / NOT DIFFERENTIATED.**

---

## Issue classification

**BLOCKER:** none. (Nothing is wrong: numbers reproduce, no leakage, honesty intact, data handled
per ToU.)

**MAJOR**
- **M1 (NLRAW02, novelty-overstatement):** the native-10-bit "Headline finding 1 — NEW" re-derives
  Neuralink's **published** 10-bit ADC spec. Reframe as empirical **confirmation**; drop "NEW".
- **M2 (both, novelty):** all headline findings are established in public literature (Neuralink
  spec; Nason 2020; Trautmann 2019; PLOS ONE 2014 + implant-compression ASICs). As a *contribution*
  it is not differentiated. Cite the prior art explicitly and re-scope as verification/baseline.

**MINOR**
- **m1:** equal-bit R4 saturates; state it at the headline.
- **m2:** tests don't touch the data (0.69 s); clarify they are consistency guards, numbers come
  from running the experiment script.
- **m3:** events→counts spike-shape R²=0 is definitional, not measured — label it.
- **m4:** `budget_within_tolerance` is trivially true by construction.
- **m5:** only 200/743 files used (59 test files with events, 2,252 pooled events) — modest
  coverage; state it.

---

## Recommendation for a Neuralink partnership contribution: **MODIFY** (bordering **NO-GO**)

**Reasoning.** The engineering is sound — reproducible to the bit, leakage-free, honestly bounded,
and ToU-compliant. That is real and worth keeping. But the owner's bar is a **differentiated**
contribution, and on that bar this work does not clear: the native-10-bit result re-derives
Neuralink's own published spec, and the information-ladder + equal-bit PCA-shape-vs-amplitude
results re-derive established iBCI and implant spike-compression literature. There is **no
BLOCKER** (nothing is incorrect) but also **no differentiated science**.

- **NO-GO** on presenting these two experiments as a *novel* Neuralink partnership contribution.
- **MODIFY** path if the work is to be used at all: (a) drop the "NEW"/novelty framing and cite
  the prior art above; (b) re-scope explicitly as an honest, reproducible, leakage-controlled
  **verification / baseline** on provisional single-channel data; (c) for a genuinely
  differentiated contribution, move to where the open questions actually are — the **multi-channel
  array**, **behavior-linked**, and **sorted-unit** regime (cross-channel structure, decoding, and
  the 1024-channel array), none of which single-channel provisional snippets can address.

---

### Review method (reproducibility of this review)
```
# tests
.venv/bin/python -m pytest tests/test_nlraw01.py tests/test_nlraw02.py -q        # 22 passed
# independent native-10-bit (distinct int16 levels corpus-wide + step + entropy)
#   -> 1023 levels, step ~64, entropy 6.27 bits/sample
# deterministic re-run (then restore committed JSON)
.venv/bin/python experiments/EXP-NLRAW02/exp_nlraw02.py                          # reproduces exactly
# citations verified via Crossref; Neuralink 10-bit spec via public challenge materials
```

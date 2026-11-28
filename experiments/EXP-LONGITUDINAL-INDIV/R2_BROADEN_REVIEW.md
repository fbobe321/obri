# R2-BROADEN — Independent adversarial review (subject-generality upgrade)

**Reviewer:** independent adversarial (LLM/analysis + light-CPU only; recompute-from-artifacts, diff, git).
**Target:** `R2_BROADEN_RESULT.md` + `artifacts676/r2_broaden_result.json` (result commit `78488bc`), frozen under
`PREREG_BROADEN.md` + `confirm_676_broaden.py` (freeze `ccd1950`).

## VERDICT: GO-WITH-QUALIFICATION

The result is **integrity-clean** — the structural ceiling was genuinely pre-disclosed score-blind, the freeze
precedes scoring, the scorer is byte-identical to the frozen richer scorer, and all six admitted cohorts pass the
frozen floor with HD-shuffle collapse. **But "SUBJECT-GENERAL" must NOT be adopted as a standalone claim.** It is a
pre-stated *internal verdict label* satisfied by N=2 scorable new subjects of ONE dataset / ONE region (ADn) / ONE
modality (1P calcium). Promote the result only with the corrected wording in §"Exact claim wording" below:
**5-subject within-dataset replication**, cross-dataset/region/modality generality **PENDING** — not a blanket
"subject-general individual-specificity" claim.

**Single most important reason:** every integrity check passes and the replication is real and clean, but the
pre-stated "all scorable pass" rule has a structurally-capped denominator of **2** (and those 2 are the
highest-session, highest-power subjects), so "SUBJECT-GENERAL" overclaims generality that the data cannot reach.

**Was the structural ceiling genuinely pre-disclosed score-blind? YES.** (The key integrity question — see §1.)

---

## 1. The structural ceiling — PRE-DISCLOSED SCORE-BLIND (not a post-hoc denominator reduction)

This is the decisive integrity question, and it passes on three independent lines of evidence:

- **The ≥8-session threshold pre-exists the broaden test.** `if shape[1] < 8: continue` lives at line 254 of
  `confirm_676_richer.py` **frozen at `5140cb1`** (the richer-replication scorer, committed well before any broaden
  subject was chosen, and already used for A0670 and inherited by the A0667 fresh confirmation). It was **not**
  invented to exclude the 7-session subjects. The broaden runner (`confirm_676_broaden.py`) reimplements no scoring
  logic — it imports the unmodified scorer and loops the 5 frozen targets.
- **Scorability is derivable from CellReg SHAPE / session-count footprint alone — a structure, not a score.**
  `PREREG_BROADEN §1a` (present verbatim in the frozen `ccd1950` text, byte-identical to the working tree —
  `git diff ccd1950 HEAD` on the prereg is empty) names, BEFORE any score: A0668 (589×19, ≥8) scorable; A0662
  (233×37, ≥8) scorable; A0683 (88×7), A0682 (124×7), A0678 (263×7) structurally unscorable (shape[1]=7 < 8). The
  `shape[1]` session count is an acquisition footprint from the public DANDI manifest + CellReg matrix shape, with no
  identity score involved. The target set itself was chosen by the same score-blind footprint (session count desc,
  then raw size asc) that picked A0667.
- **Both denominators were pre-stated.** `§4` fixes STRICT = passing/5 (hard ceiling 2/5, named in advance) and
  PRIMARY = passing/N_scorable (expected 2). The 2/5 ceiling and the "cannot reach a 4/5 bar on this dataset" scope
  limit were frozen BEFORE scoring, so the clean 2/2 was not manufactured by discovering the 7-session subjects fail.

Conclusion: the denominator reduction follows deterministically from a **pre-existing scorer threshold** and a
**score-blind footprint**, not from any observed identity score. The "all scorable pass" framing is **not
gerrymandered**. (It is, separately, a *weak* generality bar — handled under §5, claim strength, not integrity.)

## 2. Freeze-before-score + byte-identity — PASS

- `git merge-base --is-ancestor ccd1950 78488bc` → **YES** (freeze is an ancestor of the result). Also ancestor of HEAD.
- Freeze commit `ccd1950` touches **only** `PREREG_BROADEN.md` + `confirm_676_broaden.py` (184 insertions, no result,
  no JSON). The result commit `78488bc` is the **first** commit containing any score for these subjects.
- `confirm_676_richer.py` is **byte-identical** to `5140cb1` (md5 `eb16e665…` on both; `diff` empty). The broaden
  runner differs from the richer scorer only as a thin wrapper (target list), reimplementing no floor/null/bootstrap.
- Floor unchanged: gate A (obs > null_mean + 5·SD) and gate B (boot-CI-lower ≥ 1.5× within-band chance) are the
  `a071dc1` floor, embedded in the byte-identical scorer.
- `git log -S` on all five target IDs: first appearance in the experiment is at the **freeze** `ccd1950` (A0668 also
  appears earlier at `2226a0c` only inside PREREG_FRESH's score-blind 14-subject footprint table — not a score).
  **None were scored before the freeze.**

## 3. Recompute of the two passing subjects — PASS (arithmetic reproduced from the committed JSON)

Gate A = obs_top1 > null_mean + 5·null_sd; Gate B = boot_ci95_lower ≥ 1.5 × within_band_chance; HD control =
relfloor0 HD-shuffle fold < 1.5×. All six admitted cohorts clear A and B at the **CI lower bound** and collapse
under HD-shuffle:

| subject | cohort | obs | null_mean+5SD (A) | CI-lo vs 1.5×chance (B) | HD-shuffle fold | pass |
|---|---|---|---|---|---|---|
| A0668 | 448×40 (largest) | 0.1717 | 0.0659 ✓ | 0.1487 ≥ 0.1004 ✓ | 1.35 ✓ | ✓ |
| A0668 | 589×19 | 0.1379 | 0.0653 ✓ | 0.1246 ≥ 0.0951 ✓ | **1.46** ✓(thin) | ✓ |
| A0668 | 347×16 | 0.1989 | 0.0903 ✓ | 0.1782 ≥ 0.1257 ✓ | 1.33 ✓ | ✓ |
| A0662 | 233×37 (largest) | 0.4396 | 0.1037 ✓ | 0.3963 ≥ 0.2059 ✓ | 1.15 ✓ | ✓ |
| A0662 | 86×20 | 0.4293 | 0.1349 ✓ | 0.3611 ≥ 0.2403 ✓ | 1.34 ✓ | ✓ |
| A0662 | 100×15 | 0.3637 | 0.1296 ✓ | 0.3287 ≥ 0.2096 ✓ | 1.21 ✓ | ✓ |

z vs null = 39.8–122.7 (far past the 5-SD bar). Folds 2.17–3.20. Numbers match `R2_BROADEN_RESULT.md` exactly.

**The 1.46 HD-shuffle margin (A0668 589×19) is thin but NOT load-bearing.** Even if that cohort were disqualified for
a marginal control, A0668 still PASSES: its largest cohort (448×40) collapses comfortably (1.35) and satisfies rule
part (1), and 2/3 remaining cohorts (448×40, 347×16) clear = 67% ≥ 50% for part (2). So A0668's subject verdict is
robust to the one marginal cohort. A residual HD-shuffle fold of 1.46 does mean ~46% of the identity structure
survives HD destruction on that cohort (non-HD residual), which is worth noting but does not change any verdict.

## 4. Leakage — PASS

- **Predict-later-from-earlier intact:** scorer builds rows = query(later) vs cols = ref(earlier) (line 185); ordered
  earlier→later pairs only.
- **CellReg = label only:** stated and enforced; **cross-session reliability EXCLUDED as circular leakage**; only
  within-session split-half reliability is used as a feature.
- **Null calibrated:** within-band shuffled-identity, nperm=2000 primary (500 for the relfloor0 HD-shuffle control).
- **Subjects independent:** A0668 and A0662 are distinct animals from each other and from the three prior subjects.
- No new leakage surface was introduced — the scorer is byte-identical to the already-reviewed richer scorer
  (`R2_RICHER_REVIEW.md`, `R2_FRESH_REVIEW.md`); only the subject inputs changed.

## 5. Claim-strength adjudication (the main output)

Integrity passes, but **"SUBJECT-GENERAL" is not the honest external label.** The evidence is:

- **5 subjects of ONE dataset / ONE region (ADn) / ONE modality (1P calcium).** No cross-dataset, cross-region, or
  cross-modality test exists. "Subject-general" reads as a claim about individuals in general; the data support only
  within-dataset replication.
- **Effective N_scorable = 2 new subjects, and they are the two highest-session subjects** (75 and 72 sessions →
  most statistical power → the easiest cases). "All scorable pass" is therefore a low, structurally-capped bar, not
  a demanding generality test. The agent itself pre-disclosed it cannot reach a ≥4/5-subject bar on this dataset.
- **The three 7-session subjects are UNTESTED, not negative** — generality to lower-data individuals is simply
  unknown, not supported.
- **Signal strength is subject-variable** (A0668 folds 2.17–2.57 / top-1 0.14–0.20 vs A0662 2.60–3.20 / 0.36–0.44).

The agent's own governance (flag for mandatory review, do NOT self-promote, pre-stated scope limit) is exactly
right and is honored here. The internal verdict token "SUBJECT-GENERAL (by the pre-stated rule)" may remain in the
experiment's own records, but the **claim that enters any registry/ledger must be the within-dataset replication
wording** — option (a) of the review brief, which I adopt. A blanket "subject-general individual-specificity" claim
is **not** defensible and is rejected.

### Exact claim wording to adopt (option a)

> **CONFIRMED (first-in-series) HD-tuning individual-identity-persistence signal** on DANDI:001676
> (anterodorsal-thalamus head-direction cells, 1P calcium, up to ~weeks), **now replicated across 5 subjects within
> DANDI:001676** (A0642, A0670, A0667, A0668, A0662) under one pre-frozen rule, HD-shuffle-controlled, null-calibrated,
> predict-later-from-earlier. **Cross-dataset / cross-region / cross-modality generality is PENDING (untested).**
> Signal strength is subject-variable; the within-dataset test is structurally capped at 2 new scorable subjects, so
> a ≥4/5-subject general bar is unreachable on this dataset and would require a different dataset (future work).
> Scope: this is a *necessary condition* for individual reconstruction — **NOT** reconstruction, **NOT**
> identity/consciousness, **NOT** recovery of a neuron's computation.

Maturity: **CONFIRMED, within-dataset multi-subject replication.** Do NOT escalate to "subject-general" or any
general individual-specificity claim.

---

## Bottom line

- **Integrity:** clean. Structural ceiling genuinely pre-disclosed score-blind (≥8 threshold pre-exists at
  `5140cb1`; footprint is score-blind; freeze `ccd1950` precedes scoring `78488bc`; scorer byte-identical; floor
  unchanged; no pre-freeze scoring; no leakage). The ceiling is a real open-data limit, **not** a post-hoc
  denominator reduction.
- **Claim:** **GO-WITH-QUALIFICATION.** Promote as **5-subject within-dataset replication** of the CONFIRMED
  first-in-series signal, with cross-dataset/region/modality generality **PENDING**. Reject blanket "subject-general".

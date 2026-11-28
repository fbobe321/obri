# BWSI Phase II — Independent Scientific Review (§9)

**Reviewer:** OBRI Agent F (independent; did not implement these experiments).
**Date:** 2026-11-17. **Scope:** BWSI-03, BWSI-04 (FLAGSHIP), BWSI-05, BWSI-06.
**Method:** adversarial read of committed code + docs + result JSONs; re-ran both test suites and the
result tables read-only; web-verified a sample of DOIs/numbers via Crossref; probed leakage paths and
the gain-scale prior numerically. **BWSI-07 is still running — NOT reviewed here (follow-up).**

> **Boundary respected.** This review makes no mind-upload / "read a brain's weights" claim and does
> not edit the experiments. It reports findings; the director acts on them.

## Bottom line (per experiment)

| Experiment | Verdict | Severity of worst finding |
|---|---|---|
| **BWSI-03** | **Claims stand** — the W1→W2 dissociation is mechanistically exact (unit-test proven). | MINOR (n=4 CI softness) |
| **BWSI-04** | **Claims stand but need two explicit qualifications** — no leak, no overclaim of the headline (which is anti-overclaim), but the structural-channel fidelity numbers and the one positive S4 result each rest on a favorable, disclosed-but-under-justified modelling choice. | **MAJOR ×2 (qualification)** |
| **BWSI-05** | **Claims stand** — load-bearing numbers + DOIs verify against sources; structural≠functional genuinely enforced. | MINOR (data-hygiene) |
| **BWSI-06** | **Claims stand** — design-only, no fabricated specs/DOIs, effect sizes flagged ASSUMED, Fisher-z arithmetic correct. | OK / MINOR |

**Finding counts:** BLOCKER 0 · MAJOR 2 · MINOR 7 · OK (checks passed with positive evidence) 15.

---

## What I verified myself (log)

- **Ran** `pytest tests/test_bwsi03.py tests/test_bwsi04.py -q` → **10 passed**. The leakage, S0-floor/S5-
  ceiling, non-trivial-inverse, decoy, and release-calibration invariants execute on the real code paths.
- **Re-read** both result JSONs and confirmed every number in the two research docs' tables matches the
  committed `result_bwsi03.json` / `result_bwsi04.json` (e.g. BWSI-04 three_factor S3=0.76, Davidson S4
  cont=0.96 frontier=S4, gain_pattern_corr S3 0.90/0.74, decoy corr 0.44/0.31, decoy-only 0.0, S3<S5
  10/10). No doc-vs-data drift found.
- **Probed the gain-scale prior:** rebuilt the real `gamma1pedc` latent + trained GT for 5 seeds and
  measured the trained-gain std on connected edges. **three_factor: 0.195 (per-seed 0.186–0.201); the
  hardcoded `GAIN_PRIOR_SPREAD = 0.19`** (`exp_bwsi04.py:149`). magnitude_dependent: 0.125. → See
  BWSI-04 Finding 1.
- **Leakage paths probed:** read both barriers (`_assert_no_leakage`, `assert_meas_has_no_latent`,
  `exp_bwsi04.py:419–440`; `ALLOWED_KEYS`/`_assert_no_leakage`, `exp_bwsi03.py:183–224`). Confirmed
  `calib_pairs` (the only channel carrying noisy true functional values) appears **only** in S4's allowed
  set (`ALLOWED_OBS`, `exp_bwsi04.py:286–299`); no latent array reaches a channel below its tier; the
  byte-equality barrier catches a planted `g`. No real leak path found.
- **Crossref DOI + number spot-checks (6):** all resolved, titles/authors/year correct —
  - S04 Tao-Cheng 2007 (`10.1002/cne.21276`): **PSD +70% CA1 / +90% cortex L3 / +23% Purkinje — EXACT** match to doc.
  - S13 Bartol 2015 (`10.7554/eLife.10778`): **"26 distinguishable strengths … 4.7 bits" — EXACT**.
  - S02 Korogod 2015 (`10.7554/eLife.05793`): aldehyde vs cryo ECS reduction — **confirmed** (qualitative; see MINOR).
  - S11 Masugi-Tokita 2007 (`10.1523/JNEUROSCI.2861-06.2007`): SDS-FRL AMPAR number/density — **confirmed**.
  - S01 Song & Fahy 2015 (`10.1016/j.cryobiol.2015.09.003`, PMID 26408851): byline — **confirmed**; attribution note is honest.
  - Davidson & Hige 2023 (`10.1523/ENEURO.0275-23.2023`): per-bouton Ca plasticity, **bidirectional**
    (strong boutons depress, weak potentiate) — confirmed; matches the `magnitude_dependent` premise.
- **Fisher-z sample sizes** in BWSI-06 (`85 / 29 / 13` for ρ=0.3/0.5/0.7) recomputed independently →
  84.9 / 29.0 / 13.4. **Correct.**

---

## BWSI-03 — Synaptic Weight Decomposition

**1. Ground-truth leakage — OK.** The key-set barrier is real, not decorative: `ALLOWED_KEYS`
(`exp_bwsi03.py:183`) is enforced by `_assert_no_leakage` on every `reconstruct_rule` call
(`:232`). W1 stores only the product `w_eff` (`:205`); W2+ store `raw_contacts`+`gain` (`:206–216`).
The scalar level genuinely cannot see the pre/post split — the W1 reconstruction must *infer* bouton
from `w_eff` (`:244`, `_bouton_from`). I planted an illegal key and the unit test confirms rejection
(`test_bwsi03.py:88–93`). **No path for a latent to reach a level below its tier.**

**2. Hidden refitting — OK.** Reconstruction is deterministic from the checkpoint dict; nothing is fit
on the scored held-out memories. GT and reconstructions use the same frozen `make_rule`/protocol.

**3. Richer-is-not-better negative — OK (surfaced honestly).** W3/W4/W5 reconstruct a behaviourally
identical rule to W2 (`test_richer_than_W2…`); storage grows 2→6 floats/edge for zero fidelity gain.
Reported as a negative, not buried.

**4. Statistical uncertainty — MINOR (flag, not fail).** The headline W1→W2 gap for the Davidson rule
rests on **continued fidelity mean 0.855 with 95% CI [0.769, 0.941] at n=4** (one seed 0.972). The CI
**crosses the 0.90 sufficiency bar**, and sign-match is 4/4 at *both* W1 and W2, so the dichotomous
"W1 insufficient / W2 sufficient" is not cleanly separated by the fidelity metric alone at n=4.
*Mitigating:* the underlying mechanism is proven **exactly** (not statistically) — `test_bwsi03.py:109–154`
shows W2 recovers the true bouton and the magnitude-split θ to machine precision while W1's θ is wrong
and its continued-learning error exceeds W2's by >10×. So the gap is mechanistically real even though
the 0.90-threshold crossing is noisy. *Recommended:* raise seeds to ≥8 for the Davidson continued axis,
or state the gap as "mechanistically exact; fidelity-threshold separation marginal at n=4."

**Verdict: claims stand.** The dissociation (scalar reproduces prior response, needs pre/post for
continued learning under a presynaptic-sign rule) is sound and the negatives are honest.

---

## BWSI-04 — Static Biological Checkpoint Reconstruction (FLAGSHIP)

### Finding 1 — the gain-scale prior ≈ the true gain spread (MAJOR, qualification)

**Evidence.** `GAIN_PRIOR_SPREAD = 0.19` (`exp_bwsi04.py:149`) is the fixed "processing-library prior"
that `_recover_gain` (`:452–474`) uses to set the **magnitude** of every reconstructed gain
(`g = 1 + z·spread`, `:474`). I measured the actual trained-gain std on the real circuit:
**three_factor = 0.195 (0.186–0.201 across 5 seeds) — i.e. the prior equals the primary rule's true
gain spread to ~3%.** (For magnitude_dependent it is genuinely mismatched: 0.19 vs 0.125.)

**Why it matters.** The structural channels are therefore *handed* the correct per-instance gain
*magnitude scale* through a constant presented as a generic population prior. Consequences: (a) the
reported structural-channel fidelities (S1–S3) and the "gain magnitude" portion of S4 are partly
**granted, not earned** — real structure without a correctly-matched spread prior would score lower;
(b) it explains why **S3 and S4 are identical for three_factor (both 0.76)** — the prior already supplied
the scale that S4's living calibration would otherwise provide, so the doc's framing "the SCALE is
prior-set (**biased**) until S4 calibration fixes it" (`:458–459`, `:474`) is **inaccurate for the
primary rule**, where the prior is essentially unbiased.

**Not a BLOCKER, and not an overclaim of the headline:** the direction is *conservative* for BWSI-04's
central negative ("pure structure is insufficient, ≤0.76") — a matched prior can only make structure
look *better*, so it cannot manufacture the insufficiency result. The one *positive* claim (S4 for
Davidson) does not depend on it (Davidson's prior is mismatched; its result rests on release
calibration, not gain scale — see Finding 2).

**Correction needed.** Either (i) justify `GAIN_PRIOR_SPREAD` explicitly as a *known reusable-library
population statistic* and disclose that it numerically matches the GT gain std for the primary rule, or
(ii) demonstrate robustness by re-running with a deliberately mismatched spread (e.g. 0.10 and 0.35) and
reporting the structural fidelities — and (iii) drop/qualify the "biased until S4" language for
three_factor. The gain-*pattern* correlation claims are unaffected (pattern ≠ scale).

### Finding 2 — the one positive result rides a favorable, undemonstrated AZ→release coupling (MAJOR, qualification)

**Evidence.** Release probability is generated as `p_rel = 0.72 + 0.50·(az−0.5) + 0.05·N(0,1)`
(`PREL_AZ_COEF=0.50`, `PREL_RANDOM_SD=0.05`, `:141–142`, `make_latent:245–247`), where `az` is exposed
near-cleanly as `az_size` at S3/S4 (`:382–383`, noise `SIG_AZ_HI=0.08`). So a single structural feature
explains ~80%+ of release variance with only a 0.05 irreducible component; S4's 32 paired recordings
then calibrate the `az→release` slope (`reconstruct` S4, `:538–543`). This is *why* S4 reaches
continued-learning 0.96 for Davidson — **the flagship's headline positive result.**

**Why it matters.** BWSI-05's own decisive row (Row H / U2) says release probability has **no
demonstrated static structural correlate** in real tissue. BWSI-04 nonetheless models release as a
strong, low-noise, *calibratable* function of a measurable AZ feature. That is the single favorable
assumption that lets "limited living calibration closes continued learning" succeed in silico; with a
weak or high-variance AZ→release link, 32 pairs would not close it. The experiment discloses the
constants as "documented defaults, not fit to biology" (doc §Preserved negatives, `:148–150`), so this
is **a qualification, not a hidden rig** — but the positive S4 claim is currently stated more strongly
in the headline than its contingency warrants.

**Correction needed.** In the headline/abstract, explicitly tie "S4 closes the continued-learning axis"
to the assumption that AZ structure is a strong, low-noise, calibratable proxy for release — an
assumption BWSI-05 marks NOT-DEMONSTRATED — and ideally show a sensitivity sweep over `PREL_AZ_COEF` /
`PREL_RANDOM_SD` so the reader sees where S4 stops working.

### Other BWSI-04 checks

**3. Ground-truth leakage (check 1) — OK.** Two barriers (`_assert_no_leakage` key-set +
`assert_meas_has_no_latent` byte-equality, `:419–440`), both exercised by `test_no_ground_truth_leakage`.
The only channel carrying noisy *true* functional values (`calib_pairs`) is in S4's allowed set only;
S1–S3 cannot receive it. No latent array reaches a lower tier. The forbidden set
`{g, p_rel, w0_true, bouton_true}` (`:301`) covers the load-bearing latents. **Real, not decorative.**
*Note:* `az` (latent) is intentionally exposed as a structural feature — that is defensible (it encodes
BWSI-05's "AZ size is measurable but its functional meaning isn't"), and the S1–S3 reconstruction never
uses it for release (bouton = capacity only, `:516`); see Finding 2 for the coupling assumption.

**4. Circular / artificially-easy inverse (check 3) — MINOR.** Forward map (softplus × log-normal
fixation + additive, `:342–345`) and inverse (linear-in-log detrend + rescale, `:466–474`) are
genuinely different families; S3 < S5 in 10/10 (verified in JSON). The decoy bites: corr 0.44/0.31 with
true gain yet decoy-only fidelity 0.0, and `reconstruct()` provably ignores it
(`test_decoy_correlated_but_not_exploited`). *Caveat:* the "S3 strictly below S5" boundedness is partly
*enforced by the reconstruction declining to exploit the low-noise `receptor_hi` magnitude* (it rescales
to the fixed prior instead) — i.e. structural boundedness is partly a modelling choice, not purely an
information limit. Conservative direction; worth a sentence.

**5. Hidden refitting (check 4) — OK, with a dead-code note.** S4 fits on 32 random calibration synapses
and scores on behavioural readouts — not a refit on the scored quantity. **MINOR:** `fe_c`
(`func_efficacy`) is collected in the S4 reconstruction (`:527`, `:529`) but never used — harmless dead
code; remove to avoid the appearance that the true per-synapse efficacy is consumed.

**6. Overfitting to generated morphology (check 5) — OK.** Gain is injected into morphology only through
a lossy/noisy/fixation-biased map; the gain-*pattern* recovery (corr→0.90) is therefore partly
tautological but is disclosed as "pattern recoverable, magnitude/release not." Crucially the
**load-bearing** finding — release is not legible from structure — concerns a factor the generator does
**not** inject into morphology, so the central result is not circular.

**7. Missing baselines (check 6) — OK.** S0 anatomy + one population-average efficacy is present and
fails (fidelity 0, sign 2/10 for Davidson); S5 full-state ceiling is exact. Floors are fair.

**8. Multiple independent circuits — OK.** The 2nd circuit (`build_generic_competent`,
`generic_mb.py:66–80`) randomises which KC connects while matching per-column convergence + bouton
distribution — a genuinely independent topology, not a trivial perturbation. 2 circuits × 5 seeds = 10
instances as claimed.

**9. Unreported negatives (check 9) — OK.** three_factor reaches sufficiency on no accessible channel
(best 0.76); retention remains <0.90 even at S4 for both rules; S0 Davidson sign 2/10. All surfaced in
the doc's "Preserved negatives."

**Verdict: claims stand, with Findings 1 & 2 made explicit.** No leakage, no refit, honest negatives,
and the headline is deliberately anti-overclaim. The two MAJORs are about *transparency/qualification*
of (a) the granted gain scale and (b) the favorable release-coupling behind the sole positive result —
not defects that invalidate the frontier.

---

## BWSI-05 — Preservation & Information Loss (matrix)

**1. Unsupported molecular claims (check 7) — OK (verified).** I web-checked 5 load-bearing numbers +
DOIs (see log). **PSD +70/90/23% (S04)** and **26 states / 4.7 bits (S13)** match the source abstracts
**exactly**. **ECS ~6× (S02)** and **SDS-FRL AMPAR counting (S11)** are confirmed in kind. All sampled
DOIs resolve with correct metadata.

**2. Structural ≠ functional — OK (genuinely enforced).** Every row keeps "demonstrably measurable"
separate from "UNKNOWN/not-demonstrated"; Row H (the functional-weight row) is an unbroken
NOT-DEMONSTRATED across all methods and is correctly identified as the decisive gap. The governing rule
("do not infer memory preservation from visible-synapse preservation") is the matrix's conclusion, not a
slogan.

**3. S01 attribution — OK.** Resolved honestly: cites Song & Fahy per PubMed PMID 26408851 + Crossref,
and *notes* (does not adopt) the secondary "McIntyre & Fahy" attribution. Confirmed the byline via
Crossref.

**4. MINOR — data hygiene.** (a) `summary_counts.verified = 27` and every source carries
`verification: "VERIFIED"`, but the machine-readable per-source **`doi` field is populated on only 1/27**
(S01) — the other 26 DOIs live only inside the `citation` free-text string. Not a correctness problem
(DOIs are present and resolve), but a downstream consumer reading `source["doi"]` gets null for 26
sources; recommend back-filling the field. (b) The "~90–100% labeling efficiency" for SDS-FRL is a fair
characterization of the method lineage but the precise efficiency figure is not necessarily in
Masugi-Tokita 2007 itself; the doc already caveats that deeper in-text values need full-text re-check —
leave as VERIFIED-from-record.

**Verdict: claims stand.** Numbers and DOIs verify; the structural/functional firewall is real.

---

## BWSI-06 — Living-to-Preserved Design

**1. Unsupported bio claims / fabricated specs (check 10) — OK.** The only DOI in the spec is the
project-verified Davidson & Hige 2023 (confirmed, bidirectional plasticity); all other anchors reference
BWSI-05's S-ids. `instrument_spec_note` restricts to instrument *identity* (no invented model specs);
resolution targets are tied to BWSI-05 achievable-per-modality. No fabricated DOI or spec found.

**2. Effect sizes ASSUMED and flagged — OK.** `governance.biological_validity_claimed=false`,
`is_design_only=true`, `question_A_status="data_blocked"`; the ρ table is explicitly flagged ASSUMED and
the Fisher-z arithmetic (85/29/13) is **independently reproduced correct**. Precedents (PL17 N≈263,
HUM10 n=4 "flagged small") are cited, not fabricated biology.

**3. Release-prob null is an honest designed negative — OK.** M2 `expected_result = "DESIGNED HARD
NEGATIVE … a null is a reportable result"`, consistent with BWSI-05 U2 and the R2 risk. The release side
is specified to be *measured functionally alive* so the failure is quantified, not assumed.

**4. Governance — OK.** Collaborator listing flagged NOT-outreach (owner-gated drafts only); no human/
animal authorization asserted; re-identification gated as a primary metric before any weight claim.

**Verdict: claims stand** for a design-only deliverable. No mind-upload/bio-validity claim; no invented
numbers or DOIs.

---

## Summary of recommended corrections (director to act; I did not edit the experiments)

1. **BWSI-04 Finding 1 (MAJOR):** disclose that `GAIN_PRIOR_SPREAD=0.19` ≈ the true trained-gain std for
   three_factor (0.195); justify it as a reusable-library population statistic *or* show robustness to a
   mismatched spread; drop the "biased until S4" framing for the primary rule.
2. **BWSI-04 Finding 2 (MAJOR):** in the headline, make the S4-closes-continued-learning claim explicitly
   contingent on the assumed strong/low-noise/calibratable AZ→release coupling (which BWSI-05 marks
   NOT-DEMONSTRATED); ideally add a `PREL_AZ_COEF`/`PREL_RANDOM_SD` sensitivity sweep.
3. **BWSI-04 (MINOR):** note the S3<S5 boundedness is partly a reconstruction choice; remove unused
   `func_efficacy` (`fe_c`) from the S4 reconstruction.
4. **BWSI-03 (MINOR):** raise Davidson continued-axis seeds to ≥8, or restate the W1→W2 gap as
   "mechanistically exact; fidelity-threshold separation marginal at n=4 (CI [0.769, 0.941])."
5. **BWSI-05 (MINOR):** back-fill the per-source `doi` field (26/27 currently null in the machine record).

No finding invalidates any experiment's headline. The program-level honesty boundary (in-silico only;
Question A data-blocked; no mind-upload claim) is maintained throughout.

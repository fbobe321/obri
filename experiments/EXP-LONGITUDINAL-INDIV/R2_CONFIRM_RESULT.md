# R2 individual-specificity — CONFIRMATION result (DANDI:001676)

**VERDICT: NOT-CONFIRMED.** The shape-beyond-PD individual-specificity signal remains **EXPLORATORY-POSITIVE**.
Its EXISTENCE replicated decisively (2 subjects, 6 cohorts, above the mismatched-cell null) and it is HD-driven
(clean artifact-control pass), but its effect SIZE is MODEST and does NOT meet the pre-registered de-novo
confirmation floor on any cohort or subject. A real-but-small, honestly-sub-threshold effect — not promoted.

Frozen confirmation prereg: `a071dc1` (de-novo floor + HD-shuffle control, frozen before scoring).
Code: `confirm_676.py`. Results: `artifacts676/r2_confirm_result.json`. Light-CPU, no NEURON.

## De-novo effect floor (frozen before scoring; justification in PREREG_CONFIRM.md)
CONFIRMED-per-dataset requires BOTH: (A) obs top-1 > null_mean + 5·null_SD (vs the within-band shuffled-
identity null); (B) bootstrap-95%-CI lower bound ≥ 1.5 × within-band analytic chance. Primary statistic =
PD-matched-distractor (±45°) tie-fair top-1 on circular-mean (von Mises µ) aligned SHAPE fingerprints,
predict-later-from-earlier. (The broken original g3 was discarded; 0.06 was NOT back-fit.)

## Primary result — all cohorts, both subjects
| subject / cohort | sess | obs top-1 | within-band chance | fold | z vs null | boot CI95 | 1.5×chance | gate A | gate B | PASS |
|---|---|---|---|---|---|---|---|---|---|---|
| A0642 creg409×35 | 35 | 0.239 | 0.119 | 2.01 | 80.2 | [0.173, 0.220] | 0.178 | ✓ | ✗ | ✗ |
| A0642 creg465×20 (discovery) | 20 | 0.213 | 0.154 | 1.39 | 16.5 | [0.178, 0.239] | 0.231 | ✓ | ✗ | ✗ |
| A0642 creg276×15 | 15 | 0.252 | 0.122 | 2.07 | 32.7 | [0.159, 0.225] | 0.183 | ✓ | ✗ | ✗ |
| **A0670 creg183×40 (new subject)** | 40 | 0.227 | 0.147 | 1.54 | 50.5 | [0.207, 0.262] | 0.221 | ✓ | ✗ | ✗ |
| A0670 creg173×19 | 19 | 0.264 | 0.190 | 1.39 | 19.2 | [0.206, 0.282] | 0.285 | ✓ | ✗ | ✗ |
| A0670 creg150×16 | 16 | 0.222 | 0.139 | 1.60 | 22.9 | [0.185, 0.249] | 0.208 | ✓ | ✗ | ✗ |

- **Gate A passes everywhere (z = 16–80):** the residual-tuning-SHAPE (PD held constant by the ±45° distractor
  match) identifies the correct cell FAR above the mismatched-cell null, including in a fully independent new
  subject (A0670, 40-session cohort, z=50). The effect's EXISTENCE replicates robustly.
- **Gate B fails everywhere:** point folds are 1.39–2.07× within-band chance, but the bootstrap CI lower bound
  never reaches 1.5× chance. Several cohorts miss narrowly (A0642-c2 0.173 vs 0.178; A0670-c1 0.207 vs 0.221);
  the discovery cohort misses on point estimate too (1.39×). The effect is MODEST.

## HD-shuffle artifact control (condition 2) — PASSES (signal is HD-driven, not a non-HD artifact)
Fingerprint recomputed from `ROI_dFF` binned by a circularly time-shifted head-direction (breaks ΔF/F↔HD
binding, preserves each signal's own temporal structure + per-cell activity). Same cells, rel-floor 0:

| subject / cohort | normal top-1 (fold) | HD-shuffle top-1 (fold) | reliable cell-sessions normal→shuffle |
|---|---|---|---|
| A0642 creg409×35 | 0.136 (2.3×) | 0.065 (**1.07×**) | 2921 → 590 |
| A0642 creg465×20 | 0.101 (1.46×) | 0.078 (**1.06×**) | 1691 → 380 |
| A0642 creg276×15 | 0.129 (2.3×) | 0.064 (**1.12×**) | 1195 → 195 |
| A0670 creg183×40 | 0.176 (1.65×) | 0.132 (**1.07×**) | 2056 → 331 |
| A0670 creg173×19 | 0.192 (1.41×) | 0.149 (**1.02×**) | 831 → 140 |
| A0670 creg150×16 | 0.191 (1.7×) | 0.138 (**1.14×**) | 890 → 147 |

Under HD-shuffle, identification **collapses to ~chance (fold 1.02–1.14×)** and reliable cell-sessions drop ~5×.
So the individual-identity signal is genuinely HD-tuning-driven — **NOT** explained by a stable per-cell non-HD
artifact (bleed-through / motion / baseline). This caveat is resolved in the signal's favour.

## Verdict rationale (frozen rule, no stretching)
CONFIRMED required the de-novo floor to pass on the discovery cohort AND ≥1 further A0642 cohort AND ≥1 new
subject, plus surviving the HD-shuffle control. The HD-shuffle control PASSES, but the **de-novo floor (gate B)
FAILS on all 6 cohorts across both subjects.** → **NOT-CONFIRMED.** Per the prereg, a modest/failed replication
is a legitimate outcome and must not be stretched into a confirmed claim.

What this IS (honest, positive): the existence of a modest shape-beyond-PD individual-identity signal is now
**independently replicated across two subjects and six registration cohorts** (robustly above the mismatched
null, z=16–80), and shown to be **HD-tuning-driven, not an artifact.** What it is NOT: large enough to clear a
conservative pre-registered effect-size floor (CI-lower ≥ 1.5× within-band chance); i.e. not CONFIRMED.

## Caveats / notes for reviewers
- Implementation nuance: the bootstrap CI is cell-weighted (bootstrap unit = global cell), which centres
  slightly below the pair-weighted point `obs` (e.g. A0642-c2 CI≈[0.17,0.22] vs obs 0.239). Both estimators put
  the effect at ~1.5–2× chance; the discrepancy does not rescue gate B and is disclosed, not corrected post-hoc.
- Gate B is deliberately stringent (CI-lower, not point, ≥1.5×chance). Whether 1.5×CI-lower is the right bar is
  itself a reviewable choice — but it was frozen before scoring and is not relaxed here.
- Scope: 1P calcium, ADn HD cells, 2 subjects, up to ~8 weeks (A0670 40-session cohort). Tuning-fingerprint
  IDENTITY persistence — a necessary condition for individual reconstruction, NOT reconstruction, NOT
  identity/consciousness. No overclaim. Null preserved.

## Recommendation
Keep status **EXPLORATORY-POSITIVE**, now upgraded in confidence on the signal's EXISTENCE (multi-subject
replication + artifact-control pass) but explicitly **sub-threshold on effect size**. Do not promote to
CONFIRMED. Possible routes a reviewer could weigh: (i) richer fingerprints (graded-amplitude + multi-feature,
not shape-alone) to raise effect size; (ii) within-subject pooling for tighter CIs; (iii) re-examining whether
the frozen 1.5×-CI-lower bar is appropriately calibrated (a governance question, not to be self-adjudicated).

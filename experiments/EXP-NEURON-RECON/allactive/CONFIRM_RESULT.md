# RECON-CONFIRM — pre-registered cre-line confirmation (result)

**Does the B1b all-active model-class reconstruction advantage replicate OUT-OF-SAMPLE
on NEW cells, with the Htr3a-vs-rest split frozen in advance?**

## VERDICT

- **PRIMARY (non-Htr3a) — CONFIRMED.** On **11 new non-Htr3a cells** (disjoint from the
  9 B1b cells and the held 30), the shipped all-active model out-reconstructs the
  refit-matched (long-square-fit) AdEx on held-out frozen-noise spike timing:
  **mean ΔΓ_A = +0.152, cell-bootstrap 95% CI [+0.061, +0.263] (separated from 0),
  10/11 positive**, robust to dropping the single dominant cell (drop Pvalb 330080937
  → +0.108 CI [+0.049, +0.175], still separated). This meets every clause of the
  decision rule frozen in `CONFIRM_PREREG.md` (commit `67fd348`) before any model score.

- **Htr3a sub-hypothesis — NOT confirmed (and overturned, honestly).** The B1b post-hoc
  claim that Htr3a specifically *lacks* the advantage was based on **n=2** (equivocal/
  negative). With **8 new Htr3a cells** the subgroup is **positive and CI-separated**:
  **ΔΓ_A = +0.102, CI [+0.050, +0.159], 7/8 positive.** The Htr3a exception was an
  **n=2 artifact**; Htr3a shows the same all-active advantage out-of-sample. This does
  **not** weaken the primary — it **broadens** the model-class result across cre lines.

Frozen pre-registration commit: **`67fd348c01b2d74dd09cffb8584a5a270a605ba4`**
(CONFIRM_PREREG.md + confirm_manifest.json, before any all-active/AdEx model score).

## Corpus (NEW, disjoint; cre-line breakdown)
Enumerated all **107 Allen all-active mouse cells** (template 491455321), fetched **30
new** full triples (ephys NWB + non-superseded SWC + shipped all-active fit.json),
applied the **same model-free Noise-2 reliability filter B1 used** (n_noise2≥3 AND
splitA present AND reliability-ceiling bootstrap 95% CI lower bound > 0).

| | fetched | confirm-eligible |
|---|---|---|
| **Htr3a-Cre_NO152** | 12 | **8** |
| **Pvalb-IRES-Cre** | 6 | 3 |
| **Nr5a1-Cre** | 6 | 5 |
| **Rorb-IRES2-Cre** | 4 | 1 |
| **Scnn1a-Tg3/Tg2** | 2 | 2 |
| **TOTAL** | **30** | **19** (11 non-Htr3a + 8 Htr3a) |

Htr3a yield (8 new valid) decisively closes the B1b n=2 weak point. 11 eligible dropped
by the data-only filter: 8 for n_noise2<3 (only 2 repeats), 2 with 0 Noise-2 sweeps,
1 Nr5a1 lacked ≥4 supra-rheobase long-square steps (no splitA). Reliability-valid gate
rejected 0 of the n_noise2≥3 cells (all real CIs had lower bound > 0).

## Primary test — Option A (all-active vs LONG-SQUARE-refit AdEx), held-out Noise-2 Γ (Δ=3 ms)

| cell | cre | Γ all-active | Γ AdEx-LS | **ΔΓ_A** | Γ template (B) | ΔΓ_B | ceiling | AA %ceil | <MDE? |
|---|---|---|---|---|---|---|---|---|---|
| 330080937 | Pvalb | 0.646 | 0.047 | **+0.599** | 0.415 | +0.231 | 0.886 | 73% | no |
| 333785935 | Pvalb | 0.338 | 0.023 | **+0.315** | 0.196 | +0.142 | 0.494 | 68% | no |
| 323834998 | Scnn1a-Tg3 | 0.244 | −0.008 | **+0.252** | — | — | 0.380 | 64% | no |
| 386049446 | Nr5a1 | 0.218 | 0.041 | **+0.177** | 0.088 | +0.130 | 0.433 | 50% | no |
| 476457450 | Nr5a1 | 0.141 | 0.029 | **+0.112** | 0.077 | +0.064 | 0.190 | 74% | no |
| 386970660 | Nr5a1 | 0.071 | −0.006 | **+0.077** | 0.012 | +0.059 | 0.158 | 45% | yes |
| 354190013 | Scnn1a-Tg2 | 0.097 | 0.034 | **+0.063** | — | — | 0.216 | 45% | yes |
| 483020137 | Nr5a1 | 0.129 | 0.077 | **+0.052** | 0.096 | +0.033 | 0.539 | 24% | yes |
| 479179020 | Rorb | 0.088 | 0.069 | **+0.019** | — | — | 0.359 | 25% | yes |
| 321707905 | Pvalb | 0.441 | 0.424 | **+0.017** | 0.483 | −0.042 | 0.400 | 110%※ | yes |
| 422738880 | Nr5a1 | 0.062 | 0.069 | **−0.007** | 0.091 | −0.029 | 0.475 | 13% | yes |
| 464188580 | Htr3a | 0.161 | 0.054 | +0.107 | 0.147 | +0.014 | 0.594 | 27% | no |
| 475622793 | Htr3a | 0.260 | 0.090 | +0.170 | 0.175 | +0.085 | 0.710 | 37% | no |
| 479220013 | Htr3a | 0.169 | 0.045 | +0.124 | 0.158 | +0.011 | 0.628 | 27% | no |
| 482516216 | Htr3a | 0.310 | 0.056 | +0.254 | 0.182 | +0.128 | 0.743 | 42% | no |
| 475622680 | Htr3a | 0.095 | 0.002 | +0.093 | 0.050 | +0.045 | 0.533 | 18% | yes |
| 481001895 | Htr3a | 0.076 | 0.018 | +0.058 | 0.008 | +0.068 | 0.138 | 55% | yes |
| 474267418 | Htr3a | 0.047 | 0.029 | +0.018 | 0.060 | −0.013 | 0.239 | 20% | yes |
| 478107198 | Htr3a | 0.032 | 0.037 | −0.005 | 0.039 | −0.007 | 0.160 | 20% | yes |

## Aggregates (cell-bootstrap 95% CI, 10k, seed 20261127)

| subgroup | n | **Option A (ΔΓ_A, PRIMARY)** | Option B (ΔΓ_B, held-donor template, secondary) |
|---|---|---|---|
| **non-Htr3a** | 11 | **+0.152 CI[+0.061,+0.263] SEP, 10/11** | +0.074 CI[+0.017,+0.133] SEP, 6/8 |
| **Htr3a** | 8 | **+0.102 CI[+0.050,+0.159] SEP, 7/8** | +0.041 CI[+0.012,+0.075] SEP, 6/8 |
| all 19 | 19 | +0.131 CI[+0.074,+0.201] SEP, 17/19 | +0.057 CI[+0.024,+0.094] SEP, 12/16 |
| non-Htr3a, drop dominant (330080937) | 10 | +0.108 CI[+0.049,+0.175] SEP, 9/10 | — |

Both the refit-matched control (Option A, both models fit on long-square, neither sees
noise) **and** the independent held-corpus population template (Option B, donor AdEx
never sees the new cell) show a CI-separated all-active advantage for **both** subgroups.

## Honest caveats (carried forward, unchanged from B1b scope)
1. **Model-class / morphology fidelity, NOT individual specificity.** The all-active is
   Allen's own long-square feature fit, not refit to these recordings (individual
   specificity stays 0%). Timing Γ only — suprathreshold Vm amplitude is not a pass channel.
2. **Per-cell effects are often small / below individual MDE** (11/19 cells `<MDE`). The
   claim-bearing signal is the **subgroup-level directional effect** (CI-separated,
   17/19 positive overall), not any single cell's magnitude — exactly the B1b "sign
   structure is the robust part" discipline. Magnitude is partly carried by a few Pvalb/
   Scnn1a cells; robust to dropping the dominant one.
3. ※ 321707905's AA%ceiling 110% is the known noisy-low-ceiling artifact (ceiling 0.40,
   both models near it); its Δ is tiny (+0.017, <MDE) — treated cautiously, not load-bearing.
4. Single-cell, somatic, frozen-noise spike timing; mouse cortical; NEURON-9 timing. Not a
   circuit, in-vivo, longitudinal, identity, or consciousness claim.

## Promotion recommendation
This is a **powered, pre-registered, out-of-sample replication on 19 new cells** of OBRI's
first reconstruction positive that survived its decisive control. It **supports promoting
`CLM-NEURON-ALLACTIVE-RECON-DESCRIPTIVE` to a STRONG / ORKB-registerable claim**, in the
**MODEL-CLASS** form and **broadened across cre lines** (the post-hoc Htr3a exception did
NOT replicate and is dropped):

> The biophysical multi-compartment (morphology-based) all-active model class
> out-reconstructs the reduced single-compartment AdEx on held-out frozen-noise spike
> timing (Γ, Δ=3 ms) for mouse cortical neurons, replicated out-of-sample on 19 new cells
> (non-Htr3a +0.152 CI[+0.061,+0.263], Htr3a +0.102 CI[+0.050,+0.159]; surviving both a
> long-square-refit-matched AdEx control and an independent population-template control),
> as **model-class/morphology fidelity, not individual specificity**.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

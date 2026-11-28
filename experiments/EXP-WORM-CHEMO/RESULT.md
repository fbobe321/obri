# EXP-WORM-CHEMO — RESULT: bounded-negative (pre-registered), 2026-11-26

**Verdict: BOUNDED-NEGATIVE / NO-BEAT.** The Cook2019 herm connectome does **not** predict animal-specific downstream chemosensory-evoked response deviations beyond non-structural baselines, held out on unseen herm animals. This was the pre-registered likely outcome; it is preserved and routes to B1. Design + fit-script both passed independent adversarial review (CHANGES-REQUIRED → applied) before this run.

## Numbers (primary = herm test, n=7, residualized metric)
| quantity | downstream_full (163) | downstream_core (141) |
|---|---|---|
| connectome resid mean | 0.008 | 0.005 |
| connectome resid 95% CI (animal-bootstrap) | **[−0.018, +0.032]** (spans 0) | [−0.020, +0.029] (spans 0) |
| sensory-only ridge | 0.057 | 0.057 |
| matched-random (p95) | 0.013 (0.028) | 0.015 (0.029) |
| rank-1/global-mode | 0.008 | 0.004 |
| beats matched-random? | **NO** | NO |
| beats sensory-only? | **NO** (Δ = −0.049) | NO (Δ = −0.051) |
| raw: connectome vs stim-mean | −0.002 vs 0.144 | −0.017 vs 0.126 |

Best-fit propagation α=0.1, w_gj=1.0 (train-only). Male secondary/exploratory (n=6, herm connectome mismatch, not primary): resid 0.037 — noisy, not interpreted.

## Interpretation (honest)
1. **The shared stimulus profile is nearly all the signal.** On the raw metric the stimulus-identity mean reaches 0.144 while the connectome reaches ~0; the residualized metric (which removes that shared profile) was the correct primary — and on it the connectome's animal-specific skill is ~0 with a CI spanning zero.
2. **Count-based structure ≈ random wiring here.** The connectome does not exceed the degree-preserving matched-random null — real Cook2019 wiring carries no more downstream-prediction signal than degree-matched random wiring for this endpoint.
3. **Sensory-only > connectome.** A free linear map from the measured first-hop sensory responses (0.057) *beats* the structured connectome propagation (0.008). So animal-specific downstream information is partially present in the sensory responses, but the **count-based connectome-propagation model is the wrong instrument to read it** — consistent with OBRI's standing conclusion that the binding gap is **measured per-edge functional synaptic efficacy** (M4/L3), not the wiring diagram.

## Significance — convergent negative on a NEW endpoint
This is the first genuinely new endpoint since the strategic pivot (stimulus-locked chemosensory evoked response · individual/animal-specific residual · both-sexes corpus), and it **re-derives the same measurement-limited conclusion** reached independently by receptor-sign, L1, SNSR optogenetic (beyond-first-hop), the amplitude/sign/measured-constrained searches, and the embodied worm. Diverse endpoints → one answer: the inferred, count-based structure is insufficient for held-out functional prediction; the unmeasured per-edge functional weights are the binding constraint. **Strengthens `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED`; does not change it.**

## Honesty invariants
calcium≠spikes · across-animal≠individual · NeuroPAL=identity-not-wiring · Cook2019=generic cross-individual reference (labeled substitution) · a negative here = "this connectome + linear-propagation class fails on this endpoint," NOT "no structural model could ever work" · n=7 herm test is modest power (pre-registered; the effect is not merely underpowered — connectome is *below* matched-random, not just non-significant-positive).

## Provenance / next
- No promotion of any positive (none found). Negative preserved + discoverable.
- **ORKB (staged, WP-F):** add `CLM-WORM-CHEMO-NEGATIVE` as MODEL-PREDICTED/INFERRED supporting evidence under the convergent-negative claim — run via `register_orkb.py`-style ingest on `.20` (ORKB localhost-private; needs the `.20` psycopg2 interpreter).
- Forward path unchanged: the binding gap is owner-gated measured per-edge efficacy (B1).

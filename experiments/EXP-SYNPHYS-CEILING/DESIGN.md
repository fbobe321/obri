# EXP-SYNPHYS-CEILING — design (AWAITING independent design review before run)

**Question:** Of the ~90–99% of per-connection synaptic amplitude that EXP-SYNPHYS-WEIGHTS left unexplained by cell type, **how much is biological-irreducible vs. measurement/trial noise?** I.e. estimate the measurement-reliability CEILING on predictable amplitude variance, and recontextualize the weight result against it.

**Why it matters:** the reconstruction-budget conclusion ("per-connection strength must be measured") only holds if the large residual is *biological* (reproducible across repeats), not just measurement noise. This is the piece the EXP-SYNPHYS-WEIGHTS design review flagged as **not computable on the small DB**. The MEDIUM DB (`AllenSynPhys:r2.0-medium`, 6.9 GB, sha 1213d10e…, registered) carries **2.07M per-pulse amplitude measurements** (`pulse_response_strength`) — median **464 repeated pulses/synapse** across 3,246 synapses — so within-synapse reliability is now estimable.

## Data
- `pulse_response_strength.pos_amp` / `neg_amp`: per-pulse measured amplitude (the repeated measurement).
- `pulse_response` → `stim_pulse` (`pulse_number`, `previous_pulse_dt`, `qc_pass`) → `pair` → `synapse`.
- `pulse_response.ex_qc_pass` / `in_qc_pass`: per-response QC.

## Method (CPU; needs review before run)
1. **Isolate repeated measurements of the SAME quantity (avoid STP confound):** use **first-pulse / recovered-state** responses only — `stim_pulse.pulse_number == 1` OR `previous_pulse_dt` above a threshold (long inter-pulse interval → synapse recovered to baseline). Use the sign-appropriate amp (`pos_amp` for ex, `neg_amp` for in), QC-passing.
2. **Variance components per synapse (restrict to synapses with ≥ N_MIN qc first-pulse repeats, e.g. ≥10):**
   - within-synapse variance σ²_w (trial/measurement noise), between-synapse variance σ²_b (biological).
   - **Reliability / ICC = σ²_b / (σ²_b + σ²_w)** = fraction of a single-trial amplitude that is reproducible; and the **reliability of the per-synapse MEAN** (used downstream) = σ²_b / (σ²_b + σ²_w/n̄).
3. **The CEILING** on predictable variance of the per-synapse mean amplitude = that mean-reliability. Recontextualize EXP-SYNPHYS-WEIGHTS: cell-type held-out R²(=0.071 ex) explains R²/ceiling of the *reproducible biological* variance; the residual splits into measurement-noise (1−ceiling) vs biological-unexplained (ceiling − R²).
4. Report on the MEDIUM-DB synapse set; cross-check the per-synapse mean amplitude vs the small-DB `synapse.psp_amplitude` to confirm consistency.

## Honest risks / to-confirm in review
- **First-pulse selection:** does `pulse_number==1` exist / is `previous_pulse_dt` populated + a defensible recovery threshold? (Confirm in review; fallback = use the longest-`previous_pulse_dt` quartile.) Wrong selection reintroduces STP as "noise," inflating σ²_w and lowering the ceiling (conservative for the "must-measure" claim, but must be stated).
- **Detection-threshold censoring** still applies (detectable connections only) → ceiling is for detectable synapses.
- **Amplitude sign/zeros/denormals** handled as in EXP-SYNPHYS-WEIGHTS (|amp|, drop non-physiological).
- **n̄ heterogeneity:** synapses have 1–2023 pulses; restrict to ≥N_MIN and report n distribution; mean-reliability uses per-synapse n.
- Mammalian ≠ worm (mechanism-testing); reliability is a property of THIS prep/recording, not a universal constant.
- This does NOT re-open EXP-SYNPHYS-WEIGHTS's reviewed result; it CONTEXTUALIZES it. If the ceiling is low (residual mostly noise), the "must-measure" claim weakens and I will say so plainly.

## Outcome
A single interpretable number: the measurement-reliability ceiling on per-connection amplitude, and the biological-vs-noise split of the residual. Then: fit-script → independent script review → run (same discipline; NOT shortcut). Expected (from literature: strong synapses low-CV, weak high-CV): a moderate ceiling, leaving a substantial *biological* residual → supports "measure per-connection," but quantified honestly.

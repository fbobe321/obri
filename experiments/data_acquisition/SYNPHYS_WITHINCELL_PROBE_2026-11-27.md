# SynPhys within-cell synaptic-correlation probe (supervisor, 2026-11-27)

**Why:** a genuinely-new, real-data (no synthetic harness) take on the mission's central question — *how much must you measure?* If a neuron's synaptic strengths to different partners are correlated, measuring a few per cell constrains the rest (lower measurement budget). Pulled as the next eligible REPLENISH item while F2 (synthetic) is held at a design boundary.

**Feasibility (Allen SynPhys medium DB):** 2,094 measured synapses, but sparse per cell — **46 presynaptic cells have ≥3 measured synapses** (max 4–5), 281 have ≥2; similar for postsynaptic (42 with ≥3). So the data supports only an **underpowered** within-cell analysis.

**Result (preliminary, n≈45 cells, NOT promoted):** within-presynaptic-cell **ICC = 0.285** on log|psp_amplitude| (one-way random-effects). I.e. the presynaptic identity explains **~29%** of a cell's synaptic-strength variance; **~71% remains connection-specific** (target-/synapse-specific) even given the source cell.

**Interpretation (honest):**
- Complements the reviewed SynPhys body: per-connection synaptic strength is largely not inferable from cell type (M4 ~7%), richer biology (F1 ~0 gain), OR — now — the **source neuron's own other synapses** (~29%). The majority is irreducibly connection-specific.
- Partial-measurement budget implication: measuring a few of a neuron's synapses constrains its others only modestly (~29%) → does NOT obviate per-connection measurement.
- **Data-limited:** 46 cells with ≥3 synapses is too sparse for a strong standalone claim (wide CIs). A rigorous within-cell / measurement-budget result needs a dataset with many synapses per neuron (open SynPhys doesn't provide it). **This confirms the measured-physiology frontier is genuinely data-limited for this question, not merely untried.**

**Status:** preliminary characterization, NOT an ORKB claim (underpowered). Recorded to show the REPLENISH probe + the honest data boundary. Does not transfer quantitatively to C. elegans (mammalian).

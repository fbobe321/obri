# EXP-CAUSAL2HOP — PROSPECTIVE per-motif model predictions + inter-model divergence

**Date:** 2026-11-22 · **Status:** preparation + computation only. **NO new data; NO outreach; NO commit (director commits).**
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_CAUSAL_2HOP.md` (deliverable #2 — *the most important requirement*).
**Compute provenance:** `causal2hop_predict.py` (reproducible; reads the cached Cook-2019 connectome in
`experiments/EXP-CELEGANS01/cache/frozen_twin.pkl` + the pooled DANDI-001075 responses in
`experiments/EXP-CELEGANS01/cache/trials.npz`), machine-readable dump `predictions.json`.

> **Honesty frame (enforced).** PREDICTION, not reconstruction. `[MEASURED]` = Cook connectome topology, NeuroPAL
> identity, ΔF/F, stim identity, graph hop-distance. `[INFERRED]` = functional edge weights, the polysynaptic
> contribution. calcium ≠ spikes; across-animal pooling by identity ≠ same individual. **The Creamer connectome-LDS
> row is a `[PROXY]`** — the published LDS cannot be fit on the trial-reduced `trials.npz` (needs continuous per-animal
> time-series; `CREAMER_LDS_REPRO.md` §3–4), so its *mechanistic behaviour* (connectome-masked linear multi-hop
> propagation, strictly zero off-connectome, signed) is represented here by the EXP-SNSR-01 `LinearAnatomyIncumbent`
> as the closest runnable analogue, flagged `[PROXY]` throughout. The SNSR-02 bounded-negative is preserved: the twin
> has no demonstrated beyond-first-hop skill on this data — which is itself the source of its distinct prediction below.

---

## 1. The three models and HOW they each predict the silencing effect

The experiment stimulates **A**, reads out **C**, with the connectome-defined intermediate **B** either intact or
**silenced**. Discriminating endpoint = **ΔC = response_C(stim A) − response_C(stim A + silence B)**, reported as the
dimensionless **fractional silencing effect `f = ΔC / response_C(stim A)`** — *the fraction of C's A-evoked response
abolished by silencing B*. This is exactly what the wet experiment yields (ΔF/F of C, B-intact vs B-silenced), so `f`
is the **common currency** in which the three models are compared. Silencing B is modelled as complete node removal
(zero B's row **and** column in the propagation weight matrix; recompute `P = (I − αA)⁻¹ − I`).

| Model | Weight matrix | How it predicts ΔC on silencing B | Characteristic `f` |
|---|---|---|---|
| **TWIN** (SNSR-01 functional twin) | **Dense** `g`-imputed structure→function map (6-coef `g` fit on measured first-hop responses) + measured overwrite | A→C response flows through a **dense** graph (bias/same-class terms give *every* pair a weight); B is one relay among ~300, and a `g`-imputed **direct A→C term survives** silencing. So removing B barely changes C. | **≈ 0** (median **+0.001**, IQR [−0.002, +0.006]) |
| **LDS `[PROXY]`** (connectome-masked linear) | `W = sign(pre)·chem + w_gj·gap`, **strict connectome mask** (zero off-connectome), α=0.95 | A→C has **no direct edge** (masked to 0) — all A-evoked drive at C **must** route through wired intermediates. If B is the (near-)unique wired relay, removing it abolishes most of C's response. | **substantial** (median **+0.224**, IQR [+0.063, +0.586]) |
| **NULL** (anatomy/degree, structure-only) | synapse counts only; no sign, no fit, no propagation | ΔC = B's **structural share** of the parallel 2-hop paths: `f = struct(A→B)·struct(B→C) / Σ_m struct(A→m)·struct(m→C)`. Unique intermediate ⇒ `f`=1; one of many ⇒ small `f`. | **structural share** (median **+0.250**, IQR [+0.067, +0.694]) |

**The divergence is mechanistically real, not a tuning artifact.** The twin's ≈0 prediction is the *direct consequence*
of SNSR-02: its fitted deep responses collapse to the stimulus-only grand mean, i.e. it attributes C's A-evoked
response to diffuse/first-hop/direct structure, **not** to routing through any specific B. The LDS/null, being
connectome-masked, attribute it to the **wired polysynaptic path**. **Silencing B is the measurement that separates
these two accounts** — which is precisely the stratum where all three tied on the observational atlas.

Enumeration over the Cook connectome + DANDI stim set yields **18,789 connectome-defined 2-hop motifs**
(A→B→C wired, A→C **not** monosynaptic, A and B both stimulated identities, C a measured response), of which
**10,421** are feasible (finite divergence, measured A→C readout in ≥2 animals, and at least one fitted model predicts a
real baseline response at C).

---

## 2. TWO discriminating families (compute, not hand-wave)

### FAMILY 1 — TWIN vs {LDS, NULL}: *does the wired path carry the causal signal at all?*
Motifs where **B is the (near-)unique wired intermediate**: LDS and null both predict near-total abolition
(`f`≈0.8–1.0), the twin predicts **≈0**. This is the primary-milestone discriminator (the SNSR-02 stratum).
Example, strongly measured:

| A → B → C | #inter | twin `f` | LDS `f` `[PROXY]` | null `f` | divergence | measured \|ΔF/F(A→C)\| | #animals |
|---|---|---|---|---|---|---|---|
| **RMER → RMEV → RMEL** | 1 | +0.000 | +0.979 | +1.000 | **1.00** | 0.118 | 22 |
| **RMDVL → AUAL → AWBL** | 1 | +0.000 | +0.995 | +1.000 | **1.00** | 0.071 | 22 |
| **AVJR → AVHL → AWBR** | 1 | +0.004 | +0.991 | +1.000 | **1.00** | 0.159 | 16 |
| **AVEL → RMGL → URXL** | 1 | +0.002 | +0.960 | +1.000 | **1.00** | 0.070 | 18 |
| **M3R → NSMR → I2L** (pharynx) | 1 | −0.001 | +0.980 | +1.000 | **0.98** | 0.205 | 14 |
| **M3L → I1L → I3** (pharynx) | 1 | +0.002 | +0.993 | +1.000 | **0.99** | 0.196 | 13 |
| **OLLL → AVER → AVDL** | 2 | −0.000 | +0.924 | +0.955 | **0.96** | 0.077 | 15 |
| **URXL → RICL → AWBR** | 2 | +0.001 | +0.969 | +0.970 | **0.97** | 0.162 | 15 |

**Distinct prospective predictions for FAMILY-1 motifs (committed before measurement):**
- **TWIN:** silencing B leaves C's response to A essentially **unchanged** (`f`≈0; |ΔC| below ~0.01 ΔF/F).
- **LDS `[PROXY]` and NULL:** silencing B **abolishes ~all** of C's response to A (`f`≈1; ΔC ≈ the full measured response, ~0.07–0.20 ΔF/F).
- LDS vs null barely differ here (both ≈1) — FAMILY 1 separates the **twin** from the two connectome-masked models, not LDS from null.

### FAMILY 2 — LDS vs NULL: *is causal flow merely proportional to structural degree, or concentrated by dynamics?*
Convergence-hub motifs (**many** parallel wired intermediates, e.g. the **AVER** command-interneuron hub, #inter=11):
the **null** predicts a **small** drop (B is one of 11 structural paths, `f`≈0.03–0.22), while the **LDS** predicts a
**large** drop (sign/convergence/gain concentrate flow on specific edges, `f`→>1, often with sign structure):

| A → B → C | #inter | twin `f` | LDS `f` `[PROXY]` | null `f` | \|LDS−null\| | measured \|ΔF/F\| | #animals |
|---|---|---|---|---|---|---|---|
| **AVEL → AVAL → URYVR** | 2 | −0.00 | +1.511 | +0.717 | **0.79** | 0.241 | 10 |
| **RIVR → SMBVL → AVJR** | 1 | +0.00 | +0.279 | +1.000 | **0.72** | 0.126 | 11 |
| **AVER → AVKR → AQR** | 1 | +0.00 | +0.298 | +1.000 | **0.70** | 0.048 | 11 |
| **RMEL → OLLR → RMER** | 2 | −0.02 | **−0.270** | +0.375 | **0.65** | 0.094 | 19 |
| **RMEL → RMEV → RMER** | 2 | +0.02 | +1.249 | +0.625 | **0.62** | 0.094 | 19 |
| **ASGL → AIML → AVJL** | 1 | — | +0.250 | +1.000 | **0.75** | 0.093 | 10 |

**Distinct prospective predictions for FAMILY-2 motifs:**
- **NULL:** ΔC ∝ B's structural share — a *partial* drop set by synapse-count bookkeeping.
- **LDS `[PROXY]`:** ΔC can *exceed* the naive share (flow concentrated on B) **or flip sign** (e.g. RMEL→OLLR→RMER: LDS −0.27 vs null +0.375 — the models disagree on whether silencing B **raises or lowers** C, a maximally clean discriminator).
- **TWIN:** still ≈0.
- A clean **sign disagreement** between LDS and null (silencing B *increases* vs *decreases* C) is the strongest FAMILY-2 endpoint because it cannot be explained away by effect-size uncertainty.

---

## 3. The pre-committed reading (which ΔC pattern favours which model)

| Observed silencing effect on C | Favours | Interpretation (data-vs-model, per owner's caution) |
|---|---|---|
| `f` ≈ 1 on FAMILY-1 (C's A-response abolished by silencing B) | **LDS / NULL** over twin | The **wired polysynaptic path carries the causal signal** → the open-data tie was a **data limit** (we lacked the causal measurement). |
| `f` ≈ 0 on FAMILY-1 (C invariant to silencing B) | **TWIN** over LDS/NULL | C's A-evoked response does **not** route through the wired B → connectome-masked structural-propagation models are **inadequate** on this stratum (model/measurement limit; favours extrasynaptic/direct routing). |
| On FAMILY-2: `f` tracks structural share | **NULL** over LDS | Causal flow ∝ structural degree; no dynamical concentration. |
| On FAMILY-2: `f` exceeds share / flips sign vs structure | **LDS** over NULL | Dynamics concentrate (or invert) flow beyond anatomy — connectome-*constrained dynamics* add real predictive content over structure alone. |

**Honest bound (owner caveat, enforced).** A downstream change on silencing B **supports** B's causal involvement; it
does **not** identify every synaptic parameter or prove the exact route. This is **model discrimination on the
polysynaptic stratum, not full reconstruction.** Network compensation, parallel pathways and off-target effects are
controlled in `PROPOSAL.md` §Controls, not assumed away. prediction ≠ reconstruction; necessity ≠ correlation.

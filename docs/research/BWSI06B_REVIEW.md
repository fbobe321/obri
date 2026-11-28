# BWSI-06B — Independent Review #2 (adversarial): Release-Signature Recoverability

**Reviewer role:** independent adversarial reviewer (did NOT implement EXP-BWSI06B). 2026-11-17.
**Artifacts reviewed:** `docs/research/BWSI06B_RELEASE_SIGNATURE_RECOVERY.md`;
`experiments/EXP-BWSI06B/{release_signature_catalogue.json, exp_bwsi06b_power.py, result_bwsi06b_power.json}`;
`tests/test_bwsi06b.py`; context: `docs/research/BWSI05_PRESERVATION_MATRIX.md`,
`docs/research/BWSI06_LIVING_TO_PRESERVED_DESIGN.md`.
**Machine-readable findings:** `experiments/EXP-BWSI06B/review2_findings.json`.
**Independence:** no experiment/PRD/scoreboard/queue file was modified; this review adds two files only.

---

## Bottom-line verdict

**Claims NEED QUALIFICATION (no blocker, no fatal defect).**

- The **in-silico method-validation claim stands**: the recovery statistic is **not circular/leaky**, the
  null is genuinely null, the FPR is calibrated (~0.055, verified), and a **genuine HOPELESS regime
  exists** (power collapses to the FPR floor for weak/heavily-degraded signals) — the key anti-triviality
  evidence is real and reproduces byte-for-byte. Part A's catalogue is literature-grounded and the
  honesty boundary (in-silico/design, `e3_biological=not_evaluable`, Question A data-blocked, no
  mind-upload) is maintained throughout.
- The claim that needs qualification is the **bridge from "the statistic works" to "feasible at
  single-preparation N."** The power test's **unit of analysis is a per-synapse vector of all K=6
  signatures + the postsynaptic factor q + the withheld living Pr, all co-measured on the SAME
  synapse.** That co-measured dataset is **not a demonstrated capability** (Concern 3), and the sim
  additionally treats q as the **sole, perfectly-measured confound** (Concern 2), which can flatter the
  per-synapse recovery relative to biology. These are MAJOR qualifications on the *feasibility reading*,
  not defects in the *method validation*.

---

## Concern 1 — Leakage safeguards in the Part B power simulation — **OK** (with two MINOR notes)

**What I did:** traced `make_dataset` / `recovery_statistic` / `cell_power` line-by-line; re-ran the
test suite (6/6 pass); re-ran the full power script (deterministic, 37 s) and diffed the result against
the committed JSON; recomputed the FPR/hopeless/null statistics from the committed result.

**The statistic is not circular/leaky.**
- The recovery model **never sees the generative parameters.** `recovery_statistic` (line 151-166) fits
  OLS of `zPr[tr]` on `[1, S[tr], q[tr]]` — i.e. supervised regression on the TRAIN labels only. It does
  **not** receive `a`, `b_cross`, `m`, or which columns are planted; `cols=None` feeds **all 6**
  signatures (planted + decoys), so the model must learn the loadings from data. No parameter leakage.
- **Train/test disjoint:** `_split` (145-148) takes a random 60/40 index partition; β is fit on train,
  `pred` is evaluated on the disjoint test split, and the partial-ρ is scored on test (166). Correct.
- **The null is truly null.** Null calibration (186-189) uses `make_dataset(..., m=0)`: every signature
  loads **only on q** (decoy branch, 136-137), so signatures carry **zero Pr information beyond the q
  confound**, and the partial correlation removes q in both the regression and the score. Verified: max
  |null_stat_median| across the surface = **0.0343** (centered at ~0). With `m=0` the argument `a` is
  inert, so τ depends on (N, σ, f) but not on the planted effect — correct construction.
- **Any overfitting bias is absorbed into τ.** τ is calibrated through the *identical* fit→predict→score
  pipeline under the null, so held-out-regression optimism appears in both null and planted blocks and
  cannot manufacture power. This is the right design.

**FPR calibration — verified, matches the claim.** Over the 25-cell (a×N) surface: **mean FPR = 0.0555,
range 0.0233–0.1033** (doc claims "mean 0.056, range 0.023–0.103" — confirmed). Over all 35 cells mean =
0.0514.

**A genuine HOPELESS regime exists (the decisive anti-triviality check) — confirmed.** At `a=0.1`,
power = 0.073 / 0.097 / 0.100 for N=50/100/200 — i.e. **≈ the FPR floor (0.05–0.067)**; planted medians
(0.033–0.054) sit barely above null medians (0.009–0.013). At `a=0.3, f=0.1` power = 0.18. The statistic
is **not trivially positive**; it correctly fails where the attenuated effective correlation
(a·√f/√(1+σ²)) is small. This is the strongest evidence the test is honest.

**MINOR-1 (per-cell FPR excursions).** Two cells run warm: `a=0.3,N=100` → FPR **0.1033**,
`a=0.5,N=200` → 0.090. With B=300 null draws the binomial SE on a true-0.05 realized FPR is ~0.0126, and
τ is itself estimated from only 300 draws (extra variance), so a ~0.10 excursion is ~4 "naive" SE but
plausible once τ-estimation noise is included. The **average** is well-calibrated; the per-cell τ is
noisy. Raising B (e.g. 1000–2000) for the headline cells would tighten this. Not load-bearing.

**MINOR-2 (anatomy-only baseline is a planted signature).** `anatomy_only_statistic` uses `cols=[0]`,
and column 0 is `j<m` → a **planted** signature carrying genuine Pr loading `a`. So
`full_beats_anatomy_frac` is "6 signatures beat 1 real signature," not "signatures beat a pure
size/anatomy confound." It still measures incremental value of the extra signatures, but it does **not**
match the doc/JSON phrase "anatomy-only baseline (AZ area + q only)" as a *confound* baseline — in the
sim AZ-area-col-0 already contains signal. (In the real design AZ area genuinely is a release signature
per Holderith, so this is defensible biologically, but the baseline is weaker than the "must beat the
size confound" framing implies.) Conceptual wrinkle, not a leak.

---

## Concern 2 — Statistical-power assumptions — **OK on flagging; one MAJOR confound gap; MINOR formula**

**Assumptions are clearly flagged (OK).** `a`, `f`, `σ`, `ρ_pq`, `b_cross`, `m/K` are tagged ASSUMED in
the module docstring, the constants block (57-66), the result JSON `assumptions_FLAGGED`, and the doc
§B.2. No biological effect size is asserted as known. This is done well and consistently.

**Min-N arithmetic is internally consistent (OK).** The doc's min-N table (`a=0.7→50, 0.5→100, 0.3→200,
0.2→600, 0.1→not reached`) matches `result.min_N_for_80pct_power_at_reference` exactly, and both are the
first grid point where the simulated surface crosses 0.8 (e.g. a=0.3: N=100→0.49, N=200→0.89). The min-N
grid is coarse (…,150,200,300,…) so "N≈200" means "first tested N≥0.8," which the doc states. Consistent.

**MINOR-3 (attenuation formula is a slightly optimistic approximation).** The reported
`effective_partial_corr = a·√f/√(1+σ²)` reproduces the code exactly (verified: 0.2226, 0.0742, 0.0909
for the checked cells). But the **true** partial corr(sig, Pr | q) carries an extra √(1−ρ_pq²) ≈ 0.954
factor (and a small q-projection variance term), so the reported label **overstates** the real effective
partial correlation by ~5% (e.g. 0.2226 reported vs ~0.212 true at the reference point). This is
**descriptive only** — the power numbers come from the *simulation*, not the formula — so it has **no
material effect** on the surface; worth a one-line caveat if the formula is quoted as the operative
effective ρ.

**MAJOR-1 (uncontrolled latent-size confound is NOT modeled — flatters per-synapse recovery).** The
generator encodes exactly **one** confound: the postsynaptic factor `q`, measured **without error**, and
the planted signal `a` is *defined* as the partial effect beyond `q`. Controlling for `q` therefore
removes the confound *by construction*. Biologically, the user's exact concern applies: a **latent
synapse-size / anatomy variable S** plausibly drives **both** the presynaptic signatures **and** Pr
**and** the postsynaptic receptor count — and receptor count is only a **noisy, partial** proxy for S.
Partialling out the measured `q` then leaves **residual S-mediated covariance** between signature and Pr
that the statistic would read as recovered Pr information. The sim cannot exhibit this because it (a)
collapses "size" into the single variable `q` and (b) measures `q` perfectly. **Implication:** the power
/ min-N surface implicitly assumes the size confound is fully controllable by measuring one postsynaptic
count; to the extent it is not, apparent per-synapse recovery is inflated and the real min-N is larger.
This assumption is *not* among the flagged ones and should be stated. (The BWSI-06 design's "anatomy-only
baseline (AZ area + q)" partially guards this at the *baseline* level, but the primary statistic
partials out only `q`.)

---

## Concern 3 — CO-MEASUREMENT FEASIBILITY — **PARTIAL / largely NO** (the most important check) — **MAJOR**

**The question:** can AZ area, Ca_v2.1 number, Munc13-1, RIM (+ postsynaptic AMPAR count q) be measured
on the **same individual preserved synapse** AND co-registered to that synapse's **prior living Pr**?
The power analysis assumes **yes** (a per-synapse vector of all signatures + q + withheld Pr). I checked
this against the methods literature.

**What I verified (methods reality):**

1. **SDS-FRL is terminal and consumes the membrane.** In SDS-FRL the quick-frozen tissue is
   freeze-fractured, Pt/C-shadowed, then **2.5% SDS solubilizes all unfractured membranes and releases
   the cytoplasm/contents**, leaving only a 2-D replica of **one fracture face**
   ([Springer protocol, Shigemoto lab](https://link.springer.com/protocol/10.1007/978-1-0716-1522-5_19)).
   The 3-D tissue is destroyed. **You cannot then do EM/FIB-SEM, array tomography, ExM, or cryo-ET on
   that same synapse.** The catalogue lists per-signature *alternative* modalities (e.g. AZ area:
   "EM/FIB-SEM, SDS-FRL, array tomo") — but these are **mutually exclusive terminal workflows**; choosing
   a different modality for a different signature means measuring it on a **different synapse**.

2. **Freeze-fracture exposes one membrane leaflet; pre- and post-synaptic faces are separate.** The
   presynaptic AZ (Ca_v2.1/RIM/Munc13-1) and the postsynaptic PSD (AMPAR = q) are on **opposite sides of
   the cleft**. A single fracture plane typically exposes one face; reliably co-counting presynaptic
   release signatures **and** postsynaptic receptor count **q** on the *same* synapse in one replica is
   not a routine demonstrated capability (requires fortuitous cross-fracture). The statistic's per-synapse
   control for q therefore has no guaranteed physical substrate.

3. **Multiplexed SDS-FRL for several PRESYNAPTIC targets on one replica IS demonstrated** (different
   gold-particle sizes), and the fractured AZ face **area** is measurable on the same replica. So the
   **presynaptic top-4 subset (AZ face area + Ca_v2.1 + RIM + Munc13-1)** is plausibly per-synapse
   co-measurable on a single replica face — this is the **strong** part of the design and should be
   stated as the realistic co-measurement unit.

4. **Co-registration of a specific functionally-recorded single synapse into a freeze-fracture replica is
   NOT a demonstrated capability.** FRIL/SDS-FRL replicas are **fragmented, produced by random fracture
   planes, with scarce morphological landmarks**, making it "difficult to target specific cell types or
   neuronal compartments… specifically problematic for the collection and analysis of synapses," and
   relocating the *same* synapse across modalities "remains a significant technical challenge"
   ([CLEM review, PMC4993758](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4993758/); FRIL fragmentation,
   [Front. Neural Circuits 2020](https://www.frontiersin.org/journals/neural-circuits/articles/10.3389/fncir.2020.00009/full)).
   Combining **function + FRIL** has been done only at the **input-pathway level** (optogenetic pathway
   labeling), not single-recorded-synapse resolution
   ([JoVE optogenetic + FRIL](https://www.jove.com/t/53853/)).

5. **The foundational study itself bridged at the population level, not per-synapse.** Holderith et al.
   2012 (doi 10.1038/nn.3137) obtained Pr↔AZ-area from **two-photon optical quantal analysis + correlated
   EM reconstruction**, and Ca_v2.1/RIM↔AZ-area from **SDS-FRL** — **different, mutually-exclusive
   modalities**. All quantities "scale linearly with the active-zone area," i.e. **AZ area is the common
   bridge variable** across separate synapse populations. The literature's own Pr↔signature evidence is
   **population/bridge-level, not a per-synapse co-measured vector.**

**Co-measurement verdict: PARTIAL, tending to NO for the full ladder.**
- *Per-synapse co-measurement of a presynaptic signature subset* (AZ face area + Ca_v2.1 + RIM +
  Munc13-1) on one SDS-FRL replica: **YES, plausible/demonstrated in spirit** (multiplexed immunogold).
- *Adding the postsynaptic AMPAR count q on the same synapse*: **NO / not reliable** (opposite membrane).
- *Adding docked-vesicle count / 3-D AZ area via EM–FIB-SEM on the same synapse*: **NO** (terminal
  modality conflict with freeze-fracture).
- *Co-registering any of it to the SAME synapse's prior living Pr*: **NO — not a demonstrated
  capability** (replica fragmentation + random fracture + tissue digestion destroy the fiducial context
  CLEM relies on; the field bridges via AZ area at population level).

**Implication for BWSI-06 / the power claim (MAJOR).** The multivariate per-synapse recovery statistic
the power test validates — regress withheld Pr on `[sig_1…sig_6, q]` **per synapse**, partialling out
`q` — **presupposes a dataset that current methods cannot produce as specified.** Realistic execution is
forced toward either (i) the **presynaptic multiplexed-SDS-FRL subset** (fewer signatures, no same-face
q, still no demonstrated living-Pr co-registration), or (ii) **population-level inference** where
different signatures/q come from **different synapses** bridged by a common variable (as Holderith did).
Population-level bridging **breaks the per-synapse multivariate design**: you cannot fit a per-synapse
predictor or partial out q per synapse if each synapse carries only one modality's measurement, the
effective per-synapse information drops, and the **N the power curves assume (fully co-measured synapses)
is not the N you obtain.** This **weakens the per-synapse recovery claim** and is **not surfaced** in the
power simulation, whose feasibility verdict (§B.4) reads as if the co-measured vector is a given.

To be fair to the artifact: BWSI-06 §3/§11 R1 already flags single-synapse alive→preserved
re-identification as **unestablished** and the primary methodological risk, and BWSI-06b is explicitly
labeled method-validation with Question A data-blocked. So this is a **known-risk that BWSI-06b's power
framing under-propagates**, not a hidden falsehood. The fix is a qualification, not a retraction.

---

## What I verified myself (log)

- **Tests:** `.venv/bin/python -m pytest tests/test_bwsi06b.py -q` → **6 passed** (exit 0).
- **Power script reproduction:** re-ran `exp_bwsi06b_power.py` → console surface identical to doc
  (a=0.3,N=200 = 0.8933; a=0.5,N=200 = 1.0; a=0.1,N=800 = 0.4967; f/σ sweeps and min-N identical);
  result JSON **byte-identical to the committed file except the `runtime_s` timing field**. I then
  `git checkout`-restored the result file so **no experiment file is modified**.
- **FPR calibration recomputed** from committed JSON: (a×N) surface mean **0.0555**, range
  **0.0233–0.1033** (matches doc "0.056 / 0.023–0.103"); all-35-cells mean 0.0514. Two warm cells:
  a=0.3,N=100 (0.1033), a=0.5,N=200 (0.090) — within ~4 naive SE at B=300 given noisy τ.
- **Hopeless regime recomputed:** a=0.1 power 0.073/0.097/0.100 ≈ FPR floor; planted medians barely above
  null; max |null_stat_median| = 0.0343 (null centered at 0). Anti-triviality confirmed.
- **Attenuation formula recomputed:** reported values reproduce `a·√f/√(1+σ²)` exactly; true partial ρ
  is ~5% lower (√(1−ρ_pq²) factor) — formula marginally optimistic, descriptive-only.
- **Min-N arithmetic cross-checked** against the simulated surface — consistent.
- **Methods literature checked (web, 2026-11-17):** Holderith 2012 (doi 10.1038/nn.3137, PMID 22683683) —
  AZ-area bridge, two-photon+EM for Pr↔area, SDS-FRL for Ca_v2.1↔area (separate modalities); SDS-FRL
  protocol (Springer, Shigemoto lab) — SDS solubilizes unfractured membrane, terminal; CLEM review
  (PMC4993758) and FRIL fragmentation (Front. Neural Circuits 2020) — same-synapse relocation an open
  challenge, replicas fragmented/random; optogenetic+FRIL (JoVE 53853) — function+FRIL only at pathway
  level. DOIs in the catalogue were **not** re-verified exhaustively (Review #1 scope); I spot-checked
  the load-bearing Holderith reference and the methods constraints above.

---

## Recommended qualifications (for the owner/implementer; I did NOT edit the experiment)

1. State in §B.4 that the power surface assumes a **per-synapse co-measured vector (all signatures + q +
   withheld living Pr on the same synapse)** and that this co-measurement + alive→preserved
   co-registration is **not yet a demonstrated capability** (SDS-FRL terminal; pre/post faces separate;
   replica relocation unsolved) — so the min-N figures are **best-case / per-synapse-ideal**.
2. Name the **realistic co-measurable unit**: multiplexed SDS-FRL of the **presynaptic subset** (AZ face
   area + Ca_v2.1 + Munc13-1 + RIM) on one replica face; flag that adding q and EM-only signatures, and
   co-registering to living Pr, requires capability the field does not yet have → a **population-level /
   AZ-area-bridged** fallback that the current per-synapse power model does **not** cover.
3. Add the **latent-size confound** (size drives signatures + Pr + q; q is a noisy proxy) to the flagged
   assumptions, and note that partialling only the measured q can **inflate** apparent per-synapse
   recovery → real min-N larger.
4. Minor: note the effective-ρ formula omits √(1−ρ_pq²); clarify that `anatomy_only` col-0 is a planted
   signature, not a pure confound baseline; optionally raise B for the headline cells to tame per-cell
   FPR excursions.

**No mind-upload claim is made; the in-silico/design + Question-A-data-blocked honesty boundary is
intact.** The method validation is sound and reproducible; the feasibility reading needs the above
qualifications.

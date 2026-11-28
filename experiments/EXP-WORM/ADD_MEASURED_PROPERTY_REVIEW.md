# Independent Adversarial Review — ADD_MEASURED_PROPERTY_DESIGN.md

**Verdict: CHANGES-REQUIRED** (core design sound; the #1 rigged-win threat is cleared; one BLOCKER in the decisive control + a metric/hypothesis mismatch + honesty/attribution fixes must land before any GPU run). Independent reviewer; verified against `gpu/worm_infer.py`, `closedloop/connectome_ns.py`, `EXP-SNSR/snsr01_twin.py`, the DESIGN (40f88ed), INVENTORY (19fcd58), B_NEURAL_INFERENCE.md.

## 1. Rigged-win check (#1 threat) — PASS (with wording fix)
Verified in code: the baseline B applies sign **per presynaptic row only** (`worm_infer.py:142-147`: `sgn` length-N, −1 GABA/+1 else, multiplies `chem_n` on the row axis; `connectome_ns.py:77-81` identical; one global `gsyn_exc`/`gsyn_inh`). B has **zero postsynaptic dependence**. The Fenyves/CeNGEN property (sign set by the POSTsynaptic receptor — glutamate→GluCl inhibitory, cation-GABA excitatory) is a dimension B **cannot represent at all** → candidate (b) is genuinely new, not rigged. (Re-imposing the presynaptic GABA split = candidate (a) WOULD be rigged — excluded.)
- **MINOR-1:** §0 "leaves that information free/fit" is wrong — the postsyn layer is *structurally absent*, not a free param. Correct (it's stronger evidence of non-riggedness).
- **Equal-DOF reality:** sign is NOT an ABC free param in either model (`PARAMS` = the 6 scalars; `sign` loaded fixed). For (b), B and M fit the IDENTICAL 6 free params → M does NOT have fewer DOF than B. §3's "fewer free params" rationale applies to (c)/(d), not (b); for (b) the load-bearing control is the scramble/flip-matched null (structural expressivity), not a DOF audit.

## 2. Placebo sufficiency — INSUFFICIENT as specified
- **BLOCKER-1 (false-GO bias):** §3.1 says scrambles re-fit "same ABC budget"; §5 says null "can use reduced ~60k ABC." Contradiction + a real bug — a weaker fit scores scrambles worse purely from under-optimization → `Δ_scrambled` biased LOW → null shifts down → 95th-pct threshold drops → real `Δ₁` clears too easily → **false GO**. **Fix: identical budget/rounds/draws/keep/seed as M (full ~120k); delete the §5 reduced-60k clause.**
- **MAJOR-1 (flip-matched null):** the real Fenyves pattern *largely agrees* with B's presynaptic signs; the genuinely new content is the MINORITY of edges where the postsynaptic receptor FLIPS the presynaptic default. A global marginal-preserving shuffle destroys presynaptic consistency → a positive could reflect "real pattern is more presyn-consistent than random" (which B already encodes) not "the receptor flips are correct." **Add a flip-matched null:** keep each presynaptic neuron's default sign; permute only which postsynaptic targets carry the receptor-driven deviation (same #flips, random placement). The §3.2 degree/count-matched control does NOT cover this.
- **MAJOR-5 (K):** K≈20 too small for a 95th-pct bar. Use **K≥50 (ideally 100)** for plain + flip-matched + degree-matched nulls; report exact rank-based **p = (#nulls ≥ Δ₁)/(K+1)**.

## 3. Metric ↔ hypothesis mismatch — MAJOR
The property is a SIGN layer, but the GO metric `amp_spearman` is **sign-blind** (`snsr01_twin.py:276-277` takes `np.abs` of pred + meas). Sign affects the held score only indirectly (via how E/I reshapes settled-voltage magnitudes). → a NULL could be a **metric-blindness artifact** ("amplitude metric can't see sign improvements") misread as biology. **Fix:** compute + report a **sign-sensitive secondary readout in the same pass** (signed-response Spearman and/or per-edge sign-agreement vs held functional signs on d=1), and state the primary metric is sign-insensitive so a null is *partly a metric statement*.

## 4. Honesty / attribution — MAJORs
- **MAJOR-2:** "independently-MEASURED" is an overclaim — the sign is **[INFERRED]** (receptor *expression* measured; per-edge sign *derived* via a pharmacology rule). Relabel throughout: *"receptor-expression-derived (INFERRED) synaptic sign — independent modality (scRNA-seq) + independent datasets (CeNGEN Taylor 2021 + Hobert 2024 + Fenyves 2020 rule), distinct from DANDI:001075."* (No circularity with the held set: inputs are independent of the DANDI recordings; shares only presynaptic-NT identity with B, where they agree — the new content is purely postsynaptic.)
- **MAJOR-3:** "beats connectome-only" is hollow unless M also clears stim-only — B=0.0889 is itself **below** stim-only 0.1291. GO(1) only needs M>0.0889, so M could "beat connectome-only" while worse than a grand-mean predictor. **Report M vs stim-only 0.1291 as a gate-adjacent metric;** if M<0.1291, frame as "partially closes the connectome-only shortfall, still below trivial baseline" — never a clean functional win.

## 5. Leakage — PASS (provisos)
Split reuse verified (`worm_infer.py:118-128` disjointness asserted; `leakage_guard` `:482-504` train-objective bit-identical under held corruption). Sign table is external, cannot carry held responses.
- **MINOR-3:** table-independence is structural/asserted, not guard-enforced; require the frozen sign table committed, built with **zero held access**, with a provenance + DANDI-independence log.
- **MAJOR-4 (selection leakage):** running (b)+(c)+(d)+sub-variants all vs the locked held set and declaring GO for whichever wins inflates false positives. **Pre-register (b) as the SOLE primary;** (c)/(d) separately pre-registered secondaries with their own held-once budget + multiplicity correction if >1 primary ever tested.

## 6. Engineering — MINOR-2
Adapter replaces the hottest path (per-edge signed matrices for the per-row exc/inh masks in `_settle` `:163-167`). Require (i) a **batched==serial equivalence unit test** for `MeasuredConstraint`; (ii) a documented sign for the **~71/3709 chem edges Fenyves doesn't cover** (recommend keeping B's presynaptic default → M ⊇ B there).

## 7. First candidate — run (b) connectome-wide receptor sign FIRST; NOT AFD/AIY
(b): dense coverage, equal-DOF clean comparison, plugs into the held-out harness, targets the M5-identified gap (gsyn_inh least-identifiable). AFD/AIY NOT first: its sign is a **Ca²⁺-gated switch** (state-dependent) a static graded model can't represent with a fixed sign (ill-posed); tiny n → negligible amp-Spearman power. Defer AFD/AIY to a later qualitative nonlinearity-validation target.

## Run-readiness: NOT run-ready → CHANGES-REQUIRED (8 fixes, all in-doc, no new data)
1. [BLOCKER-1] scramble budget identical to M (delete §5 reduced-60k).
2. [MAJOR] add sign-sensitive secondary readout; flag primary metric sign-insensitive.
3. [MAJOR-1] add flip-matched null alongside plain + degree-matched.
4. [MAJOR-5] K≥50 nulls; exact rank-based p.
5. [MAJOR-2] relabel "measured"→"receptor-expression-derived (inferred) sign, independent modality."
6. [MAJOR-3] report M vs stim-only 0.1291; no functional-win headline if M<0.1291.
7. [MAJOR-4] pre-register (b) as sole primary; (c)/(d) secondary w/ multiplicity.
8. [MINORs] §0 "leaves free"→"structurally absent"; commit frozen sign table + independence log; adapter equivalence test + uncovered-edge rule.

With these → **GO on candidate (b) only.** A NULL remains a valid, non-damaging bounded-negative (symmetric with M5) PROVIDED the sign-sensitive secondary metric is reported so a null isn't misread as metric blindness.

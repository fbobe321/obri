# EXP-WORM / ADD-MEASURED-PROPERTY — Design: does a receptor-expression-derived (INFERRED) synaptic-sign layer beat connectome-only on held-out prediction?

**Status:** DESIGN ONLY (no run). **P0 (owner 2026-11-23; revised 2026-11-24 after independent review).** Working dir `.`.
**Revision note:** this version closes the 8 CHANGES-REQUIRED points in `ADD_MEASURED_PROPERTY_REVIEW.md` (verdict was: core sound, rigged-win cleared, not yet run-ready). With these fixes the reviewer clears **GO on candidate (b) only**.
**Gates before any run:** (1) the sibling `FUNCTIONAL_MEASUREMENT_INVENTORY.md` names the usable property + provenance; (2) the frozen sign table is committed, built with **zero held-data access**, with a DANDI-independence log; (3) the `MeasuredConstraint` adapter passes its batched==serial equivalence test. **Director commits this md (this agent does not commit, does not run, downloads no new data).**

> **One-line thesis.** The three-way convergence (M4 no-crawl / M5 below-baseline / SNSR-02 + CAUSAL-TWIN) says the count-based connectome *under-predicts function*. This experiment is the **controlled, leakage-safe test** of the next claim: that adding a **receptor-expression-derived (INFERRED) postsynaptic synaptic-sign layer** — a structure the connectome-only model cannot represent at all — **improves held-out prediction over the connectome-only model, and does so because of the REAL receptor-derived sign pattern** (not merely because *any* sign structure is imposed). A null is a valid, informative outcome — provided the sign-sensitive secondary metric is reported (§2), because the primary metric is sign-blind.

> **Honesty label (binding, applies throughout).** The added property is **NOT per-edge measured.** It is **receptor-expression-derived [INFERRED] synaptic sign**: CeNGEN single-cell RNA-seq *measures* which receptor subunits each postsynaptic neuron expresses (Taylor et al. 2021; Hobert lab updates), and a **pharmacology rule** (Fenyves et al. 2020: glutamate→GluCl = inhibitory, cation receptor = excitatory; GABA→cation = excitatory, etc.) *derives* the per-edge sign. So this is an **independent MODALITY (scRNA-seq)** from **independent DATASETS (CeNGEN + Hobert + the Fenyves rule)**, distinct from the DANDI:001075 functional recordings — but the per-edge sign is *inferred*, not measured. Never write "independently-measured synaptic weight/sign" for this property.

---

## 0. What the "connectome-only" model (B) can and cannot represent (read first)

The M5 forward model (`gpu/worm_infer.py::Forward`, mirrored in `closedloop/connectome_ns.py`) is not a pure wiring diagram, but its sign structure is **presynaptic-row only**:
- chemical vs gap channels (Cook-2019 counts), degree-norm;
- a **presynaptic** GABA-vs-non-GABA sign applied on the row axis (`worm_infer.py:142-147`: length-N `sgn`, −1 GABA / +1 else, multiplies `chem_n` by presynaptic identity; one global `gsyn_exc`/`gsyn_inh`);
- six globally-fit edge-CLASS scalars (`Gl, gsyn_exc, gsyn_inh, ggap, Vth, kw`) tuned by ABC on TRAIN identities.

**Key structural fact (corrects the previous draft's "B leaves that info free/fit"):** the **postsynaptic** contribution to synaptic sign is **STRUCTURALLY ABSENT from B** — B has *zero* postsynaptic dependence; it cannot express "glutamate is excitatory onto neuron X but inhibitory onto neuron Y." It is **not a free parameter** B declines to fit; it is a dimension B's forward map cannot represent. Candidate (b) supplies exactly that postsynaptic layer.

**Equal-DOF (important for the control logic):** sign is **not an ABC free parameter** in either model — `PARAMS` is the six scalars; the sign matrix is loaded fixed. For candidate (b), **B and M fit the IDENTICAL six free params** → M does **not** have fewer degrees of freedom than B. So the "reduced-DOF could help" worry does **not** apply to (b); the load-bearing control for (b) is the scramble / flip-matched **null** (does the *real* sign pattern beat random sign patterns of equal structure?), not a DOF audit. (The DOF audit matters only for the pin-a-parameter candidates (c)/(d).)

> Re-imposing the *presynaptic* GABA split (candidate (a) at GABA-vs-non-GABA resolution) is already in B → that would be a rigged win and is **excluded** as a primary.

---

## 1. The core comparison (leakage-safe) and the GO rule

**Two models, identical except the receptor-derived sign layer.**

| | **Connectome-ONLY baseline (B)** | **Connectome + receptor-sign layer (M)** |
|---|---|---|
| Wiring | Cook-2019 counts (chem/gap), degree-norm | identical |
| Sign structure | **presynaptic-row only** (GABA split); no postsynaptic term | **per-edge sign** `s_ij ∈ {+1,−1}` from the frozen receptor-derived table; uncovered edges fall back to B's presynaptic default (§6) |
| Six edge-class scalars | fit by ABC (same prior box) | fit by ABC (**same prior box, same six free params** — equal DOF) |
| Fitting data | TRAIN identities only (committed split) | TRAIN identities only (committed split) |
| Primary scorer | `snsr01_twin.amp_spearman` (sign-BLIND; exact scipy; per held id) | identical |
| Secondary scorer | signed-response Spearman + per-edge sign-agreement (§2) | identical, same pass |
| Held set | the locked 29 held identities | identical, never tuned on |

- **Split:** reuse the committed EXP-SNSR-01 / EXP-CELEGANS01 **≈145-train / 29-held (174-eligible)** IDENTITY split, reconstructed bit-for-bit by `load_data()` (`worm_infer.py:118-128`, disjointness asserted). **Never fit on the locked held set.**
- **Registered bars (do not re-derive):** stimulus-only **0.1291**; connectome-only edge-class model **0.0889** (held, posterior-mean θ); SNSR-01 *fit* functional twin **0.1515** (reference ceiling — itself fit, not an independent-sign model).
- **Leakage guard (binding):** run `leakage_guard()` (`:482-504`, train-objective bit-identical under held-row corruption) for **every** variant and log it. The receptor-sign table is external and cannot carry held responses; still assert `train ∩ held = ∅`.

**Primary metric:** held-out per-identity amplitude-Spearman (`amp_spearman`), paired over common scored held identities (`paired_delta`, 2000-boot paired bootstrap). **This metric is SIGN-BLIND** (`snsr01_twin.py:276-277` takes `np.abs` of both pred and meas) — sign affects it only *indirectly*, through how E/I reshapes settled-voltage magnitudes. See §2.

**GO rule — candidate (b), all four must hold:**
1. **Beats connectome-only on held-out:** `Δ₁ = M_held − B_held > 0` with paired-bootstrap 95% CI excluding 0.
2. **Attributable to the REAL receptor sign (decisive):** `Δ₁` exceeds the **flip-matched null** (§3) — reported as an exact rank-based **p = (#nulls ≥ Δ₁)/(K+1) ≤ 0.05**, K≥50. Also report the plain and degree-matched nulls.
3. **Gate-adjacent bar (anti-hollow-win, MAJOR-3):** report `M_held` against **stim-only 0.1291**. Because `B=0.0889 < 0.1291`, "beats connectome-only" is **not** a functional win on its own. If `M_held ≥ 0.1291` → genuine (clears the trivial baseline). If `0.0889 < M_held < 0.1291` → frame strictly as *"partially closes the connectome-only shortfall, still below the trivial stimulus-only baseline"* — **never** a clean functional-win headline.
4. **Sign-sensitivity evidenced (anti-metric-blindness):** the sign-sensitive secondary readout (§2) is reported in the same pass, so a null can be correctly attributed between "metric can't see sign" and "sign doesn't help."

A result passing (1) but not (2) is **NOT a GO** (it would be "any imposed sign structure helps"). A GO (1∧2∧3∧4) is a consequential positive → **independent adversarial review** before any claim.

---

## 2. Sign-sensitive SECONDARY readout (MAJOR — the primary metric is sign-blind)

Because `amp_spearman` discards sign, a sign-layer experiment scored only on it risks a **metric-blindness artifact**: a null could mean "sign improvements are invisible to the amplitude metric," not "sign doesn't help biology." Mandatory, computed in the **same forward pass** as the primary, on held-out identities:

- **(S1) Signed-response Spearman:** Spearman of *signed* predicted response vs *signed* measured DF/F (drop the `np.abs`), per held identity, paired vs B. Captures whether the receptor sign improves the *direction* of predicted responses.
- **(S2) Per-edge sign-agreement on d=1:** on first-hop (d=1) held pairs with a confident measured sign (reuse `snsr01_twin.meas_sign`, thr=0.10), fraction of edges where the model's predicted response sign matches the measured sign, M vs B. Directly tests the receptor layer's own claim.

**Stated explicitly in the writeup:** the **primary GO metric is sign-insensitive**, so a null on the primary is *partly a metric statement*; the secondary readouts (S1/S2) are what reveal whether a real sign improvement exists but is amplitude-invisible. S1/S2 are **reported, not gated** (they have their own leakage-safety — signed held responses enter only final scoring, same as the primary).

---

## 3. Nulls — what makes a win ATTRIBUTABLE (BLOCKER + MAJOR-1 + MAJOR-5 fixed)

Each null **re-fits the six free params with the IDENTICAL ABC budget, rounds, draws, keep, and seed schedule as M** (full ~120k: 40k round-0 + 4×20k, keep 800) — **no reduced-budget nulls** (a weaker fit would score nulls artificially low → `Δ_null` biased down → false GO). **K ≥ 50 (target 100)** draws per null type. For each, report the exact rank-based **p = (#nulls ≥ Δ₁)/(K+1)**.

1. **Flip-matched null (PRIMARY control — MAJOR-1).** The real receptor-derived pattern *mostly agrees* with B's presynaptic sign; its genuinely new content is the **minority of edges where the postsynaptic receptor FLIPS the presynaptic default.** So the decisive null **keeps each presynaptic neuron's default sign and permutes only WHICH postsynaptic targets carry the receptor-driven deviation** (same number of flips, random placement among that presynaptic neuron's targets). This isolates "the *real* flips are correct" from "the pattern is merely more presynaptically-consistent than random" (which B already encodes). **This is the null GO rule (2) is scored against.**
2. **Plain marginal-preserving scramble.** Shuffle the full per-edge sign pattern preserving the +/− marginal. Reported for context (a global shuffle destroys presynaptic consistency, so it is a weaker, non-primary control).
3. **Degree/count-matched scramble.** Permute signs only within synapse-count / degree strata. Guards against sign correlating with connection strength / hub-ness.

All nulls use the same split, scorer, and leakage guard as M.

---

## 4. Pre-registration & multiplicity (MAJOR-4 — selection leakage)

- **Candidate (b) — connectome-wide receptor-derived sign — is the SOLE PRIMARY**, pre-registered here against the locked held set with ONE held-once evaluation. The GO decision uses (b) only.
- **Candidates (c) and (d)** (§5) are **separately pre-registered SECONDARIES**, each with its **own held-once budget**. If more than one primary is ever promoted, apply a **multiplicity correction** (Bonferroni/Holm over the number of primary held-evaluations) to the GO p-threshold. Running (b)+(c)+(d)+sub-variants all against the locked held set and declaring GO for whichever wins is **forbidden** (it inflates false positives).

---

## 5. Candidate properties and how each enters as a CONSTRAINT

### (b) Receptor-expression-derived (INFERRED) postsynaptic sign — **SOLE PRIMARY, run FIRST**
- **Source/independence:** CeNGEN scRNA-seq receptor expression (Taylor 2021 + Hobert updates) × the Fenyves 2020 pharmacology rule → per-chem-edge sign. Independent modality + datasets; distinct from DANDI:001075. Per-edge sign is **[INFERRED]** (see honesty label).
- **How it enters `Forward`:** build a per-edge signed chemical matrix `Wc_signed[i,j] = chem_n[i,j]·s_ij` and route `s_ij>0` through `(Eexc−V)`, `s_ij<0` through `(Einh−V)` in `_settle` (`:163-167`), replacing the per-row exc/inh masks. The global `gsyn_exc/gsyn_inh` scalars stay **free** (overall gain still fit); only the per-edge sign *pattern* is imposed. **Equal DOF to B.**
- **Why first (vs AFD/AIY etc.):** dense connectome-wide coverage; equal-DOF clean comparison; plugs straight into the held-out harness; targets the M5-identified gap (`gsyn_inh` was the single least-identifiable param — postsynaptic receptor sign is exactly what disambiguates whether a glutamatergic/cholinergic edge is inhibitory). **AFD/AIY are explicitly NOT first:** their functional sign is a Ca²⁺-gated, state-dependent switch a *static graded* model cannot represent with a fixed sign (ill-posed), and n is tiny → negligible amp-Spearman power. Defer to a later qualitative nonlinearity-validation target.

### (c) Measured per-neuron conductances / graded dynamics (patch-clamp / VC) — SECONDARY
- Promote `Gl` (and `Vth, kw`) from global scalar to a **per-neuron vector**; **fix** the electrophysiologically-characterized cells (inventory supplies list + citations) to patch-clamp values via a pre-registered normalized-unit calibration; leave the rest free. Here M *does* pin params → run the DOF audit and the plain/degree-matched nulls. Narrow coverage → expect a small, localized Δ; report the relevant stratum and be honest about power.

### (d) A well-measured small circuit's functional weights — SECONDARY
- **Fix** the sign+gain of a directly-characterized circuit's edges (inventory to name) to measured functional values; score held-out on identities within/downstream. Local, interpretable, small-N.

### (a) Finer presynaptic NT sign — admissible only if strictly finer than B's GABA split; folded into (b) (receptor layer already needs NT identity). Not a standalone primary (would be rigged at the GABA resolution).

---

## 6. Engineering (MINOR-2 — adapter correctness + uncovered edges)

- **Engine reuse:** `gpu/worm_infer.py` (`Forward` + ABC-SMC + held scorer + leakage guard) and `gpu/worm_batch_sim.py` (batched==serial to ~1e-6). Add a minimal, reviewable `MeasuredConstraint` adapter that (i) builds the per-edge signed matrix from the **frozen** receptor-sign table, (ii) for (c)/(d) imposes the pinned params and drops those ABC dims, (iii) exposes `scramble(mode, seed)` for the plain / flip-matched / degree-matched nulls.
- **Adapter equivalence test (required before run):** a **batched==serial equivalence unit test** for `MeasuredConstraint` (float64 max_abs_diff ~1e-12, matching the existing `worm_batch_sim`/`worm_muscle_fit` convention), since the adapter replaces the hottest signed-matrix path.
- **Uncovered-edge rule (required):** for the **~71 / 3709 chem edges Fenyves does not cover**, **keep B's presynaptic default sign** → guarantees **M ⊇ B** on sign coverage (M can only add postsynaptic information, never remove B's). Documented in the frozen table.
- **Frozen table provenance (required, MINOR-3):** commit the frozen sign table built with **zero held-data access**, plus a provenance + **DANDI:001075-independence** log (inputs: CeNGEN/Hobert expression + Fenyves rule + Cook wiring; no DANDI recording touched).

---

## 7. Honest framing (owner's nuance — binding)

- **Connectome-only insufficiency does NOT prove synaptic sign is the sole missing ingredient.** Held-out prediction is also bounded by **sensory transduction, body mechanics / calibration, neuromodulation (extrasynaptic/peptidergic), model structure (static graded vs state-dependent), and unit calibration.** Attribution to the receptor-sign layer comes **only** from the flip-matched null (§3) — never by assumption.
- **A NULL is a valid, informative result — but read it correctly.** Because the primary metric is sign-blind (§2), a primary null must be interpreted jointly with S1/S2: (i) if S1/S2 also show no improvement → the inferred sign (at this coverage/rule) does not carry the missing functional info, redirect to other properties/denser data or the other contributors above; (ii) if S1/S2 *do* improve but the amplitude primary does not → the improvement is real but amplitude-invisible, a **metric** statement, not a biology refutation. Either way a clean bounded negative, symmetric with M5; the convergence is **refined, not refuted**.
- **Behaviour ≠ neural reconstruction; a derived-sign layer ≠ biological validity.** Imposing receptor-derived sign makes the forward map more biologically *constrained*, not *proven correct*. Primary eval stays the held-out DANDI neural atlas; behavioral kinematics (A3 loop + activity-gated score) are a **secondary, non-gating** readout only.

---

## 8. Compute (reuse the GPU-batched ensemble runner; checkpointed, leakage-safe)

- **Per-model cost:** one ABC fit = 40k round-0 + 4×20k ≈ **120k forward evals ≈ ~55 min on one RTX 4060 Ti (16 GB)**, deterministic/seeded/checkpointed (per-round `.npz`); posterior/sims gitignored.
- **Budget (candidate (b) primary):** B (1) + M (1) + flip-matched null (K≥50, full budget each) + plain scramble (K≥50) + degree-matched (K≥50). ≈ **150+ fits at full budget** (the review's BLOCKER-1 forbids cheaper nulls). On **.22's two idle 4060 Ti GPUs (≤1 heavy job/GPU)**, ~**2 fits/hr** ⇒ ~**3–4 days wall** at K=50 per null type (scale K / parallelism as reviewed); fully checkpointed and resumable. Secondaries (c)/(d) are separate held-once budgets.
- **This design step is CPU; GPU only at run-time, gated.** Leakage guard per variant; held responses enter only final scoring; receptor table independence asserted in provenance.

---

## 9. Preserve the platform — reusable TEMPLATE

The worm is a **permanent research platform**. This is the template for incorporating ANY new property (measured or inferred) as it becomes available:

```
property + provenance (independent of the DANDI eval; built with zero held access)
   → MeasuredConstraint adapter (impose structure; equal-DOF where possible; drop fit dims only if pinning params)
   → re-fit remaining free params (same split, same FULL budget)
   → held-out paired Δ vs connectome-only (primary, sign-blind) + S1/S2 (sign-sensitive)
   → flip-matched + plain + degree-matched nulls (K≥50, full budget, rank-based p)
   → GO iff Δ>0 CI-excl-0 AND p ≤ 0.05 vs flip-matched null AND M reported vs stim-only 0.1291
```

Every future property (new CeNGEN releases, patch-clamp cells, a causal-2hop functional-weight atlas, conductance-VC) plugs into the **same** interface, GO rule, and attribution nulls. Each is a reusable, independently-reviewed constraint on one fixed, shared held-out bar.

---

## 10. Provenance & reproducibility (to fill at run-time)
- Frozen sign table + sources (CeNGEN Taylor 2021 / Hobert / Fenyves 2020 rule) + the **zero-held-access** build log + the **DANDI:001075-independence** statement.
- Uncovered-edge (~71/3709) default-sign documentation (M ⊇ B).
- Adapter batched==serial equivalence test result.
- Committed code diff (adapter only); posterior/sims/logs gitignored; deterministic seeds (prior, perturbation, each null mode, ensemble).
- Per-variant: leakage-guard JSON, held Δ₁ + CI, S1/S2, flip/plain/degree null distributions + rank-based p, M vs 0.1291 / 0.1515, DEEP/FIRST strata.
- Run artifacts under `gpu/outputs/` (gitignored); this md + the adapter committed by the director.
</content>

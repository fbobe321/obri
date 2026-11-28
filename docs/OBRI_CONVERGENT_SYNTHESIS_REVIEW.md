# OBRI Convergent Synthesis — Adversarial Review of the "measurement-limited across levels" claim

**Date:** 2026-11-25 · **Role:** INDEPENDENT ADVERSARIAL SYNTHESIS REVIEWER (CPU-only, read-only).
**Mandate:** before the convergent conclusion is permanently promoted in ORKB, establish which
conclusions **generalize** across the four worm experiments and which remain **specific** to their
model / dataset / endpoint. Try to BREAK the program-level claim; endorse only the part that survives.
**No ORKB/experiment record was modified** (promotion is the director's separate step after this verdict).

**Inputs read (frozen):** `experiments/EXP-WORM/RECEPTOR_SIGN_VERDICT.md` + `_VERIFICATION.md`;
`experiments/EXP-WORM/EXP-WORM-L1_RESULT.md`; `experiments/EXP-CELEGANS01/result_celegans01.json`
(+ causal-twin memory); `experiments/EXP-SNSR/EXP-SNSR-01_RESULT.md`, `EXP-SNSR-02_RESULT.md`,
`EXP-SNSR-03_REVIEW.md`, `OPEN_DATA_EXPERIMENT_SEARCH.md`; `B1_FEASIBILITY_STUDY.md` + `_REVIEW.md`,
`B1_PERTURBATION_FEASIBILITY.md` + `_REVIEW.md`; `docs/FLEET_DASHBOARD.md`; the bio-reconstruction-gap
memory. ORKB provenance taken from the documented live-confirmation queries embedded in the verdict
docs (the receptor-sign ingest records `CLM-WORM-RECEPTORSIGN-NOGO`, `CLM-WORM-BASELINE-BELOW-STIMONLY`,
`CLM-RANDI-ANATOMY-FUNCTION-POOR`, `CLM-SB-CELEGANS01`, `CLM-CENGEN-LIMITATIONS`); I did not issue new
live queries, to stay strictly non-interfering with the running `.20` service — this does not affect the
synthesis, whose source-of-truth is the frozen result docs.

---

## 1. Comparison table — {model, dataset, endpoint, baseline/null, result, scope}

| | **CELEGANS01** | **SNSR-01** | **SNSR-02** | **Receptor-sign (L2)** | **EXP-WORM-L1** |
|---|---|---|---|---|---|
| **Model** | Linear propagation twin `(I−αA)⁻¹−I`, α=0.95 | Learned structure→function **first-hop** edge map (α=0.3, shallow) | Same twin, **hop-stratified** + explicit-2-hop term β | ABC-fit **graded recurrent** forward model + **inferred** CeNGEN×Fenyves postsynaptic sign | **Parameter-free** signed-reachability drive (0 fitted DOF) + inferred sign |
| **Dataset** | DANDI:001075 (Randi/Leifer) | DANDI:001075 | DANDI:001075 | DANDI:001075 | DANDI:001075 |
| **Sampling** | **across-animal**, pooled by identity | across-animal | across-animal | across-animal | across-animal |
| **Held-out unit** | neuron **identity** (145/29) | identity (145/29, same split) | identity (145/29) | identity (145/29) | identity (145/29) |
| **Property class** | **[INFERRED]** connectome + fitted weights | [INFERRED] fitted functional edges | [INFERRED] fitted functional edges | **[INFERRED]** receptor-derived sign | **[INFERRED]** connectome + receptor sign |
| **Endpoint** | held-out **amp-Spearman** (L2 amplitude) | amp-Spearman (L2) | amp-Spearman, per hop | amp-Spearman (L2) | **first-hop participation AP** (L1 classification) |
| **Baseline** | **stimulus-only** (0.129) | stimulus-only (0.129) | stimulus-only, per stratum | stimulus-only (0.129) / connectome-only (0.089) | **target-marginal participation** (0.545) |
| **Decisive null** | 60-draw degree-null ensemble | degree-null | fan-out deep-scramble | **flip-matched** sign-shuffle (K=50) | **matched sign-shuffle** |
| **Headline number** | twin **0.074** < stim 0.129 | twin **0.1515** > stim 0.1291 (**+0.0225**, CI[0.005,0.041]) | deep Δ **+0.0095**, CI incl 0; **β=0** | M **0.106**: >connectome-only but CI incl 0; **p_flip=0.216**; < stim 0.129 | model AP **0.412** < baseline 0.545 (Δ **−0.133**, CI excl 0); p_shuffle=0.886 |
| **Result** | **NEGATIVE** (linear class falsified; adds a little over degree-null) | **POSITIVE** (small, first-hop) | **BOUNDED-NEGATIVE** (no deep extension) | **NO-GO** (bounded negative) | **NO-GO** (below baseline every stratum) |
| **Scope stated** | linear model class, NOT "connectome worthless" | first-hop only, NOT deep/wiring/memory | localizes SNSR-01 to first-hop | THIS inferred sign representation, THIS endpoint | THIS representation, THIS endpoint |

**Shared design choices (4/4, and the +1 positive):** same dataset, same across-animal pooling, same
held-out-by-identity 145/29 split, **all use [INFERRED] structural/biological properties — none tests a
[MEASURED] functional property**, same GCaMP calcium observation model (calcium ≠ spikes).

**Differing choices:** model class (linear vs learned first-hop vs ABC-graded vs parameter-free reach);
endpoint (amplitude-Spearman ×3 vs participation-AP ×1); baseline (stimulus-only ×3 vs target-marginal
×1); decisive null (degree / flip-matched / deep-scramble / sign-shuffle). One result (SNSR-01) is a
**positive**, three are negatives/NO-GO.

---

## 2. What GENERALIZES — the strongest version ALL FOUR support

The proposed program claim — *"anatomical connectivity + inferred biological properties is insufficient
to predict measured worm neural function, across levels (L1 participation AND L2 amplitude)"* — is
**robust only in a scoped form**. Stated at its strongest while still supported by **all four**:

> **On across-animal C. elegans calcium responses to single-neuron optogenetic stimulation
> (DANDI:001075), held out by neuron identity, a model built from anatomical connectivity plus
> [INFERRED] (not measured) biological properties does not reach a trivial [MEASURED]-marginal baseline
> for whole-network / deep held-out functional prediction — and this holds across two distinct levels
> (L2 amplitude: CELEGANS01 linear twin 0.074<0.129, receptor-sign 0.106<0.129; L1 participation:
> signed-reachability AP 0.412<0.545) and two distinct baselines (stimulus-only, target-marginal). The
> ONE exception is a small, reliable, FIRST-HOP-only structure→function correction (SNSR-01, +0.0225,
> CI[0.005,0.041]) that does NOT extend beyond first hop (SNSR-02, deep Δ CI incl 0, explicit-2-hop
> β=0).**

Convergence is **real and non-trivial**: four independent model classes, two levels, two baselines,
and multiple matched nulls all land on the same side, and the two parameter-free / inferred-only runs
(L1, receptor-sign) fail their *decisive* sign-matched nulls (p=0.886, p=0.216). The direction is not a
single-model artifact.

The precisely-robust kernel all four share is **narrower than "anatomy is insufficient"**: it is
**"[INFERRED]-structure does not support DEEP / whole-network across-animal functional reconstruction
beyond a trivial marginal; whatever usable structural signal exists is small and first-hop-localized."**

---

## 3. What is SPECIFIC / does NOT generalize (binding caveats on any promotion)

1. **ACROSS-animal, never same-animal (ceiling confound, strongest caveat).** All four pool by identity
   across worms. B1-FEAS's independently-reproduced reliabilities give across-animal test-retest
   **r=0.11** vs intra-animal **r=0.61**, i.e. animal idiosyncrasy ≈ 4.5× signal — a large, irreducible
   per-individual variance component that **no across-animal model can access**. The negatives are
   therefore **compatible with a ceiling that binds regardless of the structural substrate**; they do
   **not** isolate "structure is insufficient" from "the across-animal channel is near-exhausted." Same-
   animal reconstruction is **untested**.

2. **[INFERRED], never [MEASURED] (the claim is about inferred structure, not a test of measured
   biology).** None of the four added a *measured* functional property (measured PSP/weight, measured
   release, quantal variance). Every tested property is inferred: connectome topology (Cook 2019),
   fitted functional edges, CeNGEN×Fenyves receptor sign. So the convergent result bounds **inferred-
   structure sufficiency** and is **silent on whether measured functional weights would succeed** —
   which BWSI/bio-recon-gap name as the missing quantity (EM contacts ≠ weight; expression ≠ weight).

3. **SNSR-01 is a POSITIVE → "anatomy buys nothing" is FALSE.** A learned first-hop structure→function
   map reliably beats stimulus-only (+0.0225, 8/8 fresh splits, 19/29 held identities). CELEGANS01
   likewise beats its degree-null (0/60). So anatomy + a learned functional map **buys a little** (first
   hop); the honest claim is about the **deep** extension and the **inferred-sign** representation, not
   about anatomy carrying zero information.

4. **Endpoints and baselines differ — "across levels" is convergence, not identity.** L2 uses amplitude-
   Spearman vs stimulus-only; L1 uses participation-AP vs target-marginal. These are different estimands
   against different trivial baselines. They **agree in direction** but must not be promoted as one
   finding; they are mutually corroborating, separately-scoped negatives.

5. **Receptor-sign's primary metric is sign-blind by construction.** The amplitude-Spearman NO-GO alone
   could be "metric can't see sign." The verification resolves this *against* the artifact (S1 signed-
   Spearman Δ=−0.005 CI incl 0; S2 sign-agreement Δ=−0.034), so the reading "inferred sign doesn't carry
   the info" is sound — but the generalization rests on that secondary disambiguation, not the headline
   metric. Worth preserving explicitly.

6. **Representation-specificity.** The CeNGEN×Fenyves postsynaptic-sign table being uninformative does
   not imply *other* inferred properties (e.g. a different sign rule, gap-junction weighting, graded
   release priors) are uninformative. Each NO-GO bounds **its** representation under **its** endpoint.

---

## 4. Confounds / alternative explanations that produce these negatives WITHOUT the strong conclusion

- **Across-animal idiosyncrasy ceiling (B1-FEAS).** If ~80–90% of per-identity response variance is
  animal-specific and unavailable across animals, *every* across-animal model is capped near the
  stimulus-only marginal irrespective of how good the structure is. This single confound can generate
  all four negatives.
- **Calcium observation model.** GCaMP ΔF/F blurs spike timing and compresses dynamic range; a structure
  that predicts spiking could still miss the calcium endpoint. (Noted in every result's honesty block.)
- **Metric / baseline choice.** Rank-correlation on pooled per-identity responses lets the high-ranked
  ~9% first-hop targets dominate (SNSR-02's own diagnosis of why the aggregate is CI-separated while
  neither stratum is); target-marginal / stimulus-only are strong trivial baselines that already absorb
  the dominant "which targets are globally responsive" signal (L1's finding).
- **Wrong inferred representation, not wrong class of information.** The specific sign/weight encodings
  tested may be the failure point while a different inferred encoding — or the measured version — helps.
- **Small n (29 held identities).** CELEGANS01's own power note: twin-vs-stim Δ=−0.055 CI grazes 0 →
  "fails to beat," **not** "proven strictly worse." The negatives are bounded by power, not absolute.

None of these is fatal to the *scoped* conclusion in §2, but each is fatal to an *unscoped* "anatomy is
insufficient to predict worm function" reading.

---

## 5. B1 caveat (owner, binding) — the perturbation feasibility number is NOT evidence measured weights will succeed

`B1_PERTURBATION_FEASIBILITY.md` reports the targeted-perturbation endpoint (stimulate A, silence
intermediate B, read C) is **"~100–300× more weight-identifiable"** than the global-passive endpoint
(10/27 vs 0/27 motifs identifiable). **This is FEASIBILITY MODELING on the project's OWN forward model —
a SIMULATION — not demonstrated recovery of biological synaptic weights.** The silencing arm does not
exist in the open DANDI:001075 atlas (stimulation-only); every perturbation value `f` is model-generated.
Its independent review states this plainly: *"You have shown that a simulation is internally sensitive to
its own imposed parameters,"* downgrades the "~100–300×" to a median-over-defined-motifs figure (the
over-all-27 median is ~0.4, sitting **right at the identifiability threshold**), and scopes the MODIFY to
**"constrains, not reconstructs."**

**Binding reading for the synthesis:** the B1 perturbation result is a **rationale to TEST** a measured-
weight / targeted-perturbation experiment — it is **not** evidence that measured weights **will** close
the gap, and must never be promoted as such. It establishes only that the passive endpoint is a
near-worst-case for weight identifiability, motivating (not proving) a perturbation design.

---

## 6. Over-generalization flags in the current dashboard / memory framing

- **Acceptable (keep qualifiers):** the FLEET_DASHBOARD line *"The worm anatomy/**inferred-structure**
  reconstruction direction is measurement-limited **across levels**; forward path = MEASURED functional
  data (B1, owner-gated)"* is sound **because** it says *inferred-structure* and routes to measured data.
  Retain "inferred-structure" and "across-animal" explicitly.
- **At risk of over-reach (tighten before promotion):** compressed restatements that drop the
  qualifiers — e.g. the H5-refutation gloss *"wiring diagram alone is insufficient to predict function"*
  and the bio-recon-gap memory's *"a wiring diagram does NOT predict responses to unseen interventions."*
  Both are true **only** with the across-animal + inferred-weight + deep-hop + first-hop-positive-
  exception bounds attached. Promoted unqualified, they read as "anatomy is worthless" and "measured
  biology would also fail," neither of which the four results support.

---

## 7. VERDICT

### PROMOTABLE CONCLUSION (scoped + caveated) — safe to promote in ORKB as a reviewed program-level claim

> **Program-level convergent negative (scoped).** Across four held-out-by-identity experiments on
> **across-animal** C. elegans optogenetic calcium (DANDI:001075) — a linear propagation twin, a learned
> functional-edge twin, an ABC-graded recurrent model with inferred receptor-sign, and a parameter-free
> signed-reachability model — anatomical connectivity plus **[INFERRED]** biological properties **fails
> to beat a trivial [MEASURED]-marginal baseline for deep / whole-network held-out functional
> prediction**, convergently at **both an L2 amplitude endpoint and an L1 participation endpoint** and
> against multiple matched nulls (including decisive sign-shuffles the inferred-sign models fail,
> p=0.22 / p=0.89). **Sole exception:** a small, reproducible, **first-hop-only** structure→function
> correction (SNSR-01, +0.0225) that does **not** extend beyond first hop (SNSR-02, β=0).
> **Scope/caveats (bind the claim):** (a) ACROSS-animal only — the across-animal reliability ceiling
> (r=0.11 vs intra 0.61) is an unexcluded alternative cause; same-animal is untested; (b) **[INFERRED]**
> properties only — this does **not** test whether **[MEASURED]** functional weights would succeed;
> (c) anatomy is **not** worthless — it buys a first-hop increment; (d) bounded by n=29 power and the
> calcium observation model. **Evidence class:** held-out biological prediction; **polarity:** negative
> (scoped); **maturity:** reviewed.

### DO-NOT-PROMOTE (over-reaches to exclude from the ORKB record)

- ✗ "The connectome / anatomy is insufficient to predict worm neural function" **(unqualified)** — FALSE
  at first hop; conflates inferred with measured; drops the across-animal bound.
- ✗ "Measured functional weights would also fail" — **untested**; it is the open hypothesis, not a result.
- ✗ "Measured weights WILL succeed / are 100–300× identifiable" — **simulation-only feasibility**, not
  demonstrated biological recovery (§5).
- ✗ "Same-animal / individual reconstruction is impossible" — never tested (all four are across-animal).
- ✗ Promoting L1 and L2 as the **same** finding — they are different endpoints/baselines; promote as
  **convergent, separately-scoped** negatives, not one claim.
- ✗ "Receptor biology / gap junctions are unimportant" — each NO-GO bounds **its** representation only.

### One-line verdict

**ENDORSE the scoped convergent negative — "[INFERRED] structure is insufficient for DEEP, ACROSS-animal
held-out worm functional prediction at both L1 and L2, with a first-hop-only positive exception" — and
REJECT the unscoped "anatomy is insufficient to predict worm function" and any reading that treats the
B1 simulation as evidence measured weights will succeed.**

---

## ORKB-INGEST (scoped convergent negative) — 2026-11-25

The director's post-review promotion. The **ONLY** thing promoted is the **endorsed scoped** program-level
negative (§7 PROMOTABLE CONCLUSION) plus this review record — folded into the live ORKB (`.20`, `127.0.0.1:5432`,
DB `orkb`) through the **post-review hook** `orkb/harness/ingest_reviewed.py` (reuses `orkb/ingest_shiu2024.py`
**verbatim**: content-hash UPSERT, idempotent, non-destructive; refuses to attach a verdict/claim without an
`independently_reviewed` review). Payload: `orkb/seed/convergent_negative_scoped.json`. Gate passed
(`n_experiments=1, n_reviews=1, n_claims=1, reviewed_experiment_ids=[EXP-WORM-CONVERGENT-SYNTHESIS]`).

**What changed (live, `.20`) — counts before→after:** claim **234→235**, review **51→52**,
claim_relationship **142→150**, source_ref **1471→1476**, experiment **185→186**.

- **+1 experiment** `EXP-WORM-CONVERGENT-SYNTHESIS` (program `EXP-WORM`, status `complete`, verdict `negative`,
  `@3c187eb`) — the reviewed synthesis anchor the gate requires (a reviewed claim must map to a reviewed experiment).
- **+1 review** `REV-WORM-CONVERGENT-SYNTHESIS` (`independently_reviewed`, **ENDORSED (scoped)**, cites this MD `@3c187eb`).
- **+1 claim** `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED` — `polarity=negative`, `provenance_type=MODEL-PREDICTED`
  (a synthesis over model results, **not** a measured fact), `evidence_class=held_out_biological_prediction`,
  `review_status=independently_reviewed`, `maturity=reviewed`. **All four caveats (a–d) are bound INTO the
  statement text**, not left as external notes.
- **+8 relationships** from the scoped claim: 1 `supports` → the synthesis experiment, and 7 `depends_on` →
  the per-experiment claims it synthesizes: `CLM-WORM-RECEPTORSIGN-NOGO`, `CLM-RANDI-OBRI-CELEGANS01` (the
  CELEGANS01 linear-twin falsification matching the §1 table), `CLM-SB-CELEGANS01-Flagship-A-C-elegans-CAUSAL-twin-held-out-interventions`
  (the task-named "CLM-SB-CELEGANS01", resolved to its live full id), `CLM-RANDI-ANATOMY-FUNCTION-POOR`,
  `CLM-WORM-BASELINE-BELOW-STIMONLY`, **`CLM-RANDI-OBRI-SNSR01` (the first-hop POSITIVE exception — makes it
  discoverable)**, and `CLM-RANDI-OBRI-SNSR02` (localizes the positive to first hop). The `relation` column is a
  strict enum `{supports, depends_on, reproduces, supersedes, contradicts}` — **"synthesizes" is not a valid
  label, so `depends_on` (closest existing) is used**; the semantics are carried in each `evidence_ref`.
- **+5 source_refs** (2 on the experiment, 1 on the review, 2 on the claim — all `docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md @3c187eb`).

Re-running the hook is a **no-op** (second `--write` run left all counts flat: 235/52/150/1476/186) — idempotent,
content-hash UPSERT, NOT-EXISTS-guarded relationships/source_refs. Nothing existing was deleted or overwritten.

**Live confirmation (read-only `orkb_ro`):**

```
claim CLM-WORM-CONVERGENT-NEGATIVE-SCOPED
  polarity=negative  review_status=independently_reviewed  maturity=reviewed
  provenance_type=MODEL-PREDICTED  evidence_class=held_out_biological_prediction
  source_refs=2
review REV-WORM-CONVERGENT-SYNTHESIS  experiment_id=EXP-WORM-CONVERGENT-SYNTHESIS  review_status=independently_reviewed
relationships (all RESOLVED, 0 unresolved):
  supports    → EXP-WORM-CONVERGENT-SYNTHESIS                                  RESOLVED
  depends_on  → CLM-RANDI-ANATOMY-FUNCTION-POOR                                RESOLVED
  depends_on  → CLM-RANDI-OBRI-CELEGANS01                                      RESOLVED
  depends_on  → CLM-RANDI-OBRI-SNSR01   (first-hop POSITIVE exception)         RESOLVED
  depends_on  → CLM-RANDI-OBRI-SNSR02                                          RESOLVED
  depends_on  → CLM-SB-CELEGANS01-Flagship-A-C-elegans-CAUSAL-twin-...         RESOLVED
  depends_on  → CLM-WORM-BASELINE-BELOW-STIMONLY                               RESOLVED
  depends_on  → CLM-WORM-RECEPTORSIGN-NOGO                                     RESOLVED
orkb_ro INSERT into orkb.claim → ERROR: permission denied for table claim   (read-only confirmed)
```

**DO-NOT-PROMOTE — confirmed absent:** none of the rejected framings entered any field — no unqualified
"anatomy/connectome insufficient", no "measured weights would also fail", no "measured weights WILL succeed /
100–300× identifiable", no "same-animal reconstruction impossible", L1 and L2 are kept as **convergent,
separately-scoped** negatives (not one finding), and no "receptor biology / gap junctions unimportant". The
first-hop-positive exception is preserved explicitly in both the statement and the `CLM-RANDI-OBRI-SNSR01` edge.

---

*Review/synthesis only. No experiment or ORKB record modified; frozen fits cited read-only; CPU-only.
The director promotes to ORKB only after this verdict.*

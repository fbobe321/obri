# EXP-BIOREC-DESIGN — INDEPENDENT ADVERSARIAL REVIEW

**Reviewer role:** independent adversarial reviewer (assume defects until shown otherwise).
**Scope:** read-only; committed files unmodified. Re-ran the committed runner (`run_biorec.py`) and the
data layer (`EXP-FLYIND30/data_loader.py`) via `.venv/bin/python`; all adversarial checks
import the committed code without altering it and re-aggregate its own per-entry predictions.
**Reproduction fidelity:** my harness reproduces the runner's headline numbers exactly
(matched PN pooled R² = 0.2678 vs committed 0.26777; structfree 0.2538 vs 0.25378) — so the critiques
below operate on the authors' own pipeline, not a re-implementation.

**FINAL VERDICT: STANDS-WITH-MODIFICATIONS.** The *statistical* phenomenon is real and survives — an
individual-specific, batch-robust, held-out-odor-generalizing fingerprint exists and beats the within-date
(same-batch) wrong-individual control. But its **interpretation as "NEURAL individuality" is not
established**: I show by direct test that the entire individual, within-date-beating signal is a
per-(fly, glomerulus) **response-amplitude** term, which is observationally identical to a stable
GCaMP-expression / ROI-segmentation / brightness idiosyncrasy. The word "NEURAL," and the "reconstruction
of the response manifold" framing, must be downgraded. The C1-vs-C2 (circuit-not-load-bearing) finding
stands, with a scope caveat.

---

## BLOCKER-1 — The "individual NEURAL fingerprint" is not separated from a per-glomerulus expression/measurement scale. (central interpretation — make-or-break)

**Claim under attack:** "individual per-glomerulus ORN→PN gains predict held-out-odor responses, beating a
within-date same-batch control ⇒ individual **NEURAL** fingerprint."

**The confound the design does not exclude.** Suppose a fly's measured peak-ΔF/F in glomerulus *g* is a
per-fly, per-glomerulus, **odor-invariant multiplicative scale** times a shared (population) odor response:
`measured_{g,f}(o) = c_{g,f} · true_g(o)`. The scale `c_{g,f}` is exactly what varies with GCaMP expression
level, ROI/segmentation area, baseline F and brightness — a pure measurement idiosyncrasy with **zero
neural odor-response individuality**. This confound:
- **generalizes across held-out odors by construction** (c is odor-invariant → the same c applies to the
  held-out odor), so held-out-ODOR generalization does **not** rule it out;
- **differs between same-date animals** (different flies, different GCaMP/ROIs), so the **within-date
  mismatch control does not rule it out** — that control only defeats a *per-day shared* batch offset, not
  a *per-animal* scale;
- **collapses under odor-label shuffle** (predicting the across-odor profile still needs the shared odor
  structure of DoOR `X`), so the **shuffle-null does not discriminate it** either.

The model's individual parameter `γ_g` multiplies the DoOR input `z_g = γ_g·X_g(o)`; through the mild
saturation `S·u/(1+u)` with shared `S`, `γ_g` functions as precisely such a per-glomerulus amplitude
scale. So the model *is* fitting `c_{g,f}`.

**The author's stated defense is invalid (Flag #1, RESULT §5.1).** RESULT argues "a pure per-glomerulus
**DC offset** would not generalize across odors." True but irrelevant: the dangerous confound is a
**multiplicative** per-glomerulus scale, not an additive offset. A multiplicative scale *does* generalize
across odors and *is* what `γ_g` encodes. The defense rebuts a confound nobody should worry about and
leaves the real one standing.

**Direct demonstration (two independent checks on the authors' own pipeline):**

1. **Pure expression-scale null** — a model whose ONLY individual parameter is a per-(fly, glomerulus)
   multiplicative amplitude on the *shared population odor profile* (leave-fly-out population mean; **no
   circuit, no DoOR, no odor-pattern individuality whatsoever**), fit on training odors, scored on held-out
   odors:

   | | PN | ORN |
   |---|---|---|
   | expression-scale null, pooled R² | **0.792** | **0.907** |
   | its within-date (same-batch) mismatch, R² | 0.470 | 0.511 |
   | **margin over within-date mismatch** | **+0.323** | **+0.395** |

   A model with **zero** neural odor-response individuality beats the within-date control by a *larger*
   margin (+0.32 PN) than the committed circuit does (+0.244 PN). The "decisive specificity result"
   (RESULT §4: "individuality is not merely shared same-day acquisition structure") is fully reproduced by
   per-glomerulus amplitude alone.

2. **Amplitude-removed (odor-pattern) re-test of the runner's OWN matched predictions** — remove the
   per-(fly, glomerulus) mean across odors (strips the expression-confoundable amplitude; leaves only the
   odor-to-odor pattern where genuine neural odor-response individuality must live):

   | pooled R² | raw | amplitude-removed (odor-pattern only) |
   |---|---|---|
   | matched circuit (headline model) | 0.268 | **−0.025** |
   | structure-free | 0.254 | 0.122 (but see below) |
   | within-date mismatch | 0.039 | −0.036 |
   | **matched − within-date mismatch** | **+0.244** | **+0.019** |

   The headline (matched circuit) model explains **essentially none** of the odor-response pattern once
   per-glomerulus amplitude is removed (R² ≈ −0.025), and its margin over the within-date control falls from
   +0.244 to **+0.019**. Between-(fly, glomerulus) amplitude is **39.2%** of total scored variance and
   accounts for all of the model's skill.

3. **Is any genuine odor-pattern individuality present?** The structure-free model's amplitude-removed
   odor-pattern R² (0.122) is **almost entirely SHARED** DoOR structure: a *wrong* same-date fly's gains
   reach 0.113 in the same space → **individual margin = +0.009**. So neither the circuit nor the
   structure-free model carries meaningful individual odor-*pattern* information; all individual,
   within-date-beating skill is per-glomerulus amplitude.

**Conclusion.** The result establishes an **individual-specific, batch-robust, held-out-odor-generalizing
per-glomerulus RESPONSE-AMPLITUDE fingerprint**. It does **not** establish that this fingerprint is
neural/physiological rather than a stable per-glomerulus imaging/expression idiosyncrasy. The two are not
separable with peak-ΔF/F (baseline-subtracted but **not** normalized by baseline F or a co-expressed
reference), held-out-odor split, within-date mismatch, and shuffle-null — the four safeguards used here.

**Remedy (any of, in order of rigor):**
- **(wording, mandatory)** Downgrade the headline and one-line summary from "individual NEURAL fingerprint"
  / "reconstruction of the response manifold" to "individual per-glomerulus **response-amplitude**
  fingerprint," and state explicitly that the design cannot separate physiological per-glomerulus gain from
  a stable GCaMP-expression / ROI / brightness scale. Remove the invalid DC-offset defense.
- **(analysis, strongly recommended)** Add the amplitude-removed (odor-pattern) R² and the pure
  expression-scale null to the result table; they reframe "partial reconstruction" as "reconstruction of
  the per-glomerulus amplitude profile, not the odor-response manifold shape."
- **(control, to actually earn "neural")** Extract a per-glomerulus expression proxy from the raw data
  (e.g. baseline fluorescence F0 per glomerulus from `grnResponse` baseline frames, and/or ROI cluster
  size) and regress it out of `γ_g`; test whether any individual margin survives. If the fingerprint is
  physiological it should survive; if it is expression it should collapse. This is the decisive missing
  control and is available in the committed data layer.

---

## MAJOR-2 — The primary metric (pooled R² vs grand mean) rewards exactly the confoundable amplitude axis.

`pooled_r2` scores against the grand mean of all (fly × glom × odor) entries, so ~39% of `ss_tot` is
between-(fly, glomerulus) amplitude. A model that only knows each fly's per-glomerulus level scores well
without reconstructing any odor-response structure. The metric therefore cannot discriminate
"reconstruction of the individual response manifold" (the claimed buy, DESIGN §8 / RESULT §0) from
"reconstruction of the per-glomerulus amplitude profile." **Remedy:** report, alongside the pooled R², a
within-(fly, glomerulus) odor-pattern R² (amplitude-removed) as the honest test of response-manifold
reconstruction. On that metric the headline model scores ≈ 0 (BLOCKER-1).

## MAJOR-3 — "The spiking circuit structure is NOT load-bearing" over-generalizes from one minimal model.

C2's falsification is **sound as pre-registered** (Δ₂ CI includes 0, both arms; β-sweep shows added lateral
inhibition monotonically hurts; sign preserved under spiking scoring) — I reproduce the ranking (matched
β=0.5 odor-pattern R² = −0.025 < structfree 0.122, i.e. the divisive-normalization circuit actively
*distorts* the pattern). **But** only one minimal circuit form was tested: a single **shared** `β`,
uniform/global divisive normalization `N(o)=σ+β·Σ_g z_g`. "Circuit structure is not load-bearing" (RESULT
§HEADLINE, §7) states evidence-of-absence from a single under-parameterized form. RESULT §1/§8 do hedge
("at this resolution / model class"), but the headline and one-liner do not. **Remedy:** restrict the claim
to "this minimal uniform-divisive lateral-inhibition form (single shared β) is not load-bearing and is
mildly anti-helpful"; do not generalize to "circuit structure." (This is absence-of-evidence, not evidence
the AL circuit is irrelevant — the authors' own honest prior.)

## MINOR-4 — "Implemented EXACTLY as written" is not accurate; undocumented (conservative) deviations.

RESULT lines 7–8 claim exact implementation. Deviations found vs DESIGN:
- DESIGN §4 lists per-fly individual params = 5 gains **+ global inhibition gain β (1) + optional output
  scale/offset (2)**, "~6–8 free params." Implementation fixes `β` (SCAFFOLD_BETA=0.5) and the output scale
  `S` as **shared** (from population mean); only the 5 `γ_g` are individual. This is **conservative** (fewer
  individual DOF → cannot inflate C0/C2) and defensible, but it is a deviation and should be stated.
- DESIGN §6 pre-registered a **secondary odor-cluster bootstrap** "and odors (secondary)" — only the
  date-cluster bootstrap was run.
- DESIGN §3 / §2.4 promised to **report the effective rank of the DoOR input**, the **per-gain posterior
  spread**, and the **dissimilar-held-out-odor hard case separately** — none appear in RESULT/JSON.
- DESIGN §6 pre-registered the **behavioral L1 link** (fitted gains vs OCT-MCH preference) as a stated
  secondary — omitted (RESULT notes behavior is out of scope for this run; acceptable, but it is a dropped
  pre-reg item, so "exactly as written" overstates adherence).

**Remedy:** replace "EXACTLY as written" with an explicit, short deviations list (all are
conservative/neutral; none changes the verdict, but the claim of exactness is itself a minor
integrity issue in a pre-registered result).

## MINOR-5 — Held-out-odor collinearity makes the test weaker than its face value.

Odors in a natural panel are collinear; with the DoOR input `X[:,o*]` for the held-out odor *known and
fixed*, leave-one-odor-out does not hold out much independent information. The pre-registered effective-rank
report (DESIGN §3) would have quantified this and was not delivered (MINOR-4). This does not create
leakage, but "held-out-odor generalization" should not be read as 13 independent tests. **Remedy:** report
the effective rank of `X` over the 13 odors and, as DESIGN promised, the dissimilar-odor hard case.

## MINOR-6 — ORN within-date control is weak (author-flagged) and reliability-ceiling R² likely mis-derived.

- ORN within-date mismatch R² = 0.229 (vs PN 0.039): ORN has more flies/date, so same-date donors are more
  similar and the same-batch control is less stringent in ORN. Author flags this (Flag #5); PN primary is
  cleaner. Keep ORN strictly as replication, as done. Note the within-date control drops 377/6825 PN entries
  (singleton-date flies) — adequately powered (Δ CI excludes 0) but not universal.
- `r2_ceiling_est = median(Spearman-Brown)²` = 0.912² = 0.832. The variance-reliability ceiling on R² for
  predicting a measurement of reliability ρ is ≈ ρ (≈ 0.91), not ρ². Using ρ² understates the ceiling
  (making the captured fraction look larger). Non-load-bearing (matched R² ≈ 0.27 is well below either), but
  the derivation should be ρ, not ρ².

---

## What the result genuinely supports vs not

**Supported (STANDS):**
- An individual-specific signal generalizes to held-out odors, beating the shared model, a random-fly
  mismatch, AND a within-date same-batch mismatch — each paired-Δ CI excludes 0 (C0 rejected). Reproduced
  exactly. The held-out-ODOR design does structurally remove the cross-fold imaging-date batch confound that
  gated EXP-FLYIND30, and the NaN-preserving (no cross-fly imputation) pipeline is genuinely leakage-safe on
  the odor axis — this is good, careful work.
- The minimal uniform-divisive lateral-inhibition circuit is **not** load-bearing (C1 > C2); if anything it
  hurts (β-sweep, spiking, and my amplitude-removed re-test all agree). C2 is correctly falsified by its
  pre-registered discriminator.
- Gains are correctly labeled MODELED (not measured weights); no causal / behavioral / spike / reconstruction
  claim is made. The honesty scaffolding is mostly intact.

**NOT supported (requires modification):**
- That the fingerprint is **NEURAL** rather than a per-glomerulus imaging/expression scale. The individual,
  within-date-beating skill is entirely per-(fly, glomerulus) amplitude (odor-pattern individual margin
  ≈ +0.01–0.02; a pure expression-scale null reproduces and exceeds the circuit's within-date margin). This
  is the central interpretive claim and it is **not earned**.
- That the result is "reconstruction of the individual response **manifold**." It is reconstruction of the
  per-glomerulus amplitude *profile*; the odor-response-pattern manifold is explained at ≈ 0 by the headline
  model.
- "Circuit structure is not load-bearing" as a general statement (only one minimal form tested).

## FINAL VERDICT

**STANDS-WITH-MODIFICATIONS.** Required modifications before promotion:
1. **(BLOCKER-1)** Re-scope the headline/summary/title from "individual NEURAL fingerprint /
   response-manifold reconstruction" to "individual per-glomerulus **response-amplitude** fingerprint,"
   explicitly stating the design cannot separate physiological gain from a stable GCaMP-expression/ROI/
   brightness scale; **delete the invalid DC-offset defense**; add the amplitude-removed odor-pattern R² and
   the expression-scale null to the tables. Ideally add the baseline-F / ROI-size expression-proxy
   regression control (the decisive missing experiment, runnable from the committed data layer).
2. **(MAJOR-2)** Report a within-(fly, glomerulus) odor-pattern R² as the honest response-manifold metric.
3. **(MAJOR-3)** Restrict the C2/"not load-bearing" wording to the single tested minimal circuit form.
4. **(MINOR-4/5)** Replace "EXACTLY as written" with the deviations list; deliver the pre-registered
   effective-rank / dissimilar-odor / posterior-spread reports or state they are deferred.
5. **(MINOR-6)** Keep ORN as replication only; fix the reliability-ceiling derivation (ρ, not ρ²).

None of these overturns the pre-committed statistical outcome (C0 rejected, C1 over C2). All of them bear on
whether the claim may use the word "neural" and the word "reconstruction." As written, it overclaims on
both; with the modifications it is a sound, honest, informative **negative-leaning C1**: individual flies
carry a batch-robust per-glomerulus response-amplitude fingerprint, the reduced AL circuit adds nothing, and
whether that fingerprint is physiology or expression is the next, currently-unanswered, measurement question.

*Independent adversarial review completed 2026-11-21. Checks: `/tmp/biorec_attack.py`, `/tmp/biorec_shape.py`,
`/tmp/biorec_sf_shape.py` (import the committed runner read-only; reproduce committed numbers exactly). No
committed file modified; no git commit performed.*

# ORKB Retrieval-Quality Evaluation — 2026-11-25 (WP-E)

**Scope.** Upgrade ORKB from a *searchable archive* into an *active research-
intelligence* layer, and measure the improvement **honestly**. Higher retrieval
volume is NOT the goal and is NOT counted as success; scientific-accuracy of
retrieval is. All checks run READ-ONLY against the LIVE corpus on `.20`
(`127.0.0.1:5432`, schema `orkb`, role `orkb_ro`). Ingest-gate checks are
`dry_run=True` and write NOTHING.

**Live corpus (orkb_ro, 2026-11-25):** claims **257**, publications **141**,
claim_relationships **239** (depends_on 164, supports 65, contradicts 5,
reproduces 4, supersedes 1), experiments **186**, datasets **44**, reviews **52**
over **32** experiments.

**Boundaries verified.** `orkb_ro` is read-only: `INSERT INTO orkb.claim …` →
`ERROR: permission denied for table claim`. No bulk download; no protected
artifact touched; all new code is read-only except the ingest *gate*, which was
exercised dry-run only.

---

## 1. 30-Q foundation benchmark — re-run against the live corpus

Command (on `.20`, role `orkb_ro`): `validate_benchmark.py` against
`service/benchmark_30q.json`.

**Result: 33/34 (97.1%) — it NO LONGER holds at 34/34.** This is reported
straight; the benchmark was **not** tuned to pass.

| category | pass |
|---|---|
| retrieval | 7/7 |
| citation | 4/4 |
| insufficient | 4/4 |
| trace | 5/5 |
| provenance_distinction | 4/4 |
| contradiction | 3/3 |
| datasets | 3/3 |
| context | 2/2 |
| **status** | **1/2** |

**The one failure, Q32, is a true-positive longitudinal signal, not a
regression.** Q32 asserts `EXP-WORM-RECEPTORSIGN` is a *running* experiment
carrying no verdict. Since the benchmark was frozen, that experiment **concluded**:

- `EXP-WORM-RECEPTORSIGN`: `status=complete`, `verdict=negative`
  (independently CONFIRMED-NO-GO, verification commit `6a8ddd9`).
- `CLM-WORM-RECEPTORSIGN-INPROGRESS` (MODEL-PREDICTED, in_review) is now
  `superseded_by = CLM-WORM-RECEPTORSIGN-NOGO` (MEASURED, independently_reviewed,
  polarity negative).

So `get_research_status` **correctly** omits it from `running_no_verdict` — the
hypothesis moved `running → reviewed → NO-GO`. The benchmark question encodes a
*transient* state and has gone stale. **Recommendation (not applied, to avoid
tuning-to-pass):** re-point Q32's "running carries no verdict" capability check at
a currently-running experiment and add a dedicated *supersession* question (the
capability itself is sound — the suite below exercises it directly and it passes).

---

## 2. Beyond the foundation: adversarial retrieval-quality suite

New harness: `orkb/harness/retrieval_eval.py` (read-only; `dry_run` gate checks).
It targets exactly the properties a naive "more-retrieval = better" system gets
wrong. **Result: 23/23 checks passed.**

| group | checks | pass | what it proves |
|---|---|---|---|
| **HN** hard negatives | 5 | 5/5 | first-class negatives are surfaceable |
| **CT** contradictions | 3 | 3/3 | BOTH sides returned, never silently one |
| **SU** superseded/corrected | 3 | 3/3 | running→NO-GO history is discoverable |
| **DG** dependency graph | 4 | 4/4 | measured vs inferred labelled by true provenance |
| **DUP** duplicate prevention | 2 | 2/2 | prior-art surfaces the known negative |
| **GATE** ingest review-gate | 4 | 4/4 | un-reviewed writes refused (dry-run) |
| **INS** briefing honesty | 2 | 2/2 | off-corpus → "insufficient evidence", no citation |

### 2a. Hard NEGATIVE-evidence retrieval (task 2) — PASS 5/5
Each first-class negative is retrieved by a realistic agent query:
`CLM-WORM-RECEPTORSIGN-NOGO` (receptor-sign NO-GO), `CLM-F-CELEGANS01-FALSIFIED`
(CELEGANS01 falsified), `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED` (the convergent
scoped negative), `CLM-SHIU-L1-NOT-L2` (the L1-vs-L2 endpoint caveat),
`CLM-F-CONNECTOME-LOSES-CUE` (connectome loses the cue on real fly EPG data).

*Recall caveat found and characterised:* single-shot `search_research` /
`get_evidence` use AND-based `websearch_to_tsquery`, so an over-conjunctive query
(e.g. demanding `amplitude` co-occur with `classification`) can MISS a claim that
a slightly different phrasing retrieves. `CLM-SHIU-L1-NOT-L2` is reliably found by
`"L1 not L2"` or `"circuit participation classification"` and by the
variant-expanding briefing layer. **Mitigation already in place:**
`prior_art_check` / `research_briefing` expand a topic into phrase + bigrams +
unigrams and merge, which recovers it. Agents should prefer the briefing front
door over a single raw search when recall matters.

### 2b. Contradiction retrieval (task 3) — PASS 3/3
`find_contradictions` returns **both** endpoints for every tested conflict
(receptor-grounded postsynaptic sign ↔ Shiu predicted presynaptic-NT sign;
zero-baseline-breaks-inhibition ↔ the 91% headline; connectome-only-below-stim-
only ↔ receptor-sign-in-progress). It never silently collapses to one side; the
corpus holds 5 `contradicts` edges and each is preserved with provenance labels.

### 2c. Superseded / corrected claims (task 5) — PASS 3/3
The history is fully discoverable, not just the latest answer:
`CLM-WORM-RECEPTORSIGN-INPROGRESS.superseded_by = CLM-WORM-RECEPTORSIGN-NOGO`;
the NO-GO claim is `independently_reviewed` + negative; and the `supersedes` edge
`NOGO → INPROGRESS` is walkable from the current claim via `trace_claim`.

### 2d. Dependency-graph traversal (task 6) — PASS 4/4 (**weakness found + fixed**)
New module `orkb/harness/dependency_graph.py` (`walk_dependencies`). See §3.

### 2e. Prior-art prevents a known duplicate (task 8) — PASS 2/2
For the already-answered question *"does receptor-specific synaptic sign improve
held-out across-animal C. elegans amplitude prediction?"*, `prior_art_check`
returns `must_account_for_known_negatives = True` and surfaces
`CLM-WORM-RECEPTORSIGN-NOGO` as a known negative. The `research_briefing` bottom
line reads: **"SETTLED NEGATIVE … Re-running the same test is a DUPLICATE."**
The extrasynaptic / gap-junction variant likewise surfaces the CELEGANS02-line
negatives and contradictions rather than reporting the topic as novel.

### 2f. Ingest only after review (task 9) — PASS 4/4
`ingest_reviewed.review_gate` refuses, writing nothing, when: (a) no
`independently_reviewed` review is present; (b) an experiment carries a verdict
with no reviewed review (would promote a preliminary result); (c) a claim lacks
provenance_type / source. A fully-valid reviewed payload returns
`validated_dry_run` (gate_ok, still writes nothing until `--write` as role
`orkb`).

### 2g. Briefing honesty (task 7) — PASS 2/2
Off-corpus topics (quantum-microtubule-consciousness; banana-bread) →
`evidence_status="insufficient"`, the literal phrase **"insufficient evidence"**,
and **zero** citations. No fabrication.

---

## 3. Dependency-graph traversal: the biggest weakness found — and the fix

**Weakness (correctness, in the core honesty guarantee).** `tools.trace_claim`
classifies each dependency step MEASURED-vs-INHERITED by **substring-matching the
free-text `evidence_ref` prose of the edge** (`_measured_kind_of_edge`: "if
'MEASURED' in ref → MEASURED"). That prose routinely contains the word "measured"
for narrative reasons, so an **INFERRED** claim is reported as a **MEASURED
endpoint**. On the receptor-sign chain, `trace_claim` returns:

```
CLM-CENGEN-RECEPTORSIGN-INFERRED   dependency_kind = MEASURED     ← WRONG
reaches_measured_source = True,    inherited_assumptions = []     ← MISLEADING
```

even though `CLM-CENGEN-RECEPTORSIGN-INFERRED` has `provenance_type=INFERRED` and
the whole scientific point is that the per-edge sign is an **inherited inference**
(CeNGEN expression [MEASURED] × the Fenyves 2020 rule [LITERATURE] → sign
[INFERRED]). For a system whose job is to hold the MEASURED-vs-INFERRED line, a
retrieval that reports an inferred conclusion as "resting on measurements" is the
most dangerous failure mode — worse than a miss, because it is a confident wrong
provenance.

**Fix — `orkb/harness/dependency_graph.py :: walk_dependencies`.** It labels every
node by the **node's own `provenance_type`** (read from the `claim`/`publication`
row), never by edge prose, and treats a `supersedes` edge as *history* (the
replaced claim does not count toward the provenance floor). On the same claim:

```
CLM-WORM-RECEPTORSIGN-NOGO [MEASURED] rests on provenance floor = INFERRED.
INHERITED INFERENCE(S) in the chain (NOT measurements): CLM-CENGEN-RECEPTORSIGN-INFERRED[INFERRED].
Measured primary source(s): CLM-CENGEN-RECEPTOR-EXPRESSION, 10.1371/journal.pcbi.1007974 (Fenyves rule), CLM-CENGEN-THRESHOLDS, CLM-WORM-BASELINE-BELOW-STIMONLY.
=> The conclusion is NOT a pure measurement chain: it passes through an inferred/literature step, so it is only as strong as that inference.
```

This correctly walks the `CeNGEN-expression[MEASURED] → Fenyves-rule[LITERATURE]
→ edge-sign[INFERRED]` chain that task 6 asks for, and the eval records the
contrast (`DG-old-mislabel-confirmed`) so the regression is visible. **Follow-up
recommendation:** correct `tools.trace_claim._measured_kind_of_edge` itself to
read node provenance (the service tool is what the MCP/REST clients call); until
then, agents needing a provenance floor should call `walk_dependencies`.

---

## 4. Citation accuracy & source-to-claim tracing (task 4)

Spot-checked **10** claims (mix of external + repo-relative citations):

- **Path resolution: 10/10** repo-relative artifacts exist in the checkout
  (`experiments/EXP-WORM/…`, `docs/…`, `experiments/EXP-CELEGANS01/result_celegans01.json`).
- **Locator specificity:** citations carry page offsets (`PMC11446845 … off=50150`),
  line ranges (`build_receptor_sign_table.py lines 11-24`), and section anchors
  (`OBRI_CONVERGENT_SYNTHESIS_REVIEW.md Section 7 VERDICT`) — not bare file names.
- **Content support (not just path existence):** the exact figures asserted by the
  claims appear verbatim in the cited artifacts, e.g.
  `CLM-WORM-BASELINE-BELOW-STIMONLY` → *"0.0889 is itself below stim-only 0.1291"*;
  `CLM-WORM-RECEPTORSIGN-NOGO` → `M 0.106 < stim-only 0.129`, `p=0.2157`, `NO-GO`.
- The 30-Q suite independently verifies substring-level citation correctness
  (PMC11446845, CELEGANS01) and that `trace_claim` reaches the measured DOI
  `10.1073/pnas.1220560110`.

No fabricated or dangling citation was found in the sample.

---

## 5. Research-briefing capability (task 7)

New module `orkb/harness/research_briefing.py :: research_briefing(topic)`, built
on `prior_art_check`, adds three things over a raw prior-art dump: a **bottom-line
verdict** (settled-negative / contested / open / novel), a **provenance-accurate
dependency note** (via `walk_dependencies`), and a **strict honesty contract**
(every surfaced evidence finding carries a citation; off-corpus → "insufficient
evidence", no citation). Worked example in §2e; it correctly tags the receptor-
sign topic a **SETTLED NEGATIVE / DUPLICATE** with 17 distinct source artifacts.

*Minor precision/cosmetic notes (not failures):* experiment-level negatives in the
briefing surface with `<no-cite>` (they reference their own experiment id, not a
`source_ref`); and variant expansion on a broad token like "held-out" can pull a
FLY negative into a WORM briefing. Both are recall-over-precision trade-offs worth
a later tightening; neither invents evidence.

---

## 6. Longitudinal hypothesis tracking (task 10) — assessment

The lifecycle *running → reviewed → superseded* is representable today across four
fields — `experiment.verdict` (NULL ⇒ running/no-verdict), `review` rows
(`independently_reviewed`), `claim.polarity`, and `claim.superseded_by` — and the
one captured transition (receptor-sign) is fully walkable (§2c). **Gaps found:**

1. **No single explicit lifecycle state.** `maturity` and `review_status` are
   independent axes that can disagree: **77** claims are `maturity='reviewed'` but
   `review_status='not_reviewed'`; only **4** are
   `(reviewed, independently_reviewed)`. A reader must join both axes (plus
   polarity and supersession) to recover the true state.
2. **Supersession is under-captured.** The corpus has exactly **1** `supersedes`
   edge despite many experiments having concluded — so "what replaced what" is
   mostly implicit. Each resolved hypothesis that overturns an earlier in-progress
   claim should add a `supersedes` edge (as receptor-sign did).
3. **Stale transient benchmark state** (Q32) shows why longitudinal state must be
   *derived*, not hard-coded: a frozen "running" assertion goes wrong the moment
   the experiment concludes.

**Suggested minimal step (no schema change required):** a derived view that emits,
per hypothesis, `{running | reviewed_positive | reviewed_negative | superseded}`
from `(verdict, review_status, polarity, superseded_by)`, plus a convention that
every resolved claim writes a `supersedes` edge to the in-progress claim it
answers. This makes `running→reviewed→superseded` a first-class, queryable
trajectory rather than a four-field join.

---

## Deliverables (this WP-E)

- `docs/ORKB_RETRIEVAL_EVALUATION_2026-11-25.md` (this report).
- `orkb/harness/retrieval_eval.py` — adversarial retrieval-quality suite (23/23).
- `orkb/harness/dependency_graph.py` — provenance-accurate traversal (fixes the
  trace_claim MEASURED-vs-INFERRED mislabel).
- `orkb/harness/research_briefing.py` — concise, source-grounded briefing.

All read-only against the live corpus; ingest-gate exercised dry-run only; no DB
data committed.

---

## Addendum — follow-up fix applied (2026-11-25, WP-E2)

The two follow-ups from §3 and §1/§6 are now done; the MCP/REST-facing tools no
longer require agents to detour through `walk_dependencies` for honest provenance.

**1. `tools.trace_claim` corrected (the §3 weakness, in the service tool itself).**
`_measured_kind_of_edge` (free-text prose matching) is replaced by `_classify_step`,
which labels each dependency step by the **target node's own `provenance_type`**
(MEASURED / INFERRED / LITERATURE-INTERPRETED / MODEL-PREDICTED), never by edge
prose. The dangerous `"MEASURED" in evidence_ref → MEASURED` rule is removed; the
only edge-prose signal still honoured is an explicit, curated `INHERITED-ASSUMPTION`
marker, which can only make a step *more* cautious (never falsely measured). A
`supersedes` edge is now treated as history (recorded + walkable, but not counted
toward the floor and not descended into). The result adds honest fields
`rests_on_inferred_step`, `provenance_floor`, `model_predicted_steps`,
`honest_summary`, and `reaches_measured_source` is now True only when the chain
reaches a genuine measured source **with no inferred/literature hop above it**.
On the receptor-sign chain `trace_claim` now returns:

```
CLM-WORM-RECEPTORSIGN-NOGO [MEASURED] rests on provenance floor = INFERRED.
CLM-CENGEN-RECEPTORSIGN-INFERRED -> dependency_kind = INHERITED-ASSUMPTION  (was: MEASURED)
reaches_measured_source = False,  inherited_assumptions = [CLM-CENGEN-RECEPTORSIGN-INFERRED]  (was: True / [])
```

Regression test `orkb/service/test_trace_claim_provenance.py` pins this (floor=INFERRED;
the INFERRED hop is an inherited assumption not a measured endpoint; the dangerous
`reaches_measured_source=True ∧ inherited_assumptions=[]` combination is impossible)
plus a positive control (`CLM-SHIU-GLUT-INHIB-ASSUMPTION`, which rests DIRECTLY on a
measured publication with no inferred hop, still reports `reaches_measured_source=True`)
and a read-only-role check. **Result: 4/4 PASS** on the live `.20` corpus. The eval
DG4 check is re-framed from `DG-old-mislabel-confirmed` to `DG-trace-claim-fixed`
(now asserts the tool is honest); the suite remains **23/23**.

**2. Q32 reality-alignment (the §1/§6 stale transient state).** The benchmark is
bumped to v1.1. Q32 is re-pointed from the now-concluded `EXP-WORM-RECEPTORSIGN`
to a genuinely currently-running experiment (`EXP-SNSR`, the active C. elegans
reconstruction-validation line, `verdict=NULL`), so it still exercises the
"running carries no verdict" capability against reality — **not** tuned to pass. A
new **Q35** asserts the system now reports `EXP-WORM-RECEPTORSIGN` as a settled
reviewed conclusion and **not** as running (the `running → reviewed → NO-GO`
transition), backed by a new `not_running_includes` validator check. **The 30-Q
benchmark is now 35 questions, 35/35 (100%)** on the live corpus — the one prior
failure was the true-positive longitudinal signal, now encoded as current reality.

`orkb_ro` remains read-only (`INSERT INTO orkb.claim …` → `permission denied for
table claim`; claim count unchanged at 257). Code + md only; no DB data committed.
```
Reproduce (on .20, role orkb_ro):
  cd <service>  && ORKB_RO_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro" python validate_benchmark.py
  cd <harness>  && PYTHONPATH=<service> ORKB_RO_DSN="…orkb_ro" python retrieval_eval.py
```

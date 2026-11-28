# EXP-CAUSAL2HOP — FINAL independent adversarial review (pre-outreach gate)

**Date:** 2026-11-23 · **Reviewer role:** INDEPENDENT adversarial (did not write or repair the proposal) ·
**Scope:** the OWNER's final pre-outreach question — *did the competing models' predictions survive independent
review?* — with two named cruxes: **(A)** the functional twin's `f≈0` target and **(B)** the Creamer LDS
reproduction + silencing intervention. **Mode:** analysis only; CPU; recomputed/spot-checked against the actual
committed files and the shipped pretrained model, not taken from prose. **No outreach; no new data; no new
fitting; no download; no commit (director commits this `.md`). The collaboration package stays DO-NOT-SEND.**

**Materials verified:** `PROPOSAL_v4.md`, `relay_motifs_v4.json`, `relay_motifs_gen_v4.py`, `REVIEW_v3.md`,
`CREAMER_LDS_PREDICTIONS.md`, `causal2hop_lds_predict.py`, `lds_predictions.json`, `TWIN_VS_LDS_DIVERGENCE.md`,
`SALE_RICHARDSON.md`, `COLLABORATION_PACKAGE_DRAFT.md`, and the shipped
`EXP-SNSR/external/Creamer_LDS_2024/models/connectome_constrained.pkl` (gitignored, NOT committed) +
`EXP-CELEGANS01/cache/frozen_twin.pkl`.

---

## VERDICT: **PREDICTIONS SURVIVE — WITH CORRECTIONS** (2 required, both honesty/wording, no design or data change)

The experiment is a genuine, honestly-framed, well-powered **asymmetric twin-FALSIFICATION existence test** whose
headline falsifier is the **parameter-free structural null**, and whose Creamer-LDS reproduction is the **real
published connectome-constrained model with a correctly-implemented, exactly-validated node-silencing
intervention**. Concerns A and B are both answered in the affirmative with recomputed evidence. The design is not
a construction artifact and the LDS is not a proxy. **Two residual over-statements must be corrected in the
collaboration package before it is owner-decision-ready — both concern not over-selling the LDS**; neither
touches the design, the data, or the surviving verdict. This is SURVIVE-WITH-CORRECTIONS, not a rubber stamp and
not a DO-NOT-SURVIVE.

---

## Concern A — the twin's `f≈0` target: **FAIR / honestly framed — YES**

**Finding: YES.** The design does **not** claim the twin's `f≈0` is a positive biological prediction. It is used
as a near-tautological, falsifiable **null**, and the test is explicitly **asymmetric** (large `|f|` falsifies the
twin; `f≈0` only *fails to falsify*, never *confirms*). The headline falsifier is the parameter-free structural
null, not the twin and not a preprint.

**Recomputed evidence (from `relay_motifs_v4.json` + `lds_predictions.json`):**
- Twin is genuinely pinned on the selectable set: **max `|f_twin|` = 0.0298 over all 46 candidates; 0.0241 over
  the 27 PRIMARY; median `+0.0006`.** Matches the proposal's "max 0.030 / 0.024" exactly. The `f≈0` is a
  structural consequence of the dense g-imputed `W` (direct A→C term + ~300 surviving alternative paths), i.e. it
  faithfully encodes the twin's actual biological claim (SNSR-02 Δ_DEEP CI includes 0; explicit-2-hop β=0) — it is
  **not** a tuned or cherry-picked zero.
- The asymmetry is stated consistently in `PROPOSAL_v4.md` (§0, §1, §5 decision-rule-2, §6) **and** in
  `COLLABORATION_PACKAGE_DRAFT.md` (§2, §5): "`f≈0` fails to falsify the twin — a class statement with a
  compensation/parallel-path caveat, **not** positive confirmation."
- Headline is carried by the parameter-free null: PRIMARY mean `|f_null|` = **0.828**, min **0.507** (recomputed);
  the decision rule (§5.1) and the package (§2) both state the verdict "does not depend on the LDS or S&R."

**No residual over-claim on the twin itself.** The only honesty gaps found (below) are about the *LDS*, not the
twin. Concern A is clean.

---

## Concern B — the Creamer LDS: **real published model + correct silencing — YES**

**Finding: YES.** The reproduced model is the real shipped **connectome-constrained** Creamer LDS, and the
node-silencing operator is a correct intervention, independently re-verified by me against the repo's own code.

**Independently reproduced (loaded `connectome_constrained.pkl` directly, did not trust the writeup, did not
overwrite the committed JSON):**
- Model identity: `Lgssm`, `dynamics_dim = 154`, `dynamics_lags = 1`, `sample_rate = 2`, connectome mask
  `nnz = 2165`, `emissions_weights = Identity` (verified `np.allclose` to I). Exactly the model described.
- **Silencing operator is exact and correct.** Re-deriving the forward STAM integrator and comparing to the
  repo's own `lgssm_utilities.calculate_stams`: **max|diff| = 0.0** (not ~0 — bitwise 0) on sampled entries. The
  silencing clamp (zero B's incoming row + outgoing column of `W`, zero B's stim-input row) drives **max|latent_B|
  = 0.0** for all t under A-stim — B is genuinely removed. Node-silencing is the faithful analogue of the wet
  intervention. Recomputed `f_LDS` for a PRIMARY motif (AWBL→ASHL→AVDL) = **+0.5487**, matching the committed
  **+0.549**.
- **The proxy artifact was correctly diagnosed and is gone.** Over FAMILY-1 (unique-intermediate, real response)
  the α=0.95 masked-linear proxy gave median `f = +0.896` (87% `f>0.5`); the **real LDS gives median `f = +0.036`,
  24% `f>0.5`, 46% `|f|<0.1`** — recomputed from `lds_predictions.json`, matching the docs. The named proxy
  sign-flip motif **RMEL→OLLR→RMER**: proxy `−0.270` → **real `+0.009`** (and `RMEL→OLLR` is absent from the LDS
  mask, so there is no route to invert) — recomputed exactly. The edge-set mismatch (only **4185/8857 = 47%** of
  mapped motifs are 2-hop in the LDS's own mask) is real and disclosed.
- **The proposal no longer rests any discrimination claim on the proxy.** `corr(f_twin, f_LDS) = −0.11`
  (recomputed) on the v4 set; the LDS `f` enters PRIMARY *selection* nowhere as a large-effect gate, and the
  FAMILY-2/sign-flip outreach claims are retired in `PROPOSAL_v4.md` §3 (B-1) and `COLLABORATION_PACKAGE` §5.

**Provenance is clean:** `lds_predictions.json` is committed and byte-consistent with its per-motif source (0
mismatches on `f_LDS`/`f_twin`/`f_null` across all 46 relay rows); the external model/clone is `.gitignore`d and
NOT committed (`git check-ignore` confirms). Concern B is clean.

---

## Model-independence of the 27 PRIMARY — substantially TRUE, with two disclosable residual LDS touches

**The v3 MAJOR is genuinely closed.** `relay_motifs_gen_v4.py` removed the `|f_LDS|>0.5` large-effect gate from
the PRIMARY path; tier assignment is `null_carried AND NOT cook_reciprocal`, with the `|f_LDS|>0.5` gate confined
to the SECONDARY-LDS-specific definition. Recomputed invariants on all 27 PRIMARY: **0 violations** of
null-carried (`|f_null|>0.5`), measured-powered (`|ΔF/F|≥0.05`), twin-pinned (`|f_twin|<0.1`), feedforward
(no Cook reverse C→B — 0 Cook-reciprocal motifs in PRIMARY), `n≥6`. Decoupling is real: among 163 base candidates,
**92 have `|f_LDS|≤0.5`** (motifs the old rule #5 would have discarded), confirming PRIMARY is no longer the
LDS-endorsed subset. All top-level counts in `relay_motifs_v4.json` reproduce from the per-motif rows
(27 PRIMARY; 19 SECONDARY = 10 LDS-specific [5 disinhibition] + 9 Cook-reciprocal; 16 excit / 11 disinhibition;
16 at `|ΔF/F|≥0.07`; 15 at `n≥8`; 37 PRIMARY at the 0.04 context floor). The v3 MINORs (m-a "5 of 10", m-b dropped
`R_sr` column) are fixed.

**Two residual places where selection still reads the LDS (both conservative, remove-only, and currently
mis-stated as "none"):**
1. **Ratio-stability gate `|f_lds_real| ≤ 1.2`** is in the *common* filter that feeds PRIMARY (`passes_common`,
   generator line ~162). It reads the **fitted** LDS. It excludes **31** otherwise-eligible candidates (null-carried,
   measured-powered, twin-pinned, `n≥6`, both LDS edges) — several with `f_null = 1.0`, measured `|ΔF/F|` up to 0.16,
   `n` up to 9 — purely because the LDS's own response is small there and `f=ΔC/R` blows up. It only *shrinks*
   PRIMARY and is defensible as numerical hygiene, but it means "**no fitted model is used at either step**"
   (COLLABORATION_PACKAGE §2) is not literally accurate.
2. **The LDS anatomical mask** is used in the common filter to require B be "a wired relay" (both A→B, B→C present;
   feedforward on the LDS mask). This is a *structural* object (connectome-constraint binary mask), not fitted
   dynamics, and PRIMARY also requires Cook feedforward — so it is defensible — but it is a second place the
   reconstructed-connectome model touches selection.

These are the **same finding-class** REVIEW_v3 raised ("an external experimentalist reading the selection rule next
to the claim will see it in minutes"); here it is much smaller and conservative in direction, so it is a wording
correction, not a reopened MAJOR. The **discriminating** content of PRIMARY (null-carried + measured power +
twin-pin + Cook/structural wiring) and the **falsifier** (structural null) are genuinely model-independent.

---

## Surviving per-model prediction table (recomputed)

| Model | Prediction on the 27 PRIMARY | Validation status | Survives review? |
|---|---|---|---|
| **SNSR functional twin** | `f≈0` (max `|f_twin|`=0.024, median +0.0006) — the **falsification target** | SNSR-01 held-out-validated as a first-hop amplitude model; the `f≈0` silencing value is a disclosed structural near-tautology | **YES** — fair, honestly-framed null; not sold as a positive prediction |
| **Structural null (parameter-free)** | `|f|≈1` (mean `|f_null|`=0.828, min 0.507) — the **headline falsifier** and the **selector** of PRIMARY | parameter-free degree/path-count; no fitting | **YES** — carries both the per-motif falsifying prediction and the PRIMARY selection |
| **Sale & Richardson** [PREPRINT] | `f≈1`, ≈ the structural null (`corr(f_SR,f_null)` = 0.95 on the v4 set, 0.99 over all motifs; median `|f_SR−f_null|`≈0.002) | presence-validated (AUC 0.60–0.63); silencing reading is an author-unvalidated causal **extrapolation** | **YES as a corroborating-secondary** occupant of the `f≈1` camp; **cannot** be discriminated from the null (disclosed) |
| **Creamer LDS (real, fitted)** [PREPRINT] | **Split, not `f≈1`**: median `f_LDS`≈+0.02 on the v4 set; 11/27 PRIMARY are `f_LDS<0`; often `f≈0` like the twin on these motifs | reproduced; silencing operator validated **exactly** (max|diff|=0) | **YES as a corroborating-secondary annotation only** — selects nothing in PRIMARY; its per-motif sign is non-adjudicated |

**Net:** the clean two-class existence test is **twin (`f≈0`) vs structural-path-propagation (`f≈1`, carried by
the parameter-free null and corroborated by S&R)**. The real LDS is an honest, explicitly-secondary third model
that is split on these motifs — it must not be presented as a guaranteed `f≈1` ally (see correction #2). The 27
PRIMARY are model-independent in the discriminating sense (null-carried + measured-powered + feedforward-in-both +
twin-pinned); selection does **not** depend on any preprint's *predicted effect*, subject to the two
structural/numerical touches above.

---

## Required corrections to the collaboration package (before owner outreach decision)

1. **[REQUIRED — wording] Qualify the "no fitted model is used at either step / model-independent selection"
   claim** (COLLABORATION_PACKAGE §2; PROPOSAL_v4 §0/§2/§5-decision-1). State precisely: the falsifying
   *prediction* and the *discriminating* selection criteria (parameter-free null + measured power + twin-pin +
   structural Cook/LDS-mask wiring) are model-independent; the **only** places a reconstructed model's output
   touches selection are (i) the LDS's **anatomical** mask used to require B is a wired relay, and (ii) a
   conservative ratio-stability gate `|f_LDS|≤1.2` that **only removes** candidates — neither uses a fitted
   large-effect prediction and neither can inflate PRIMARY. Best fix: re-base the stability gate on a
   model-independent quantity (measured-response or null ratio-stability), or report the 31 excluded null-carried
   motifs alongside. An experimentalist will read `passes_common` and check this line first.

2. **[REQUIRED — honesty] Do not lump the real Creamer LDS into the "`f` large / carries the causal signal"
   camp** (COLLABORATION_PACKAGE §1; PROPOSAL_v4 §1 class table). On the committed PRIMARY motifs the real LDS is
   **split and frequently `f≈0`** (median ≈+0.02; 11/27 negative; `corr(f_twin,f_LDS)=−0.11`). The honest headline
   (already established in `CREAMER_LDS_PREDICTIONS.md`) is: *the structural null predicts `f≈1`; S&R corroborates;
   the real connectome-constrained LDS is a secondary annotation that is split and often predicts `f≈0` like the
   twin on these motifs.* The §1 one-line framing partially re-introduces the exact proxy-era over-claim B-1
   retired; align it with the proposal §2/§3 body, which is correct.

3. **[MINOR] Cite the `corr(f_SR,f_null)` figure that matches the committed v4 set.** The package uses "0.97"
   (the superseded v3 21-motif value); on the v4 candidate set it is **0.9474**, and over all motifs 0.991. Use
   the v4 or all-motif number. The conclusion (S&R ≈ null, not separable) is unchanged.

**Already in order (no change needed):** DO-NOT-SEND / owner-review-gated banner; no draft message to any lab;
candidate lab (Leifer/Randi) FLAG-ONLY; preprints flagged throughout; the **HARD silencing-efficacy + SIGN pilot
pre-condition** (GtACR Cl⁻-reversal caveat, "not-yet-demonstrated single-neuron silencing arm"); within-class
non-discrimination disclaimer; Cook/gap recurrence disclosed, excluded from PRIMARY, scoped gain probe;
prediction ≠ reconstruction / necessity ≠ correlation / calcium ≠ spikes carried throughout. The MVE is
comfortably met (27 PRIMARY ≫ the ~6 needed; pooled twin-vs-null Δf≈0.8).

---

## Bottom line for the owner

The competing models' predictions **survive independent review.** The twin's `f≈0` is a fair, honestly-framed
falsification target, not a construction artifact (Concern A = YES). The Creamer LDS is the real published model
with a correct, exactly-validated silencing intervention, and the earlier twin-vs-LDS "disagreement" was correctly
diagnosed as a proxy artifact and dropped (Concern B = YES). The 27 PRIMARY motifs are model-independent in the
discriminating sense. **Two honesty/wording corrections (both about not over-selling the real LDS) are required
before the package is outreach-decision-ready**; they need no new data, fitting, or redesign. After those edits,
the package is owner-decision-ready. **No commit made (director commits). No outreach. DO-NOT-SEND stands.**

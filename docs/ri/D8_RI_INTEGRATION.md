# D8 — Persistent Research-Intelligence Integration (PRD v1.0 RI / §4)

The standing capability that makes OBRI's autonomous research **prior-art-aware and provenance-backed** — not a one-time report. This documents the integration points already demonstrated operationally on 2026-11-22; it is a process spec, not new research.

## The standing loop (how RI feeds the autonomous queue)
1. **Before a substantial experiment → mandatory PRIOR-ART GATE** (§5). A Prior-Art & Critical-Review pass verifies, from primary sources, whether the question is already answered → **GO / REPRODUCE-FIRST / MODIFY / BLOCK / DATA-REQUIRED**. Proportional depth (a small diagnostic skips it). **Demonstrated:** the EXP-SNSR-02 gate returned MODIFY — caught that the Creamer LDS (preprint, same DANDI-001075) already shows connectome-helps + multi-hop, narrowed SNSR-02's novelty, and required reproducing the LDS baseline. This prevented a duplication before compute was spent.
2. **On a consequential result → independent adversarial review** before promotion; **preserve negatives**; findings/review-history never retroactively rewritten. **Demonstrated:** every consequential result this session gated through review; the review machinery corrected the director in *both* directions (over-claims: BIOREC/R2/V3-over-frame; an under-call: the V3 "execution-blocked" error, caught by the D3 audit's data-integrity check).
3. **On new evidence → update the registry + flag implications for active experiments.** Overlap with published work auto-flags a summary (prior test / controls / data / difference / justification).

## Evidence records (provenance-backed; source-of-truth = the primary source, not a model summary)
- **Literature/claims:** every consequential claim links to a DOI/PMID/repo-version with access date; preprint vs peer-reviewed distinguished (e.g. Creamer = [PP]); unverified items explicitly marked. Stored across `docs/ri/CELEGANS_ATLAS.md` (D2), `D3_PRIOR_ART_AUDIT.md` (D3), `D4_REQUIREMENTS_MATRIX.md` (D4), per-experiment `*_PRIOR_ART.md`.
- **Datasets:** `docs/ri/DATASET_REGISTRY.json` — machine-readable, with described/downloadable/verified status + the §3 fields; distinguishes many-animals from single-animal-complete.
- **Experiments & dispositions:** `D3_PRIOR_ART_AUDIT.md` (24 projects, CONTINUE/MODIFY/REPRODUCE/PAUSE/RETIRE/INTEGRATE) + the per-experiment RESULT/REVIEW tree; the durable backlog (`docs/RESEARCH_BACKLOG_2026-11-22.md`) carries live state.
- **Contradictions/open questions:** surfaced in D4 (UNKNOWN rows + blocking measurement) and D9/D7.

## Integration rules (standing)
- Decisions rest on **verified source evidence, not model-generated novelty scores**.
- No consequential experiment is RETIRED/PAUSED on an unverified summary — cite a verified source or mark "suspected, unverified."
- Data never committed; external code/data under gitignored `external/`/`cache/`; only derived md/registries committed.
- Hosts verified reachable (PubMed/PMC/Crossref/OpenAlex/arXiv/DANDI/GitHub) — no network escalation needed for RI.
- This capability is **in-repo, provenance-first**; the prior NAS/GraphRAG tiers remain owner-side infra (no cloud mount) — consistent with the ORI pilot (`project_obri_ori`).

## Status / limitations (honest)
- **Demonstrated, not fully automated:** the gate + reviews run as spawned Prior-Art/Critical-Review/Adversarial-Reviewer agents on the director's initiative, per the PRD's "logical responsibilities, few agents" guidance — not a daemon. A true monitoring/alerting Discovery agent (new-publication watch) is **not** built; it would be the next D8 increment.
- The registry is seeded (11 datasets, ~15 papers verified) — not exhaustive; WormBase (403) and a few routes remain gaps, flagged in D2.
- This is a research-decision capability, **not** a claim of automated scientific judgement; consequential calls still require the adversarial-review gate.

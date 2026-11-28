# OBRI Research Ledger — PRD v1.0 (2026-11-18)

**Priority:** High · **Type:** public scientific research website + experiment publication platform ·
**Core principle:** *scientific evidence takes precedence over presentation; communicate genuine progress
without exaggerating findings or manufacturing activity.*

## What it is
A public-facing, continuously-updated static website documenting OBRI's progression toward biological neural
reconstruction: chronological record, live experiment pipeline, per-experiment publication pages, reproducible-
code gateway, and a credibility portfolio for labs/collaborators/sponsors. Six sections: Home · Research
Timeline · Live Pipeline · Experiment Detail pages · Research Roadmap · About/Collaborate.

## HARD SAFETY GATES (binding on the harness — me)
1. **Owner-approval before any public release.** No autonomous agent publishes new scientific claims,
   unpublished results, private data, or collaboration announcements. Automated DRAFTING + deployment of
   already-approved content only. Build + preview is allowed; **production deploy is owner-gated.**
2. **No DNS changes.** Domain **openbrainri.org** is already owned; do NOT touch production DNS until the owner
   supplies config and authorizes. No public push / GitHub Pages enablement without authorization.
3. **Seed only from VERIFIED records.** Canonical source of truth = `ori/registry/` (the ORI01 experiment
   registry) + reviewed `docs/research/*_RESULTS.md` + `result_*.json`. **Never infer a successful result from
   an experiment name or a planning doc.** Counters are COMPUTED from records, never hardcoded/inflated.
4. **Honesty of evidence.** Distinguish measured observation / statistical interpretation / speculative
   hypothesis / independently-replicated finding. **Negatives are first-class.** Preserve original published
   versions; corrections are explicit amendments, not silent rewrites. No fabricated endorsements/affiliations.
5. **No public PII / controlled data.** Public/private artifact separation; license validation; secret
   scanning. Internal harness admin stays off the public site.
6. **Do not degrade active research.** Must not interrupt CAUSAL-TWIN / running experiments. No new NAS
   dependency. Use existing infra; cheap + maintainable. Code volume / page count / utilization are NOT success.

## Architecture (MVP)
Static-first, Git-backed, built from version-controlled structured records; responsive; searchable/filterable;
HTTPS. Framework: a maintained SSG (Astro) OR an equivalent generator — **MVP uses a self-contained stdlib
generator** (robust, offline, no heavy toolchain) emitting framework-agnostic JSON content records so a future
Astro/API/GraphRAG migration reads the SAME records without rewriting history. Implemented under `ledger/`.

## Experiment data model (validated schema — `ledger/schema.py`)
experiment_id · title · research_question · hypothesis · organism · research_theme · status · started_at ·
completed_at · published_at · summary · outcome_classification · key_findings · limitations · review_status ·
review_artifact · source_datasets · code_repository · code_revision · reproduction_instructions · figures ·
related_experiments · next_steps · public_visibility · publication_approval. Explicit null/unknown when not
established. Distinguish completion vs publication dates. Retain provenance back to canonical artifacts.

## Pipeline lifecycle
Proposed → Approved → Running → Analysis → Independent Review → Completed → Published (+ Blocked / Deferred /
Cancelled / Superseded / Publication-withheld). Pipeline state originates from the canonical registry, not
edited in the site.

## Publication workflow (Phase-4)
completion → independent review → **harness drafts** a candidate page from reviewed artifacts (preserving
qualifications, inventing nothing) → automated validation (schema completeness, artifact/link refs, review
status, confidentiality, source↔claim consistency, secret scan) → **owner approval** → deploy approved content
to the public branch → historical preservation (versioned; corrections = explicit amendments).

## MVP acceptance (key)
mission graspable in ~1 min · chronological progression followable without GitHub · each published experiment
has a stable URL · outcomes + limitations accurate · reproduction code/data locatable · pipeline reflects the
canonical registry · new approved experiments publish without hand-editing layouts · **publication cannot
bypass owner approval** · builds + renders on desktop/mobile · **no invented results / fabricated endorsements**
· publishing workflow tested with a clearly-marked SYNTHETIC fixture that is NEVER shown as real OBRI research.

## Execution phases
P1 repo inspection (registry, artifacts, public/private boundary — `ledger/INSPECTION.md`) · P2 foundation
(schema, transform, generator, templates) · P3 historical integration (import verified results, link artifacts)
· P4 automated publishing (draft→validate→approve→deploy) · P5 QA (fidelity, a11y, responsive, links, security,
build repeatability, publication restrictions) · P6 deployment readiness (custom-domain instructions + preview;
**request owner authorization before production deploy or DNS**).

# Governance

OBRI operates as a **maintainer-led research initiative**. Decisions are made on the basis
of **scientific evidence, reproducibility, and relevance to the mission**, not seniority.

## Who decides what
- **Routine engineering** (bug fixes, docs, refactors, tests): normal pull-request review
  by any maintainer.
- **Changes requiring explicit maintainer review** before merge:
  - new biological claims or results;
  - changes to experimental evaluation protocols or held-out splits;
  - replacing an established reference model;
  - modifying a public benchmark;
  - adding a substantial external dependency;
  - altering data-use requirements or provenance.

## Scientific-integrity rules (binding)
- Held-out validation, simple baselines, uncertainty, and an explicit **evidence level** are
  required for any empirical claim (`docs/VALIDATION_CRITERIA.md`).
- **Negative results are preserved**, not deleted. Do not alter reported benchmark results
  for presentation.
- Distinguish biological prediction / biological reproduction / simulator agreement /
  mechanistic plausibility / exploratory simulation in every public claim.

## Authorship & citation
Contributions are credited. Do not list external researchers or institutions as affiliated
without their written agreement. Cite the project via `CITATION.cff`.

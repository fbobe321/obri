# OBRI Research Intelligence (ORI) — PRD (2026-11-18)

**Priority:** P0 permanent research infrastructure · **Execution:** autonomous, bounded, with scientific
review · **Publication:** private only · **Constraint:** keep CAUSAL-TWIN running; do not starve it.

## Mission
A persistent, PROVENANCE-AWARE research-intelligence system so OBRI can discover relevant knowledge, connect
independent evidence, AVOID duplicating prior work, and pick experiments that genuinely reduce uncertainty
about biological brain reconstruction. **Make the fleet better at scientific decision-making, not busier.**

## Design principle (load-bearing)
**The evidence archive is the SOURCE OF TRUTH; the knowledge graph / GraphRAG is an INTERPRETIVE layer.**
Every graph-generated claim must be TRACEABLE to original passages, figures, dataset identifiers, and OBRI
result artifacts. **Distinguish a claim MADE BY A PAPER from a result REPRODUCED BY OBRI** everywhere.
Separate original files from machine-generated interpretations. No invented citations or results.

## HARD ENVIRONMENT CONSTRAINT (verified 2026-11-18)
This runs in an EPHEMERAL CLOUD CONTAINER: local disk only (`${DATA_ROOT}`, ~3.9TB free), **NO NAS/NFS/CIFS mount**.
=> The NAS-tiered storage (hot/warm/cold; the proposed 2TB library + 4TB experimental cache quotas) is an
**OWNER-SIDE INFRASTRUCTURE step** (ORI DB + graph indexing on an SSD compute host, NAS for persistent
archives + independent backup). It CANNOT be provisioned from this container. What RUNS HERE now = the
software/knowledge-layer PILOT, metadata-only, small, committed in-repo (or a bounded local cache), proving
the concept BEFORE any NAS deployment. RAID != backup: unique metadata/graph/manifests/findings need
independent backup (owner).

## Sources (reachability verified: OpenAlex/bioRxiv/Crossref/NCBI = 200; Europe PMC = re-verify)
OpenAlex (discovery + dedup) · Crossref (DOIs/metadata) · Europe PMC (biomedical full text + annotations) ·
PubMed/NCBI (verification) · bioRxiv (preprint monitoring) · DANDI (dataset discovery). Curated collections:
MICrONS, FlyWire, Fish1.5, C. elegans, NextBrain, + OBRI's own work. **Metadata FIRST; full text/figures/
tiles/recordings only when scientifically justified AND permitted. Respect rate limits + redistribution; NEVER
bypass authenticated access; credentials out of source control; content-hash dedup.**

## Phases (narrow pilot first)
- **P1 inventory + architecture:** audit OBRI's own datasets/manifests/scoreboard/experiment registries;
  inspect storage/mounts/permissions/backup (done: no NAS here); stable IDs for papers/datasets/claims/
  experiments/findings; choose metadata-DB / vector / graph / object layout by MEASURED scale.
- **P2 ingestion:** incremental connectors; metadata-first; preserve URLs/IDs/versions/dates/corrections/
  retractions/licenses.
- **P3 multimodal archive:** PDF text/tables/captions; image/microscopy/segmentation METADATA; dataset
  DESCRIPTIONS; code/repro metadata; OBRI experiment records + reviewer findings + NEGATIVES. Keep originals
  separate from interpretations; image-derived model descriptions != direct biological measurements.
- **P4 evidence graph + retrieval:** relate unknowns/hypotheses/claims/measurements/methods/datasets/
  organisms/experiments/findings/limitations; each claim keeps source location + evidence TYPE; SUPPORTING vs
  CONTRADICTING vs QUALIFYING vs SUPERSEDING separate; track same claim across papers from one underlying
  experiment; hybrid keyword+vector+graph retrieval; BENCHMARK accuracy + citation fidelity on a fixed
  OBRI-question set BEFORE scaling.
- **P5 scientific memory:** import all REVIEWED OBRI experiment records; before a new experiment, query for
  prior OBRI attempts / published equivalents / strong baselines / known negatives / available datasets /
  unresolved confounds / what-the-experiment-adds. FLAG potential duplicates but NEVER auto-reject a justified
  independent replication.
- **P6 monitoring:** daily incremental; weekly synthesized briefing; immediate alerts only for consequential
  findings scored by new-measurement-capability / accessible-dataset / strong-causal-result /
  changes-a-critical-assumption (NOT "mentions mind uploading"). Dedup alerts; preprint vs peer-reviewed; new
  vs re-indexed dataset. Do NOT auto-authorize experiments on a high score.
- **P7 decision integration:** connect to the Critical Unknowns Register; rank opportunities by EXPECTED
  UNCERTAINTY REDUCTION (not agent utilization); record accepted/rejected/deferred with reasoning + evidence.

## Validation gates (must demonstrate before scaling)
reliable duplicate detection (preprint<->published) · accurate source-linked retrieval · identifies relevant
prior OBRI NEGATIVES · correctly separates observation vs interpretation vs causal finding · NO invented
citations/results · stable indexing after interruption · MEASURABLE improvement over keyword+vector-only on
representative decisions. Maintain a BLINDED eval set with independently-checked answers; do NOT tune on it
then report it as independent.

## Resource controls / stop conditions
Bounded pilot corpus; measure ingestion/latency/indexing-cost/storage-growth/decision-quality; dedup by hash;
quotas + incremental + selective caching; independent backup of unique metadata/annotations/findings. STOP:
don't expand just to grow doc count; no bulk scans/downloads without demonstrated need; don't extract graph
entities that don't improve retrieval/decisions; PAUSE a source if licensing/access/provenance unclear.

## Success criterion
ORI succeeds when it DEMONSTRABLY improves OBRI's decisions: locating evidence, preventing repeated work,
detecting consequential discoveries, selecting more informative experiments. The target capability: answer
"what is the most important experiment we haven't performed, what does neuroscience already know about it,
and what evidence would change our understanding?" **Begin with the bounded pilot; preserve CAUSAL-TWIN;
expand only after independent validation. This is scheduled incremental maintenance, NOT an excuse to
manufacture research.**

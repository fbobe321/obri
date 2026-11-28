-- ORKB Phase-3 — ADDITIVE schema extension for full-corpus ingestion.
-- Reversible: everything here is `DROP TABLE/VIEW orkb.document* ...` away; it touches NONE of the
-- Phase-2 tables, enums, invariants, or views. Applied idempotently (IF NOT EXISTS).
--
-- Rationale (ORKB_PHASE3_INGESTION.md): the Phase-2 spine already models publications, datasets,
-- experiments, measurements, claims, reviews and the provenance graph. The one gap for "recover prior
-- experiments/notes/decisions by query" is the large PROSE corpus (research notes, decision docs,
-- dataset-inspection docs, agent memories) that is neither an external publication nor a single claim.
-- `orkb.document` indexes that prose as full-text-searchable metadata (+ source_ref provenance), WITHOUT
-- ingesting bulk data and WITHOUT fabricating evidence_status for prose. Claims still come only from
-- structured sources (scoreboard cells, findings registry, declared note verdicts, review verdicts).

SET search_path = orkb, public;

CREATE TABLE IF NOT EXISTS orkb.document (
  id             TEXT PRIMARY KEY,           -- DOC-<slug>
  path           TEXT NOT NULL,              -- repo-relative artifact path
  title          TEXT,                       -- first H1 / frontmatter name
  doc_type       TEXT NOT NULL,              -- research_note | decision | experiment_note |
                                             --   dataset_inspection | memory | scoreboard
  experiment_id  TEXT REFERENCES orkb.experiment(id),   -- enclosing EXP-* if resolvable, else NULL
  summary_text   TEXT,                       -- title + leading excerpt (for full-text recall)
  source_dataset TEXT,                       -- held-out-hygiene provenance tag
  commit_hash    TEXT,
  content_hash   TEXT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  tsv            tsvector GENERATED ALWAYS AS
                   (to_tsvector('english',
                      coalesce(title,'')||' '||coalesce(id,'')||' '||coalesce(path,'')||' '||coalesce(summary_text,''))) STORED
);
CREATE INDEX IF NOT EXISTS document_tsv_idx   ON orkb.document USING GIN (tsv);
CREATE INDEX IF NOT EXISTS document_type_idx  ON orkb.document (doc_type);
CREATE INDEX IF NOT EXISTS document_exp_idx   ON orkb.document (experiment_id);
CREATE INDEX IF NOT EXISTS document_pathlower_idx ON orkb.document (lower(path));

COMMENT ON TABLE orkb.document IS
  'Phase-3 full-text index of OBRI prose corpus (notes/decisions/memories/dataset-inspections). '
  'Metadata + excerpt only; no bulk data, no fabricated evidence_status. Reversible (DROP TABLE).';

-- Convenience view: documents joined to their provenance rows (symmetry with v_claim_provenance).
CREATE OR REPLACE VIEW orkb.v_document_provenance AS
SELECT d.id, d.doc_type, d.title, d.path, d.experiment_id, d.source_dataset,
       array_agg(DISTINCT (s.path || coalesce(':'||s.locator,''))) FILTER (WHERE s.id IS NOT NULL) AS sources
FROM orkb.document d
LEFT JOIN orkb.source_ref s ON s.owner_table='document' AND s.owner_id=d.id
GROUP BY d.id;

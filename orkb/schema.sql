-- ORKB — OBRI Research Knowledge Base — Phase-2 evidence schema
-- Target: PostgreSQL (user-local conda install on .20, localhost only, data dir ${ORKB_DATA_DIR}/pgdata)
-- Design: docs/ORKB_ARCHITECTURE.md §2/§3. Provenance graph, NOT a document library.
--
-- Honesty invariants enforced IN-DB (deferred constraint triggers):
--   (a) a claim with no source_ref is rejected (mirrors ledger provenance.source_paths non-empty);
--   (b) a claim cannot be review_status='independently_reviewed' without a matching review row;
--   (c) 'negative' polarity is a first-class outcome (enum value; never penalized / downgraded).
-- History is append-only: corrections insert a NEW claim version + a 'supersedes' edge; the old
--   row is retained and marked superseded_by. No destructive UPDATE/DELETE of scientific rows.
-- Vocabularies are closed and reuse ori/provenance.py + ledger/schema.py verbatim.

CREATE SCHEMA IF NOT EXISTS orkb;
SET search_path = orkb, public;

-- ---------------------------------------------------------------------------
-- Closed vocabularies (enums)
-- ---------------------------------------------------------------------------
-- Axis 1 — the directive's five evidence/provenance labels (stored as provenance_type).
CREATE TYPE orkb.evidence_status AS ENUM
  ('MEASURED','INFERRED','MODEL-PREDICTED','LITERATURE-INTERPRETED','SPECULATIVE');

-- ORI's coarser evidence_class, retained for continuity with ori/provenance.py + ledger/schema.py.
CREATE TYPE orkb.evidence_class AS ENUM
  ('synthetic_validation','held_out_biological_prediction',
   'cross_session_biological_generalization','causal','qualification');

-- Axis 2 — review status (preliminary != reviewed), from ledger/schema.py REVIEW_STATUS.
CREATE TYPE orkb.review_status AS ENUM
  ('not_reviewed','in_review','independently_reviewed');

-- Display-only maturity (ledger/schema.py MATURITY).
CREATE TYPE orkb.maturity AS ENUM ('reviewed','awaiting_review','preliminary');

-- Outcome / polarity. 'negative' is first-class (ori/provenance.py VERDICTS + ledger OUTCOMES).
CREATE TYPE orkb.polarity AS ENUM ('positive','negative','mixed','inconclusive','unknown');

-- Axis 3 — relationship semantics (ORKB_ARCHITECTURE.md §2.2, closed set).
CREATE TYPE orkb.relation AS ENUM
  ('supports','contradicts','reproduces','supersedes','depends_on');

-- ---------------------------------------------------------------------------
-- Provenance backbone: source_ref (polymorphic → any owner row)
-- ---------------------------------------------------------------------------
CREATE TABLE orkb.source_ref (
  id           BIGSERIAL PRIMARY KEY,
  owner_table  TEXT NOT NULL,              -- e.g. 'claim','experiment','publication','mechanism'
  owner_id     TEXT NOT NULL,              -- the owner's business id
  path         TEXT NOT NULL,              -- repo-relative artifact path (never empty)
  locator      TEXT,                       -- page/section/line/experiment-id anchor within the artifact
  commit_hash  TEXT,                       -- git commit pinning the artifact state
  content_hash TEXT,                       -- sha256:... of the source fragment (ori/provenance.py def)
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT source_ref_path_nonempty CHECK (length(trim(path)) > 0)
);
CREATE INDEX source_ref_owner_idx ON orkb.source_ref (owner_table, owner_id);

-- ---------------------------------------------------------------------------
-- Entity tables
-- ---------------------------------------------------------------------------
CREATE TABLE orkb.publication (
  id           TEXT PRIMARY KEY,           -- DOI / DANDI id / stable id
  type         TEXT,                       -- paper / preprint / dataset-doi / dandiset
  doi          TEXT,
  title        TEXT NOT NULL,
  year         TEXT,
  venue        TEXT,
  license      TEXT,
  source_api   TEXT,                       -- datacite / crossref / dandi / manual
  retrieved_at TIMESTAMPTZ,
  content_hash TEXT,
  tsv          tsvector GENERATED ALWAYS AS
                 (to_tsvector('english',
                    coalesce(title,'')||' '||coalesce(id,'')||' '||coalesce(doi,'')||' '||coalesce(venue,''))) STORED
);
CREATE INDEX publication_tsv_idx ON orkb.publication USING GIN (tsv);
CREATE INDEX publication_doi_idx ON orkb.publication (lower(doi));      -- exact identifier lookup
CREATE INDEX publication_idlower_idx ON orkb.publication (lower(id));

CREATE TABLE orkb.author (
  id   BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL UNIQUE
);
CREATE TABLE orkb.publication_author (
  publication_id TEXT NOT NULL REFERENCES orkb.publication(id) ON DELETE CASCADE,
  author_id      BIGINT NOT NULL REFERENCES orkb.author(id) ON DELETE CASCADE,
  ord            INT,
  PRIMARY KEY (publication_id, author_id)
);

CREATE TABLE orkb.dataset (
  id                 TEXT PRIMARY KEY,      -- e.g. DANDI:001075, connectome:Cook2019
  name               TEXT NOT NULL,
  repo_url           TEXT,
  species_strain     TEXT,
  modality           TEXT,
  availability       TEXT,                  -- described / downloadable / locally_verified
  access_conditions  TEXT,
  license            TEXT,
  primary_pub_doi    TEXT,
  source_dataset     TEXT,                  -- held-out-hygiene tag (provenance of the slice)
  content_hash       TEXT,
  tsv                tsvector GENERATED ALWAYS AS
                       (to_tsvector('english', coalesce(name,'')||' '||coalesce(id,'')||' '||coalesce(species_strain,''))) STORED
);
CREATE INDEX dataset_tsv_idx ON orkb.dataset USING GIN (tsv);
CREATE INDEX dataset_idlower_idx ON orkb.dataset (lower(id));

CREATE TABLE orkb.dataset_version (
  id          BIGSERIAL PRIMARY KEY,
  dataset_id  TEXT NOT NULL REFERENCES orkb.dataset(id) ON DELETE CASCADE,
  version     TEXT,
  n_assets    TEXT,
  size        TEXT,
  checksum    TEXT
);

CREATE TABLE orkb.mechanism (
  id                    TEXT PRIMARY KEY,   -- F1..F8
  name                  TEXT NOT NULL,
  species               TEXT,
  status_representation TEXT,
  current_representation TEXT,
  parameter_provenance  TEXT,
  identifiability       TEXT,
  prediction_affected   TEXT,
  content_hash          TEXT,
  tsv                   tsvector GENERATED ALWAYS AS
                          (to_tsvector('english', coalesce(name,'')||' '||coalesce(id,'')||' '||coalesce(status_representation,''))) STORED
);
CREATE INDEX mechanism_tsv_idx ON orkb.mechanism USING GIN (tsv);

-- Named biological identifiers (neurons / synapses / circuits / species) for exact full-text.
CREATE TABLE orkb.entity_bio (
  id           TEXT PRIMARY KEY,
  kind         TEXT NOT NULL,               -- neuron / synapse / circuit / species
  name         TEXT NOT NULL,
  species      TEXT,
  aliases      TEXT,
  content_hash TEXT,
  tsv          tsvector GENERATED ALWAYS AS
                 (to_tsvector('english', coalesce(name,'')||' '||coalesce(aliases,'')||' '||coalesce(species,''))) STORED
);
CREATE INDEX entity_bio_tsv_idx ON orkb.entity_bio USING GIN (tsv);
CREATE INDEX entity_bio_namelower_idx ON orkb.entity_bio (lower(name));

CREATE TABLE orkb.model (
  id             TEXT PRIMARY KEY,
  description    TEXT,
  core_equations TEXT,
  param_provenance TEXT,
  content_hash   TEXT
);

CREATE TABLE orkb.experiment (
  id              TEXT PRIMARY KEY,         -- EXP-*
  title           TEXT,
  question        TEXT,
  hypothesis      TEXT,
  method_summary  TEXT,
  program         TEXT,
  status          TEXT,                     -- lifecycle (ledger LIFECYCLE + extra)
  verdict         orkb.polarity,            -- NULL == no verdict (e.g. in-flight frozen run)
  commit_hash     TEXT,
  key_limitation  TEXT,
  source_dataset  TEXT,                     -- held-out-hygiene tag
  content_hash    TEXT,
  tsv             tsvector GENERATED ALWAYS AS
                    (to_tsvector('english', coalesce(title,'')||' '||coalesce(id,'')||' '||coalesce(question,'')||' '||coalesce(program,''))) STORED
);
CREATE INDEX experiment_tsv_idx ON orkb.experiment USING GIN (tsv);
CREATE INDEX experiment_idlower_idx ON orkb.experiment (lower(id));

CREATE TABLE orkb.measurement (
  id            BIGSERIAL PRIMARY KEY,
  experiment_id TEXT NOT NULL REFERENCES orkb.experiment(id) ON DELETE CASCADE,
  metric_name   TEXT NOT NULL,
  value         DOUBLE PRECISION,
  ci_low        DOUBLE PRECISION,
  ci_high       DOUBLE PRECISION,
  baseline      TEXT,
  dataset_id    TEXT REFERENCES orkb.dataset(id)
);

CREATE TABLE orkb.review (
  id            TEXT PRIMARY KEY,
  experiment_id TEXT REFERENCES orkb.experiment(id) ON DELETE CASCADE,
  verdict       TEXT,                       -- e.g. GO / CHANGES-REQUIRED / NO-GO / free text
  review_status orkb.review_status NOT NULL DEFAULT 'independently_reviewed',
  reviewer      TEXT,
  artifact_path TEXT,
  content_hash  TEXT
);

CREATE TABLE orkb.open_question (
  id                  TEXT PRIMARY KEY,
  text                TEXT NOT NULL,
  blocking_measurement TEXT,
  resolving_experiment TEXT REFERENCES orkb.experiment(id),
  content_hash        TEXT
);

-- Core claim table — append-only + content-hashed; every row traces to >=1 source_ref.
CREATE TABLE orkb.claim (
  id             TEXT PRIMARY KEY,
  statement      TEXT NOT NULL,
  experiment_id  TEXT REFERENCES orkb.experiment(id),
  publication_id TEXT REFERENCES orkb.publication(id),
  provenance_type orkb.evidence_status NOT NULL,   -- Axis 1 (directive's five)
  evidence_class orkb.evidence_class,               -- ORI continuity (secondary)
  review_status  orkb.review_status NOT NULL DEFAULT 'not_reviewed',
  maturity       orkb.maturity NOT NULL DEFAULT 'preliminary',
  polarity       orkb.polarity NOT NULL DEFAULT 'unknown',
  version        INT NOT NULL DEFAULT 1,
  supersedes_id  TEXT REFERENCES orkb.claim(id),    -- this row corrects/replaces that one
  superseded_by  TEXT REFERENCES orkb.claim(id),    -- that row replaces this one
  content_hash   TEXT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  tsv            tsvector GENERATED ALWAYS AS
                   (to_tsvector('english', coalesce(statement,'')||' '||coalesce(id,''))) STORED
);
CREATE INDEX claim_tsv_idx ON orkb.claim USING GIN (tsv);
CREATE INDEX claim_experiment_idx ON orkb.claim (experiment_id);
CREATE INDEX claim_publication_idx ON orkb.claim (publication_id);

-- The provenance graph: claim ↔ claim/experiment/publication edges (ORKB_ARCHITECTURE.md §2.2).
CREATE TABLE orkb.claim_relationship (
  id            BIGSERIAL PRIMARY KEY,
  from_type     TEXT NOT NULL,              -- 'claim'
  from_id       TEXT NOT NULL,
  to_type       TEXT NOT NULL,              -- 'claim' | 'experiment' | 'publication'
  to_id         TEXT NOT NULL,
  relation      orkb.relation NOT NULL,
  evidence_ref  TEXT,                       -- path/locator supporting the edge
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  superseded_by BIGINT REFERENCES orkb.claim_relationship(id)
);
CREATE INDEX claim_rel_from_idx ON orkb.claim_relationship (from_type, from_id);
CREATE INDEX claim_rel_to_idx   ON orkb.claim_relationship (to_type, to_id);
CREATE INDEX claim_rel_relation_idx ON orkb.claim_relationship (relation);

-- pgvector column stub (DEFERRED per ORKB_ARCHITECTURE.md §6 — reserved so adoption is additive).
-- Intentionally a plain column comment, not a vector type (extension not installed in Phase 2).
COMMENT ON TABLE orkb.claim IS
  'Append-only provenance-carrying claims. pgvector embedding column DEFERRED (ORKB_ARCHITECTURE.md §6).';

-- ---------------------------------------------------------------------------
-- Honesty invariants (deferred constraint triggers — checked at COMMIT)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION orkb.assert_claim_has_source() RETURNS trigger AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM orkb.source_ref
                 WHERE owner_table='claim' AND owner_id = NEW.id) THEN
    RAISE EXCEPTION 'honesty invariant: claim % has no source_ref (every claim must trace to an artifact)', NEW.id;
  END IF;
  RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER claim_requires_source
  AFTER INSERT OR UPDATE ON orkb.claim
  DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW EXECUTE FUNCTION orkb.assert_claim_has_source();

CREATE OR REPLACE FUNCTION orkb.assert_reviewed_claim_has_review() RETURNS trigger AS $$
BEGIN
  IF NEW.review_status = 'independently_reviewed' THEN
    IF NEW.experiment_id IS NULL OR NOT EXISTS (
         SELECT 1 FROM orkb.review r
         WHERE r.experiment_id = NEW.experiment_id
           AND r.review_status = 'independently_reviewed') THEN
      RAISE EXCEPTION 'honesty invariant: claim % marked independently_reviewed without a matching review row', NEW.id;
    END IF;
  END IF;
  RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER claim_reviewed_needs_review
  AFTER INSERT OR UPDATE ON orkb.claim
  DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW EXECUTE FUNCTION orkb.assert_reviewed_claim_has_review();

-- ---------------------------------------------------------------------------
-- Read-only convenience views (Phase-4 preview; non-destructive)
-- ---------------------------------------------------------------------------
-- claim → its provenance (source refs collapsed)
CREATE VIEW orkb.v_claim_provenance AS
SELECT c.id, c.statement, c.provenance_type, c.evidence_class, c.review_status,
       c.maturity, c.polarity, c.experiment_id, c.publication_id,
       array_agg(DISTINCT (s.path || coalesce(':'||s.locator,''))) AS sources
FROM orkb.claim c
LEFT JOIN orkb.source_ref s ON s.owner_table='claim' AND s.owner_id=c.id
GROUP BY c.id;

-- contradictions / supersessions surfaced as a single edge view
CREATE VIEW orkb.v_conflicts AS
SELECT from_id AS claim_id, relation, to_type, to_id, evidence_ref
FROM orkb.claim_relationship
WHERE relation IN ('contradicts','supersedes');

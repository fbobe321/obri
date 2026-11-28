-- ORKB read-only service role — idempotent setup.
-- The service tools (orkb/service/tools.py) connect as this role, NEVER as the
-- bootstrap `orkb` superuser. It has SELECT-only on schema orkb and no DDL.
--
-- Apply on .20:
--   ${ORKB_DATA_DIR}/pgenv/bin/psql -h 127.0.0.1 -p 5440 -U orkb -d orkb -v ON_ERROR_STOP=1 \
--     -f orkb/service/role_orkb_ro.sql
-- Safe to re-run. Contains NO password (localhost trust-auth / ~/.pgpass supplies any credential).

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='orkb_ro') THEN
    CREATE ROLE orkb_ro LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION;
  END IF;
END$$;

-- Re-assert the non-privileged attributes every run (idempotent hardening).
ALTER ROLE orkb_ro NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;

-- Connect + read only.
GRANT CONNECT ON DATABASE orkb TO orkb_ro;
GRANT USAGE  ON SCHEMA orkb   TO orkb_ro;
REVOKE CREATE ON SCHEMA orkb  FROM orkb_ro;         -- no new objects
GRANT  SELECT ON ALL TABLES IN SCHEMA orkb TO orkb_ro;   -- includes the read-only views
ALTER DEFAULT PRIVILEGES FOR ROLE orkb IN SCHEMA orkb
  GRANT SELECT ON TABLES TO orkb_ro;                 -- future tables stay readable, still read-only

-- Belt-and-braces: make sure NO write / sequence / function privilege leaked in.
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON ALL TABLES    IN SCHEMA orkb FROM orkb_ro;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA orkb FROM orkb_ro;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA orkb FROM orkb_ro;

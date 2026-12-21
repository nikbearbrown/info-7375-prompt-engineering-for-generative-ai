-- 0001_core.sql: tables shared by every ingestion job.
-- History is append-only. Only a run's status, counters and finish time change.

CREATE TABLE providers (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  slug          TEXT NOT NULL UNIQUE,
  display_name  TEXT NOT NULL,
  source_type   TEXT NOT NULL CHECK (source_type IN ('website_endpoint','documented_api','public_api','rpc')),
  enabled       BOOLEAN NOT NULL DEFAULT true
);

CREATE TABLE corridors (
  id                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code                  TEXT NOT NULL UNIQUE,          -- e.g. 'US-IN'
  source_country        CHAR(2) NOT NULL,
  destination_country   CHAR(2) NOT NULL,
  source_currency       CHAR(3) NOT NULL,
  destination_currency  CHAR(3) NOT NULL,
  UNIQUE (source_country, destination_country, source_currency, destination_currency)
);

CREATE TABLE ingestion_runs (
  id               UUID PRIMARY KEY,
  job_key          TEXT NOT NULL,                       -- e.g. 'remittance:wise'
  data_origin      TEXT NOT NULL CHECK (data_origin IN ('live','fixture')),
  status           TEXT NOT NULL CHECK (status IN ('running','success','partial','failed')),
  started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at      TIMESTAMPTZ,
  requests_made    INT NOT NULL DEFAULT 0,
  quotes_stored    INT NOT NULL DEFAULT 0,
  quotes_rejected  INT NOT NULL DEFAULT 0,
  errors_count     INT NOT NULL DEFAULT 0,
  error_summary    TEXT,
  code_version     TEXT NOT NULL
);
CREATE INDEX ingestion_runs_job_started_idx ON ingestion_runs (job_key, started_at DESC);

CREATE TABLE ingestion_errors (
  id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id          UUID NOT NULL REFERENCES ingestion_runs(id),
  provider_slug   TEXT,
  request_key     TEXT,
  variant_key     TEXT,                                 -- set for per-variant rejections
  error_category  TEXT NOT NULL CHECK (error_category IN (
                    'timeout','throttled','blocked','http_transient','http_permanent',
                    'invalid_payload','provider_error','unsupported_route',
                    'validation_rejected','db_error','deadline_exceeded','internal_error')),
  safe_message    TEXT NOT NULL,                        -- no secrets, no raw payloads
  attempt         INT NOT NULL DEFAULT 1,
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ingestion_errors_run_idx ON ingestion_errors (run_id);

-- Seed data ------------------------------------------------------------------

INSERT INTO providers (slug, display_name, source_type) VALUES
  ('wise',          'Wise',          'website_endpoint'),
  ('western_union', 'Western Union', 'website_endpoint');

INSERT INTO corridors (code, source_country, destination_country, source_currency, destination_currency) VALUES
  ('US-MX', 'US', 'MX', 'USD', 'MXN'),
  ('US-IN', 'US', 'IN', 'USD', 'INR'),
  ('US-PH', 'US', 'PH', 'USD', 'PHP'),
  ('US-BR', 'US', 'BR', 'USD', 'BRL'),
  ('US-TR', 'US', 'TR', 'USD', 'TRY'),
  ('US-GT', 'US', 'GT', 'USD', 'GTQ'),
  ('US-DO', 'US', 'DO', 'USD', 'DOP'),
  ('US-AR', 'US', 'AR', 'USD', 'ARS'),
  ('US-NG', 'US', 'NG', 'USD', 'NGN'),
  ('US-ID', 'US', 'ID', 'USD', 'IDR');

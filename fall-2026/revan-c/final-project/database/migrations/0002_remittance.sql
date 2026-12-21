-- 0002_remittance.sql: one row per (run, request, payment variant) remittance quote.
-- Money and rates are NUMERIC. NULL means unknown; 0 means a confirmed zero.

CREATE TABLE quote_observations (
  id                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id                UUID   NOT NULL REFERENCES ingestion_runs(id),
  provider_id           BIGINT NOT NULL REFERENCES providers(id),
  corridor_id           BIGINT NOT NULL REFERENCES corridors(id),
  data_origin           TEXT   NOT NULL CHECK (data_origin IN ('live','fixture')),
  source_endpoint       TEXT   NOT NULL,             -- 'wise_v3', 'wise_v4_comparison', 'wu_catalog'
  request_key           TEXT   NOT NULL,
  variant_key           TEXT   NOT NULL,

  requested_amount      NUMERIC(20,8) NOT NULL CHECK (requested_amount > 0),
  amount_basis          TEXT   NOT NULL CHECK (amount_basis IN ('sender_total','send_principal')),
  send_currency         CHAR(3) NOT NULL,
  receive_currency      CHAR(3) NOT NULL,
  sender_total          NUMERIC(20,8) CHECK (sender_total > 0),
  principal             NUMERIC(20,8) CHECK (principal > 0),
  recipient_amount      NUMERIC(24,8) NOT NULL CHECK (recipient_amount > 0),
  rate                  NUMERIC(24,12) CHECK (rate > 0),

  fee_amount            NUMERIC(20,8) CHECK (fee_amount >= 0),
  fee_currency          CHAR(3),
  fee_provider          NUMERIC(20,8),
  fee_pay_in            NUMERIC(20,8),
  fee_discount          NUMERIC(20,8),
  fee_inclusion         TEXT NOT NULL CHECK (fee_inclusion IN ('included_in_sender_total','added_on_top','unknown')),

  pay_in_code           TEXT NOT NULL,
  pay_in_category       TEXT NOT NULL,
  pay_out_code          TEXT NOT NULL,
  pay_out_category      TEXT NOT NULL,
  payout_service        TEXT,
  delivery_min_minutes  INT CHECK (delivery_min_minutes >= 0),
  delivery_max_minutes  INT CHECK (delivery_max_minutes >= 0),
  speed_label           TEXT,

  quote_type            TEXT NOT NULL CHECK (quote_type IN ('indicative','firm','unknown')),
  observed_at           TIMESTAMPTZ NOT NULL,
  provider_created_at   TIMESTAMPTZ,
  expires_at            TIMESTAMPTZ,
  source_ref            TEXT NOT NULL,              -- sanitized endpoint + payload sha256, or fixture id
  parser_version        TEXT NOT NULL,
  quality_status        TEXT NOT NULL CHECK (quality_status IN ('ok','unverified_arithmetic')),

  UNIQUE (run_id, request_key, variant_key),
  CHECK (fee_amount IS NULL OR fee_currency IS NOT NULL),
  CHECK (delivery_min_minutes IS NULL OR delivery_max_minutes IS NULL OR delivery_min_minutes <= delivery_max_minutes)
);

CREATE INDEX quote_observations_run_idx      ON quote_observations (run_id);
CREATE INDEX quote_observations_corridor_idx ON quote_observations (corridor_id);
CREATE INDEX quote_observations_latest_idx   ON quote_observations
  (provider_id, corridor_id, requested_amount, variant_key, observed_at DESC);

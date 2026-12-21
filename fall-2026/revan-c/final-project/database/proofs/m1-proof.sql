-- M1 SQL proof. Read-only: SELECT statements only, in one READ ONLY transaction.
-- Run:  psql "$DATABASE_URL" -X -f database/proofs/m1-proof.sql
-- Every "expect 0" query must return no rows (or 0).

\pset footer off
\pset null '(null)'
BEGIN TRANSACTION READ ONLY;

\echo '== P1. Migrations applied (expect 0001..0004)'
SELECT version FROM schema_migrations ORDER BY version;

\echo '== P2. Runs per job, origin and status'
SELECT job_key, data_origin, status, count(*) AS runs,
       sum(requests_made) AS requests, sum(quotes_stored) AS rows_stored, sum(errors_count) AS errors
  FROM ingestion_runs
 GROUP BY 1, 2, 3
 ORDER BY 1, 2, 3;

\echo '== P3. History: distinct runs that wrote rows, per table and origin (expect >= 2 per table)'
SELECT 'quote_observations' AS tbl, data_origin, count(DISTINCT run_id) AS runs, count(*) AS rows FROM quote_observations GROUP BY 2
UNION ALL
SELECT 'fx_reference_rates', data_origin, count(DISTINCT run_id), count(*) FROM fx_reference_rates GROUP BY 2
UNION ALL
SELECT 'exchange_bids', data_origin, count(DISTINCT run_id), count(*) FROM exchange_bids GROUP BY 2
UNION ALL
SELECT 'network_fee_observations', data_origin, count(DISTINCT run_id), count(*) FROM network_fee_observations GROUP BY 2
ORDER BY 1, 2;

\echo '== P4. Same request in different runs keeps separate rows (one example per table)'
SELECT 'quote_observations' AS tbl, request_key AS key, count(DISTINCT run_id) AS runs, min(observed_at) AS first_seen, max(observed_at) AS last_seen
  FROM quote_observations GROUP BY request_key ORDER BY count(DISTINCT run_id) DESC LIMIT 1;
SELECT 'exchange_bids' AS tbl, p.slug || ' ' || b.asset || '-' || b.quote_currency AS key, count(DISTINCT run_id) AS runs, min(observed_at) AS first_seen, max(observed_at) AS last_seen
  FROM exchange_bids b JOIN providers p ON p.id = b.provider_id GROUP BY 2 ORDER BY 3 DESC, 2 LIMIT 1;

\echo '== P5. Duplicates on the natural keys (expect 0 rows)'
SELECT 'quote_observations' AS tbl, count(*) AS dup_groups FROM (
  SELECT 1 FROM quote_observations GROUP BY run_id, request_key, variant_key HAVING count(*) > 1) d
UNION ALL
SELECT 'fx_reference_rates', count(*) FROM (
  SELECT 1 FROM fx_reference_rates GROUP BY run_id, provider_id, base_currency, quote_currency HAVING count(*) > 1) d
UNION ALL
SELECT 'exchange_bids', count(*) FROM (
  SELECT 1 FROM exchange_bids GROUP BY run_id, provider_id, asset, quote_currency HAVING count(*) > 1) d
UNION ALL
SELECT 'network_fee_observations', count(*) FROM (
  SELECT 1 FROM network_fee_observations GROUP BY run_id, chain, transfer_kind HAVING count(*) > 1) d;

\echo '== P6. Fixture labelling: origin and source_ref disagree (expect 0 everywhere)'
SELECT 'quote_observations' AS tbl, count(*) FILTER (WHERE (data_origin = 'fixture') <> (source_ref LIKE 'fixture://%')) AS mismatched FROM quote_observations
UNION ALL
SELECT 'fx_reference_rates', count(*) FILTER (WHERE (data_origin = 'fixture') <> (source_ref LIKE 'fixture://%')) FROM fx_reference_rates
UNION ALL
SELECT 'exchange_bids', count(*) FILTER (WHERE (data_origin = 'fixture') <> (source_ref LIKE 'fixture://%')) FROM exchange_bids
UNION ALL
SELECT 'network_fee_observations', count(*) FILTER (WHERE (data_origin = 'fixture') <> (source_ref LIKE 'fixture://%')) FROM network_fee_observations;

\echo '== P7. Rows whose origin differs from their run (expect 0)'
SELECT count(*) AS mismatched FROM (
  SELECT q.data_origin, r.data_origin AS run_origin FROM quote_observations q JOIN ingestion_runs r ON r.id = q.run_id
  UNION ALL SELECT x.data_origin, r.data_origin FROM fx_reference_rates x JOIN ingestion_runs r ON r.id = x.run_id
  UNION ALL SELECT x.data_origin, r.data_origin FROM exchange_bids x JOIN ingestion_runs r ON r.id = x.run_id
  UNION ALL SELECT x.data_origin, r.data_origin FROM network_fee_observations x JOIN ingestion_runs r ON r.id = x.run_id
) t WHERE data_origin <> run_origin;

\echo '== P8. Unknown vs zero: fee_discount and principal (NULL = unknown, 0 = confirmed zero)'
SELECT p.slug, q.data_origin,
       count(*) FILTER (WHERE q.fee_discount IS NULL) AS discount_unknown,
       count(*) FILTER (WHERE q.fee_discount = 0)     AS discount_zero,
       count(*) FILTER (WHERE q.principal IS NULL)    AS principal_unknown,
       count(*) FILTER (WHERE q.sender_total IS NULL) AS sender_total_unknown
  FROM quote_observations q JOIN providers p ON p.id = q.provider_id
 GROUP BY 1, 2 ORDER BY 1, 2;

\echo '== P9. Errors by category'
SELECT error_category, count(*) FROM ingestion_errors GROUP BY 1 ORDER BY 2 DESC, 1;

\echo '== P10. Runs left in status running (expect 0)'
SELECT count(*) AS running FROM ingestion_runs WHERE status = 'running';

\echo '== P11. Sample live record (latest Wise ACH, US-IN, 100 USD). No personal data is stored.'
\x on
SELECT p.slug AS provider, c.code AS corridor, q.requested_amount, q.amount_basis, q.pay_in_code, q.pay_out_code,
       q.sender_total, q.fee_amount, q.fee_inclusion, q.rate, q.recipient_amount, q.quote_type, q.quality_status,
       q.delivery_min_minutes, q.delivery_max_minutes, q.observed_at, q.expires_at,
       left(q.source_ref, 60) || '…' AS source_ref, q.parser_version, q.run_id
  FROM quote_observations q JOIN providers p ON p.id = q.provider_id JOIN corridors c ON c.id = q.corridor_id
 WHERE q.data_origin = 'live' AND p.slug = 'wise' AND q.pay_in_code = 'DIRECT_DEBIT'
 ORDER BY q.observed_at DESC LIMIT 1;
\x off

COMMIT;

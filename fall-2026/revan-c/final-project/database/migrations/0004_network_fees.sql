-- 0004_network_fees.sql: on-chain cost of one transfer, per chain, in native units.
-- No USD price (owner decision 2026-12-16: no CoinGecko). A later step may join a
-- native-token price; the native amount here stays the measured fact.

INSERT INTO providers (slug, display_name, source_type) VALUES
  ('publicnode',    'PublicNode EVM RPCs (Ethereum, Base, Polygon, Arbitrum)', 'rpc'),
  ('solana_rpc',    'Solana mainnet-beta RPC',                                 'rpc'),
  ('trongrid',      'TronGrid',                                                'rpc'),
  ('mempool_space', 'mempool.space fee API',                                   'public_api');

-- One row per run × chain × transfer kind.
CREATE TABLE network_fee_observations (
  id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id               UUID   NOT NULL REFERENCES ingestion_runs(id),
  provider_id          BIGINT NOT NULL REFERENCES providers(id),
  data_origin          TEXT   NOT NULL CHECK (data_origin IN ('live','fixture')),
  chain                TEXT   NOT NULL CHECK (chain IN ('ethereum','base','polygon','arbitrum','solana','tron','bitcoin')),
  transfer_kind        TEXT   NOT NULL CHECK (transfer_kind IN ('token_transfer','native_transfer')),
  native_symbol        TEXT   NOT NULL,                       -- ETH, POL, SOL, TRX, BTC
  fee_base_units       NUMERIC(78,0)  NOT NULL CHECK (fee_base_units > 0),  -- wei, lamports, sun, sats
  fee_native           NUMERIC(38,18) NOT NULL CHECK (fee_native > 0),      -- fee_base_units / 10^decimals
  unit_price           NUMERIC(78,6),                         -- wei/gas, microLamports/CU, sun/energy, sat/vB
  unit_price_unit      TEXT,
  units_used           NUMERIC(30,0),                         -- gas, CU, energy, vbytes (model constants + live L1 gas)
  is_complete          BOOLEAN NOT NULL,                      -- false when an optional part (L1 fee, priority fee) was missing
  method               TEXT   NOT NULL,                       -- how the number was made, for audit
  observed_at          TIMESTAMPTZ NOT NULL,
  source_ref           TEXT   NOT NULL,
  parser_version       TEXT   NOT NULL,
  UNIQUE (run_id, chain, transfer_kind)
);
CREATE INDEX network_fee_observations_run_idx    ON network_fee_observations (run_id);
CREATE INDEX network_fee_observations_latest_idx ON network_fee_observations (chain, transfer_kind, observed_at DESC);

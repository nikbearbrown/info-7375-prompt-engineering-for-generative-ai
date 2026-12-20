-- 0003_fx.sql: reference FX rates and stablecoin off-ramp bids.
-- Separate tables: these are not remittance quotes and must not be mixed with them.

INSERT INTO providers (slug, display_name, source_type) VALUES
  ('exchangerate_fun', 'exchangerate.fun (interbank)',       'public_api'),
  ('open_er_api',      'open.er-api.com (interbank, daily)', 'public_api'),
  ('bitso',            'Bitso',                              'public_api'),
  ('mercado_bitcoin',  'Mercado Bitcoin',                    'public_api'),
  ('coindcx',          'CoinDCX',                            'public_api'),
  ('coins_pro',        'Coins.ph Pro',                       'public_api'),
  ('indodax',          'Indodax',                            'public_api'),
  ('btcturk',          'BtcTurk',                            'public_api'),
  ('luno',             'Luno',                               'public_api'),
  ('quidax',           'Quidax',                             'public_api');

-- One row per run × source × quote currency. rate = quote currency units per 1 base unit.
CREATE TABLE fx_reference_rates (
  id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id              UUID   NOT NULL REFERENCES ingestion_runs(id),
  provider_id         BIGINT NOT NULL REFERENCES providers(id),
  data_origin         TEXT   NOT NULL CHECK (data_origin IN ('live','fixture')),
  base_currency       CHAR(3) NOT NULL,
  quote_currency      CHAR(3) NOT NULL,
  rate                NUMERIC(24,12) NOT NULL CHECK (rate > 0),
  is_fallback         BOOLEAN NOT NULL,           -- true when the primary source failed
  provider_timestamp  TIMESTAMPTZ,                -- when the source says the rate is from
  observed_at         TIMESTAMPTZ NOT NULL,
  source_ref          TEXT NOT NULL,
  parser_version      TEXT NOT NULL,
  UNIQUE (run_id, provider_id, base_currency, quote_currency)
);
CREATE INDEX fx_reference_rates_run_idx    ON fx_reference_rates (run_id);
CREATE INDEX fx_reference_rates_latest_idx ON fx_reference_rates (base_currency, quote_currency, observed_at DESC);

-- One row per run × exchange × asset × currency. best_bid = currency units per 1 asset.
CREATE TABLE exchange_bids (
  id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id              UUID   NOT NULL REFERENCES ingestion_runs(id),
  provider_id         BIGINT NOT NULL REFERENCES providers(id),
  data_origin         TEXT   NOT NULL CHECK (data_origin IN ('live','fixture')),
  asset               TEXT   NOT NULL CHECK (asset IN ('USDC','USDT')),
  quote_currency      CHAR(3) NOT NULL,
  market_symbol       TEXT   NOT NULL,            -- the exchange's own pair name, e.g. 'usd_mxn'
  price_type          TEXT   NOT NULL CHECK (price_type IN ('best_bid','derived_bid')),
  best_bid            NUMERIC(24,12) NOT NULL CHECK (best_bid > 0),
  bid_depth_base      NUMERIC(30,8) CHECK (bid_depth_base > 0), -- visible depth in asset units; NULL = unknown
  bid_levels          INT CHECK (bid_levels > 0),
  provider_timestamp  TIMESTAMPTZ,
  observed_at         TIMESTAMPTZ NOT NULL,
  source_ref          TEXT NOT NULL,
  parser_version      TEXT NOT NULL,
  UNIQUE (run_id, provider_id, asset, quote_currency)
);
CREATE INDEX exchange_bids_run_idx    ON exchange_bids (run_id);
CREATE INDEX exchange_bids_latest_idx ON exchange_bids (asset, quote_currency, observed_at DESC);

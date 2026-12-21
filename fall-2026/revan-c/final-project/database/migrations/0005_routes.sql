-- 0005_routes.sql: static data for M4b stablecoin routes, and ETH bids.
-- Seed rows: hand-kept and dated, copied from Money Map (commit 6f0a515:
-- crypto.json, corridor-overrides.json, chain-support.json). Owner approved
-- them on 2026-12-16 (docs/m4b-static-data.md, E1–E7). Not re-checked on the
-- provider sites. checked_on is 'YYYY-MM' or 'YYYY-MM-DD'; NULL = unknown.
-- To change a fee later: add a new migration (never edit this file).

-- ETH-BRL (Mercado Bitcoin) gives ETH/USD = bid ÷ interbank BRL, for the
-- Ethereum send fee. No CoinGecko (owner decision 2026-12-16).
ALTER TABLE exchange_bids DROP CONSTRAINT exchange_bids_asset_check;
ALTER TABLE exchange_bids ADD CONSTRAINT exchange_bids_asset_check CHECK (asset IN ('USDC','USDT','ETH'));

-- Leg 1: buy the stablecoin with USD. price per coin = unit_price × (1 + spread_pct/100).
CREATE TABLE onramp_fees (
  id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  venue           TEXT    NOT NULL,                                   -- 'coinbase'
  asset           TEXT    NOT NULL CHECK (asset IN ('USDC','USDT')),
  funding_method  TEXT    NOT NULL CHECK (funding_method IN ('ach','card')),
  fee_pct         NUMERIC(10,6) NOT NULL CHECK (fee_pct >= 0),
  spread_pct      NUMERIC(10,6) NOT NULL CHECK (spread_pct >= 0),
  unit_price_usd  NUMERIC(20,8) NOT NULL CHECK (unit_price_usd > 0),
  checked_on      TEXT CHECK (checked_on ~ '^\d{4}-\d{2}(-\d{2})?$'),
  source          TEXT    NOT NULL,
  UNIQUE (venue, asset, funding_method)
);

-- Leg 2: what the on-ramp bills to send the asset on a chain.
--   free | flat_usd (flat_fee_usd) | gas_markup (protocol gas in USD × gas_markup) | not_supported
CREATE TABLE send_fees (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  venue         TEXT NOT NULL,
  asset         TEXT NOT NULL CHECK (asset IN ('USDC','USDT')),
  chain         TEXT NOT NULL CHECK (chain IN ('ethereum','base','polygon','arbitrum','solana','tron')),
  rule          TEXT NOT NULL CHECK (rule IN ('free','flat_usd','gas_markup','not_supported')),
  flat_fee_usd  NUMERIC(20,8) CHECK (flat_fee_usd >= 0),
  gas_markup    NUMERIC(10,4) CHECK (gas_markup > 0),
  checked_on    TEXT CHECK (checked_on ~ '^\d{4}-\d{2}(-\d{2})?$'),
  source        TEXT NOT NULL,
  UNIQUE (venue, asset, chain),
  CHECK ((rule = 'flat_usd')   = (flat_fee_usd IS NOT NULL)),
  CHECK ((rule = 'gas_markup') = (gas_markup IS NOT NULL))
);

-- Leg 3: sell the asset for local currency and withdraw to a bank.
--   sold = Q × best_bid × (1 − trade_pct/100)^trade_count × (1 − extra_pct/100)
--   withdrawals = 1, or ceil(sold / withdrawal_max_each) when a cap applies
--   recipient = sold − withdrawals × withdrawal_fee − (stamp_duty if sold ≥ stamp_duty_from)
-- asset NULL = the row applies to both USDC and USDT.
CREATE TABLE offramp_fees (
  id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  provider_id          BIGINT  NOT NULL REFERENCES providers(id),
  asset                TEXT CHECK (asset IN ('USDC','USDT')),
  currency             CHAR(3) NOT NULL,
  trade_pct            NUMERIC(10,6) NOT NULL CHECK (trade_pct >= 0),
  trade_count          INT     NOT NULL DEFAULT 1 CHECK (trade_count BETWEEN 1 AND 3),
  extra_pct            NUMERIC(10,6) NOT NULL DEFAULT 0 CHECK (extra_pct >= 0),  -- taxes on the sale
  withdrawal_fee       NUMERIC(20,4) NOT NULL DEFAULT 0 CHECK (withdrawal_fee >= 0),
  withdrawal_max_each  NUMERIC(20,4) CHECK (withdrawal_max_each > 0),
  stamp_duty           NUMERIC(20,4) CHECK (stamp_duty >= 0),
  stamp_duty_from      NUMERIC(20,4) CHECK (stamp_duty_from >= 0),
  min_withdrawal       NUMERIC(20,4) CHECK (min_withdrawal > 0),
  checked_on           TEXT CHECK (checked_on ~ '^\d{4}-\d{2}(-\d{2})?$'),
  source               TEXT    NOT NULL,
  note                 TEXT,
  CHECK ((stamp_duty IS NULL) = (stamp_duty_from IS NULL))
);
CREATE UNIQUE INDEX offramp_fees_key ON offramp_fees (provider_id, currency, COALESCE(asset, '*'));

-- Chains on which the on-ramp can send AND the off-ramp accepts the asset.
CREATE TABLE ramp_chains (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  provider_id  BIGINT NOT NULL REFERENCES providers(id),   -- the off-ramp exchange
  asset        TEXT   NOT NULL CHECK (asset IN ('USDC','USDT')),
  chain        TEXT   NOT NULL CHECK (chain IN ('ethereum','base','polygon','arbitrum','solana','tron')),
  confidence   TEXT   NOT NULL CHECK (confidence IN ('high','medium')),
  checked_on   TEXT CHECK (checked_on ~ '^\d{4}-\d{2}(-\d{2})?$'),
  source       TEXT   NOT NULL,
  UNIQUE (provider_id, asset, chain)
);

-- ---------------------------------------------------------------------------
-- Seed rows (docs/m4b-static-data.md tables A–D).

INSERT INTO onramp_fees (venue, asset, funding_method, fee_pct, spread_pct, unit_price_usd, checked_on, source) VALUES
  ('coinbase', 'USDC', 'ach',  0,    0,    1.0000, '2026-06', 'Coinbase Simple Trade preview, owner observed (Boston US)'),
  ('coinbase', 'USDC', 'card', 2.44, 0,    1.0000, '2026-06', 'Coinbase Simple Trade preview, owner observed (Boston US), $100–$1,000'),
  ('coinbase', 'USDT', 'ach',  1.84, 1.00, 1.0000, '2026-06', 'Coinbase Simple Trade preview, owner observed (Boston US), $200 buy'),
  ('coinbase', 'USDT', 'card', 4.19, 1.00, 1.0000, '2026-06', 'Coinbase Simple Trade preview, owner observed (Boston US), $200 buy');

INSERT INTO send_fees (venue, asset, chain, rule, flat_fee_usd, gas_markup, checked_on, source) VALUES
  ('coinbase', 'USDC', 'base',     'free',          NULL, NULL, '2026-10-05', 'Coinbase network picker: Est. fee Free'),
  ('coinbase', 'USDC', 'polygon',  'free',          NULL, NULL, '2026-10-05', 'Coinbase network picker: Est. fee Free'),
  ('coinbase', 'USDC', 'arbitrum', 'free',          NULL, NULL, '2026-10-05', 'Coinbase network picker: Est. fee Free'),
  ('coinbase', 'USDC', 'solana',   'free',          NULL, NULL, '2026-10-05', 'Coinbase send review ($100): fee 0'),
  ('coinbase', 'USDC', 'ethereum', 'gas_markup',    NULL, 1.00, '2026-10-05', 'Coinbase network picker: $0.333 when raw gas was about $0.346 (one observation)'),
  ('coinbase', 'USDT', 'polygon',  'flat_usd',      0.02, NULL, '2026-10-05', 'Coinbase send review ($9): about $0.02'),
  ('coinbase', 'USDT', 'ethereum', 'gas_markup',    NULL, 1.33, '2026-10-05', 'Coinbase send review ($9): $0.46 when raw gas was $0.346'),
  ('coinbase', 'USDT', 'tron',     'not_supported', NULL, NULL, '2026-10-05', 'Coinbase does not send USDT on Tron');

INSERT INTO offramp_fees (provider_id, asset, currency, trade_pct, trade_count, extra_pct, withdrawal_fee, withdrawal_max_each, stamp_duty, stamp_duty_from, min_withdrawal, checked_on, source, note)
SELECT p.id, v.asset, v.currency, v.trade_pct, v.trade_count, v.extra_pct, v.withdrawal_fee, v.withdrawal_max_each, v.stamp_duty, v.stamp_duty_from, v.min_withdrawal, v.checked_on, v.source, v.note
FROM (VALUES
  ('bitso',           NULL,   'MXN', 0.78, 1, 0,       0,      NULL::numeric, NULL::numeric, NULL::numeric, NULL::numeric, NULL,         'bitso.com/fees/transactions', 'SPEI withdrawal free. Check date unknown.'),
  ('bitso',           NULL,   'ARS', 0.60, 1, 0,       0,      NULL, NULL, NULL,  NULL,   '2026-10-01', 'bitso.com/ar/fees', 'CBU/CVU withdrawal free.'),
  ('mercado_bitcoin', NULL,   'BRL', 0.70, 1, 0,       0,      NULL, NULL, NULL,  NULL,   '2026-10-01', 'mercadobitcoin.com.br Conta, taxas e limites', 'PIX withdrawal free. Res. BCB 589 may limit bank access for unauthorized exchanges from 2026-11-06; not re-checked.'),
  ('coins_pro',       NULL,   'PHP', 0.15, 1, 0,       5,      50000, NULL, NULL, NULL,   '2026-09-29', 'support.coins.ph/hc/en-us/articles/11620285112217, 201919230', 'InstaPay cash-out ₱5 each, max ₱50,000 each.'),
  ('indodax',         NULL,   'IDR', 0.20, 1, 0.21555, 10000,  NULL, NULL, NULL,  100000, '2026-10-01', 'help.indodax.com/hc/id/articles/4416646599705, help.indodax.com/hc/en-us/articles/35434337431577', 'Extra = 0.21% PPh + 0.00555% CFX. Withdrawal Rp 10,000 (+Rp 1,000 with SMS OTP).'),
  ('coindcx',         NULL,   'INR', 0.50, 1, 1.09,    0,      NULL, NULL, NULL,  100,    '2026-03-03', 'coindcx.com/vip (Wayback 2026-03-03), api.coindcx.com/api/v1/currencies', 'Extra = 18% GST on the 0.50% fee (0.09%) + 1% TDS.'),
  ('btcturk',         NULL,   'TRY', 0.24, 1, 0,       0,      NULL, NULL, NULL,  NULL,   '2026-10-01', 'kripto.btcturk.com/yardim/komisyonlar', 'FAST/EFT withdrawal free.'),
  ('luno',            NULL,   'NGN', 0.10, 1, 0,       537.50, NULL, NULL, NULL,  1500,   '2026-09-29', 'guide.luno.com/hc/en-gb/articles/14962563616157', 'Withdrawal ₦500 + 7.5% VAT (page also shows ₦300; higher value used).'),
  ('quidax',          'USDC', 'NGN', 0.10, 2, 0,       200,    NULL, 50,   10000, NULL,   '2026-10-02', 'support.quidax.io/hc/en-us/articles/360016166012', 'USDC sells as USDC → USDT → NGN (2 trades). ₦50 stamp duty on ₦10,000 or more.'),
  ('quidax',          'USDT', 'NGN', 0.10, 1, 0,       200,    NULL, 50,   10000, NULL,   '2026-10-02', 'support.quidax.io/hc/en-us/articles/360016166012', '₦50 stamp duty on ₦10,000 or more.')
) AS v(slug, asset, currency, trade_pct, trade_count, extra_pct, withdrawal_fee, withdrawal_max_each, stamp_duty, stamp_duty_from, min_withdrawal, checked_on, source, note)
JOIN providers p ON p.slug = v.slug;

INSERT INTO ramp_chains (provider_id, asset, chain, confidence, checked_on, source)
SELECT p.id, v.asset, v.chain, v.confidence, v.checked_on, v.source
FROM (VALUES
  ('bitso',           'USDC', 'ethereum', 'high',   '2026-08-14', 'support.bitso.com/hc/en-us/articles/4419901801748'),
  ('bitso',           'USDC', 'solana',   'high',   '2026-08-14', 'support.bitso.com/hc/en-us/articles/4419901801748'),
  ('bitso',           'USDC', 'base',     'high',   '2026-08-14', 'support.bitso.com/hc/en-us/articles/4419901801748'),
  ('bitso',           'USDT', 'ethereum', 'high',   '2026-08-14', 'support.bitso.com/hc/en-us/articles/4419901801748'),
  ('bitso',           'USDT', 'polygon',  'high',   '2026-08-14', 'support.bitso.com/hc/en-us/articles/4419901801748'),
  ('mercado_bitcoin', 'USDC', 'ethereum', 'high',   '2026-10-01', 'api.mercadobitcoin.net/api/v4/{coin}/networks'),
  ('mercado_bitcoin', 'USDC', 'polygon',  'high',   '2026-10-01', 'api.mercadobitcoin.net/api/v4/{coin}/networks'),
  ('mercado_bitcoin', 'USDC', 'solana',   'high',   '2026-10-01', 'api.mercadobitcoin.net/api/v4/{coin}/networks'),
  ('mercado_bitcoin', 'USDT', 'ethereum', 'high',   '2026-10-01', 'api.mercadobitcoin.net/api/v4/{coin}/networks'),
  ('mercado_bitcoin', 'USDT', 'polygon',  'high',   '2026-10-01', 'api.mercadobitcoin.net/api/v4/{coin}/networks'),
  ('coins_pro',       'USDC', 'ethereum', 'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDC', 'polygon',  'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDC', 'arbitrum', 'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDC', 'solana',   'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDC', 'base',     'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDT', 'ethereum', 'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('coins_pro',       'USDT', 'polygon',  'high',   '2026-08-14', 'support.coins.ph/hc/en-us/articles/6133146885529'),
  ('indodax',         'USDC', 'ethereum', 'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('indodax',         'USDC', 'polygon',  'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('indodax',         'USDC', 'base',     'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('indodax',         'USDC', 'solana',   'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('indodax',         'USDT', 'ethereum', 'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('indodax',         'USDT', 'polygon',  'high',   '2026-10-01', 'help.indodax.com/hc/en-us/articles/40272321555353'),
  ('coindcx',         'USDC', 'ethereum', 'high',   '2026-10-01', 'api.coindcx.com/api/v1/currencies'),
  ('coindcx',         'USDT', 'ethereum', 'high',   '2026-10-01', 'api.coindcx.com/api/v1/currencies'),
  ('btcturk',         'USDC', 'ethereum', 'high',   '2026-10-01', 'kripto.btcturk.com/yardim/komisyonlar'),
  ('btcturk',         'USDC', 'solana',   'high',   '2026-10-01', 'kripto.btcturk.com/yardim/komisyonlar'),
  ('btcturk',         'USDT', 'ethereum', 'high',   '2026-10-01', 'kripto.btcturk.com/yardim/komisyonlar'),
  ('luno',            'USDC', 'ethereum', 'high',   '2026-10-01', 'guide.luno.com/hc/en-gb/articles/24503097546141'),
  ('luno',            'USDT', 'ethereum', 'high',   '2026-10-01', 'guide.luno.com/hc/en-gb/articles/24503097546141'),
  ('quidax',          'USDC', 'ethereum', 'medium', '2026-10-05', 'support.quidax.io/hc/en-us/articles/360016166012'),
  ('quidax',          'USDC', 'polygon',  'medium', '2026-10-05', 'support.quidax.io/hc/en-us/articles/360016166012'),
  ('quidax',          'USDC', 'solana',   'medium', '2026-10-05', 'support.quidax.io/hc/en-us/articles/360016166012'),
  ('quidax',          'USDT', 'polygon',  'medium', '2026-10-05', 'support.quidax.io/hc/en-us/articles/360016166012')
) AS v(slug, asset, chain, confidence, checked_on, source)
JOIN providers p ON p.slug = v.slug;

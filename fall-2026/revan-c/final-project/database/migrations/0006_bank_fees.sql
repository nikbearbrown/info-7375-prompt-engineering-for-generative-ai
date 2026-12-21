-- 0006_bank_fees.sql: static bank fee schedules for M4c (docs/m4c-plan.md).
-- Seed rows: copied from Money Map public/data/traditional.json (commit
-- 6f0a515) by scripts/money-map-banks.py; owner approved the method on
-- 2026-12-17. Fees come from the banks' published fee pages (source). The FX
-- spread is an estimate (banks do not publish it). checked_on is NULL: the
-- Money Map entries have no check date. Not re-checked on the bank sites.
-- To change a fee later: add a new migration (never edit this file).
--
-- Money Map method (src/utils/costCalculator.ts), amount A in USD:
--   send fee   = send_fee_*, or the first tier with A <= max_amount_usd
--                (else the last tier) when the row has tiers
--   cost       = send + receive + swift (when not NULL) + A × spread_pct / 100
--   net (USD)  = A − cost;  local amount = net × reference rate
--   min/typ/max: cost min uses every *_min, typical every *_typ, max every *_max
--   not available: A > max_amount_usd, A < min_amount_usd, or net <= 0

CREATE TABLE bank_fees (
  id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  method_id        TEXT    NOT NULL UNIQUE,                  -- Money Map id, e.g. 'chase_wire_mx'
  bank             TEXT    NOT NULL CHECK (bank IN ('bank_of_america','chase','wells_fargo','citi')),
  product          TEXT    NOT NULL CHECK (product IN ('wire','expresssend','standard')),
  name             TEXT    NOT NULL,                         -- display name
  corridor_id      BIGINT  NOT NULL REFERENCES corridors(id),
  payout_currency  CHAR(3) NOT NULL,                         -- destination currency, or 'USD'
  send_fee_min     NUMERIC(20,4) CHECK (send_fee_min >= 0),  -- NULL: the row has tiers
  send_fee_typ     NUMERIC(20,4),
  send_fee_max     NUMERIC(20,4),
  receive_fee_min  NUMERIC(20,4) NOT NULL CHECK (receive_fee_min >= 0),
  receive_fee_typ  NUMERIC(20,4) NOT NULL,
  receive_fee_max  NUMERIC(20,4) NOT NULL,
  swift_fee_min    NUMERIC(20,4) CHECK (swift_fee_min >= 0), -- NULL: no SWIFT fee
  swift_fee_typ    NUMERIC(20,4),
  swift_fee_max    NUMERIC(20,4),
  spread_pct_min   NUMERIC(10,4) NOT NULL CHECK (spread_pct_min >= 0),
  spread_pct_typ   NUMERIC(10,4) NOT NULL,
  spread_pct_max   NUMERIC(10,4) NOT NULL CHECK (spread_pct_max < 100),
  min_amount_usd   NUMERIC(20,4) CHECK (min_amount_usd > 0),
  max_amount_usd   NUMERIC(20,4) CHECK (max_amount_usd > 0),
  speed            TEXT,
  fx_note          TEXT,                                     -- Money Map fxConversionPoint
  checked_on       TEXT CHECK (checked_on ~ '^\d{4}-\d{2}(-\d{2})?$'),
  source           TEXT    NOT NULL,
  CHECK ((send_fee_min IS NULL) = (send_fee_typ IS NULL) AND (send_fee_typ IS NULL) = (send_fee_max IS NULL)),
  CHECK (send_fee_min <= send_fee_typ AND send_fee_typ <= send_fee_max),
  CHECK (receive_fee_min <= receive_fee_typ AND receive_fee_typ <= receive_fee_max),
  CHECK ((swift_fee_min IS NULL) = (swift_fee_typ IS NULL) AND (swift_fee_typ IS NULL) = (swift_fee_max IS NULL)),
  CHECK (swift_fee_min <= swift_fee_typ AND swift_fee_typ <= swift_fee_max),
  CHECK (spread_pct_min <= spread_pct_typ AND spread_pct_typ <= spread_pct_max),
  CHECK (min_amount_usd IS NULL OR max_amount_usd IS NULL OR min_amount_usd <= max_amount_usd)
);

-- Send fee by amount (Money Map sendFeeUSD.tiers).
CREATE TABLE bank_send_fee_tiers (
  id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  bank_fee_id     BIGINT NOT NULL REFERENCES bank_fees(id),
  max_amount_usd  NUMERIC(20,4) NOT NULL CHECK (max_amount_usd > 0),
  fee_min         NUMERIC(20,4) NOT NULL CHECK (fee_min >= 0),
  fee_typ         NUMERIC(20,4) NOT NULL,
  fee_max         NUMERIC(20,4) NOT NULL,
  UNIQUE (bank_fee_id, max_amount_usd),
  CHECK (fee_min <= fee_typ AND fee_typ <= fee_max)
);

-- ---------------------------------------------------------------------------
-- Seed rows (generated; do not edit by hand).

INSERT INTO bank_fees (method_id, bank, product, name, corridor_id, payout_currency,
  send_fee_min, send_fee_typ, send_fee_max, receive_fee_min, receive_fee_typ, receive_fee_max,
  swift_fee_min, swift_fee_typ, swift_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max,
  min_amount_usd, max_amount_usd, speed, fx_note, source)
SELECT v.method_id, v.bank, v.product, v.name, c.id, v.payout_currency,
  v.send_fee_min, v.send_fee_typ, v.send_fee_max, v.receive_fee_min, v.receive_fee_typ, v.receive_fee_max,
  v.swift_fee_min, v.swift_fee_typ, v.swift_fee_max, v.spread_pct_min, v.spread_pct_typ, v.spread_pct_max,
  v.min_amount_usd, v.max_amount_usd, v.speed, v.fx_note, v.source
FROM (VALUES
  ('bank_of_america_wire_ar', 'bank_of_america', 'wire', 'Bank of America', 'US-AR', 'ARS', 0::numeric, 0::numeric, 0::numeric, 5, 10, 15, NULL::numeric, NULL::numeric, NULL::numeric, 5, 6, 8, NULL::numeric, NULL::numeric, '1–2 days', 'At Bank of America (~5–8% FX spread for ARS built into its rate; not publicly disclosed). $0 wire fee when sent in ARS.', 'https://info.bankofamerica.com/en/digital-banking/wire-transfers'),
  ('chase_wire_ar', 'chase', 'wire', 'Chase', 'US-AR', 'ARS', NULL, NULL, NULL, 5, 10, 15, NULL, NULL, NULL, 4.5, 5.5, 7.5, NULL, NULL, '1–2 days', 'At Chase (~4.5–7.5% FX spread for ARS; not publicly disclosed). $5 online wire fee when sent in ARS, $0 at $5,000+.', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_ar', 'citi', 'standard', 'Citi Standard Account', 'US-AR', 'ARS', 0, 0, 0, 5, 10, 15, NULL, NULL, NULL, 4.0, 5.5, 7.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates has no live Citibank USD→ARS quote; estimated ~4–7% bank FX band (ARS controls/volatility). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-ars-foreign-transfers'),
  ('wells_fargo_wire_ar', 'wells_fargo', 'wire', 'Wells Fargo', 'US-AR', 'ARS', 0, 0, 0, 5, 10, 15, NULL, NULL, NULL, 6.0, 8.0, 10.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; ARS typically wider (~6–10%). USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('bank_of_america_wire_br', 'bank_of_america', 'wire', 'Bank of America', 'US-BR', 'BRL', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 1.18, 1.18, 5.4, NULL, NULL, '2 days', 'At Bank of America (1.18%–5.40% FX spread; $0 fee for foreign currency / BRL wire)', 'https://remittanceprices.worldbank.org/corridor/United%20States/Brazil'),
  ('citi_standard_br', 'citi', 'standard', 'Citi Standard Account', 'US-BR', 'BRL', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 1.0, 1.5, 2.5, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→BRL ~1.5% below mid-market (5.0804 vs 5.1578). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-brl-foreign-transfers'),
  ('wells_fargo_wire_br', 'wells_fargo', 'wire', 'Wells Fargo', 'US-BR', 'BRL', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 5.0, 6.0, 7.5, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; ~5–7.5% estimated from Wells bank FX on peer corridors. USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('bank_of_america_wire_do', 'bank_of_america', 'wire', 'Bank of America', 'US-DO', 'USD', 45, 45, 45, 16, 16, 16, NULL, NULL, NULL, 3, 4, 5, NULL, NULL, '1–2 days', 'At Bank of America (~3–5% FX spread; not publicly disclosed)', 'https://www.bankofamerica.com/deposits/wire-transfers/'),
  ('chase_wire_do', 'chase', 'wire', 'Chase', 'US-DO', 'USD', 40, 40, 40, 15, 15, 15, NULL, NULL, NULL, 3, 4, 5, NULL, NULL, '1–2 days', 'At Chase (~3–5% FX spread; not publicly disclosed)', 'https://www.chase.com/digital/wire-transfer/faqs'),
  ('citi_standard_do', 'citi', 'standard', 'Citi Standard Account', 'US-DO', 'USD', 40, 40, 40, 0, 0, 0, NULL, NULL, NULL, 0.0, 0.5, 2.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online USD wire: $40. DR often receives USD; modest FX only if converted to DOP locally. Foreign-currency DOP online is $0 fee but Citibank DOP quote not listed on BestExchangeRates.', 'https://www.citi.com/online-services/wire-transfers'),
  ('wells_fargo_expresssend_do', 'wells_fargo', 'expresssend', 'Wells Fargo · ExpressSend', 'US-DO', 'DOP', 5, 5, 5, 0, 0, 0, NULL, NULL, NULL, 1.0, 1.25, 1.5, 25, 5000, 'Minutes–1 day', 'At Wells Fargo ExpressSend — ExpressSend FX markup not separately disclosed; ~1–1.5% estimated (aligned to other ExpressSend corridors)', 'https://www.wellsfargo.com/international-remittances/limits/ · https://www.wellsfargo.com/online-banking/service-fees/'),
  ('wells_fargo_wire_do', 'wells_fargo', 'wire', 'Wells Fargo', 'US-DO', 'USD', 25, 25, 25, 0, 0, 0, NULL, NULL, NULL, 0.0, 0.5, 2.0, NULL, NULL, '1–5 days', 'Digital international wire in USD: $25 transfer fee. USD digital international wire ($25). DR often receives USD; modest FX if converted to DOP. Foreign-currency digital alternative: $0 + FX markup.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('citi_standard_gt', 'citi', 'standard', 'Citi Standard Account', 'US-GT', 'GTQ', 0, 0, 0, 0, 5, 10, NULL, NULL, NULL, 2.0, 3.0, 4.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates has no live Citibank USD→GTQ quote; estimated ~2–4% bank FX band. USD wire alternative: $40 Standard. USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-gtq-foreign-transfers'),
  ('wells_fargo_expresssend_gt', 'wells_fargo', 'expresssend', 'Wells Fargo · ExpressSend', 'US-GT', 'GTQ', 5, 5, 5, 0, 0, 0, NULL, NULL, NULL, 0.86, 0.86, 1.09, 25, 5000, 'Minutes–2 days', 'At Wells Fargo ExpressSend — World Bank Remittance Prices USA→GT ExpressSend margin 0.86–1.09%', 'https://www.wellsfargo.com/international-remittances/limits/ · https://www.wellsfargo.com/online-banking/service-fees/'),
  ('wells_fargo_wire_gt', 'wells_fargo', 'wire', 'Wells Fargo', 'US-GT', 'GTQ', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 6.0, 7.0, 8.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; ~6–8% estimated from Wells bank FX on peer LATAM corridors. USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('bank_of_america_wire_id', 'bank_of_america', 'wire', 'Bank of America', 'US-ID', 'IDR', 0, 0, 0, 5, 5, 10, NULL, NULL, NULL, 4, 5, 7, NULL, NULL, '1–2 days', 'At Bank of America (~4–7% FX spread built into its rate; not publicly disclosed). $0 wire fee when sent in IDR.', 'https://info.bankofamerica.com/en/digital-banking/wire-transfers'),
  ('chase_wire_id', 'chase', 'wire', 'Chase', 'US-ID', 'IDR', NULL, NULL, NULL, 5, 5, 10, NULL, NULL, NULL, 3, 5, 6, NULL, NULL, '1–2 days', 'At Chase (~3–6% FX spread; not publicly disclosed). $5 online wire fee when sent in IDR, $0 at $5,000+.', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_id', 'citi', 'standard', 'Citi Standard Account', 'US-ID', 'IDR', 0, 0, 0, 5, 5, 10, NULL, NULL, NULL, 4.5, 5.5, 7.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→IDR ~5.5% below mid-market (16,893 vs 17,876). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-idr-foreign-transfers'),
  ('wells_fargo_wire_id', 'wells_fargo', 'wire', 'Wells Fargo', 'US-ID', 'IDR', 0, 0, 0, 5, 5, 10, NULL, NULL, NULL, 5.0, 6.5, 8.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; ~5–8% estimated. USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('bank_of_america_wire_in', 'bank_of_america', 'wire', 'Bank of America', 'US-IN', 'INR', 0, 0, 0, 5, 8, 12, 10, 15, 25, 2, 3, 4, NULL, NULL, '1–3 days', 'At Bank of America (~3% exchange rate markup stated in fee schedule; waived for Preferred Rewards Platinum+ members). $0 wire fee when sent in INR.', 'https://info.bankofamerica.com/en/digital-banking/wire-transfers'),
  ('chase_wire_in', 'chase', 'wire', 'Chase · Online FX Wire', 'US-IN', 'INR', NULL, NULL, NULL, 5, 8, 12, NULL, NULL, NULL, 2, 3, 4, NULL, NULL, '1–3 days', 'At Chase (~3% FX markup on INR; observed 2.94% on $1,000 via Wise Apr 2026). $0 fee for transfers ≥$5,000. Routes directly — no SWIFT correspondent deduction', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_in', 'citi', 'standard', 'Citi Standard Account', 'US-IN', 'INR', 0, 0, 0, 5, 8, 12, NULL, NULL, NULL, 4.0, 4.8, 6.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→INR ~4.8% below mid-market (90.79 vs 95.41). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-inr'),
  ('wells_fargo_expresssend_in', 'wells_fargo', 'expresssend', 'Wells Fargo · ExpressSend', 'US-IN', 'INR', 3, 3, 3, 0, 0, 0, NULL, NULL, NULL, 1.0, 1.25, 1.5, 25, 5000, 'Minutes–1 day', 'At Wells Fargo ExpressSend — ExpressSend FX markup not separately disclosed; ~1–1.5% estimated. Credit to ICICI / HDFC / Axis only.', 'https://www.wellsfargo.com/international-remittances/limits/ · https://www.wellsfargo.com/online-banking/service-fees/'),
  ('wells_fargo_wire_in', 'wells_fargo', 'wire', 'Wells Fargo', 'US-IN', 'INR', 0, 0, 0, 5, 8, 12, NULL, NULL, NULL, 8.5, 9.3, 10.5, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. BestExchangeRates Wells Fargo Bank USD→INR ~9.3% below mid-market (86.56 vs 95.42). USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/ · https://www.bestexchangerates.com/rates/wells-fargo-bank-usd-to-inr-foreign-transfers'),
  ('bank_of_america_wire_mx', 'bank_of_america', 'wire', 'Bank of America', 'US-MX', 'MXN', 0, 0, 0, 15, 20, 30, NULL, NULL, NULL, 2, 3, 4, NULL, NULL, '1–2 days', 'At Bank of America (~3% FX spread built into its rate; not publicly disclosed). $0 wire fee when sent in MXN.', 'https://info.bankofamerica.com/en/digital-banking/wire-transfers'),
  ('chase_wire_mx', 'chase', 'wire', 'Chase', 'US-MX', 'MXN', NULL, NULL, NULL, 15, 20, 30, NULL, NULL, NULL, 3, 4, 5, NULL, NULL, '1–2 days', 'At Chase (~3–5% FX spread; not publicly disclosed). $5 online wire fee when sent in MXN, $0 at $5,000+.', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_mx', 'citi', 'standard', 'Citi Standard Account', 'US-MX', 'MXN', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 1.5, 2.0, 3.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→MXN ~2.0% below mid-market. USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-mxn'),
  ('wells_fargo_expresssend_mx', 'wells_fargo', 'expresssend', 'Wells Fargo · ExpressSend', 'US-MX', 'MXN', 6, 6, 6, 0, 0, 0, NULL, NULL, NULL, 1.02, 1.02, 1.73, 25, 5000, 'Minutes–2 days', 'At Wells Fargo ExpressSend — World Bank Remittance Prices USA→MX ExpressSend margin ~1.02–1.73%', 'https://www.wellsfargo.com/international-remittances/limits/ · https://www.wellsfargo.com/online-banking/service-fees/'),
  ('wells_fargo_wire_mx', 'wells_fargo', 'wire', 'Wells Fargo', 'US-MX', 'MXN', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 6.5, 7.3, 8.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. BestExchangeRates Wells Fargo Bank USD→MXN ~7.3% below mid-market. USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/ · https://www.bestexchangerates.com/rates/wells-fargo-bank-usd-to-mxn'),
  ('bank_of_america_wire_ng', 'bank_of_america', 'wire', 'Bank of America', 'US-NG', 'NGN', 45, 45, 45, 0, 0, 0, NULL, NULL, NULL, 4, 5, 7, NULL, NULL, '1–3 days', 'At the receiving Nigerian bank (~4–7% FX spread; not publicly disclosed). USD-only wires to Nigeria, so the $45 USD wire fee applies. Recipient bank fees not published.', 'https://info.bankofamerica.com/en/digital-banking/wire-transfers'),
  ('chase_wire_ng', 'chase', 'wire', 'Chase', 'US-NG', 'NGN', 40, 40, 40, 0, 0, 0, NULL, NULL, NULL, 4, 5, 7, NULL, NULL, '1–3 days', 'At the receiving Nigerian bank (~4–7% FX spread; not publicly disclosed). Sent as a USD wire ($40 online). Recipient bank fees in Nigeria not published.', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_ng', 'citi', 'standard', 'Citi Standard Account', 'US-NG', 'NGN', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 1.0, 1.5, 2.5, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→NGN ~1.5% below mid-market (1,341.96 vs 1,362.4). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-ngn-foreign-transfers'),
  ('wells_fargo_wire_ng', 'wells_fargo', 'wire', 'Wells Fargo', 'US-NG', 'NGN', 0, 0, 0, 0, 0, 0, NULL, NULL, NULL, 5.0, 7.0, 9.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; NGN typically wider (~5–9%). USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/'),
  ('bank_of_america_wire_ph', 'bank_of_america', 'wire', 'Bank of America', 'US-PH', 'PHP', 45, 45, 45, 6.5, 10, 15, NULL, NULL, NULL, 3, 3, 4, NULL, NULL, '1–2 days', 'At receiving Philippine bank (~3% estimated; BofA standard USD wire). PHP foreign currency wire also available: $0 fee, ~3.17% BofA FX markup (Wise USD→PHP comparison).', 'https://www.bankofamerica.com/deposits/wire-transfers/'),
  ('chase_wire_ph', 'chase', 'wire', 'Chase', 'US-PH', 'PHP', NULL, NULL, NULL, 6.5, 10, 15, NULL, NULL, NULL, 4, 5, 7, NULL, NULL, '1–2 days', 'At Chase (~4–7% FX spread; not publicly disclosed for PHP). $5 online wire fee when sent in PHP, $0 at $5,000+.', 'https://www.chase.com/personal/fees/total-checking'),
  ('citi_standard_ph', 'citi', 'standard', 'Citi Standard Account', 'US-PH', 'PHP', 0, 0, 0, 6.5, 10, 15, NULL, NULL, NULL, 1.0, 1.1, 2.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→PHP ~1.1% below mid-market (60.61 vs 61.27). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/citibank-usd-to-php-foreign-transfers'),
  ('wells_fargo_expresssend_ph', 'wells_fargo', 'expresssend', 'Wells Fargo · ExpressSend', 'US-PH', 'PHP', 5, 5, 5, 0, 0, 0, NULL, NULL, NULL, 1.34, 1.43, 1.71, 25, 5000, 'Minutes–2 days', 'At Wells Fargo ExpressSend — World Bank Remittance Prices USA→PH: fee $5, exchange-rate margin 1.34–1.71% (obs. 1.43%)', 'https://www.wellsfargo.com/international-remittances/limits/ · https://www.wellsfargo.com/online-banking/service-fees/'),
  ('wells_fargo_wire_ph', 'wells_fargo', 'wire', 'Wells Fargo', 'US-PH', 'PHP', 0, 0, 0, 6.5, 10, 15, NULL, NULL, NULL, 6.0, 6.6, 7.5, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. BestExchangeRates Wells Fargo Bank USD→PHP ~6.6% below mid-market (57.22 vs 61.25). USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/ · https://www.bestexchangerates.com/rates/wells-fargo-bank-usd-to-php'),
  ('citi_standard_tr', 'citi', 'standard', 'Citi Standard Account', 'US-TR', 'TRY', 0, 0, 0, 5, 10, 15, NULL, NULL, NULL, 1.5, 2.0, 3.0, NULL, NULL, '1–3 days', 'Citi Standard Account — online foreign-currency wire: $0 transfer fee; exchange rate includes conversion commission. BestExchangeRates Citibank USD→TRY ~2.0% below mid-market (46.81 vs 47.76). USD online alternative: $40 Standard.', 'https://www.citi.com/online-services/wire-transfers · https://www.bestexchangerates.com/rates/usd-to-try/?amount=10000&mybank=CTB&type=foreign-transfers'),
  ('wells_fargo_wire_tr', 'wells_fargo', 'wire', 'Wells Fargo', 'US-TR', 'TRY', 0, 0, 0, 5, 10, 15, NULL, NULL, NULL, 5.0, 6.5, 8.0, NULL, NULL, '1–5 days', 'Digital international wire in foreign currency: $0 transfer fee. Wells digital FC wire FX markup not published; ~5–8% estimated. USD digital alternative: $25.', 'https://www.wellsfargo.com/online-banking/service-fees/')
) AS v(method_id, bank, product, name, corridor, payout_currency,
  send_fee_min, send_fee_typ, send_fee_max, receive_fee_min, receive_fee_typ, receive_fee_max,
  swift_fee_min, swift_fee_typ, swift_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max,
  min_amount_usd, max_amount_usd, speed, fx_note, source)
JOIN corridors c ON c.code = v.corridor;

INSERT INTO bank_send_fee_tiers (bank_fee_id, max_amount_usd, fee_min, fee_typ, fee_max)
SELECT b.id, v.max_amount_usd, v.fee_min, v.fee_typ, v.fee_max
FROM (VALUES
  ('chase_wire_ar', 4999, 5, 5, 5),
  ('chase_wire_ar', 10000, 0, 0, 0),
  ('chase_wire_id', 4999, 5, 5, 5),
  ('chase_wire_id', 10000, 0, 0, 0),
  ('chase_wire_in', 4999, 5, 5, 5),
  ('chase_wire_in', 10000, 0, 0, 0),
  ('chase_wire_mx', 4999, 5, 5, 5),
  ('chase_wire_mx', 10000, 0, 0, 0),
  ('chase_wire_ph', 4999, 5, 5, 5),
  ('chase_wire_ph', 10000, 0, 0, 0)
) AS v(method_id, max_amount_usd, fee_min, fee_typ, fee_max)
JOIN bank_fees b ON b.method_id = v.method_id;

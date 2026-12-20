import assert from 'node:assert/strict';
import { mkdtemp, writeFile, readdir, copyFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';

import { migrate, MIGRATIONS_DIR } from '../src/storage/migrate.ts';
import { createTestDb } from './helpers/pglite-db.ts';

test('migrations apply on an empty database and seed providers and corridors', async () => {
  const db = await createTestDb({ migrate: false });
  try {
    const first = await migrate(db);
    assert.deepEqual(first.applied, ['0001_core.sql', '0002_remittance.sql', '0003_fx.sql', '0004_network_fees.sql', '0005_routes.sql', '0006_bank_fees.sql']);

    const providers = await db.query<{ slug: string }>("SELECT slug FROM providers WHERE source_type = 'website_endpoint' ORDER BY slug");
    assert.deepEqual(providers.rows.map((r) => r.slug), ['western_union', 'wise']);
    const total = await db.query<{ n: number }>('SELECT count(*)::int AS n FROM providers');
    assert.equal(total.rows[0]?.n, 16); // 2 remittance + 10 FX sources (0003) + 4 chain-fee sources (0004)
    const corridors = await db.query<{ n: number }>('SELECT count(*)::int AS n FROM corridors');
    assert.equal(corridors.rows[0]?.n, 10);

    const second = await migrate(db);
    assert.deepEqual(second.applied, []);
    assert.equal(second.skipped.length, 6);
  } finally {
    await db.close();
  }
});

test('0005 seeds the M4b route data and allows ETH bids', async () => {
  const db = await createTestDb();
  try {
    const n = async (sql: string) => (await db.query<{ n: number }>(`SELECT count(*)::int AS n FROM (${sql}) x`)).rows[0]?.n;
    assert.equal(await n('SELECT 1 FROM onramp_fees'), 4);
    assert.equal(await n('SELECT 1 FROM send_fees'), 8);
    assert.equal(await n('SELECT 1 FROM offramp_fees'), 10);
    assert.equal(await n('SELECT 1 FROM ramp_chains'), 34);
    // Every off-ramp with chains has a fee row, and every chain row has a send-fee rule that is not 'not_supported'.
    assert.equal(await n(`SELECT 1 FROM ramp_chains c WHERE NOT EXISTS (
      SELECT 1 FROM offramp_fees f WHERE f.provider_id = c.provider_id AND (f.asset IS NULL OR f.asset = c.asset))`), 0);
    assert.equal(await n(`SELECT 1 FROM ramp_chains c WHERE NOT EXISTS (
      SELECT 1 FROM send_fees s WHERE s.asset = c.asset AND s.chain = c.chain AND s.rule <> 'not_supported')`), 0);
    // Exact values survive (decimal strings).
    const dcx = (await db.query<Record<string, string>>(
      `SELECT f.trade_pct::text, f.extra_pct::text, f.min_withdrawal::text, f.checked_on
         FROM offramp_fees f JOIN providers p ON p.id = f.provider_id WHERE p.slug = 'coindcx'`)).rows[0];
    assert.deepEqual(dcx, { trade_pct: '0.500000', extra_pct: '1.090000', min_withdrawal: '100.0000', checked_on: '2026-03-03' });
    const mxn = (await db.query<{ checked_on: string | null }>(
      "SELECT checked_on FROM offramp_fees WHERE currency = 'MXN'")).rows[0];
    assert.equal(mxn?.checked_on, null);
    // A bad date format and a flat rule without its amount are refused.
    await assert.rejects(db.query("INSERT INTO onramp_fees (venue, asset, funding_method, fee_pct, spread_pct, unit_price_usd, checked_on, source) VALUES ('x','USDC','ach',0,0,1,'June 2026','t')"));
    await assert.rejects(db.query("INSERT INTO send_fees (venue, asset, chain, rule, source) VALUES ('x','USDT','polygon','flat_usd','t')"));
    // exchange_bids accepts ETH, and still refuses other assets.
    const check = (await db.query<{ def: string }>(
      "SELECT pg_get_constraintdef(oid) AS def FROM pg_constraint WHERE conname = 'exchange_bids_asset_check'")).rows[0]?.def ?? '';
    assert.match(check, /'ETH'/);
    assert.doesNotMatch(check, /'BTC'/);
  } finally {
    await db.close();
  }
});

test('0006 seeds the M4c bank fee schedules (Money Map traditional.json)', async () => {
  const db = await createTestDb();
  try {
    const n = async (sql: string) => (await db.query<{ n: number }>(`SELECT count(*)::int AS n FROM (${sql}) x`)).rows[0]?.n;
    assert.equal(await n('SELECT 1 FROM bank_fees'), 40);
    assert.equal(await n('SELECT 1 FROM bank_send_fee_tiers'), 10);
    const perCorridor = await db.query<{ code: string; n: number }>(
      'SELECT c.code, count(*)::int AS n FROM bank_fees b JOIN corridors c ON c.id = b.corridor_id GROUP BY c.code ORDER BY c.code');
    assert.deepEqual(Object.fromEntries(perCorridor.rows.map((r) => [r.code, r.n])), {
      'US-AR': 4, 'US-BR': 3, 'US-DO': 5, 'US-GT': 3, 'US-ID': 4, 'US-IN': 5, 'US-MX': 5, 'US-NG': 4, 'US-PH': 5, 'US-TR': 2,
    });
    // A row has a flat send fee or tiers, never both and never neither.
    assert.equal(await n(`SELECT 1 FROM bank_fees b WHERE (b.send_fee_typ IS NULL) =
      EXISTS (SELECT 1 FROM bank_send_fee_tiers t WHERE t.bank_fee_id = b.id)`), 40);
    // One row per bank product and corridor.
    assert.equal(await n('SELECT 1 FROM bank_fees GROUP BY bank, product, corridor_id HAVING count(*) > 1'), 0);
    // Payout: the destination currency, except 4 US-DO wires that pay USD. No check date (unknown).
    assert.equal(await n(`SELECT 1 FROM bank_fees b JOIN corridors c ON c.id = b.corridor_id
      WHERE b.payout_currency <> c.destination_currency`), 4);
    assert.equal(await n(`SELECT 1 FROM bank_fees b JOIN corridors c ON c.id = b.corridor_id
      WHERE b.payout_currency = 'USD' AND c.code = 'US-DO'`), 4);
    assert.equal(await n('SELECT 1 FROM bank_fees WHERE checked_on IS NOT NULL'), 0);
    // Exact values survive: SWIFT range, spread decimals, ExpressSend limits, Chase tiers.
    const boaIn = (await db.query<Record<string, string>>(
      `SELECT swift_fee_min::text, swift_fee_typ::text, swift_fee_max::text, spread_pct_typ::text
         FROM bank_fees WHERE method_id = 'bank_of_america_wire_in'`)).rows[0];
    assert.deepEqual(boaIn, { swift_fee_min: '10.0000', swift_fee_typ: '15.0000', swift_fee_max: '25.0000', spread_pct_typ: '3.0000' });
    assert.equal(await n('SELECT 1 FROM bank_fees WHERE swift_fee_typ IS NOT NULL'), 1);
    const wfMx = (await db.query<Record<string, string>>(
      `SELECT spread_pct_min::text, spread_pct_max::text, min_amount_usd::text, max_amount_usd::text
         FROM bank_fees WHERE method_id = 'wells_fargo_expresssend_mx'`)).rows[0];
    assert.deepEqual(wfMx, { spread_pct_min: '1.0200', spread_pct_max: '1.7300', min_amount_usd: '25.0000', max_amount_usd: '5000.0000' });
    assert.equal(await n("SELECT 1 FROM bank_fees WHERE product = 'expresssend' AND min_amount_usd = 25 AND max_amount_usd = 5000"), 5);
    const tiers = await db.query<{ max: string; typ: string }>(
      `SELECT t.max_amount_usd::text AS max, t.fee_typ::text AS typ FROM bank_send_fee_tiers t
         JOIN bank_fees b ON b.id = t.bank_fee_id WHERE b.method_id = 'chase_wire_mx' ORDER BY t.max_amount_usd`);
    assert.deepEqual(tiers.rows, [{ max: '4999.0000', typ: '5.0000' }, { max: '10000.0000', typ: '0.0000' }]);
    // min <= typical <= max, and a half-filled SWIFT fee, are refused.
    const ins = (cols: string, vals: string) => db.query(`INSERT INTO bank_fees (method_id, bank, product, name, corridor_id, payout_currency,
      receive_fee_min, receive_fee_typ, receive_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max, source${cols})
      SELECT 'x', 'citi', 'wire', 'x', id, 'MXN', 0, 0, 0, 1, 2, 3, 't'${vals} FROM corridors WHERE code = 'US-MX'`);
    await assert.rejects(db.query(`INSERT INTO bank_fees (method_id, bank, product, name, corridor_id, payout_currency,
      receive_fee_min, receive_fee_typ, receive_fee_max, spread_pct_min, spread_pct_typ, spread_pct_max, source)
      SELECT 'x', 'citi', 'wire', 'x', id, 'MXN', 0, 0, 0, 3, 2, 1, 't' FROM corridors WHERE code = 'US-MX'`));
    await assert.rejects(ins(', swift_fee_typ', ', 5'));
    await ins('', '');  // a valid row is accepted
  } finally {
    await db.close();
  }
});

test('an applied migration that was edited later is refused', async () => {
  const dir = await mkdtemp(path.join(tmpdir(), 'reminx-mig-'));
  for (const f of await readdir(MIGRATIONS_DIR)) await copyFile(path.join(MIGRATIONS_DIR, f), path.join(dir, f));
  const db = await createTestDb({ migrate: false });
  try {
    await migrate(db, dir);
    await writeFile(path.join(dir, '0002_remittance.sql'), '-- edited\nSELECT 1;');
    await assert.rejects(migrate(db, dir), /was changed after it was applied/);
  } finally {
    await db.close();
  }
});

test('NUMERIC values keep exact decimal precision', async () => {
  const db = await createTestDb();
  try {
    const res = await db.query<{ v: string }>(
      "SELECT ('0.1'::numeric(20,8) + '0.2'::numeric(20,8))::text AS v",
    );
    assert.equal(res.rows[0]?.v, '0.30000000');
  } finally {
    await db.close();
  }
});

import assert from 'node:assert/strict';
import { mkdtemp, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { collectBook } from '../src/adapters/exchanges/index.ts';
import { BOOK_MARKETS } from '../src/adapters/exchanges/markets.ts';
import { parseBidLevels, summarizeBook } from '../src/adapters/exchanges/parse.ts';
import { FX_CURRENCIES, FX_JOB_KEY, fxFixtureResolver, fxTasks } from '../src/adapters/fx-job.ts';
import { collectInterbank, parseFallback, parsePrimary } from '../src/adapters/interbank/index.ts';
import { IngestError } from '../src/core/errors.ts';
import { createFixtureHttpClient } from '../src/core/fixture-http.ts';
import type { HttpClient } from '../src/core/http.ts';
import { runJob, type RunConfig } from '../src/core/runner.ts';
import { parseProviderTime } from '../src/core/time.ts';
import type { Db } from '../src/storage/db.ts';
import { createTestDb, type TestDb } from './helpers/pglite-db.ts';
import { createScriptedHttp, noRetry } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const FX_DIR = path.join(here, 'fixtures/fx');
const at = new Date('2026-12-15T12:00:00Z');
const config: RunConfig = { maxAttempts: 3, baseDelayMs: 1, maxDelayMs: 2, requestDelayMs: 0, runDeadlineMs: 30_000 };
const fixtureHttp = () => createFixtureHttpClient(FX_DIR, fxFixtureResolver(FX_DIR));
const ctx = (http: HttpClient) => ({ http, signal: new AbortController().signal, now: () => at, retry: noRetry });

/** Fixture answers, except the endpoints in `fail`, which throw the given error. */
function fixtureWithFailures(fail: Record<string, IngestError>): HttpClient & { endpoints: string[] } {
  const inner = fixtureHttp();
  const endpoints: string[] = [];
  return {
    endpoints,
    get requestCount() {
      return endpoints.length;
    },
    async request(req, signal) {
      endpoints.push(req.endpoint);
      const e = fail[req.endpoint];
      if (e) throw e;
      return inner.request(req, signal);
    },
  };
}

const fxRun = (db: Db, http: HttpClient, runId?: string) =>
  runJob({ db, jobKey: FX_JOB_KEY, tasks: fxTasks(), http, config, dataOrigin: 'fixture', codeVersion: 'test', runId, now: () => at, sleep: async () => {} });

async function count(db: TestDb, sql: string, params: unknown[] = []): Promise<number> {
  const r = await db.query<{ n: number }>(`SELECT count(*)::int AS n FROM (${sql}) t`, params);
  return r.rows[0]!.n;
}

describe('bid ladders', () => {
  test('each book shape gives bids sorted by price, highest first; bad levels are dropped', () => {
    const bitso = parseBidLevels([{ price: '18.01', amount: '120' }, { price: '18.02', amount: '0' }, { price: '18.00', amount: '300' }], 'object');
    assert.deepEqual(bitso.map((l) => [l.price.toString(), l.amount.toString()]), [['18.01', '120'], ['18', '300']]);

    const btcturk = parseBidLevels([['49.10', '2'], ['49.15', '12000']], 'tuple');
    assert.equal(btcturk[0]!.price.toString(), '49.15');

    const coindcx = parseBidLevels({ '98.80': '160', '98.83': '2349' }, 'map');
    assert.equal(coindcx[0]!.price.toString(), '98.83');

    const luno = parseBidLevels([{ price: '1364', volume: '1218.54' }], 'object', 'volume');
    assert.equal(luno[0]!.amount.toString(), '1218.54');

    assert.deepEqual(parseBidLevels([['0', '100'], ['10', '-2'], ['bad', '3'], 'x', [null, 1]], 'tuple'), []);
    assert.deepEqual(parseBidLevels(null, 'map'), []);
    assert.deepEqual(parseBidLevels({ bids: [] }, 'tuple'), []);
  });

  test('depth is an exact decimal sum', () => {
    const s = summarizeBook(parseBidLevels([['1', '0.1'], ['1', '0.2']], 'tuple'), 'test');
    assert.deepEqual(s, { bestBid: '1', depth: '0.3', levels: 2 });
  });

  test('an empty book is rejected', () => {
    assert.throws(() => summarizeBook([], 'bitso_usd_mxn'), (e: unknown) => e instanceof IngestError && e.category === 'invalid_payload');
  });
});

describe('provider timestamps', () => {
  test('seconds, ms, ns and ISO text are read; bad or future values give null', () => {
    const iso = '2026-12-15T11:00:00.000Z';
    const s = Date.parse(iso) / 1000;
    assert.equal(parseProviderTime(s, at)?.toISOString(), iso);
    assert.equal(parseProviderTime(s * 1000, at)?.toISOString(), iso);
    assert.equal(parseProviderTime(String(s * 1000), at)?.toISOString(), iso);
    assert.equal(parseProviderTime(s * 1e9, at)?.toISOString(), iso);
    assert.equal(parseProviderTime('2026-12-15T11:00:00+00:00', at)?.toISOString(), iso);
    assert.equal(parseProviderTime(s + 86_400, at), null); // a day in the future
    assert.equal(parseProviderTime(0, at), null);
    assert.equal(parseProviderTime('soon', at), null);
    assert.equal(parseProviderTime(undefined, at), null);
  });
});

describe('exchange parsers (synthetic payloads)', () => {
  test('there are 18 order-book markets (17 stablecoin + ETH-BRL) with unique endpoints', () => {
    assert.equal(BOOK_MARKETS.length, 18);
    assert.equal(new Set(BOOK_MARKETS.map((m) => m.endpoint)).size, 18);
    assert.deepEqual(BOOK_MARKETS.filter((m) => m.asset === 'ETH').map((m) => [m.exchange, m.marketSymbol, m.url]),
      [['mercado_bitcoin', 'ETH-BRL', 'https://api.mercadobitcoin.net/api/v4/ETH-BRL/orderbook?limit=100']]);
  });

  const expected: Record<string, { bestBid: string; depth: string; levels: number; ts: string | null }> = {
    bitso_usd_mxn: { bestBid: '17.982', depth: '420', levels: 2, ts: '2026-12-15T11:59:58.000Z' },
    bitso_usdt_ars: { bestBid: '1199', depth: '420', levels: 2, ts: '2026-12-15T11:59:58.000Z' },
    mercado_bitcoin_usdc_brl: { bestBid: '5.4945', depth: '3500.5', levels: 2, ts: '2026-12-15T12:00:00.000Z' },
    coindcx_i_usdt_inr: { bestBid: '89.91', depth: '2509', levels: 2, ts: '2026-12-15T12:00:00.000Z' },
    coins_pro_usdcphp: { bestBid: '57.942', depth: '1200', levels: 2, ts: null },
    indodax_usdtidr: { bestBid: '16484', depth: '4900.5', levels: 2, ts: null },
    btcturk_usdctry: { bestBid: '41.958', depth: '12002', levels: 2, ts: '2026-12-15T12:00:00.001Z' },
    quidax_usdtngn: { bestBid: '1448.5', depth: '302.75', levels: 2, ts: '2026-12-15T12:00:00.000Z' },
    luno_usdtngn: { bestBid: '1449', depth: '1518.54', levels: 2, ts: '2026-12-15T12:00:00.000Z' },
    mercado_bitcoin_eth_brl: { bestBid: '7800.5', depth: '3', levels: 2, ts: '2026-12-15T12:00:00.000Z' },
  };
  for (const [endpoint, want] of Object.entries(expected)) {
    test(`${endpoint}: best bid, depth, levels and timestamp`, async () => {
      const m = BOOK_MARKETS.find((x) => x.endpoint === endpoint)!;
      const b = await collectBook(m, ctx(fixtureHttp()));
      assert.deepEqual(
        { bestBid: b.bestBid, depth: b.bidDepthBase, levels: b.bidLevels, ts: b.providerTimestamp?.toISOString() ?? null },
        { bestBid: want.bestBid, depth: want.depth, levels: want.levels, ts: want.ts },
      );
      assert.equal(b.priceType, 'best_bid');
      assert.match(b.sourceRef, new RegExp(`^fixture://fx/synthetic-${endpoint}\\.json#sha256=[0-9a-f]{64}#${m.marketSymbol}$`));
    });
  }

  test('Bitso USDC uses the usd_ book', () => {
    const m = BOOK_MARKETS.filter((x) => x.exchange === 'bitso' && x.asset === 'USDC');
    assert.deepEqual(m.map((x) => x.marketSymbol), ['usd_mxn', 'usd_ars']);
  });

  test('Quidax requests only the direct USDT-NGN book and rejects empty bids', async () => {
    const markets = BOOK_MARKETS.filter((m) => m.exchange === 'quidax');
    assert.deepEqual(markets.map((m) => [m.asset, m.currency, m.url]),
      [['USDT', 'NGN', 'https://app.quidax.io/api/v1/markets/usdtngn/depth?limit=100']]);
    const http = createScriptedHttp({ quidax_usdtngn: [{ json: { data: { bids: [] } } }] });
    await assert.rejects(collectBook(markets[0]!, ctx(http)), /no valid bids/);
  });
});

describe('interbank', () => {
  test('primary: the 10 corridor currencies only, as decimal strings', async () => {
    const r = await collectInterbank(ctx(fixtureHttp()), FX_CURRENCIES);
    assert.equal(r.snapshot.providerSlug, 'exchangerate_fun');
    assert.equal(r.snapshot.isFallback, false);
    assert.equal(r.snapshot.rates.length, 10);
    assert.ok(!r.snapshot.rates.some((x) => x.quoteCurrency === 'EUR'));
    assert.equal(r.snapshot.rates.find((x) => x.quoteCurrency === 'INR')?.rate, '90.0456');
    assert.equal(r.snapshot.providerTimestamp?.toISOString(), '2026-12-15T11:59:00.000Z');
    assert.deepEqual(r.warnings, []);
  });

  test('primary blocked → fallback is used, is_fallback = true, and a warning is kept', async () => {
    const http = fixtureWithFailures({ interbank_exchangerate_fun: new IngestError('blocked', 'interbank_exchangerate_fun: HTTP 403') });
    const r = await collectInterbank(ctx(http), FX_CURRENCIES);
    assert.equal(r.snapshot.providerSlug, 'open_er_api');
    assert.equal(r.snapshot.isFallback, true);
    assert.equal(r.snapshot.rates.length, 10);
    assert.equal(r.snapshot.providerTimestamp?.toISOString(), '2026-12-15T02:00:00.000Z');
    assert.equal(r.warnings.length, 1);
    assert.equal(r.warnings[0]?.category, 'blocked');
    assert.deepEqual(http.endpoints, ['interbank_exchangerate_fun', 'interbank_open_er_api']);
  });

  test('a primary payload with no usable rate also uses the fallback', async () => {
    const http = createScriptedHttp({
      interbank_exchangerate_fun: [{ json: { rates: { MXN: 'abc', INR: -1 } } }],
      interbank_open_er_api: [{ json: { result: 'success', rates: { MXN: 18.1 } } }],
    });
    const r = await collectInterbank(ctx(http), ['MXN', 'INR']);
    assert.equal(r.snapshot.isFallback, true);
    assert.deepEqual(r.missing, ['INR']);
    assert.equal(r.warnings[0]?.category, 'invalid_payload');
  });

  test('a fallback with result != success fails; parsers reject bad payloads', async () => {
    assert.throws(() => parseFallback({ result: 'error' }, ['MXN'], at), /result=error/);
    assert.throws(() => parsePrimary({}, ['MXN'], at), /no usable rate/);
    const http = createScriptedHttp({
      interbank_exchangerate_fun: [{ error: new IngestError('http_transient', 'HTTP 503') }],
      interbank_open_er_api: [{ json: { result: 'error' } }],
    });
    await assert.rejects(collectInterbank(ctx(http), ['MXN']), /result=error/);
  });
});

describe('fx job with PGlite', () => {
  test('a fixture run stores 10 rates and 18 bids (17 stablecoin + 1 ETH), all labelled fixture', async () => {
    const db = await createTestDb();
    try {
      const s = await fxRun(db, fixtureHttp());
      assert.equal(s.status, 'success');
      assert.equal(s.counters.requestsMade, 19); // 1 interbank + 18 books
      assert.equal(s.counters.quotesStored, 28);
      assert.equal(await count(db, 'SELECT 1 FROM fx_reference_rates WHERE is_fallback = false'), 10);
      assert.equal(await count(db, 'SELECT 1 FROM exchange_bids'), 18);
      assert.equal(await count(db, "SELECT 1 FROM exchange_bids WHERE asset = 'ETH' AND quote_currency = 'BRL' AND market_symbol = 'ETH-BRL'"), 1);
      assert.equal(await count(db, "SELECT 1 FROM exchange_bids WHERE price_type = 'derived_bid'"), 0);
      assert.equal(await count(db, "SELECT 1 FROM exchange_bids WHERE data_origin <> 'fixture' OR source_ref NOT LIKE 'fixture://%'"), 0);
      assert.equal(await count(db, "SELECT 1 FROM ingestion_runs WHERE job_key = 'fx' AND status = 'success'"), 1);
      const row = (await db.query<Record<string, string>>(
        `SELECT b.best_bid::text, b.bid_depth_base::text, b.market_symbol
           FROM exchange_bids b JOIN providers p ON p.id = b.provider_id
          WHERE p.slug = 'bitso' AND b.asset = 'USDC' AND b.quote_currency = 'MXN'`,
      )).rows[0];
      assert.deepEqual(row, { best_bid: '17.982000000000', bid_depth_base: '420.00000000', market_symbol: 'usd_mxn' });
    } finally {
      await db.close();
    }
  });

  test('a block on one exchange skips only that exchange; the others continue', async () => {
    const db = await createTestDb();
    try {
      const http = fixtureWithFailures({ bitso_usd_mxn: new IngestError('blocked', 'bitso_usd_mxn: HTTP 403') });
      const s = await fxRun(db, http);
      assert.equal(s.status, 'partial');
      assert.equal(http.endpoints.filter((e) => e.startsWith('bitso_')).length, 1); // the 3 other Bitso books are not sent
      assert.equal(s.counters.requestsMade, 16);
      assert.equal(await count(db, 'SELECT 1 FROM exchange_bids'), 14);
      assert.equal(await count(db, 'SELECT 1 FROM fx_reference_rates'), 10);
      const run = (await db.query<{ error_summary: string }>('SELECT error_summary FROM ingestion_runs')).rows[0]!;
      assert.match(run.error_summary, /stopped: blocked: .*group bitso; 3 task\(s\) skipped/);
    } finally {
      await db.close();
    }
  });

  test('an interbank fallback is stored with is_fallback = true and the run is partial', async () => {
    const db = await createTestDb();
    try {
      const http = fixtureWithFailures({ interbank_exchangerate_fun: new IngestError('blocked', 'HTTP 403') });
      const s = await fxRun(db, http);
      assert.equal(s.status, 'partial'); // the warning is an error row
      assert.equal(await count(db, `SELECT 1 FROM fx_reference_rates r JOIN providers p ON p.id = r.provider_id WHERE p.slug = 'open_er_api' AND r.is_fallback`), 10);
      assert.equal(await count(db, "SELECT 1 FROM ingestion_errors WHERE provider_slug = 'exchangerate_fun' AND error_category = 'blocked'"), 1);
    } finally {
      await db.close();
    }
  });

  test('retrying the same run ID inserts no duplicates', async () => {
    const db = await createTestDb();
    try {
      const first = await fxRun(db, fixtureHttp());
      const again = await fxRun(db, fixtureHttp(), first.runId!);
      assert.equal(again.status, 'success');
      assert.equal(again.counters.quotesStored, 0);
      assert.equal(await count(db, 'SELECT 1 FROM exchange_bids'), 18);
      assert.equal(await count(db, 'SELECT 1 FROM fx_reference_rates'), 10);
    } finally {
      await db.close();
    }
  });
});

describe('fx fixture resolver', () => {
  test('synthetic first, else the newest live file; record mode always gives the synthetic name', async () => {
    const dir = await mkdtemp(path.join(tmpdir(), 'reminx-fx-'));
    await writeFile(path.join(dir, 'synthetic-a.json'), '{}');
    await writeFile(path.join(dir, 'live-20261201-b.json'), '{}');
    await writeFile(path.join(dir, 'live-20261216-b.json'), '{}');
    const read = fxFixtureResolver(dir);
    const req = (endpoint: string) => ({ method: 'GET' as const, url: 'x', endpoint });
    assert.equal(read(req('a')), 'synthetic-a.json');
    assert.equal(read(req('b')), 'live-20261216-b.json');
    assert.equal(read(req('c')), 'synthetic-c.json'); // missing; the client reports unsupported_route
    assert.equal(fxFixtureResolver(dir, 'record')(req('b')), 'synthetic-b.json');
  });
});

// Offline tests on real responses captured with `collect --live --record`
// (US-IN, 100 USD, 2026-12-16). They prove the parser matches what the
// providers actually send. The files are evidence, not fresh prices.

import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { createWesternUnionAdapter, wuFixtureFile } from '../src/adapters/western-union/index.ts';
import { createWiseAdapter, wiseFixtureFile } from '../src/adapters/wise/index.ts';
import { corridorByCode } from '../src/config.ts';
import type { AdapterContext, QuoteTask } from '../src/core/contracts.ts';
import { createFixtureHttpClient } from '../src/core/fixture-http.ts';
import type { HttpRequest } from '../src/core/http.ts';
import { validateQuote } from '../src/core/validate.ts';
import { noRetry } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const task: QuoteTask = { corridor: corridorByCode('US-IN'), amount: '100' };
const at = new Date('2026-12-16T04:33:21Z');

/** Map a request to the newest live-<date>- capture instead of the synthetic file. */
function liveResolver(dir: string, base: (req: HttpRequest) => string | null) {
  const files = readdirSync(dir).filter((f) => f.startsWith('live-')).sort().reverse();
  return (req: HttpRequest) => {
    const synthetic = base(req);
    if (!synthetic) return null;
    const suffix = synthetic.replace(/^synthetic-/, '');
    return files.find((f) => f.replace(/^live-\d{8}-/, '') === suffix) ?? null;
  };
}

const ctx = (http: AdapterContext['http']): AdapterContext => ({ http, signal: new AbortController().signal, now: () => at, retry: noRetry });

describe('real Wise response (2026-12-16)', async () => {
  const dir = path.join(here, 'fixtures/wise');
  const http = createFixtureHttpClient(dir, liveResolver(dir, wiseFixtureFile));
  const r = await createWiseAdapter().collect(task, ctx(http));

  test('the tracked rails and the corroborated ACH row are found', () => {
    assert.deepEqual(r.quotes.map((q) => q.payInCode).sort(), ['APPLE_PAY', 'BANK_TRANSFER', 'CREDIT', 'DEBIT', 'DIRECT_DEBIT']);
    assert.equal(r.rejections.length, 1); // BALANCE is disabled for US senders
    assert.deepEqual(r.warnings, []);
  });

  test('Wise takes the fee from the 100: (total − fee) × rate = recipient, for every rail', () => {
    for (const q of r.quotes) {
      assert.equal(q.senderTotal, '100', q.payInCode);
      assert.deepEqual(validateQuote(q, task), { kind: 'accept', quality: 'ok' }, q.payInCode);
    }
  });

  test('ACH (v4) is cheaper than the wire (v3 BANK_TRANSFER)', () => {
    const fee = (code: string) => Number(r.quotes.find((q) => q.payInCode === code)!.feeAmount);
    assert.ok(fee('DIRECT_DEBIT') < fee('BANK_TRANSFER'));
  });
});

describe('real Western Union response (2026-12-16)', async () => {
  const dir = path.join(here, 'fixtures/western-union');
  const http = createFixtureHttpClient(dir, liveResolver(dir, wuFixtureFile));
  const r = await createWesternUnionAdapter({ senderState: 'MA' }).collect(task, ctx(http));

  test('status 1 (P0039 warning) with data is accepted: 3 services × 4 fund-in methods', () => {
    assert.equal(r.quotes.length, 12);
    assert.deepEqual([...new Set(r.quotes.map((q) => q.payoutService))].sort(), ['Direct to Bank', 'Money In Minutes', 'UPI']);
  });

  test('WU adds the fee on top of the 100, and every row reconciles', () => {
    for (const q of r.quotes) {
      assert.equal(q.principal, '100', q.variantKey);
      assert.deepEqual(validateQuote(q, task), { kind: 'accept', quality: 'ok' }, q.variantKey);
    }
  });
});

// ---------------------------------------------------------------------------
// fx job: real responses captured with `collect --job fx --live --record`
// (2026-12-16 04:45 UTC, run 8aeada77…). Evidence, not fresh prices.

describe('real fx responses (2026-12-16)', async () => {
  const { BOOK_MARKETS, STABLECOIN_MARKETS, ETH_MARKETS } = await import('../src/adapters/exchanges/markets.ts');
  const { collectBook } = await import('../src/adapters/exchanges/index.ts');
  const { collectInterbank } = await import('../src/adapters/interbank/index.ts');
  const { FX_CURRENCIES } = await import('../src/adapters/fx-job.ts');
  const { Decimal } = await import('../src/core/decimal.ts');

  const dir = path.join(here, 'fixtures/fx');
  const files = readdirSync(dir).filter((f) => f.startsWith('live-')).sort().reverse();
  const liveOnly = (req: HttpRequest) => files.find((f) => f.replace(/^live-\d{8}-/, '') === `${req.endpoint}.json`) ?? null;
  const http = createFixtureHttpClient(dir, liveOnly);
  const fxAt = new Date('2026-12-16T04:46:05Z');
  const fxCtx = { http, signal: new AbortController().signal, now: () => fxAt, retry: noRetry };

  test('every endpoint has a live file', () => {
    for (const m of BOOK_MARKETS) assert.ok(liveOnly({ method: 'GET', url: m.url, endpoint: m.endpoint }), m.endpoint);
    assert.ok(liveOnly({ method: 'GET', url: '', endpoint: 'interbank_exchangerate_fun' }));
  });

  const ib = await collectInterbank(fxCtx, FX_CURRENCIES);

  test('interbank: the primary gave all 10 corridor currencies', () => {
    assert.equal(ib.snapshot.isFallback, false);
    assert.deepEqual(ib.snapshot.rates.map((r) => r.quoteCurrency).sort(), [...FX_CURRENCIES].sort());
    assert.equal(ib.snapshot.providerTimestamp?.toISOString(), '2026-12-16T04:00:00.000Z');
  });

  // Exchanges with no timestamp in the payload.
  const NO_TS = new Set(['coins_pro', 'indodax']);

  for (const m of STABLECOIN_MARKETS) {
    if (m.exchange === 'quidax') continue; // Recorded separately on December 20.
    test(`${m.endpoint}: a real book parses, and the best bid is within 15% of interbank`, async () => {
      const b = await collectBook(m, fxCtx);
      assert.ok(b.bidLevels! > 1);
      assert.ok(new Decimal(b.bidDepthBase!).gt(0));
      const ref = ib.snapshot.rates.find((r) => r.quoteCurrency === m.currency)!.rate;
      const ratio = new Decimal(b.bestBid).div(ref);
      assert.ok(ratio.gt(0.85) && ratio.lt(1.15), `${b.bestBid} vs ${ref}`);
      if (NO_TS.has(m.exchange)) assert.equal(b.providerTimestamp, null);
      else assert.ok(Math.abs(fxAt.getTime() - b.providerTimestamp!.getTime()) < 60_000, `${m.endpoint} ts ${b.providerTimestamp?.toISOString()}`);
    });
  }

  test('Mercado Bitcoin sends nanoseconds; they parse to the capture second', async () => {
    const b = await collectBook(BOOK_MARKETS.find((m) => m.endpoint === 'mercado_bitcoin_usdc_brl')!, fxCtx);
    assert.equal(b.providerTimestamp?.toISOString(), '2026-12-16T04:45:50.862Z');
  });

  // ETH-BRL: one recorded call (owner approved, 2026-12-16 21:07 UTC), for M4b.
  test('mercado_bitcoin_eth_brl: a real ETH book parses; ETH/USD from the BRL rate is plausible', async () => {
    const ethAt = new Date('2026-12-16T21:07:29Z');
    const b = await collectBook(ETH_MARKETS[0]!, { ...fxCtx, now: () => ethAt });
    assert.equal(b.asset, 'ETH');
    assert.equal(b.bestBid, '7793');
    assert.equal(b.bidLevels, 61);
    assert.equal(b.bidDepthBase, '65.03501997');
    assert.equal(b.providerTimestamp?.toISOString(), '2026-12-16T21:07:30.114Z');
    const brl = ib.snapshot.rates.find((r) => r.quoteCurrency === 'BRL')!.rate;
    const ethUsd = new Decimal(b.bestBid).div(brl);
    assert.ok(ethUsd.gt(500) && ethUsd.lt(10000), `ETH/USD ${ethUsd.toString()}`);
  });

  test('Quidax USDT-NGN depth from December 20 includes all visible bids', async () => {
    const market = BOOK_MARKETS.find((m) => m.exchange === 'quidax')!;
    const observed = new Date(1797784405000);
    const b = await collectBook(market, { ...fxCtx, now: () => observed });
    assert.deepEqual([b.bestBid, b.bidDepthBase, b.bidLevels], ['1447.51', '15868.2', 11]);
    assert.deepEqual(b.providerTimestamp, observed);
  });
});

// ---------------------------------------------------------------------------
// network-fees job: real responses captured with
// `collect --job network-fees --live --record` (2026-12-16, run 059bdc19…).

describe('real network-fee responses (2026-12-16)', async () => {
  const { CHAINS } = await import('../src/adapters/network-fees/chains.ts');
  const { collectChain } = await import('../src/adapters/network-fees/index.ts');

  const dir = path.join(here, 'fixtures/network-fees');
  const files = readdirSync(dir).filter((f) => f.startsWith('live-')).sort().reverse();
  const liveOnly = (req: HttpRequest) => files.find((f) => f.replace(/^live-\d{8}-/, '') === `${req.endpoint}.json`) ?? null;
  const http = createFixtureHttpClient(dir, liveOnly);
  const nfCtx = { http, signal: new AbortController().signal, now: () => new Date('2026-12-16T05:00:00Z'), retry: noRetry };

  // [kind, feeBaseUnits, feeNative, unitsUsed] per chain, as stored in reminx_dev.
  const want: Record<string, Array<[string, string, string, string]>> = {
    ethereum: [['token_transfer', '4579995225000', '0.000004579995225', '65000'], ['native_transfer', '1479690765000', '0.000001479690765', '21000']],
    base: [['token_transfer', '330673333414', '0.000000330673333414', '55000']],
    polygon: [['token_transfer', '17875000000000000', '0.017875', '65000']],
    arbitrum: [['token_transfer', '1307252058000', '0.000001307252058', '65343']],
    solana: [['token_transfer', '5000', '0.000005', '40000']],
    tron: [['token_transfer', '3200000', '3.2', '32000']],
    bitcoin: [['native_transfer', '141', '0.00000141', '141']],
  };

  for (const c of CHAINS) {
    test(`${c.chain}: the real response gives the stored fee, complete, with no warning`, async () => {
      const r = await collectChain(c, nfCtx);
      assert.deepEqual(r.warnings, []);
      assert.deepEqual(r.rows.map((x) => [x.transferKind, x.feeBaseUnits, x.feeNative, x.unitsUsed]), want[c.chain]);
      assert.ok(r.rows.every((x) => x.isComplete));
    });
  }

  test('the real L1 parts are small but present: Base 673,333,414 wei, Arbitrum 343 gas', async () => {
    const base = await collectChain(CHAINS.find((c) => c.chain === 'base')!, nfCtx);
    assert.match(base.rows[0]!.method, /\+ 673333414 wei L1 data fee/);
    const arb = await collectChain(CHAINS.find((c) => c.chain === 'arbitrum')!, nfCtx);
    assert.match(arb.rows[0]!.method, /\+ 343 L1 gas/);
  });
});

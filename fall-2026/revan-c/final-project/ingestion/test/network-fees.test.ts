import assert from 'node:assert/strict';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { CHAINS } from '../src/adapters/network-fees/chains.ts';
import { NETWORK_FEES_JOB_KEY, collectChain, networkFeeTasks } from '../src/adapters/network-fees/index.ts';
import {
  arbitrumL1GasCalldata, btcHalfHourFee, firstWord, hexToBigInt, opStackL1FeeCalldata, rpcResult,
  solanaMedianPriority, solanaPriorityLamports, toNative, tronEnergyFee,
} from '../src/adapters/network-fees/parse.ts';
import { IngestError } from '../src/core/errors.ts';
import { createFixtureHttpClient, endpointFixtureResolver } from '../src/core/fixture-http.ts';
import type { HttpClient } from '../src/core/http.ts';
import { runJob, type RunConfig } from '../src/core/runner.ts';
import type { Db } from '../src/storage/db.ts';
import { createTestDb, type TestDb } from './helpers/pglite-db.ts';
import { noRetry } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const DIR = path.join(here, 'fixtures/network-fees');
const at = new Date('2026-12-15T12:00:00Z');
const config: RunConfig = { maxAttempts: 3, baseDelayMs: 1, maxDelayMs: 2, requestDelayMs: 0, runDeadlineMs: 30_000 };
const fixtureHttp = () => createFixtureHttpClient(DIR, endpointFixtureResolver(DIR));
const ctx = (http: HttpClient) => ({ http, signal: new AbortController().signal, now: () => at, retry: noRetry });
const chain = (id: string) => CHAINS.find((c) => c.chain === id)!;

/** Fixture answers, except the endpoints in `fail`, which throw (or return) what is given. */
function fixtureWith(fail: Record<string, IngestError | { json: unknown }>): HttpClient & { endpoints: string[] } {
  const inner = fixtureHttp();
  const endpoints: string[] = [];
  return {
    endpoints,
    get requestCount() {
      return endpoints.length;
    },
    async request(req, signal) {
      endpoints.push(req.endpoint);
      const f = fail[req.endpoint];
      if (f instanceof IngestError) throw f;
      if (f) return { status: 200, json: f.json, bodySha256: '0'.repeat(64), sanitizedUrl: 'script://x' };
      return inner.request(req, signal);
    },
  };
}

const feeRun = (db: Db, http: HttpClient, runId?: string) =>
  runJob({ db, jobKey: NETWORK_FEES_JOB_KEY, tasks: networkFeeTasks(), http, config, dataOrigin: 'fixture', codeVersion: 'test', runId, now: () => at, sleep: async () => {} });

async function count(db: TestDb, sql: string): Promise<number> {
  return (await db.query<{ n: number }>(`SELECT count(*)::int AS n FROM (${sql}) t`)).rows[0]!.n;
}

describe('network-fee parsers', () => {
  test('JSON-RPC: result is read; an error object is a provider_error', () => {
    assert.equal(rpcResult({ jsonrpc: '2.0', id: 1, result: '0x1' }, 'e'), '0x1');
    assert.throws(() => rpcResult({ error: { code: -32000, message: 'rate limited' } }, 'e'), (e: unknown) => e instanceof IngestError && e.category === 'provider_error');
    assert.throws(() => rpcResult({ jsonrpc: '2.0', id: 1 }, 'e'), /no result/);
  });

  test('hex quantities and eth_call words', () => {
    assert.equal(hexToBigInt('0x3b9aca00', 'e'), 1_000_000_000n);
    assert.throws(() => hexToBigInt('12', 'e'), /not a hex/);
    assert.throws(() => hexToBigInt(12, 'e'), /not a hex/);
    assert.equal(firstWord(`0x${'0'.repeat(60)}1388${'f'.repeat(64)}`, 'e'), 5000n);
    assert.throws(() => firstWord('0x1388', 'e'), /short/);
  });

  test('native amounts are exact decimals', () => {
    assert.equal(toNative(65_000_000_000_000n, 18), '0.000065');
    assert.equal(toNative(123_456_789_012_345_678_901n, 18), '123.456789012345678901');
    assert.equal(toNative(353n, 8), '0.00000353');
    assert.equal(toNative(700_000_000_000n, 18), '0.0000007'); // not '7e-7'
  });

  test('ABI calldata matches the Money Map layout', () => {
    const op = opStackL1FeeCalldata();
    assert.ok(op.startsWith('0x49948e0e'));
    assert.equal((op.length - 10) % 64, 0);
    assert.equal(op.slice(10, 74), (32).toString(16).padStart(64, '0'));
    assert.equal(BigInt(`0x${op.slice(74, 138)}`), 68n); // transfer(address,uint256) = 4 + 32 + 32 bytes
    const arb = arbitrumL1GasCalldata();
    assert.ok(arb.startsWith('0x77d488a2'));
    assert.equal(arb.slice(10, 74), `${'0'.repeat(24)}af88d065e77c8cc2239327c5edb3a432268e5831`);
    assert.equal(BigInt(`0x${arb.slice(138, 202)}`), 96n);
  });

  test('Solana: median priority fee, rounded up to whole lamports', () => {
    assert.equal(solanaMedianPriority([{ prioritizationFee: 9 }, { prioritizationFee: 1 }, { prioritizationFee: 5 }], 'e'), 5n);
    assert.equal(solanaMedianPriority([], 'e'), 0n);
    assert.throws(() => solanaMedianPriority({}, 'e'), /not an array/);
    assert.equal(solanaPriorityLamports(5000n, 40_000), 200n);
    assert.equal(solanaPriorityLamports(1n, 40_000), 1n); // 0.04 lamports → 1
    assert.equal(solanaPriorityLamports(0n, 40_000), 0n);
  });

  test('Tron and Bitcoin payloads', () => {
    assert.equal(tronEnergyFee({ chainParameter: [{ key: 'getEnergyFee', value: 210 }] }, 'e'), 210n);
    assert.throws(() => tronEnergyFee({ chainParameter: [{ key: 'x', value: 1 }] }, 'e'), /getEnergyFee missing/);
    assert.equal(btcHalfHourFee({ halfHourFee: 2.5 }, 'e').toString(), '2.5');
    assert.throws(() => btcHalfHourFee({ halfHourFee: 0 }, 'e'), /no halfHourFee/);
  });
});

describe('network fees per chain (synthetic payloads)', () => {
  const want: Record<string, Array<[string, string, string, string]>> = {
    // chain: [kind, feeBaseUnits, feeNative, unitsUsed]
    ethereum: [['token_transfer', '65000000000000', '0.000065', '65000'], ['native_transfer', '21000000000000', '0.000021', '21000']],
    base: [['token_transfer', '100550000000000', '0.00010055', '55000']], // 55k × 0.01 gwei + 1e14 wei L1
    polygon: [['token_transfer', '1950000000000000', '0.00195', '65000']],
    arbitrum: [['token_transfer', '700000000000', '0.0000007', '70000']], // (65k + 5k L1 gas) × 0.01 gwei
    solana: [['token_transfer', '5200', '0.0000052', '40000']],
    tron: [['token_transfer', '3200000', '3.2', '32000']],
    bitcoin: [['native_transfer', '353', '0.00000353', '141']], // 2.5 × 141 = 352.5 → 353
  };
  for (const [id, rows] of Object.entries(want)) {
    test(`${id}`, async () => {
      const r = await collectChain(chain(id), ctx(fixtureHttp()));
      assert.deepEqual(r.warnings, []);
      assert.deepEqual(r.rows.map((x) => [x.transferKind, x.feeBaseUnits, x.feeNative, x.unitsUsed]), rows);
      assert.ok(r.rows.every((x) => x.isComplete && x.sourceRef.startsWith('fixture://network-fees/')));
    });
  }

  test('a missing Base L1 fee keeps the row, flags it incomplete and records a warning', async () => {
    const http = fixtureWith({ rpc_base_l1_fee: new IngestError('http_transient', 'HTTP 502') });
    const r = await collectChain(chain('base'), ctx(http));
    assert.equal(r.rows[0]?.feeBaseUnits, '550000000000');
    assert.equal(r.rows[0]?.isComplete, false);
    assert.match(r.warnings[0]!.message, /OP-stack L1 data fee unavailable/);
  });

  test('a bad Arbitrum L1 answer also flags the row incomplete', async () => {
    const http = fixtureWith({ rpc_arbitrum_l1_gas: { json: { jsonrpc: '2.0', id: 1, error: { message: 'execution reverted' } } } });
    const r = await collectChain(chain('arbitrum'), ctx(http));
    assert.equal(r.rows[0]?.unitsUsed, '65000');
    assert.equal(r.rows[0]?.isComplete, false);
    assert.equal(r.warnings[0]?.category, 'provider_error');
  });

  test('a block on the L1 request is not hidden', async () => {
    const http = fixtureWith({ rpc_base_l1_fee: new IngestError('blocked', 'HTTP 403') });
    await assert.rejects(collectChain(chain('base'), ctx(http)), (e: unknown) => e instanceof IngestError && e.category === 'blocked');
  });

  test('a zero gas price is rejected', async () => {
    const http = fixtureWith({ rpc_polygon_gas_price: { json: { jsonrpc: '2.0', id: 1, result: '0x0' } } });
    await assert.rejects(collectChain(chain('polygon'), ctx(http)), /fee is not positive/);
  });
});

describe('network-fees job with PGlite', () => {
  test('a fixture run: 9 requests, 8 rows, all labelled fixture', async () => {
    const db = await createTestDb();
    try {
      const s = await feeRun(db, fixtureHttp());
      assert.equal(s.status, 'success');
      assert.equal(s.counters.requestsMade, 9);
      assert.equal(s.counters.quotesStored, 8);
      assert.equal(await count(db, "SELECT 1 FROM network_fee_observations WHERE data_origin = 'fixture' AND is_complete"), 8);
      const eth = (await db.query<Record<string, string>>(
        "SELECT fee_base_units::text, fee_native::text, unit_price::text, unit_price_unit FROM network_fee_observations WHERE chain = 'ethereum' AND transfer_kind = 'token_transfer'",
      )).rows[0];
      assert.deepEqual(eth, { fee_base_units: '65000000000000', fee_native: '0.000065000000000000', unit_price: '1000000000.000000', unit_price_unit: 'wei/gas' });
    } finally {
      await db.close();
    }
  });

  test('a PublicNode block skips the other EVM chains; Solana, Tron and Bitcoin continue', async () => {
    const db = await createTestDb();
    try {
      const http = fixtureWith({ rpc_ethereum_gas_price: new IngestError('blocked', 'rpc_ethereum_gas_price: HTTP 403') });
      const s = await feeRun(db, http);
      assert.equal(s.status, 'partial');
      assert.deepEqual(http.endpoints, ['rpc_ethereum_gas_price', 'rpc_solana_priority_fees', 'trongrid_chain_parameters', 'mempool_fees']);
      assert.equal(await count(db, 'SELECT 1 FROM network_fee_observations'), 3);
      const run = (await db.query<{ error_summary: string }>('SELECT error_summary FROM ingestion_runs')).rows[0]!;
      assert.match(run.error_summary, /group publicnode; 3 task\(s\) skipped/);
    } finally {
      await db.close();
    }
  });

  test('retrying the same run ID inserts no duplicates', async () => {
    const db = await createTestDb();
    try {
      const first = await feeRun(db, fixtureHttp());
      const again = await feeRun(db, fixtureHttp(), first.runId!);
      assert.equal(again.counters.quotesStored, 0);
      assert.equal(await count(db, 'SELECT 1 FROM network_fee_observations'), 8);
    } finally {
      await db.close();
    }
  });
});

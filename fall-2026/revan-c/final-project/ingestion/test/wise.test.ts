import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { createWiseAdapter, wiseFixtureFile } from '../src/adapters/wise/index.ts';
import { crossCheckAch, isoDurationMinutes, parseV3, parseV4 } from '../src/adapters/wise/parse.ts';
import { corridorByCode } from '../src/config.ts';
import type { AdapterContext, QuoteTask } from '../src/core/contracts.ts';
import { IngestError } from '../src/core/errors.ts';
import { createFixtureHttpClient } from '../src/core/fixture-http.ts';
import { validateQuote } from '../src/core/validate.ts';
import { createScriptedHttp, noRetry } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const FIX = path.join(here, 'fixtures/wise');
const load = (f: string) => JSON.parse(readFileSync(path.join(FIX, f), 'utf8')) as Record<string, unknown>;
const task: QuoteTask = { corridor: corridorByCode('US-IN'), amount: '100' };
const at = new Date('2026-12-15T12:00:00Z');
const ev = { sourceRef: 'test' };

const ctx = (http: AdapterContext['http']): AdapterContext => ({ http, signal: new AbortController().signal, now: () => at, retry: noRetry });

describe('wise v3 parse', () => {
  const { quotes, rejections } = parseV3(load('synthetic-v3-usd-inr-100.json'), task, at, ev);

  test('keeps tracked rails, drops card sub-codes, rejects disabled options', () => {
    assert.deepEqual(quotes.map((q) => q.payInCode).sort(), ['APPLE_PAY', 'BANK_TRANSFER', 'CREDIT', 'DEBIT']);
    assert.equal(rejections.length, 1);
    assert.match(rejections[0]!.reason, /method disabled: Open a balance/);
  });

  test('BANK_TRANSFER keeps its raw code (it is the wire rail, not ACH)', () => {
    const wire = quotes.find((q) => q.payInCode === 'BANK_TRANSFER')!;
    assert.equal(wire.variantKey, 'wise_v3:BANK_TRANSFER>BANK_TRANSFER');
    assert.ok(!/ach/i.test(wire.speedLabel ?? ''));
  });

  test('money is decimal strings, rate comes from the response, fee is inside the total', () => {
    const wire = quotes.find((q) => q.payInCode === 'BANK_TRANSFER')!;
    assert.equal(wire.senderTotal, '100');
    assert.equal(wire.recipientAmount, '7910.23');
    assert.equal(wire.rate, '84.25');
    assert.equal(wire.feeAmount, '6.11');
    assert.equal(wire.feeDiscount, '0'); // explicit zero stays zero
    assert.equal(wire.principal, null); // not reported, not derived
    assert.equal(wire.feeInclusion, 'included_in_sender_total');
    assert.equal(wire.deliveryMaxMinutes, 32);
    assert.equal(wire.speedLabel, 'in 32 minutes');
    assert.equal(wire.quoteType, 'indicative');
  });

  test('the fee identity (total − fee) × rate ≈ recipient holds for every kept rail', () => {
    for (const q of quotes) {
      const v = validateQuote(q, task);
      assert.deepEqual(v, { kind: 'accept', quality: 'ok' }, q.payInCode);
    }
  });

  test('a missing fee is null (unknown), never 0, and the quote is flagged', () => {
    const json = load('synthetic-v3-usd-inr-100.json');
    const opts = json.paymentOptions as Array<Record<string, unknown>>;
    delete opts[0]!.fee;
    const wire = parseV3(json, task, at, ev).quotes.find((q) => q.payInCode === 'BANK_TRANSFER')!;
    assert.equal(wire.feeAmount, null);
    assert.equal(wire.feeCurrency, null);
    const v = validateQuote(wire, task);
    assert.equal(v.kind === 'accept' && v.quality, 'unverified_arithmetic');
  });

  test('a broken shape is invalid_payload', () => {
    assert.throws(() => parseV3({ rate: 1 }, task, at, ev), (e: IngestError) => e.category === 'invalid_payload');
    assert.throws(() => parseV3('nope', task, at, ev), (e: IngestError) => e.category === 'invalid_payload');
    const bad = load('synthetic-v3-usd-inr-100.json');
    (bad.paymentOptions as Array<Record<string, unknown>>)[0]!.targetAmount = 'lots';
    assert.throws(() => parseV3(bad, task, at, ev), (e: IngestError) => e.category === 'invalid_payload');
  });
});

describe('wise v4 and the ACH cross-check', () => {
  const wire = parseV4(load('synthetic-v4-usd-inr-100-bank_transfer.json'));
  const ach = parseV4(load('synthetic-v4-usd-inr-100-direct_debit.json'));
  const v3Wire = parseV3(load('synthetic-v3-usd-inr-100.json'), task, at, ev).quotes.find((q) => q.payInCode === 'BANK_TRANSFER');

  test('parses the Wise row only', () => {
    assert.deepEqual(wire, { fee: '6.11', rate: '84.25', receivedAmount: '7910.23', deliveryMinMinutes: 1200, deliveryMaxMinutes: 1440 });
  });
  test('passes when v4 wire = v3 wire and ACH differs', () => {
    assert.equal(crossCheckAch(v3Wire, wire, ach), null);
  });
  test('fails when v4 echoes the same price for ACH (silent default)', () => {
    assert.match(crossCheckAch(v3Wire, wire, wire) ?? '', /may be ignoring payInMethod/);
  });
  test('fails when v4 wire disagrees with v3 wire', () => {
    assert.match(crossCheckAch(v3Wire, { ...wire, fee: '9.99' }, ach) ?? '', /≠ v3 wire fee/);
  });
  test('ISO durations', () => {
    assert.equal(isoDurationMinutes('PT1S'), 1);
    assert.equal(isoDurationMinutes('P1D'), 1440);
    assert.equal(isoDurationMinutes('PT30M'), 30);
    assert.equal(isoDurationMinutes('soon'), null);
  });
});

describe('wise adapter', () => {
  test('fixture run: v3 rails + corroborated ACH; wire speed taken from v4', async () => {
    const http = createFixtureHttpClient(FIX, wiseFixtureFile);
    const r = await createWiseAdapter().collect(task, ctx(http));
    assert.equal(http.requestCount, 3);
    assert.deepEqual(r.warnings, []);
    const ach = r.quotes.find((q) => q.payInCode === 'DIRECT_DEBIT')!;
    assert.equal(ach.sourceEndpoint, 'wise_v4_comparison');
    assert.equal(ach.feeAmount, '2.98');
    assert.equal(ach.feeProvider, null); // split unknown, not 0
    assert.match(ach.sourceRef, /^fixture:\/\/wise\/synthetic-v4-usd-inr-100-direct_debit\.json#sha256=/);
    const wire = r.quotes.find((q) => q.payInCode === 'BANK_TRANSFER')!;
    assert.equal(wire.deliveryMaxMinutes, 1440);
    for (const q of r.quotes) assert.equal(validateQuote(q, task).kind, 'accept');
  });

  test('a v4 failure costs only the ACH row', async () => {
    const http = createScriptedHttp({
      wise_v3: [{ json: load('synthetic-v3-usd-inr-100.json') }],
      wise_v4_comparison: [{ error: new IngestError('http_transient', 'HTTP 502') }],
    });
    const r = await createWiseAdapter().collect(task, ctx(http));
    assert.equal(r.quotes.length, 4);
    assert.equal(r.warnings.length, 1);
    assert.match(r.warnings[0]!.message, /ACH \(v4 BANK_TRANSFER\) skipped/);
  });

  test('a v3 block is thrown to the runner', async () => {
    const http = createScriptedHttp({ wise_v3: [{ error: new IngestError('blocked', 'HTTP 403') }] });
    await assert.rejects(createWiseAdapter().collect(task, ctx(http)), (e: IngestError) => e.category === 'blocked');
  });
});

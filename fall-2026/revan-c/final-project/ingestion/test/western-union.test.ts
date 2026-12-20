import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { createWesternUnionAdapter, wuFixtureFile } from '../src/adapters/western-union/index.ts';
import { amountLimitReason, buildCatalogBody, parseCatalog, parseWuSpeed } from '../src/adapters/western-union/parse.ts';
import { corridorByCode } from '../src/config.ts';
import type { QuoteTask } from '../src/core/contracts.ts';
import type { IngestError } from '../src/core/errors.ts';
import { createFixtureHttpClient } from '../src/core/fixture-http.ts';
import { validateQuote } from '../src/core/validate.ts';
import { createScriptedHttp, noRetry } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const FIX = path.join(here, 'fixtures/western-union');
const load = () => JSON.parse(readFileSync(path.join(FIX, 'synthetic-wu-usd-inr-100.json'), 'utf8')) as Record<string, unknown>;
const task: QuoteTask = { corridor: corridorByCode('US-IN'), amount: '100' };
const at = new Date('2026-12-15T12:00:00Z');
const ev = { sourceRef: 'test' };

describe('western union parse', () => {
  const quotes = parseCatalog(load(), task, at, ev);

  test('keeps CC/DC/AC/AR, drops wallet duplicates, one row per service × fund-in', () => {
    assert.deepEqual(
      quotes.map((q) => q.variantKey),
      ['wu_catalog:500:CC>DB', 'wu_catalog:500:DC>DB', 'wu_catalog:500:AC>DB', 'wu_catalog:500:AR>DB', 'wu_catalog:800:DC>MM'],
    );
  });

  test('principal basis: fee is added on top, totals reconcile', () => {
    const cc = quotes[0]!;
    assert.equal(cc.amountBasis, 'send_principal');
    assert.equal(cc.principal, '100');
    assert.equal(cc.senderTotal, '112.99');
    assert.equal(cc.feeAmount, '12.99');
    assert.equal(cc.feeInclusion, 'added_on_top');
    assert.equal(cc.payOutCategory, 'bank_deposit');
    assert.equal(cc.payoutService, 'Direct to Bank');
    for (const q of quotes) assert.deepEqual(validateQuote(q, task), { kind: 'accept', quality: 'ok' }, q.variantKey);
  });

  test('a confirmed zero fee stays "0"', () => {
    assert.equal(quotes.find((q) => q.payInCode === 'AC')!.feeAmount, '0');
  });

  test('total that does not equal principal + fee is flagged', () => {
    const json = load();
    const groups = json.services_groups as Array<{ pay_groups: Array<Record<string, unknown>> }>;
    groups[0]!.pay_groups[0]!.gross_amount = 150;
    const v = validateQuote(parseCatalog(json, task, at, ev)[0]!, task);
    assert.equal(v.kind === 'accept' && v.quality, 'unverified_arithmetic');
  });

  test('a quote for another amount is rejected', () => {
    const json = load();
    const groups = json.services_groups as Array<{ pay_groups: Array<Record<string, unknown>> }>;
    groups[0]!.pay_groups[0]!.send_amount = 90;
    const v = validateQuote(parseCatalog(json, task, at, ev)[0]!, task);
    assert.equal(v.kind, 'reject');
  });

  test('status codes: 1 with data is usable; 1 without data or >1 is provider_error', () => {
    const warn = { ...load(), response_status: { status: 1, code: 'P0039', message: 'ABOVE MAX PAYOUT' } };
    assert.equal(parseCatalog(warn, task, at, ev).length, 5);
    const empty = { response_status: { status: 1, code: 'P0039', message: 'x' }, services_groups: [] };
    assert.throws(() => parseCatalog(empty, task, at, ev), (e: IngestError) => e.category === 'provider_error');
    const hard = { response_status: { status: 2, code: 'E1', message: 'corridor not served' } };
    assert.throws(() => parseCatalog(hard, task, at, ev), (e: IngestError) => e.category === 'provider_error');
  });

  test('amount limit reply (P1017) is detected; other errors and OK replies are not', () => {
    const limit = { response_status: { status: -1, code: 'P1017', message: 'ERROR.RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR' } };
    assert.equal(amountLimitReason(limit), 'outside provider amount limit: P1017 ERROR.RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR');
    assert.equal(amountLimitReason({ response_status: { status: 2, code: 'E1', message: 'corridor not served' } }), null);
    assert.equal(amountLimitReason(load()), null);
    assert.equal(amountLimitReason(null), null);
  });

  test('speed codes', () => {
    assert.deepEqual(parseWuSpeed('0'), { min: 0, max: 0 });
    assert.deepEqual(parseWuSpeed('4'), { min: 5760, max: 5760 });
    assert.deepEqual(parseWuSpeed('0-4'), { min: 1440, max: 5760 });
    assert.deepEqual(parseWuSpeed('4-0'), { min: 1440, max: 5760 });
    assert.deepEqual(parseWuSpeed(''), { min: null, max: null }); // unknown, not instant
  });

  test('request body carries the sender state', () => {
    assert.equal(buildCatalogBody(task, 'MA').sender.province_state, 'MA');
  });
});

describe('western union adapter', () => {
  test('fixture run', async () => {
    const http = createFixtureHttpClient(FIX, wuFixtureFile);
    const r = await createWesternUnionAdapter({ senderState: 'MA' }).collect(task, {
      http, signal: new AbortController().signal, now: () => at, retry: noRetry,
    });
    assert.equal(http.requestCount, 1);
    assert.equal(r.quotes.length, 5);
    assert.match(r.quotes[0]!.sourceRef, /^fixture:\/\/western-union\/synthetic-wu-usd-inr-100\.json#sha256=/);
  });

  test('an amount over the WU limit becomes a rejection, not an error', async () => {
    const http = createScriptedHttp({
      wu_catalog: [{ json: { response_status: { status: -1, code: 'P1017', message: 'ERROR.RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR' } } }],
    });
    const r = await createWesternUnionAdapter({ senderState: 'MA' }).collect(
      { corridor: corridorByCode('US-MX'), amount: '10000' },
      { http, signal: new AbortController().signal, now: () => at, retry: noRetry },
    );
    assert.equal(http.requestCount, 1);
    assert.equal(r.quotes.length, 0);
    assert.equal(r.warnings.length, 0);
    assert.deepEqual(r.rejections, [{ variantKey: null, reason: 'outside provider amount limit: P1017 ERROR.RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR' }]);
  });
});

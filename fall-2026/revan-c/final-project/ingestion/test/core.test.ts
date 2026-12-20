import assert from 'node:assert/strict';
import { describe, test } from 'node:test';

import { approxEqual, normalizeAmount, toDecimalString } from '../src/core/decimal.ts';
import { IngestError } from '../src/core/errors.ts';
import { createHttpClient, parseRetryAfter, type FetchLike } from '../src/core/http.ts';
import { requestKey } from '../src/core/keys.ts';
import { withRetry } from '../src/core/retry.ts';

describe('decimal', () => {
  test('floats become exact decimal strings', () => {
    assert.equal(toDecimalString(0.1, 'x'), '0.1');
    assert.equal(toDecimalString(8312.47, 'x'), '8312.47');
    assert.equal(toDecimalString('83.123456789012', 'x'), '83.123456789012');
  });
  test('null and undefined mean unknown; zero stays zero', () => {
    assert.equal(toDecimalString(null, 'x'), null);
    assert.equal(toDecimalString(undefined, 'x'), null);
    assert.equal(toDecimalString(0, 'x'), '0');
  });
  test('non-numbers are refused', () => {
    assert.throws(() => toDecimalString('abc', 'fee'), /fee is not a number/);
    assert.throws(() => toDecimalString(Number.NaN, 'fee'), /not a finite number/);
    assert.throws(() => toDecimalString({}, 'fee'), /not a number/);
  });
  test('amount normalization and tolerance', () => {
    assert.equal(normalizeAmount('100'), '100.00');
    assert.equal(normalizeAmount('100.0'), '100.00');
    assert.throws(() => normalizeAmount('0'));
    assert.ok(approxEqual('8300.00', '8304', '0.001', '0.01'));
    assert.ok(!approxEqual('8300.00', '8320', '0.001', '0.01'));
  });
});

describe('keys', () => {
  test('equivalent requests give the same key; different basis gives another', () => {
    const base = { provider: 'wise', corridor: 'US-IN', amountBasis: 'sender_total' as const };
    assert.equal(requestKey({ ...base, amount: '100' }), requestKey({ ...base, amount: '100.00' }));
    assert.equal(requestKey({ ...base, amount: '100' }), requestKey({ ...base, corridor: 'us-in', amount: '100' }));
    assert.notEqual(requestKey({ ...base, amount: '100' }), requestKey({ ...base, amount: '100', amountBasis: 'send_principal' }));
    assert.notEqual(requestKey({ ...base, amount: '100' }), requestKey({ ...base, amount: '500' }));
  });
});

describe('retry', () => {
  const opts = (extra = {}) => ({
    maxAttempts: 3, baseDelayMs: 100, maxDelayMs: 1000, deadline: Date.now() + 60_000,
    sleep: async () => {}, random: () => 1, ...extra,
  });

  test('transient errors are retried up to the limit', async () => {
    let calls = 0;
    await assert.rejects(
      withRetry(async () => { calls++; throw new IngestError('http_transient', 'boom'); }, opts()),
      (e: IngestError) => e.category === 'http_transient' && e.attempts === 3,
    );
    assert.equal(calls, 3);
  });

  test('success after a transient failure', async () => {
    let calls = 0;
    const r = await withRetry(async () => { if (++calls < 2) throw new IngestError('timeout', 't'); return 'ok'; }, opts());
    assert.deepEqual(r, { value: 'ok', attempts: 2 });
  });

  test('permanent errors are not retried', async () => {
    let calls = 0;
    await assert.rejects(withRetry(async () => { calls++; throw new IngestError('http_permanent', '400'); }, opts()));
    assert.equal(calls, 1);
  });

  test('blocked is not retried', async () => {
    let calls = 0;
    await assert.rejects(withRetry(async () => { calls++; throw new IngestError('blocked', '403'); }, opts()));
    assert.equal(calls, 1);
  });

  test('Retry-After sets the minimum wait', async () => {
    const waits: number[] = [];
    let calls = 0;
    await withRetry(async () => {
      if (++calls === 1) throw new IngestError('throttled', '429', { retryAfterMs: 5000 });
      return 1;
    }, opts({ sleep: async (ms: number) => { waits.push(ms); }, maxDelayMs: 100 }));
    assert.deepEqual(waits, [5000]);
  });

  test('a wait past the deadline stops with deadline_exceeded', async () => {
    await assert.rejects(
      withRetry(async () => { throw new IngestError('throttled', '429', { retryAfterMs: 120_000 }); }, opts()),
      (e: IngestError) => e.category === 'deadline_exceeded',
    );
  });
});

describe('http classification', () => {
  const run = async (fetchImpl: FetchLike, timeoutMs = 1000) => {
    const http = createHttpClient({ timeoutMs, fetch: fetchImpl });
    return http.request({ method: 'GET', url: 'https://example.test/x?secret=1', endpoint: 'test' }, new AbortController().signal);
  };
  const respond = (status: number, body: string, headers: Record<string, string> = { 'content-type': 'application/json' }): FetchLike =>
    async () => new Response(body, { status, headers });
  const category = async (f: FetchLike, timeoutMs?: number) => {
    try { await run(f, timeoutMs); return 'ok'; } catch (e) { return (e as IngestError).category; }
  };

  test('JSON success returns data, hash and a sanitized URL', async () => {
    const r = await run(respond(200, '{"a":1}'));
    assert.deepEqual(r.json, { a: 1 });
    assert.equal(r.sanitizedUrl, 'https://example.test/x');
    assert.match(r.bodySha256, /^[0-9a-f]{64}$/);
  });
  test('status codes map to categories', async () => {
    assert.equal(await category(respond(429, '{}', { 'retry-after': '7' })), 'throttled');
    assert.equal(await category(respond(403, '{}')), 'blocked');
    assert.equal(await category(respond(503, '{}')), 'http_transient');
    assert.equal(await category(respond(400, '{"error":"bad"}')), 'http_permanent');
  });
  test('an HTML page is treated as a block, never parsed', async () => {
    assert.equal(await category(respond(200, '<html>captcha</html>', { 'content-type': 'text/html' })), 'blocked');
  });
  test('malformed JSON is invalid_payload', async () => {
    assert.equal(await category(respond(200, '{"a":')), 'invalid_payload');
  });
  test('no answer in time is a timeout', async () => {
    const hang: FetchLike = (_u, init) => new Promise((_r, reject) => {
      init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
    });
    assert.equal(await category(hang, 20), 'timeout');
  });
  test('Retry-After parsing', () => {
    assert.equal(parseRetryAfter('3'), 3000);
    assert.equal(parseRetryAfter(new Date(10_000).toUTCString(), 4_000), 6_000);
    assert.equal(parseRetryAfter(null), undefined);
  });
});

import assert from 'node:assert/strict';
import path from 'node:path';
import { describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { createWesternUnionAdapter, wuFixtureFile } from '../src/adapters/western-union/index.ts';
import { createWiseAdapter, wiseFixtureFile } from '../src/adapters/wise/index.ts';
import { corridorByCode } from '../src/config.ts';
import type { QuoteTask } from '../src/core/contracts.ts';
import { IngestError } from '../src/core/errors.ts';
import { createFixtureHttpClient } from '../src/core/fixture-http.ts';
import { runRemittanceJob, type RunConfig } from '../src/core/runner.ts';
import type { Db } from '../src/storage/db.ts';
import { createTestDb, type TestDb } from './helpers/pglite-db.ts';
import { createScriptedHttp } from './helpers/scripted-http.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const config: RunConfig = { maxAttempts: 3, baseDelayMs: 1, maxDelayMs: 2, requestDelayMs: 0, runDeadlineMs: 30_000 };
const usIn100: QuoteTask = { corridor: corridorByCode('US-IN'), amount: '100' };
const usMx100: QuoteTask = { corridor: corridorByCode('US-MX'), amount: '100' };
const fixedNow = () => new Date('2026-12-15T12:00:00Z');
const noSleep = async () => {};

const wiseFixtureRun = (db: Db, extra: { runId?: string; tasks?: QuoteTask[] } = {}) =>
  runRemittanceJob({
    db, adapter: createWiseAdapter(), tasks: extra.tasks ?? [usIn100],
    http: createFixtureHttpClient(path.join(here, 'fixtures/wise'), wiseFixtureFile),
    config, dataOrigin: 'fixture', codeVersion: 'test', runId: extra.runId, now: fixedNow, sleep: noSleep,
  });

async function count(db: TestDb, sql: string, params: unknown[] = []): Promise<number> {
  const r = await db.query<{ n: number }>(`SELECT count(*)::int AS n FROM (${sql}) t`, params);
  return r.rows[0]!.n;
}

describe('runner with PGlite', () => {
  test('a fixture run stores quotes, records rejections and labels everything as fixture', async () => {
    const db = await createTestDb();
    try {
      const s = await wiseFixtureRun(db);
      assert.equal(s.status, 'success');
      assert.equal(s.counters.quotesStored, 5); // 4 v3 rails + ACH
      assert.equal(s.counters.quotesRejected, 1); // disabled BALANCE
      assert.equal(s.counters.requestsMade, 3);

      const run = (await db.query<Record<string, unknown>>('SELECT * FROM ingestion_runs WHERE id = $1', [s.runId])).rows[0]!;
      assert.equal(run.status, 'success');
      assert.equal(run.data_origin, 'fixture');
      assert.equal(run.job_key, 'remittance:wise');
      assert.ok(run.finished_at);
      assert.equal(await count(db, "SELECT 1 FROM quote_observations WHERE data_origin <> 'fixture' OR source_ref NOT LIKE 'fixture://%'"), 0);
      assert.equal(await count(db, "SELECT 1 FROM ingestion_errors WHERE error_category = 'validation_rejected'"), 1);

      const wire = (await db.query<Record<string, string>>(
        `SELECT sender_total::text, recipient_amount::text, fee_amount::text, fee_discount::text, principal, rate::text, quality_status
           FROM quote_observations WHERE pay_in_code = 'BANK_TRANSFER'`,
      )).rows[0]!;
      assert.deepEqual(wire, {
        sender_total: '100.00000000', recipient_amount: '7910.23000000', fee_amount: '6.11000000',
        fee_discount: '0.00000000', principal: null, rate: '84.250000000000', quality_status: 'ok',
      });
    } finally {
      await db.close();
    }
  });

  test('retrying the same run ID inserts no duplicates', async () => {
    const db = await createTestDb();
    try {
      const first = await wiseFixtureRun(db);
      const again = await wiseFixtureRun(db, { runId: first.runId! });
      assert.equal(again.counters.quotesStored, 0);
      assert.equal(await count(db, 'SELECT 1 FROM quote_observations'), 5);
      assert.equal(await count(db, 'SELECT 1 FROM ingestion_runs'), 1);
    } finally {
      await db.close();
    }
  });

  test('two runs keep two sets of history', async () => {
    const db = await createTestDb();
    try {
      await wiseFixtureRun(db);
      await wiseFixtureRun(db);
      assert.equal(await count(db, 'SELECT 1 FROM ingestion_runs'), 2);
      assert.equal(await count(db, 'SELECT 1 FROM quote_observations'), 10);
      assert.equal(await count(db, 'SELECT DISTINCT request_key FROM quote_observations'), 1);
    } finally {
      await db.close();
    }
  });

  test('a route with no data fails that task; the run is partial and continues', async () => {
    const db = await createTestDb();
    try {
      const s = await wiseFixtureRun(db, { tasks: [usMx100, usIn100] }); // no US-MX fixture
      assert.equal(s.status, 'partial');
      assert.equal(s.errors[0]?.category, 'unsupported_route');
      assert.equal(s.counters.quotesStored, 5);
    } finally {
      await db.close();
    }
  });

  test('a block stops the provider for the rest of the run', async () => {
    const db = await createTestDb();
    try {
      const http = createScriptedHttp({ wise_v3: [{ error: new IngestError('blocked', 'wise_v3: HTTP 403') }] });
      const s = await runRemittanceJob({
        db, adapter: createWiseAdapter(), tasks: [usIn100, usMx100], http, config,
        dataOrigin: 'live', codeVersion: 'test', now: fixedNow, sleep: noSleep,
      });
      assert.equal(s.status, 'failed');
      assert.equal(http.calls.length, 1); // second task never sent
      const run = (await db.query<{ error_summary: string }>('SELECT error_summary FROM ingestion_runs')).rows[0]!;
      assert.match(run.error_summary, /stopped: blocked/);
    } finally {
      await db.close();
    }
  });

  test('throttling is retried, then succeeds', async () => {
    const db = await createTestDb();
    try {
      const fixtureHttp = createFixtureHttpClient(path.join(here, 'fixtures/western-union'), wuFixtureFile);
      const http = createScriptedHttp({
        wu_catalog: [
          { error: new IngestError('throttled', 'HTTP 429', { retryAfterMs: 1 }) },
          (req) => fixtureHttp.request(req, new AbortController().signal),
        ],
      });
      const s = await runRemittanceJob({
        db, adapter: createWesternUnionAdapter({ senderState: 'MA' }), tasks: [usIn100], http, config,
        dataOrigin: 'fixture', codeVersion: 'test', now: fixedNow, sleep: noSleep,
      });
      assert.equal(s.status, 'success');
      assert.equal(s.counters.requestsMade, 2);
      assert.equal(s.counters.quotesStored, 5);
    } finally {
      await db.close();
    }
  });

  test('a database failure rolls back the task and fails the run', async () => {
    const db = await createTestDb();
    try {
      const failing: Db = {
        ...db,
        query: db.query.bind(db),
        withAdvisoryLock: db.withAdvisoryLock.bind(db),
        close: db.close.bind(db),
        transaction: (fn) =>
          db.transaction(async (tx) => {
            let n = 0;
            return fn({
              query: async (sql, params) => {
                if (sql.includes('INSERT INTO quote_observations') && ++n === 3) throw new Error('disk full');
                return tx.query(sql, params);
              },
            });
          }),
      };
      const s = await wiseFixtureRun(failing);
      assert.equal(s.status, 'failed');
      assert.equal(s.errors[0]?.category, 'db_error');
      assert.equal(await count(db, 'SELECT 1 FROM quote_observations'), 0); // first 2 inserts rolled back
      assert.equal(await count(db, "SELECT 1 FROM ingestion_errors WHERE error_category = 'db_error'"), 1);
    } finally {
      await db.close();
    }
  });

  test('a second run while the lock is held does nothing', async () => {
    const db = await createTestDb();
    try {
      const busy: Db = { ...db, withAdvisoryLock: async () => ({ acquired: false }) };
      const s = await wiseFixtureRun(busy);
      assert.equal(s.status, 'skipped_locked');
      assert.equal(await count(db, 'SELECT 1 FROM ingestion_runs'), 0);
    } finally {
      await db.close();
    }
  });

  test('a run ID cannot be reused for another job', async () => {
    const db = await createTestDb();
    try {
      const s = await wiseFixtureRun(db);
      await assert.rejects(
        runRemittanceJob({
          db, adapter: createWesternUnionAdapter({ senderState: 'MA' }), tasks: [usIn100],
          http: createFixtureHttpClient(path.join(here, 'fixtures/western-union'), wuFixtureFile),
          config, dataOrigin: 'fixture', codeVersion: 'test', runId: s.runId!, sleep: noSleep,
        }),
        /refusing to reuse it/,
      );
    } finally {
      await db.close();
    }
  });
});

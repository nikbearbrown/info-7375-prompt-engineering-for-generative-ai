// PGlite (real PostgreSQL compiled to WASM, in-process) behind the same Db
// interface as production, so repository and runner tests need no server.

import { PGlite } from '@electric-sql/pglite';

import type { Db, LockResult, Queryable } from '../../src/storage/db.ts';
import { migrate } from '../../src/storage/migrate.ts';

export interface TestDb extends Db {
  pg: PGlite;
}

export async function createTestDb(options: { migrate?: boolean } = {}): Promise<TestDb> {
  const pg = await PGlite.create();
  let txQueue: Promise<unknown> = Promise.resolve();

  const db: TestDb = {
    pg,
    async query<T>(sql: string, params?: unknown[]) {
      // PGlite runs one statement list per exec; use exec for multi-statement SQL without params.
      if (!params?.length && sql.includes(';')) {
        const results = await pg.exec(sql);
        return { rows: (results.at(-1)?.rows ?? []) as T[] };
      }
      const res = await pg.query<T>(sql, params);
      return { rows: res.rows };
    },
    async transaction<T>(fn: (tx: Queryable) => Promise<T>): Promise<T> {
      const run = async () =>
        pg.transaction(async (t) => {
          const tx: Queryable = {
            async query<R>(sql: string, params?: unknown[]) {
              if (!params?.length && sql.includes(';')) {
                const results = await t.exec(sql);
                return { rows: (results.at(-1)?.rows ?? []) as R[] };
              }
              const res = await t.query<R>(sql, params);
              return { rows: res.rows };
            },
          };
          return fn(tx);
        }) as Promise<T>;
      const p = txQueue.then(run, run);
      txQueue = p.catch(() => {});
      return p;
    },
    async withAdvisoryLock<T>(key: string, fn: () => Promise<T>): Promise<LockResult<T>> {
      const res = await pg.query<{ ok: boolean }>('SELECT pg_try_advisory_lock(hashtext($1)) AS ok', [key]);
      if (!res.rows[0]?.ok) return { acquired: false };
      try {
        return { acquired: true, value: await fn() };
      } finally {
        await pg.query('SELECT pg_advisory_unlock(hashtext($1))', [key]);
      }
    },
    async close() {
      await pg.close();
    },
  };

  if (options.migrate !== false) await migrate(db);
  return db;
}

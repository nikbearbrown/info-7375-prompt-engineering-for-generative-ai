// Applies database/migrations/*.sql in name order. Each file runs in its own
// transaction and is recorded in schema_migrations with a checksum, so an
// applied file that is later edited is detected instead of silently skipped.

import { createHash } from 'node:crypto';
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import type { Db } from './db.ts';

export const MIGRATIONS_DIR = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  '../../../database/migrations',
);

export interface MigrateResult {
  applied: string[];
  skipped: string[];
}

export async function migrate(db: Db, dir: string = MIGRATIONS_DIR): Promise<MigrateResult> {
  await db.query(`
    CREATE TABLE IF NOT EXISTS schema_migrations (
      version     TEXT PRIMARY KEY,
      checksum    TEXT NOT NULL,
      applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
    )`);

  const files = (await readdir(dir)).filter((f) => /^\d{4}_.+\.sql$/.test(f)).sort();
  const done = new Map(
    (await db.query<{ version: string; checksum: string }>('SELECT version, checksum FROM schema_migrations'))
      .rows.map((r) => [r.version, r.checksum]),
  );

  const result: MigrateResult = { applied: [], skipped: [] };
  for (const file of files) {
    const sql = await readFile(path.join(dir, file), 'utf8');
    const checksum = createHash('sha256').update(sql).digest('hex');
    const previous = done.get(file);
    if (previous !== undefined) {
      if (previous !== checksum) {
        throw new Error(`Migration ${file} was changed after it was applied. Add a new migration instead.`);
      }
      result.skipped.push(file);
      continue;
    }
    await db.transaction(async (tx) => {
      await tx.query(sql);
      await tx.query('INSERT INTO schema_migrations (version, checksum) VALUES ($1, $2)', [file, checksum]);
    });
    result.applied.push(file);
  }
  return result;
}

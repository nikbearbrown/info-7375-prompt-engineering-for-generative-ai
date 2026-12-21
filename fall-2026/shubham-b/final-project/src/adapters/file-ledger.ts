/**
 * File-backed ledger: JSON Lines, append-only. One entry per line.
 *
 * Two runs, two processes, one file: every append takes an exclusive lock file (`<ledger>.lock`,
 * created with O_EXCL), reads the last `seq` while holding it, writes exactly one complete line,
 * fsyncs, and releases. So lines never interleave and `seq` is strictly increasing across runs.
 * Local filesystems only (O_EXCL is not reliable on some network filesystems).
 *
 * Strict on purpose: a line that does not parse or does not match the schema, or a file that does not
 * end in a newline (a torn write), makes the ledger refuse to read or append. The ledger is the agent's
 * memory of what a person refused; silently skipping a damaged line could forget a refusal.
 * The interface has no update and no delete, and this class has none either.
 */

import { closeSync, existsSync, fsyncSync, mkdirSync, openSync, readFileSync, statSync, unlinkSync, writeSync } from 'node:fs';
import { dirname } from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';
import { LedgerEntrySchema } from '../schemas';
import type { Clock, Ledger, LedgerEntry, NewLedgerEntry } from '../types';

export class LedgerCorruptError extends Error {
  override readonly name = 'LedgerCorruptError';
}

export interface FileLedgerOptions {
  readonly path: string;
  readonly clock: Clock;
  /** Give up waiting for the lock after this long. Default 10 s. */
  readonly lockTimeoutMs?: number;
  /** A lock older than this is assumed to belong to a crashed process and is taken over. Default 30 s. */
  readonly lockStaleMs?: number;
}

export class FileLedger implements Ledger {
  private readonly path: string;
  private readonly lockPath: string;
  private readonly clock: Clock;
  private readonly lockTimeoutMs: number;
  private readonly lockStaleMs: number;
  /** Serialises appends inside this process, so they queue instead of fighting over the lock file. */
  private queue: Promise<unknown> = Promise.resolve();

  constructor(o: FileLedgerOptions) {
    this.path = o.path;
    this.lockPath = `${o.path}.lock`;
    this.clock = o.clock;
    this.lockTimeoutMs = o.lockTimeoutMs ?? 10_000;
    this.lockStaleMs = o.lockStaleMs ?? 30_000;
    mkdirSync(dirname(this.path), { recursive: true });
  }

  append(entry: NewLedgerEntry): Promise<LedgerEntry> {
    const run = this.queue.then(() => this.appendLocked(entry));
    this.queue = run.catch(() => undefined);
    return run;
  }

  async readAll(): Promise<readonly LedgerEntry[]> {
    return this.readEntries();
  }

  private readEntries(): LedgerEntry[] {
    if (!existsSync(this.path)) return [];
    const text = readFileSync(this.path, 'utf8');
    if (text.length === 0) return [];
    if (!text.endsWith('\n')) throw new LedgerCorruptError('the ledger does not end in a newline (a torn write); repair it by hand');
    const entries: LedgerEntry[] = [];
    const lines = text.slice(0, -1).split('\n');
    lines.forEach((line, i) => {
      let json: unknown;
      try {
        json = JSON.parse(line);
      } catch {
        throw new LedgerCorruptError(`ledger line ${i + 1} is not JSON`);
      }
      const parsed = LedgerEntrySchema.safeParse(json);
      if (!parsed.success) throw new LedgerCorruptError(`ledger line ${i + 1} does not match the schema`);
      if (parsed.data.seq !== i) throw new LedgerCorruptError(`ledger line ${i + 1} has seq ${parsed.data.seq}, expected ${i}`);
      entries.push(parsed.data);
    });
    return entries;
  }

  private async appendLocked(entry: NewLedgerEntry): Promise<LedgerEntry> {
    const release = await this.acquire();
    try {
      const existing = this.readEntries();
      const full = LedgerEntrySchema.parse({
        ...entry,
        schemaVersion: 1,
        seq: existing.length,
        ts: this.clock.now().toISOString(),
      });
      const fd = openSync(this.path, 'a');
      try {
        writeSync(fd, JSON.stringify(full) + '\n');
        fsyncSync(fd);
      } finally {
        closeSync(fd);
      }
      return full;
    } finally {
      release();
    }
  }

  private async acquire(): Promise<() => void> {
    const deadline = Date.now() + this.lockTimeoutMs;
    for (;;) {
      try {
        const fd = openSync(this.lockPath, 'wx');
        writeSync(fd, `${process.pid}\n`);
        closeSync(fd);
        return () => {
          try {
            unlinkSync(this.lockPath);
          } catch {
            /* already gone */
          }
        };
      } catch (e) {
        if ((e as NodeJS.ErrnoException).code !== 'EEXIST') throw e;
        try {
          if (Date.now() - statSync(this.lockPath).mtimeMs > this.lockStaleMs) {
            unlinkSync(this.lockPath); // a crashed writer left it behind
            continue;
          }
        } catch {
          continue; // released between the two calls
        }
        if (Date.now() > deadline) throw new Error(`could not lock the ledger within ${this.lockTimeoutMs} ms`);
        await sleep(5 + Math.floor(Math.random() * 20));
      }
    }
  }
}

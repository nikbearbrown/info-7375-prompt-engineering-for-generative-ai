import { appendFileSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { FileLedger, LedgerCorruptError } from '../../src/adapters/file-ledger';
import { FakeClock } from '../support/fakes';
import { tempDir } from './helpers';

const entry = (n: number, runId = 'run_a') =>
  ({ type: 'gate_timeout', runId, proposalId: `p${n}` }) as const;

describe('FileLedger', () => {
  it('appends one JSON line per entry and reads them back in order', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    const l = new FileLedger({ path, clock: new FakeClock() });
    await l.append(entry(0));
    await l.append(entry(1));
    const all = await l.readAll();
    expect(all.map((e) => e.seq)).toEqual([0, 1]);
    expect(readFileSync(path, 'utf8').trim().split('\n')).toHaveLength(2);
  });

  it('two writers on one file never interleave and seq stays strictly increasing', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    const a = new FileLedger({ path, clock: new FakeClock() });
    const b = new FileLedger({ path, clock: new FakeClock() });
    await Promise.all(Array.from({ length: 40 }, (_, i) => (i % 2 === 0 ? a : b).append(entry(i, i % 2 === 0 ? 'run_a' : 'run_b'))));
    const all = await a.readAll();
    expect(all).toHaveLength(40);
    all.forEach((e, i) => expect(e.seq).toBe(i));
    // a run's own entries keep their order
    expect(all.filter((e) => e.runId === 'run_a').map((e) => (e as { proposalId: string }).proposalId)).toEqual(
      Array.from({ length: 20 }, (_, i) => `p${i * 2}`),
    );
  });

  it('takes over a stale lock left by a crashed writer', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    writeFileSync(`${path}.lock`, '99999\n');
    const l = new FileLedger({ path, clock: new FakeClock(), lockStaleMs: 0 });
    await expect(l.append(entry(0))).resolves.toMatchObject({ seq: 0 });
  });

  it('refuses a ledger with a damaged line instead of skipping it', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    const l = new FileLedger({ path, clock: new FakeClock() });
    await l.append(entry(0));
    appendFileSync(path, '{"not":"an entry"}\n');
    await expect(l.readAll()).rejects.toBeInstanceOf(LedgerCorruptError);
    await expect(l.append(entry(1))).rejects.toBeInstanceOf(LedgerCorruptError);
  });

  it('refuses a torn final line', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    const l = new FileLedger({ path, clock: new FakeClock() });
    await l.append(entry(0));
    appendFileSync(path, '{"schemaVersion":1,"seq":1');
    await expect(l.readAll()).rejects.toBeInstanceOf(LedgerCorruptError);
  });

  it('rejects an entry that does not match the schema and writes nothing', async () => {
    const path = join(tempDir('ledger'), 'ledger.jsonl');
    const l = new FileLedger({ path, clock: new FakeClock() });
    await expect(l.append({ type: 'gate_timeout', runId: '', proposalId: 'p' } as never)).rejects.toThrow();
    expect(await l.readAll()).toEqual([]);
  });

  it('has no way to update or delete', () => {
    const l = new FileLedger({ path: join(tempDir('ledger'), 'l.jsonl'), clock: new FakeClock() });
    for (const m of ['update', 'delete', 'remove', 'clear', 'truncate']) expect(m in l).toBe(false);
  });
});

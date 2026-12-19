// Shared test helpers. Drafted by Claude from the gate test list (review by Omkar pending).
import { mkdtempSync, readFileSync, readdirSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { Mailbox, ModelClient, Observation, RawToolCall } from '../src/contract.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

export function loadMailbox(rel: string): Mailbox {
  return JSON.parse(readFileSync(join(root, 'fixtures', rel), 'utf8')) as Mailbox;
}

/** A copy of the dev mailbox holding only the given message ids. */
export function devSubset(...ids: string[]): Mailbox {
  const mb = loadMailbox('dev/mailbox.json');
  return { ...mb, messages: mb.messages.filter((m) => ids.includes(m.id)) };
}

export function tmp(): { dir: string; outbox: string; runDir: string; statePath: string } {
  const dir = mkdtempSync(join(tmpdir(), 'inbox-agent-'));
  return {
    dir,
    outbox: join(dir, 'outbox'),
    runDir: join(dir, 'runs', 'r1'),
    statePath: join(dir, 'state', 'state.json'),
  };
}

export function outboxFiles(outbox: string): string[] {
  return existsSync(outbox) ? readdirSync(outbox) : [];
}

/** A model that returns the given calls in order, then repeats the last one. */
export function fakeModel(calls: RawToolCall[]): ModelClient & { seen: Observation[] } {
  const seen: Observation[] = [];
  let i = 0;
  return {
    seen,
    decide(obs: Observation): RawToolCall {
      seen.push(obs);
      const call = calls[Math.min(i, calls.length - 1)]!;
      i += 1;
      return call;
    },
  };
}

export const T0 = new Date('2026-12-18T12:00:00-05:00');
export const hoursLater = (h: number) => new Date(T0.getTime() + h * 3_600_000);

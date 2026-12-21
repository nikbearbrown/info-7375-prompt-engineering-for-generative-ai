// JSON state file: processed IDs, pending drafts, approvals, flags, quarantine, sent IDs.
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import type { AgentState, Mailbox } from './contract.js';

export class StaleStateError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'StaleStateError';
  }
}

export function fixturesHash(mailbox: Mailbox): string {
  return createHash('sha256').update(JSON.stringify(mailbox)).digest('hex');
}

export function newState(mailbox: Mailbox): AgentState {
  return {
    version: 1,
    fixturesHash: fixturesHash(mailbox),
    allowedDomains: [...mailbox.allowedDomains],
    processed: {},
    flags: {},
    pending: [],
    sentIds: [],
    quarantined: [],
    runs: 0,
  };
}

/** Write to a temp file and rename, so a crash never leaves a half-written state file. */
export function saveState(path: string, state: AgentState): void {
  mkdirSync(dirname(path), { recursive: true });
  const tmp = `${path}.tmp`;
  writeFileSync(tmp, JSON.stringify(state, null, 2) + '\n');
  renameSync(tmp, path);
}

/** End-to-end check: a state file missing its main fields is damaged, not "a changed mailbox". */
export function assertStateShape(x: unknown): asserts x is AgentState {
  const s = x as Partial<AgentState> | null;
  const ok =
    typeof s === 'object' &&
    s !== null &&
    typeof s.fixturesHash === 'string' &&
    Array.isArray(s.pending) &&
    Array.isArray(s.sentIds) &&
    Array.isArray(s.quarantined) &&
    typeof s.processed === 'object' &&
    s.processed !== null &&
    typeof s.flags === 'object' &&
    s.flags !== null &&
    Array.isArray(s.allowedDomains) &&
    s.pending.every(
      (p) =>
        typeof p === 'object' &&
        p !== null &&
        typeof p.id === 'string' &&
        typeof p.messageId === 'string' &&
        typeof p.status === 'string' &&
        typeof p.payload === 'object' &&
        p.payload !== null &&
        typeof p.payload.messageId === 'string' &&
        Array.isArray(p.payload.to) &&
        p.payload.to.every((a) => typeof a === 'string') &&
        Array.isArray(p.payload.cc) &&
        p.payload.cc.every((a) => typeof a === 'string') &&
        typeof p.payload.subject === 'string' &&
        typeof p.payload.body === 'string',
    );
  if (!ok) throw new Error('state file is damaged (missing or wrong fields)');
}

/** Refuses to resume if the mailbox changed since the state was written (pre-mortem row 8). */
export function loadState(path: string, mailbox: Mailbox): AgentState {
  const state: unknown = JSON.parse(readFileSync(path, 'utf8'));
  assertStateShape(state);
  if (state.fixturesHash !== fixturesHash(mailbox)) {
    throw new StaleStateError(
      'The mailbox changed since this state was written. Refusing to resume; wipe with: rm -rf state outbox runs',
    );
  }
  return state;
}

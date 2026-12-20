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

/** Refuses to resume if the mailbox changed since the state was written (pre-mortem row 8). */
export function loadState(path: string, mailbox: Mailbox): AgentState {
  const state = JSON.parse(readFileSync(path, 'utf8')) as AgentState;
  if (state.fixturesHash !== fixturesHash(mailbox)) {
    throw new StaleStateError(
      'The mailbox changed since this state was written. Refusing to resume; wipe with: rm -rf state outbox runs',
    );
  }
  return state;
}

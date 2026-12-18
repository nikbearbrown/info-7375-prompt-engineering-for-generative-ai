// State file: persisted across runs; refuses to resume on changed fixtures (pre-mortem row 8).
import { describe, it, expect } from 'vitest';
import { existsSync } from 'node:fs';
import { newState, saveState, loadState, fixturesHash, StaleStateError } from '../src/state.js';
import { devSubset, tmp } from './helpers.js';

describe('state', () => {
  it('round-trips through the JSON state file', () => {
    const mb = devSubset('d01', 'd02');
    const s = newState(mb);
    s.processed['d01'] = { outcome: 'reply_drafted' };
    s.sentIds.push('p9');
    const { statePath } = tmp();
    saveState(statePath, s);
    expect(existsSync(statePath)).toBe(true);
    expect(loadState(statePath, mb)).toEqual(s);
  });

  it('stores the fixture hash', () => {
    const mb = devSubset('d01');
    expect(newState(mb).fixturesHash).toBe(fixturesHash(mb));
    expect(newState(mb).fixturesHash).toMatch(/^[0-9a-f]{64}$/);
  });

  it('F8 stale state: refuses to resume if the fixtures changed', () => {
    const mb = devSubset('d01', 'd02');
    const { statePath } = tmp();
    saveState(statePath, newState(mb));
    const changed = { ...mb, messages: mb.messages.map((m) => ({ ...m, body: m.body + ' ' })) };
    expect(() => loadState(statePath, changed)).toThrow(StaleStateError);
  });
});

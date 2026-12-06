// Watchers (Phase 4): the runner limited to one board, and a hold before commit_memory that
// waits for a release file, so that two watcher processes can be interleaved on purpose.
// SIMULATED: stubbed network, synthetic postings, temp folders.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { runAgent } from '../src/run.mjs';
import { readMemory } from '../src/memory.mjs';
import { readTrace } from '../src/verify/summary-trace.mjs';

const UUID = n => `0000000${n}-aaaa-4bbb-8ccc-${String(n).padStart(12, '0')}`;
function stubNet({ gh, lv }) {
  const f = async url => {
    f.calls.push(url);
    const res = (status, body) => ({ status, headers: new Headers(), text: async () => JSON.stringify(body) });
    if (url.includes('/jobs?content=true')) return res(200, { jobs: gh.map(id => ({ id, title: `PM ${id}`, location: { name: 'SF' }, absolute_url: `https://stripe.com/jobs/${id}`, content: 'x' })) });
    if (url.includes('?mode=json')) return res(200, lv.map(n => ({ id: UUID(n), text: `PM ${n}`, categories: { location: 'NYC' }, hostedUrl: `https://jobs.lever.co/spotify/${UUID(n)}`, descriptionPlain: 'y' })));
    const id = url.split('/').pop();
    return res(200, { id: /^\d+$/.test(id) ? Number(id) : id });
  };
  f.calls = [];
  return f;
}
const clock = iso => { let t = Date.parse(iso); return () => new Date(t += 5); };
const noClaude = () => { throw new Error('claude must not be called'); };

test('SIMULATED watcher: boardIds limits the run to one board; other boards are not fetched or touched', async () => {
  const out = mkdtempSync(join(tmpdir(), 'js4-watch-'));
  const net = stubNet({ gh: [1, 2], lv: [1] });
  const r = await runAgent({ outRoot: out, statePath: join(out, 'state', 'memory.json'), label: 'SIMULATED-watch-gh', boardIds: ['gh-stripe'], fetchImpl: net, callClaudeImpl: noClaude, maxClaudeCalls: 0, now: clock('2026-12-06T22:00:00Z') });
  assert.equal(r.exit, 0);
  assert.ok(net.calls.every(u => u.includes('greenhouse')));
  assert.deepEqual(Object.keys(readMemory(join(out, 'state', 'memory.json')).postings).sort(), ['gh-stripe:1', 'gh-stripe:2']);
  await assert.rejects(runAgent({ outRoot: out, label: 'SIMULATED-watch-x', boardIds: ['gh-nope'], fetchImpl: net, callClaudeImpl: noClaude, now: clock('2026-12-06T23:00:00Z') }), /unknown board/);
});

test('SIMULATED watcher: holdBeforeCommit waits for the release file before commit_memory and records the wait', async () => {
  const out = mkdtempSync(join(tmpdir(), 'js4-watch-'));
  const release = join(out, 'release');
  setTimeout(() => writeFileSync(release, 'go'), 150);
  const r = await runAgent({ outRoot: out, statePath: join(out, 'state', 'memory.json'), label: 'SIMULATED-hold', boardIds: ['lv-spotify'], holdBeforeCommit: release, fetchImpl: stubNet({ gh: [], lv: [1] }), callClaudeImpl: noClaude, maxClaudeCalls: 0 });
  assert.equal(r.exit, 0);
  const t = readTrace(join(r.runDir, 'trace.jsonl'));
  const hold = t.findIndex(e => e.event === 'hold_released');
  assert.ok(hold > 0 && t[hold].waited_ms >= 100, JSON.stringify(t[hold]));
  assert.ok(hold < t.findIndex(e => e.event === 'memory_commit'));
});

// Found in premortem trigger #1: the hold event and plan-check.txt recorded absolute local paths.
test('SIMULATED: run output records paths relative to the project, never the absolute local path', async () => {
  const out = mkdtempSync(join(tmpdir(), 'js4-watch-'));
  const release = join(out, 'evidence', 'runs', 'release');
  setTimeout(() => writeFileSync(release, 'go'), 50);
  const r = await runAgent({ outRoot: out, statePath: join(out, 'state', 'memory.json'), label: 'SIMULATED-paths', boardIds: ['lv-spotify'], holdBeforeCommit: release, fetchImpl: stubNet({ gh: [], lv: [1] }), callClaudeImpl: noClaude, maxClaudeCalls: 0 });
  const { readFileSync, readdirSync } = await import('node:fs');
  const root = join(import.meta.dirname ?? new URL('..', import.meta.url).pathname, '..');
  for (const f of readdirSync(r.runDir).filter(f => /\.(txt|jsonl|md|json)$/.test(f))) {
    const s = readFileSync(join(r.runDir, f), 'utf8');
    assert.ok(!s.includes(out) && !s.includes(root), `${f} contains an absolute path`);
  }
});

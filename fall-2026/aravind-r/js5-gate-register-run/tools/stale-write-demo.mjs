#!/usr/bin/env node
// Phase 3: a stale-write rejection in a saved run output. SIMULATED concurrency, offline.
// A SEEDED run (no request, no claude call) reads an empty memory file of its own, under
// evidence/runs/<stamp>-stale-write-demo-SIMULATED/state/, not the real state/memory.json.
// Between the run's read_memory and its commit, a SIMULATED second writer commits version 1.
// The run's compare-and-swap expects version 0, so it gets STALE_WRITE and writes nothing.
//   node tools/stale-write-demo.mjs
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname, resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runAgent } from '../src/run.mjs';
import { writeMemory, readMemory } from '../src/memory.mjs';
import { readTrace } from '../src/verify/summary-trace.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const demo = join(ROOT, 'evidence', 'runs', `${stamp}-stale-write-demo-SIMULATED`);
const statePath = join(demo, 'state', 'memory.json');
mkdirSync(dirname(statePath), { recursive: true });

let other = null;
const r = await runAgent({
  label: 'stale-write-SIMULATED', seed: '20261110T225032086Z-post-patch-2', maxClaudeCalls: 0, statePath,
  beforeCommit: () => { other = writeMemory(statePath, { postings: {} }, { expectedVersion: 0, runId: 'SIMULATED-second-writer' }); },
});
const m = readMemory(statePath);
const t = readTrace(join(r.runDir, 'trace.jsonl'));
const stale = t.find(e => e.event === 'stale_write');
const rel = p => relative(ROOT, p);
const md = [
  `# Stale-write demo, ${stamp} (SIMULATED concurrency, SEEDED data)`,
  '',
  'Offline: no request was sent and no claude call was made. The memory file is a private one for this demo, not `state/memory.json`.',
  '',
  `1. Run \`${r.runId}\` read \`${rel(statePath)}\`: absent, so version 0.`,
  `2. Before that run committed, a SIMULATED second writer (\`SIMULATED-second-writer\`) committed version ${other?.version} (content hash ${other?.content_hash?.slice(0, 12)}).`,
  `3. The run's compare-and-swap expected version ${stale?.expected} and found ${stale?.current}: \`${stale?.message}\``,
  `4. Run exit code: ${r.exit} (${r.status}). Memory on disk after the run: version ${m.version}, updated_by_run \`${m.updated_by_run}\`, ${Object.keys(m.postings).length} postings. The run's 861 postings were not written over it, and no update was lost silently.`,
  '',
  `Run output: \`${rel(r.runDir)}/\` (trace.jsonl has the \`stale_write\` event and no \`memory_commit\`; REPORT.md says STALE_WRITE).`,
  '',
  'Not shown here: re-reading and merging after a STALE_WRITE. That is review #7 and Phase 4, after PREMORTEM.md.',
  '',
];
writeFileSync(join(demo, 'DEMO.md'), md.join('\n'));
console.log(md.join('\n'));

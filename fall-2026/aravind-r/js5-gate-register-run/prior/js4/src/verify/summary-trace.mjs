#!/usr/bin/env node
// verify_summary (plan.json step 12). Recomputes every number in a run summary from the trace
// events alone and lists each difference as {field, trace, summary}. It does not import the
// module that wrote the summary, and it never reads a count field from the trace: listed is
// the number of ids in successful listing events, and so on.
//   node src/verify/summary-trace.mjs --summary <summary.json> --trace <trace.jsonl>
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

export function readTrace(path) {
  return readFileSync(path, 'utf8').split('\n').filter(l => l.trim()).map(l => JSON.parse(l));
}

export function recompute(events) {
  const of = k => events.filter(e => e.event === k);
  const commits = of('memory_commit');
  return {
    counts: {
      listed: of('listing').filter(e => e.ok === true).reduce((n, e) => n + (Array.isArray(e.ids) ? e.ids.length : 0), 0),
      added: of('diff').reduce((n, e) => n + (e.added?.length ?? 0), 0),
      removed: of('diff').reduce((n, e) => n + (e.removed?.length ?? 0), 0),
      live_checked: of('liveness').length,
      gone: of('liveness').filter(e => e.status === 'gone').length,
      claims_total: of('claim_verdict').length,
      claims_supported: of('claim_verdict').filter(e => e.verdict === 'supported').length,
    },
    memory_version: commits.length ? commits[commits.length - 1].version_after : null,
  };
}

export function checkSummaryAgainstTrace(summary, events) {
  const want = recompute(events);
  const mismatches = [];
  for (const [k, v] of Object.entries(want.counts)) {
    const got = summary?.counts?.[k];
    if (got !== v) mismatches.push({ field: `counts.${k}`, trace: v, summary: got ?? null });
  }
  if ((summary?.memory_version ?? null) !== want.memory_version) mismatches.push({ field: 'memory_version', trace: want.memory_version, summary: summary?.memory_version ?? null });
  return { ok: mismatches.length === 0, mismatches, recomputed: want };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const { values } = parseArgs({ options: { summary: { type: 'string' }, trace: { type: 'string' } } });
  const r = checkSummaryAgainstTrace(JSON.parse(readFileSync(values.summary, 'utf8')), readTrace(values.trace));
  console.log(JSON.stringify(r, null, 2));
  process.exit(r.ok ? 0 : 1);
}

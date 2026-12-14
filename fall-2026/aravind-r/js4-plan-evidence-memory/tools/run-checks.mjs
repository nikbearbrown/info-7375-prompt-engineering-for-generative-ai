#!/usr/bin/env node
// Phase 2 check run (offline: no network, no claude). Runs the source checks on:
//   1. the 7 real JS3 Claude replies (2026-11-25): every quote, verbatim against the SEEDED raw
//   2. CONSTRUCTED / PLANTED / FALSE-FRIEND claims about real SEEDED postings (test/fixtures/phase2-claims.json)
//   3. the PLANTED summary-vs-trace fixture (42 in the trace, 99 in the summary)
// Writes evidence/runs/<stamp>-phase2-checks-SEEDED-PLANTED/{*.json, CHECKS.md}.
//   node tools/run-checks.mjs
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { rawItem, sourceText } from '../src/verify/source.mjs';
import { groundQuote } from '../src/verify/quote.mjs';
import { verifyClaims } from '../src/verify/claims.mjs';
import { checkSummaryAgainstTrace, readTrace } from '../src/verify/summary-trace.mjs';
import { checkEdge } from '../src/edges.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const rel = p => p.replace(ROOT + '/', '');
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const OUT = join(ROOT, 'evidence', 'runs', `${stamp}-phase2-checks-SEEDED-PLANTED`);
mkdirSync(OUT, { recursive: true });
const manifest = JSON.parse(readFileSync(join(ROOT, 'data', 'seed', 'SEED-MANIFEST.json'), 'utf8'));
const raw = {};
for (const f of manifest.raw) {
  const buf = readFileSync(join(ROOT, f.path));
  const sha = createHash('sha256').update(buf).digest('hex');
  if (sha !== f.sha256) throw new Error(`${f.path}: sha256 ${sha} != SEED-MANIFEST ${f.sha256}`);
  raw[f.board] = { system: f.system, body: JSON.parse(buf.toString('utf8')), path: f.path, sha256: sha };
}
const md = [`# Phase 2 check run, ${stamp}`, '', 'Offline: no request sent, no claude call. Source = SEEDED raw responses of 2026-11-10 (data/seed/, sha256 verified against SEED-MANIFEST.json).', ''];

// 1. Real JS3 Claude quotes, re-grounded with the JS4 checker
const dir = join(ROOT, 'data', 'seed', 'js3-claude-replies');
const rows = [];
for (const f of readdirSync(dir).filter(x => x.endsWith('.json')).sort()) {
  const rec = JSON.parse(readFileSync(join(dir, f), 'utf8'));
  const [board, id] = rec.posting.split(':');
  if (!raw[board]) { rows.push({ reply: f, posting: rec.posting, claim_no: null, quote: null, found_verbatim: null, note: `board ${board} is not in the JS4 seed (only gh-stripe and lv-spotify were copied); not checked` }); continue; }
  const item = rawItem(raw[board].body, raw[board].system, id);
  const text = item ? sourceText(raw[board].system, item) : '';
  for (const [i, c] of (JSON.parse(rec.reply_text).claims ?? []).entries()) {
    const g = c.quote ? groundQuote(c.quote, text) : { found: null, offset: null };
    rows.push({ reply: f, posting: rec.posting, claim_no: i + 1, kind: c.kind, quote: c.quote ?? null, found_verbatim: g.found, offset: g.offset, model: rec.model_reported_by_user, date_obtained: rec.date_obtained });
  }
}
writeFileSync(join(OUT, 'quote-grounding-SEEDED-js3-claude-quotes.json'), JSON.stringify({ check: 'quote-grounding (verbatim span only)', source: 'SEEDED raw', generator: 'real Claude replies from JS3, claude.ai web, 2026-11-25', rows }, null, 2) + '\n');
const notSeeded = rows.filter(r => r.note);
const checked = rows.filter(r => !r.note && r.quote);
const noQuote = rows.filter(r => !r.note && !r.quote);
const found = checked.filter(r => r.found_verbatim).length;
md.push('## 1. quote-grounding on 7 real JS3 Claude replies', '', `${checked.length} quotes from ${new Set(checked.map(r => r.reply)).size} replies (model as shown in claude.ai: ${checked[0]?.model}; obtained ${checked[0]?.date_obtained}). Found verbatim in the raw source by the JS4 checker: **${found} of ${checked.length}**.`, '');
for (const r of notSeeded) md.push(`- NOT CHECKED: ${r.reply} (${r.posting}): ${r.note}`);
md.push(`- ${noQuote.length} claims carried no quote (kinds: ${[...new Set(noQuote.map(r => r.kind))].join(', ')}); there is nothing to ground, so they are not counted.`);
for (const r of checked.filter(r => !r.found_verbatim)) md.push(`- NOT FOUND: ${r.posting} claim ${r.claim_no}: ${JSON.stringify((r.quote ?? '').slice(0, 140))}`);
md.push('');

// 2. Claims on real postings
const fx = JSON.parse(readFileSync(join(ROOT, 'test', 'fixtures', 'phase2-claims.json'), 'utf8'));
const verdicts = verifyClaims(fx.claims, { raw });
const edge = checkEdge('E_verdicts', { claims: fx.claims, verdicts });
const joined = fx.claims.map((c, i) => ({ ...c, verdict: verdicts[i].verdict, check: verdicts[i].check, detail: verdicts[i].detail, as_expected: verdicts[i].verdict === c.expect }));
writeFileSync(join(OUT, 'claims-SEEDED-CONSTRUCTED-PLANTED.json'), JSON.stringify({ label: fx._label, edge_E_verdicts: edge, results: joined }, null, 2) + '\n');
md.push('## 2. Claims about real SEEDED postings (CONSTRUCTED / PLANTED / FALSE-FRIEND)', '', '| id | label | type | expected | verdict | check | detail |', '|---|---|---|---|---|---|---|');
for (const r of joined) md.push(`| ${r.claim_id} | ${r.label} | ${r.type} | ${r.expect} | **${r.verdict}**${r.as_expected ? '' : ' (UNEXPECTED)'} | ${r.check} | ${String(r.detail).replace(/\|/g, '\\|').slice(0, 160)} |`);
md.push('', `E_verdicts on these verdicts: ${edge.ok ? 'pass' : `FAIL ${edge.failures.join('; ')}`}. As expected: ${joined.filter(r => r.as_expected).length} of ${joined.length}.`, '');

// 3. PLANTED summary-vs-trace
const P = join(ROOT, 'test', 'fixtures', 'PLANTED-summary-99-vs-trace-42');
const s = checkSummaryAgainstTrace(JSON.parse(readFileSync(join(P, 'summary.json'), 'utf8')), readTrace(join(P, 'trace.jsonl')));
writeFileSync(join(OUT, 'summary-vs-trace-PLANTED-42-vs-99.json'), JSON.stringify({ fixture: rel(P), ...s }, null, 2) + '\n');
md.push('## 3. summary-vs-trace on the PLANTED fixture', '', `Fixture ${rel(P)}: the trace lists 42 postings; the summary claims 99.`, '', `Result: ok = ${s.ok}; mismatches = ${JSON.stringify(s.mismatches)}`, '');
md.push('## Not run here', '', 'Liveness needs live requests to the single-posting endpoints. Per PLAN.md, no live request is sent before preflight prints runnable: YES, so the liveness check runs in the Phase 3 live run.', '');
writeFileSync(join(OUT, 'CHECKS.md'), md.join('\n'));
console.log(rel(OUT));
console.log(md.join('\n'));

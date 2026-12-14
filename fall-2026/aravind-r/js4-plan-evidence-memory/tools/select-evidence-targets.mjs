#!/usr/bin/env node
// Day 3b target selection (PLAN.md Revision 3). Deterministic; committed before the run.
// Reads the SAVED raw responses of one run (default: day 3), decodes each posting with the checks'
// own decoder (src/verify/source.mjs), and selects:
//   pay:       text matching PAY_RE (a currency symbol followed by a number, or salary/compensation
//              range wording)
//   work-auth: text matching WORK_AUTH from src/verify/quote.mjs (the quote check's own pattern),
//              not widened
// Order: board in config/boards.json order, then id (Greenhouse numeric, Lever string order).
// Take the first 3 pay postings, then the first 3 work-auth postings not already taken; max 6.
//   node tools/select-evidence-targets.mjs <run id> <out dir>
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { rawItem, sourceText } from '../src/verify/source.mjs';
import { WORK_AUTH } from '../src/verify/quote.mjs';

export const PAY_RE = /[$£€]\s?\d|\b(?:salary|compensation)\b[^.]{0,60}\brange\b|\brange\b[^.]{0,40}\b(?:salary|compensation)\b/i;
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const [run, outDir] = process.argv.slice(2);
if (!run || !outDir) { console.error('usage: node tools/select-evidence-targets.mjs <run id> <out dir>'); process.exit(2); }
const boards = JSON.parse(readFileSync(join(ROOT, 'config', 'boards.json'), 'utf8'));
const sentences = t => t.split(/(?<=[.!?])\s+/);
const rows = [];
for (const b of boards) {
  const body = JSON.parse(readFileSync(join(ROOT, 'evidence', 'runs', run, 'raw', `${b.id}.json`), 'utf8'));
  const items = b.system === 'greenhouse' ? body.jobs : body;
  const ids = items.map(x => String(x.id)).sort((x, y) => (b.system === 'greenhouse' ? Number(x) - Number(y) : x < y ? -1 : x > y ? 1 : 0));
  for (const id of ids) {
    const item = rawItem(body, b.system, id);
    const t = sourceText(b.system, item);
    const pay = sentences(t).filter(s => PAY_RE.test(s));
    const auth = sentences(t).filter(s => WORK_AUTH.test(s));
    if (pay.length || auth.length) rows.push({ board: b.id, id, title: b.system === 'greenhouse' ? item.title : item.text, pay_sentences: pay, work_auth_sentences: auth });
  }
}
const payRows = rows.filter(r => r.pay_sentences.length);
const authRows = rows.filter(r => r.work_auth_sentences.length);
const pick = [...payRows.slice(0, 3).map(r => ({ ...r, selected_for: 'pay' }))];
for (const r of authRows) { if (pick.filter(p => p.selected_for === 'work-auth').length >= 3) break; if (!pick.some(p => p.board === r.board && p.id === r.id)) pick.push({ ...r, selected_for: 'work-auth' }); }
mkdirSync(outDir, { recursive: true });
const scan = { source_run: run, decoder: 'src/verify/source.mjs sourceText', pay_pattern: String(PAY_RE), work_auth_pattern: String(WORK_AUTH), scanned: Object.fromEntries(boards.map(b => [b.id, null])), counts: { pay: payRows.length, work_auth: authRows.length, by_board: Object.fromEntries(boards.map(b => [b.id, { pay: payRows.filter(r => r.board === b.id).length, work_auth: authRows.filter(r => r.board === b.id).length }])) }, matches: rows };
for (const b of boards) { const body = JSON.parse(readFileSync(join(ROOT, 'evidence', 'runs', run, 'raw', `${b.id}.json`), 'utf8')); scan.scanned[b.id] = (b.system === 'greenhouse' ? body.jobs : body).length; }
writeFileSync(join(outDir, 'scan.json'), JSON.stringify(scan, null, 2) + '\n');
writeFileSync(join(outDir, 'targets.json'), JSON.stringify({ source_run: run, rule: 'first 3 pay matches, then first 3 work-auth matches not already taken; board order from config/boards.json, then id order', targets: pick.map(({ board, id, title, selected_for }) => ({ board, id, title, selected_for })) }, null, 2) + '\n');
console.log(JSON.stringify(scan.counts), '\n', pick.map(p => `${p.selected_for}\t${p.board}:${p.id}\t${p.title}`).join('\n'));

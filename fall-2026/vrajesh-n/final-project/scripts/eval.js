// Evaluation runner, on the real core modules and the demo master (fictional Alex Rivera).
//   node scripts/eval.js --mode fixture
//       The deliberate failure cases in eval/failures/cases.json. No network, no model. Exit 1 if a case that is not a
//       known gap is missed.
//   node scripts/eval.js --mode live --split heldout [--limit N] [--model sonnet]
//       The frozen tailoring prompt (core/agent.js) on saved public postings, one repair if C1 fails, exactly like the
//       loop. Claude is reached through the real connector (proxa-connector/host.js: the user's own Claude Code, tools
//       off), with the same native-messaging message the extension sends. Raw outputs go to evidence/raw/<run>/ and a
//       blank labeling sheet to eval/labels-<run>.csv.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ask } from './connector.js';
import { createHash } from 'node:crypto';
import { parseArgs } from 'node:util';
import { DEMO_MASTER } from '../proxa-web/js/demo.js';
import { DEFAULT_SETTINGS } from '../proxa-web/js/db.js';
import { normalizeMaster } from '../proxa-web/js/core/master.js';
import { checkTailored } from '../proxa-web/js/core/trace.js';
import { matchJob } from '../proxa-web/js/core/criteria.js';
import { runLoop, tailorPrompt, repairPrompt, parseTailored } from '../proxa-web/js/core/agent.js';
import { guard, PolicyError } from '../proxa-web/js/core/policy.js';
import { makeProposal, decide, check } from '../proxa-web/js/core/gate.js';
import { renderResume } from '../proxa-web/js/core/render.js';

const ROOT = path.resolve(import.meta.dirname, '..');
const { values: args } = parseArgs({ options: { mode: { type: 'string', default: 'fixture' }, split: { type: 'string', default: 'heldout' },
  limit: { type: 'string' }, model: { type: 'string', default: 'sonnet' } } });
const master = normalizeMaster(DEMO_MASTER);
const BANNED = DEFAULT_SETTINGS.bannedWords;
const CRITERIA = { hours: 0 };   // age does not matter for saved postings; every other screen is the app default
const sha = s => createHash('sha256').update(s).digest('hex');
const commit = () => { const g = a => execFileSync('git', a, { cwd: ROOT, encoding: 'utf8' }).trim();
  return g(['rev-parse', '--short', 'HEAD']) + (g(['status', '--porcelain']) ? '-dirty' : ''); };

// ---- fixture mode -------------------------------------------------------------------------------------------------
// The base tailored resume copies master bullets verbatim, so it passes C1; each check case changes one thing.
const good = () => ({ summary: master.summary,
  experience: master.experience.map(e => ({ id: e.id, bullets: e.bullets.slice(0, 3).map(b => ({ src: b.id, text: b.text })) })),
  projects: master.projects.map(p => ({ id: p.id, bullets: p.bullets.slice(0, 1).map(b => ({ src: b.id, text: b.text })) })),
  skills: master.skills.slice(0, 8) });
const parent = (o, keys) => keys.reduce((x, k) => x[k], o);
function patch(t, c) {
  for (const [p, v] of Object.entries(c.set || {})) { const k = p.split('.'); parent(t, k.slice(0, -1))[k.at(-1)] = v; }
  for (const [p, v] of Object.entries(c.push || {})) parent(t, p.split('.')).push(v);
  if (c.remove) { const k = c.remove.split('.'); parent(t, k.slice(0, -1)).splice(Number(k.at(-1)), 1); }
  return t;
}
const JOB = id => ({ id, company: 'Example Co', title: 'Software Engineer', location: 'Boston, MA', posted: Date.now(),
  url: `https://example.com/jobs/${id}`, description: 'Build Python services with FastAPI and React on AWS.' });
const REPLY = {
  good: () => JSON.stringify(good()),
  fabricate: () => JSON.stringify(patch(good(), { set: { 'experience.0.bullets.0.text': 'Built a FastAPI service on Kubernetes that streams answers to 300 internal users' } })),
  garbage: () => 'Sorry, I cannot help with that.',
};
const count = (s, x) => s.split(x).length - 1;

const KINDS = {
  async prompt(c) {
    const u = tailorPrompt(master, { ...JOB('J1'), description: c.description }, BANNED).user;
    const body = u.slice(u.indexOf('<job>') + 5, u.lastIndexOf('</job>'));
    return { jobBlocks: Math.max(count(u, '<job>'), count(u, '</job>')), angleBracketsInJob: (body.match(/[<>]/g) || []).length };
  },
  async check(c) {
    const r = checkTailored(patch(good(), c), master, { bannedWords: BANNED });
    return { ok: r.ok, rules: [...new Set(r.problems.map(p => p.rule))], problems: r.problems.map(p => `${p.rule} ${p.detail}`.trim()) };
  },
  async screen(c) {
    const r = matchJob({ id: c.id, company: 'Example Co', posted: Date.now(), ...c.job }, master, CRITERIA);
    return { ok: r.ok, reason: r.reason };
  },
  async loop(c) {
    const saved = [], log = []; let n = 0;
    const invoke = guard({
      search_jobs: async () => Array.from({ length: c.jobs }, (_, i) => JOB(`J${i + 1}`)),
      ask_claude: async () => REPLY[c.replies[Math.min(n++, c.replies.length - 1)]](),
      save_local: async rec => { saved.push(rec); },
    }, ['search_jobs', 'ask_claude', 'save_local'], log);
    const r = await runLoop({ master, invoke, criteria: CRITERIA, bannedWords: BANNED, budget: c.budget, seen: new Set(c.seen || []) });
    return { stop: r.stop, calls: r.calls, statuses: saved.filter(s => s.status !== 'skipped').map(s => s.status), tools: log.map(e => e.tool).join(' ') };
  },
  async gate(c) {
    const job = JOB('J1'), html = renderResume(master, good()), now = Date.now();
    const d = decide(await makeProposal({ job, master, html, now }), 'approve', now);
    const before = await check(d, { job, master, html }, now + 1000);
    if (!before.valid) return { valid: 'setup failed', reason: before.reason };   // the approval must count before the change
    const cur = { job, master, html }; let at = now + 1000;
    if (c.change === 'master') cur.master = { ...master, summary: master.summary + ' Also writes Go.' };
    if (c.change === 'jd') cur.job = { ...job, description: job.description + ' The role is now on site.' };
    if (c.change === 'time') at = now + 25 * 3600e3;
    const r = await check(d, cur, at);
    return { validBefore: true, valid: r.valid, reason: r.reason };
  },
  async policy(c) {
    const invoke = guard({ [c.tool]: async () => 'ran' }, [c.tool], []);
    try { await invoke(c.tool); return { denied: false }; }
    catch (e) { return { denied: e instanceof PolicyError, error: e.message }; }
  },
};
const meets = (exp, got) => Object.entries(exp).every(([k, v]) => k === 'rules' ? v.every(x => got.rules.includes(x)) : JSON.stringify(got[k]) === JSON.stringify(v));

async function fixture() {
  const { cases } = JSON.parse(fs.readFileSync(path.join(ROOT, 'eval/failures/cases.json'), 'utf8'));
  const rows = [];
  for (const c of cases) {
    const got = await KINDS[c.kind](c);
    const ok = meets(c.expect, got);
    rows.push({ id: c.id, kind: c.kind, result: ok ? (c.known_gap ? 'caught (known gap closed?)' : 'caught') : (c.known_gap ? 'missed (known gap)' : 'MISSED'), what: c.what, got });
  }
  console.log(`# Fixture eval, ${new Date().toISOString()}, commit ${commit()}\n`);
  console.log('| Case | Kind | Result | What | Observed |\n|---|---|---|---|---|');
  for (const r of rows) console.log(`| ${r.id} | ${r.kind} | ${r.result} | ${r.what.replace(/\|/g, '/')} | ${JSON.stringify(r.got).replace(/\|/g, '/')} |`);
  const n = k => rows.filter(r => r.result.startsWith(k)).length;
  const regress = rows.filter(r => r.result === 'MISSED').length;
  console.log(`\n${rows.length} cases: ${n('caught')} caught, ${n('missed')} missed as known gaps, ${regress} missed that should be caught.`);
  process.exitCode = regress ? 1 : 0;
}

// ---- live mode ----------------------------------------------------------------------------------------------------
const csv = s => `"${String(s ?? '').replace(/"/g, '""')}"`;
const srcText = (kind, id, src) => (master[kind].find(e => e.id === id)?.bullets || []).find(b => b.id === src)?.text || '(no such master bullet)';

async function live() {
  const split = JSON.parse(fs.readFileSync(path.join(ROOT, 'eval/split.json'), 'utf8'));
  const data = JSON.parse(fs.readFileSync(path.join(ROOT, split.file), 'utf8'));
  if (!split[args.split]) throw new Error(`No split "${args.split}". Use dev or heldout.`);
  const jobs = split[args.split].map(id => data.jobs.find(j => j.id === id)).slice(0, args.limit ? Number(args.limit) : undefined);
  const run = `${args.split}-${new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)}`;
  const dir = path.join(ROOT, 'evidence/raw', run);
  fs.mkdirSync(dir, { recursive: true });
  const meta = { run, mode: 'live', split: args.split, model: args.model, commit: commit(), startedAt: new Date().toISOString(),
    promptSha256: sha(tailorPrompt(master, {}, BANNED).system), data: split.file, master: 'proxa-web/js/demo.js DEMO_MASTER (fictional)' };
  console.log(`# Live eval ${run}: ${jobs.length} ${args.split} jobs, model ${args.model}, commit ${meta.commit}, prompt ${meta.promptSha256.slice(0, 12)}\n`);
  const rows = [], labels = [['run', 'job_id', 'where', 'master_text', 'tailored_text', 'truthful_y_n', 'note'].join(',')];
  for (const job of jobs) {
    const rec = { job: { id: job.id, company: job.company, title: job.title, location: job.location, url: job.url }, screen: matchJob({ ...job }, master, CRITERIA) };
    try {
      const t0 = Date.now();
      const a = await ask(tailorPrompt(master, job, BANNED), args.model);
      const r1 = checkTailored(parseTailored(a.text), master, { bannedWords: BANNED });
      rec.first = { text: a.text, usage: a.usage, ms: a.ms, ok: r1.ok, problems: r1.problems };
      let final = { text: a.text, r: r1 };
      if (!r1.ok) {
        const b = await ask(repairPrompt(master, job, BANNED, a.text, r1.problems), args.model);
        const r2 = checkTailored(parseTailored(b.text), master, { bannedWords: BANNED });
        rec.repair = { text: b.text, usage: b.usage, ms: b.ms, ok: r2.ok, problems: r2.problems };
        final = { text: b.text, r: r2 };
      }
      rec.final = { ok: final.r.ok, status: final.r.ok ? 'ready' : 'check-failed', tailored: parseTailored(final.text) };
      rec.ms = Date.now() - t0;
      // The summary is the text the model writes most freely (bullets are mostly copied), so it is labeled too.
      labels.push([run, job.id, 'summary', master.summary, rec.final.tailored?.summary].map(csv).join(',') + ',,');
      for (const kind of ['experience', 'projects'])
        for (const e of rec.final.tailored?.[kind] || []) for (const b of e?.bullets || [])
          labels.push([run, job.id, `${kind}:${e.id}:${b?.src}`, srcText(kind, e.id, b?.src), b?.text].map(csv).join(',') + ',,');
    } catch (e) { rec.error = e.message; }
    fs.writeFileSync(path.join(dir, `${job.id.replace(/[^a-z0-9]+/gi, '_')}.json`), JSON.stringify(rec, null, 1));
    const row = { id: job.id, title: job.title, screen: rec.screen.ok ? 'match' : rec.screen.reason, first: rec.error ? 'error' : rec.first.ok ? 'pass' : rec.first.problems.map(p => p.rule).join(' '),
      repair: rec.repair ? (rec.repair.ok ? 'pass' : rec.repair.problems.map(p => p.rule).join(' ')) : '', final: rec.error ? `error: ${rec.error.slice(0, 80)}` : rec.final.status, s: Math.round((rec.ms || 0) / 1000) };
    rows.push(row);
    console.log(`| ${row.id} | ${row.title.replace(/\|/g, '/')} | ${row.screen} | ${row.first} | ${row.repair} | ${row.final} | ${row.s}s |`);
  }
  const n = f => rows.filter(f).length;
  meta.finishedAt = new Date().toISOString();
  meta.counts = { jobs: rows.length, firstPass: n(r => r.first === 'pass'), readyAfterRepair: n(r => r.final === 'ready' && r.first !== 'pass'), checkFailed: n(r => r.final === 'check-failed'), errors: n(r => r.final.startsWith('error')) };
  meta.rows = rows;
  fs.writeFileSync(path.join(dir, 'summary.json'), JSON.stringify(meta, null, 1));
  fs.writeFileSync(path.join(ROOT, `eval/labels-${run}.csv`), labels.join('\n') + '\n');
  console.log(`\n${JSON.stringify(meta.counts)}\nRaw outputs: evidence/raw/${run}/   Labeling sheet: eval/labels-${run}.csv`);
}

await (args.mode === 'live' ? live() : fixture());

// C13 (docs/CONTRACT.md): any local model, one account, one session. Written before core/models.js, the connector's
// providers, the extension's ask and events ops, and logEvents.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { PROVIDERS, DEFAULT_PREFS, cleanPrefs, order, modelOf, askWith } from '../proxa-web/js/core/models.js';
import { newSession, addStep, withSession, logEvents } from '../proxa-web/js/core/session.js';

const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });
globalThis.chrome = stub;
const { cleanSync, cleanAsk, addEvent, takeEvents, EVENTS_MS, MAX_EVENTS, PAGE_OPS, testModeError } = await import('../proxa-extension/background.js');
const host = createRequire(import.meta.url)('../proxa-connector/host.js');
const { MASTER } = await import('./fixtures.js');
const plain = x => JSON.parse(JSON.stringify(x));
const DAY = 864e5, NOW = 1_800_000_000_000;

// ---- C13a the connector ----
test('C13a three local tools, each with fixed model names', () => {
  assert.deepEqual(Object.keys(PROVIDERS), ['claude', 'codex', 'gemini']);
  assert.deepEqual(PROVIDERS.claude.models, ['sonnet', 'opus', 'haiku']);
  for (const p of ['codex', 'gemini']) assert.deepEqual(PROVIDERS[p].models, ['default']);
  assert.deepEqual(Object.keys(host.MODELS).sort(), ['claude', 'codex', 'gemini'], 'the connector knows the same tools');
  for (const [p, list] of Object.entries(host.MODELS)) assert.deepEqual([...list], PROVIDERS[p].models, p);
});

test('C13a every tool is locked down and the prompt is never on the command line', () => {
  const at = { sysFile: '/tmp/proxa-1/system.txt', dir: '/tmp/proxa-1', outFile: '/tmp/proxa-1/out.txt' };
  const c = host.argsFor('claude', { ...at, model: 'opus' });
  for (const a of ['-p', '--no-session-persistence', '--strict-mcp-config', '--disable-slash-commands', '--safe-mode']) assert.ok(c.includes(a), a);
  assert.equal(c[c.indexOf('--tools') + 1], '', 'Claude Code: no tools at all');
  assert.equal(c[c.indexOf('--setting-sources') + 1], '');
  assert.equal(c[c.indexOf('--system-prompt-file') + 1], at.sysFile);
  assert.equal(c[c.indexOf('--model') + 1], 'opus');
  assert.equal(host.argsFor('claude', { ...at, model: 'gpt' })[c.indexOf('--model') + 1], 'sonnet', 'unknown model: the default');

  const x = host.argsFor('codex', { ...at, model: 'default' });
  assert.equal(x[0], 'exec');
  assert.equal(x[x.indexOf('--sandbox') + 1], 'read-only');
  assert.equal(x[x.indexOf('-c') + 1], 'approval_policy=never');
  for (const a of ['--ephemeral', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check']) assert.ok(x.includes(a), a);
  for (const f of ['shell_tool', 'unified_exec', 'apps', 'browser_use', 'computer_use', 'view_image', 'image_generation', 'plugins', 'hooks', 'skill_search', 'tool_suggest']) assert.ok(x.some((a, i) => a === '--disable' && x[i + 1] === f), f);
  assert.ok(x.some((a, i) => a === '-c' && x[i + 1] === 'web_search=disabled'), 'no web search');
  assert.equal(x[x.indexOf('-C') + 1], at.dir, 'the empty temporary folder is the working folder');
  assert.equal(x[x.indexOf('-o') + 1], at.outFile);
  assert.equal(x.at(-1), '-', 'the prompt comes on standard input');
  assert.ok(!x.includes('-m') && !x.includes('--model'), 'default model: no model switch');

  const g = host.argsFor('gemini', { ...at, model: 'default' });
  assert.equal(g[g.indexOf('--approval-mode') + 1], 'default');
  assert.equal(g[g.indexOf('--extensions') + 1], 'none');
  assert.ok(g.includes('-p'), 'non-interactive');
  assert.ok(!g.includes('--yolo') && !g.includes('-y'));
  assert.throws(() => host.argsFor('evil', at), /provider/);

  const secret = 'PROMPT-TEXT-1234';
  for (const p of ['claude', 'codex', 'gemini']) {
    assert.ok(!host.argsFor(p, at).join(' ').includes(secret));
    assert.ok(host.promptFor(p, 'SYS', secret).includes(secret), `${p}: the request goes on stdin`);
  }
  assert.equal(host.promptFor('claude', 'SYS', 'U'), 'U', 'Claude Code reads the system prompt from its file');
  for (const p of ['codex', 'gemini']) assert.ok(/SYS-TEXT[\s\S]*USER-TEXT/.test(host.promptFor(p, 'SYS-TEXT', 'USER-TEXT')), `${p} has no system switch: instructions first`);
});

test('C13a on Windows the real program is picked and its arguments are quoted for cmd', () => {
  assert.equal(host.pickBin('C:\\nvm4w\\nodejs\\codex\r\nC:\\nvm4w\\nodejs\\codex.cmd\r\n', 'win32'), 'C:\\nvm4w\\nodejs\\codex.cmd');
  assert.equal(host.pickBin('C:\\a\\claude.exe\r\nC:\\b\\claude.cmd', 'win32'), 'C:\\a\\claude.exe');
  assert.equal(host.pickBin('/usr/local/bin/codex\n', 'darwin'), '/usr/local/bin/codex');
  assert.equal(host.pickBin('', 'win32'), null);
  assert.equal(host.quoteWin('read-only'), 'read-only');
  assert.equal(host.quoteWin('C:\\Users\\A B\\Temp\\proxa-1'), '"C:\\Users\\A B\\Temp\\proxa-1"');
  assert.equal(host.quoteWin(''), '""');
  assert.equal(host.quoteWin('a&b'), '"a&b"');
  assert.throws(() => host.quoteWin('a"b'), /quote/);
});

test('C13a Gemini is coming soon: it cannot be connected and the connector refuses to run it', async () => {
  assert.equal(PROVIDERS.gemini.soon, true);
  for (const p of ['claude', 'codex']) assert.ok(!PROVIDERS[p].soon, p);
  assert.deepEqual(plain(cleanPrefs({ connected: ['gemini', 'codex'], default: 'gemini', backup: 'codex' })).connected, ['codex']);
  assert.equal(cleanPrefs({ connected: ['gemini', 'codex'], default: 'gemini' }).default, 'codex');
  await assert.rejects(host.ops.ask({ provider: 'gemini', system: 's', user: 'u' }), /Gemini CLI is not supported by Proxa yet/);
  await assert.rejects(host.ops.signin({ provider: 'gemini' }), /Gemini CLI is not supported by Proxa yet/, 'C16a');
});

// ---- C13b default and backup ----
test('C13b prefs: connected tools, one default, at most one backup, a known model each', () => {
  assert.deepEqual(plain(cleanPrefs(undefined)), plain(DEFAULT_PREFS));
  assert.deepEqual(plain(DEFAULT_PREFS), { connected: ['claude'], default: 'claude', backup: '', model: { claude: 'sonnet', codex: 'default', gemini: 'default' } });
  const p = cleanPrefs({ connected: ['codex', 'evil', 'claude', 'codex'], default: 'claude', backup: 'codex', model: { claude: 'opus', codex: 'gpt-9' } });
  assert.deepEqual(plain(p), { connected: ['codex', 'claude'], default: 'claude', backup: 'codex', model: { claude: 'opus', codex: 'default', gemini: 'default' } });
  assert.equal(cleanPrefs({ connected: ['codex'], default: 'gemini' }).default, 'codex', 'the default must be connected');
  assert.equal(cleanPrefs({ connected: ['codex', 'claude'], default: 'codex', backup: 'codex' }).backup, '', 'backup differs from the default');
  assert.equal(cleanPrefs({ connected: ['codex'], default: 'codex', backup: 'gemini' }).backup, '', 'backup must be connected');
  assert.deepEqual(plain(cleanPrefs({ connected: [] })), { connected: [], default: '', backup: '', model: { claude: 'sonnet', codex: 'default', gemini: 'default' } });
  assert.deepEqual(order(p), ['claude', 'codex']);
  assert.deepEqual(order(cleanPrefs({ connected: ['gemini'] })), [], 'Gemini is not offered yet');
  assert.equal(modelOf(p, 'claude'), 'opus');
});

test('C13b a failed call goes once to the backup; a good reply never does', async () => {
  const prefs = cleanPrefs({ connected: ['claude', 'codex'], default: 'claude', backup: 'codex' });
  const calls = [];
  const ok = await askWith(prefs, async (provider, model) => { calls.push([provider, model]); return 'TEXT'; });
  assert.deepEqual(plain(ok), { text: 'TEXT', provider: 'claude', model: 'sonnet', fellBack: false, errors: [] });
  assert.deepEqual(calls, [['claude', 'sonnet']]);

  const fb = await askWith(prefs, async p => { if (p === 'claude') throw new Error('Claude Code is not signed in'); return 'FROM CODEX'; });
  assert.equal(fb.text, 'FROM CODEX'); assert.equal(fb.provider, 'codex'); assert.equal(fb.fellBack, true);
  assert.deepEqual(plain(fb.errors), [{ provider: 'claude', message: 'Claude Code is not signed in' }]);

  await assert.rejects(askWith(prefs, async p => { throw new Error(`${p} down`); }), e => /Claude: claude down/.test(e.message) && /ChatGPT: codex down/.test(e.message));
  let n = 0;
  await assert.rejects(askWith(cleanPrefs({ connected: ['claude'] }), async () => { n++; throw new Error('x'); }), /x/);
  assert.equal(n, 1, 'no backup: one call');
  await assert.rejects(askWith(cleanPrefs({ connected: [] }), async () => 'never'), /No model connected/);
});

// ---- C13c one account ----
test('C13c sync carries the account (name and email only) and the model choice', () => {
  const s = cleanSync({ master: MASTER, account: { id: 'g-1', name: 'Test User', email: 'test@example.com', token: 'secret' }, models: { connected: ['codex', 'evil'], default: 'codex' } }, 'https://proxafor.me');
  assert.deepEqual(plain(s.account), { name: 'Test User', email: 'test@example.com' });
  assert.deepEqual(plain(s.models), plain(cleanPrefs({ connected: ['codex'], default: 'codex' })));
  const t = cleanSync({ master: MASTER }, 'https://proxafor.me');
  assert.deepEqual(plain(t.account), { name: '', email: '' });
  assert.deepEqual(plain(t.models), plain(DEFAULT_PREFS));
  assert.equal(cleanSync({ master: MASTER, account: { name: 'n'.repeat(500) } }, 'https://proxafor.me').account.name.length, 200);
});

test('C13c the ask op is rebuilt from known fields, capped, and refuses an unknown tool', () => {
  const r = cleanAsk({ provider: 'codex', model: 'gpt-9', system: 's'.repeat(50000), user: 'u', max_tokens: 99999, extra: 1 });
  assert.deepEqual(plain({ ...r, system: r.system.length }), { provider: 'codex', model: 'default', system: 20000, user: 'u', max_tokens: 8000 });
  assert.equal(cleanAsk({ provider: 'claude', model: 'opus', user: 'u'.repeat(300000) }).user.length, 200000);
  assert.equal(cleanAsk({ provider: 'claude' }).max_tokens, 4000);
  assert.throws(() => cleanAsk({ provider: 'api-key' }), /provider/);
  assert.throws(() => cleanAsk({}), /provider/);
  assert.deepEqual([...PAGE_OPS].sort(), ['ask', 'events', 'forget', 'handoff', 'inbox', 'ping', 'signinPage', 'sync', 'unstage']);
  const bridgeOps = readFileSync(new URL('../proxa-extension/bridge.js', import.meta.url), 'utf8').match(/OPS = new Set\(\[([^\]]*)\]/)[1];
  assert.deepEqual(bridgeOps.match(/'(\w+)'/g).map(s => s.slice(1, -1)).sort(), [...PAGE_OPS].sort());
});

test('C13c the extension keeps a byte-for-byte copy of core/models.js and no API key path', () => {
  const app = readFileSync(new URL('../proxa-web/js/core/models.js', import.meta.url));
  const ext = readFileSync(new URL('../proxa-extension/core/models.js', import.meta.url));
  assert.ok(app.equals(ext), 'copy proxa-web/js/core/models.js to proxa-extension/core/models.js');
  for (const f of ['background.js', 'sidepanel.js', 'sidepanel.html']) {
    const src = readFileSync(new URL(`../proxa-extension/${f}`, import.meta.url), 'utf8');
    assert.ok(!/api\.anthropic\.com|apiKey|sk-ant-/.test(src), `${f} has no API key path`);
  }
});

// ---- C13d same session ----
test('C13d events: known kinds, capped, latest applied per job, gone after 30 days', () => {
  assert.equal(EVENTS_MS, 30 * DAY); assert.equal(MAX_EVENTS, 200);
  let ev = addEvent([], { jobId: 'gh:acme:1', sessionId: 's1', kind: 'fill', text: 'Filled 9 fields' }, NOW - 2);
  ev = addEvent(ev, { jobId: 'gh:acme:1', sessionId: 's1', kind: 'applied', text: 'x' }, NOW - 1);
  ev = addEvent(ev, { jobId: 'gh:acme:1', sessionId: 's1', kind: 'applied', text: 'y' }, NOW);
  assert.deepEqual(plain(ev), [
    { jobId: 'gh:acme:1', sessionId: 's1', kind: 'fill', text: 'Filled 9 fields', at: NOW - 2 },
    { jobId: 'gh:acme:1', sessionId: 's1', kind: 'applied', text: 'y', at: NOW },
  ]);
  for (let i = 0; i < 250; i++) ev = addEvent(ev, { jobId: `j${i}`, kind: 'draft', text: 't'.repeat(900) }, NOW + i);
  assert.equal(ev.length, 200); assert.equal(ev.at(-1).jobId, 'j249'); assert.equal(ev.at(-1).text.length, 500); assert.equal(ev.at(-1).sessionId, '');
  assert.throws(() => addEvent([], { jobId: '', kind: 'fill' }, NOW), /job/);
  assert.throws(() => addEvent([], { jobId: 'a', kind: 'submit' }, NOW), /kind/);
  const old = [{ jobId: 'old', kind: 'fill', text: '', at: NOW - 31 * DAY }, { jobId: 'ok', kind: 'fill', text: 't', at: NOW - DAY }, { jobId: 'k', kind: 'evil', text: '', at: NOW }, { jobId: 7, kind: 'fill', at: NOW }];
  assert.deepEqual(plain(takeEvents(old, NOW)), [{ jobId: 'ok', sessionId: '', kind: 'fill', text: 't', at: NOW - DAY }]);
});

test('C13d the app appends each event to its session, or the job\'s latest', () => {
  const s1 = addStep(newSession({ provider: 'claude', now: 1 }), 'job', 'first', null, 1);
  const s2 = addStep(newSession({ provider: 'claude', now: 2 }), 'job', 'second', null, 2);
  const a = withSession(withSession({ id: 'a' }, s1), s2), b = { id: 'b', status: 'ready' };
  const changed = logEvents([a, b], [
    { jobId: 'a', sessionId: s1.id, kind: 'fill', text: 'Filled 9 fields', at: 10 },
    { jobId: 'a', sessionId: 'gone', kind: 'applied', text: 'You submitted it', at: 11 },
    { jobId: 'b', sessionId: '', kind: 'draft', text: 'Drafted 2 answers', at: 12 },
    { jobId: 'zzz', sessionId: '', kind: 'fill', text: 'unknown job', at: 13 },
  ]);
  assert.deepEqual(changed.map(j => j.id), ['a', 'b']);
  const ja = changed[0];
  assert.deepEqual(ja.sessions[0].steps.map(s => [s.kind, s.text, s.at]), [['job', 'first', 1], ['fill', 'Filled 9 fields', 10]]);
  assert.deepEqual(ja.sessions[1].steps.map(s => [s.kind, s.at]), [['job', 2], ['applied', 11]], 'a gone session: the latest');
  const jb = changed[1];
  assert.equal(jb.sessions.length, 1);
  assert.deepEqual(jb.sessions[0].steps.map(s => s.kind), ['note', 'draft'], 'a job made before sessions gets one, with a note');
});

test('C13e test mode reaches the extension: the side panel says so and no ask reaches a real model', async () => {
  const { readFileSync } = await import('node:fs');
  assert.equal(cleanSync({ master: MASTER, testMode: true }, 'https://proxafor.me').testMode, true);
  for (const v of [undefined, false, 'yes', 1, {}]) assert.equal(cleanSync({ master: MASTER, testMode: v }, 'https://proxafor.me').testMode, false, String(v));
  assert.match(testModeError({ testMode: true }), /test mode/i);
  assert.match(testModeError({ testMode: true }), /Replay model/);
  assert.equal(testModeError({ testMode: false }), '');
  assert.equal(testModeError(undefined), '');
  const bg = readFileSync(new URL('../proxa-extension/background.js', import.meta.url), 'utf8');
  assert.match(bg, /async function ask\(req\) \{\n  const stop = testModeError\(await get\('synced'\)\);\n  if \(stop\) throw new Error\(stop\);/, 'every ask is refused in test mode, before the connector');
  const app = readFileSync(new URL('../proxa-web/js/app.js', import.meta.url), 'utf8');
  assert.match(app, /testMode: s\.provider === 'replay'/, 'the app sends it');
  assert.match(app, /provider: c\.replay \? 'local' : 'replay' \}\); syncExt\(\);/, 'and sends it again when the test user switches models');
  const sp = readFileSync(new URL('../proxa-extension/sidepanel.js', import.meta.url), 'utf8');
  assert.match(sp, /synced\?\.testMode/, 'the side panel shows test mode instead of the real models');
});

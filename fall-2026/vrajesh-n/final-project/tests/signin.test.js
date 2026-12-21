// C16: sign in to a model from Proxa. The connector runs the tool's own sign-in and passes on only its link and code.
import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdtempSync, writeFileSync, existsSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const require = createRequire(import.meta.url);
const host = require('../proxa-connector/host.js');
const { signinLink, cleanSigninCode } = await import('../proxa-web/js/core/models.js');
// background.js is loaded against a stub chrome object that accepts any call, as in tests/extension.test.js.
const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });
globalThis.chrome = stub;
const bg = await import('../proxa-extension/background.js');
const WIN = process.platform === 'win32';

// What the real tools printed on 2026-12-20 (codex-cli 0.167.0, Claude Code 2.1.353), with a made-up code and link.
const CODEX_OUT = '\nWelcome to Codex [v\x1b[90m0.167.0\x1b[0m]\n\x1b[90mOpenAI\'s command-line coding agent\x1b[0m\n\nFollow these steps to sign in with ChatGPT using device code authorization:\n\n1. Open this link in your browser and sign in to your account\n   \x1b[94mhttps://auth.openai.com/codex/device\x1b[0m\n\n2. Enter this one-time code \x1b[90m(expires in 15 minutes)\x1b[0m\n   \x1b[94mABCD-E1F2G\x1b[0m\n\n';
const CLAUDE_OUT = 'Opening browser to sign in…\nIf the browser didn\'t open, visit:\nhttps://claude.ai/oauth/authorize?z-Q_Jq5EyoV_VYK05qIheZ3p8leZ5\nPaste code here if prompted > ';
const FULL = 'https://claude.com/cai/oauth/authorize?code=true&client_id=x&response_type=code&redirect_uri=http%3A%2F%2Flocalhost%3A56705%2Fcallback&state=s';

test('C16a the connector reads the link and the code from what each tool prints', () => {
  assert.deepEqual(host.readPrompt('codex', CODEX_OUT), { url: 'https://auth.openai.com/codex/device', code: 'ABCD-E1F2G' });
  assert.equal(host.readPrompt('codex', CODEX_OUT.replace('ABCD-E1F2G', '')), null, 'Codex needs both the link and the code');
  assert.deepEqual(host.readPrompt('claude', CLAUDE_OUT), { url: 'https://claude.ai/oauth/authorize?z-Q_Jq5EyoV_VYK05qIheZ3p8leZ5' });
  assert.equal(host.readPrompt('claude', 'Opening browser to sign in…'), null);
  assert.equal(host.readPrompt('claude', 'visit: https://evil.example/oauth'), null, 'a link off the tool\'s own site is never passed on');
});

const LINKS = [
  ['codex', 'https://auth.openai.com/codex/device', true],
  ['codex', 'https://chatgpt.com/auth', true],
  ['claude', 'https://claude.ai/oauth/authorize?x=1', true],
  ['claude', FULL, true],
  ['claude', 'https://console.anthropic.com/oauth', true],
  ['claude', 'http://claude.ai/oauth', false],
  ['claude', 'https://claude.ai.evil.example/oauth', false],
  ['claude', 'https://evilclaude.ai/oauth', false],
  ['codex', 'https://auth.openai.com@evil.example/', false],
  ['codex', 'https://claude.ai/oauth', false],
  ['claude', 'https://auth.openai.com/codex/device', false],
  ['gemini', 'https://accounts.google.com/', false],
  ['claude', 'javascript:alert(1)', false],
  ['claude', 'not a link', false],
];
const CODES = [['abc-DEF_12#state', true], ['a%2Fb+c=d/e.f~g', true], ['', false], ['two words', false], ['line\nbreak', false],
  ['a&b', false], ['<script>', false], ['x'.repeat(2001), false], ['x'.repeat(2000), true]];

test('C16a, C16b one rule for links and pasted codes, in the connector and in the extension', () => {
  for (const [p, url, ok] of LINKS) {
    assert.equal(!!host.safeLink(p, url), ok, `connector: ${p} ${url}`);
    assert.equal(!!signinLink(p, url), ok, `extension and app: ${p} ${url}`);
  }
  for (const [c, ok] of CODES) {
    assert.equal(!!host.cleanCode(c), ok, `connector: ${JSON.stringify(c.slice(0, 20))}`);
    assert.equal(!!cleanSigninCode(c), ok, `extension and app: ${JSON.stringify(c.slice(0, 20))}`);
  }
  assert.equal(cleanSigninCode('  abc#d \n'), 'abc#d', 'spaces around a pasted code are dropped');
});

test('C16a a failure is told in the tool\'s last words', () => {
  assert.equal(host.lastWords(`${CLAUDE_OUT}Couldn't log in: That code wasn't accepted.\n`), "Couldn't log in: That code wasn't accepted.");
  assert.equal(host.lastWords('\x1b[31mError:\x1b[0m device code expired\n'), 'Error: device code expired');
  assert.equal(host.lastWords(''), '');
});

test('C16a fixed arguments for each tool; Gemini refused; the terminal login op is gone', () => {
  assert.deepEqual(host.signinArgs('codex'), ['login', '--device-auth']);
  assert.deepEqual(host.signinArgs('claude'), ['auth', 'login']);
  assert.throws(() => host.signinArgs('gemini'), /not supported/);
  assert.throws(() => host.signinArgs('other'), /Unknown provider/);
  assert.equal(host.ops.login, undefined);
  assert.equal(typeof host.ops.signin, 'function');
});

test('C16b a web page may only open the sign-in tab, read how it ended and cancel; never see the link or code', () => {
  assert.ok(bg.PAGE_OPS.has('signinPage') && !bg.PAGE_OPS.has('signin'), 'the full sign-in op is for extension pages only');
  assert.deepEqual(bg.cleanSigninPage({ action: 'open', provider: 'codex', url: 'x' }), { action: 'open', provider: 'codex' });
  assert.deepEqual(bg.cleanSigninPage({ action: 'cancel', provider: 'claude' }), { action: 'cancel', provider: 'claude' });
  assert.deepEqual(bg.cleanSigninPage({ action: 'state' }), { action: 'state' });
  for (const action of ['start', 'code']) assert.throws(() => bg.cleanSigninPage({ action, provider: 'claude', code: 'abc' }), /Unknown action/, action);
  assert.throws(() => bg.cleanSigninPage({ action: 'open', provider: 'gemini' }), /not supported/);
  const full = { provider: 'codex', state: 'waiting', url: 'https://auth.openai.com/codex/device', code: 'ABCD-E1F2G', error: '' };
  assert.deepEqual(bg.pageView(full), { provider: 'codex', state: 'waiting', error: '' });
  assert.deepEqual(bg.pageView({ state: 'idle' }), { state: 'idle' });
});

test('C16b the extension\'s own sign-in tab takes only known actions and providers', () => {
  assert.deepEqual(bg.cleanSignin({ action: 'start', provider: 'codex', extra: 'x' }), { action: 'start', provider: 'codex' });
  assert.deepEqual(bg.cleanSignin({ action: 'code', provider: 'claude', code: ' abc#d ' }), { action: 'code', provider: 'claude', code: 'abc#d' });
  assert.deepEqual(bg.cleanSignin({ action: 'state' }), { action: 'state' });
  assert.throws(() => bg.cleanSignin({ action: 'start', provider: 'gemini' }), /not supported/);
  assert.throws(() => bg.cleanSignin({ action: 'start', provider: 'x' }), /Unknown provider/);
  assert.throws(() => bg.cleanSignin({ action: 'run', provider: 'codex' }), /Unknown action/);
  assert.throws(() => bg.cleanSignin({ action: 'code', provider: 'claude', code: 'a b' }), /code/);
  assert.throws(() => bg.cleanSignin({ action: 'code', provider: 'codex', code: 'abc' }), /Claude/);
});

// Stand-ins for the two tools: the same output, then they wait like the real ones. The connector finds them through
// PROXA_CODEX_PATH and PROXA_CLAUDE_PATH, as in the E2E runs.
const DIR = mkdtempSync(join(tmpdir(), 'proxa-signin-'));
after(async () => {
  await host.ops.signinCancel({ provider: 'codex' }); await host.ops.signinCancel({ provider: 'claude' });
  await new Promise(r => setTimeout(r, 300));
  rmSync(DIR, { recursive: true, force: true });
});
const tool = (name, js) => {
  writeFileSync(join(DIR, `${name}.js`), js);
  const bin = join(DIR, WIN ? `${name}.cmd` : name);
  writeFileSync(bin, WIN ? `@echo off\r\n"${process.execPath}" "%~dp0${name}.js" %*\r\n` : `#!/bin/sh\nexec "${process.execPath}" "$(dirname "$0")/${name}.js" "$@"\n`, { mode: 0o755 });
  return bin;
};
const COMMON = `const fs = require('fs'), path = require('path'); const here = ${JSON.stringify(DIR)};
const me = process.argv[1].endsWith('codex.js') ? 'codex' : 'claude', signedIn = fs.existsSync(path.join(here, me + '-in'));
const a = process.argv.slice(2).join(' ');
if (a === 'login status') { console.log(signedIn ? 'Logged in using ChatGPT' : 'Not logged in'); process.exit(signedIn ? 0 : 1); }
if (a === 'auth status') { console.log(JSON.stringify({ loggedIn: signedIn })); process.exit(0); }
fs.writeFileSync(path.join(here, me + '.pid'), String(process.pid));`;
process.env.PROXA_CODEX_PATH = tool('codex', `${COMMON}
process.stdout.write(${JSON.stringify(CODEX_OUT)});
const t = setInterval(() => { if (fs.existsSync(path.join(here, 'approved'))) { clearInterval(t); console.log('Successfully logged in'); process.exit(0); } }, 100);`);
process.env.PROXA_CLAUDE_PATH = tool('claude', `${COMMON}
const { spawnSync } = require('child_process');
// The real Claude Code quotes the link it hands its browser; the 'unquoted' flag plays a tool that does not.
const q = fs.existsSync(path.join(here, 'unquoted')) ? '' : '"';
spawnSync(\`"\${process.env.BROWSER}" \${q}${FULL}\${q}\`, { shell: true, stdio: 'ignore' });
process.stdout.write(${JSON.stringify(CLAUDE_OUT)});
process.stdin.once('data', d => { if (String(d).trim() === 'GOOD#state') { console.log('Login successful.'); process.exit(0); }
  console.log("Couldn't log in: That code wasn't accepted."); process.exit(1); });`);

const nextEvent = () => new Promise(res => host.signinEvents.once('signin', res));
const alive = pid => { try { process.kill(pid, 0); return true; } catch { return false; } };
const pidOf = name => Number(readFileSync(join(DIR, `${name}.pid`), 'utf8'));

test('C16a Codex: the link and code come back at once; the event says signed in when the tool finishes', async () => {
  const r = await host.ops.signin({ provider: 'codex' });
  assert.deepEqual(r, { provider: 'codex', url: 'https://auth.openai.com/codex/device', code: 'ABCD-E1F2G' });
  const done = nextEvent();
  writeFileSync(join(DIR, 'approved'), '');
  assert.deepEqual(await done, { provider: 'codex', ok: true, error: '' });
  rmSync(join(DIR, 'approved'));
});

test('C16a Claude: the relayed link that finishes by itself, then a pasted code; a bad code fails with the tool\'s words', async () => {
  const r = await host.ops.signin({ provider: 'claude' });
  assert.equal(r.url, FULL, 'the full link Claude handed its browser, not the short printed one');
  await assert.rejects(host.ops.signinCode({ provider: 'claude', code: 'a b' }), /code/);
  let done = nextEvent();
  await host.ops.signinCode({ provider: 'claude', code: 'GOOD#state' });
  assert.deepEqual(await done, { provider: 'claude', ok: true, error: '' });

  await host.ops.signin({ provider: 'claude' });
  done = nextEvent();
  await host.ops.signinCode({ provider: 'claude', code: 'WRONG' });
  const ev = await done;
  assert.equal(ev.ok, false);
  assert.match(ev.error, /wasn't accepted/);
  assert.doesNotMatch(ev.error, /https|Paste code|Opening browser/, 'only why it failed, not the whole transcript');
  await assert.rejects(host.ops.signinCode({ provider: 'codex', code: 'abc' }), /Claude/);
});

test('C16a a relayed link cut short (handed over unquoted) is not used: the link Claude prints is', async () => {
  writeFileSync(join(DIR, 'unquoted'), '');
  try {
    const r = await host.ops.signin({ provider: 'claude' });
    assert.equal(r.url, 'https://claude.ai/oauth/authorize?z-Q_Jq5EyoV_VYK05qIheZ3p8leZ5');
  } finally { rmSync(join(DIR, 'unquoted')); await host.ops.signinCancel({ provider: 'claude' }); }
});

test('C16a a tool that is already signed in is refused: no page can replace the user\'s account', async () => {
  writeFileSync(join(DIR, 'codex-in'), '');
  try { await assert.rejects(host.ops.signin({ provider: 'codex' }), /Codex CLI is already signed in/); }
  finally { rmSync(join(DIR, 'codex-in')); }
});

test('C16a cancel stops the tool and everything it started; a second start replaces the first', async () => {
  await host.ops.signin({ provider: 'codex' });
  const first = pidOf('codex');
  const replaced = nextEvent();
  await host.ops.signin({ provider: 'codex' });
  assert.deepEqual(await replaced, { provider: 'codex', ok: false, error: 'Cancelled', cancelled: true });
  const second = pidOf('codex');
  assert.notEqual(first, second);
  const done = nextEvent();
  await host.ops.signinCancel({ provider: 'codex' });
  assert.equal((await done).cancelled, true);
  await new Promise(r => setTimeout(r, 300));
  assert.ok(!alive(first) && !alive(second), 'no stand-in is left running');
  assert.equal(existsSync(join(DIR, 'approved')), false);
});

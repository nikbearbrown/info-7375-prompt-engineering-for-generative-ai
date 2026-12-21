#!/usr/bin/env node
// Proxa Connector: Chrome native messaging host that runs the user's own, unmodified model command line tools:
// Claude Code or Codex CLI (ChatGPT) (C13a; Gemini CLI is refused for now, see SOON). Proxa never sees or stores a
// credential; each tool signs in through its own flow, which Proxa starts and shows (C16a).
const { spawn, spawnSync, execFileSync } = require('child_process');
const crypto = require('crypto');
const { EventEmitter } = require('events');
const fs = require('fs');
const os = require('os');
const path = require('path');

const VERSION = '0.8.2';
// Each call gets its own private folder (mkdtemp, owner-only) as its working folder, removed afterwards.
const LOG = path.join(os.homedir(), '.proxa-connector.log');
const log = m => { try { fs.appendFileSync(LOG, `${new Date().toISOString()} ${m}\n`); } catch {} };
const WIN = process.platform === 'win32';

// The model names each tool accepts; anything else is the first (the tool's default for Codex and Gemini).
const MODELS = { claude: ['sonnet', 'opus', 'haiku'], codex: ['default'], gemini: ['default'] };
const NAMES = { claude: 'Claude Code', codex: 'Codex CLI', gemini: 'Gemini CLI' };
// Gemini CLI keeps its read-only tools on and can load the user's own MCP servers and GEMINI.md, so until Proxa can
// lock it down as tightly as the others the connector refuses to run it (C13a). Its status is still reported.
const SOON = ['gemini'];
function usable(provider) {
  if (!MODELS[provider]) throw new Error(`Unknown provider: ${provider}`);
  if (SOON.includes(provider)) throw new Error(`${NAMES[provider]} is not supported by Proxa yet. Use Claude Code or Codex CLI.`);
}

// `where` (Windows) lists every match; npm installs a shell script and a .cmd side by side, and only the .exe or .cmd
// runs from Windows.
function pickBin(out, platform = process.platform) {
  const list = String(out || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
  if (platform !== 'win32') return list[0] || null;
  return list.find(s => /\.exe$/i.test(s)) || list.find(s => /\.cmd$/i.test(s)) || null;
}
function findBin(name) {
  const exe = WIN ? `${name}.exe` : name;
  const known = {
    claude: [process.env.PROXA_CLAUDE_PATH, path.join(os.homedir(), '.local', 'bin', exe), path.join(os.homedir(), '.claude', 'local', exe), '/opt/homebrew/bin/claude', '/usr/local/bin/claude'],
    codex: [process.env.PROXA_CODEX_PATH, '/opt/homebrew/bin/codex', '/usr/local/bin/codex'],
    gemini: [process.env.PROXA_GEMINI_PATH, '/opt/homebrew/bin/gemini', '/usr/local/bin/gemini'],
  }[name].filter(Boolean);
  for (const c of known) if (fs.existsSync(c)) return c;
  try { return pickBin(execFileSync(WIN ? 'where' : 'which', [name], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] })); } catch { return null; }
}

// A .cmd runs only through cmd.exe, which splits on spaces and treats & | < > ^ as commands, so each argument is
// quoted. No argument ever holds user text (the prompt goes on standard input); a quote inside one is refused.
function quoteWin(a) {
  a = String(a);
  if (a.includes('"')) throw new Error('An argument with a quote cannot be passed safely');
  return a === '' || /[\s&|<>^()%!,;=]/.test(a) ? `"${a}"` : a;
}

// C18k (review V11): no reply longer than this reaches the extension.
const MAX_REPLY = 200000;
const capped = text => { if (text.length > MAX_REPLY) throw new Error(`The model's reply was longer than ${MAX_REPLY.toLocaleString('en-US')} characters, so Proxa did not use it.`); return text; };
function run(bin, args, input, timeoutMs = 300000, cwd = os.tmpdir()) {
  return new Promise((resolve, reject) => {
    const cmd = WIN && /\.cmd$/i.test(bin);
    const p = cmd
      ? spawn([bin, ...args].map(quoteWin).join(' '), { cwd, windowsHide: true, shell: true, env: { ...process.env, NO_COLOR: '1' } })
      : spawn(bin, args, { cwd, windowsHide: true, env: { ...process.env, NO_COLOR: '1' } });
    let out = '', err = '';
    // C18j (review V10): a .cmd tool runs under cmd.exe, so the whole tree is stopped, not only cmd.exe.
    const t = setTimeout(() => { killTree(p); reject(new Error(`${path.basename(bin)} timed out`)); }, timeoutMs);
    p.stdout.on('data', d => (out += d));
    p.stderr.on('data', d => (err += d));
    p.on('error', e => { clearTimeout(t); reject(e); });
    p.on('close', code => { clearTimeout(t); resolve({ code, out, err }); });
    if (input != null) p.stdin.end(input); else p.stdin.end();
  });
}

// C13a: the locks for each tool. Claude Code has every tool off. Codex has its acting features off one by one, in a
// read-only sandbox. Gemini has no such switch: default approval mode, so nothing that writes or needs approval runs.
// Every Codex feature that lets it act: the shell, command execution, apps, browser and computer use, images, plugins,
// hooks and skills (`codex features list`). With these off, a request to read a file gets no tool to do it with.
const CODEX_OFF = ['shell_tool', 'unified_exec', 'apps', 'browser_use', 'computer_use', 'view_image', 'image_generation', 'plugins', 'hooks', 'skill_search', 'tool_suggest'];
const GEMINI_ASK = 'Follow the INSTRUCTIONS and answer the REQUEST above. Reply with the answer only.';
function argsFor(provider, { model, sysFile, dir, outFile }) {
  const m = MODELS[provider];
  if (!m) throw new Error(`Unknown provider: ${provider}`);
  const pick = m.includes(model) ? model : m[0];
  if (provider === 'claude') return ['-p', '--output-format', 'json', '--tools', '', '--no-session-persistence',
    '--safe-mode', '--strict-mcp-config', '--disable-slash-commands', '--setting-sources', '',
    '--system-prompt-file', sysFile, '--model', pick];
  if (provider === 'codex') return ['exec', '--sandbox', 'read-only', '-c', 'approval_policy=never', '-c', 'web_search=disabled', '--skip-git-repo-check',
    '--ephemeral', '--ignore-user-config', '--ignore-rules', ...CODEX_OFF.flatMap(f => ['--disable', f]),
    '--color', 'never', '-C', dir, '-o', outFile, ...(pick === 'default' ? [] : ['-m', pick]), '-'];
  return ['--approval-mode', 'default', '--extensions', 'none', ...(pick === 'default' ? [] : ['-m', pick]), '-p', GEMINI_ASK];
}
// Claude Code reads the system prompt from its file; the other two get it first in the same input.
const promptFor = (provider, system, user) => (provider === 'claude' ? String(user)
  : `INSTRUCTIONS\n${system}\n\nREQUEST\n${user}`);

const notSignedIn = (provider, msg) => /log ?in|auth|credential|unauthori[sz]ed|api key/i.test(msg)
  ? new Error(`${NAMES[provider]} is not signed in. Sign in from Proxa: Profile, Models.`) : null;
const tail = s => String(s || '').trim().split(/\r?\n/).slice(-6).join(' ').slice(-400);

async function statusOf(provider) {
  const bin = findBin(provider);
  if (!bin) return { installed: false };
  if (provider === 'claude') {
    const r = await run(bin, ['auth', 'status'], null, 30000);
    let s = {};
    try { s = JSON.parse(r.out); } catch {}
    return { installed: true, loggedIn: !!s.loggedIn, email: s.email || '', plan: s.subscriptionType || s.authMethod || '' };
  }
  if (provider === 'codex') {
    const r = await run(bin, ['login', 'status'], null, 30000);
    const text = `${r.out}\n${r.err}`;
    return { installed: true, loggedIn: r.code === 0 && /logged in/i.test(text), plan: (text.match(/logged in using (\w+)/i) || [])[1] || '' };
  }
  return { installed: true, loggedIn: fs.existsSync(path.join(os.homedir(), '.gemini', 'oauth_creds.json')) || !!process.env.GEMINI_API_KEY, plan: '' };
}

// ---- C16a: the tool's own sign-in, started from Proxa ----
// Fixed arguments, no user text. Proxa passes on only the link and the code the tool prints; the tool keeps its
// credential where it always does.
const SIGNIN = { claude: ['auth', 'login'], codex: ['login', '--device-auth'] };
const SIGNIN_HOSTS = { claude: ['claude.ai', 'claude.com', 'anthropic.com'], codex: ['auth.openai.com', 'chatgpt.com', 'openai.com'] };
const SIGNIN_MS = 15 * 60e3, PROMPT_MS = 30e3, RELAY_WAIT_MS = 1500;
const ANSI = /\x1b\[[0-9;?]*[ -/]*[@-~]/g;
const signinEvents = new EventEmitter();
const sessions = {};
function signinArgs(provider) { usable(provider); return SIGNIN[provider]; }
// The same rule as signinLink and cleanSigninCode in proxa-web/js/core/models.js (tests/signin.test.js runs both).
function safeLink(provider, url) {
  try {
    const u = new URL(url);
    return u.protocol === 'https:' && !u.username && !u.password && (SIGNIN_HOSTS[provider] || []).some(h => u.hostname === h || u.hostname.endsWith(`.${h}`)) ? u.href : '';
  } catch { return ''; }
}
function cleanCode(code) {
  const c = String(code ?? '').trim();
  return c.length <= 2000 && /^[\w\-#.~%+=/]+$/.test(c) ? c : '';
}
function readPrompt(provider, text) {
  const t = String(text || '').replace(ANSI, '');
  const url = (t.match(/https:\/\/[^\s"'<>]+/g) || []).map(u => safeLink(provider, u)).find(Boolean);
  if (!url) return null;
  if (provider !== 'codex') return { url };
  const code = (t.match(/\b[A-Z0-9]{4,8}-[A-Z0-9]{4,8}\b/) || [])[0];
  return code ? { url, code } : null;
}
// Why a sign-in failed, in the tool's own last words: no links, no prompts, no instructions it printed before.
function lastWords(text) {
  const parts = String(text || '').replace(ANSI, '').split(/\r?\n|> /).map(s => s.trim()).filter(s => s && !/https?:\/\//.test(s) && !/^(Opening browser|If the browser|Paste code)/i.test(s));
  return parts.slice(-2).join(' ').slice(-400);
}
// Claude opens its sign-in page through BROWSER: a relay in the session's private folder writes the link down instead,
// so Proxa shows the full link (it finishes by itself on this computer) and no second tab opens.
function relayScript(dir) {
  const file = path.join(dir, WIN ? 'open.cmd' : 'open.sh');
  fs.writeFileSync(file, WIN ? '@echo off\r\n>"%~dp0url.txt" echo(%*\r\n' : '#!/bin/sh\nprintf \'%s\\n\' "$*" > "$(dirname "$0")/url.txt"\n', { mode: 0o700 });
  return file;
}
// Only a whole authorize link is taken: a tool that passed it unquoted would hand over a link cut at its first "&".
function relayed(provider, dir) {
  try {
    const url = safeLink(provider, fs.readFileSync(path.join(dir, 'url.txt'), 'utf8').trim().replace(/^"|"$/g, ''));
    const q = url && new URL(url).searchParams;
    return q && q.get('redirect_uri') && q.get('state') ? url : '';
  } catch { return ''; }
}
// A .cmd tool runs under cmd.exe, and npm's Codex starts its own program: the whole tree is stopped.
function killTree(p) {
  if (!p || p.exitCode !== null) return;
  if (WIN) { try { execFileSync('taskkill', ['/pid', String(p.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { /* already gone */ } }
  else p.kill();
}
function stopSignin(provider) {
  const s = sessions[provider];
  if (!s) return;
  s.cancelled = true;
  delete sessions[provider];
  killTree(s.p);
}
async function startSignin(provider) {
  const args = signinArgs(provider);
  const bin = findBin(provider);
  if (!bin) throw new Error(`${NAMES[provider]} is not installed on this computer.`);
  // Never over a signed-in account (security review of C16, 2026-12-20): no page can switch the user's tool to another account.
  if ((await statusOf(provider)).loggedIn) throw new Error(`${NAMES[provider]} is already signed in. To use another account, sign out in a terminal first (${provider === 'claude' ? 'claude auth logout' : 'codex logout'}).`);
  stopSignin(provider);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'proxa-signin-'));
  fs.chmodSync(dir, 0o700);
  const env = { ...process.env, NO_COLOR: '1' };
  if (provider === 'claude') env.BROWSER = relayScript(dir);
  const p = WIN && /\.cmd$/i.test(bin)
    ? spawn([bin, ...args].map(quoteWin).join(' '), { cwd: dir, windowsHide: true, shell: true, env })
    : spawn(bin, args, { cwd: dir, windowsHide: true, env });
  const s = { p, out: '', cancelled: false, prompted: false, timedOut: false };
  sessions[provider] = s;
  return new Promise((resolve, reject) => {
    let relayWait = null;
    const prompt = r => { if (s.prompted) return; s.prompted = true; clearTimeout(quiet); clearTimeout(relayWait); resolve({ provider, ...r }); };
    const check = () => {
      if (s.prompted) return;
      const r = readPrompt(provider, s.out);
      if (provider !== 'claude') { if (r) prompt(r); return; }
      const full = relayed(provider, dir);
      if (full) prompt({ url: full });
      else if (r && !relayWait) relayWait = setTimeout(() => prompt({ url: relayed(provider, dir) || r.url }), RELAY_WAIT_MS);
    };
    const quiet = setTimeout(() => { if (!s.prompted) { s.quiet = true; killTree(p); } }, PROMPT_MS).unref();
    const limit = setTimeout(() => { s.timedOut = true; killTree(p); }, SIGNIN_MS).unref();
    const read = d => { s.out = (s.out + d).slice(-20000); check(); };
    p.stdout.on('data', read);
    p.stderr.on('data', read);
    p.on('error', e => { if (!s.prompted) { s.prompted = true; reject(e); } });
    p.on('close', code => {
      clearTimeout(quiet); clearTimeout(limit); clearTimeout(relayWait);
      if (sessions[provider] === s) delete sessions[provider];
      try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* removed with the temp folder later */ }
      const words = lastWords(s.out);
      if (!s.prompted) {
        s.prompted = true;
        return reject(new Error(s.cancelled ? 'Cancelled' : s.quiet ? `${NAMES[provider]} did not show a sign-in link. ${words}`.trim() : words || `${NAMES[provider]} stopped before showing a sign-in link`));
      }
      signinEvents.emit('signin', s.cancelled ? { provider, ok: false, error: 'Cancelled', cancelled: true }
        : code === 0 ? { provider, ok: true, error: '' }
        : { provider, ok: false, error: s.timedOut ? 'The sign-in timed out after 15 minutes. Start it again.' : words || `${NAMES[provider]} sign-in failed` });
    });
  });
}

const ops = {
  async status() {
    const out = { connector: VERSION };
    await Promise.all(Object.keys(MODELS).map(async p => {
      try { out[p] = await statusOf(p); } catch (e) { out[p] = { installed: false, error: e.message }; }
    }));
    return out;
  },
  async signin({ provider } = {}) { return startSignin(provider); },
  async signinCode({ provider, code } = {}) {
    if (provider !== 'claude') throw new Error('Only Claude asks for a pasted code.');
    const c = cleanCode(code);
    if (!c) throw new Error('That does not look like a sign-in code.');
    const s = sessions.claude;
    if (!s) throw new Error('No Claude sign-in is running. Start it again.');
    s.p.stdin.write(`${c}\n`);
    return { sent: true };
  },
  async signinCancel({ provider } = {}) {
    if (!SIGNIN[provider]) throw new Error(`Unknown provider: ${provider}`);
    stopSignin(provider);
    return { cancelled: true };
  },
  async ask({ provider = 'claude', system = '', user = '', model = '' }) {
    usable(provider);
    const bin = findBin(provider);
    if (!bin) throw new Error(`${NAMES[provider]} is not installed on this computer.`);
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'proxa-'));
    fs.chmodSync(dir, 0o700);
    const sysFile = path.join(dir, 'system.txt'), outFile = path.join(dir, 'out.txt');
    if (provider === 'claude') fs.writeFileSync(sysFile, String(system), { flag: 'wx', mode: 0o600 });
    try {
      const r = await run(bin, argsFor(provider, { model, sysFile, dir, outFile }), promptFor(provider, system, user), 300000, dir);
      if (provider === 'claude') {
        let j;
        try { j = JSON.parse(r.out); } catch { throw new Error(tail(r.err || r.out) || 'Claude Code returned no output'); }
        if (j.is_error) { const msg = String(j.result || j.api_error_status || 'Claude Code error'); throw notSignedIn(provider, msg) || new Error(msg.slice(0, 400)); }
        return { text: capped(j.result || ''), usage: { input: j.usage?.input_tokens, output: j.usage?.output_tokens }, ms: j.duration_ms };
      }
      const text = provider === 'codex' ? (fs.existsSync(outFile) ? fs.readFileSync(outFile, 'utf8') : '') : r.out;
      if (r.code !== 0 || !text.trim()) { const msg = tail(r.err || r.out) || `${NAMES[provider]} returned no output`; throw notSignedIn(provider, msg) || new Error(msg); }
      return { text: capped(text.trim()) };
    } finally { fs.rmSync(dir, { recursive: true, force: true }); }
  },
};

// C15a: the program installs itself when the user opens it, and is the host when Chrome starts it.
// The Proxa extension ids allowed to talk to it: the unpacked one and the Chrome Web Store one (extension-id.json).
const EXTENSION_IDS = ['hnlbigccpgofefkmdloohacoeoadjnck', 'dkpfkjfckbebjflkdfmoidmlgdgbhpeg'];
const HOST_NAME = 'com.proxa.connector';
const BROWSERS = ['Google\\Chrome', 'Microsoft\\Edge', 'BraveSoftware\\Brave-Browser', 'Chromium'];
function modeOf(args, sea) {
  if (args.length === 1 && args[0] === '--selftest') return 'selftest';   // C18f: an update must start before it stays
  if (args.some(a => String(a).startsWith('chrome-extension://')) || !sea) return 'host';
  if (args.length === 0 || (args.length === 1 && args[0] === '--install')) return 'install';
  if (args.length === 1 && args[0] === '--uninstall') return 'uninstall';
  if (args.length === 1 && args[0] === '--update') return 'update';
  return 'help'; // never install on an argument it does not know
}
function setupPlan({ localAppData, ids = EXTENSION_IDS }) {
  const dir = path.win32.join(localAppData, 'Proxa', 'Connector');
  const exe = path.win32.join(dir, 'proxa-connector.exe');
  return {
    dir, exe, manifestPath: path.win32.join(dir, `${HOST_NAME}.json`),
    manifest: { name: HOST_NAME, description: 'Proxa Connector: lets the Proxa extension use your own Claude Code or Codex CLI sign-in', path: exe, type: 'stdio',
      allowed_origins: ids.map(id => `chrome-extension://${id}/`) },
    keys: BROWSERS.map(b => `HKCU\\Software\\${b}\\NativeMessagingHosts\\${HOST_NAME}`),
  };
}
const say = m => process.stdout.write(`${m}\n`);
async function pause() {
  if (!process.stdin.isTTY) return;
  say('\nPress Enter to close this window.');
  await new Promise(res => { process.stdin.resume(); process.stdin.once('data', res); });
}
async function install() {
  const p = setupPlan({ localAppData: process.env.LOCALAPPDATA });
  say(`Proxa Connector ${VERSION}\n`);
  fs.mkdirSync(p.dir, { recursive: true });
  try { fs.rmSync(`${p.exe}.old`, { force: true }); } catch {}
  if (path.resolve(process.execPath).toLowerCase() !== p.exe.toLowerCase()) {
    // A copy Chrome is running cannot be overwritten, but it can be moved aside.
    if (fs.existsSync(p.exe)) fs.renameSync(p.exe, `${p.exe}.old`);
    fs.copyFileSync(process.execPath, p.exe);
  }
  fs.writeFileSync(p.manifestPath, JSON.stringify(p.manifest, null, 2));
  for (const k of p.keys) execFileSync('reg', ['add', k, '/ve', '/t', 'REG_SZ', '/d', p.manifestPath, '/f'], { stdio: 'ignore' });
  say(`Installed for this Windows user in ${p.dir}`);
  say('Registered with Chrome, Edge, Brave and Chromium.\n');
  const st = await ops.status();
  let ready = 0;
  for (const t of ['claude', 'codex']) {
    const s = st[t] || {};
    if (s.installed && s.loggedIn) ready++;
    say(`  ${NAMES[t]}: ${!s.installed ? 'not found on this computer' : s.loggedIn ? 'found and signed in' : 'found, not signed in (sign in from Proxa: Profile, Models)'}`);
  }
  say(ready ? '\nDone. Close every Chrome window and open Chrome again, then open Proxa: Profile, Models.'
    : '\nDone. Close every Chrome window and open Chrome again, then open Proxa: Profile, Models, and sign in there.');
  say('It keeps itself up to date: each new version installs on its own, signed by Proxa.');
  say(`To remove it later: "${p.exe}" --uninstall`);
}
async function uninstall() {
  const p = setupPlan({ localAppData: process.env.LOCALAPPDATA });
  for (const k of p.keys) { try { execFileSync('reg', ['delete', k, '/f'], { stdio: 'ignore' }); } catch { /* not there */ } }
  fs.rmSync(p.manifestPath, { force: true });
  if (path.resolve(process.execPath).toLowerCase() === p.exe.toLowerCase()) {
    // A running program cannot delete itself: a hidden command removes the folder once this one has closed.
    spawn('cmd.exe', ['/d', '/c', `ping -n 3 127.0.0.1 >nul & rmdir /s /q "${p.dir}"`], { detached: true, stdio: 'ignore', windowsHide: true, windowsVerbatimArguments: true }).unref();
  } else fs.rmSync(p.dir, { recursive: true, force: true });
  say('Proxa Connector removed. Restart Chrome to finish.');
}

// C17: the installed program keeps itself up to date from this repository's signed GitHub releases.
const RELEASES = 'https://github.com/Vrajesh-works/agent-proxa/releases';
// The public half of the Proxa release key (ECDSA P-384 with SHA-384, SPKI DER, base64). The private half is the repository secret
// CONNECTOR_SIGNING_KEY, used only by .github/workflows/connector.yml through scripts/sign-connector.mjs.
const UPDATE_KEY = 'MHYwEAYHKoZIzj0CAQYFK4EEACIDYgAEVYSmH6eTIE3gryMbhglZDOrlezLZZA9jEnceqw0iiaM5lZ4I0xZH8LpgyoeaS6E3wuMCQ8dnXcmqz7y2g2BQmWm2Ag/ckE/97L8rKPLw9av/8XQkQGz+eS9RB0dh0PT6';
const CHECK_EVERY_MS = 6 * 3600e3, LOCK_STALE_MS = 10 * 60e3, MAX_RELEASE = 64 * 1024, MAX_PROGRAM = 300 * 2 ** 20;
const EXE_NAME = 'proxa-connector.exe';
function installedDir(execPath) {
  const p = path.win32, file = String(execPath || ''), dir = p.dirname(file);
  const ok = p.basename(file).toLowerCase() === EXE_NAME && p.basename(dir).toLowerCase() === 'connector' && p.basename(p.dirname(dir)).toLowerCase() === 'proxa';
  return ok ? dir : '';
}
const verParts = v => (/^\d+(\.\d+)*$/.test(String(v)) ? String(v).split('.').map(Number) : null);
function newer(a, b) {
  const x = verParts(a), y = verParts(b);
  if (!x || !y) return false;
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
  return false;
}
const releaseMessage = (version, sha256) => `proxa-connector\n${version}\n${sha256}`;
// A release counts only when the Proxa key signed its version and its program's SHA-256, and it is newer than this one.
function checkRelease(rel, { current = VERSION, key = UPDATE_KEY } = {}) {
  if (!rel || typeof rel !== 'object' || !verParts(rel.version) || !/^[0-9a-f]{64}$/.test(String(rel.sha256))) throw new Error('Not a Proxa release file');
  let ok = false;
  try {
    const pub = crypto.createPublicKey({ key: Buffer.from(key, 'base64'), format: 'der', type: 'spki' });
    ok = pub.asymmetricKeyType === 'ec' && pub.asymmetricKeyDetails?.namedCurve === 'secp384r1'
      && crypto.verify('sha384', Buffer.from(releaseMessage(rel.version, rel.sha256)), pub, Buffer.from(String(rel.sig || ''), 'base64'));
  } catch { ok = false; }
  if (!ok) throw new Error('The release signature is not valid');
  return newer(rel.version, current) ? { version: rel.version, sha256: rel.sha256 } : null;
}
const updateFile = dir => path.join(dir, 'update.json');
const readUpdate = dir => { try { return JSON.parse(fs.readFileSync(updateFile(dir), 'utf8')) || {}; } catch { return {}; } };
function updateDue(dir, now = Date.now()) {
  let at = NaN;
  try { at = Date.parse(JSON.parse(fs.readFileSync(updateFile(dir), 'utf8')).checked); } catch { /* never checked */ }
  return !Number.isFinite(at) || at > now || now - at >= CHECK_EVERY_MS;
}
// The versions that failed their self-test (C18f) are kept, so a broken release is never installed twice.
function markChecked(dir, now, result, bad = readUpdate(dir).bad) {
  const rec = { checked: new Date(now).toISOString(), result, ...(Array.isArray(bad) && bad.length ? { bad: bad.slice(-20) } : {}) };
  try { fs.writeFileSync(updateFile(dir), JSON.stringify(rec)); } catch (e) { log(`update record failed: ${e.message}`); }
}
// The host starts a hidden copy of itself to check, so a check never delays or fails a request.
function maybeStartUpdate({ execPath = process.execPath, now = Date.now(), spawnImpl = spawn, dirOf = installedDir } = {}) {
  try {
    const dir = dirOf(execPath);
    if (!dir || !updateDue(dir, now)) return false;
    markChecked(dir, now, 'started');
    spawnImpl(execPath, ['--update'], { detached: true, stdio: 'ignore', windowsHide: true }).unref();
    return true;
  } catch (e) { log(`update start failed: ${e.message}`); return false; }
}
// C17e: an update replaces only the program, so the host brings the manifest beside it in step with its own id list.
function syncManifest(dir) {
  try {
    if (!fs.existsSync(dir)) return false;
    const { manifest } = setupPlan({ localAppData: path.dirname(path.dirname(dir)) });
    const file = path.join(dir, `${HOST_NAME}.json`);
    let cur = null;
    try { cur = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { /* missing or unreadable: write it */ }
    const want = { ...manifest, path: path.join(dir, EXE_NAME) };
    // C18h (review V8): the store id is added when missing; the development id is never put back once it is gone.
    const store = `chrome-extension://${EXTENSION_IDS[1]}/`, have = Array.isArray(cur?.allowed_origins) ? cur.allowed_origins : null;
    const origins = have ? (have.includes(store) ? have : [...have, store]) : want.allowed_origins;
    if (cur && JSON.stringify(have) === JSON.stringify(origins)) return false;
    fs.writeFileSync(file, JSON.stringify(cur ? { ...cur, allowed_origins: origins } : want, null, 2));
    log(`manifest: allowed ${origins.length} extension ids`);
    return true;
  } catch (e) { log(`manifest sync failed: ${e.message}`); return false; }
}
function cleanupOld(dir) {
  try { for (const f of fs.readdirSync(dir)) if (f.toLowerCase().startsWith(`${EXE_NAME}.old`)) { try { fs.rmSync(path.join(dir, f), { force: true }); } catch { /* still running */ } } } catch { /* no folder */ }
}
async function fetchBytes(fetchImpl, url, max, ms) {
  const res = await fetchImpl(url, { signal: AbortSignal.timeout(ms), redirect: 'follow', headers: { 'user-agent': `proxa-connector/${VERSION}` } });
  if (!res.ok) throw new Error(`${url} answered ${res.status}`);
  if (Number(res.headers.get('content-length') || 0) > max) throw new Error(`${url} is too large`);
  const buf = Buffer.from(await res.arrayBuffer());
  if (buf.length > max) throw new Error(`${url} is too large`);
  return buf;
}
// PROXA_UPDATE_BASE exists for the end-to-end test's local release; the signature check is the same either way.
// C18f (review V6): the new program must answer --selftest with its version, within 15 seconds, before it stays.
function selftest(exe, version) {
  try { const r = spawnSync(exe, ['--selftest'], { encoding: 'utf8', timeout: 15e3, windowsHide: true }); return r.status === 0 && String(r.stdout).includes(version); } catch { return false; }
}
async function runUpdate({ dir, current = VERSION, key = UPDATE_KEY, base = process.env.PROXA_UPDATE_BASE || RELEASES,
  fetch: fetchImpl = globalThis.fetch, now = Date.now(), rename = fs.renameSync, trial = selftest } = {}) {
  const lock = path.join(dir, 'update.lock');
  try { fs.writeFileSync(lock, String(process.pid), { flag: 'wx' }); } catch {
    try {
      if (Date.now() - fs.statSync(lock).mtimeMs < LOCK_STALE_MS) return { result: 'busy' };
      fs.rmSync(lock, { force: true });
      fs.writeFileSync(lock, String(process.pid), { flag: 'wx' });
    } catch { return { result: 'busy' }; }
  }
  const exe = path.join(dir, EXE_NAME), fresh = `${exe}.new`, aside = `${exe}.old`;
  let out;
  try {
    let rel;
    try { rel = JSON.parse((await fetchBytes(fetchImpl, `${base}/latest/download/latest.json`, MAX_RELEASE, 20e3)).toString('utf8')); } catch (e) { return (out = { result: 'failed', reason: e.message }); }
    let want;
    try { want = checkRelease(rel, { current, key }); } catch (e) { return (out = { result: 'refused', reason: e.message }); }
    if (!want) return (out = { result: 'current', version: current });
    if ((readUpdate(dir).bad || []).includes(want.version)) return (out = { result: 'skipped', version: want.version, reason: 'it failed its self-test before' });
    const bytes = await fetchBytes(fetchImpl, `${base}/download/connector-v${want.version}/ProxaConnector.exe`, MAX_PROGRAM, 5 * 60e3);
    if (crypto.createHash('sha256').update(bytes).digest('hex') !== want.sha256) return (out = { result: 'refused', reason: 'The downloaded program does not have the signed SHA-256' });
    fs.writeFileSync(fresh, bytes);
    // A program moved aside by an earlier update may still be running: it cannot be deleted, but it can be renamed.
    if (fs.existsSync(aside)) { try { fs.rmSync(aside, { force: true }); } catch { rename(aside, `${aside}-${now}`); } }
    rename(exe, aside);
    try { rename(fresh, exe); } catch (e) { rename(aside, exe); throw e; }
    if (!trial(exe, want.version)) {
      fs.rmSync(exe, { force: true }); rename(aside, exe);
      return (out = { result: 'rolled-back', version: want.version, bad: true, reason: 'the new program did not pass its self-test' });
    }
    return (out = { result: 'updated', version: want.version });
  } catch (e) {
    return (out = { result: 'failed', reason: e.message });
  } finally {
    try { fs.rmSync(fresh, { force: true }); } catch { /* nothing to remove */ }
    const bad = readUpdate(dir).bad || [];
    markChecked(dir, now, out.result === 'updated' ? `updated ${out.version}` : out.result, out.bad ? [...bad, out.version] : bad);
    log(`update ${current}: ${out.result}${out.version && out.result === 'updated' ? ` to ${out.version}` : ''}${out.reason ? ` (${out.reason})` : ''}`);
    try { fs.rmSync(lock, { force: true }); } catch { /* gone */ }
  }
}

module.exports = { VERSION, MAX_REPLY, RELEASES, UPDATE_KEY, installedDir, newer, releaseMessage, checkRelease, updateDue, markChecked,
  maybeStartUpdate, cleanupOld, syncManifest, runUpdate, _fs: fs,
  MODELS, CODEX_OFF, argsFor, promptFor, pickBin, quoteWin, ops, EXTENSION_IDS, modeOf, setupPlan,
  signinArgs, safeLink, cleanCode, readPrompt, lastWords, signinEvents };

// Native messaging framing: 4-byte little-endian length + UTF-8 JSON.
function send(obj) {
  const b = Buffer.from(JSON.stringify(obj), 'utf8');
  const h = Buffer.alloc(4); h.writeUInt32LE(b.length, 0);
  process.stdout.write(Buffer.concat([h, b]));
}
function serve() {
  let buf = Buffer.alloc(0), busy = 0, ended = false;
  // A sign-in runs on a long-lived connection (C16a): its end is sent as an event, and closing the connection stops it.
  signinEvents.on('signin', ev => send({ event: 'signin', ...ev }));
  const maybeExit = () => { if (ended && !busy) { Object.keys(sessions).forEach(stopSignin); process.exit(0); } };
  process.stdin.on('data', chunk => {
    buf = Buffer.concat([buf, chunk]);
    while (buf.length >= 4) {
      const n = buf.readUInt32LE(0);
      if (buf.length < 4 + n) break;
      let msg = null;
      try { msg = JSON.parse(buf.subarray(4, 4 + n).toString('utf8')); } catch { /* answered below */ }
      buf = buf.subarray(4 + n);
      // C18l (review V12): a frame that is not a JSON object is answered with an error; the host keeps running.
      if (!msg || typeof msg !== 'object' || Array.isArray(msg)) { send({ ok: false, error: 'Bad message' }); continue; }
      busy++;
      const op = ops[msg?.op];
      (op ? op(msg.payload || {}) : Promise.reject(new Error('Unknown op')))
        .then(data => send({ id: msg.id, ok: true, data }))
        .catch(e => { log(`${msg?.op} error: ${e.message}`); send({ id: msg.id, ok: false, error: String(e.message || e) }); })
        .finally(() => { busy--; maybeExit(); });
    }
  });
  process.stdin.on('end', () => { ended = true; maybeExit(); });
}

// node:sea exists from Node 20.12; as a script (or on an older Node) the program is not a single executable.
const isSea = () => { try { return require('node:sea').isSea(); } catch { return false; } };
if (require.main === module || isSea()) {
  const mode = modeOf(process.argv.slice(2), isSea());
  if (mode === 'host') {
    const dir = installedDir(process.execPath);
    if (dir) { cleanupOld(dir); syncManifest(dir); maybeStartUpdate(); }
    serve();
  } else if (mode === 'update') {
    const dir = installedDir(process.execPath);
    (dir ? runUpdate({ dir }) : Promise.resolve()).catch(e => log(`update error: ${e.message}`)).finally(() => process.exit(0));
  } else if (mode === 'selftest') {
    say(`proxa-connector ${VERSION}`); process.exit(0);
  } else if (mode === 'help') {
    say(`Proxa Connector ${VERSION}\nOpen it with no arguments (double-click) to install it for this Windows user; run it with --uninstall to remove it.\nOnce installed it keeps itself up to date.`);
  } else (mode === 'install' ? install() : uninstall())
    .catch(e => say(`\nSomething went wrong: ${e.message}\nClose Chrome and open this file again.`))
    .then(pause).then(() => process.exit(0));
}

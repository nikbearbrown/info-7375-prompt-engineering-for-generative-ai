// C13b (docs/CONTRACT.md): which local model tools the user connected, the default and the backup. Pure. The same
// file is copied byte for byte into proxa-extension/core/models.js (a test compares them).
export const PROVIDERS = {
  claude: { name: 'Claude', by: 'Anthropic', cli: 'Claude Code', models: ['sonnet', 'opus', 'haiku'], login: 'claude auth login', install: 'https://claude.com/claude-code' },
  codex: { name: 'ChatGPT', by: 'OpenAI', cli: 'Codex CLI', models: ['default'], login: 'codex login', install: 'https://github.com/openai/codex' },
  gemini: { name: 'Gemini', by: 'Google', cli: 'Gemini CLI', models: ['default'], login: 'gemini', install: 'https://github.com/google-gemini/gemini-cli', soon: true },
};
export const MODEL_NAMES = { sonnet: 'Sonnet', opus: 'Opus', haiku: 'Haiku', default: 'Default model' };
const KEYS = Object.keys(PROVIDERS);
// A tool marked soon is listed but cannot be connected: its lock-down is not yet verified (C13a).
export const AVAILABLE = KEYS.filter(k => !PROVIDERS[k].soon);
export const label = p => PROVIDERS[p]?.name || String(p || '');

export function cleanPrefs(p) {
  if (!p || typeof p !== 'object') p = { connected: ['claude'] };
  const connected = [...new Set((Array.isArray(p.connected) ? p.connected : []).filter(k => AVAILABLE.includes(k)))];
  const def = connected.includes(p.default) ? p.default : connected[0] || '';
  const backup = connected.includes(p.backup) && p.backup !== def ? p.backup : '';
  const model = Object.fromEntries(KEYS.map(k => [k, PROVIDERS[k].models.includes(p.model?.[k]) ? p.model[k] : PROVIDERS[k].models[0]]));
  return { connected, default: def, backup, model };
}
export const DEFAULT_PREFS = cleanPrefs(undefined);

export const order = prefs => [prefs.default, prefs.backup].filter(Boolean);
export const modelOf = (prefs, provider) => prefs.model?.[provider] || PROVIDERS[provider]?.models[0];

// The default answers; only if that call fails does the same request go once to the backup. A reply that fails the
// truthfulness check is not a failure here: the caller repairs it with the same model.
export async function askWith(prefs, call) {
  const list = order(prefs), errors = [];
  if (!list.length) throw new Error('No model connected. Open Profile, Models and connect one.');
  for (const provider of list) {
    const model = modelOf(prefs, provider);
    try {
      const text = await call(provider, model);
      return { text, provider, model, fellBack: errors.length > 0, errors };
    } catch (e) { errors.push({ provider, message: String(e?.message || e) }); }
  }
  throw new Error(errors.map(e => `${label(e.provider)}: ${e.message}`).join(' '));
}

// C16b: a sign-in link from a model tool is shown only if it is https on that tool's own sign-in site, and a code the
// user pastes from Claude's page is passed on only if it looks like one. The connector applies the same rule.
export const SIGNIN_HOSTS = { claude: ['claude.ai', 'claude.com', 'anthropic.com'], codex: ['auth.openai.com', 'chatgpt.com', 'openai.com'] };
export function signinLink(provider, url) {
  try {
    const u = new URL(url);
    return u.protocol === 'https:' && !u.username && !u.password && (SIGNIN_HOSTS[provider] || []).some(h => u.hostname === h || u.hostname.endsWith(`.${h}`)) ? u.href : '';
  } catch { return ''; }
}
export function cleanSigninCode(code) {
  const c = String(code ?? '').trim();
  return c.length <= 2000 && /^[\w\-#.~%+=/]+$/.test(c) ? c : '';
}

// C15c: the oldest Proxa Connector this Proxa works with. Raise it whenever the app or the extension needs a new
// connector op (0.7.1: the sign-in of C16 and its security fix; 0.8.0: the first that updates itself, C17d). An older
// one is reported as out of date, with the download button, instead of failing later.
export const CONNECTOR_MIN = '0.8.0';
export function olderThan(version, min) {
  const parts = v => (/^\d+(\.\d+)*$/.test(String(v)) ? String(v).split('.').map(Number) : null);
  const a = parts(version), b = parts(min);
  if (!a) return true;
  for (let i = 0; i < Math.max(a.length, b.length); i++) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) < (b[i] || 0);
  return false;
}

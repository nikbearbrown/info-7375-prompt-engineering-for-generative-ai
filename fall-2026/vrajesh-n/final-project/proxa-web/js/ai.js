// The model behind every resume, repair, master import and chat (C13b): the user's own tools on this computer (Claude
// Code, Codex CLI) through the Proxa extension and connector, default first, backup on failure; or the
// labelled Replay model in test mode. No key or credential is ever in the page.
import { getSettings } from './db.js';
import * as bridge from './bridge.js';
import { replay } from './replay.js';
import { cleanPrefs, askWith, order } from './core/models.js';

let extInfo; // result of ping, cached until connection() runs again
export async function connection() {
  extInfo = await bridge.detect();
  const s = await getSettings(), prefs = cleanPrefs(s.models), tools = extInfo?.tools || {};
  const usable = p => !!(tools[p]?.installed && tools[p]?.loggedIn);
  return { replay: s.provider === 'replay', extension: !!extInfo, connector: !!extInfo?.connector, error: extInfo?.error || '', tools, prefs,
    ready: s.provider === 'replay' || order(prefs).some(usable), usable };
}

// Returns { text, provider, model, fellBack, errors } so the Agent session can record which model answered.
export async function ask({ system, user, max_tokens = 4000 }) {
  const s = await getSettings();
  if (s.provider === 'replay') return { text: await replay({ system, user }, { fabricate: s.fabricate }), provider: 'replay', model: '', fellBack: false, errors: [] };
  if (extInfo === undefined) extInfo = await bridge.detect();
  if (!extInfo) throw new Error('Proxa cannot reach its Chrome extension in this browser. Your models run on this computer through the Proxa extension and the Proxa Connector; Profile, Models shows how to add them.');
  return askWith(cleanPrefs(s.models), (provider, model) => bridge.call('ask', { provider, model, max_tokens, system, user }, 600000).then(r => r.text));
}

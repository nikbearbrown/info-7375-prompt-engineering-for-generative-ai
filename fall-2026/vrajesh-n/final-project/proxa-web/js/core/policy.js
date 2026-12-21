// C3 permission policy (docs/CONTRACT.md). The loop can only reach tools through the function guard() returns.
// A tool runs only if it is on the allow list AND not on the never-list; every attempt is logged either way.
// A tool name is split into words (snake_case, kebab-case, camelCase, digits) and denied if any word starts with a
// never-verb (review R19). ponytail: name-based; a harmful tool with an innocent name is stopped only by the allow list.
const VERBS = ['apply', 'submit', 'send', 'email', 'mail', 'message', 'post', 'reply', 'publish', 'upload', 'login', 'logon', 'signin', 'delete'];
export const words = name => String(name).replace(/([a-z0-9])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z]+/).filter(Boolean);
export const NEVER = { test: name => words(name).some(w => VERBS.some(v => w.startsWith(v))) };

export class PolicyError extends Error { constructor(m) { super(m); this.name = 'PolicyError'; } }

export function guard(impls, allow, log = []) {
  return async function invoke(name, ...args) {
    const allowed = allow.includes(name) && !NEVER.test(name) && typeof impls[name] === 'function';
    const entry = { tool: name, allowed, at: Date.now() };
    log.push(entry);
    if (!allowed) throw new PolicyError(NEVER.test(name) ? `"${name}" is on the never-list` : `"${name}" is not an allowed tool`);
    try { return await impls[name](...args); }
    catch (e) { entry.error = String(e?.message || e).slice(0, 200); throw e; }
  };
}

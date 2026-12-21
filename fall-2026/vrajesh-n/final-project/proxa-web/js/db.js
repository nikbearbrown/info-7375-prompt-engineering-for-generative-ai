// Local-only storage (IndexedDB). Nothing here ever leaves the browser. Each signed-in account has its own database,
// proxa-<userId>. kv holds: master (confirmed master resume), draft (unconfirmed upload), criteria, settings, seen
// (job keys already tailored), runs (the audit log of every loop run). jobs holds one record per job the loop saved.
let _db, dbName = 'proxa';
export function useUser(id) { closeDb(); dbName = 'proxa-' + id; }
function closeDb() { if (_db) _db.then(d => d.close()).catch(() => {}); _db = null; }
const open = () => (_db ??= new Promise((res, rej) => {
  const r = indexedDB.open(dbName, 1);
  r.onupgradeneeded = () => { r.result.createObjectStore('kv'); r.result.createObjectStore('jobs', { keyPath: 'id' }); };
  r.onsuccess = () => res(r.result);
  r.onerror = () => rej(r.error);
}));
const tx = async (store, mode, fn) => {
  const d = await open();
  return new Promise((res, rej) => {
    const t = d.transaction(store, mode);
    const o = fn(t.objectStore(store));
    t.oncomplete = () => res(o?.result);
    t.onerror = () => rej(t.error);
  });
};
export const kvGet = async (k, def) => (await tx('kv', 'readonly', s => s.get(k))) ?? def;
export const kvSet = (k, v) => tx('kv', 'readwrite', s => s.put(v, k));
export const jobsAll = async () => ((await tx('jobs', 'readonly', s => s.getAll())) || []).sort((a, b) => b.added - a.added);
export const jobGet = id => tx('jobs', 'readonly', s => s.get(id));
export const jobPut = j => tx('jobs', 'readwrite', s => s.put(j));

export const DEFAULT_SETTINGS = { provider: 'local', fabricate: false, bannedWords: 'spearheaded, leveraged, utilized, synergized, robust, seamless' };
export const getSettings = async () => ({ ...DEFAULT_SETTINGS, ...(await kvGet('settings', {})) });

// Deletes this account's whole database: master, uploads' text, jobs, decisions and run logs.
export async function wipeAll() {
  const d = await open(); _db = null; d.close();
  await new Promise(res => { const r = indexedDB.deleteDatabase(dbName); r.onsuccess = r.onerror = r.onblocked = () => res(); });
}

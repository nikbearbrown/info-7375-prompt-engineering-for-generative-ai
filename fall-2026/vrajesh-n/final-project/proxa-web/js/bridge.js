// Talks to the Proxa Chrome extension through its content script (window.postMessage).
const pending = new Map();
window.addEventListener('message', e => {
  if (e.source !== window || e.data?.proxa !== 'ext-res') return;
  pending.get(e.data.id)?.(e.data);
  pending.delete(e.data.id);
});
export function call(op, payload = {}, timeout = 150000) {
  return new Promise((res, rej) => {
    const id = crypto.randomUUID();
    const t = setTimeout(() => { pending.delete(id); rej(new Error('Proxa extension not responding')); }, timeout);
    pending.set(id, d => { clearTimeout(t); d.ok ? res(d.data) : rej(new Error(d.error || 'Extension error')); });
    window.postMessage({ proxa: 'ext-req', id, op, payload }, location.origin);
  });
}
export async function detect() {
  try { await call('here', {}, 1000); } catch { return null; }   // no extension: answer fast
  try { return await call('ping', {}, 10000); } catch { return null; }
}

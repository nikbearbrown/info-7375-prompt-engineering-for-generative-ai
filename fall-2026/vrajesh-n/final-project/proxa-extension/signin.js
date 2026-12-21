// C16b: the extension's own sign-in tab. It alone receives the tool's sign-in link and one-time code (op `signin`,
// extension pages only); the Proxa web page only opens this tab and learns how the sign-in ended (op `signinPage`).
import { PROVIDERS, signinLink } from './core/models.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const send = (op, payload) => chrome.runtime.sendMessage({ op, payload }).then(r => { if (!r?.ok) throw new Error(r?.error || 'Error'); return r.data; });
const EXT = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M18 15V6H9"/></svg>';
const p = new URLSearchParams(location.search).get('p');
const P = PROVIDERS[p] && !PROVIDERS[p].soon ? PROVIDERS[p] : null;

function draw(v) {
  const box = $('si');
  if (!P) { box.innerHTML = '<p class="bad">This sign-in link is not one Proxa made.</p>'; return; }
  const wait = `<p class="si-wait"><span class="spin"></span>Waiting for you to finish signing in<button type="button" class="linkish" id="si-x">Cancel</button></p>`;
  const again = label => `<button id="si-again">${label}</button>`;
  if (v.state === 'starting') box.innerHTML = `<p class="si-wait" style="margin:0;padding:0;border:0"><span class="spin"></span>Starting ${esc(P.cli)}'s sign-in</p>`;
  else if (v.state === 'waiting') {
    const url = signinLink(p, v.url);
    const open = `<a class="si-open" href="${esc(url)}" target="_blank" rel="noopener noreferrer" id="si-open">Open sign-in page${EXT}</a>`;
    box.innerHTML = `<ol class="si-steps">${p === 'codex'
      ? `<li><span class="n">1</span><div><b>Open ${esc(P.by)}'s sign-in page</b>${open}</div></li>
         <li><span class="n">2</span><div><b>Enter this code there</b><div class="si-code"><code id="si-code">${esc(v.code)}</code><button class="sec" id="si-copy">Copy</button></div><span class="mut">It works once and expires in 15 minutes.</span></div></li>`
      : `<li><span class="n">1</span><div><b>Sign in on ${esc(P.by)}'s page</b>${open}<span class="mut">This tab notices when you are done.</span></div></li>
         <li><span class="n">2</span><div><b>The page shows a code instead?</b><form class="si-paste" id="si-paste" autocomplete="off"><input aria-label="Code from ${esc(P.by)}'s page" placeholder="Paste the code" spellcheck="false"><button>Use code</button></form></div></li>`}</ol>${wait}`;
  } else if (v.state === 'done') box.innerHTML = `<div class="si-end"><p class="ok">Signed in to ${esc(P.cli)}</p><p class="mut">Taking you back to Proxa.</p></div>`;
  else if (v.state === 'failed') box.innerHTML = `<div class="si-end"><p class="bad">The sign-in did not finish</p><p class="mut">${esc(v.error)}</p></div>${again('Try again')}`;
  else box.innerHTML = `<div class="si-end"><p class="warn">This sign-in was stopped</p><p class="mut">Start it again when you are ready.</p></div>${again('Start again')}`;

  $('si-x') && ($('si-x').onclick = () => send('signin', { action: 'cancel', provider: p }).catch(() => {}));
  $('si-again') && ($('si-again').onclick = () => { draw({ state: 'starting' }); send('signin', { action: 'start', provider: p }).catch(() => {}).then(tick); });
  $('si-copy') && ($('si-copy').onclick = e => navigator.clipboard.writeText(v.code).then(() => { e.target.textContent = 'Copied'; }));
  $('si-paste') && ($('si-paste').onsubmit = async e => {
    e.preventDefault();
    const input = e.target.querySelector('input'), btn = e.target.querySelector('button');
    btn.disabled = true;
    try { await send('signin', { action: 'code', provider: p, code: input.value }); input.value = ''; btn.textContent = 'Sent'; }
    catch (err) { btn.disabled = false; input.setCustomValidity(err.message); input.reportValidity(); input.oninput = () => input.setCustomValidity(''); }
  });
}

let last = '';
async function tick() {
  let v;
  try { v = await send('signin', { action: 'state' }); } catch (e) { v = { state: 'failed', error: e.message }; }
  if (v.provider && v.provider !== p) v = { state: 'cancelled' };   // another sign-in took its place
  const key = [v.state, v.url, v.code, v.error].join('|');
  if (key !== last) { last = key; draw(v); }
  if (v.state === 'starting' || v.state === 'waiting') setTimeout(tick, 1000);
}

if (P) { document.title = `Sign in with ${P.name} · Proxa`; $('si-h').textContent = `Sign in with ${P.name}`; $('si-sub').textContent = `${P.cli}, with your own ${P.by} account.`; }
tick();

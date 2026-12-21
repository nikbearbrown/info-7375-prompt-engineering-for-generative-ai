// Renders a tailored resume to an HTML fragment. Facts that must never change (name, contact, company, title, dates,
// education) are copied from the master; the model only supplies the summary, bullet text, order and skill selection.
// Every value is escaped, so model output can never become markup.
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ul = bs => bs.length ? `<ul>${bs.map(b => `<li>${esc(b.text)}</li>`).join('')}</ul>` : '';

export function renderResume(master, t) {
  // C18a: a bullet is shown only under the master entry it came from (its src is one of that entry's bullets).
  const pick = (kind, list) => (t[kind] || []).map(e => { const m = list.find(x => x.id === e.id);
    return [m, (e.bullets || []).filter(b => (m?.bullets || []).some(x => x.id === b?.src))]; }).filter(([m]) => m);
  const contact = [master.email, master.phone, master.location, master.links].filter(Boolean).map(esc).join(' | ');
  const exp = pick('experience', master.experience || []).map(([m, bs]) =>
    `<h3>${esc(m.title)}, ${esc(m.company)}<span class="r">${esc(m.dates)}${m.location ? ' | ' + esc(m.location) : ''}</span></h3>${ul(bs)}`).join('');
  const proj = pick('projects', master.projects || []).map(([m, bs]) =>
    `<h3>${esc(m.name)}${m.stack ? ` <span class="s">${esc(m.stack)}</span>` : ''}</h3>${ul(bs)}`).join('');
  const edu = (master.education || []).map(e => `<h3>${esc(e.degree)}, ${esc(e.school)}<span class="r">${esc(e.dates)}</span></h3>`).join('');
  return [
    `<h1>${esc(master.name)}</h1><p class="contact">${contact}</p>`,
    t.summary ? `<h2>Summary</h2><p>${esc(t.summary)}</p>` : '',
    exp ? `<h2>Experience</h2>${exp}` : '',
    proj ? `<h2>Projects</h2>${proj}` : '',
    (t.skills || []).length ? `<h2>Skills</h2><p>${t.skills.map(esc).join(', ')}</p>` : '',
    edu ? `<h2>Education</h2>${edu}` : '',
  ].join('');
}

// Full printable page. No scripts: printing is done by the app's own window, never by this document.
export function printable(html, title) {
  const css = 'body{font:10.5pt/1.35 Georgia,serif;margin:.5in;color:#000}h1{font-size:19pt;margin:0;text-align:center}.contact{text-align:center;margin:2px 0 8px;font-size:9.5pt}h2{font-size:11pt;border-bottom:1px solid #000;margin:10px 0 4px;text-transform:uppercase}h3{font-size:10.5pt;margin:6px 0 0;display:flex;gap:8px}h3 .r{margin-left:auto;font-weight:400;white-space:nowrap}h3 .s{font-weight:400;font-style:italic}@media(max-width:560px){h3{display:block}h3 .r{display:block;margin:0;white-space:normal}}ul{margin:2px 0 4px 18px;padding:0}li{margin:0 0 2px}p{margin:2px 0}@page{margin:0}';
  return `<!doctype html><html><head><meta charset="utf-8"><title>${esc(title)}</title><style>${css}</style></head><body>${html}</body></html>`;
}

// C6a (docs/CONTRACT.md): the approved resume as a real PDF file, built from the same master and tailored resume as
// renderResume (core/render.js) and in the same order, so the file says what the approved HTML says. The test reads it
// back with pdf.js. ponytail: standard Helvetica with WinAnsi encoding and no embedded font. A character outside it
// throws instead of being dropped; embed a font if non-Latin names matter.

// Advance widths (1/1000 em) of Helvetica and Helvetica-Bold for ASCII 32..126, from Adobe's standard AFM metrics.
const AFM = {
  F1: '278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584',
  F2: '278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584',
};
for (const f in AFM) { AFM[f] = AFM[f].split(' ').map(Number); if (AFM[f].length !== 95) throw new Error(`AFM table ${f} is broken`); }
// Unicode characters WinAnsi has outside Latin-1 (curly quotes, bullet, dashes, ellipsis, euro, trademark).
const WIN = { 0x20ac: 0x80, 0x2026: 0x85, 0x2018: 0x91, 0x2019: 0x92, 0x201c: 0x93, 0x201d: 0x94, 0x2022: 0x95, 0x2013: 0x96, 0x2014: 0x97, 0x2122: 0x99 };
const code = ch => {
  const c = ch.codePointAt(0);
  if ((c >= 32 && c <= 126) || (c >= 0xa0 && c <= 0xff)) return c;
  if (WIN[c]) return WIN[c];
  throw new Error(`The PDF font cannot show "${ch}". Use Download PDF for this resume instead.`);
};
const clean = s => String(s ?? '').normalize('NFC').replace(/\s+/g, ' ').trim();
const width = (s, f, size) => [...s].reduce((w, ch) => { const c = code(ch); return w + (c < 127 ? AFM[f][c - 32] : c === 0x95 ? 350 : 556); }, 0) * size / 1000;
// A PDF string literal: escape \ ( ) and write every byte above 126 in octal, so the file stays plain ASCII.
const lit = s => [...s].map(ch => { const c = code(ch); return '\\()'.includes(ch) ? '\\' + ch : c > 126 ? '\\' + c.toString(8).padStart(3, '0') : ch; }).join('');

function wrap(s, f, size, w) {
  const lines = []; let cur = '';
  for (let word of clean(s).split(' ').filter(Boolean)) {
    while (width(word, f, size) > w) {   // a word wider than the line (a long URL) is cut, never left past the edge
      let n = word.length; while (n > 1 && width(word.slice(0, n), f, size) > w) n--;
      if (cur) { lines.push(cur); cur = ''; }
      lines.push(word.slice(0, n)); word = word.slice(n);
    }
    const next = cur ? `${cur} ${word}` : word;
    if (cur && width(next, f, size) > w) { lines.push(cur); cur = word; } else cur = next;
  }
  if (cur) lines.push(cur);
  return lines;
}

const PW = 612, PH = 792, M = 42, W = PW - 2 * M;   // US Letter, 0.58 in margins

export function resumePdf(master, t) {
  const pages = []; let ops = [], y = PH - M;
  const need = h => { if (y - h < M) { pages.push(ops); ops = []; y = PH - M; } };
  const text = (s, x, f, size) => ops.push(`BT /${f} ${size} Tf ${x.toFixed(2)} ${y.toFixed(2)} Td (${lit(s)}) Tj ET`);
  const para = (s, f, size, lead, { x = M, w = W, center = false } = {}) => {
    for (const line of wrap(s, f, size, w)) { need(lead); y -= lead; text(line, center ? M + (W - width(line, f, size)) / 2 : x, f, size); }
  };
  const heading = h => {
    need(46); y -= 20; text(h.toUpperCase(), M, 'F2', 10.5);
    y -= 3.5; ops.push(`0.6 w ${M} ${y.toFixed(2)} m ${PW - M} ${y.toFixed(2)} l S`); y -= 1;
  };
  // A left part in bold and a right part in regular (dates; or a project's stack), on one line when they fit.
  const entry = (left, right, rightAlign) => {
    left = clean(left); right = clean(right); y -= 3;
    const lw = width(left, 'F2', 10), rw = width(right, 'F1', 9.5);
    if (lw + rw + 12 > W) { para(left, 'F2', 10, 13); if (right) para(right, 'F1', 9.5, 12.5); return; }
    need(13); y -= 13; text(left, M, 'F2', 10);
    if (right) text(right, rightAlign ? PW - M - rw : M + lw + 5, 'F1', 9.5);
  };
  const bullets = bs => {
    for (const b of bs) wrap(b.text, 'F1', 9.5, W - 14).forEach((line, i) => {
      need(12.5); y -= 12.5;
      if (i === 0) text('\u2022', M + 3, 'F1', 9.5);
      text(line, M + 14, 'F1', 9.5);
    });
  };

  // Same sections, same order and same conditions as renderResume.
  const pick = (kind, list) => (t[kind] || []).map(e => [list.find(m => m.id === e.id), e.bullets || []]).filter(([m]) => m);
  para(master.name, 'F2', 18, 22, { center: true });
  para([master.email, master.phone, master.location, master.links].filter(Boolean).join(' | '), 'F1', 9.5, 13, { center: true });
  if (t.summary) { heading('Summary'); para(t.summary, 'F1', 9.5, 12.5); }
  const exp = pick('experience', master.experience || []);
  if (exp.length) { heading('Experience'); for (const [m, bs] of exp) { entry(`${m.title}, ${m.company}`, `${m.dates}${m.location ? ' | ' + m.location : ''}`, true); bullets(bs); } }
  const proj = pick('projects', master.projects || []);
  if (proj.length) { heading('Projects'); for (const [m, bs] of proj) { entry(m.name, m.stack, false); bullets(bs); } }
  if ((t.skills || []).length) { heading('Skills'); para(t.skills.join(', '), 'F1', 9.5, 12.5); }
  if ((master.education || []).length) { heading('Education'); for (const e of master.education) entry(`${e.degree}, ${e.school}`, e.dates, true); }
  pages.push(ops);

  const objs = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    `<< /Type /Pages /Kids [${pages.map((_, i) => `${5 + 2 * i} 0 R`).join(' ')}] /Count ${pages.length} >>`,
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
  ];
  pages.forEach((p, i) => {
    const s = p.join('\n');
    objs.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PW} ${PH}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${6 + 2 * i} 0 R >>`,
      `<< /Length ${s.length} >>\nstream\n${s}\nendstream`);
  });
  let out = '%PDF-1.4\n'; const offs = [];
  objs.forEach((o, i) => { offs.push(out.length); out += `${i + 1} 0 obj\n${o}\nendobj\n`; });
  const xref = out.length;
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n` + offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')
    + `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return new TextEncoder().encode(out);   // plain ASCII, so string length equals byte length and the offsets hold
}

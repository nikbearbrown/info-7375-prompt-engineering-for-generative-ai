// Writes proxa-web/sample/alex-rivera-resume.pdf: the fictional sample resume (js/demo.js) as a plain one-page PDF,
// so the upload step can be tried with a real file. Run: node scripts/sample-pdf.js
import { writeFileSync, mkdirSync } from 'node:fs';
import { DEMO_RESUME_TEXT } from '../proxa-web/js/demo.js';

const esc = s => s.replace(/[\\()]/g, m => '\\' + m);
// Lines are wrapped at 90 characters: text past the page edge is not extracted by pdf.js.
const wrap = l => l.length <= 90 ? [l] : [l.slice(0, l.lastIndexOf(' ', 90)), ...wrap(l.slice(l.lastIndexOf(' ', 90) + 1))];
const content = 'BT /F1 10 Tf 50 760 Td 13 TL ' + DEMO_RESUME_TEXT.split('\n').flatMap(wrap).map(l => `(${esc(l)}) Tj T*`).join(' ') + ' ET';
const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
  '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
  '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', `<< /Length ${content.length} >>\nstream\n${content}\nendstream`];
let out = '%PDF-1.4\n'; const offs = [];
objs.forEach((o, i) => { offs.push(out.length); out += `${i + 1} 0 obj\n${o}\nendobj\n`; });
const xref = out.length;
out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n` + offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')
  + `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
const dir = new URL('../proxa-web/sample/', import.meta.url);
mkdirSync(dir, { recursive: true });
writeFileSync(new URL('alex-rivera-resume.pdf', dir), out, 'latin1');
console.log(`wrote proxa-web/sample/alex-rivera-resume.pdf (${out.length} bytes)`);

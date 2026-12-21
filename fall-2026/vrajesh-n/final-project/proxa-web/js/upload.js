// Turns an uploaded resume into plain text, in the browser. The file itself is never stored or sent anywhere.
// PDF: pdf.js (vendored, Apache-2.0). DOCX: a DOCX is a zip; we read word/document.xml with the browser's own
// DecompressionStream, no library. TXT/MD: read as text.
const PDFJS = '../vendor/pdfjs-4.10.38/';

export async function extractText(file) {
  const name = (file.name || '').toLowerCase();
  if (file.size > 10 * 1024 * 1024) throw new Error('That file is over 10 MB. Upload the resume itself.');
  if (name.endsWith('.pdf') || file.type === 'application/pdf') return pdfText(await file.arrayBuffer());
  if (name.endsWith('.docx')) return docxText(await file.arrayBuffer());
  if (/\.(txt|md)$/.test(name) || file.type.startsWith('text/')) return (await file.text()).trim();
  throw new Error('Upload a PDF, DOCX or TXT file, or paste the text.');
}

async function pdfText(buf) {
  const pdfjs = await import(new URL(PDFJS + 'pdf.min.mjs', import.meta.url).href);
  pdfjs.GlobalWorkerOptions.workerSrc = new URL(PDFJS + 'pdf.worker.min.mjs', import.meta.url).href;
  const doc = await pdfjs.getDocument({ data: new Uint8Array(buf), isEvalSupported: false }).promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const c = await (await doc.getPage(i)).getTextContent();
    pages.push(c.items.map(it => it.str + (it.hasEOL ? '\n' : ' ')).join(''));
  }
  return pages.join('\n').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

// Minimal zip reader: find one entry by name through the central directory, inflate it if needed.
async function zipEntry(buf, wanted) {
  const v = new DataView(buf), dec = new TextDecoder();
  let eocd = -1;
  for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 65557); i--) if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error('This DOCX file looks damaged.');
  let p = v.getUint32(eocd + 16, true);
  for (let n = v.getUint16(eocd + 10, true); n > 0; n--) {
    if (v.getUint32(p, true) !== 0x02014b50) break;
    const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true);
    const nameLen = v.getUint16(p + 28, true), extra = v.getUint16(p + 30, true), comment = v.getUint16(p + 32, true), local = v.getUint32(p + 42, true);
    const name = dec.decode(new Uint8Array(buf, p + 46, nameLen));
    if (name === wanted) {
      const start = local + 30 + v.getUint16(local + 26, true) + v.getUint16(local + 28, true);
      const data = new Uint8Array(buf, start, size);
      if (method === 0) return dec.decode(data);
      if (method !== 8) throw new Error('This DOCX uses an unsupported compression.');
      return new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
    }
    p += 46 + nameLen + extra + comment;
  }
  throw new Error('This file is not a Word document.');
}

export async function docxText(buf) {
  const xml = await zipEntry(buf, 'word/document.xml');
  return xml.replace(/<w:tab\/>/g, '\t').replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&')
    .replace(/\n{3,}/g, '\n\n').trim();
}

// The checks' own view of the source (EVIDENCE-MATRIX.md). It reads the RAW board response and
// has its own entity decoder and tag stripper: it imports nothing from src/text.mjs or
// src/normalize.mjs, which produced the text the claim generator saw. A decoding bug on the
// generator side therefore shows up as a quote that cannot be found, instead of being shared.
const NAMED = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', ndash: '–', mdash: '—', lsquo: '‘', rsquo: '’', ldquo: '“', rdquo: '”', hellip: '…', bull: '•', middot: '·', eacute: 'é', copy: '©', reg: '®', trade: '™' };

function decodeOnce(s) {
  return s.replace(/&(#x[0-9a-f]+|#[0-9]+|[a-z]+);/gi, (m, e) => {
    if (e[0] === '#') {
      const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return Number.isFinite(n) && n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : m;
    }
    return NAMED[e.toLowerCase()] ?? m;
  });
}
// Decode until stable (Greenhouse content is HTML that was escaped once more), at most 3 times.
function decode(s) {
  let cur = String(s ?? '');
  for (let i = 0; i < 3; i++) { const next = decodeOnce(cur); if (next === cur) break; cur = next; }
  return cur;
}
const collapse = s => s.replace(/[\s\u00a0\u2028\u2029]+/g, ' ').trim();
const stripTags = s => s.replace(/<\s*(br|\/?p|\/?li|\/?div|\/?h[1-6]|\/?ul|\/?ol|\/?tr)\b[^>]*>/gi, ' ').replace(/<[^>]*>/g, '');

export function htmlToText(html) {
  return collapse(decode(stripTags(decode(html))));
}

export function normalizeQuote(q) {
  return collapse(decode(String(q ?? '')));
}

export function rawItem(body, system, id) {
  const items = system === 'greenhouse' ? body?.jobs : system === 'lever' ? body : null;
  if (!Array.isArray(items)) return null;
  return items.find(x => String(x?.id) === String(id)) ?? null;
}

export function sourceText(system, item) {
  if (system === 'greenhouse') return htmlToText(item?.content ?? '');
  if (system === 'lever') {
    const parts = [item?.openingPlain, item?.descriptionPlain, ...(Array.isArray(item?.lists) ? item.lists.flatMap(l => [l?.text, htmlToText(l?.content ?? '')]) : []), item?.additionalPlain];
    return collapse(parts.filter(p => typeof p === 'string' && p.trim()).map(p => collapse(decode(p))).join(' '));
  }
  throw new Error(`unknown system ${system}`);
}

const str = v => (typeof v === 'string' && v.trim() ? v.trim() : null);
export function structured(system, item) {
  if (system === 'greenhouse') {
    const loc = str(item?.location?.name);
    return { location: loc, allLocations: loc ? [loc] : [], workplaceType: null };
  }
  const c = item?.categories ?? {};
  const all = Array.isArray(c.allLocations) ? c.allLocations.map(str).filter(Boolean) : [];
  const loc = str(c.location);
  return { location: loc, allLocations: all.length ? all : loc ? [loc] : [], workplaceType: str(item?.workplaceType) };
}

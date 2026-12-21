// C8a (docs/CONTRACT.md): reads the job posting on the current tab, only when the user clicks "Read this job" in the
// Proxa side panel. proxaSnapshot runs in the page and only reads it (no clicks, no typing, nothing sent anywhere);
// proxaReadJob runs in the side panel and turns the snapshot into a job: a schema.org JobPosting first, the page text
// as a fallback marked from:'page'. Nothing is stored until the user clicks "Tailor in Proxa". Tested in node.
(() => {
  const CAP = { title: 200, company: 200, location: 200, description: 30000 };
  const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
  const code = (n, base) => { const c = parseInt(n, base); return Number.isFinite(c) && c > 0 && c <= 0x10ffff ? String.fromCodePoint(c) : ' '; };
  const decode = s => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) =>
    e[0] !== '#' ? ENT[e.toLowerCase()] ?? m : /^#x/i.test(e) ? code(e.slice(2), 16) : code(e.slice(1), 10));
  const tidy = s => s.replace(/\r/g, '').replace(/[ \t\f\v\u00a0]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  // Postings often carry escaped HTML: decode, drop the tags (paragraphs and headings end with a blank line, list items
  // become "- " lines), decode once more, and remove any angle bracket that is left, so no markup survives.
  const plainText = html => tidy(decode(decode(String(html || ''))
    .replace(/<\s*\/(p|h\d|ul|ol)\s*>/gi, '\n\n').replace(/<\s*(br|\/div|\/tr)\s*\/?>/gi, '\n').replace(/<li[^>]*>/gi, '\n- ').replace(/<[^>]*>/g, ' ')).replace(/[<>]/g, ' '))
    .replace(/\n{2,}- /g, '\n- ');
  const line = (s, n) => plainText(s).replace(/\s+/g, ' ').slice(0, n);

  const typeIs = (node, t) => [].concat(node?.['@type'] || []).includes(t);
  function findPosting(value, depth = 0) {
    if (!value || typeof value !== 'object' || depth > 6) return null;
    if (Array.isArray(value)) { for (const v of value) { const p = findPosting(v, depth + 1); if (p) return p; } return null; }
    if (typeIs(value, 'JobPosting')) return value;
    return findPosting(value['@graph'], depth + 1);
  }
  const nameOf = v => (typeof v === 'string' ? v : v?.name || '');
  function placeOf(p) {
    const parts = [];
    for (const loc of [].concat(p.jobLocation || [])) {
      const a = loc?.address;
      const s = typeof a === 'string' ? a : a ? [a.addressLocality, a.addressRegion, nameOf(a.addressCountry)].filter(Boolean).join(', ') : nameOf(loc);
      if (s && !parts.includes(s)) parts.push(s);
    }
    if (/telecommute/i.test(p.jobLocationType || '')) parts.push('Remote');
    return parts.join('; ');
  }

  function readJob(s) {
    let url;
    try { url = new URL(s.url); } catch { return null; }
    if (url.protocol !== 'https:') return null;
    let posting = null;
    for (const block of (s.jsonld || []).slice(0, 20)) {
      try { posting = findPosting(JSON.parse(block)); } catch { posting = null; }
      if (posting) break;
    }
    const pageText = plainText(s.text).slice(0, CAP.description);
    const fromPosting = posting ? plainText(posting.description).slice(0, CAP.description) : '';
    const fromJsonld = fromPosting.length >= 200;
    const job = {
      title: line(posting?.title || s.h1 || s.ogTitle || s.title, CAP.title),
      company: line(nameOf(posting?.hiringOrganization) || s.siteName || url.hostname, CAP.company),
      location: posting ? line(placeOf(posting), CAP.location) : '',
      description: fromJsonld ? fromPosting : pageText,
      url: url.href,
      from: fromJsonld ? 'jsonld' : 'page',
    };
    const posted = Date.parse(posting?.datePosted);
    if (Number.isFinite(posted)) job.posted = posted;
    if (!job.title || job.description.length < 200) return null;
    return job;
  }

  // Runs in the job's tab (injected by sidepanel.js). Reads only.
  function snapshot() {
    const meta = p => document.querySelector(`meta[property="${p}"], meta[name="${p}"]`)?.content || '';
    const main = document.querySelector('main, [role="main"], article');
    const text = (main && main.innerText.length >= 200 ? main : document.body)?.innerText || '';
    return {
      url: location.href, title: document.title, h1: document.querySelector('h1')?.innerText.trim() || '',
      siteName: meta('og:site_name'), ogTitle: meta('og:title'),
      jsonld: [...document.querySelectorAll('script[type="application/ld+json"]')].slice(0, 20).map(n => n.textContent.slice(0, 200000)),
      text: text.slice(0, 60000),
    };
  }

  Object.assign(globalThis, { proxaReadJob: readJob, proxaSnapshot: snapshot });
})();

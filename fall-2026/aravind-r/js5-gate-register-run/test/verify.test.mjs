// Phase 2 checks against the source (EVIDENCE-MATRIX.md). Postings here are SYNTHETIC, shaped
// like the raw Greenhouse and Lever responses (Greenhouse content is HTML-escaped HTML).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { sourceText, normalizeQuote, structured, rawItem } from '../src/verify/source.mjs';
import { groundQuote, checkSponsorshipClaim } from '../src/verify/quote.mjs';
import { payNumbers, checkPayClaim } from '../src/verify/pay.mjs';
import { checkLocationClaim } from '../src/verify/location.mjs';
import { verifyClaims } from '../src/verify/claims.mjs';
import { checkEdge } from '../src/edges.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const esc = html => html.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const GH = {
  id: 101, title: 'Product Manager',
  location: { name: 'San Francisco, CA' },
  content: esc('<p>We&nbsp;build payments.</p><ul><li>Our Commercial segment processes $20M&ndash;$50M in annual volume.</li></ul>'
    + '<p>Stripe does <strong>not</strong> sponsor   visas for this role.</p>'
    + '<p>The annual US base salary range for this role is $167,000 - $250,000.</p>'),
};
const LV = {
  id: '0b1f6c3e-1111-4a2b-9c3d-000000000001', text: 'PM', workplaceType: 'remote',
  categories: { location: 'New York, NY', allLocations: ['New York, NY', 'Remote US'] },
  descriptionPlain: 'Build things.\n', lists: [{ text: 'What you bring', content: '<li>Authorized to work in the US.</li>' }],
  additionalPlain: 'The United States base range for this position is $87,069-$124,385 plus equity.',
};
const claim = (o) => ({ claim_id: 'c1', board: 'gh-stripe', posting_id: '101', method: 'model', ...o });

// ---- source text: decoded, tags stripped, whitespace collapsed
test('sourceText decodes double-escaped Greenhouse HTML and collapses whitespace', () => {
  const t = sourceText('greenhouse', GH);
  assert.match(t, /Stripe does not sponsor visas for this role\./);
  assert.match(t, /\$20M–\$50M/);
  assert.doesNotMatch(t, /<|&lt;|&nbsp;|  /);
});
test('sourceText joins Lever plain parts and list HTML', () => {
  const t = sourceText('lever', LV);
  assert.match(t, /Authorized to work in the US\./);
  assert.match(t, /\$87,069-\$124,385/);
});
test('normalizeQuote decodes entities and collapses whitespace, nothing else', () => {
  assert.equal(normalizeQuote('  does&nbsp;not\n sponsor '), 'does not sponsor');
  assert.equal(normalizeQuote('We’ll'), 'We’ll'); // curly apostrophe kept: a paraphrase is not normalized away
});
test('structured fields come from the raw item, not from text', () => {
  assert.deepEqual(structured('greenhouse', GH), { location: 'San Francisco, CA', allLocations: ['San Francisco, CA'], workplaceType: null });
  assert.deepEqual(structured('lever', LV), { location: 'New York, NY', allLocations: ['New York, NY', 'Remote US'], workplaceType: 'remote' });
});
test('rawItem finds a posting by id as a string in either system', () => {
  assert.equal(rawItem({ jobs: [GH] }, 'greenhouse', '101'), GH);
  assert.equal(rawItem([LV], 'lever', LV.id), LV);
  assert.equal(rawItem({ jobs: [GH] }, 'greenhouse', '999'), null);
});

// ---- quote-grounding
test('groundQuote: a verbatim span (after decoding and whitespace normalization) is found with its offset', () => {
  const t = sourceText('greenhouse', GH);
  const g = groundQuote('Stripe does not sponsor visas for this role.', t);
  assert.equal(g.found, true);
  assert.equal(t.slice(g.offset, g.offset + 10), 'Stripe doe');
  assert.equal(groundQuote('Stripe does  not\nsponsor visas', t).found, true);
});
test('quote-grounding: a paraphrase fails', () => {
  const r = checkSponsorshipClaim(claim({ type: 'sponsorship', value: 'no', quote: 'Stripe will not sponsor visas for this role.' }), GH, 'greenhouse');
  assert.equal(r.verdict, 'unsupported');
  assert.match(r.detail, /not a verbatim span/);
});
test('quote-grounding: a verbatim work-authorization quote is supported, with its offset', () => {
  const r = checkSponsorshipClaim(claim({ type: 'sponsorship', value: 'no', quote: 'Stripe does not sponsor visas for this role.' }), GH, 'greenhouse');
  assert.equal(r.verdict, 'supported');
  assert.equal(r.check, 'quote-and-meaning');
  assert.ok(Number.isInteger(r.offset));
});
test('quote-grounding: a verbatim quote that does not mention work authorization is unsupported', () => {
  const r = checkSponsorshipClaim(claim({ type: 'sponsorship', value: 'yes', quote: 'We build payments.' }), GH, 'greenhouse');
  assert.equal(r.verdict, 'unsupported');
  assert.match(r.detail, /work authori[sz]ation/);
});

// ---- pay
test('payNumbers: only figures in a pay sentence; "$20M in annual volume" is not pay', () => {
  assert.deepEqual(payNumbers(sourceText('greenhouse', GH)), [167000, 250000]);
  assert.deepEqual(payNumbers(sourceText('lever', LV)), [87069, 124385]);
  assert.deepEqual(payNumbers('Base salary: $150K to $180.5K.'), [150000, 180500]);
  assert.deepEqual(payNumbers('We serve a $100B market.'), []);
});
test('pay: claimed numbers equal to the source are supported; a different number is contradicted', () => {
  assert.equal(checkPayClaim(claim({ type: 'pay', numbers: [167000, 250000] }), GH, 'greenhouse').verdict, 'supported');
  const r = checkPayClaim(claim({ type: 'pay', numbers: [167000, 260000] }), GH, 'greenhouse');
  assert.equal(r.verdict, 'contradicted');
  assert.match(r.detail, /260000/);
});
test('pay: a claim about a posting with no pay figure is unsupported, not supported', () => {
  const r = checkPayClaim(claim({ type: 'pay', numbers: [20000000] }), { ...GH, content: esc('<p>Processes $20M in volume.</p>') }, 'greenhouse');
  assert.equal(r.verdict, 'unsupported');
});

// ---- location / remote
test('location: equal to the structured field (or one of allLocations) is supported; otherwise contradicted', () => {
  assert.equal(checkLocationClaim(claim({ type: 'location', value: 'san francisco, ca' }), GH, 'greenhouse').verdict, 'supported');
  assert.equal(checkLocationClaim(claim({ type: 'location', value: 'Remote US' }), LV, 'lever').verdict, 'supported');
  assert.equal(checkLocationClaim(claim({ type: 'location', value: 'Seattle' }), GH, 'greenhouse').verdict, 'contradicted');
});
test('remote: Lever workplaceType decides; a Greenhouse location without "remote" cannot confirm or deny', () => {
  assert.equal(checkLocationClaim(claim({ type: 'remote', value: true }), LV, 'lever').verdict, 'supported');
  assert.equal(checkLocationClaim(claim({ type: 'remote', value: true }), { ...LV, workplaceType: 'hybrid' }, 'lever').verdict, 'contradicted');
  assert.equal(checkLocationClaim(claim({ type: 'remote', value: true }), GH, 'greenhouse').verdict, 'unsupported');
  assert.equal(checkLocationClaim(claim({ type: 'remote', value: true }), { ...GH, location: { name: 'Remote in US' } }, 'greenhouse').verdict, 'supported');
});

// ---- dispatcher
test('verifyClaims gives one verdict per claim that passes E_verdicts; a missing posting is unsupported', () => {
  const claims = [
    claim({ claim_id: 'a', type: 'sponsorship', value: 'no', quote: 'Stripe does not sponsor visas for this role.' }),
    claim({ claim_id: 'b', type: 'pay', numbers: [167000, 250000] }),
    claim({ claim_id: 'c', type: 'location', value: 'San Francisco, CA' }),
    claim({ claim_id: 'd', type: 'location', value: 'X', posting_id: '999' }),
  ];
  const v = verifyClaims(claims, { raw: { 'gh-stripe': { system: 'greenhouse', body: { jobs: [GH] } } } });
  assert.deepEqual(v.map(x => x.verdict), ['supported', 'supported', 'supported', 'unsupported']);
  assert.equal(checkEdge('E_verdicts', { claims, verdicts: v }).ok, true);
});

test('the checks never import the generator side (normalize, filter, extract, judge)', () => {
  for (const f of ['source', 'quote', 'pay', 'location', 'claims']) {
    const src = readFileSync(join(ROOT, 'src', 'verify', `${f}.mjs`), 'utf8');
    assert.doesNotMatch(src, /from '\.\.\/(normalize|filter|extract|judge|text)\.mjs'/, f);
  }
});

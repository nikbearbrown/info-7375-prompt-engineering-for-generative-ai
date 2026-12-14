import test from 'node:test';
import assert from 'node:assert/strict';
import { checkSponsorshipClaim } from '../src/verify/quote.mjs';
import { checkGate } from '../src/gate.mjs';
import { NOW, proposal, yes } from './gate-fixtures.mjs';

const verdict = (text, quote, value = 'yes') =>
  checkSponsorshipClaim({ claim_id: 'review', value, quote }, { content: text }, 'greenhouse').verdict;

test('an offer for another role, a negation or an ambiguous attribution cannot establish sponsorship here', () => {
  for (const text of [
    'We never offer visa sponsorship for this role.',
    'We offer visa sponsorship for our London internships only.',
    'Our partners provide visa sponsorship.',
    'We offer visa sponsorship for this role. This position is ineligible for sponsorship.',
  ]) assert.notEqual(verdict(text, text), 'supported', text);
});

test('the quoted sentence must itself establish the claimed meaning', () => {
  const text = 'The article covers visas. We offer visa sponsorship for this role.';
  assert.notEqual(verdict(text, 'The article covers visas.'), 'supported');
  assert.equal(verdict('Apply online. We offer visa sponsorship for this role.', 'We offer visa sponsorship for this role.'), 'supported');
});

test('gate refuses to approve malformed or missing evidence fields', () => {
  for (const change of [
    { evidence_ok: 'false' }, { title: [] }, { text: ['We offer visa sponsorship for this role.'] },
    { source_url: {} }, { location: null }, { score_millionths: -1 },
  ]) {
    const p = proposal();
    Object.assign(p.items[0], change);
    assert.notEqual(checkGate(p, yes(p), { now: NOW }).outcome, 'APPROVE', JSON.stringify(change));
  }
});

test('explicit work-visa refusal survives unrelated conditional prose', () => {
  for (const text of [
    'Stripe is unable to sponsor work visas.',
    'We do not offer visa sponsorship for this role. If you need an accommodation, ask our team.',
  ]) {
    const p = proposal();
    p.items[0].text = text;
    assert.equal(checkGate(p, null, {now:NOW}).outcome, 'REFUSE');
  }
});

test('owner sees every blocked posting and strongest outcome', () => {
  const p = proposal();
  p.items = ['1','2','3'].map(id => ({...p.items[0], id, liveness:{...p.items[0].liveness,id}, text:'Eligibility is unclear.'}));
  p.items[2].liveness.http_status = 404;
  const decision = checkGate(p, null, {now:NOW});
  assert.equal(decision.outcome,'REFUSE');
  assert.deepEqual(decision.blockers.map(b=>b.id), ['1','2','3']);
});

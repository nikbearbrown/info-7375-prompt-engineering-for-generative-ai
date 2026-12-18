import assert from 'node:assert/strict';
import { copyFileSync, cpSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('./', import.meta.url));
const temporary = mkdtempSync(join(tmpdir(), 'js5-sponsorship-replay-'));
const refusal = 'We do not offer visa sponsorship for this role.';
const fullText = refusal + ' If you need an accommodation during the interview process, please contact us.';

async function loadGate(directory) {
  const load = (file) => import(pathToFileURL(join(directory, file)));
  const { sponsorshipMeaning } = await load('src/verify/quote.mjs');
  const { checkGate } = await load('src/gate.mjs');
  const { NOW, proposal } = await load('test/gate-fixtures.mjs');

  return (label, text, expectedMeaning, expectedDecision) => {
    const candidate = proposal();
    candidate.items[0].text = text;
    candidate.items[0].sponsorship = { value: 'unknown', verdict: 'unsupported' };
    const meaning = sponsorshipMeaning(text);
    const gate = checkGate(candidate, null, { now: NOW });
    assert.equal(meaning, expectedMeaning, label);
    assert.equal(gate.outcome, expectedDecision, label);
    return { label, text, meaning, gate_outcome: gate.outcome, gate_reason: gate.reason };
  };
}

try {
  cpSync(join(root, 'src'), join(temporary, 'src'), { recursive: true });
  mkdirSync(join(temporary, 'config'));
  mkdirSync(join(temporary, 'test'));
  copyFileSync(join(root, 'config/boards.json'), join(temporary, 'config/boards.json'));
  copyFileSync(join(root, 'test/gate-fixtures.mjs'), join(temporary, 'test/gate-fixtures.mjs'));

  // These are the only runtime files the final revision changed for this comparison.
  const baseline = join(root, 'evidence/sponsorship-replay-baseline');
  copyFileSync(join(baseline, 'gate.mjs'), join(temporary, 'src/gate.mjs'));
  copyFileSync(join(baseline, 'quote.mjs'), join(temporary, 'src/verify/quote.mjs'));

  const earlier = await loadGate(temporary);
  const current = await loadGate(root);
  console.log(JSON.stringify({
    kind: 'Offline replay with synthetic posting evidence',
    old_source_commit: 'e5e4c01e01398df7a47104a53d7a8af37f6861e4',
    executed_at_utc: new Date().toISOString(),
    node_version: process.version,
    results: [
      earlier('earlier_control_refusal_only', refusal, 'no', 'REFUSE'),
      earlier('earlier_refusal_with_accommodation', fullText, 'unknown', 'ESCALATE'),
      current('submitted_refusal_with_accommodation', fullText, 'no', 'REFUSE'),
    ],
  }, null, 2));
} finally {
  rmSync(temporary, { recursive: true, force: true });
}

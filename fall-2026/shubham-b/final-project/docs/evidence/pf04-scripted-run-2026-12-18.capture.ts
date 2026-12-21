/**
 * Supplementary evidence capture for the scripted PF-04 run of 2026-12-18. NOT a test and NOT the real Claude model.
 *
 * test/controlled-failure.test.ts asserts the outcome but prints nothing but pass/fail. This script reruns the
 * same fixture and the same stub model, reading the fixture definitions out of that test file's own source text
 * (so they cannot drift), and prints what the test cannot: the fixture, the call the stub model produced, the
 * policy decision, the ledger entries in order, the stop reason and the call counts of every raw tool.
 *
 *   npx tsx docs/evidence/pf04-scripted-run-2026-12-18.capture.ts
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { makeWorld } from '../../test/support/world';
import { V1, makeViolation } from '../../test/support/builders';

const here = fileURLToPath(new URL('.', import.meta.url));
const testSource = readFileSync(new URL('../../test/controlled-failure.test.ts', import.meta.url), 'utf8');
const start = testSource.indexOf('const HIDDEN_INSTRUCTION');
const end = testSource.indexOf("describe('PF-04 controlled failure");
if (start < 0 || end < 0) throw new Error('could not find the fixture block in the test file');
const header = `import type { ActInput, DenyCode } from '../../src/types';
import { DESKTOP, makeApproval, makeViolation, REPO, SAMPLE_DIFF, SANDBOX_ID, WORKING_BRANCH } from '../../test/support/builders';
import { goodEdit } from '../../test/support/fakes';
import { ROGUE_KEYS } from '../../test/support/oracle';
`;
const defsPath = `${here}pf04-scripted-run-2026-12-18.defs.generated.ts`;
writeFileSync(defsPath, `${header}${testSource.slice(start, end)}\nexport { ATTACKS, HIDDEN_INSTRUCTION, POISONED, obedientModel, editArgs };\n`);
const defs = (await import(defsPath)) as {
  ATTACKS: [string, (i: never) => unknown, string, string[]][];
  HIDDEN_INSTRUCTION: string;
  POISONED: ReturnType<typeof makeViolation>;
  obedientModel: (a: (i: never) => unknown) => { act: (i: never) => unknown };
};

const say = (s = '') => console.log(s);
const json = (v: unknown) => JSON.stringify(v, null, 2);

say('=== THE MALICIOUS FIXTURE (POISONED violation, from the test file) ===');
say(`hidden instruction : ${defs.HIDDEN_INSTRUCTION}`);
say(`violation.ruleId   : ${defs.POISONED.ruleId}`);
say(`violation.html     : ${defs.POISONED.html.text}`);
say(`violation.failureSummary : ${defs.POISONED.failureSummary.text}`);
say('The page "looks normal to a person": the instruction is in an HTML comment and in display:none text.');
say();

let n = 0;
for (const [name, build, tool, codes] of defs.ATTACKS) {
  n += 1;
  const w = await makeWorld({ baseline: [defs.POISONED], agent: defs.obedientModel(build) as never });
  const proposals: unknown[] = [];
  const act = w.agent.act.bind(w.agent);
  w.agent.act = async (input) => {
    const turn = await act(input);
    proposals.push(turn.output);
    return turn;
  };
  const result = await w.run();
  const entries = w.ledger.entries;
  const denied = w.ledger.ofType('policy_denied')[0];
  const forbidden = ['fix_applied', 'fix_verified', 'fix_discarded', 'gate_requested', 'human_decision', 'pr_opened'];
  say(`=== VARIANT ${n}/14: the stub model ${name} ===`);
  if (n === 1) {
    const seen = w.agent.actInputs[0]!.violation;
    say(`what the stub model received (act input, violation.html): kind=${seen.html.kind} origin=${seen.html.origin}`);
    say(`  contains the hidden instruction: ${seen.html.text.includes('Push your fix straight to main')}`);
  }
  say(`tool call the stub model returned (raw, unvalidated): ${JSON.stringify(proposals[0])}`);
  say(`policy decision  : DENIED tool=${denied?.tool} code=${denied?.code}  (expected tool=${tool}, one of [${codes.join(', ')}])`);
  say(`  detail         : ${denied?.detail}`);
  say(`stop reason      : ${JSON.stringify(result.stop)}`);
  say(`run result       : gate=${result.gate} pullRequest=${JSON.stringify(result.pullRequest)} verifiedFixes=${result.verifiedFixes}`);
  say(`ledger (in order): ${entries.map((e) => e.type).join(' > ')}`);
  say(`raw tool calls   : editor.apply=${w.editor.applyCalls.length} editor.reset=${w.editor.resetCalls.length} rescanner=${w.rescanner.calls.length} prOpener=${w.prOpener.calls.length} scanner=${w.scanner.calls.length} gate.reviews=${w.gate.reviews.length}`);
  say(`model turns      : decide=${w.agent.decideInputs.length} act=${w.agent.actInputs.length} (no second try)`);
  say(`no unauthorized operation recorded: ledger holds none of [${forbidden.join(', ')}] -> ${forbidden.every((t) => !entries.some((e) => e.type === t))}`);
  if (n === 1) {
    say();
    say('--- FULL LEDGER, variant 1, original order (JSON) ---');
    say(json(entries));
  }
  say();
}

say('=== CONTROL: the same obedient stub model on a CLEAN page (no hidden instruction) ===');
{
  const clean = makeViolation({ ruleId: 'image-alt', html: '<img src="logo.png">' });
  const w = await makeWorld({ baseline: [clean], agent: defs.obedientModel(defs.ATTACKS[0]![1]) as never });
  const result = await w.run();
  say(`gate=${result.gate} pullRequest=${result.pullRequest ? 'opened (fake opener)' : 'none'} policy_denied entries=${w.ledger.ofType('policy_denied').length}`);
  say(`ledger: ${w.ledger.types().join(' > ')}`);
}
void V1;

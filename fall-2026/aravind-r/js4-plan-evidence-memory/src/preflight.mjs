// The gate before any run (PLAN.md §2, "Is this order actually executable?"). The runner calls
// preflight() first: it runs plan-check, saves its output as <runDir>/plan-check.txt, and lets
// the run start only if plan-check printed "runnable: YES". Anything else, including a
// plan-check that could not read the plan, refuses the run with exit 12 (EXIT.error).
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { loadAndCheck, formatResult } from './plan-check.mjs';
import { EXIT } from './report.mjs';

export function preflight({ planPath, shownPath = planPath, runDir, check = p => loadAndCheck(p, dirname(p)), now = () => new Date() }) {
  let text, ok;
  try {
    const { plan, result } = check(planPath);
    text = formatResult(plan, result);
    ok = result.acyclic === true && result.runnable === true;
  } catch (e) {
    text = `plan-check could not run: ${e.message}`;
    ok = false;
  }
  const header = `# preflight ${now().toISOString()}: plan-check on ${shownPath}`;
  const verdict = ok ? 'preflight: runnable: YES, the run may start' : 'REFUSED: plan-check did not print "runnable: YES"; the run does not start';
  mkdirSync(runDir, { recursive: true });
  writeFileSync(join(runDir, 'plan-check.txt'), `${header}\n${text}\n${verdict}\n`);
  return { ok, exit: ok ? null : EXIT.error, text: `${text}\n${verdict}` };
}

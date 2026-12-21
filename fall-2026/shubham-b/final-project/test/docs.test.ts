/**
 * The written contract is part of the deliverable, so it is tested too (real today):
 *  - it covers every part the brief asks for,
 *  - it mentions every code the types define, so docs and code cannot drift apart,
 *  - the film's numbers are never stated without the word "target".
 */
import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { APPROVAL_FAILURES, DENY_CODES, FIX_FAILURES, REFUSAL_CAUSES, STOP_KINDS, TOOL_ERROR_CODES } from '../src/codes';

const read = (path: string) => readFileSync(path, 'utf8');
const contract = read('docs/CONTRACT.md');

describe('docs/CONTRACT.md covers what the brief asks for', () => {
  const headings = contract.split('\n').filter((l) => /^## \d+\. /.test(l)).join('\n').toLowerCase();

  it.each([
    ['the loop', 'loop'],
    ['the tool interfaces', 'tool interfaces'],
    ['the permission policy', 'permission policy'],
    ['the ledger', 'ledger'],
    ['stop conditions', 'stop conditions'],
    ['the human gate', 'human gate'],
    ['the evaluation', 'evaluation'],
  ])('has a numbered section for %s', (_name, word) => {
    expect(headings).toContain(word);
  });

  it.each([
    ['observe', /observe/i],
    ['decide', /decide/i],
    ['act', /\bact\b/i],
    ['record', /record/i],
    ['stop', /\bstop\b/i],
    ['scanner', /scanner/i],
    ['editor', /editor/i],
    ['re-scanner', /re-scanner/i],
    ['PR opener', /PR opener/i],
    ['a development set and a held-out set', /held-out/i],
    ['a controlled failure', /controlled failure/i],
    ['never "the model said it’s done"', /said it.s done/i],
    ['a hash of the exact diff', /exact diff/i],
  ])('mentions %s', (_name, pattern) => {
    expect(contract).toMatch(pattern);
  });
});

describe('docs and code agree on every code', () => {
  const lists: [string, readonly string[]][] = [
    ['denial codes', DENY_CODES],
    ['approval failures', APPROVAL_FAILURES],
    ['fix failures', FIX_FAILURES],
    ['refusal causes', REFUSAL_CAUSES],
    ['stop reasons', STOP_KINDS],
    ['tool error codes', TOOL_ERROR_CODES],
  ];

  it.each(lists.flatMap(([kind, codes]) => codes.map((code) => [kind, code] as const)))(
    'CONTRACT.md mentions the %s entry %s',
    (_kind, code) => {
      expect(contract).toContain(code);
    },
  );
});

describe('the film’s numbers are labelled as targets, never as results', () => {
  const FILM_NUMBER = /80\s?%|7 of 10|seven of ten|0 new violations|0 broken layouts|zero new violations|zero broken layouts/i;
  const files = ['README.md', 'docs/CONTRACT.md', 'docs/STEP-1.md', 'docs/DECISIONS.md'];

  it.each(files)('%s exists', (file) => {
    expect(existsSync(file)).toBe(true);
  });

  it.each(files)('every line in %s that states a film number also says "target"', (file) => {
    const offenders = read(file)
      .split('\n')
      .map((text, i) => ({ text, line: i + 1 }))
      .filter(({ text }) => FILM_NUMBER.test(text) && !/target/i.test(text));
    expect(offenders).toEqual([]);
  });

  it('never claims a measured result', () => {
    for (const file of files) {
      expect(read(file)).not.toMatch(/\b(we|i) (measured|achieved|reached|fixed \d)/i);
    }
  });
});

describe('docs/DECISIONS.md records the stack choice', () => {
  const adr = read('docs/DECISIONS.md');

  it('has an ADR with status, context, decision and consequences', () => {
    for (const heading of ['### Context', '### Decision', '### Consequences']) expect(adr).toContain(heading);
    expect(adr).toMatch(/\*\*Status:\*\*/);
  });

  it('names the stack and says why', () => {
    expect(adr).toMatch(/TypeScript/);
    expect(adr).toMatch(/Node/);
    expect(adr).toMatch(/Vitest/);
    expect(adr).toMatch(/axe-core/);
    expect(adr).toMatch(/Playwright/);
  });
});

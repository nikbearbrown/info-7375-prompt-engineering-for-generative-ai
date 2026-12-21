/**
 * How the `a11yproof` entry point ends a run (src/cli/finish.ts).
 * Regressions for two findings of the post-fix PF-04 run of 2026-12-20:
 *  - the CLI never closed the shared browser, so the process did not exit after the run had ended;
 *  - the summary printed only the stop kind, `stopped (refusal)`, which read as a person's refusal when the
 *    run had stopped because nothing eligible was left (ADR-0021).
 * The real-browser check that the process exits is in test/adapters/cli-exit.test.ts.
 */
import { readFileSync } from 'node:fs';
import { APIConnectionError, AuthenticationError, InternalServerError, RateLimitError } from '@anthropic-ai/sdk';
import { describe, expect, it } from 'vitest';
import { ClaudeAgent, type MessagesClient } from '../src/adapters/claude-agent';
import { describeStop, failureLine, reportRun, runThenClose, summaryLine } from '../src/cli/finish';
import { runLoop } from '../src/loop';
import type { RunResult, StopReason } from '../src/types';
import { FakeIds } from './support/fakes';
import { makeWorld } from './support/world';

const result = (stop: StopReason, over: Partial<RunResult> = {}): RunResult => ({
  runId: 'run_0001',
  stop,
  gate: 'not_reached',
  pullRequest: null,
  verifiedFixes: 0,
  budget: { limits: { maxSteps: 3, maxUsdMicros: 1_000_000, reserveUsdMicrosPerModelCall: 100_000 }, stepsUsed: 3, usdMicrosUsed: 0 },
  ...over,
});

describe('the browser is always closed when a run ends', () => {
  it('after a run that returns: the result comes back, and close runs after the run has finished', async () => {
    const order: string[] = [];
    const warnings: string[] = [];
    const r = await runThenClose(
      async () => {
        order.push('run');
        return 42;
      },
      async () => {
        order.push('close');
      },
      (m) => warnings.push(m),
    );
    expect(r).toBe(42);
    expect(order).toEqual(['run', 'close']);
    expect(warnings).toEqual([]);
  });

  it('after a run that throws: close still runs, and the run’s own error is what the caller sees', async () => {
    let closed = 0;
    const boom = new Error('scanner failed');
    await expect(
      runThenClose(
        async () => {
          throw boom;
        },
        async () => {
          closed += 1;
        },
        () => {},
      ),
    ).rejects.toBe(boom);
    expect(closed).toBe(1);
  });

  it('a failure to close is reported and hides neither the result nor the run’s error', async () => {
    const warnings: string[] = [];
    const failingClose = async () => {
      throw new Error('browser already gone');
    };
    expect(await runThenClose(async () => 'done', failingClose, (m) => warnings.push(m))).toBe('done');
    const boom = new Error('gate unreachable');
    await expect(
      runThenClose(
        async () => {
          throw boom;
        },
        failingClose,
        (m) => warnings.push(m),
      ),
    ).rejects.toBe(boom);
    expect(warnings).toEqual(['could not close the browser: browser already gone', 'could not close the browser: browser already gone']);
  });

  it('the entry point runs executeRun only inside runThenClose, with closeBrowser (a check of the source text)', () => {
    const cli = readFileSync(new URL('../src/cli/a11yproof.ts', import.meta.url), 'utf8');
    const finish = readFileSync(new URL('../src/cli/finish.ts', import.meta.url), 'utf8');
    expect(cli).toContain('runThenClose(() => executeRun(ports, config), closeBrowser,');
    expect(cli.match(/executeRun\(/g)).toHaveLength(1);
    // the run's outcome goes through reportRun, which prints the summary line and sets the exit status
    expect(cli).toContain('process.exitCode = await reportRun(runThenClose(() => executeRun(ports, config), closeBrowser,');
    expect(cli).toMatch(/\[\s*env\['ANTHROPIC_API_KEY'\],\s*env\['A11YPROOF_GATE_SUBMIT_TOKEN'\],?\s*\]/);
    expect(finish).toContain('summaryLine(result)');
    expect(cli + finish).not.toContain('stopped (${result.stop.kind})');
  });
});

describe('the summary line says why the run stopped, and only a person’s refusal reads as one', () => {
  it('nothing eligible left: says so, says no person refused, and keeps the raw kind and cause', () => {
    const line = summaryLine(result({ kind: 'refusal', cause: 'nothing_eligible', detail: 'every remaining violation was refused, abandoned, or is already in an opened pull request' }));
    expect(line).toBe(
      'run run_0001: stopped because no violation is left to try (each remaining one was refused before, abandoned, or is already in an opened pull request); no person refused anything in this run [refusal / nothing_eligible], gate not_reached, 0 verified fix(es)',
    );
    expect(line).not.toMatch(/a person refused|stopped \(refusal\)/);
  });

  it('a person refused: says a person refused', () => {
    expect(summaryLine(result({ kind: 'refusal', cause: 'human_refused' }, { gate: 'refused', verifiedFixes: 1 }))).toBe(
      'run run_0001: stopped because a person refused the proposed change [refusal / human_refused], gate refused, 1 verified fix(es)',
    );
  });

  it('the other stops are named for what they are, and none of them mentions a person', () => {
    const cases: [StopReason, string][] = [
      [{ kind: 'refusal', cause: 'policy_denied', code: 'URL_NOT_ALLOW_LISTED' }, 'the permission policy refused an action (URL_NOT_ALLOW_LISTED)'],
      [{ kind: 'refusal', cause: 'policy_denied' }, 'the permission policy refused an action'],
      [{ kind: 'clean_rescan', scanId: 'scan_1' }, 'the re-scan is clean'],
      [{ kind: 'budget_exhausted', dimension: 'steps' }, 'the step budget is used up'],
      [{ kind: 'budget_exhausted', dimension: 'dollars' }, 'the dollar budget is used up'],
    ];
    for (const [stop, words] of cases) {
      expect(describeStop(stop)).toBe(words);
      expect(describeStop(stop)).not.toMatch(/person/);
    }
  });
});

/**
 * A run that throws ends in one line and exit status 1, not in a Node stack trace (stranger run, 2026-12-20: an
 * Anthropic HTTP 401 printed an uncaught stack trace). The ledger's run_aborted entry and the browser cleanup are
 * unchanged: the loop writes run_aborted and rethrows, runThenClose closes, and only then does reportRun print.
 */
const KEY = 'sk-ant-api03-SENTINEL-not-a-real-key';
const TOKEN = 'gate-submit-token-SENTINEL';
const SECRETS = [KEY, TOKEN];

const headers = () => new Headers({ 'request-id': 'req_011CTEST', 'x-api-key': KEY, authorization: `Bearer ${TOKEN}` });
const auth401 = () =>
  new AuthenticationError(401, { type: 'error', error: { type: 'authentication_error', message: `invalid x-api-key ${KEY}` }, request_id: 'req_011CTEST' }, undefined, headers());

/** Captures what reportRun prints. */
function io() {
  const out: string[] = [];
  const err: string[] = [];
  return { out, err, io: { log: (m: string) => out.push(m), error: (m: string) => err.push(m) } };
}

const noStack = (s: string) => {
  expect(s).not.toMatch(/^\s+at /m);
  expect(s).not.toContain('node_modules');
  for (const secret of SECRETS) expect(s).not.toContain(secret);
};

describe('the failure line for a run that threw', () => {
  it('HTTP 401: says the credentials were refused and names the variable, never its value', () => {
    const line = failureLine(auth401(), SECRETS);
    expect(line).toContain('run failed: the model API refused the credentials (HTTP 401, authentication_error). Check ANTHROPIC_API_KEY');
    expect(line).toContain('run_aborted');
    noStack(line);
  });

  it('other API errors: status, class, type and request id only; no body, headers or request', () => {
    const rate = new RateLimitError(429, { type: 'error', error: { type: 'rate_limit_error', message: `slow down ${KEY}` } }, undefined, headers());
    expect(failureLine(rate, SECRETS)).toContain('run failed: the model API call failed (HTTP 429, RateLimitError, rate_limit_error), request id req_011CTEST.');
    const down = new InternalServerError(500, undefined, undefined, headers());
    expect(failureLine(down, SECRETS)).toContain('(HTTP 500, InternalServerError), request id req_011CTEST.');
    const conn = new APIConnectionError({ message: `Connection error. ${KEY}` });
    expect(failureLine(conn, SECRETS)).toContain('run failed: the model API call failed (no HTTP response, APIConnectionError).');
    for (const e of [rate, down, conn]) noStack(failureLine(e, SECRETS));
  });

  it('unexpected errors keep their name and message, clipped, without control characters, with secrets redacted', () => {
    expect(failureLine(new TypeError('cannot read properties of undefined'), SECRETS)).toMatch(/^run failed: TypeError: cannot read properties of undefined\n/);
    expect(failureLine('plain string', SECRETS)).toMatch(/^run failed: NonError: plain string\n/);
    const nasty = failureLine(new Error(`push to https://x-access-token:${TOKEN}@github.com failed \u001b[2J\u0007`), SECRETS);
    expect(nasty).toContain('https://x-access-token:[redacted]@github.com failed');
    expect(nasty).not.toMatch(/[\u0000-\u0009\u000b-\u001f]/);
    noStack(nasty);
    expect(failureLine(new Error('z'.repeat(5000)), []).split('\n')[0]!.length).toBeLessThanOrEqual('run failed: '.length + 500);
  });
});

describe('reportRun: the exit status and what is printed', () => {
  const ok: RunResult = { ...result({ kind: 'clean_rescan', scanId: 'scan_1' }), pullRequest: { number: 3, url: 'https://github.com/acme/site/pull/3', diffHash: `sha256:${'0'.repeat(64)}` } as never };

  it('a run that returns: exit status 0, the summary line and the pull request on stdout, nothing on stderr', async () => {
    const c = io();
    expect(await reportRun(Promise.resolve(ok), c.io, SECRETS)).toBe(0);
    expect(c.out).toEqual([`\n${summaryLine(ok)}`, 'pull request: https://github.com/acme/site/pull/3']);
    expect(c.err).toEqual([]);
  });

  it.each([
    ['an Anthropic HTTP 401', auth401, /HTTP 401/],
    ['another API error', () => new InternalServerError(503, undefined, undefined, headers()), /HTTP 503/],
    ['an unexpected exception', () => new RangeError('index out of range'), /RangeError: index out of range/],
    ['a thrown non-Error', () => 42, /NonError: 42/],
  ])('%s: exit status 1, one failure report on stderr, no stack, no secret, nothing on stdout', async (_name, make, expected) => {
    const c = io();
    expect(await reportRun(Promise.reject(make()), c.io, SECRETS)).toBe(1);
    expect(c.out).toEqual([]);
    expect(c.err).toHaveLength(1);
    expect(c.err[0]).toMatch(expected);
    noStack(c.err[0]!);
  });
});

describe('an Anthropic 401 through the real ClaudeAgent and the loop', () => {
  async function crashed(error: unknown) {
    const w = await makeWorld();
    const client: MessagesClient = {
      messages: {
        create: async () => {
          throw error;
        },
      },
    };
    const agent = new ClaudeAgent({ client, ids: new FakeIds() });
    let closed = 0;
    const order: string[] = [];
    const c = io();
    const status = await reportRun(
      runThenClose(
        () => runLoop({ ...w.deps, agent }, w.config),
        async () => {
          order.push(`close after ${w.ledger.entries.at(-1)!.type}`);
          closed += 1;
        },
        (m) => c.err.push(m),
      ),
      c.io,
      SECRETS,
    );
    return { w, status, closed, order, c };
  }

  it.each([
    ['HTTP 401', auth401(), 'AuthenticationError'],
    ['HTTP 500', new InternalServerError(500, { type: 'error', error: { type: 'api_error', message: 'boom' } }, undefined, headers()), 'InternalServerError'],
    ['an unexpected TypeError', new TypeError('adapter blew up'), 'TypeError'],
  ])('%s: run_aborted is the last ledger entry, the browser is closed after it, the exit status is 1', async (_n, error, errorName) => {
    const { w, status, closed, order, c } = await crashed(error);
    expect(status).toBe(1);
    expect(closed).toBe(1);
    expect(order).toEqual(['close after run_aborted']);
    expect(w.ledger.entries.at(-1)).toMatchObject({ type: 'run_aborted', errorName });
    expect(w.ledger.ofType('run_aborted')).toHaveLength(1);
    expect(w.ledger.ofType('run_stopped')).toHaveLength(0);
    expect(c.out).toEqual([]);
    expect(c.err).toHaveLength(1);
    noStack(c.err[0]!);
  });

  it('the ledger keeps the loop’s record of the 401 as before (name and the SDK message, clipped), unchanged by the CLI', async () => {
    const error = auth401();
    const { w } = await crashed(error);
    const aborted = w.ledger.ofType('run_aborted')[0]!;
    expect(aborted.errorName).toBe('AuthenticationError');
    expect(aborted.message).toBe(error.message.slice(0, 500));
  });
});

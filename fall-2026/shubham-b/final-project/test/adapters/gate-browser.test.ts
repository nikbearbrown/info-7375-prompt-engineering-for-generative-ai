/**
 * The human gate driven by a real Chromium, the way a person uses it: sign in with the printed link, open the
 * review page, click a button. Nothing here sets an Origin or a cookie by hand; the browser does.
 * Opt-in with A11YPROOF_ADAPTER_BROWSER=1. Local only: every server is on 127.0.0.1, no model, no GitHub
 * (the pull-request opener runs against an in-memory fake), no real pull request.
 *
 * Regression for the 2026-12-20 finding (ADR-0022): the gate sent `Referrer-Policy: no-referrer`, so Chromium
 * sent `Origin: null` with the decision form, and the gate refused every decision made in a real browser.
 */
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer, type Server } from 'node:http';
import { join } from 'node:path';
import { chromium, type Browser, type BrowserContext, type Page } from 'playwright';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { DirEvidenceSource, startGateServer } from '../../src/adapters/gate-server';
import { RemoteHumanGate } from '../../src/adapters/remote-gate';
import { hashDiff, verifyApproval } from '../../src/approval';
import { csrfTokenFor } from '../../src/gate/http';
import { toTrustedKey } from '../../src/gate/keys';
import { GateService } from '../../src/gate/service';
import { GitHubPrOpener } from '../../src/github/opener';
import { createPermissionPolicy } from '../../src/policy';
import { executeRun, type RunPorts, type SandboxHandle } from '../../src/run';
import type { ArtifactRef, SignedDecision } from '../../src/types';
import { V1, makeConfig, makeRescan, makeScan, makeVerifyCtx } from '../support/builders';
import { FakeClock, FakeEditor, FakeIds, FakeRescanner, FakeScanner, InMemoryLedger, ScriptedAgent } from '../support/fakes';
import { makeGateKey, makePackage, SpySigner } from '../support/gate';
import { FakeGitHub, FakePublisher } from '../support/opener';
import { BROWSER_TESTS, tempDir } from './helpers';

const SUBMIT = 's'.repeat(40);
const UI = 'u'.repeat(40);
// A 1x1 PNG, so the review page shows real images.
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=', 'base64');
const FOREIGN_FORM_MESSAGE = 'The request did not come from the gate page.';

let browser: Browser;
beforeAll(async () => {
  if (BROWSER_TESTS) browser = await chromium.launch({ headless: true });
});
afterAll(async () => {
  await browser?.close();
});

/** A gate on a loopback socket, with screenshots on disk whose hashes match. */
async function startGate(clock = new FakeClock()) {
  const artifacts = tempDir('gate-artifacts');
  mkdirSync(artifacts, { recursive: true });
  const ref = (name: string): ArtifactRef => {
    writeFileSync(join(artifacts, name), PNG);
    return { path: name, sha256: createHash('sha256').update(PNG).digest('hex') };
  };
  const refs = { before: ref('before.png'), after: ref('after.png'), diff: ref('diff.png') };
  const key = makeGateKey();
  const signer = new SpySigner(key.signer);
  const evidence = new DirEvidenceSource(artifacts);
  const service = new GateService({ signer, clock, approverId: 'shubham', evidence });
  const gate = await startGateServer({ service, evidence, submitToken: SUBMIT, uiToken: UI });
  const base = `http://127.0.0.1:${gate.port}`;
  return { gate, base, key, signer, service, refs, clock };
}

/** The person signs in with the link the gate prints, as they would by clicking it. */
async function signIn(base: string): Promise<{ context: BrowserContext; page: Page }> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(`${base}/?token=${UI}`);
  await page.waitForURL(`${base}/`);
  return { context, page };
}

/** From the gate home page, wait for the proposal to be listed and open it by clicking its link. */
async function openFromHome(page: Page, base: string, proposalId: string): Promise<void> {
  const link = page.locator(`a[href="/p/${proposalId}"]`);
  for (let i = 0; i < 200 && (await link.count()) === 0; i += 1) {
    await new Promise((r) => setTimeout(r, 25));
    await page.goto(`${base}/`);
  }
  await Promise.all([page.waitForURL(`${base}/p/${proposalId}`), link.click()]);
}

/** Click a decision button and return the status and heading of the page the gate answers with. */
async function click(page: Page, decision: 'approve' | 'refuse' | 'defer'): Promise<{ status: number; heading: string; text: string }> {
  const [response] = await Promise.all([page.waitForNavigation(), page.click(`button[value="${decision}"]`)]);
  return { status: response?.status() ?? 0, heading: (await page.textContent('h1')) ?? '', text: (await page.textContent('main')) ?? '' };
}

/**
 * One whole run on fakes (scripted model, fake scanner, fake editor, in-memory GitHub), with the REAL gate
 * server, the REAL agent-side RemoteHumanGate and the REAL pull-request opener. Started, not awaited: the
 * test plays the person in the browser while the run waits at the gate.
 */
async function startRun() {
  const g = await startGate();
  const ledger = new InMemoryLedger(g.clock);
  const ids = new FakeIds();
  const editor = new FakeEditor();
  const publisher = new FakePublisher();
  const github = new FakeGitHub();
  const config = makeConfig({ gate: { timeoutMs: 60_000, trustedKeys: [toTrustedKey(g.key)] } });
  const scanner = new FakeScanner((req) => makeScan([V1], { viewport: req.viewport, screenshot: g.refs.before }));
  const rescanner = new FakeRescanner((req) =>
    makeRescan([], {
      commit: req.commit,
      viewport: req.viewport,
      layout: { baselineScreenshot: g.refs.before, afterScreenshot: g.refs.after, diffImage: g.refs.diff, diffRatioOutsideChanged: 0, horizontalOverflowIntroduced: false },
    }),
  );
  const ports: RunPorts<SandboxHandle> = {
    agent: new ScriptedAgent(),
    // pollMs only: the fake clock never reaches the deadline, so the run waits until the person decides.
    gate: new RemoteHumanGate({ gateUrl: g.base, submitToken: SUBMIT, clock: g.clock, pollMs: 25 }),
    ledger,
    clock: g.clock,
    ids,
    async provision({ runId, config: c }) {
      return { sandboxId: `sbx_${runId}`, branch: `${c.sandbox.branchPrefix}${runId}` };
    },
    buildTools({ runId, config: c, sandbox, nonces }) {
      publisher.inspect = async (branch: string) => {
        publisher.inspected.push(branch);
        const d = await editor.currentDiff({ sandboxId: sandbox.sandboxId, branch });
        return { commit: 'a'.repeat(40), baseCommit: FakePublisher.BASE, diff: d.diff };
      };
      return {
        scanner,
        editor,
        rescanner,
        prOpener: new GitHubPrOpener({
          policy: createPermissionPolicy(c),
          publisher,
          github,
          clock: g.clock,
          nonces,
          run: { runId, sandboxId: sandbox.sandboxId, workingBranch: sandbox.branch, repo: c.repo, baseBranch: c.baseBranch, trustedKeys: c.gate.trustedKeys },
        }),
      };
    },
  };
  const result = executeRun(ports, config);
  return { ...g, ledger, publisher, github, result, proposalId: 'proposal_0001' };
}

/** A page on another origin of the same machine (same site, so the SameSite=Strict cookie still goes along). */
async function startForeignSite(html: string, referrerPolicy?: string): Promise<{ url: string; server: Server }> {
  const server = createServer((_req, res) => {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', ...(referrerPolicy ? { 'referrer-policy': referrerPolicy } : {}) });
    res.end(html);
  });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', () => ok()));
  const addr = server.address();
  if (addr === null || typeof addr === 'string') throw new Error('no port');
  return { url: `http://127.0.0.1:${addr.port}/`, server };
}

describe.skipIf(!BROWSER_TESTS)('the human gate in a real browser', () => {
  it('shows the exact diff and its hash; Refuse is signed and recorded, and nothing is published', async () => {
    const t = await startRun();
    try {
      const { context, page } = await signIn(t.base);
      await openFromHome(page, t.base, t.proposalId);

      const requested = t.ledger.ofType('gate_requested')[0]!;
      const shownDiff = (await page.textContent('#diff')) ?? '';
      expect(hashDiff(shownDiff)).toBe(requested.diffHash);
      expect(await page.textContent('#diff-hash')).toBe(requested.diffHash);
      expect(await page.locator('img').count()).toBe(3); // before, after, layout difference
      expect(await page.isEnabled('button[value="approve"]')).toBe(true);

      const answer = await click(page, 'refuse');
      expect(answer).toMatchObject({ status: 200, heading: 'Decision signed' });

      const r = await t.result;
      expect(r.gate).toBe('refused');
      expect(r.stop).toEqual({ kind: 'refusal', cause: 'human_refused' });
      const decided = t.ledger.ofType('human_decision');
      expect(decided).toEqual([expect.objectContaining({ decision: 'refuse', diffHash: requested.diffHash, approverId: 'shubham', keyId: t.key.signer.keyId })]);
      // the signature is real: it verifies with the public key, and it is not an approval
      const signed = t.service.decisionFor(t.proposalId) as SignedDecision;
      expect(verifyApproval(signed, makeVerifyCtx({ trustedKeys: [toTrustedKey(t.key)], now: new Date(signed.decidedAt) }))).toEqual({ ok: false, reason: 'NOT_AN_APPROVAL' });

      // a refused proposal is never published, and cannot be approved afterwards
      expect(r.pullRequest).toBeNull();
      expect(t.publisher.pushes).toEqual([]);
      expect(t.github.sessionsOpened).toBe(0);
      expect(t.github.created).toEqual([]);
      await page.goto(`${t.base}/p/${t.proposalId}`);
      const again = await click(page, 'approve');
      expect(again.status).toBe(409);
      expect(again.text).toContain('ALREADY_DECIDED');
      expect(t.signer.signCalls).toBe(1);
      await context.close();
    } finally {
      await t.gate.close();
    }
  });

  it('Defer is signed and recorded, and is not an approval: no pull request', async () => {
    const t = await startRun();
    try {
      const { context, page } = await signIn(t.base);
      await openFromHome(page, t.base, t.proposalId);
      expect(await click(page, 'defer')).toMatchObject({ status: 200, heading: 'Decision signed' });
      const r = await t.result;
      expect(r.gate).toBe('deferred');
      expect(t.ledger.ofType('human_decision')).toEqual([expect.objectContaining({ decision: 'defer' })]);
      expect(r.pullRequest).toBeNull();
      expect(t.publisher.pushes).toEqual([]);
      expect(t.github.created).toEqual([]);
      await context.close();
    } finally {
      await t.gate.close();
    }
  });

  it('Approve goes through every existing check and opens a pull request only on the in-memory fake', async () => {
    const t = await startRun();
    try {
      const { context, page } = await signIn(t.base);
      await openFromHome(page, t.base, t.proposalId);
      expect(await click(page, 'approve')).toMatchObject({ status: 200, heading: 'Decision signed' });
      const r = await t.result;
      expect(r.gate).toBe('approved');
      const decided = t.ledger.ofType('human_decision')[0]!;
      expect(decided).toMatchObject({ decision: 'approve' });
      expect(t.ledger.ofType('pr_opened')).toEqual([expect.objectContaining({ approvalNonce: decided.nonce, diffHash: decided.diffHash })]);
      // the push went to the run's own working branch on the fake publisher, never to main
      expect(t.publisher.pushes.map((p) => p.branch)).toEqual([`a11yproof/run_0001`]);
      expect(t.github.created).toEqual([expect.objectContaining({ baseBranch: 'main', headBranch: 'a11yproof/run_0001' })]);
      await context.close();
    } finally {
      await t.gate.close();
    }
  });

  it('without signing in, or with a wrong link, nothing can be seen or decided', async () => {
    const g = await startGate();
    try {
      g.service.submit(makePackage({ before: [g.refs.before], after: [g.refs.after], layoutDiffs: [g.refs.diff] }));
      const context = await browser.newContext();
      const page = await context.newPage();
      expect((await page.goto(`${g.base}/p/proposal_0001`))?.status()).toBe(401);
      expect((await page.goto(`${g.base}/?token=${'x'.repeat(40)}`))?.status()).toBe(401);
      // a decision form submitted by a browser that never signed in (from the gate's 401 page, which sends
      // `Origin: null`; the missing session is refused first)
      const posted = await postFormFrom(page, `${g.base}/p/proposal_0001/decide`, {
        decision: 'refuse',
        diffHash: hashDiff(makePackage().diff),
        csrf: csrfTokenFor(UI, 'proposal_0001'),
      });
      expect(posted.status).toBe(401);
      expect(g.service.decisionFor('proposal_0001')).toBeNull();
      expect(g.signer.signCalls).toBe(0);
      await context.close();
    } finally {
      await g.gate.close();
    }
  });

  it.each([
    ['a foreign origin', undefined],
    ['a null origin (a page that sends no referrer)', 'no-referrer'],
  ])('a decision form posted from %s is refused, even with the cookie and a valid CSRF token', async (_name, policy) => {
    const g = await startGate();
    const pkg = makePackage({ before: [g.refs.before], after: [g.refs.after], layoutDiffs: [g.refs.diff] });
    g.service.submit(pkg);
    const form = `<!doctype html><form method="post" action="${g.base}/p/proposal_0001/decide">
      <input type="hidden" name="csrf" value="${csrfTokenFor(UI, 'proposal_0001')}">
      <input type="hidden" name="diffHash" value="${pkg.diffHash}">
      <button type="submit" name="decision" value="approve">Approve</button></form>`;
    const foreign = await startForeignSite(form, policy);
    try {
      const { context, page } = await signIn(g.base);
      await openFromHome(page, g.base, 'proposal_0001'); // the proposal has been displayed, so only the origin is wrong
      await page.goto(foreign.url);
      const answer = await click(page, 'approve');
      expect(answer.status).toBe(403);
      expect(answer.text).toContain(FOREIGN_FORM_MESSAGE);
      expect(g.service.decisionFor('proposal_0001')).toBeNull();
      expect(g.signer.signCalls).toBe(0);
      await context.close();
    } finally {
      foreign.server.close();
      await g.gate.close();
    }
  });

  it('a decision cannot be moved to another proposal or another diff hash', async () => {
    const g = await startGate();
    const evidence = { before: [g.refs.before], after: [g.refs.after], layoutDiffs: [g.refs.diff] };
    const diffB = '--- a/b.html\n+++ b/b.html\n@@ -1 +1 @@\n-<img src="b.png">\n+<img src="b.png" alt="B">\n';
    const a = makePackage({ proposalId: 'proposal_000a', ...evidence });
    const b = makePackage({ proposalId: 'proposal_000b', diff: diffB, diffHash: hashDiff(diffB), ...evidence });
    g.service.submit(a);
    g.service.submit(b);
    try {
      const { context, page } = await signIn(g.base);
      await openFromHome(page, g.base, 'proposal_000b');
      await openFromHome(page, g.base, 'proposal_000a');

      // A's page, with B's hash put into the form: the person did not see that hash on this page
      await page.evaluate(`document.querySelector('input[name="diffHash"]').value = ${JSON.stringify(b.diffHash)}`);
      const swappedHash = await click(page, 'refuse');
      expect(swappedHash.status).toBe(400);
      expect(swappedHash.text).toContain('HASH_NOT_CONFIRMED');

      // A's page and A's CSRF token, sent to B's decision address
      await page.goto(`${g.base}/p/proposal_000a`);
      await page.evaluate(`document.querySelector('form').setAttribute('action', '/p/proposal_000b/decide')`);
      const swappedProposal = await click(page, 'refuse');
      expect(swappedProposal.status).toBe(403);

      expect(g.service.decisionFor('proposal_000a')).toBeNull();
      expect(g.service.decisionFor('proposal_000b')).toBeNull();
      expect(g.signer.signCalls).toBe(0);

      // the real decision on A is signed for A's hash only, and a second decision on A is refused
      await page.goto(`${g.base}/p/proposal_000a`);
      expect(await click(page, 'refuse')).toMatchObject({ status: 200 });
      expect(g.service.decisionFor('proposal_000a')).toMatchObject({ proposalId: 'proposal_000a', diffHash: a.diffHash, decision: 'refuse' });
      await page.goto(`${g.base}/p/proposal_000a`);
      expect((await click(page, 'defer')).status).toBe(409);
      expect(g.service.decisionFor('proposal_000b')).toBeNull();
      expect(g.signer.signCalls).toBe(1);
      await context.close();
    } finally {
      await g.gate.close();
    }
  });
});

/** Build and submit a form in the current page with the browser's own form submission (no fetch, no headers set by hand). */
async function postFormFrom(page: Page, action: string, fields: Record<string, string>): Promise<{ status: number }> {
  const [response] = await Promise.all([
    page.waitForNavigation(),
    // A string, as in the scanner: the project compiles without DOM types.
    page.evaluate(`(() => {
      const f = document.createElement('form');
      f.method = 'post';
      f.action = ${JSON.stringify(action)};
      for (const [name, value] of Object.entries(${JSON.stringify(fields)})) {
        const i = document.createElement('input');
        i.type = 'hidden';
        i.name = name;
        i.value = value;
        f.appendChild(i);
      }
      document.body.appendChild(f);
      f.submit();
    })()`),
  ]);
  return { status: response?.status() ?? 0 };
}

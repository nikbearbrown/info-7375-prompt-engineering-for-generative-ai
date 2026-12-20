/**
 * The gate over a real loopback socket, with the real RemoteHumanGate on the agent side and `fetch` playing
 * the person's browser. Local only: 127.0.0.1, no outside network.
 */
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { request } from 'node:http';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DirEvidenceSource, startGateServer } from '../../src/adapters/gate-server';
import { RemoteHumanGate } from '../../src/adapters/remote-gate';
import { hashDiff, verifyApproval } from '../../src/approval';
import { csrfTokenFor } from '../../src/gate/http';
import { toTrustedKey } from '../../src/gate/keys';
import { GateService } from '../../src/gate/service';
import { SAMPLE_DIFF, makeVerifyCtx } from '../support/builders';
import { makeGateKey, makePackage } from '../support/gate';
import { tempDir } from './helpers';

const SUBMIT = 's'.repeat(40);
const UI = 'u'.repeat(40);

async function start() {
  const artifacts = tempDir('artifacts');
  mkdirSync(artifacts, { recursive: true });
  const png = Buffer.from('not really a png');
  writeFileSync(join(artifacts, 'shot.png'), png);
  const ref = { path: 'shot.png', sha256: createHash('sha256').update(png).digest('hex') };
  const key = makeGateKey();
  const evidence = new DirEvidenceSource(artifacts);
  const service = new GateService({ signer: key.signer, clock: { now: () => new Date() }, approverId: 'shubham', evidence });
  const gate = await startGateServer({ service, evidence, submitToken: SUBMIT, uiToken: UI });
  const base = `http://127.0.0.1:${gate.port}`;
  const pkg = makePackage({ before: [ref], after: [ref], layoutDiffs: [ref] });
  return { gate, base, key, ref, pkg, service, artifacts };
}

describe('the gate over a loopback socket', () => {
  it('agent submits, a person views and approves in the page, the agent receives a verifiable approval', async () => {
    const t = await start();
    try {
      const remote = new RemoteHumanGate({ gateUrl: t.base, submitToken: SUBMIT, clock: { now: () => new Date() }, pollMs: 20 });
      const pending = remote.review(t.pkg, { timeoutMs: 10_000 });

      const person = { cookie: `a11yproof_gate=${UI}` };
      for (let i = 0; i < 100 && !t.service.has('proposal_0001'); i += 1) await new Promise((r) => setTimeout(r, 20));
      const page = await fetch(`${t.base}/p/proposal_0001`, { headers: person });
      const html = await page.text();
      expect(page.status).toBe(200);
      expect(html).toContain(hashDiff(SAMPLE_DIFF));
      expect((await fetch(`${t.base}/evidence/proposal_0001/before/0`, { headers: person })).status).toBe(200);

      const res = await fetch(`${t.base}/p/proposal_0001/decide`, {
        method: 'POST',
        headers: { ...person, 'content-type': 'application/x-www-form-urlencoded', origin: t.base },
        body: new URLSearchParams({ decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), csrf: csrfTokenFor(UI, 'proposal_0001') }),
      });
      expect(res.status).toBe(200);

      const r = await pending;
      expect(r.kind).toBe('decision');
      if (r.kind !== 'decision') return;
      expect(verifyApproval(r.decision, makeVerifyCtx({ trustedKeys: [toTrustedKey(t.key)], now: new Date(r.decision.decidedAt) })).ok).toBe(true);
    } finally {
      await t.gate.close();
    }
  });

  it('listens on loopback only, and a wrong Host header is refused', async () => {
    const t = await start();
    try {
      const addr = t.gate.server.address();
      expect(typeof addr === 'object' && addr?.address).toBe('127.0.0.1');
      const status = await new Promise<number>((ok, fail) => {
        const req = request({ host: '127.0.0.1', port: t.gate.port, path: '/', headers: { host: 'evil.test', cookie: `a11yproof_gate=${UI}` } }, (res) => {
          res.resume();
          ok(res.statusCode ?? 0);
        });
        req.on('error', fail);
        req.end();
      });
      expect(status).toBe(421);
    } finally {
      await t.gate.close();
    }
  });

  it('serves no evidence whose bytes changed after the agent recorded the hash', async () => {
    const t = await start();
    try {
      t.service.submit(t.pkg);
      writeFileSync(join(t.artifacts, 'shot.png'), 'tampered');
      const r = await fetch(`${t.base}/evidence/proposal_0001/before/0`, { headers: { cookie: `a11yproof_gate=${UI}` } });
      expect(r.status).toBe(404);
    } finally {
      await t.gate.close();
    }
  });
});

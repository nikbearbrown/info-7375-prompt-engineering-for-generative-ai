/** Helpers for the gate tests. Keys are generated at run time; nothing here is a real credential. */
import { hashDiff } from '../../src/approval';
import { generateGateKey, Ed25519Signer, type GateSigner } from '../../src/gate/keys';
import { GateService, type EvidenceChecker, type GateServiceOptions } from '../../src/gate/service';
import type { ArtifactRef, ReviewPackage } from '../../src/types';
import { REPO, RUN_ID, SAMPLE_DIFF, WORKING_BRANCH, artifact } from './builders';
import { FakeClock } from './fakes';

export function makeGateKey() {
  const k = generateGateKey();
  return { ...k, signer: new Ed25519Signer(k.privateKeyPem) };
}

/** A signer that counts how often it was asked to sign. */
export class SpySigner implements GateSigner {
  signCalls = 0;
  constructor(private readonly inner: GateSigner) {}
  get keyId() {
    return this.inner.keyId;
  }
  get publicKeyPem() {
    return this.inner.publicKeyPem;
  }
  sign(message: string): string {
    this.signCalls += 1;
    return this.inner.sign(message);
  }
}

export class FakeEvidence implements EvidenceChecker {
  readonly bad = new Set<string>();
  verify(ref: ArtifactRef): boolean {
    return !this.bad.has(ref.path);
  }
}

export function makePackage(o: Partial<ReviewPackage> = {}): ReviewPackage {
  const diff = o.diff ?? SAMPLE_DIFF;
  return {
    proposalId: 'proposal_0001',
    runId: RUN_ID,
    repo: REPO,
    baseBranch: 'main',
    headBranch: WORKING_BRANCH,
    diff,
    diffHash: hashDiff(diff),
    fixedViolationKeys: ['vk_aaaa'],
    remainingViolationCount: 0,
    before: [artifact('baseline')],
    after: [artifact('after')],
    layoutDiffs: [artifact('diff')],
    rescanScanIds: ['rescan_0001'],
    budgetUsed: { stepsUsed: 1, usdMicrosUsed: 100_000 },
    ...o,
  };
}

export const PRESENT = { csrfToken: 'csrf-test', action: '/p/x/decide', evidenceUrl: () => '/e' } as const;

export function makeGate(o: Partial<GateServiceOptions> = {}) {
  const key = makeGateKey();
  const signer = new SpySigner(o.signer ?? key.signer);
  const clock = new FakeClock();
  const evidence = new FakeEvidence();
  const service = new GateService({ signer, clock, approverId: 'shubham', evidence, ...o });
  return { service, signer, clock, evidence, key };
}

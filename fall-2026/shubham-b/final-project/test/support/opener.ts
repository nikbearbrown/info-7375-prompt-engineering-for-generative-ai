/** Fakes for the PR opener's two ports, and a request builder. No git, no network, no token. */
import { hashDiff, verifyApproval } from '../../src/approval';
import { ConsumedNonces, GitHubPrOpener } from '../../src/github/opener';
import type { BranchPublisher, BranchSnapshot, GitHubAccess, GitHubSession, PullRequestRef } from '../../src/github/ports';
import { createPermissionPolicy } from '../../src/policy';
import { buildPrBody, buildPrTitle } from '../../src/pr-text';
import type { RepoRef, VerifiedOpenPrRequest } from '../../src/types';
import { REPO, RUN_ID, SAMPLE_DIFF, SANDBOX_ID, WORKING_BRANCH, makeApproval, makeConfig, makeVerifyCtx } from './builders';
import { FakeClock } from './fakes';
import { GATE_KEYS } from './oracle';

export const FAKE_TOKEN = 'ghs_FAKE_installation_token_for_tests';

export class FakePublisher implements BranchPublisher {
  readonly inspected: string[] = [];
  readonly pushes: { repo: RepoRef; branch: string; commit: string; token: string }[] = [];
  /** The base commit the sandbox was cut from. */
  static readonly BASE = 'b'.repeat(40);
  snapshot: BranchSnapshot = { commit: 'a'.repeat(40), baseCommit: FakePublisher.BASE, diff: SAMPLE_DIFF };
  /** The tip of the base branch on the remote. Equal to the sandbox's base commit unless a test moves it. */
  remoteBase = FakePublisher.BASE;
  baseReadError: Error | null = null;
  readonly baseReads: { repo: RepoRef; baseBranch: string; token: string }[] = [];
  readonly events: string[] = [];
  pushError: Error | null = null;
  async inspect(branch: string) {
    this.inspected.push(branch);
    return this.snapshot;
  }
  async remoteBaseHead(a: { repo: RepoRef; baseBranch: string; token: string }) {
    this.events.push('read-base');
    this.baseReads.push(a);
    if (this.baseReadError) throw this.baseReadError;
    return this.remoteBase;
  }
  async push(a: { repo: RepoRef; branch: string; commit: string; token: string }) {
    this.events.push('push');
    this.pushes.push(a);
    if (this.pushError) throw this.pushError;
  }
}

export class FakeGitHub implements GitHubAccess {
  readonly events: string[] = [];
  sessionsOpened = 0;
  closed = 0;
  existing: PullRequestRef | null = null;
  createError: Error | null = null;
  openError: Error | null = null;
  readonly created: { repo: RepoRef; headBranch: string; baseBranch: string; title: string; body: string }[] = [];

  async openSession(repo: RepoRef): Promise<GitHubSession> {
    this.sessionsOpened += 1;
    if (this.openError) throw this.openError;
    const self = this;
    return {
      token: FAKE_TOKEN,
      async findOpenPullRequest() {
        self.events.push('find');
        return self.existing;
      },
      async createPullRequest(a) {
        self.events.push('create');
        self.created.push(a);
        if (self.createError) throw self.createError;
        return { number: 7, url: `https://github.com/${repo.owner}/${repo.name}/pull/7` };
      },
      async close() {
        self.closed += 1;
      },
    };
  }
}

export function makeOpener(o: { nonces?: ConsumedNonces; clock?: FakeClock } = {}) {
  const publisher = new FakePublisher();
  const github = new FakeGitHub();
  const clock = o.clock ?? new FakeClock();
  const nonces = o.nonces ?? new ConsumedNonces();
  const config = makeConfig();
  const opener = new GitHubPrOpener({
    policy: createPermissionPolicy(config),
    publisher,
    github,
    clock,
    nonces,
    run: { runId: RUN_ID, sandboxId: SANDBOX_ID, workingBranch: WORKING_BRANCH, repo: REPO, baseBranch: 'main', trustedKeys: [GATE_KEYS.trusted] },
  });
  return { opener, publisher, github, clock, nonces };
}

/** A request that passed `verifyApproval`, built the only legitimate way. */
export function makeRequest(o: { diff?: string; nonce?: string; title?: string; body?: string; headBranch?: string; baseBranch?: string } = {}): VerifiedOpenPrRequest {
  const diff = o.diff ?? SAMPLE_DIFF;
  const v = verifyApproval(makeApproval(diff, { ...(o.nonce ? { nonce: o.nonce } : {}) }), makeVerifyCtx({ diff }));
  if (!v.ok) throw new Error(`test setup: approval did not verify (${v.reason})`);
  return {
    repo: REPO,
    headBranch: o.headBranch ?? WORKING_BRANCH,
    baseBranch: o.baseBranch ?? 'main',
    title: o.title ?? buildPrTitle(1),
    body: o.body ?? buildPrBody({ fixedCount: 1, remainingCount: 0, ruleIds: ['image-alt'], scanIds: ['rescan_0001'], diffHash: hashDiff(diff), stepsUsed: 1 }),
    diff,
    approval: v.approval,
  };
}

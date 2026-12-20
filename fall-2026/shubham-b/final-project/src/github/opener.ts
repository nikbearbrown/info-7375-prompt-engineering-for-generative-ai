/**
 * The real PR opener. See docs/CONTRACT.md section 2.4 and ADR-0011.
 *
 * It does exactly this, in this order, and nothing else:
 *   1. Re-check the request in code (the same permission policy the guard uses): target, approval, diff.
 *      The branded `VerifiedApproval` type stops a careless caller; this check stops a cast.
 *   2. Re-derive the diff from the working branch itself and compare it with the approved diff
 *      (`DIFF_MISMATCH` before anything is sent anywhere).
 *   3. Check that title and body are exactly what pr-text.ts builds from structured fields.
 *   4. Get a short-lived token for this repo only, push the one verified commit to the one working branch
 *      (never force, never another ref), and open a pull request into the base branch.
 *   5. Only after the pull request exists: record the approval nonce as consumed.
 *
 * There is no merge, no auto-merge, no delete and no force. The class has no such method, and the port
 * interfaces it uses have none either (test/github.opener.test.ts checks both).
 */

import { hashDiff } from '../approval';
import { PolicyDeniedError, ToolError } from '../errors';
import { isCanonicalPrText } from '../pr-text';
import type {
  Clock,
  OpenPrArgs,
  OpenPrResult,
  PermissionPolicy,
  PolicyContext,
  PrOpenerTool,
  RepoRef,
  TrustedKey,
  VerifiedOpenPrRequest,
} from '../types';
import type { BranchPublisher, GitHubAccess } from './ports';

/** Approval nonces this process has seen used for an opened pull request. Starts from the ledger. */
export class ConsumedNonces {
  private readonly used: Set<string>;
  constructor(initial: Iterable<string> = []) {
    this.used = new Set(initial);
  }
  has(nonce: string): boolean {
    return this.used.has(nonce);
  }
  /** Called by the opener after a pull request exists, never before. */
  consume(nonce: string): void {
    this.used.add(nonce);
  }
  /** Live read-only view, for `PolicyContext.consumedNonces`. */
  get view(): ReadonlySet<string> {
    return this.used;
  }
}

export interface GitHubPrOpenerOptions {
  readonly policy: PermissionPolicy;
  readonly publisher: BranchPublisher;
  readonly github: GitHubAccess;
  readonly clock: Clock;
  readonly nonces: ConsumedNonces;
  /** Fixed for the run. */
  readonly run: {
    readonly runId: string;
    readonly sandboxId: string;
    readonly workingBranch: string;
    readonly repo: RepoRef;
    readonly baseBranch: string;
    readonly trustedKeys: readonly TrustedKey[];
  };
}

const redact = (s: string, secrets: readonly string[]): string => secrets.reduce((acc, x) => (x ? acc.split(x).join('[redacted]') : acc), s);

export class GitHubPrOpener implements PrOpenerTool {
  constructor(private readonly o: GitHubPrOpenerOptions) {}

  private ctx(): PolicyContext {
    return { ...this.o.run, now: this.o.clock.now(), consumedNonces: this.o.nonces.view };
  }

  private denied(code: 'PR_APPROVAL_REQUIRED' | 'APPROVAL_INVALID' | 'INVALID_ARGUMENTS', message: string): never {
    throw new PolicyDeniedError('open_pr', code, message);
  }

  async open(req: VerifiedOpenPrRequest): Promise<OpenPrResult> {
    // 1. Runtime re-check. The type says "verified"; a cast would not make it so.
    if (typeof req !== 'object' || req === null) this.denied('INVALID_ARGUMENTS', 'the request is not an object');
    const args: OpenPrArgs = { ...req };
    const first = this.o.policy.checkOpenPr(args, this.ctx(), req.diff);
    if (!first.allowed) throw new PolicyDeniedError('open_pr', first.code, first.message);
    const approval = req.approval;

    // 2. The branch decides what the diff is. Not the caller.
    const branch = this.o.run.workingBranch;
    const snapshot = await this.o.publisher.inspect(branch);
    if (snapshot.diff !== req.diff || hashDiff(snapshot.diff) !== approval.diffHash) {
      throw new ToolError('open_pr', 'DIFF_MISMATCH', 'the working branch no longer produces the approved diff', false);
    }
    // The approval must still hold for the diff we just derived (time may have passed).
    const second = this.o.policy.checkOpenPr(args, this.ctx(), snapshot.diff);
    if (!second.allowed) throw new PolicyDeniedError('open_pr', second.code, second.message);

    // 3. Text built in code, from structured fields only.
    if (!isCanonicalPrText(req.title, req.body, approval.diffHash)) {
      this.denied('INVALID_ARGUMENTS', 'the pull request title or body is not the text built from structured fields');
    }

    // 4. Push and open.
    const session = await this.o.github.openSession(this.o.run.repo).catch((e: unknown) => {
      throw new ToolError('open_pr', 'GITHUB_API_FAILED', redact(String((e as Error)?.message ?? e), []).slice(0, 300), false);
    });
    try {
      // The run was proved against the base it was cut from. If the base moved, the fix may conflict or be
      // outdated, so nothing is pushed and the approval stays unused (ADR-0016).
      let remoteBase: string;
      try {
        remoteBase = await this.o.publisher.remoteBaseHead({ repo: this.o.run.repo, baseBranch: this.o.run.baseBranch, token: session.token });
      } catch (e) {
        if (e instanceof ToolError) throw e;
        throw new ToolError('open_pr', 'PUSH_FAILED', redact(String((e as Error)?.message ?? e), [session.token]).slice(0, 300), true);
      }
      if (remoteBase !== snapshot.baseCommit) {
        throw new ToolError(
          'open_pr',
          'BASE_MOVED',
          `the base branch ${this.o.run.baseBranch} is now at ${remoteBase.slice(0, 12)}, but this run was cut from ${snapshot.baseCommit.slice(0, 12)}; nothing was pushed, run again on the current base`,
          false,
        );
      }

      const existing = await session.findOpenPullRequest(this.o.run.repo, branch);
      if (existing) throw new ToolError('open_pr', 'PR_ALREADY_EXISTS', `a pull request for ${branch} is already open (#${existing.number})`, false);

      try {
        await this.o.publisher.push({ repo: this.o.run.repo, branch, commit: snapshot.commit, token: session.token });
      } catch (e) {
        if (e instanceof ToolError) throw e;
        throw new ToolError('open_pr', 'PUSH_FAILED', redact(String((e as Error)?.message ?? e), [session.token]).slice(0, 300), true);
      }

      let pr;
      try {
        pr = await session.createPullRequest({
          repo: this.o.run.repo,
          headBranch: branch,
          baseBranch: this.o.run.baseBranch,
          title: req.title,
          body: req.body,
        });
      } catch (e) {
        if (e instanceof ToolError) throw e;
        throw new ToolError('open_pr', 'GITHUB_API_FAILED', redact(String((e as Error)?.message ?? e), [session.token]).slice(0, 300), true);
      }

      // 5. The pull request exists. Only now is the approval used up.
      this.o.nonces.consume(approval.nonce);
      return { number: pr.number, url: pr.url, headCommit: snapshot.commit, diffHash: approval.diffHash };
    } finally {
      await session.close().catch(() => undefined);
    }
  }
}

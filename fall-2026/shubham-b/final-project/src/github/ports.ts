/**
 * The two things the PR opener needs from the outside, as interfaces so the opener can be tested with fakes.
 * Neither has a method that merges, deletes, force-pushes or touches any branch but the one it is given.
 */

import type { RepoRef } from '../types';

/** What the opener learns about the working branch by looking at git itself. */
export interface BranchSnapshot {
  /** The commit the branch points at. This exact commit is what gets pushed. */
  readonly commit: string;
  /** The base commit the sandbox was cut from. The diff below is against this commit. */
  readonly baseCommit: string;
  /** The diff of the whole branch against the base commit, at `commit`, produced like the editor produces it. */
  readonly diff: string;
}

export interface BranchPublisher {
  /** Re-derives the diff from the branch itself. Does not trust anything the caller said. */
  inspect(branch: string): Promise<BranchSnapshot>;
  /** The commit the base branch points at on the remote right now. Read-only; used to catch a base that moved. */
  remoteBaseHead(args: { repo: RepoRef; baseBranch: string; token: string }): Promise<string>;
  /** Pushes `commit` to `refs/heads/<branch>` of `repo`. Never forced. Fails if the remote branch diverged. */
  push(args: { repo: RepoRef; branch: string; commit: string; token: string }): Promise<void>;
}

export interface PullRequestRef {
  readonly number: number;
  readonly url: string;
}

/** One short-lived credential, limited to one repository and to contents:write + pull_requests:write. */
export interface GitHubSession {
  /** Used for the git push only. Never logged, never stored. */
  readonly token: string;
  findOpenPullRequest(repo: RepoRef, headBranch: string): Promise<PullRequestRef | null>;
  createPullRequest(args: {
    repo: RepoRef;
    headBranch: string;
    baseBranch: string;
    title: string;
    body: string;
  }): Promise<PullRequestRef>;
  /** Revokes the token. Best effort. */
  close(): Promise<void>;
}

export interface GitHubAccess {
  openSession(repo: RepoRef): Promise<GitHubSession>;
}

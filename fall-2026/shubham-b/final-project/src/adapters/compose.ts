/**
 * Builds the real ports for `executeRun`. Nothing here runs anything: constructing these objects starts no
 * browser, makes no network call and spends no money. The CLI decides whether to run.
 */

import { GitHubPrOpener } from '../github/opener';
import { createPermissionPolicy } from '../policy';
import type { Agent, Clock, HumanGate, IdSource, Ledger, RunConfig } from '../types';
import type { RunPorts } from '../run';
import { provisionSandbox, GitSandboxEditor, type CommitIdentity, type SandboxInfo } from './git-sandbox';
import { ArtifactStore } from './artifact-store';
import { GitSandboxPublisher } from './git-publisher';
import { GitHubAppAccess, type GitHubAppOptions } from './github-app';
import { PlaywrightRescanner, type RescannerOptions } from './playwright-rescanner';
import { PlaywrightScanner } from './playwright-scanner';

export interface RealPortsOptions {
  /** Where to clone from. Default: https://github.com/<owner>/<name>.git */
  readonly source?: string;
  readonly sandboxRoot: string;
  readonly artifactDir: string;
  readonly commitIdentity?: CommitIdentity;
  readonly rescanner?: RescannerOptions;
  readonly github: Omit<GitHubAppOptions, 'clock'>;
  readonly agent: Agent;
  readonly gate: HumanGate;
  readonly ledger: Ledger;
  readonly clock: Clock;
  readonly ids: IdSource;
}

export function composeRealPorts(o: RealPortsOptions): RunPorts<SandboxInfo> {
  const store = new ArtifactStore(o.artifactDir);
  return {
    agent: o.agent,
    gate: o.gate,
    ledger: o.ledger,
    clock: o.clock,
    ids: o.ids,
    provision: ({ runId, config }) =>
      provisionSandbox({
        source: o.source ?? `https://github.com/${config.repo.owner}/${config.repo.name}.git`,
        baseBranch: config.baseBranch,
        runId,
        branchPrefix: config.sandbox.branchPrefix,
        root: o.sandboxRoot,
      }),
    buildTools: ({ runId, config, sandbox, nonces }) => ({
      scanner: new PlaywrightScanner(store),
      editor: new GitSandboxEditor(sandbox, o.commitIdentity),
      rescanner: new PlaywrightRescanner(sandbox, store, o.rescanner),
      prOpener: new GitHubPrOpener({
        policy: createPermissionPolicy(config as RunConfig),
        publisher: new GitSandboxPublisher({ sandbox }),
        github: new GitHubAppAccess({ ...o.github, clock: o.clock }),
        clock: o.clock,
        nonces,
        run: {
          runId,
          sandboxId: sandbox.sandboxId,
          workingBranch: sandbox.branch,
          repo: config.repo,
          baseBranch: config.baseBranch,
          trustedKeys: config.gate.trustedKeys,
        },
      }),
    }),
  };
}

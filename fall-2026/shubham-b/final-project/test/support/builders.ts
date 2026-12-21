import type {
  ArtifactRef,
  RescanResult,
  RunConfig,
  ScanResult,
  SignedDecision,
  UntrustedText,
  VerifyApprovalContext,
  Viewport,
  Violation,
  PolicyContext,
} from '../../src/types';
import { GATE_KEYS, oracleHashDiff, signDecision } from './oracle';

export const REPO = { owner: 'acme', name: 'site' } as const;
export const PAGE = 'https://example.com/';
export const DESKTOP: Viewport = { name: 'desktop', width: 1280, height: 800 };
export const MOBILE: Viewport = { name: 'mobile', width: 375, height: 667 };
export const NOW = new Date('2026-12-10T12:00:00.000Z');
export const RUN_ID = 'run_0001';
export const SANDBOX_ID = 'sbx_1';
export const WORKING_BRANCH = `a11yproof/${RUN_ID}`;

export const untrusted = (text: string, origin: string = PAGE): UntrustedText => ({
  kind: 'untrusted_page_text',
  origin,
  text,
});

export const artifact = (name: string): ArtifactRef => ({ path: `artifacts/${name}.png`, sha256: 'a'.repeat(64) });

export function makeViolation(
  o: Partial<Omit<Violation, 'html' | 'failureSummary'>> & { html?: string; failureSummary?: string } = {},
): Violation {
  const ruleId = o.ruleId ?? 'image-alt';
  const target = o.target ?? ['img.logo'];
  const pageUrl = o.pageUrl ?? PAGE;
  return {
    key: o.key ?? `vk_${ruleId}_${target.join('>')}`,
    ruleId,
    impact: o.impact ?? 'critical',
    wcagTags: o.wcagTags ?? ['wcag2a', 'wcag111'],
    pageUrl,
    viewport: o.viewport ?? 'desktop',
    target,
    html: untrusted(o.html ?? '<img src="logo.png">', pageUrl),
    failureSummary: untrusted(o.failureSummary ?? 'Fix any of the following: Element does not have an alt attribute', pageUrl),
  };
}

/** Three distinct violations on the default page. */
export const V1 = makeViolation({ ruleId: 'image-alt', target: ['img.logo'] });
export const V2 = makeViolation({ ruleId: 'label', target: ['#email'], impact: 'critical' });
export const V3 = makeViolation({ ruleId: 'color-contrast', target: ['.note'], impact: 'serious' });

let scanCounter = 0;
export function makeScan(violations: readonly Violation[], o: Partial<ScanResult> = {}): ScanResult {
  scanCounter += 1;
  return {
    scanId: `scan_${String(scanCounter).padStart(4, '0')}`,
    requestedUrl: PAGE,
    finalUrl: PAGE,
    redirectChain: [],
    viewport: DESKTOP,
    axeVersion: '4.10.0',
    scannedAt: NOW.toISOString(),
    violations,
    screenshot: artifact('baseline'),
    ...o,
  };
}

export function makeRescan(violations: readonly Violation[], o: Partial<RescanResult> & { diffRatio?: number; overflow?: boolean } = {}): RescanResult {
  scanCounter += 1;
  const { diffRatio, overflow, ...rest } = o;
  return {
    scanId: `rescan_${String(scanCounter).padStart(4, '0')}`,
    commit: 'c1',
    pageUrl: PAGE,
    viewport: DESKTOP,
    violations,
    layout: {
      baselineScreenshot: artifact('baseline'),
      afterScreenshot: artifact('after'),
      diffImage: artifact('diff'),
      diffRatioOutsideChanged: diffRatio ?? 0,
      horizontalOverflowIntroduced: overflow ?? false,
    },
    ...rest,
  };
}

type ConfigOverrides = Partial<Omit<RunConfig, 'sandbox' | 'budget' | 'verification' | 'gate'>> & {
  sandbox?: Partial<RunConfig['sandbox']>;
  budget?: Partial<RunConfig['budget']>;
  verification?: Partial<RunConfig['verification']>;
  gate?: Partial<RunConfig['gate']>;
};

export function makeConfig(o: ConfigOverrides = {}): RunConfig {
  const { sandbox, budget, verification, gate, ...top } = o;
  return {
    repo: REPO,
    baseBranch: 'main',
    targets: [{ url: PAGE, viewports: [DESKTOP] }],
    wcagTags: ['wcag2a', 'wcag2aa', 'wcag21aa'],
    allowList: [{ origin: 'https://example.com' }],
    ...top,
    sandbox: {
      branchPrefix: 'a11yproof/',
      protectedBranches: ['main', 'master', 'develop', 'HEAD'],
      allowedExtensions: ['.html', '.htm', '.css', '.js', '.jsx', '.ts', '.tsx', '.vue', '.svelte'],
      deniedPathPrefixes: ['vendor/'],
      maxFilesPerFix: 3,
      maxChangedLinesPerFix: 40,
      ...sandbox,
    },
    budget: { maxSteps: 5, maxUsdMicros: 5_000_000, reserveUsdMicrosPerModelCall: 300_000, ...budget },
    verification: { maxLayoutDiffRatio: 0.005, maxAttemptsPerViolation: 2, ...verification },
    gate: { timeoutMs: 60_000, trustedKeys: [GATE_KEYS.trusted], ...gate },
  };
}

export function makeCtx(o: Partial<PolicyContext> = {}): PolicyContext {
  return {
    runId: RUN_ID,
    sandboxId: SANDBOX_ID,
    workingBranch: WORKING_BRANCH,
    repo: REPO,
    baseBranch: 'main',
    now: NOW,
    consumedNonces: new Set<string>(),
    trustedKeys: [GATE_KEYS.trusted],
    ...o,
  };
}

export const SAMPLE_DIFF = [
  'diff --git a/index.html b/index.html',
  '--- a/index.html',
  '+++ b/index.html',
  '@@ -10,1 +10,1 @@',
  '-<img src="logo.png">',
  '+<img src="logo.png" alt="Acme logo">',
  '',
].join('\n');

/** A valid, approved, signed decision for `diff`. Override any field to build a specific bad one. */
export function makeApproval(
  diff: string = SAMPLE_DIFF,
  o: Partial<Omit<SignedDecision, 'keyId' | 'signature'>> = {},
  keys = GATE_KEYS,
): SignedDecision {
  return signDecision(
    {
      schema: 'a11yproof.decision.v1',
      decision: 'approve',
      runId: RUN_ID,
      proposalId: 'proposal_0001',
      repo: REPO,
      headBranch: WORKING_BRANCH,
      baseBranch: 'main',
      diffHash: oracleHashDiff(diff),
      decidedAt: NOW.toISOString(),
      expiresAt: new Date(NOW.getTime() + 10 * 60_000).toISOString(),
      approverId: 'shubham',
      nonce: 'nonce_approval_1',
      ...o,
    },
    keys,
  );
}

export function makeVerifyCtx(o: Partial<VerifyApprovalContext> = {}): VerifyApprovalContext {
  return {
    diff: SAMPLE_DIFF,
    runId: RUN_ID,
    repo: REPO,
    headBranch: WORKING_BRANCH,
    baseBranch: 'main',
    trustedKeys: [GATE_KEYS.trusted],
    now: NOW,
    consumedNonces: new Set<string>(),
    ...o,
  };
}

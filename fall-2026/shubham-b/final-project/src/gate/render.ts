/**
 * The review page. Plain HTML, no scripts, no external resources. Everything that comes from the run
 * (diff, ids, keys) is escaped. The diff is placed in one `<pre>` as one contiguous escaped string, so the
 * gate can check that the whole diff it is about to sign for really is in the page (service.present).
 */

import type { ArtifactRef, ReviewPackage } from '../types';

export function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

export interface EvidenceItem {
  readonly kind: 'before' | 'after' | 'layout';
  readonly index: number;
  readonly ref: ArtifactRef;
  /** True only if the bytes were read and their SHA-256 matched the reference. */
  readonly verified: boolean;
}

export interface ReviewViewModel {
  readonly pkg: ReviewPackage;
  readonly evidence: readonly EvidenceItem[];
  readonly csrfToken: string;
  /** Where the decision form posts. */
  readonly action: string;
  readonly evidenceUrl: (item: EvidenceItem) => string;
  readonly approveAllowed: boolean;
}

/** What this review does NOT establish. Shown on every page; some lines depend on the package. */
export function notVerifiedLines(pkg: ReviewPackage, approveAllowed: boolean): string[] {
  const lines = [
    'axe-core found no violation in the re-scan for the fixed items. axe sees only part of accessibility problems.',
    'Whether alt text or a label is meaningful was not judged. A person with a screen reader has to check that.',
    'The layout check compares pixels and is only fair for pages whose assets all come from the repository.',
    'Your signature binds the diff above (its hash), the repository, the two branches and this run. It does not bind the screenshots.',
    'Nothing here is a claim of legal compliance.',
  ];
  if (pkg.remainingViolationCount > 0) {
    lines.unshift(`${pkg.remainingViolationCount} detected violation(s) remain on the scanned pages. This is a partial result.`);
  }
  if (!approveAllowed) {
    lines.unshift('Approve is switched off: before and after screenshots are missing, or their content does not match their recorded hash.');
  }
  return lines;
}

const li = (s: string) => `<li>${escapeHtml(s)}</li>`;

function evidenceHtml(title: string, items: readonly EvidenceItem[], url: (i: EvidenceItem) => string): string {
  if (items.length === 0) return `<h3>${escapeHtml(title)}</h3><p class="warn">none recorded</p>`;
  const body = items
    .map((i) =>
      i.verified
        ? `<figure><img src="${escapeHtml(url(i))}" alt="${escapeHtml(`${title} ${i.index + 1}`)}"><figcaption>sha256:${escapeHtml(i.ref.sha256.slice(0, 12))}</figcaption></figure>`
        : `<p class="warn">${escapeHtml(title)} ${i.index + 1}: not available or its content does not match its hash (${escapeHtml(i.ref.path)})</p>`,
    )
    .join('');
  return `<h3>${escapeHtml(title)}</h3>${body}`;
}

export function renderReviewHtml(m: ReviewViewModel): string {
  const p = m.pkg;
  const of = (k: EvidenceItem['kind']) => m.evidence.filter((e) => e.kind === k);
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>A11yProof review ${escapeHtml(p.proposalId)}</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0 auto;max-width:60rem;padding:1rem;color:#111;background:#fff}
pre{background:#f4f4f4;border:1px solid #888;padding:.75rem;overflow:auto;white-space:pre;max-height:32rem}
code,.hash{font-family:ui-monospace,monospace;word-break:break-all}
.hash{font-size:1.1rem;font-weight:700;border:2px solid #111;padding:.5rem;display:block}
.warn{color:#7a1f00;font-weight:600}
img{max-width:100%;border:1px solid #888}
button{font:inherit;padding:.6rem 1rem;margin-right:.5rem;border:2px solid #111;background:#fff;cursor:pointer}
button:focus-visible,input:focus-visible{outline:3px solid #0050c8;outline-offset:2px}
button[disabled]{opacity:.5;cursor:not-allowed}
</style></head><body><main>
<h1>Review a proposed fix</h1>
<p>Repository <strong>${escapeHtml(p.repo.owner)}/${escapeHtml(p.repo.name)}</strong>, branch <code>${escapeHtml(p.headBranch)}</code> into <code>${escapeHtml(p.baseBranch)}</code>. Run <code>${escapeHtml(p.runId)}</code>, proposal <code>${escapeHtml(p.proposalId)}</code>.</p>
<h2>Diff hash you are about to sign</h2>
<span class="hash" id="diff-hash">${escapeHtml(p.diffHash)}</span>
<h2>The exact diff</h2>
<pre id="diff">${escapeHtml(p.diff)}</pre>
<h2>What was fixed</h2>
<ul>${p.fixedViolationKeys.map(li).join('') || '<li>none</li>'}</ul>
<p>Re-scan ids: ${escapeHtml(p.rescanScanIds.join(', ') || 'none')}. Steps used: ${p.budgetUsed.stepsUsed}. Spend: ${(p.budgetUsed.usdMicrosUsed / 1_000_000).toFixed(4)} USD.</p>
<h2>Evidence</h2>
${evidenceHtml('Before', of('before'), m.evidenceUrl)}
${evidenceHtml('After', of('after'), m.evidenceUrl)}
${evidenceHtml('Layout difference', of('layout'), m.evidenceUrl)}
<h2>What was not verified</h2>
<ul>${notVerifiedLines(p, m.approveAllowed).map(li).join('')}</ul>
<h2>Your decision</h2>
<form method="post" action="${escapeHtml(m.action)}">
<input type="hidden" name="csrf" value="${escapeHtml(m.csrfToken)}">
<input type="hidden" name="diffHash" value="${escapeHtml(p.diffHash)}">
<p><button type="submit" name="decision" value="approve"${m.approveAllowed ? '' : ' disabled'}>Approve this exact diff</button>
<button type="submit" name="decision" value="refuse">Refuse</button>
<button type="submit" name="decision" value="defer">Defer</button></p>
<p>Approve opens a pull request for this diff only. It never merges. Refuse is remembered: this fix will not be proposed again.</p>
</form>
</main></body></html>
`;
}

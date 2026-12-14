// The report step (plan.json step "report"). Fix 4g (review #5): it runs even when an edge
// upstream of it failed (plan.json "runs_on_upstream_failure": true). A failure there changes
// what the report says; it never skips the report. The summary is shown as fact only when
// E_summary passed, verify_summary ran, and E_summary_checked passed. Otherwise it is withheld,
// the reasons are printed, and the exit code is 13. Pure: the runner writes the text.
export const EXIT = Object.freeze({ finished: 0, incomplete: 10, 'budget-exhausted': 11, error: 12, 'summary-withheld': 13 });

export function buildReport({ runId, summary, edges = {}, check = null, status = 'finished' }) {
  const reasons = [];
  if (!edges.E_summary) reasons.push('E_summary was not evaluated');
  else if (!edges.E_summary.ok) reasons.push(...edges.E_summary.failures.map(f => `E_summary: ${f}`));
  if (check === null) reasons.push('verify_summary did not run: there is no summary-vs-trace check');
  else if (!edges.E_summary_checked) reasons.push('E_summary_checked was not evaluated');
  else if (!edges.E_summary_checked.ok) reasons.push(...edges.E_summary_checked.failures.map(f => `E_summary_checked: ${f}`));

  const lines = [`# Run report: ${runId}`, ''];
  if (reasons.length) {
    lines.push('**SUMMARY WITHHELD.** The summary did not pass its checks, so none of its numbers is reported as fact.', '', '## Why', '', ...reasons.map(r => `- ${r}`), '');
    return { exit: EXIT['summary-withheld'], withheld: true, reasons, text: lines.join('\n') };
  }
  lines.push(`Status: ${status}. Every count below was recomputed from the trace and matched (summary-check ok).`, '', '| Count | Value |', '|---|---|');
  for (const [k, v] of Object.entries(summary.counts)) lines.push(`| ${k} | ${v} |`);
  lines.push('');
  return { exit: EXIT[status] ?? EXIT.error, withheld: false, reasons: [], text: lines.join('\n') };
}

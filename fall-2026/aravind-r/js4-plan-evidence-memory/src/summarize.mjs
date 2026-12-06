// summarize (plan.json step 11): the run's counts, computed from the run's own state objects.
// verify_summary recomputes them independently from the trace.
export function buildSummary({ run_id, listings, diff, liveness, verdicts, memory_version }) {
  const per = Object.values(diff?.boards ?? {});
  return {
    run_id,
    memory_version: memory_version ?? null,
    counts: {
      listed: listings.filter(l => l.ok).reduce((n, l) => n + l.ids.length, 0),
      added: per.reduce((n, d) => n + d.added.length, 0),
      removed: per.reduce((n, d) => n + d.removed.length, 0),
      live_checked: liveness.length,
      gone: liveness.filter(r => r.status === 'gone').length,
      claims_total: verdicts.length,
      claims_supported: verdicts.filter(v => v.verdict === 'supported').length,
    },
  };
}

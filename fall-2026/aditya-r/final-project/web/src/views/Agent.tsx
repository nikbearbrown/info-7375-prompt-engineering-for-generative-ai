import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Mono, PageHeader, StatusBadge } from "@/components/common"
import { SessionPicker } from "@/components/SessionPicker"
import type { ReviewItem, SessionDetail } from "@/lib/api"
import { useApi } from "@/lib/useApi"

const HANDOFF: Record<string, string> = { record_turn: "H1 raw store", verify_raw: "H1 verify", run_checks: "H3 checker" }

export default function AgentView({ sessionId, go }: { sessionId?: string; go: (r: string) => void }) {
  const { data, error } = useApi<SessionDetail>(sessionId ? `/sessions/${sessionId}` : null)
  const { data: items } = useApi<ReviewItem[]>("/review")
  const mine = (items ?? []).filter((i) => i.session_id === sessionId)
  const decided = mine.filter((i) => i.decisions.length).length
  const receipts = mine.reduce((n, i) => n + i.receipts.length, 0)
  const run = data?.run
  const steps = [
    { h: "H1", label: "Raw store", status: data ? (data.integrity.ok ? "ok" : "failed") : null, note: data ? `${data.turns.length} turns, SHA-256 verified: ${data.integrity.ok ? "yes" : data.integrity.problems.join(", ")}` : "" },
    { h: "H2", label: "Evidence", status: mine.length ? "ok" : null, note: `${mine.length} automatic observation(s) linked to exact quotes` },
    { h: "H3", label: "Checker", status: data?.report.status ?? "incomplete", note: data?.report.status ? `${data.report.sentences?.length ?? 0} client sentences scored or held` : "checks did not run" },
    { h: "H4", label: "Coordinator", status: mine.length ? (decided === mine.length ? "ok" : "pending") : null, note: `${decided}/${mine.length} review items with a recorded decision (reviewer is a typed label, not verified)` },
    { h: "H5", label: "Executor", status: receipts ? "executed" : null, note: `${receipts} local simulated receipt(s); nothing sent` },
  ]
  return (
    <div>
      <PageHeader title="Agent execution">The handoffs H1–H5 for one check-in, from stored state, and the bounded loop's real trace: every tool call in order, retries, notices, budgets after each step and the stop reason. The loop never decides or executes; H4 and H5 happen only in the review queue.</PageHeader>
      <div className="mb-4"><SessionPicker value={sessionId} onChange={(id) => go(`agent/${id}`)} /></div>
      <ErrorNote error={error} />
      {!sessionId ? <EmptyState title="Choose a session" /> : data && (
        <>
          <ol className="mb-4 grid gap-2 md:grid-cols-5" aria-label="Handoffs">
            {steps.map((s) => (
              <li key={s.h} className="rounded-lg border border-border bg-card p-3">
                <div className="flex items-center justify-between"><span className="text-sm font-semibold">{s.h} · {s.label}</span></div>
                <div className="my-1.5">{s.status ? <StatusBadge status={s.status} /> : <span className="text-xs text-muted-foreground">not reached</span>}</div>
                <p className="text-xs text-muted-foreground">{s.note}</p>
              </li>))}
          </ol>
          {!run ? <EmptyState title="No loop trace for this session">It was ingested directly (for example by the Controlled Failure Lab), not through <Mono>run_session</Mono>.</EmptyState> : (
            <Card><CardHeader><CardTitle className="flex flex-wrap items-center gap-2 text-sm">Loop trace <StatusBadge status={run.exit_reason} />
              <span className="font-normal text-muted-foreground">budgets {run.max_turns} turns / {run.max_tool_calls} tool calls · unprocessed turns {run.turns_unprocessed}</span></CardTitle></CardHeader>
              <CardContent className="overflow-x-auto"><Table><TableHeader><TableRow><TableHead className="text-right">Step</TableHead><TableHead>Kind</TableHead><TableHead>Name</TableHead><TableHead>Handoff</TableHead><TableHead>Outcome</TableHead><TableHead className="text-right">Turns left</TableHead><TableHead className="text-right">Calls left</TableHead><TableHead>Detail</TableHead></TableRow></TableHeader>
                <TableBody>{run.trace.map((e) => (
                  <TableRow key={e.step} className={e.kind === "notice" ? "bg-review-surface hover:bg-review-surface" : ""}>
                    <TableCell className="text-right tabular-nums">{e.step}</TableCell><TableCell>{e.kind}</TableCell><TableCell><Mono>{e.name}</Mono></TableCell>
                    <TableCell className="text-xs">{HANDOFF[e.name] ?? "—"}</TableCell><TableCell><StatusBadge status={e.outcome} /></TableCell>
                    <TableCell className="text-right tabular-nums">{run.max_turns - e.turns_used}</TableCell><TableCell className="text-right tabular-nums">{run.max_tool_calls - e.tool_calls_used}</TableCell>
                    <TableCell className="max-w-96 whitespace-normal"><Mono>{JSON.stringify(e.detail)}</Mono></TableCell>
                  </TableRow>))}</TableBody></Table></CardContent></Card>
          )}
        </>
      )}
    </div>
  )
}

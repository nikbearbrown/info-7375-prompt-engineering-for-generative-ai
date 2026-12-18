import type { ReactNode } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Mono, PageHeader, StatusBadge, score } from "@/components/common"
import { SessionPicker } from "@/components/SessionPicker"
import type { SessionDetail, SentenceRow } from "@/lib/api"
import { useApi } from "@/lib/useApi"

function Highlighted({ text, rows }: { text: string; rows: SentenceRow[] }) {
  const parts: ReactNode[] = []
  let at = 0
  rows.forEach((r, i) => {
    if (r.char_start > at) parts.push(text.slice(at, r.char_start))
    const cls = r.final === "concern" ? "bg-highlight text-highlight-foreground underline decoration-highlight-decoration decoration-2 underline-offset-2" : r.final === "needs_review" ? "bg-mark-review text-foreground" : "bg-mark-inert text-foreground"
    parts.push(<mark key={i} className={`${cls} rounded px-0.5`} title={`${r.final} [${r.char_start}, ${r.char_end})`}>{text.slice(r.char_start, r.char_end)}</mark>)
    at = r.char_end
  })
  parts.push(text.slice(at))
  return <>{parts}</>
}

export default function AnalysisView({ sessionId, go }: { sessionId?: string; go: (r: string) => void }) {
  const { data, error } = useApi<SessionDetail>(sessionId ? `/sessions/${sessionId}` : null)
  const rows = data?.report.sentences ?? []
  return (
    <div>
      <PageHeader title="AI analysis">Each client sentence with its exact span, the model score, threshold and revision, every deterministic rule result, and the final status. Rules can only suppress a model flag; they never create a concern. The keyword column shows what the frozen keyword baseline would have flagged, for comparison only.</PageHeader>
      <div className="mb-4"><SessionPicker value={sessionId} onChange={(id) => go(`analysis/${id}`)} /></div>
      <ErrorNote error={error} />
      {!sessionId ? <EmptyState title="Choose a session">Sessions come from the simulator or the Controlled Failure Lab.</EmptyState> : data && (
        <>
          <Card className="mb-4"><CardHeader><CardTitle className="flex flex-wrap items-center gap-2 text-sm">Raw record {data.integrity.ok ? <StatusBadge status="ok" /> : <StatusBadge status="failed" />}
            <span className="font-normal text-muted-foreground">{data.integrity.ok ? "SHA-256 of every turn verifies" : data.integrity.problems.join(", ")}</span></CardTitle></CardHeader>
            <CardContent><ol className="space-y-1.5 text-sm">{data.turns.map((t) => (
              <li key={t.turn_id} className="grid gap-x-2 gap-y-0.5 sm:grid-cols-[11rem_7rem_1fr]">
                <Mono>{t.turn_id}</Mono><span className="text-xs font-medium text-muted-foreground">{t.speaker}</span>
                <span className="text-foreground">{t.speaker === "client" ? <Highlighted text={t.text} rows={rows.filter((r) => r.turn_id === t.turn_id)} /> : t.text}</span>
              </li>))}</ol></CardContent></Card>
          {data.report.status === null ? <EmptyState title="Not checked">This session's checks never ran (<Mono>{data.report.not_checked}</Mono>), for example because the loop stopped at a budget limit.</EmptyState> : (
            <Card><CardHeader><CardTitle className="flex items-center gap-2 text-sm">Check report <StatusBadge status={data.report.status} /> {data.report.reasons?.length ? <Mono>{data.report.reasons.join(", ")}</Mono> : null}</CardTitle></CardHeader>
              <CardContent className="overflow-x-auto"><Table><TableHeader><TableRow>
                <TableHead>Sentence</TableHead><TableHead>Span</TableHead><TableHead className="text-right">Score</TableHead><TableHead className="text-right">Threshold</TableHead><TableHead>Model flag</TableHead><TableHead>Rules fired</TableHead><TableHead>Keyword baseline</TableHead><TableHead>Final</TableHead>
              </TableRow></TableHeader><TableBody>{rows.map((r) => (
                <TableRow key={`${r.turn_id}-${r.char_start}`}>
                  <TableCell className="max-w-80 whitespace-normal">{r.sentence}</TableCell>
                  <TableCell><Mono>{r.turn_id} [{r.char_start},{r.char_end})</Mono></TableCell>
                  <TableCell className="text-right tabular-nums">{score(r.model_score)}</TableCell>
                  <TableCell className="text-right tabular-nums">{score(r.threshold)}</TableCell>
                  <TableCell>{r.model_flag === null ? "unscored" : r.model_flag ? "flagged" : "not flagged"}</TableCell>
                  <TableCell className="whitespace-normal text-xs">{r.rule_reasons.length ? r.rule_reasons.join("; ") : "none"}</TableCell>
                  <TableCell className="text-xs">{r.keyword_baseline?.length ? r.keyword_baseline.join(", ") : "no hit"}</TableCell>
                  <TableCell><StatusBadge status={r.final} /></TableCell>
                </TableRow>))}</TableBody></Table>
                {rows[0]?.model_revision && <p className="mt-2 text-xs text-muted-foreground">Model revision <Mono>{rows[0].model_revision}</Mono></p>}
              </CardContent></Card>
          )}
        </>
      )}
    </div>
  )
}

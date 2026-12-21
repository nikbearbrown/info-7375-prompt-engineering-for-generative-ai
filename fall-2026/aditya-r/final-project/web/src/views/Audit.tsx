import { useState } from "react"
import { Card, CardContent } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Mono, PageHeader, selectCls } from "@/components/common"
import { useApi } from "@/lib/useApi"

type Ev = { seq: number; at: string; kind: string; ref: string | null; detail: Record<string, unknown> }
const KINDS = ["", "session_ingested", "turn_recorded", "checks_run", "observation_stored", "observation_rejected", "review_item_created", "proposal_created",
  "snapshot_requested", "decision_recorded", "decision_refused", "evidence_attached", "proposal_revised", "revision_refused", "execution_refused", "receipt_written", "edit_refused", "run_session_finished"]

export default function AuditView() {
  const [kind, setKind] = useState("")
  const { data, error } = useApi<Ev[]>(`/audit?limit=500${kind ? `&kind=${kind}` : ""}`)
  return (
    <div>
      <PageHeader title="Audit trail">The append-only event log, newest first: raw records, checks, evidence, snapshot requests, decisions (including refused attempts with their codes), revisions and simulated receipts. Read-only.</PageHeader>
      <label className="mb-3 flex w-fit flex-col text-xs font-medium text-muted-foreground">Event kind
        <select className={selectCls} value={kind} onChange={(e) => setKind(e.target.value)}>{KINDS.map((k) => <option key={k} value={k}>{k || "all"}</option>)}</select></label>
      <ErrorNote error={error} />
      {data && !data.length ? <EmptyState title="No events yet" /> : (
        <Card><CardContent className="overflow-x-auto pt-4"><Table><TableHeader><TableRow><TableHead className="text-right">Seq</TableHead><TableHead>Time (UTC)</TableHead><TableHead>Kind</TableHead><TableHead>Ref</TableHead><TableHead>Detail</TableHead></TableRow></TableHeader>
          <TableBody>{data?.map((e) => (<TableRow key={e.seq} className={/refused|rejected/.test(e.kind) ? "bg-danger-surface hover:bg-danger-surface" : ""}>
            <TableCell className="text-right tabular-nums">{e.seq}</TableCell><TableCell className="text-xs">{e.at}</TableCell><TableCell><Mono>{e.kind}</Mono></TableCell><TableCell><Mono>{e.ref}</Mono></TableCell>
            <TableCell className="max-w-xl whitespace-normal"><Mono>{JSON.stringify(e.detail)}</Mono></TableCell></TableRow>))}</TableBody></Table></CardContent></Card>
      )}
    </div>
  )
}

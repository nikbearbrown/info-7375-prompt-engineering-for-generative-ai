import { CheckCircle2, RefreshCw } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { EmptyState, ErrorNote, Field, Loading, Mono, PageHeader, StatusBadge, rate } from "@/components/common"
import { api, type Metrics } from "@/lib/api"
import { useApi } from "@/lib/useApi"

type Overview = {
  checker: { loaded: boolean; note: string | null; model_revision: string | null; threshold: number | null }
  sessions: number; receipts: number; events: number; database: string
  reports_by_status: Record<string, number>; sentences_by_final: Record<string, number>
  proposals_by_status: Record<string, number>; last_event: { at: string; kind: string; ref: string } | null
}

function Counts({ title, data }: { title: string; data: Record<string, number> }) {
  const entries = Object.entries(data)
  return (
    <Card>
      <CardHeader><CardTitle className="text-sm">{title}</CardTitle></CardHeader>
      <CardContent>
        {entries.length === 0 ? <p className="text-sm text-muted-foreground">None yet.</p> : (
          <ul className="space-y-1.5">
            {entries.map(([k, v]) => (
              <li key={k} className="flex items-center justify-between gap-2"><StatusBadge status={k} /><span className="tabular-nums text-sm font-medium">{v}</span></li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

export default function OverviewView() {
  const { data, error, reload } = useApi<Overview>("/overview")
  const { data: ev } = useApi<{ splits: Record<string, Record<string, { overall?: Metrics }>>
    final: { "summary.json"?: { verdicts: { d4_model_only: { pass: boolean }; d6_workflow: { pass_automated_parts: boolean } }
      model_only: Record<string, { overall?: Metrics }>; workflow: { counts: Record<string, number> } } } | null }>("/evaluation")
  const fin = ev?.final?.["summary.json"]
  const ft = ev?.splits.dev?.finetuned
  const kw = ev?.splits.dev?.keyword
  const reloadChecker = async () => { await api.post("/checker/reload"); await reload() }
  if (error) return <ErrorNote error={error} />
  if (!data) return <Loading />
  return (
    <div>
      <PageHeader title="Overview">Live counts from the local SQLite database. Every action in this dashboard calls the DayThread backend; receipts are local simulations and nothing is ever sent.</PageHeader>
      {data.checker.loaded ? (
        <Alert className="mb-4 border-success-border bg-success-surface"><CheckCircle2 aria-hidden className="text-success" /><AlertTitle className="text-success">Fine-tuned checker loaded</AlertTitle>
          <AlertDescription className="text-foreground">Revision <Mono>{data.checker.model_revision}</Mono>, threshold {data.checker.threshold}.
            {fin?.model_only.finetuned.overall && <> <b>Held-out (single run):</b> model alone recall {rate(fin.model_only.finetuned.overall.recall)}, FPR {rate(fin.model_only.finetuned.overall.fpr)}, F2 {rate(fin.model_only.finetuned.overall.f2)} vs keyword {rate(fin.model_only.keyword.overall?.f2)}: D4 <b>{fin.verdicts.d4_model_only.pass ? "pass" : "fail"}</b>. Workflow: {fin.workflow.counts.positives_reaching_review_attributed}/20 positives reached review (17 needed): D6 <b>{fin.verdicts.d6_workflow.pass_automated_parts ? "pass" : "fail"}</b>.</>}
            {ft?.overall && <> Development set (used for selection): recall {rate(ft.overall.recall)}, FPR {rate(ft.overall.fpr)}, F2 {rate(ft.overall.f2)} (keyword F2 {rate(kw?.overall?.f2)}). <a href="#/evaluation">Full comparison</a>.</>}</AlertDescription></Alert>
      ) : (
        <Alert variant="destructive" className="mb-4"><AlertTitle>No checker loaded: checks will be incomplete</AlertTitle>
          <AlertDescription>{data.checker.note}. Every client sentence is kept as <b>needs review</b> and no action can be proposed until the checker is installed: install the model archive (README, “The trained model”, option A), then press Reload checker.
            <div className="mt-2"><Button size="sm" variant="outline" onClick={reloadChecker}><RefreshCw aria-hidden />Reload checker</Button></div></AlertDescription></Alert>
      )}
      <div className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        {[["Sessions", data.sessions], ["Simulated receipts", data.receipts], ["Audit events", data.events]].map(([k, v]) => (
          <Card key={k as string}><CardContent className="pt-4"><Field label={k as string}><span className="text-2xl font-semibold tabular-nums">{v}</span></Field></CardContent></Card>
        ))}
        <Card><CardContent className="pt-4"><Field label="Last event">{data.last_event ? <span className="text-sm">{data.last_event.kind} · <Mono>{data.last_event.ref}</Mono></span> : "—"}</Field></CardContent></Card>
      </div>
      {data.sessions === 0 ? <EmptyState title="No check-ins yet">Run a scenario in the Check-in simulator, or the Controlled Failure Lab.</EmptyState> : (
        <div className="grid gap-3 md:grid-cols-3">
          <Counts title="Check reports" data={data.reports_by_status} />
          <Counts title="Client sentences" data={data.sentences_by_final} />
          <Counts title="Proposals" data={data.proposals_by_status} />
        </div>
      )}
      <p className="mt-6 text-xs text-muted-foreground">Database: <Mono>{data.database}</Mono></p>
    </div>
  )
}

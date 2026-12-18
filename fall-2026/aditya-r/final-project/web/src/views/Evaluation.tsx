import { Bar, BarChart, CartesianGrid, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Mono, PageHeader, rate } from "@/components/common"
import type { Metrics } from "@/lib/api"
import { INK, METHODS, METHOD_COLOR, METHOD_LABEL } from "@/lib/palette"
import { useApi } from "@/lib/useApi"

type Result = { method: string; skipped?: string; threshold?: number | null; created_at?: string; model_revision?: string
  overall?: Metrics; by_case_type?: Record<string, Metrics>; by_topic?: Record<string, Metrics>
  predictions?: { id: string; label: number; case_type: string; score: string | null; pred: number; text?: string }[] }
type Eval = { splits: Record<string, Record<string, Result>>; final: Record<string, unknown> | null }

const pct = (v: number | null | undefined) => (v === null || v === undefined ? null : Math.round(v * 1000) / 10)

function MetricChart({ results }: { results: Record<string, Result> }) {
  const present = METHODS.filter((m) => results[m]?.overall)
  const rows = (["recall", "fpr", "precision", "f2"] as const).map((k) => ({
    metric: k === "fpr" ? "FPR (lower is better)" : k === "f2" ? "F2" : k[0].toUpperCase() + k.slice(1),
    ...Object.fromEntries(present.map((m) => [m, pct(results[m].overall![k].value)])),
  }))
  return (
    <div className="h-72 w-full" role="img" aria-label="Development metrics by method; the same numbers are in the table below">
      <ResponsiveContainer>
        <BarChart data={rows} margin={{ top: 20, right: 8, left: 0, bottom: 0 }} barGap={2}>
          <CartesianGrid vertical={false} stroke={INK.grid} />
          <XAxis dataKey="metric" tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} />
          <YAxis domain={[0, 100]} unit="%" tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} width={44} />
          <Tooltip formatter={(v) => (v === null ? "N/A" : `${v}%`)} cursor={{ fill: "#f1f5f9" }} />
          <Legend formatter={(m: string) => <span style={{ color: INK.primary }}>{METHOD_LABEL[m] ?? m}</span>} />
          {present.map((m) => (
            <Bar key={m} dataKey={m} fill={METHOD_COLOR[m]} radius={[4, 4, 0, 0]} maxBarSize={28} isAnimationActive={false}>
              <LabelList dataKey={m} position="top" fill={INK.primary} fontSize={11} formatter={(v) => (v === null || v === undefined ? "N/A" : `${v}`)} />
            </Bar>))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function MetricTable({ results }: { results: Record<string, Result> }) {
  return (
    <Table><TableHeader><TableRow><TableHead>Method</TableHead><TableHead className="text-right">TP</TableHead><TableHead className="text-right">FP</TableHead><TableHead className="text-right">TN</TableHead><TableHead className="text-right">FN</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead><TableHead>Precision</TableHead><TableHead>F2</TableHead><TableHead>Threshold</TableHead></TableRow></TableHeader>
      <TableBody>{METHODS.map((m) => { const r = results[m]; if (!r) return null; const o = r.overall
        return (<TableRow key={m}><TableCell>{METHOD_LABEL[m]}</TableCell>
          {o ? (<><TableCell className="text-right tabular-nums">{o.TP}</TableCell><TableCell className="text-right tabular-nums">{o.FP}</TableCell><TableCell className="text-right tabular-nums">{o.TN}</TableCell><TableCell className="text-right tabular-nums">{o.FN}</TableCell>
            <TableCell>{rate(o.recall)}</TableCell><TableCell>{rate(o.fpr)}</TableCell><TableCell>{rate(o.precision)}</TableCell><TableCell>{rate(o.f2)}</TableCell><TableCell>{r.threshold ?? "—"}</TableCell></>)
            : <TableCell colSpan={9} className="text-slate-500">not available: {r.skipped}</TableCell>}
        </TableRow>) })}</TableBody></Table>
  )
}

function GroupTable({ results, field }: { results: Record<string, Result>; field: "by_case_type" | "by_topic" }) {
  const present = METHODS.filter((m) => results[m]?.[field])
  if (!present.length) return null
  const groups = Object.keys(results[present[0]][field]!)
  return (
    <Table><TableHeader><TableRow><TableHead>{field === "by_case_type" ? "Case type" : "Topic"}</TableHead>{present.map((m) => <TableHead key={m}>{METHOD_LABEL[m]}: flagged / rows</TableHead>)}</TableRow></TableHeader>
      <TableBody>{groups.map((g) => (<TableRow key={g}><TableCell>{g}</TableCell>{present.map((m) => { const x = results[m][field]![g]
        return <TableCell key={m} className="tabular-nums">{x.TP + x.FP} / {x.TP + x.FP + x.TN + x.FN} <span className="text-xs text-slate-500">(TP {x.TP}, FP {x.FP}, FN {x.FN})</span></TableCell> })}</TableRow>))}</TableBody></Table>
  )
}

export default function EvaluationView() {
  const { data, error } = useApi<Eval>("/evaluation")
  if (error) return <ErrorNote error={error} />
  if (!data) return <p className="text-sm text-slate-500">Loading…</p>
  const dev = data.splits.dev ?? {}
  const ch = data.splits.challenges ?? {}
  return (
    <div>
      <PageHeader title="Model evaluation">Read from saved prediction files (<Mono>runs/eval/</Mono>), never computed in the browser. Numerators and denominators are shown with every rate; N/A means a zero denominator. The D4 pass mark applies only to the single final held-out run: F2 strictly above the frozen keyword baseline, recall ≥ 85% (17/20) and FPR ≤ 15% (3/20), before rule corrections.</PageHeader>
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Development set (320 rows, 160 positive)</CardTitle></CardHeader>
        <CardContent>{Object.keys(dev).length ? (<><MetricChart results={dev} /><MetricTable results={dev} /></>) : <EmptyState title="No development scores saved yet" />}</CardContent></Card>
      {Object.keys(dev).length > 0 && <div className="mb-4 grid gap-4 xl:grid-cols-2">
        <Card><CardHeader><CardTitle className="text-sm">Development by case type</CardTitle></CardHeader><CardContent className="overflow-x-auto"><GroupTable results={dev} field="by_case_type" /></CardContent></Card>
        <Card><CardHeader><CardTitle className="text-sm">Development by topic</CardTitle></CardHeader><CardContent className="overflow-x-auto"><GroupTable results={dev} field="by_topic" /></CardContent></Card></div>}
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">The five known challenges (never trained on or used for selection)</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">{Object.keys(ch).length ? (
          <Table><TableHeader><TableRow><TableHead>ID</TableHead><TableHead>Sentence</TableHead><TableHead>Label</TableHead>{METHODS.filter((m) => ch[m]?.predictions).map((m) => <TableHead key={m}>{METHOD_LABEL[m]}</TableHead>)}</TableRow></TableHeader>
            <TableBody>{ch.keyword?.predictions?.map((p) => (<TableRow key={p.id}><TableCell><Mono>{p.id}</Mono></TableCell><TableCell className="max-w-96 whitespace-normal">{p.text}</TableCell><TableCell>{p.label} · {p.case_type}</TableCell>
              {METHODS.filter((m) => ch[m]?.predictions).map((m) => { const q = ch[m].predictions!.find((x) => x.id === p.id)!
                return <TableCell key={m}>{q.pred ? "flag" : "no flag"}{q.score ? ` (${Number(q.score).toFixed(3)})` : ""} · {q.pred === p.label ? "correct" : "wrong"}</TableCell> })}</TableRow>))}</TableBody></Table>
        ) : <EmptyState title="Challenges not scored yet" />}{ch.keyword && <p className="mt-2 text-xs text-slate-500">CH-2 (“my legs gave out”) is labelled a fall as an interpretation of an indirect cue (Aditya, 2026-12-18); its result is reported as a limitation.</p>}</CardContent></Card>
      <Card><CardHeader><CardTitle className="text-sm">Held-out set (40 rows, sealed)</CardTitle></CardHeader><CardContent>
        {data.final ? <pre className="overflow-x-auto text-xs">{JSON.stringify(data.final, null, 2)}</pre> :
          <EmptyState title="Final evaluation not run yet">The sealed held-out file is never read by this dashboard. Its single authorized evaluation runs once, after code, weights, thresholds and baselines are frozen; only the committed result files will appear here.</EmptyState>}</CardContent></Card>
    </div>
  )
}

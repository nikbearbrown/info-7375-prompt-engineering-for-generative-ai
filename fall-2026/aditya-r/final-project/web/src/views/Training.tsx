import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Field, Mono, PageHeader, rate } from "@/components/common"
import type { Metrics } from "@/lib/api"
import { INK } from "@/lib/palette"
import { useApi } from "@/lib/useApi"

type Epoch = { epoch: number; step: number; dev_loss: number; threshold: number; constraint_met?: boolean; dev_metrics: Metrics }
type RunRec = { run_id: string; log: { step: number; epoch: number; train_loss?: number; lr?: number; dev_loss?: number; dev_f2?: number }[]; epochs: Epoch[]
  run: { duration_s: number; steps: number; config: Record<string, unknown>; environment: Record<string, unknown>; data: Record<string, string>; selected: Record<string, unknown>; process?: Record<string, unknown> } }

function LineFig({ data, x, y, label, unit = "" }: { data: object[]; x: string; y: string; label: string; unit?: string }) {
  return (
    <figure><figcaption className="mb-1 text-xs font-medium text-slate-600">{label}</figcaption>
      <div className="h-56" role="img" aria-label={`${label}; values in the table`}><ResponsiveContainer><LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={INK.grid} />
        <XAxis dataKey={x} tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} width={48} unit={unit} />
        <Tooltip />
        <Line type="monotone" dataKey={y} stroke="#257de0" strokeWidth={2} dot={data.length <= 12 ? { r: 4 } : false} isAnimationActive={false} />
      </LineChart></ResponsiveContainer></div></figure>
  )
}

export default function TrainingView() {
  const { data, error } = useApi<{ runs: RunRec[]; config: Record<string, unknown> | null }>("/training")
  if (error) return <ErrorNote error={error} />
  if (!data) return <p className="text-sm text-slate-500">Loading…</p>
  return (
    <div>
      <PageHeader title="Training and experiments">Read from recorded runs in <Mono>runs/training/</Mono>. This dashboard cannot start training: Aditya launches it from his terminal.</PageHeader>
      {data.runs.length === 0 ? (
        <EmptyState title="No training run recorded yet">Command (run by Aditya): <Mono>.venv/bin/python -B -m train.finetune</Mono>. Approved configuration:
          <pre className="mt-2 overflow-x-auto rounded bg-slate-50 p-2 text-xs">{JSON.stringify(data.config, null, 2)}</pre></EmptyState>
      ) : data.runs.map((r) => {
        const train = r.log.filter((l) => l.train_loss !== undefined)
        const sel = r.run.selected as { selected_epoch?: number; threshold?: number; selection_rule?: string; model_revision?: string }
        return (
          <Card key={r.run_id} className="mb-4"><CardHeader><CardTitle className="text-sm">Run <Mono>{r.run_id}</Mono></CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <Field label="Selected epoch · threshold">{sel.selected_epoch} · {sel.threshold}</Field>
                <Field label="Steps · duration">{r.run.steps} · {Math.round(r.run.duration_s)} s</Field>
                <Field label="Device">{String(r.run.environment.device ?? "—")}</Field>
                <Field label="Model revision"><Mono>{sel.model_revision}</Mono></Field>
              </div>
              <p className="text-xs text-slate-600">Selection rule: {sel.selection_rule}</p>
              <div className="grid gap-4 lg:grid-cols-3">
                <LineFig data={train} x="step" y="train_loss" label="Training loss by step" />
                <LineFig data={r.epochs} x="epoch" y="dev_loss" label="Development loss by epoch" />
                <LineFig data={r.epochs.map((e) => ({ epoch: e.epoch, f2: e.dev_metrics.f2.value === null ? null : Math.round(e.dev_metrics.f2.value * 1000) / 10 }))} x="epoch" y="f2" unit="%" label="Development F2 by epoch (at that epoch's chosen threshold)" />
              </div>
              <Table><TableHeader><TableRow><TableHead>Epoch</TableHead><TableHead>Dev loss</TableHead><TableHead>Threshold</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead><TableHead>F2</TableHead></TableRow></TableHeader>
                <TableBody>{r.epochs.map((e) => <TableRow key={e.epoch}><TableCell>{e.epoch}{e.epoch === sel.selected_epoch ? " (selected)" : ""}</TableCell><TableCell className="tabular-nums">{e.dev_loss.toFixed(4)}</TableCell><TableCell>{e.threshold}</TableCell><TableCell>{rate(e.dev_metrics.recall)}</TableCell><TableCell>{rate(e.dev_metrics.fpr)}</TableCell><TableCell>{rate(e.dev_metrics.f2)}</TableCell></TableRow>)}</TableBody></Table>
              <details><summary className="cursor-pointer text-sm font-medium">Data hashes, environment and process record</summary>
                <pre className="mt-2 overflow-x-auto rounded bg-slate-50 p-2 text-xs">{JSON.stringify({ data: r.run.data, environment: r.run.environment, process: r.run.process }, null, 2)}</pre></details>
            </CardContent></Card>
        )
      })}
    </div>
  )
}

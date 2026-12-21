import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Field, Loading, Mono, PageHeader, StatusBadge, codeCls, rate } from "@/components/common"
import type { Metrics } from "@/lib/api"
import { INK, TOOLTIP } from "@/lib/palette"
import { useApi } from "@/lib/useApi"

type Epoch = { epoch: number; step: number; dev_loss: number; threshold: number; constraint_met?: boolean; dev_metrics: Metrics }
type RunRec = { run_id: string; log: { step: number; epoch: number; train_loss?: number; lr?: number; dev_loss?: number; dev_f2?: number }[]; epochs: Epoch[]
  run: { duration_s: number; steps: number; config: Record<string, unknown>; environment: Record<string, unknown>; data: Record<string, string>; selected: Record<string, unknown>; process?: { argv?: string[]; [k: string]: unknown } } }

// One series per chart, so no legend; the line wears the first categorical slot (blue).
function LineFig({ data, x, y, label, unit = "", mark }: { data: object[]; x: string; y: string; label: string; unit?: string; mark?: number }) {
  return (
    <figure><figcaption className="mb-1 text-xs font-medium text-muted-foreground">{label}</figcaption>
      <div className="h-56" role="img" aria-label={`${label}; values in the table`}><ResponsiveContainer><LineChart data={data} margin={{ top: 14, right: 14, left: 0, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={INK.grid} />
        <XAxis dataKey={x} tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={{ stroke: INK.axis }} tickLine={false} />
        <YAxis tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} width={48} unit={unit} domain={["auto", "auto"]} />
        <Tooltip cursor={{ stroke: INK.axis }} {...TOOLTIP} />
        {mark !== undefined && <ReferenceLine x={mark} stroke={INK.secondary} strokeDasharray="4 3" label={{ value: "selected", position: "top", fill: INK.secondary, fontSize: 11 }} />}
        <Line type="linear" dataKey={y} stroke="var(--series-keyword)" strokeWidth={2} dot={data.length <= 12 ? { r: 4, fill: "var(--series-keyword)", stroke: "var(--card)", strokeWidth: 2 } : false}
          activeDot={{ r: 5, stroke: "var(--card)", strokeWidth: 2 }} isAnimationActive={false} />
      </LineChart></ResponsiveContainer></div></figure>
  )
}

const CONFIG_KEYS: [string, string][] = [["base_model", "Base model"], ["base_revision", "Base revision"], ["seed", "Seed"], ["epochs", "Epochs"],
  ["learning_rate", "Learning rate"], ["weight_decay", "Weight decay"], ["warmup_fraction", "Warm-up fraction"], ["batch_size", "Batch size"],
  ["max_length", "Max tokens"], ["grad_clip", "Gradient clip"], ["untrained_threshold", "Untrained baseline threshold"]]

export default function TrainingView() {
  const { data, error } = useApi<{ runs: RunRec[]; config: Record<string, unknown> | null }>("/training")
  if (error) return <ErrorNote error={error} />
  if (!data) return <Loading />
  return (
    <div>
      <PageHeader title="Training and experiments">Read from recorded runs in <Mono>runs/training/</Mono>. This dashboard cannot start training; it was launched from a terminal outside the dashboard. Weights live in <Mono>models/</Mono> and are not committed.</PageHeader>
      {data.runs.length === 0 ? (
        <EmptyState title="No training run recorded yet">Command: <Mono>.venv/bin/python -B -m train.finetune</Mono>. Approved configuration:
          <pre className={`mt-2 ${codeCls}`}>{JSON.stringify(data.config, null, 2)}</pre></EmptyState>
      ) : data.runs.map((r) => {
        const train = r.log.filter((l) => l.train_loss !== undefined)
        const sel = r.run.selected as { selected_epoch?: number; threshold?: number; selection_rule?: string; model_revision?: string; constraint_met?: boolean }
        const argv = r.run.process?.argv ?? []
        const cap = argv.includes("--max-dev-fpr") ? argv[argv.indexOf("--max-dev-fpr") + 1] : null
        const grid = (r.run.config.threshold_grid as number[] | undefined) ?? []
        const cfg = r.run.config
        return (
          <Card key={r.run_id} className="mb-4"><CardHeader><CardTitle className="text-sm">Run <Mono>{r.run_id}</Mono></CardTitle></CardHeader>
            <CardContent className="space-y-5">
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
                <Field label="Selected epoch">{sel.selected_epoch} of {String(cfg.epochs ?? r.epochs.length)}</Field>
                <Field label="Threshold">{sel.threshold}{grid.length > 0 && sel.threshold === grid[0] ? <span className="block text-xs text-warning">lowest grid value</span> : null}</Field>
                <Field label="Dev FPR cap">{cap ? `≤ ${cap}` : "none"}</Field>
                <Field label="Constraint met">{sel.constraint_met === undefined ? "—" : <StatusBadge status={sel.constraint_met ? "ok" : "failed"} />}</Field>
                <Field label="Steps · duration">{r.run.steps} · {Math.round(r.run.duration_s)} s</Field>
                <Field label="Device">{String(r.run.environment.device ?? "—")}</Field>
              </div>
              <Field label="Model revision"><Mono>{sel.model_revision}</Mono></Field>
              <p className="text-xs text-muted-foreground">Selection rule: {sel.selection_rule}</p>
              <div className="grid gap-4 lg:grid-cols-3">
                <LineFig data={train} x="step" y="train_loss" label="Training loss by step (logged every 5 steps)" />
                <LineFig data={r.epochs} x="epoch" y="dev_loss" label="Development loss by epoch" mark={sel.selected_epoch} />
                <LineFig data={r.epochs.map((e) => ({ epoch: e.epoch, f2: e.dev_metrics.f2.value === null ? null : Math.round(e.dev_metrics.f2.value * 1000) / 10 }))} x="epoch" y="f2" unit="%" label="Development F2 by epoch (at that epoch's chosen threshold)" mark={sel.selected_epoch} />
              </div>
              {(() => { const lo = r.epochs.reduce((a, e) => (e.dev_loss < a.dev_loss ? e : a), r.epochs[0])
                return lo && lo.epoch !== sel.selected_epoch ? <p className="text-xs text-muted-foreground">Development loss is lowest at epoch {lo.epoch} ({lo.dev_loss.toFixed(4)}), not at the selected epoch {sel.selected_epoch}: selection uses F2 at a threshold, and a rising loss with a steady F2 means the model is growing more confident, including on its mistakes.</p> : null })()}
              <div className="overflow-x-auto"><Table><TableHeader><TableRow><TableHead>Epoch</TableHead><TableHead className="text-right">Dev loss</TableHead><TableHead>Threshold</TableHead><TableHead>Cap met</TableHead><TableHead className="text-right">TP · FP · TN · FN</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead><TableHead>F2</TableHead></TableRow></TableHeader>
                <TableBody>{r.epochs.map((e) => { const m = e.dev_metrics; const chosen = e.epoch === sel.selected_epoch
                  return <TableRow key={e.epoch} className={chosen ? "bg-info-surface hover:bg-info-surface" : ""}><TableCell className="whitespace-nowrap font-medium">{e.epoch}{chosen ? " (selected)" : ""}</TableCell><TableCell className="text-right tabular-nums">{e.dev_loss.toFixed(4)}</TableCell><TableCell>{e.threshold}</TableCell><TableCell>{e.constraint_met === undefined ? "—" : e.constraint_met ? "yes" : "no"}</TableCell><TableCell className="text-right tabular-nums">{m.TP} · {m.FP} · {m.TN} · {m.FN}</TableCell><TableCell>{rate(m.recall)}</TableCell><TableCell>{rate(m.fpr)}</TableCell><TableCell>{rate(m.f2)}</TableCell></TableRow> })}</TableBody></Table></div>
              <section><h3 className="mb-2 text-sm font-semibold">Model configuration</h3>
                <dl className="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2 xl:grid-cols-4">{CONFIG_KEYS.filter(([k]) => cfg[k] !== undefined).map(([k, label]) => (
                  <div key={k} className="min-w-0"><dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</dt><dd className="truncate text-sm" title={String(cfg[k])}>{String(cfg[k])}</dd></div>))}
                  <div className="min-w-0"><dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Threshold grid</dt><dd className="text-sm">{grid.length ? `${grid[0]} to ${grid[grid.length - 1]} (${grid.length} values)` : "—"}</dd></div>
                </dl></section>
              <details><summary className="cursor-pointer text-sm font-medium">Data hashes, environment and process record</summary>
                <pre className={`mt-2 ${codeCls}`}>{JSON.stringify({ data: r.run.data, environment: r.run.environment, process: r.run.process }, null, 2)}</pre></details>
            </CardContent></Card>
        )
      })}
    </div>
  )
}

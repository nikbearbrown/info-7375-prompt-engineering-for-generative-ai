import { Bar, BarChart, CartesianGrid, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Loading, Mono, PageHeader, codeCls, rate } from "@/components/common"
import type { Metrics, Rate } from "@/lib/api"
import { INK, METHODS, METHOD_COLOR, METHOD_LABEL, TOOLTIP } from "@/lib/palette"
import { useApi } from "@/lib/useApi"

type Result = { method: string; skipped?: string; threshold?: number | null; created_at?: string; model_revision?: string
  overall?: Metrics; by_case_type?: Record<string, Metrics>; by_topic?: Record<string, Metrics>
  predictions?: { id: string; label: number; case_type: string; score: string | null; pred: number; text?: string }[] }
type Probe = { phrase: string; dev_positives_with_phrase?: number; flagged_before?: number; flagged_after_removal?: number; phrase_alone_score?: number
  appended?: string; excluded_topic?: string; unflagged_negatives_probed?: number; became_flagged?: number }
type Diagnostics = { threshold: number; model_revision: string; created_at: string
  label_exclusive_ngrams: { ngram: string; only_in_label: number; train_rows: number }[]
  disclosed_phrase_ablation: Probe[]; disclosed_phrase_injection: Probe[]
  keyword_overlap: Record<string, Metrics>
  score_saturation: { negatives: Record<string, number>; positives: Record<string, number>; note: string }
  after_rules: { overall: Metrics; suppressions_by_rule: Record<string, number>; note: string } }
type Eval = { splits: Record<string, Record<string, Result>>; final: Record<string, unknown> | null; diagnostics?: Record<string, { shortcut_diagnostics?: Diagnostics }> }

const pct = (v: number | null | undefined) => (v === null || v === undefined ? null : Math.round(v * 1000) / 10)
const POSITIVE_TYPES = new Set(["true_concern", "unfamiliar_wording"])

function MetricChart({ results }: { results: Record<string, Result> }) {
  const present = METHODS.filter((m) => results[m]?.overall)
  const rows = (["recall", "fpr", "precision", "f2"] as const).map((k) => ({
    metric: k === "fpr" ? "FPR ↓" : k === "f2" ? "F2" : k[0].toUpperCase() + k.slice(1),
    ...Object.fromEntries(present.map((m) => [m, pct(results[m].overall![k].value)])),
  }))
  return (
    <div className="metric-chart h-72 w-full" role="img" aria-label="Development metrics by method; the same numbers are in the table below">
      <ResponsiveContainer>
        <BarChart data={rows} margin={{ top: 20, right: 8, left: 0, bottom: 0 }} barGap={2}>
          <CartesianGrid vertical={false} stroke={INK.grid} />
          <XAxis dataKey="metric" interval={0} tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={{ stroke: INK.axis }} tickLine={false} />
          <YAxis domain={[0, 100]} unit="%" tick={{ fill: INK.secondary, fontSize: 12 }} axisLine={false} tickLine={false} width={44} />
          <Tooltip formatter={(v, m) => [v === null ? "N/A" : `${v}%`, METHOD_LABEL[String(m)] ?? m]} cursor={{ fill: INK.cursor, stroke: "none" }} itemSorter={(it) => METHODS.indexOf(String(it.dataKey))} {...TOOLTIP} />
          <Legend itemSorter={(it) => METHODS.indexOf(String(it.dataKey))} formatter={(m: string) => <span style={{ color: INK.primary }}>{METHOD_LABEL[m] ?? m}</span>} />
          {present.map((m) => (
            <Bar key={m} dataKey={m} fill={METHOD_COLOR[m]} radius={[4, 4, 0, 0]} maxBarSize={28} isAnimationActive={false}>
              <LabelList dataKey={m} position="top" fill={INK.primary} fontSize={11} formatter={(v) => (v === null || v === undefined ? "N/A" : `${v}`)} />
            </Bar>))}
        </BarChart>
      </ResponsiveContainer>
      <p className="sr-only">FPR is the false-positive rate; lower is better.</p>
    </div>
  )
}

function MetricTable({ results }: { results: Record<string, Result> }) {
  return (
    <Table><TableHeader><TableRow><TableHead>Method</TableHead><TableHead className="text-right">TP</TableHead><TableHead className="text-right">FP</TableHead><TableHead className="text-right">TN</TableHead><TableHead className="text-right">FN</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead><TableHead>Precision</TableHead><TableHead>F2</TableHead><TableHead>Threshold</TableHead></TableRow></TableHeader>
      <TableBody>{METHODS.map((m) => { const r = results[m]; if (!r) return null; const o = r.overall
        return (<TableRow key={m}><TableCell className="whitespace-nowrap"><span aria-hidden className="mr-1.5 inline-block size-2.5 rounded-sm align-middle" style={{ background: METHOD_COLOR[m] }} />{METHOD_LABEL[m]}</TableCell>
          {o ? (<><TableCell className="text-right tabular-nums">{o.TP}</TableCell><TableCell className="text-right tabular-nums">{o.FP}</TableCell><TableCell className="text-right tabular-nums">{o.TN}</TableCell><TableCell className="text-right tabular-nums">{o.FN}</TableCell>
            <TableCell>{rate(o.recall)}</TableCell><TableCell>{rate(o.fpr)}</TableCell><TableCell>{rate(o.precision)}</TableCell><TableCell>{rate(o.f2)}</TableCell><TableCell>{r.threshold ?? "—"}</TableCell></>)
            : <TableCell colSpan={9} className="text-muted-foreground">not available: {r.skipped}</TableCell>}
        </TableRow>) })}</TableBody></Table>
  )
}

function Confusion({ m, o }: { m: string; o: Metrics }) {
  const cell = (label: string, n: number, hint: string) => (
    <div className="rounded-md border border-border bg-muted/50 p-2 text-center">
      <div className="text-xl font-semibold tabular-nums">{n}</div>
      <div className="text-xs text-muted-foreground">{label} <span className="sr-only">({hint})</span></div>
    </div>)
  return (
    <figure className="rounded-lg border border-border p-3">
      <figcaption className="mb-2 flex items-center gap-1.5 text-sm font-medium"><span aria-hidden className="inline-block size-2.5 rounded-sm" style={{ background: METHOD_COLOR[m] }} />{METHOD_LABEL[m]}</figcaption>
      <div className="grid grid-cols-[auto_1fr_1fr] items-center gap-1.5 text-xs">
        <span /><span className="text-center text-muted-foreground">flagged</span><span className="text-center text-muted-foreground">not flagged</span>
        <span className="pr-1 text-right text-muted-foreground">concern</span>{cell("TP", o.TP, "true positive")}{cell("FN", o.FN, "missed concern")}
        <span className="pr-1 text-right text-muted-foreground">no concern</span>{cell("FP", o.FP, "false alarm")}{cell("TN", o.TN, "true negative")}
      </div>
    </figure>
  )
}

function GroupTable({ results, field }: { results: Record<string, Result>; field: "by_case_type" | "by_topic" }) {
  const present = METHODS.filter((m) => results[m]?.[field])
  if (!present.length) return null
  const groups = Object.keys(results[present[0]][field]!)
  const rel = (g: string, x: Metrics): string => {
    if (field === "by_case_type") return POSITIVE_TYPES.has(g) ? `recall ${rate(x.recall)}` : `FPR ${rate(x.fpr)}`
    return `recall ${rate(x.recall)} · FPR ${rate(x.fpr)}`
  }
  return (
    <Table><TableHeader><TableRow><TableHead>{field === "by_case_type" ? "Case type" : "Topic"}</TableHead>{present.map((m) => <TableHead key={m}>{METHOD_LABEL[m]}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{groups.map((g) => (<TableRow key={g}><TableCell className="whitespace-nowrap">{g}{field === "by_case_type" && <span className="block text-xs text-muted-foreground">{POSITIVE_TYPES.has(g) ? "positive rows" : "negative rows"}</span>}</TableCell>{present.map((m) => { const x = results[m][field]![g]
        return <TableCell key={m} className="whitespace-normal tabular-nums"><span className="font-medium">{rel(g, x)}</span><span className="block text-xs text-muted-foreground">TP {x.TP} · FP {x.FP} · TN {x.TN} · FN {x.FN}</span></TableCell> })}</TableRow>))}</TableBody></Table>
  )
}

const r1 = (r: Rate) => rate(r)
const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)

function ShortcutPanel({ d }: { d: Diagnostics }) {
  const kw = d.keyword_overlap
  return (
    <div className="space-y-4 text-sm">
      <p className="text-muted-foreground">Development data only (<Mono>eval/diagnose_shortcuts.py</Mono>, {d.created_at}); the held-out set, the practice set and the challenges are never read. Edited sentences are stress probes, not labelled rows, and none of these counts is a D4 number.</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <section><h3 className="mb-1 font-semibold">1 · Removing a disclosed phrase from positives</h3>
          <Table><TableHeader><TableRow><TableHead>Phrase</TableHead><TableHead className="text-right">Rows</TableHead><TableHead className="text-right">Flagged before → after</TableHead><TableHead className="text-right">Phrase alone</TableHead></TableRow></TableHeader>
            <TableBody>{d.disclosed_phrase_ablation.map((p) => <TableRow key={p.phrase}><TableCell>“{p.phrase}”</TableCell><TableCell className="text-right tabular-nums">{p.dev_positives_with_phrase}</TableCell><TableCell className="text-right tabular-nums">{p.flagged_before} → {p.flagged_after_removal}</TableCell><TableCell className="text-right tabular-nums">{p.phrase_alone_score?.toFixed(3)}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">Positives stay flagged without the phrase: the model does not need it to recognise these concerns.</p></section>
        <section><h3 className="mb-1 font-semibold">2 · Appending a disclosed phrase to unflagged negatives</h3>
          <Table><TableHeader><TableRow><TableHead>Appended</TableHead><TableHead>Probed rows</TableHead><TableHead className="text-right">Became flagged</TableHead></TableRow></TableHeader>
            <TableBody>{d.disclosed_phrase_injection.map((p) => <TableRow key={p.phrase}><TableCell>“{p.appended?.trim()}”</TableCell><TableCell>{p.unflagged_negatives_probed} (outside the {p.excluded_topic?.replace("_", "-")} topic)</TableCell><TableCell className="text-right font-medium tabular-nums">{p.became_flagged} / {p.unflagged_negatives_probed}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">Consistent with shortcut learning: the phrase alone scores low, yet appending it to unrelated, correctly cleared sentences pushes many over the threshold. Appended sentences are unnatural, so this is a stress probe, not a measured error rate.</p></section>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <section><h3 className="mb-1 font-semibold">3 · Errors when the keyword baseline fires vs. stays silent</h3>
          <Table><TableHeader><TableRow><TableHead>Rows</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead></TableRow></TableHeader>
            <TableBody>{Object.entries(kw).map(([k, v]) => <TableRow key={k}><TableCell>{k.replace("_", " ")}</TableCell><TableCell>{r1(v.recall)}</TableCell><TableCell>{r1(v.fpr)}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">False alarms concentrate where a topic word appears (fall history, worry about falling, “no falls at all”).</p></section>
        <section><h3 className="mb-1 font-semibold">4 · Score saturation at threshold {d.threshold}</h3>
          <Table><TableBody>
            <TableRow><TableCell>Negatives ≥ threshold / ≥ 0.5 / ≥ 0.9 / ≥ 0.99</TableCell><TableCell className="text-right tabular-nums">{d.score_saturation.negatives[">=threshold"]} / {d.score_saturation.negatives[">=0.5"]} / {d.score_saturation.negatives[">=0.9"]} / {d.score_saturation.negatives[">=0.99"]} of {d.score_saturation.negatives.n}</TableCell></TableRow>
            <TableRow><TableCell>Positives below threshold / below 0.5</TableCell><TableCell className="text-right tabular-nums">{d.score_saturation.positives["<threshold"]} / {d.score_saturation.positives["<0.5"]} of {d.score_saturation.positives.n}</TableCell></TableRow>
          </TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">{cap(d.score_saturation.note)}.</p></section>
      </div>
      <section><h3 className="mb-1 font-semibold">5 · Training n-grams that occur under one label only (≥ 15 rows)</h3>
        <ul className="flex flex-wrap gap-1.5">{d.label_exclusive_ngrams.slice(0, 24).map((g) => (
          <li key={g.ngram} className={`rounded-md border px-1.5 py-0.5 text-xs ${g.only_in_label ? "border-warning-border bg-warning-surface text-warning" : "border-info-border bg-info-surface text-info"}`}>
            “{g.ngram}” · {g.only_in_label ? "positive only" : "negative only"} · {g.train_rows}</li>))}</ul>
        <p className="mt-1 text-xs text-muted-foreground">Template-bound wording the model could use instead of meaning. “box” occurs only in positives, which matches the false alarms on “the pill box is empty … so I've had my pills”.</p></section>
      <section className="rounded-md border border-border bg-muted/40 p-3"><h3 className="mb-1 font-semibold">6 · Runtime pipeline on dev (model flag, then rules may suppress)</h3>
        <p>TP {d.after_rules.overall.TP} · FP {d.after_rules.overall.FP} · TN {d.after_rules.overall.TN} · FN {d.after_rules.overall.FN} · recall {r1(d.after_rules.overall.recall)} · FPR {r1(d.after_rules.overall.fpr)} · suppressions {Object.entries(d.after_rules.suppressions_by_rule).map(([k, v]) => `${k} ${v}`).join(", ")}</p>
        <p className="mt-1 text-xs text-muted-foreground">{cap(d.after_rules.note)}. D4 is judged on the model alone, before rule corrections.</p></section>
    </div>
  )
}

export default function EvaluationView() {
  const { data, error } = useApi<Eval>("/evaluation")
  if (error) return <ErrorNote error={error} />
  if (!data) return <Loading />
  const dev = data.splits.dev ?? {}
  const ch = data.splits.challenges ?? {}
  const diag = data.diagnostics?.dev?.shortcut_diagnostics
  const ft = dev.finetuned
  return (
    <div>
      <PageHeader title="Model evaluation">Read from saved prediction files (<Mono>runs/eval/</Mono>), never computed in the browser. Numerators and denominators are shown with every rate; N/A means a zero denominator. The D4 pass mark applies only to the single final held-out run: F2 strictly above the frozen keyword baseline, recall ≥ 85% (17/20) and FPR ≤ 15% (3/20), before rule corrections.</PageHeader>
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Development set (320 rows, 160 positive): keyword baseline vs. untrained vs. fine-tuned</CardTitle></CardHeader>
        <CardContent>{Object.keys(dev).length ? (<><MetricChart results={dev} /><p className="mb-2 text-center text-xs text-muted-foreground">FPR ↓: false-positive rate, lower is better. All other metrics: higher is better.</p><MetricTable results={dev} />
          {ft?.overall && <p className="mt-2 text-xs text-muted-foreground">The fine-tuned threshold ({ft.threshold}) was chosen on this same development set under the approved cap (dev FPR ≤ 0.15) and sits at the lowest grid value, with dev FPR exactly at the cap. These development numbers are therefore optimistic; only the sealed held-out run can say whether D4 is met.</p>}</>)
          : <EmptyState title="No development scores saved yet" />}</CardContent></Card>
      {Object.keys(dev).length > 0 && (<>
        <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Confusion matrices (development)</CardTitle></CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-3">{METHODS.filter((m) => dev[m]?.overall).map((m) => <Confusion key={m} m={m} o={dev[m].overall!} />)}</CardContent></Card>
        <div className="mb-4 grid gap-4 xl:grid-cols-2">
          <Card><CardHeader><CardTitle className="text-sm">Development by case type</CardTitle></CardHeader><CardContent className="overflow-x-auto"><GroupTable results={dev} field="by_case_type" /></CardContent></Card>
          <Card><CardHeader><CardTitle className="text-sm">Development by topic</CardTitle></CardHeader><CardContent className="overflow-x-auto"><GroupTable results={dev} field="by_topic" /></CardContent></Card></div></>)}
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Shortcut-learning diagnostics (fine-tuned model, development only)</CardTitle></CardHeader>
        <CardContent>{diag ? <ShortcutPanel d={diag} /> : <EmptyState title="Diagnostics not run yet">Command: <Mono>.venv/bin/python -B -m eval.diagnose_shortcuts</Mono></EmptyState>}</CardContent></Card>
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">The five known challenges (never trained on or used for selection)</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">{Object.keys(ch).length ? (
          <Table><TableHeader><TableRow><TableHead>ID</TableHead><TableHead>Sentence</TableHead><TableHead>Label</TableHead>{METHODS.filter((m) => ch[m]?.predictions).map((m) => <TableHead key={m}>{METHOD_LABEL[m]}</TableHead>)}</TableRow></TableHeader>
            <TableBody>{ch.keyword?.predictions?.map((p) => (<TableRow key={p.id}><TableCell><Mono>{p.id}</Mono></TableCell><TableCell className="max-w-96 whitespace-normal">{p.text}</TableCell><TableCell className="whitespace-nowrap">{p.label} · {p.case_type}</TableCell>
              {METHODS.filter((m) => ch[m]?.predictions).map((m) => { const q = ch[m].predictions!.find((x) => x.id === p.id)!; const ok = q.pred === p.label
                return <TableCell key={m} className="whitespace-nowrap">{q.pred ? "flag" : "no flag"}{q.score ? ` (${Number(q.score).toFixed(3)})` : ""} · <span className={ok ? "text-success" : "font-medium text-danger"}>{ok ? "✓ correct" : "✕ wrong"}</span></TableCell> })}</TableRow>))}</TableBody></Table>
        ) : <EmptyState title="Challenges not scored yet" />}{ch.keyword && <p className="mt-2 text-xs text-muted-foreground">CH-2 (“my legs gave out”) is labelled a fall as an interpretation of an indirect cue (Aditya, 2026-12-18); its result is reported as a limitation.</p>}</CardContent></Card>
      <Card><CardHeader><CardTitle className="text-sm">Held-out set (40 rows, sealed)</CardTitle></CardHeader><CardContent>
        {data.final ? <pre className={codeCls}>{JSON.stringify(data.final, null, 2)}</pre> :
          <EmptyState title="Final evaluation not run yet">The sealed held-out file is never read by this dashboard. Its single authorized evaluation runs once, after code, weights, thresholds and baselines are frozen; only the committed result files will appear here.</EmptyState>}</CardContent></Card>
    </div>
  )
}

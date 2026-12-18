import type { ReactNode } from "react"
import { CheckCircle2, XCircle } from "lucide-react"
import { Bar, BarChart, CartesianGrid, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EmptyState, ErrorNote, Loading, Mono, PageHeader, rate } from "@/components/common"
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
type Check = boolean
type WfRow = { id: string; label: number; case_type: string; concern_type: string; outcome: string; workflow_pred: number; attributed: boolean; inspectable?: boolean
  review_concern_types: string[]; sentences: { model_score: number | null; model_flag: boolean | null; rule_reasons: string[]; final: string }[] }
type Workflow = { model_revision: string; threshold: number; overall: Metrics; by_case_type: Record<string, Metrics>; outcomes_by_case_type: Record<string, Record<string, number>>
  counts: Record<string, number>; rows?: WfRow[] }
type Summary = { meta: { started_at: string; finished_at: string; head: string; heldout_sha256: string; seal: string; freeze_ok: boolean; rows: number; command: string; protocol_errors: number }
  acceptance: { ran: number; result_line: string; skipped: number; passed: boolean }
  verdicts: { d4_model_only: Record<string, Check>; d6_workflow: Record<string, Check | string> }
  sensitivity: unknown; model_only: Record<string, Result>; workflow: Workflow }
type Leak = { corpora: Record<string, number>; exact: unknown[]; near: { row: string; corpus: string; source: string; jaccard: number }[]; stop: boolean
  closest: Record<string, { jaccard: number; row: string; source: string }>; practice_set_present: boolean }
type Cause = { id: string; label: number; case_type: string; concern_type: string; frozen_outcome: string; model_only_score: string; finals: string[]; rules_fired: string[]; cause: string }
type Posthoc = { workflow_miss_causes: Cause[]; corrected_counts: Record<string, number>
  shortcut_probe: { phrase_counts: Record<string, Record<string, number>>; negatives_keyword_fires: { n: number; finetuned_fp: number }; negatives_keyword_silent: { n: number; finetuned_fp: number }
    score_saturation: Record<string, number> } }
type Final = { "summary.json"?: Summary; "model_only.json"?: Record<string, Result>; "workflow.json"?: Workflow; "leakage.json"?: Leak; "attempt.json"?: { stage: string } }
type Eval = { splits: Record<string, Record<string, Result>>; final: Final | null; posthoc?: { "heldout_posthoc.json"?: Posthoc }; diagnostics?: Record<string, { shortcut_diagnostics?: Diagnostics }> }

const pct = (v: number | null | undefined) => (v === null || v === undefined ? null : Math.round(v * 1000) / 10)
const POSITIVE_TYPES = new Set(["true_concern", "unfamiliar_wording"])

function MetricChart({ results, label = "Development metrics by method" }: { results: Record<string, Result>; label?: string }) {
  const present = METHODS.filter((m) => results[m]?.overall)
  const rows = (["recall", "fpr", "precision", "f2"] as const).map((k) => ({
    metric: k === "fpr" ? "FPR ↓" : k === "f2" ? "F2" : k[0].toUpperCase() + k.slice(1),
    ...Object.fromEntries(present.map((m) => [m, pct(results[m].overall![k].value)])),
  }))
  return (
    <div className="metric-chart h-72 w-full" role="img" aria-label={`${label}; the same numbers are in the table below`}>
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

function Confusion({ m, o, title, color }: { m: string; o: Metrics; title?: string; color?: string }) {
  const cell = (label: string, n: number, hint: string) => (
    <div className="rounded-md border border-border bg-muted/50 p-2 text-center">
      <div className="text-xl font-semibold tabular-nums">{n}</div>
      <div className="text-xs text-muted-foreground">{label} <span className="sr-only">({hint})</span></div>
    </div>)
  return (
    <figure className="rounded-lg border border-border p-3">
      <figcaption className="mb-2 flex items-center gap-1.5 text-sm font-medium"><span aria-hidden className="inline-block size-2.5 rounded-sm" style={{ background: color ?? METHOD_COLOR[m] }} />{title ?? METHOD_LABEL[m]}</figcaption>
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
        <section className="min-w-0 overflow-x-auto"><h3 className="mb-1 font-semibold">1 · Removing a disclosed phrase from positives</h3>
          <Table><TableHeader><TableRow><TableHead>Phrase</TableHead><TableHead className="text-right">Rows</TableHead><TableHead className="text-right">Flagged before → after</TableHead><TableHead className="text-right">Phrase alone</TableHead></TableRow></TableHeader>
            <TableBody>{d.disclosed_phrase_ablation.map((p) => <TableRow key={p.phrase}><TableCell>“{p.phrase}”</TableCell><TableCell className="text-right tabular-nums">{p.dev_positives_with_phrase}</TableCell><TableCell className="text-right tabular-nums">{p.flagged_before} → {p.flagged_after_removal}</TableCell><TableCell className="text-right tabular-nums">{p.phrase_alone_score?.toFixed(3)}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">Positives stay flagged without the phrase: the model does not need it to recognise these concerns.</p></section>
        <section className="min-w-0 overflow-x-auto"><h3 className="mb-1 font-semibold">2 · Appending a disclosed phrase to unflagged negatives</h3>
          <Table><TableHeader><TableRow><TableHead>Appended</TableHead><TableHead>Probed rows</TableHead><TableHead className="text-right">Became flagged</TableHead></TableRow></TableHeader>
            <TableBody>{d.disclosed_phrase_injection.map((p) => <TableRow key={p.phrase}><TableCell>“{p.appended?.trim()}”</TableCell><TableCell>{p.unflagged_negatives_probed} (outside the {p.excluded_topic?.replace("_", "-")} topic)</TableCell><TableCell className="text-right font-medium tabular-nums">{p.became_flagged} / {p.unflagged_negatives_probed}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">Consistent with shortcut learning: the phrase alone scores low, yet appending it to unrelated, correctly cleared sentences pushes many over the threshold. Appended sentences are unnatural, so this is a stress probe, not a measured error rate.</p></section>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="min-w-0 overflow-x-auto"><h3 className="mb-1 font-semibold">3 · Errors when the keyword baseline fires vs. stays silent</h3>
          <Table><TableHeader><TableRow><TableHead>Rows</TableHead><TableHead>Recall</TableHead><TableHead>FPR</TableHead></TableRow></TableHeader>
            <TableBody>{Object.entries(kw).map(([k, v]) => <TableRow key={k}><TableCell>{k.replace("_", " ")}</TableCell><TableCell>{r1(v.recall)}</TableCell><TableCell>{r1(v.fpr)}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">False alarms concentrate where a topic word appears (fall history, worry about falling, “no falls at all”).</p></section>
        <section className="min-w-0 overflow-x-auto"><h3 className="mb-1 font-semibold">4 · Score saturation at threshold {d.threshold}</h3>
          <Table><TableBody>
            <TableRow><TableCell>Negatives ≥ threshold / ≥ 0.5 / ≥ 0.9 / ≥ 0.99</TableCell><TableCell className="text-right tabular-nums">{d.score_saturation.negatives[">=threshold"]} / {d.score_saturation.negatives[">=0.5"]} / {d.score_saturation.negatives[">=0.9"]} / {d.score_saturation.negatives[">=0.99"]} of {d.score_saturation.negatives.n}</TableCell></TableRow>
            <TableRow><TableCell>Positives below threshold / below 0.5</TableCell><TableCell className="text-right tabular-nums">{d.score_saturation.positives["<threshold"]} / {d.score_saturation.positives["<0.5"]} of {d.score_saturation.positives.n}</TableCell></TableRow>
          </TableBody></Table>
          <p className="mt-1 text-xs text-muted-foreground">{cap(d.score_saturation.note)}.</p></section>
      </div>
      <section className="min-w-0 overflow-x-auto"><h3 className="mb-1 font-semibold">5 · Training n-grams that occur under one label only (≥ 15 rows)</h3>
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


function Verdict({ ok, children }: { ok: boolean; children: ReactNode }) {
  const Icon = ok ? CheckCircle2 : XCircle
  return <li className="flex gap-2"><Icon aria-hidden className={`mt-0.5 size-4 shrink-0 ${ok ? "text-success" : "text-danger"}`} /><span><span className={`font-medium ${ok ? "text-success" : "text-danger"}`}>{ok ? "Pass" : "Fail"}</span> · {children}</span></li>
}

function VerdictPanel({ title, ok, sub, children }: { title: string; ok: boolean; sub: string; children: ReactNode }) {
  return (
    <section className={`rounded-lg border p-4 ${ok ? "border-success-border bg-success-surface" : "border-danger-border bg-danger-surface"}`}>
      <h3 className="flex flex-wrap items-baseline gap-x-2 text-sm font-semibold text-foreground">{title}<span className={`text-base ${ok ? "text-success" : "text-danger"}`}>{ok ? "PASS" : "FAIL"}</span></h3>
      <p className="mb-2 text-xs text-muted-foreground">{sub}</p>
      <ul className="space-y-1.5 text-sm text-foreground">{children}</ul>
    </section>
  )
}

const OUTCOME_LABEL: Record<string, string> = { caught: "caught", correct_negative: "correctly cleared", rule_rescue: "false flag removed by a rule", false_alert: "false alert reached review",
  model_miss: "model missed it", incorrect_suppression: "flagged, did not reach review", attribution_failure: "attribution failed", operational_failure: "operational failure" }

function FinalSection({ f, ph }: { f: Final; ph?: Posthoc }) {
  const s = f["summary.json"], mo = f["model_only.json"], wf = f["workflow.json"], leak = f["leakage.json"]
  if (!s || !mo || !wf) return <EmptyState title={`Final evaluation stopped at stage “${f["attempt.json"]?.stage ?? "unknown"}”`}>See <Mono>eval/results/final/attempt.json</Mono>.</EmptyState>
  const d4 = s.verdicts.d4_model_only, d6 = s.verdicts.d6_workflow, ft = mo.finetuned.overall!, kw = mo.keyword.overall!, c = wf.counts
  const unroutable = (ph?.workflow_miss_causes ?? []).filter((x) => x.cause.startsWith("flagged but unroutable"))
  const misses = (ph?.workflow_miss_causes ?? []).filter((x) => x.frozen_outcome === "model_miss")
  const alerts = (ph?.workflow_miss_causes ?? []).filter((x) => x.frozen_outcome === "false_alert")
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">Run once, {s.meta.started_at.replace("T", " ").replace("Z", " UTC")}, at commit <Mono>{s.meta.head.slice(0, 10)}</Mono> under the committed freeze (<Mono>eval/FREEZE.json</Mono>). Seal {s.meta.seal} (<Mono>{s.meta.heldout_sha256.slice(0, 12)}…</Mono>), {s.meta.rows} rows (20 positive, 20 negative), structure check {s.meta.protocol_errors} errors, leakage {leak ? `${leak.exact.length} exact, ${leak.near.length} near-duplicates` : "n/a"}. No retraining, threshold or rule change, row removal or rerun followed. Sentence text stays private; this page shows ids, case types and scores.</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <VerdictPanel title="D4 · fine-tuned model alone, before rules" ok={!!d4.pass} sub="Aditya's pass mark (gates §5.4); same as prediction P-02. All three must hold.">
          <Verdict ok={!!d4.f2_strictly_higher}>F2 {rate(ft.f2)} vs keyword {rate(kw.f2)} (strictly higher required)</Verdict>
          <Verdict ok={!!d4["recall_at_least_0.85"]}>recall {rate(ft.recall)} (≥ 17/20 required)</Verdict>
          <Verdict ok={!!d4["fpr_at_most_0.15"]}>false-positive rate {rate(ft.fpr)} (≤ 3/20 required). <b>Exactly at the limit</b>: one more false alarm would have failed D4.</Verdict>
        </VerdictPanel>
        <VerdictPanel title="D6 · end-to-end workflow, model plus rules" ok={!!d6.pass_automated_parts} sub="Aditya's workflow criteria (gates §5.4). Every row is ingested, checked and, if flagged, turned into a review item with linked evidence.">
          <Verdict ok={!!d6.positives_reaching_review_at_least_17}>{c.positives_reaching_review_attributed}/20 positives reached review, attributed and source-linked (≥ 17 required)</Verdict>
          <Verdict ok={!!d6.negatives_reaching_review_at_most_3}>{c.negatives_reaching_review}/20 negatives reached review (≤ 3 allowed)</Verdict>
          <Verdict ok={!!d6.no_silent_skips && !!d6.no_operational_failures}>{c.silent_skips} silent skips, {c.operational_failures} operational failures</Verdict>
          <Verdict ok={!!d6.every_negative_inspectable}>every negative stays inspectable ({20 - c.negatives_not_inspectable}/20)</Verdict>
          <Verdict ok={!!d6.acceptance_suite_passed}>acceptance suite in the same run: {s.acceptance.ran} tests, {s.acceptance.result_line}, {s.acceptance.skipped} skipped (includes the three professor cases)</Verdict>
          <Verdict ok={!!d6.zero_receipts_in_evaluation}>{c.receipts_written} receipts written by the evaluation</Verdict>
          <li className="text-xs text-muted-foreground">The reviewed recovery is judged from Aditya's recorded demonstration (Controlled Failure Lab page), not by this script.</li>
        </VerdictPanel>
      </div>
      <div className="rounded-md border border-warning-border bg-warning-surface p-3 text-sm text-foreground">
        <p className="font-medium text-warning">Why the workflow fell short</p>
        <p>The model flagged {ft.TP} of {ft.TP + ft.FN} positives. {unroutable.length} of those ({unroutable.map((x) => `${x.id}, ${x.case_type} ${x.concern_type}, score ${Number(x.model_only_score).toFixed(4)}`).join("; ")}) contained no concern vocabulary, so the router could not assign a concern type. By design such a sentence stays <b>needs review</b> in the report and no review item reaches the coordinator. Suppression rules fired on {ph?.corrected_counts.rule_suppressions_of_positives ?? "?"} positives. The frozen script labels these rows “incorrect suppression”; the corrected cause is in <Mono>eval/results/posthoc/heldout_posthoc.json</Mono>. Rules removed {ph?.corrected_counts.rule_rescues ?? c.rule_rescues} of the model's {ft.FP} false alarms.</p>
      </div>
      <Card><CardHeader><CardTitle className="text-sm">Held-out, model only: keyword baseline vs. untrained vs. fine-tuned</CardTitle></CardHeader>
        <CardContent><MetricChart results={mo} label="Held-out metrics by method" /><p className="mb-2 text-center text-xs text-muted-foreground">FPR ↓: false-positive rate, lower is better. All other metrics: higher is better.</p><MetricTable results={mo} />
          <div className="mt-4 grid gap-3 md:grid-cols-4">{METHODS.filter((m) => mo[m]?.overall).map((m) => <Confusion key={m} m={m} o={mo[m].overall!} />)}<Confusion m="workflow" o={wf.overall} title="Workflow (model + rules)" color="var(--muted-foreground)" /></div></CardContent></Card>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card><CardHeader><CardTitle className="text-sm">Held-out by case type, model only</CardTitle></CardHeader><CardContent className="overflow-x-auto"><GroupTable results={mo} field="by_case_type" /></CardContent></Card>
        <Card><CardHeader><CardTitle className="text-sm">Held-out by case type, workflow outcomes</CardTitle></CardHeader><CardContent className="overflow-x-auto">
          <Table><TableHeader><TableRow><TableHead>Case type</TableHead><TableHead>Outcomes (5 rows per negative type)</TableHead></TableRow></TableHeader>
            <TableBody>{Object.entries(wf.outcomes_by_case_type).map(([k, v]) => <TableRow key={k}><TableCell className="whitespace-nowrap">{k}</TableCell><TableCell className="whitespace-normal">{Object.entries(v).map(([o, n]) => `${OUTCOME_LABEL[o] ?? o} ${n}`).join(" · ")}</TableCell></TableRow>)}</TableBody></Table>
          <p className="mt-2 text-xs text-muted-foreground">Workflow: TP {wf.overall.TP} · FP {wf.overall.FP} · TN {wf.overall.TN} · FN {wf.overall.FN}; recall {rate(wf.overall.recall)}, FPR {rate(wf.overall.fpr)}, F2 {rate(wf.overall.f2)}. Correct outcomes {c.correct}/{c.rows}.</p></CardContent></Card>
      </div>
      {ph && <Card><CardHeader><CardTitle className="text-sm">Every held-out error (ids only; sentence text kept private)</CardTitle></CardHeader><CardContent className="overflow-x-auto">
        <Table><TableHeader><TableRow><TableHead>Row</TableHead><TableHead>Label · case type</TableHead><TableHead>Concern</TableHead><TableHead className="text-right">Model score</TableHead><TableHead>Workflow result</TableHead><TableHead>Cause (read after the run)</TableHead></TableRow></TableHeader>
          <TableBody>{ph.workflow_miss_causes.map((x) => <TableRow key={x.id}><TableCell><Mono>{x.id}</Mono></TableCell><TableCell className="whitespace-nowrap">{x.label} · {x.case_type}</TableCell><TableCell>{x.concern_type}</TableCell>
            <TableCell className="text-right tabular-nums">{Number(x.model_only_score).toFixed(4)}</TableCell><TableCell className="whitespace-nowrap">{OUTCOME_LABEL[x.frozen_outcome] ?? x.frozen_outcome}</TableCell><TableCell className="whitespace-normal">{x.cause}</TableCell></TableRow>)}</TableBody></Table>
        <p className="mt-2 text-xs text-muted-foreground">Threshold {wf.threshold}. Model misses by concern: {misses.map((x) => x.concern_type).join(", ") || "none"}. Lowest score among false alerts that reached review: {alerts.length ? Math.min(...alerts.map((x) => Number(x.model_only_score))).toFixed(4) : "—"}.</p></CardContent></Card>}
      <Card><CardHeader><CardTitle className="text-sm">What this result can and cannot show</CardTitle></CardHeader><CardContent className="space-y-2 text-sm">
        <p><b>Same model family.</b> The held-out sentences and the training data were both written by Claude (in separate sessions), so the result may be optimistic compared with wording people actually use. Claims are limited to Claude-generated, student-reviewed synthetic sentences.</p>
        <p><b>Small sample.</b> 20 positives and 20 negatives: one row moves recall or FPR by 5 points. D4's FPR condition passed with no margin.</p>
        {ph && <p><b>Shortcut learning: neither confirmed nor ruled out.</b> The phrases the development probes flagged appear in only {Object.values(ph.shortcut_probe.phrase_counts).reduce((a, v) => a + Object.values(v).reduce((x, y) => x + y, 0), 0)} phrase-row matches here, too few to test. On held-out negatives the model's false alarms fell where the keyword baseline was silent ({ph.shortcut_probe.negatives_keyword_silent.finetuned_fp}/{ph.shortcut_probe.negatives_keyword_silent.n}) rather than where it fired ({ph.shortcut_probe.negatives_keyword_fires.finetuned_fp}/{ph.shortcut_probe.negatives_keyword_fires.n}), the opposite of the development pattern; at this size that is not evidence either way.</p>}
        {leak && <p><b>Leakage.</b> Checked before scoring against {Object.entries(leak.corpora).map(([k, n]) => `${k.replaceAll("_", " ")} (${n})`).join(", ")}: {leak.exact.length} exact matches, {leak.near.length} pairs at Jaccard ≥ 0.80. Closest: training {leak.closest.train?.jaccard}, practice set {leak.closest.practice_set?.jaccard}.</p>}
      </CardContent></Card>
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
      <PageHeader title="Model evaluation">Read from saved result files (<Mono>eval/results/final/</Mono>, <Mono>runs/eval/</Mono>), never computed in the browser. Numerators and denominators are shown with every rate; N/A means a zero denominator. The D4 pass mark applies only to the single final held-out run: F2 strictly above the frozen keyword baseline, recall ≥ 85% (17/20) and FPR ≤ 15% (3/20), before rule corrections.</PageHeader>
      <h2 className="mb-3 text-lg font-semibold tracking-tight">Held-out set (40 rows, sealed 2026-12-17): the single final evaluation</h2>
      <div className="mb-8">{data.final ? <FinalSection f={data.final} ph={data.posthoc?.["heldout_posthoc.json"]} /> :
        <EmptyState title="Final evaluation not run yet">The sealed held-out file is never read by this dashboard. Its single authorized evaluation runs once, after code, weights, thresholds and baselines are frozen; only the committed result files will appear here.</EmptyState>}</div>
      <h2 className="mb-3 text-lg font-semibold tracking-tight">Development data (used for selection, so optimistic)</h2>
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Development set (320 rows, 160 positive): keyword baseline vs. untrained vs. fine-tuned</CardTitle></CardHeader>
        <CardContent>{Object.keys(dev).length ? (<><MetricChart results={dev} /><p className="mb-2 text-center text-xs text-muted-foreground">FPR ↓: false-positive rate, lower is better. All other metrics: higher is better.</p><MetricTable results={dev} />
          {ft?.overall && <p className="mt-2 text-xs text-muted-foreground">The fine-tuned threshold ({ft.threshold}) was chosen on this same development set under the approved cap (dev FPR ≤ 0.15) and sits at the lowest grid value, with dev FPR exactly at the cap. These development numbers are therefore optimistic; D4 is judged on the held-out run above.</p>}</>)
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
    </div>
  )
}

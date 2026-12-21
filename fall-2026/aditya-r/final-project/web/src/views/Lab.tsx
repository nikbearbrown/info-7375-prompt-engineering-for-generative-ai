import { useState } from "react"
import { FlaskConical } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { EmptyState, ErrorNote, Mono, PageHeader, StatusBadge, score } from "@/components/common"
import { useApi } from "@/lib/useApi"
import { api, type SentenceRow } from "@/lib/api"

type LabOut = {
  summary_full: string; summary_damaged: string; raw_sentence: string
  summary_full_concerns: string[] | null; summary_damaged_concerns: string[] | null
  summary_full_error?: string; summary_damaged_error?: string
  raw: { session_id: string; status: string; reasons: string[]; review_item_ids: string[]; sentences: SentenceRow[] }
}

type Step = { step: string; in_records: boolean; note?: string; event?: { seq: number; at: string; kind: string; ref: string; detail: Record<string, unknown> } | null
  events?: { seq: number; at: string; kind: string; ref: string }[]; check_rows?: { model_score: number; threshold: number; model_flag: boolean; final: string }[] }
type Demo = { name: string; source_db_sha256: string; steps: Step[]; digest_chain: { all_equal: boolean; recomputed_digest: string }[]
  raw_integrity: Record<string, { ok: boolean }>; summary_reproduction: { summary_damaged_concerns: string[]; summary_full_concerns: string[] } | null
  other_refusals: { seq: number; at: string; kind: string; ref: string; detail: Record<string, unknown> }[] }

function RecordedDemo() {
  const { data } = useApi<Demo[]>("/demo-evidence")
  if (!data) return null
  if (!data.length) return <EmptyState title="No recorded demonstration exported yet">Command: <Mono>.venv/bin/python -B -m eval.demo_evidence --db &lt;copy&gt; --out runs/demo/&lt;name&gt;</Mono></EmptyState>
  return (<>{data.map((d) => (
    <Card key={d.name} className="mt-6"><CardHeader><CardTitle className="text-sm">Recorded demonstration: <Mono>{d.name}</Mono></CardTitle></CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p className="text-muted-foreground">Extracted read-only from a byte copy of the application database (SHA-256 <Mono>{d.source_db_sha256.slice(0, 12)}…</Mono>) by <Mono>eval/demo_evidence.py</Mono>. Aditya's account: he ran this demonstration himself. The records cannot show who clicked: the reviewer is a typed label.</p>
        <ol className="space-y-1.5">{d.steps.map((s, i) => { const e = s.event ?? s.events?.[0]; const row = s.check_rows?.[0]
          return <li key={i} className="flex flex-wrap items-baseline gap-x-2"><span className="tabular-nums text-muted-foreground">{i + 1}.</span><span className="font-medium">{s.step}</span>
            <StatusBadge status={s.in_records ? "ok" : "not stored"} />
            {e && <span className="text-muted-foreground">{e.at} · {e.kind} · <Mono>{e.ref}</Mono>{e && "detail" in e && e.detail && (e.detail as Record<string, unknown>).reason ? ` · ${String((e.detail as Record<string, unknown>).reason)}` : ""}</span>}
            {row && <span className="text-muted-foreground">score {row.model_score.toFixed(6)} vs {row.threshold}, final {row.final}</span>}
            {s.note && <span className="basis-full pl-5 text-xs text-muted-foreground">{s.note}</span>}</li> })}</ol>
        {d.other_refusals.map((e) => <p key={e.seq} className="text-xs text-muted-foreground">Also recorded: {e.at} {e.kind} <Mono>{String(e.detail.code)}</Mono> (a second decision with an already-used snapshot request was rejected).</p>)}
        <p className="text-xs text-muted-foreground">Checks on the copy: raw integrity {Object.values(d.raw_integrity).every((x) => x.ok) ? "ok" : "FAILED"}; approval, receipt and recomputed snapshot digests {d.digest_chain.every((x) => x.all_equal) ? "equal" : "DIFFER"}.{d.summary_reproduction && <> Summary path reproduced afterwards with the same checker: full → {d.summary_reproduction.summary_full_concerns.join(", ") || "none"}, damaged → {d.summary_reproduction.summary_damaged_concerns.join(", ") || "no concern"}.</>}</p>
      </CardContent></Card>))}</>)
}

function Concerns({ list, error }: { list: string[] | null; error?: string }) {
  if (error) return <span>refused: <Mono>{error}</Mono> (no checker, so no result is claimed)</span>
  return list && list.length ? <b>{list.join(", ")}</b> : <b>no concern surfaced</b>
}

export default function LabView({ go }: { go: (r: string) => void }) {
  const [out, setOut] = useState<LabOut | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  const run = async () => { setBusy(true); setError(null); try { setOut(await api.post<LabOut>("/lab/forced-omission")) } catch (e) { setError(e) } finally { setBusy(false) } }
  const row = out?.raw.sentences[0]
  return (
    <div>
      <PageHeader title="Controlled Failure Lab">The forced omission: a summary that drops “just a little tumble” while the raw record stays unchanged. The summary-only path sees only the summary; the raw path scores the client's own sentence. Each run creates a new raw session and, if the checker flags the sentence, a review item for the coordinator. Aditya's prediction is in PREDICTIONS.md (P-01); this page reports what actually happens.</PageHeader>
      <Button onClick={run} disabled={busy} className="mb-4"><FlaskConical aria-hidden />{busy ? "Running…" : "Run the forced omission"}</Button>
      <ErrorNote error={error} />
      {out && (
        <div className="grid gap-4 md:grid-cols-3">
          <Card><CardHeader><CardTitle className="text-sm">1 · Original summary</CardTitle></CardHeader><CardContent className="space-y-2 text-sm"><p>“{out.summary_full}”</p><p>Summary-only result: <Concerns list={out.summary_full_concerns} error={out.summary_full_error} /></p></CardContent></Card>
          <Card><CardHeader><CardTitle className="text-sm">2 · Damaged summary (fall removed)</CardTitle></CardHeader><CardContent className="space-y-2 text-sm"><p>“{out.summary_damaged}”</p><p>Summary-only result: <Concerns list={out.summary_damaged_concerns} error={out.summary_damaged_error} /></p></CardContent></Card>
          <Card><CardHeader><CardTitle className="text-sm">3 · Raw record, checked directly</CardTitle></CardHeader><CardContent className="space-y-2 text-sm">
            <p>“{out.raw_sentence}”</p>
            <p className="flex flex-wrap items-center gap-2">Report <StatusBadge status={out.raw.status} /> {out.raw.reasons.length ? <Mono>{out.raw.reasons.join(", ")}</Mono> : null}</p>
            {row && <p>Model score {score(row.model_score)} vs threshold {score(row.threshold)}: <b>{row.model_flag === null ? "unscored" : row.model_flag ? "model flagged it" : "model missed it"}</b>; rules fired: {row.rule_reasons.length ? row.rule_reasons.join("; ") : "none"}; final <StatusBadge status={row.final} /></p>}
            {row?.model_revision && <p className="text-xs text-muted-foreground">Scored by <Mono>{row.model_revision}</Mono></p>}
            <p className="text-xs text-muted-foreground">Session <Mono>{out.raw.session_id}</Mono></p>
            {out.raw.review_item_ids.length ? <Button size="sm" onClick={() => go(`review/${out.raw.review_item_ids[0]}`)}>Review {out.raw.review_item_ids[0]}</Button> : <p className="text-sm">No review item was created.</p>}
          </CardContent></Card>
        </div>
      )}
      <RecordedDemo />
      <p className="mt-6 text-xs text-muted-foreground">For the recovery step, open the review item, approve it, then make a material revision: the old approval must be refused by the executor (<Mono>superseded_proposal</Mono>) and the new proposal needs a fresh snapshot and decision.</p>
    </div>
  )
}

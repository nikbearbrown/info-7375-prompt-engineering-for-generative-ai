import { useState } from "react"
import { FlaskConical } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ErrorNote, Mono, PageHeader, StatusBadge, score } from "@/components/common"
import { api, type SentenceRow } from "@/lib/api"

type LabOut = {
  summary_full: string; summary_damaged: string; raw_sentence: string
  summary_full_concerns: string[] | null; summary_damaged_concerns: string[] | null
  summary_full_error?: string; summary_damaged_error?: string
  raw: { session_id: string; status: string; reasons: string[]; review_item_ids: string[]; sentences: SentenceRow[] }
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
      <p className="mt-6 text-xs text-muted-foreground">For the recovery step, open the review item, approve it, then make a material revision: the old approval must be refused by the executor (<Mono>superseded_proposal</Mono>) and the new proposal needs a fresh snapshot and decision.</p>
    </div>
  )
}

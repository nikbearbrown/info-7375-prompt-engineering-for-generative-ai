import { useEffect, useState } from "react"
import { Check, Clock, Eye, Pencil, Send, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { EmptyState, ErrorNote, Field, Mono, PageHeader, StatusBadge, codeCls, score } from "@/components/common"
import { api, type ReviewItem, type Snapshot } from "@/lib/api"
import { useApi } from "@/lib/useApi"

function SnapshotPanel({ snap }: { snap: Snapshot }) {
  const c = snap.content
  return (
    <div className="space-y-4 text-sm">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Field label="Client · day · session">{c.client_id} · {c.day} · <Mono>{c.session_id}</Mono></Field>
        <Field label="Proposal · version"><Mono>{snap.proposal_id}</Mono> · v{c.proposal_version}</Field>
        <Field label="Created">{c.proposal_created_at}</Field>
        <Field label="Expires (absolute, never extended)"><b>{c.expires_at}</b></Field>
      </div>
      <section aria-label="Evidence"><h3 className="mb-1 font-semibold">Evidence: the client's exact words</h3>
        {c.evidence.map((e) => (
          <div key={e.observation_id} className="mb-2 rounded-md border border-border p-3">
            {e.context.before.map((t) => <p key={t.turn_id} className="text-muted-foreground"><span className="text-xs">{t.speaker}:</span> {t.text}</p>)}
            <p className="my-1 rounded bg-highlight px-2 py-1 text-highlight-foreground"><span className="text-xs font-medium">{e.speaker} ({e.turn_id} [{e.char_start},{e.char_end})):</span> “<b>{e.quote}</b>”</p>
            {e.context.after.map((t) => <p key={t.turn_id} className="text-muted-foreground"><span className="text-xs">{t.speaker}:</span> {t.text}</p>)}
            <p className="mt-1 text-xs text-muted-foreground">Interpretation: {e.interpretation} · <Mono>{e.observation_id}</Mono> · turn SHA-256 <Mono>{e.turn_sha256.slice(0, 16)}…</Mono></p>
          </div>))}
      </section>
      <section aria-label="Checks"><h3 className="mb-1 font-semibold">Checks</h3>
        {c.checks.map((k, i) => (
          <p key={i}>Model score {score(k.model_score)} vs threshold {score(k.threshold)} ({k.model_flag ? "flagged" : "not flagged"}), revision <Mono>{k.model_revision}</Mono>; rules fired: {k.rule_reasons.length ? k.rule_reasons.join("; ") : "none"}; final <StatusBadge status={k.final} /></p>))}
      </section>
      <section aria-label="Proposed action"><h3 className="mb-1 font-semibold">Proposed action (exact)</h3>
        <pre className={codeCls}>{JSON.stringify(c.proposed_action, null, 2)}</pre></section>
      <p className="text-xs text-muted-foreground">Digest <Mono>{snap.digest}</Mono><br />Snapshot request <Mono>{snap.request_id}</Mono> at {snap.requested_at}. A request record shows the page asked for this snapshot; it does not prove anyone read it.</p>
    </div>
  )
}

export default function ReviewView({ itemId, go }: { itemId?: string; go: (r: string) => void }) {
  const { data: items, error, reload } = useApi<ReviewItem[]>("/review")
  const item = items?.find((i) => i.review_item_id === itemId)
  const [snap, setSnap] = useState<Snapshot | null>(null)
  const [reviewer, setReviewer] = useState("")
  const [note, setNote] = useState("")
  const [msg, setMsg] = useState<{ text: string; ok: boolean } | null>(null)
  const [err, setErr] = useState<unknown>(null)
  const [dueDay, setDueDay] = useState("")
  const [message, setMessage] = useState("")
  const [target, setTarget] = useState("")
  useEffect(() => { setSnap(null); setMsg(null); setErr(null) }, [itemId])
  useEffect(() => {
    const p = item?.proposal?.action
    if (p) { setDueDay(String(p.payload.due_day ?? "")); setMessage(String(p.payload.message ?? "")); setTarget(p.target) }
  }, [item?.proposal?.proposal_id]) // eslint-disable-line react-hooks/exhaustive-deps

  // fn returns the message and whether it reports success (refusals are shown as refusals).
  const act = async (fn: () => Promise<[string, boolean]>) => {
    setErr(null); setMsg(null)
    try { const [text, ok] = await fn(); setMsg({ text, ok }) } catch (e) { setErr(e) }
    await reload()
  }
  const requestSnapshot = () => act(async () => { const s = await api.post<Snapshot>(`/review/${itemId}/snapshot`); setSnap(s); return [`Snapshot request ${s.request_id} recorded.`, true] })
  const decide = (decision: string) => act(async () => {
    if (!snap) throw { code: "no_snapshot_displayed" }
    const d = await api.post<{ decision_id: string }>(`/review/${itemId}/decision`, { snapshot_request_id: snap.request_id, displayed_digest: snap.digest, decision, reviewer, note })
    return [`Recorded ${decision} as ${d.decision_id}, bound to request ${snap.request_id}.`, true]
  })
  const execute = (pid: string) => act(async () => {
    const r = await api.post<{ executed: boolean; reason: string; receipt: { receipt_id: string } | null }>(`/proposals/${pid}/execute`)
    return r.executed ? [`Executed ${pid}: local simulated receipt ${r.receipt?.receipt_id} (nothing was sent).`, true] : [`Executor refused ${pid}: ${r.reason} (no receipt written)`, false]
  })
  const revise = () => act(async () => {
    const cur = item!.proposal!
    const r = await api.post<{ proposal_id: string; material: boolean }>(`/proposals/${cur.proposal_id}/revise`, { target, payload: { ...cur.action.payload, due_day: dueDay, message } })
    if (r.material) setSnap(null)
    return r.material ? [`Material revision: new proposal ${r.proposal_id} with its own 24-hour deadline. ${cur.proposal_id} is superseded, so its approval can no longer execute. Request a fresh snapshot to review the new proposal.`, true] : ["No change: same proposal, deadline unchanged.", true]
  })

  return (
    <div>
      <PageHeader title="Review queue">The coordinator's gate (H4). Request a snapshot to display it, then approve, refuse or defer. Each decision sends this page's own snapshot request id and digest; the backend refuses stale, reused or never-displayed snapshots and shows why. The executor (H5) is separate and writes only a local simulated receipt.</PageHeader>
      <ErrorNote error={error} />
      <div className="grid gap-4 lg:grid-cols-[22rem_1fr]">
        <Card><CardHeader><CardTitle className="text-sm">Items ({items?.length ?? 0})</CardTitle></CardHeader>
          <CardContent className="space-y-1.5">
            {!items?.length && <EmptyState title="Nothing to review">Items appear when the checker flags a client's own concern.</EmptyState>}
            {items?.map((i) => (
              <button key={i.review_item_id} onClick={() => go(`review/${i.review_item_id}`)} aria-current={i.review_item_id === itemId}
                className={`w-full rounded-md border p-2 text-left text-sm focus-visible:outline-2 focus-visible:outline-ring ${i.review_item_id === itemId ? "border-info-border bg-info-surface" : "border-border bg-card hover:bg-accent"}`}>
                <div className="flex items-center justify-between gap-2"><Mono>{i.review_item_id}</Mono><StatusBadge status={i.proposal?.status} /></div>
                <p className="mt-1 line-clamp-2 text-foreground">{i.concern_type}: “{i.sentence}”</p>
                <p className="text-xs text-muted-foreground">{i.client_id} · {i.day} · <Mono>{i.session_id}</Mono></p>
              </button>))}
          </CardContent></Card>
        {!item ? <EmptyState title="Select an item" /> : (
          <Card><CardHeader><CardTitle className="flex flex-wrap items-center gap-2 text-sm">{item.review_item_id} · {item.concern_type} <StatusBadge status={item.proposal?.status} /></CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                <Button size="sm" onClick={requestSnapshot}><Eye aria-hidden />Request snapshot</Button>
                {item.proposal && <Button size="sm" variant="outline" onClick={() => execute(item.proposal!.proposal_id)}><Send aria-hidden />Execute current proposal</Button>}
                {item.versions.filter((v) => v.proposal_id !== item.current_proposal_id).map((v) => (
                  <Button key={v.proposal_id} size="sm" variant="outline" onClick={() => execute(v.proposal_id)}><Send aria-hidden />Execute old {v.proposal_id}</Button>))}
              </div>
              {msg && <p role="status" className={`rounded-md border p-2 text-sm ${msg.ok ? "border-success-border bg-success-surface text-success" : "border-danger-border bg-danger-surface text-danger"}`}>{msg.ok ? "✓ " : "✕ "}{msg.text}</p>}
              <ErrorNote error={err} />
              {snap ? <SnapshotPanel snap={snap} /> : <p className="text-sm text-muted-foreground">No snapshot displayed on this page yet. Decisions are disabled until one is.</p>}
              <Separator />
              <div className="flex flex-wrap items-end gap-2">
                <label className="flex flex-col text-xs font-medium text-muted-foreground">Reviewer (typed label, not authenticated)<Input value={reviewer} onChange={(e) => setReviewer(e.target.value)} placeholder="e.g. Aditya (fictional coordinator)" className="w-72 max-w-full" /></label>
                <label className="flex flex-col text-xs font-medium text-muted-foreground">Note<Input value={note} onChange={(e) => setNote(e.target.value)} className="w-64 max-w-full" /></label>
                <Button size="sm" disabled={!snap || !reviewer.trim()} onClick={() => decide("approve")}><Check aria-hidden />Approve</Button>
                <Button size="sm" variant="destructive" disabled={!snap || !reviewer.trim()} onClick={() => decide("refuse")}><X aria-hidden />Refuse</Button>
                <Button size="sm" variant="outline" disabled={!snap || !reviewer.trim()} onClick={() => decide("defer")}><Clock aria-hidden />Defer</Button>
              </div>
              <Separator />
              <details><summary className="cursor-pointer text-sm font-medium">Revise the proposed action</summary>
                <div className="mt-2 flex flex-wrap items-end gap-2">
                  <label className="flex flex-col text-xs font-medium text-muted-foreground">Target<Input value={target} onChange={(e) => setTarget(e.target.value)} className="w-56 max-w-full" /></label>
                  <label className="flex flex-col text-xs font-medium text-muted-foreground">Due day<Input value={dueDay} onChange={(e) => setDueDay(e.target.value)} className="w-32" /></label>
                  <label className="flex flex-col text-xs font-medium text-muted-foreground">Message<Input value={message} onChange={(e) => setMessage(e.target.value)} className="w-96 max-w-full" /></label>
                  <Button size="sm" variant="outline" onClick={revise}><Pencil aria-hidden />Submit revision</Button>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">Only the internal care-team queue is allowed. External destinations in the target or message are refused and change nothing.</p></details>
              <Separator />
              <section><h3 className="mb-1 text-sm font-semibold">History</h3>
                <ul className="space-y-1 text-xs">
                  {item.versions.map((v) => <li key={v.proposal_id}><Mono>{v.proposal_id}</Mono> v{v.proposal_version} · <StatusBadge status={v.status} /> · created {v.created_at} · expires {v.expires_at}</li>)}
                  {item.decisions.map((d) => <li key={d.decision_id}><Mono>{d.decision_id}</Mono> {d.decision} by “{d.reviewer}” at {d.decided_at} on <Mono>{d.proposal_id}</Mono> (request <Mono>{d.snapshot_request_id}</Mono>){d.note ? ` · ${d.note}` : ""}</li>)}
                  {item.receipts.map((r) => <li key={String(r.receipt_id)}>Receipt <Mono>{String(r.receipt_id)}</Mono> for <Mono>{String(r.proposal_id)}</Mono> · simulated, not delivered</li>)}
                </ul></section>
            </CardContent></Card>
        )}
      </div>
    </div>
  )
}

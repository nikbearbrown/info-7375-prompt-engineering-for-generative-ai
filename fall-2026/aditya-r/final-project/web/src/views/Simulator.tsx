import { useState } from "react"
import { Play, Plus, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { ErrorNote, Mono, PageHeader, StatusBadge, selectCls } from "@/components/common"
import { api, type TraceEntry } from "@/lib/api"
import { useApi } from "@/lib/useApi"

type Scenario = { id: string; title: string; description: string; client_id: string; day: string; turns: { speaker: string; text: string }[] }
type RunOut = { session_id: string; exit_reason: string; trace: TraceEntry[]; budget_remaining: { turns: number; tool_calls: number } }

export default function SimulatorView({ go }: { go: (route: string) => void }) {
  const { data: scenarios } = useApi<Scenario[]>("/scenarios")
  const [client, setClient] = useState("peg-hollis")
  const [day, setDay] = useState("2026-11-02")
  const [turns, setTurns] = useState<{ speaker: string; text: string }[]>([{ speaker: "assistant", text: "How was your evening?" }, { speaker: "client", text: "" }])
  const [maxTurns, setMaxTurns] = useState(20)
  const [maxCalls, setMaxCalls] = useState(40)
  const [out, setOut] = useState<RunOut | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)

  const load = (id: string) => {
    const s = scenarios?.find((x) => x.id === id)
    if (!s) return
    setClient(s.client_id); setDay(s.day); setTurns(s.turns.map((t) => ({ ...t }))); setOut(null)
  }
  const run = async () => {
    setBusy(true); setError(null)
    try {
      setOut(await api.post<RunOut>("/sessions", { client_id: client, day, turns: turns.filter((t) => t.text.trim()), max_turns: maxTurns, max_tool_calls: maxCalls }))
    } catch (e) { setError(e) } finally { setBusy(false) }
  }
  return (
    <div>
      <PageHeader title="Check-in simulator">Compose a fictional check-in or load a scenario, then run the real bounded loop (<Mono>run_session</Mono>): record each turn, verify the raw record, run the checks. Budgets are capped at 20 turns and 40 tool calls; larger values are refused by the backend.</PageHeader>
      <Card className="mb-4"><CardContent className="flex flex-wrap items-end gap-3 pt-4">
        <label className="flex flex-col text-xs font-medium text-muted-foreground">Scenario
          <select className={selectCls} defaultValue="" onChange={(e) => load(e.target.value)} aria-label="Load scenario">
            <option value="" disabled>Load a scenario…</option>
            {scenarios?.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
          </select></label>
        <label className="flex flex-col text-xs font-medium text-muted-foreground">Client alias<Input value={client} onChange={(e) => setClient(e.target.value)} className="w-40" /></label>
        <label className="flex flex-col text-xs font-medium text-muted-foreground">Day (simulated)<Input value={day} onChange={(e) => setDay(e.target.value)} className="w-32" /></label>
        <label className="flex flex-col text-xs font-medium text-muted-foreground">Max turns<Input type="number" value={maxTurns} onChange={(e) => setMaxTurns(Number(e.target.value))} className="w-24" /></label>
        <label className="flex flex-col text-xs font-medium text-muted-foreground">Max tool calls<Input type="number" value={maxCalls} onChange={(e) => setMaxCalls(Number(e.target.value))} className="w-24" /></label>
      </CardContent></Card>
      <Card className="mb-4"><CardHeader><CardTitle className="text-sm">Turns ({turns.length})</CardTitle></CardHeader><CardContent className="space-y-2">
        {turns.map((t, i) => (
          <div key={i} className="flex items-start gap-2">
            <span className="w-6 pt-1.5 text-right text-xs tabular-nums text-muted-foreground">{i}</span>
            <select className={selectCls} value={t.speaker} aria-label={`Speaker of turn ${i}`} onChange={(e) => setTurns(turns.map((x, j) => j === i ? { ...x, speaker: e.target.value } : x))}>
              <option value="assistant">assistant</option><option value="client">client</option><option value="other:daughter">other:daughter</option>
            </select>
            <Textarea rows={1} value={t.text} aria-label={`Text of turn ${i}`} onChange={(e) => setTurns(turns.map((x, j) => j === i ? { ...x, text: e.target.value } : x))} className="min-h-8" />
            <Button variant="ghost" size="icon" aria-label={`Remove turn ${i}`} onClick={() => setTurns(turns.filter((_, j) => j !== i))}><Trash2 aria-hidden /></Button>
          </div>
        ))}
        <div className="flex gap-2 pt-1">
          <Button variant="outline" size="sm" onClick={() => setTurns([...turns, { speaker: "client", text: "" }])}><Plus aria-hidden />Add turn</Button>
          <Button size="sm" onClick={run} disabled={busy}><Play aria-hidden />{busy ? "Running…" : "Run check-in"}</Button>
        </div>
      </CardContent></Card>
      <ErrorNote error={error} />
      {out && (
        <Card><CardContent className="flex flex-wrap items-center gap-3 pt-4 text-sm">
          <span>Session <Mono>{out.session_id}</Mono></span><StatusBadge status={out.exit_reason} />
          <span className="text-muted-foreground">remaining: {out.budget_remaining.turns} turns, {out.budget_remaining.tool_calls} tool calls</span>
          <Button size="sm" variant="outline" onClick={() => go(`analysis/${out.session_id}`)}>AI analysis</Button>
          <Button size="sm" variant="outline" onClick={() => go(`agent/${out.session_id}`)}>Agent trace</Button>
          <Button size="sm" variant="outline" onClick={() => go("review")}>Review queue</Button>
        </CardContent></Card>
      )}
    </div>
  )
}

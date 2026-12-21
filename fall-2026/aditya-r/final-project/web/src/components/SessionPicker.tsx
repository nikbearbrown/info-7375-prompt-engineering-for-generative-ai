import { selectCls } from "@/components/common"
import { useApi } from "@/lib/useApi"

type S = { session_id: string; client_id: string; day: string; n_turns: number; report_status: string | null }

export function SessionPicker({ value, onChange }: { value: string | undefined; onChange: (id: string) => void }) {
  const { data } = useApi<S[]>("/sessions")
  return (
    <label className="flex flex-col text-xs font-medium text-muted-foreground">Session
      <select className={`${selectCls} min-w-72`} value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="" disabled>{data?.length ? "Choose a session…" : "No sessions yet"}</option>
        {data?.map((s) => <option key={s.session_id} value={s.session_id}>{s.session_id} · {s.client_id} · {s.day} · {s.n_turns} turns · {s.report_status ?? "not checked"}</option>)}
      </select>
    </label>
  )
}

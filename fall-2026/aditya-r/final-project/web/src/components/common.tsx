import type { ReactNode } from "react"
import { AlertTriangle, CheckCircle2, CircleDashed, CircleSlash, Clock, Info, XCircle } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"

// Status is always text + icon, never colour alone (ARCHITECTURE.md accessibility rule).
const STATUS: Record<string, { icon: typeof Info; cls: string }> = {
  concern: { icon: AlertTriangle, cls: "border-amber-600 text-amber-900 bg-amber-50" },
  no_concern: { icon: CircleSlash, cls: "border-slate-400 text-slate-800 bg-slate-50" },
  needs_review: { icon: CircleDashed, cls: "border-violet-600 text-violet-900 bg-violet-50" },
  complete: { icon: CheckCircle2, cls: "border-emerald-700 text-emerald-900 bg-emerald-50" },
  completed: { icon: CheckCircle2, cls: "border-emerald-700 text-emerald-900 bg-emerald-50" },
  executed: { icon: CheckCircle2, cls: "border-emerald-700 text-emerald-900 bg-emerald-50" },
  approved: { icon: CheckCircle2, cls: "border-emerald-700 text-emerald-900 bg-emerald-50" },
  ok: { icon: CheckCircle2, cls: "border-emerald-700 text-emerald-900 bg-emerald-50" },
  pending: { icon: Clock, cls: "border-sky-700 text-sky-900 bg-sky-50" },
  deferred: { icon: Clock, cls: "border-sky-700 text-sky-900 bg-sky-50" },
  incomplete: { icon: CircleDashed, cls: "border-violet-600 text-violet-900 bg-violet-50" },
  superseded: { icon: CircleSlash, cls: "border-slate-400 text-slate-700 bg-slate-50" },
  refused: { icon: XCircle, cls: "border-rose-700 text-rose-900 bg-rose-50" },
  check_failed: { icon: XCircle, cls: "border-rose-700 text-rose-900 bg-rose-50" },
  halted: { icon: XCircle, cls: "border-rose-700 text-rose-900 bg-rose-50" },
  failed: { icon: XCircle, cls: "border-rose-700 text-rose-900 bg-rose-50" },
}

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const s = status ?? "unknown"
  const spec = STATUS[s] ?? { icon: Info, cls: "border-slate-400 text-slate-800 bg-white" }
  const Icon = spec.icon
  return (
    <Badge variant="outline" className={`gap-1 font-medium ${spec.cls}`}>
      <Icon aria-hidden className="size-3.5" />
      {s.replaceAll("_", " ")}
    </Badge>
  )
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-5">
      <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
      {children && <div className="mt-1 max-w-3xl text-sm text-slate-600">{children}</div>}
    </header>
  )
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-600">
      <p className="font-medium text-slate-800">{title}</p>
      {children && <div className="mt-1">{children}</div>}
    </div>
  )
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null
  const code = (error as { code?: string }).code ?? String(error)
  return (
    <Alert variant="destructive" className="my-3">
      <XCircle aria-hidden />
      <AlertTitle>Refused by the backend</AlertTitle>
      <AlertDescription>
        <code className="font-mono">{code}</code>
      </AlertDescription>
    </Alert>
  )
}

export function Mono({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <code className={`break-all font-mono text-xs text-slate-700 ${className}`}>{children}</code>
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</span>
      <span className="text-sm text-slate-900">{children}</span>
    </div>
  )
}

export function score(x: number | string | null | undefined): string {
  if (x === null || x === undefined) return "—"
  return typeof x === "number" ? x.toFixed(3) : Number(x).toFixed(3)
}

export function rate(r: { num: number; den: number; value: number | null } | undefined): string {
  if (!r) return "—"
  return r.value === null ? `N/A (${r.num}/${r.den})` : `${(r.value * 100).toFixed(1)}% (${r.num}/${r.den})`
}

export const selectCls =
  "h-8 rounded-md border border-slate-300 bg-white px-2 text-sm text-slate-900 focus-visible:outline-2 focus-visible:outline-sky-600"

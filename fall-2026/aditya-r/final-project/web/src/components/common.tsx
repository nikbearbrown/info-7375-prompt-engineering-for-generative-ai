import type { ReactNode } from "react"
import { AlertTriangle, CheckCircle2, CircleDashed, CircleSlash, Clock, Info, XCircle } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"

// Status is always text + icon, never colour alone (ARCHITECTURE.md accessibility rule).
const TONE = {
  success: "border-success-border bg-success-surface text-success",
  warning: "border-warning-border bg-warning-surface text-warning",
  danger: "border-danger-border bg-danger-surface text-danger",
  info: "border-info-border bg-info-surface text-info",
  review: "border-review-border bg-review-surface text-review",
  inert: "border-inert-border bg-inert-surface text-inert",
}
const STATUS: Record<string, { icon: typeof Info; cls: string }> = {
  concern: { icon: AlertTriangle, cls: TONE.warning },
  no_concern: { icon: CircleSlash, cls: TONE.inert },
  needs_review: { icon: CircleDashed, cls: TONE.review },
  complete: { icon: CheckCircle2, cls: TONE.success },
  completed: { icon: CheckCircle2, cls: TONE.success },
  executed: { icon: CheckCircle2, cls: TONE.success },
  approved: { icon: CheckCircle2, cls: TONE.success },
  ok: { icon: CheckCircle2, cls: TONE.success },
  pending: { icon: Clock, cls: TONE.info },
  deferred: { icon: Clock, cls: TONE.info },
  incomplete: { icon: CircleDashed, cls: TONE.review },
  superseded: { icon: CircleSlash, cls: TONE.inert },
  refused: { icon: XCircle, cls: TONE.danger },
  check_failed: { icon: XCircle, cls: TONE.danger },
  halted: { icon: XCircle, cls: TONE.danger },
  failed: { icon: XCircle, cls: TONE.danger },
}

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const s = status ?? "unknown"
  const spec = STATUS[s] ?? { icon: Info, cls: TONE.inert }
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
      <h1 className="text-2xl font-semibold tracking-tight text-foreground">{title}</h1>
      {children && <div className="mt-1 max-w-3xl text-sm text-muted-foreground">{children}</div>}
    </header>
  )
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-border bg-card p-6 text-sm text-muted-foreground">
      <p className="font-medium text-foreground">{title}</p>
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
  return <code className={`break-all font-mono text-xs text-foreground ${className}`}>{children}</code>
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className="text-sm text-foreground">{children}</span>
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
  "h-8 max-w-full rounded-lg border border-input bg-card px-2 text-sm text-foreground transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ring dark:bg-input/30"

// Code / JSON viewer: its own surface in both themes (dark slate in light mode, darker than the
// card in dark mode), so machine output never looks like prose.
export const codeCls = "overflow-x-auto rounded-md border border-code-border bg-code p-3 font-mono text-xs leading-relaxed text-code-foreground"

export function Loading({ what = "Loading" }: { what?: string }) {
  return (
    <p role="status" aria-live="polite" className="flex items-center gap-2 text-sm text-muted-foreground">
      <span aria-hidden className="size-3.5 rounded-full border-2 border-muted-foreground/40 border-t-muted-foreground motion-safe:animate-spin" />{what}…
    </p>
  )
}

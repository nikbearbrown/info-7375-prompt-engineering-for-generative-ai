import { useEffect, useState } from "react"
import { Activity, BarChart3, ClipboardCheck, FlaskConical, GitBranch, LayoutDashboard, LineChart, MessageSquare, ScrollText } from "lucide-react"
import OverviewView from "@/views/Overview"
import SimulatorView from "@/views/Simulator"
import AnalysisView from "@/views/Analysis"
import AgentView from "@/views/Agent"
import ReviewView from "@/views/Review"
import EvaluationView from "@/views/Evaluation"
import LabView from "@/views/Lab"
import AuditView from "@/views/Audit"
import TrainingView from "@/views/Training"
import { ThemeToggle } from "@/components/ThemeToggle"

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "simulator", label: "Check-in simulator", icon: MessageSquare },
  { id: "analysis", label: "AI analysis", icon: Activity },
  { id: "agent", label: "Agent execution", icon: GitBranch },
  { id: "review", label: "Review queue", icon: ClipboardCheck },
  { id: "evaluation", label: "Model evaluation", icon: BarChart3 },
  { id: "lab", label: "Controlled Failure Lab", icon: FlaskConical },
  { id: "audit", label: "Audit trail", icon: ScrollText },
  { id: "training", label: "Training and experiments", icon: LineChart },
]

function useRoute(): [string, string | undefined, (r: string) => void] {
  const read = () => window.location.hash.replace(/^#\/?/, "") || "overview"
  const [route, setRoute] = useState(read)
  useEffect(() => { const f = () => setRoute(read()); window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f) }, [])
  const [view, arg] = route.split("/")
  return [view, arg ? decodeURIComponent(arg) : undefined, (r) => { window.location.hash = `/${r}` }]
}

export default function App() {
  const [view, arg, go] = useRoute()
  const current = NAV.find((n) => n.id === view)
  // Narrow screens: keep the active view visible in the horizontally scrolling nav strip.
  useEffect(() => {
    document.querySelector('#mobile-nav [aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" })
    window.scrollTo({ top: 0 })
  }, [view])
  const link = (n: (typeof NAV)[number], compact = false) => {
    const Icon = n.icon
    const active = view === n.id
    return (
      <a href={`#/${n.id}`} aria-current={active ? "page" : undefined}
        className={`flex items-center gap-2 whitespace-nowrap rounded-md px-2 py-1.5 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring ${compact ? "shrink-0" : ""} ${active ? "bg-sidebar-primary font-medium text-sidebar-primary-foreground" : "text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"}`}>
        <Icon aria-hidden className="size-4" />{n.label}</a>
    )
  }
  return (
    <div className="min-h-screen bg-background text-foreground">
      <button type="button" onClick={() => document.getElementById("main")?.focus()} className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:border focus:bg-card focus:px-3 focus:py-2 focus:text-sm focus:shadow">Skip to content</button>
      <div className="md:flex">
        <nav aria-label="Views" className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-sidebar-border bg-sidebar p-3 md:flex">
          <p className="px-2 pb-1 text-lg font-semibold tracking-tight">DayThread</p>
          <p className="px-2 pb-4 text-xs text-muted-foreground">Local, synthetic, simulated actions only</p>
          <ul className="space-y-0.5">{NAV.map((n) => <li key={n.id}>{link(n)}</li>)}</ul>
        </nav>
        <div className="min-w-0 flex-1">
          <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
            <div className="flex h-14 items-center justify-between gap-3 px-4 md:px-6">
              <div className="flex min-w-0 items-baseline gap-2 text-sm">
                <span className="font-semibold tracking-tight md:hidden">DayThread</span>
                <span className="hidden text-muted-foreground md:inline">DayThread</span>
                <span aria-hidden className="text-muted-foreground">/</span>
                <span className="truncate font-medium">{current?.label ?? view}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="hidden text-xs text-muted-foreground lg:inline">127.0.0.1 · nothing leaves this machine</span>
                <ThemeToggle />
              </div>
            </div>
            <nav id="mobile-nav" aria-label="Views" className="flex gap-1 overflow-x-auto border-t border-border px-3 py-2 md:hidden">
              {NAV.map((n) => <span key={n.id}>{link(n, true)}</span>)}
            </nav>
          </header>
          <main id="main" tabIndex={-1} className="min-w-0 p-4 outline-none md:p-6">
            {view === "overview" && <OverviewView />}
            {view === "simulator" && <SimulatorView go={go} />}
            {view === "analysis" && <AnalysisView sessionId={arg} go={go} />}
            {view === "agent" && <AgentView sessionId={arg} go={go} />}
            {view === "review" && <ReviewView itemId={arg} go={go} />}
            {view === "evaluation" && <EvaluationView />}
            {view === "lab" && <LabView go={go} />}
            {view === "audit" && <AuditView />}
            {view === "training" && <TrainingView />}
          </main>
        </div>
      </div>
    </div>
  )
}

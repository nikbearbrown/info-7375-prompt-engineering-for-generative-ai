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

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "simulator", label: "Check-in simulator", icon: MessageSquare },
  { id: "analysis", label: "Sentence analysis", icon: Activity },
  { id: "agent", label: "Agent execution", icon: GitBranch },
  { id: "review", label: "Review queue", icon: ClipboardCheck },
  { id: "evaluation", label: "Model evaluation", icon: BarChart3 },
  { id: "lab", label: "Controlled Failure Lab", icon: FlaskConical },
  { id: "audit", label: "Audit trail", icon: ScrollText },
  { id: "training", label: "Training", icon: LineChart },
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
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="flex">
        <nav aria-label="Views" className="sticky top-0 h-screen w-60 shrink-0 border-r border-slate-200 bg-white p-3">
          <p className="px-2 pb-1 text-lg font-semibold tracking-tight">DayThread</p>
          <p className="px-2 pb-4 text-xs text-slate-500">Local, synthetic, simulated actions only</p>
          <ul className="space-y-0.5">{NAV.map((n) => { const Icon = n.icon; const active = view === n.id
            return <li key={n.id}><a href={`#/${n.id}`} aria-current={active ? "page" : undefined}
              className={`flex items-center gap-2 rounded-md px-2 py-1.5 text-sm focus-visible:outline-2 focus-visible:outline-sky-600 ${active ? "bg-slate-900 text-white" : "text-slate-700 hover:bg-slate-100"}`}><Icon aria-hidden className="size-4" />{n.label}</a></li> })}</ul>
        </nav>
        <main className="min-w-0 flex-1 p-6">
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
  )
}

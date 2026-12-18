import { Route, Routes } from "react-router";
import { Shell } from "./components/Shell";
import { Approvals } from "./pages/Approvals";
import { AuditHistory } from "./pages/AuditHistory";
import { Evaluation } from "./pages/Evaluation";
import { Evidence } from "./pages/Evidence";
import { Investigation } from "./pages/Investigation";
import { Investigations } from "./pages/Investigations";
import { NotBuilt } from "./pages/NotBuilt";
import { Overview } from "./pages/Overview";

export function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/runs" element={<Investigations />} />
        <Route path="/runs/:runId" element={<Investigation />} />
        <Route path="/evidence" element={<Evidence />} />
        <Route path="/evidence/:runId" element={<Evidence />} />
        <Route path="/approvals" element={<Approvals />} />
        <Route path="/audit" element={<AuditHistory />} />
        <Route path="/evaluation" element={<Evaluation />} />
        <Route
          path="*"
          element={
            <NotBuilt
              title="No such page"
              detail="The console has an overview, investigations, evidence, approvals, audit history and evaluation. Nothing else."
            />
          }
        />
      </Routes>
    </Shell>
  );
}

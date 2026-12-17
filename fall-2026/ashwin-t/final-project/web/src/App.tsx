import { Navigate, Route, Routes } from "react-router";
import { Shell } from "./components/Shell";
import { Investigations } from "./pages/Investigations";
import { Investigation } from "./pages/Investigation";
import { NotBuilt } from "./pages/NotBuilt";

export function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Navigate to="/runs" replace />} />
        <Route path="/runs" element={<Investigations />} />
        <Route path="/runs/:runId" element={<Investigation />} />
        <Route
          path="*"
          element={
            <NotBuilt
              title="Not built yet"
              detail="Phase 1 covers the investigations list and the investigation detail page. The evidence explorer, approval center, audit history, evaluation and overview are Phases 2 and 3."
            />
          }
        />
      </Routes>
    </Shell>
  );
}

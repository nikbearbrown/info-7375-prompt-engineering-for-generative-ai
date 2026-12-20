import { Suspense } from "react";
import Planner from "./planner";

// The trip form defaults its dates from today, so it renders per request, not at prerender.
export default function Home() {
  return (
    <Suspense fallback={<main className="shell"><div className="topbar"><span className="brand-word">Waypoint</span></div></main>}>
      <Planner />
    </Suspense>
  );
}

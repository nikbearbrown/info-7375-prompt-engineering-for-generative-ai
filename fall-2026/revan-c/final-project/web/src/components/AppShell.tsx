"use client";
// Page layout: on a wide screen the chat is on the right; on a narrow screen
// two tabs switch between the comparison and the chat. Both stay mounted, so a
// running answer is not lost when the user switches tabs.
import { useRef, useState } from "react";
import { Dashboard } from "./Dashboard";
import type { CompareResponse } from "@/lib/types";
import { Chat } from "./Chat";
import { AppearancePicker } from "./AppearancePicker";
import styles from "./AppShell.module.css";

export function AppShell() {
  const [chatWidth, setChatWidth] = useState(33);
  const container = useRef<HTMLDivElement>(null);
  const grab = useRef<number | null>(null);
  function resize(width: number) {
    const total = container.current!.clientWidth;
    if (total) setChatWidth(Math.min(total - 440, Math.max(340, width)) / total * 100);
  }
  const [tab, setTab] = useState<"compare" | "chat">("compare");
  const [comparison, setComparison] = useState<CompareResponse>();
  const [snapshot, setSnapshot] = useState("");
  return (
    <div ref={container} className={styles.shell} data-tab={tab} style={{gridTemplateColumns: `minmax(0,1fr) clamp(340px, ${chatWidth}%, calc(100% - 440px))`}}>
      <header className={styles.bar}>
        <h1>Reminx</h1>
        <nav aria-label="Dashboard">
          <a href="#compare">Compare</a>
          <a href="#markets">Markets</a>
          <a href="#sources">Sources</a>
        </nav>
        <div className={styles.tools}>
          {snapshot && <a className={styles.time} href="#sources" onClick={() => setTab("compare")}><span>Snapshot · </span>{snapshot}</a>}
          {process.env.NODE_ENV === "development" && <>
            <AppearancePicker setting="palette" />
            <AppearancePicker setting="font" />
          </>}
        </div>
      </header>
      <div className={styles.tabs} role="tablist" aria-label="View">
        <button type="button" role="tab" id="tab-compare" aria-selected={tab === "compare"} aria-controls="panel-compare" onClick={() => setTab("compare")}>
          Compare
        </button>
        <button type="button" role="tab" id="tab-chat" aria-selected={tab === "chat"} aria-controls="panel-chat" onClick={() => setTab("chat")}>
          Ask
        </button>
      </div>
      <div id="panel-compare" role="tabpanel" aria-labelledby="tab-compare" className={styles.main}>
        <Dashboard onSnapshot={setSnapshot} onComparison={setComparison} />
      </div>
      <aside id="panel-chat" role="tabpanel" aria-labelledby="tab-chat" className={styles.side}>
        <div className={styles.divider} role="separator" tabIndex={0}
          aria-label="Resize chat" aria-orientation="vertical" aria-controls="panel-chat"
          aria-valuenow={Math.round(chatWidth)} aria-valuetext={Math.round(chatWidth) + "% chat width"}
          title="Drag to resize · Double-click to reset"
          onPointerDown={event => {
            if (event.button !== 0 || !event.isPrimary) return;
            event.currentTarget.setPointerCapture(event.pointerId);
            grab.current = event.clientX - event.currentTarget.parentElement!.getBoundingClientRect().left;
          }}
          onPointerMove={event => {
            if (grab.current !== null && event.currentTarget.hasPointerCapture(event.pointerId))
              resize(container.current!.getBoundingClientRect().right - event.clientX + grab.current);
          }}
          onLostPointerCapture={() => { grab.current = null; }}
          onDoubleClick={() => setChatWidth(33)}
          onKeyDown={event => {
            const width = event.currentTarget.parentElement!.getBoundingClientRect().width;
            if (event.key === "ArrowLeft") resize(width + 24);
            else if (event.key === "ArrowRight") resize(width - 24);
            else if (event.key === "Home") resize(340);
            else if (event.key === "End") resize(container.current!.clientWidth - 440);
            else if (event.key === "Enter") setChatWidth(33);
            else return;
            event.preventDefault();
          }}
        />
        <Chat comparison={comparison} onDashboard={() => {
          setTab("compare");
          window.scrollTo({top:0});
        }} />
      </aside>
    </div>
  );
}

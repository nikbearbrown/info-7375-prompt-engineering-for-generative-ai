/**
 * The application frame: collapsible rail, content column, environment badge.
 *
 * The rail groups destinations by what you are doing rather than listing them
 * flat, so the shape of the workflow — investigate, decide, measure — is
 * visible in the navigation itself. Phase 1 ships two of those destinations;
 * the rest are present, disabled, and labelled as not built, because a nav
 * that silently omits them would misrepresent the scope.
 */

import { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router";
import {
  CheckSquare,
  Database,
  FlaskConical,
  LayoutGrid,
  PanelLeftClose,
  PanelLeftOpen,
  ScrollText,
  Search,
} from "lucide-react";
import { useHealth } from "../lib/api";
import { Wordmark } from "./Logo";
import { cx } from "./ui";

const RAIL_KEY = "tracecase.rail.collapsed";

/** Below this the expanded rail costs more width than it is worth. */
const NARROW = "(max-width: 1023px)";

function useNarrow(): boolean {
  const [narrow, setNarrow] = useState(
    () => typeof matchMedia === "function" && matchMedia(NARROW).matches,
  );
  useEffect(() => {
    if (typeof matchMedia !== "function") return;
    const query = matchMedia(NARROW);
    const update = () => setNarrow(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  return narrow;
}

type Item = {
  to: string;
  label: string;
  icon: typeof LayoutGrid;
  group: string;
  ready: boolean;
};

const ITEMS: Item[] = [
  { to: "/", label: "Overview", icon: LayoutGrid, group: "", ready: true },
  { to: "/runs", label: "Investigations", icon: Search, group: "Investigate", ready: true },
  { to: "/evidence", label: "Evidence", icon: Database, group: "Investigate", ready: true },
  { to: "/approvals", label: "Approvals", icon: CheckSquare, group: "Decide", ready: true },
  { to: "/audit", label: "Audit history", icon: ScrollText, group: "Decide", ready: true },
  { to: "/evaluation", label: "Evaluation", icon: FlaskConical, group: "Measure", ready: true },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const [preference, setPreference] = useState(
    () => localStorage.getItem(RAIL_KEY) === "1",
  );
  const narrow = useNarrow();
  // On a narrow viewport the rail is always icons: 224px of 375 is most of
  // the screen, and the labels are not worth it.
  const collapsed = narrow || preference;

  useEffect(() => {
    localStorage.setItem(RAIL_KEY, preference ? "1" : "0");
  }, [preference]);

  return (
    <div className="bg-bg flex min-h-screen w-full">
      <Rail
        collapsed={collapsed}
        locked={narrow}
        onToggle={() => setPreference((v) => !v)}
      />
      <main className="min-w-0 flex-1 overflow-x-hidden">{children}</main>
    </div>
  );
}

function Rail({
  collapsed,
  locked,
  onToggle,
}: {
  collapsed: boolean;
  locked: boolean;
  onToggle: () => void;
}) {
  const location = useLocation();
  let lastGroup = "";

  return (
    <nav
      aria-label="Primary"
      className={cx(
        "border-line bg-surface sticky top-0 flex h-screen shrink-0 flex-col border-r",
        "transition-[width] duration-200 ease-[var(--ease-out)]",
        collapsed ? "w-[52px]" : "w-[216px]",
      )}
    >
      <div
        className={cx(
          "border-line flex h-14 items-center border-b",
          collapsed ? "justify-center px-0" : "gap-2 px-3",
        )}
      >
        <Wordmark collapsed={collapsed} />
        {!locked && !collapsed ? (
          <button
            type="button"
            onClick={onToggle}
            aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
            className="text-fg-faint hover:text-fg hover:bg-raised ml-auto rounded-sm p-1 transition-colors duration-120"
          >
            <PanelLeftClose className="h-3.5 w-3.5" />
          </button>
        ) : null}
      </div>
      {!locked && collapsed ? (
        <button
          type="button"
          onClick={onToggle}
          aria-label="Expand navigation"
          className="text-fg-faint hover:text-fg hover:bg-raised mx-auto mt-2 rounded-sm p-1.5 transition-colors duration-120"
        >
          <PanelLeftOpen className="h-3.5 w-3.5" />
        </button>
      ) : null}

      <div className={cx("flex flex-1 flex-col gap-0.5 overflow-y-auto py-2", collapsed ? "px-1.5" : "px-2")}>
        {ITEMS.map((item) => {
          const showGroup = !collapsed && item.group && item.group !== lastGroup;
          lastGroup = item.group;
          const active =
            item.to === "/"
              ? location.pathname === "/"
              : location.pathname.startsWith(item.to);
          return (
            <div key={item.to}>
              {showGroup ? (
                <div className="eyebrow mt-4 mb-1 px-2 first:mt-0">{item.group}</div>
              ) : null}
              <RailLink item={item} collapsed={collapsed} active={active} />
            </div>
          );
        })}
      </div>

      <EnvironmentBadge collapsed={collapsed} />
    </nav>
  );
}

function RailLink({
  item,
  collapsed,
  active,
}: {
  item: Item;
  collapsed: boolean;
  active: boolean;
}) {
  const Icon = item.icon;
  const base = cx(
    "group relative flex items-center rounded text-[12.5px]",
    "transition-colors duration-120 ease-[var(--ease-out)]",
    collapsed ? "h-8 w-8 justify-center" : "gap-2.5 px-2 py-1.5",
  );

  if (!item.ready) {
    return (
      <div
        title={`${item.label} — not built yet (Phase 2/3)`}
        aria-disabled
        className={cx(base, "text-fg-faint/60 cursor-not-allowed")}
      >
        <Icon className="h-[15px] w-[15px] shrink-0" />
        {!collapsed && (
          <>
            <span className="truncate">{item.label}</span>
            <span className="text-fg-faint/50 ml-auto text-[10px] tracking-wide uppercase">
              soon
            </span>
          </>
        )}
      </div>
    );
  }

  return (
    <NavLink
      to={item.to}
      title={collapsed ? item.label : undefined}
      className={cx(
        base,
        active
          ? "bg-accent-bg text-accent font-medium"
          : "text-fg-muted hover:bg-raised hover:text-fg",
      )}
    >
      {/* A 2px edge marker, so the active destination is findable without
          relying on the accent fill alone. */}
      {active ? (
        <span className="bg-accent absolute top-1/2 -left-2 h-4 w-[2px] -translate-y-1/2 rounded-r" />
      ) : null}
      <Icon className="h-[15px] w-[15px] shrink-0" />
      {!collapsed && <span className="truncate">{item.label}</span>}
    </NavLink>
  );
}

/**
 * Permanent, and never decorative: it reports whether the read-only adapter
 * is answering, and says out loud that it cannot write.
 */
function EnvironmentBadge({ collapsed }: { collapsed: boolean }) {
  const { data, isError } = useHealth({ refetchInterval: 10000, retry: false });

  const tone = isError ? "bg-refused" : data ? "bg-verified" : "bg-fg-faint";
  const label = isError ? "adapter down" : data ? "read-only" : "connecting";

  return (
    <div className="border-line border-t p-2">
      <div
        title={
          data
            ? `${data.api_version} · ${data.runs} runs · ${data.note}`
            : "The read-only adapter is not responding. Start it with: python3 -m api.server"
        }
        className={cx(
          "flex items-center gap-2 rounded px-2 py-1.5",
          collapsed && "justify-center",
        )}
      >
        <span className={cx("h-1.5 w-1.5 shrink-0 rounded-full", tone)} />
        {!collapsed && (
          <span className="mono text-fg-faint truncate text-[11px]">{label}</span>
        )}
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  right,
}: {
  title: string;
  subtitle?: React.ReactNode;
  right?: React.ReactNode;
}) {
  return (
    <header className="border-line bg-bg/80 sticky top-0 z-10 border-b px-6 py-4 backdrop-blur">
      <div className="flex items-start justify-between gap-6">
        <div className="min-w-0">
          <h1 className="text-fg text-[20px] leading-tight font-medium tracking-tight">
            {title}
          </h1>
          {subtitle ? (
            <div className="text-fg-muted mt-1 text-[12.5px]">{subtitle}</div>
          ) : null}
        </div>
        {right ? <div className="shrink-0">{right}</div> : null}
      </div>
    </header>
  );
}

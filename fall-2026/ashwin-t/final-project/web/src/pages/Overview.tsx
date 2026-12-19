/**
 * Where the project actually stands.
 *
 * The temptation on a page like this is a row of green figures. What this
 * project has is one real computed number, two unscored human judgements, a
 * missing baseline arm, and seven scenarios nobody has run. So the page
 * gives equal space to what is known and what is not, and the "not measured"
 * section is above the fold rather than in a footnote.
 */

import { Link } from "react-router";
import { ArrowRight, CircleAlert, FlaskConical } from "lucide-react";
import { useApprovals, useOverview } from "../lib/api";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  ErrorState,
  Loading,
  Note,
  Panel,
  SectionHead,
  Stat,
  StatCell,
  StatRow,
  Unscored,
  cx,
} from "../components/ui";

export function Overview() {
  const { data, isLoading, error } = useOverview();
  const approvals = useApprovals();

  if (error) {
    return (
      <>
        <PageHeader title="Overview" />
        <div className="p-6">
          <ErrorState error={error} what="the overview" />
        </div>
      </>
    );
  }
  if (isLoading || !data) return <Loading what="the overview" />;

  const c = data.counts;

  return (
    <>
      <PageHeader
        title="Overview"
        subtitle="An agent that investigates a failure, proposes one fix, and releases nothing until a person approves that exact proposal."
      />

      <div className="min-w-0 space-y-6 p-6">
        {/* ---- the scenario set vs what has been run --------------------- */}
        <section>
          <SectionHead
            title="Coverage"
            note="Scenarios in the catalogue against runs that answer them. These are different counts and the page keeps them apart."
          />
          <div className="panel overflow-hidden">
            <StatRow className="grid-cols-2 sm:grid-cols-3 lg:grid-cols-5">
              <StatCell>
                <Stat label="scenarios" value={c.scenarios} note="in faults/catalogue.json" />
              </StatCell>
              <StatCell>
                <Stat
                  label="with a selected run"
                  value={c.scenarios_with_a_selected_run}
                  tone="accent"
                  note="both splits; coverage, not a result"
                />
              </StatCell>
              <StatCell>
                <Stat
                  label="never run"
                  value={c.scenarios_with_no_run}
                  tone={c.scenarios_with_no_run ? "mismatch" : "faint"}
                  note={
                    c.scenarios_with_no_run
                      ? "no run folder answers these"
                      : "every scenario has a run"
                  }
                />
              </StatCell>
              <StatCell>
                <Stat label="run folders" value={c.runs} note="including failures" />
              </StatCell>
              <StatCell>
                <Stat
                  label="excluded"
                  value={c.runs_excluded}
                  tone="faint"
                  note="preserved, excluded"
                />
              </StatCell>
            </StatRow>
          </div>
          {data.selection?.note ? (
            <div className="mt-3">
              <Note tone="accent">
                <FlaskConical className="mr-1.5 -mt-0.5 inline h-3.5 w-3.5" />
                {data.selection.note}
              </Note>
            </div>
          ) : null}
        </section>

        {/* ---- the gate ---------------------------------------------------- */}
        <section>
          <SectionHead
            title="The gate"
            note="Nothing is released without a person approving the exact proposal, identified by fingerprint."
            right={
              <Link
                to="/approvals"
                className="text-accent flex items-center gap-1 text-[12px] hover:underline"
              >
                Approvals <ArrowRight className="h-3 w-3" />
              </Link>
            }
          />
          <div className="panel overflow-hidden">
            <StatRow className="grid-cols-2 sm:grid-cols-4">
              <StatCell>
                <Stat label="approvals" value={c.approvals} note="by a person, in a terminal" />
              </StatCell>
              <StatCell>
                <Stat
                  label="releases"
                  value={c.releases}
                  tone={c.releases ? "accent" : "faint"}
                  note={c.releases ? undefined : "nothing has been released"}
                />
              </StatCell>
              <StatCell>
                <Stat
                  label="unflagged refusals"
                  value={c.refusals}
                  tone={c.refusals ? "refused" : "faint"}
                  note={
                    c.refusals_flagged
                      ? `Unflagged events only. ${c.refusals_flagged} flagged refusals excluded`
                      : "the gate doing its job"
                  }
                />
              </StatCell>
              <StatCell>
                <Stat
                  label="spent"
                  value={approvals.data?.by_standing.spent ?? "—"}
                  tone={approvals.data?.by_standing.spent ? "spent" : "faint"}
                  note="permanently dead (C-015)"
                />
              </StatCell>
            </StatRow>
          </div>
        </section>

        {/* ---- what is NOT known, given equal weight --------------------- */}
        <section>
          <SectionHead
            title="Not measured"
            note="Given the same space as the figures above, because a reader who skims only the numbers would otherwise leave with the wrong impression. Coverage is listed here too: a run folder for every scenario is not a result."
            right={<Badge tone="mismatch">{data.not_measured.length}</Badge>}
          />
          <div className="grid gap-3 md:grid-cols-2">
            {data.not_measured.map((item) => (
              <Panel
                key={item.what}
                className={cx("flex gap-3", item.state === "unscored" && "unscored")}
              >
                <CircleAlert className="text-fg-faint mt-0.5 h-4 w-4 shrink-0" />
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="text-fg text-[13px] font-medium">{item.what}</h3>
                    {item.state === "unscored" ? (
                      <Unscored />
                    ) : (
                      <Badge tone="faint" mono>
                        {item.state}
                      </Badge>
                    )}
                  </div>
                  <p className="text-fg-muted mt-1.5 text-[12px] leading-relaxed">
                    {item.detail}
                  </p>
                </div>
              </Panel>
            ))}
          </div>
        </section>

        {/* ---- how runs ended -------------------------------------------- */}
        <section>
          <SectionHead
            title="How runs ended"
            note="Across every folder on disk, failures included."
          />
          <Panel>
            <ul className="divide-line divide-y">
              {Object.entries(data.stop_reasons)
                .sort((a, b) => b[1] - a[1])
                .map(([reason, count]) => (
                  <li key={reason} className="flex items-center gap-3 py-2 first:pt-0 last:pb-0">
                    <code className="mono text-fg-muted w-[180px] shrink-0 text-[12px]">
                      {reason}
                    </code>
                    <div className="bg-raised border-line h-1.5 flex-1 overflow-hidden rounded-full border">
                      <div
                        className={cx(
                          "h-full rounded-full",
                          reason === "supported" ? "bg-verified" : "bg-mismatch",
                        )}
                        style={{ width: `${(count / Math.max(c.runs ?? 1, 1)) * 100}%` }}
                      />
                    </div>
                    <span className="mono text-fg w-6 shrink-0 text-right text-[12px] tabular-nums">
                      {count}
                    </span>
                  </li>
                ))}
            </ul>
          </Panel>
        </section>
      </div>
    </>
  );
}

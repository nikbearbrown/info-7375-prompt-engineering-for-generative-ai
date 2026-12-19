/**
 * Every decision a person has made, and what became of it.
 *
 * This page cannot approve anything. Approval is a terminal command with a
 * typed statement and a 30-minute window; moving it into a browser would mean
 * reimplementing the gate's checks in a place where they could be bypassed by
 * a fetch, so the console reports decisions and offers the command.
 *
 * The state the page exists to show is SPENT. An approval that was refused
 * once at release for a changed fingerprint is permanently dead (C-015):
 * putting the evidence back does not revive it. "Invalidated" sounds
 * temporary and "expired" sounds like it could be renewed; neither is true
 * here, so spent gets its own colour, its own word, and a sentence saying it
 * is permanent.
 */

import { Link } from "react-router";
import { Ban, Clock, Lock, ShieldCheck, Terminal } from "lucide-react";
import { useApprovals } from "../lib/api";
import type { ApprovalRecord, Standing } from "../lib/types";
import { shortHash } from "../lib/format";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  Empty,
  ErrorState,
  Eyebrow,
  Note,
  SkeletonRows,
  Stat,
  StatCell,
  StatRow,
  cx,
} from "../components/ui";
import type { Tone } from "../lib/outcome";

const STANDING: Record<
  Standing,
  { label: string; tone: Tone; icon: typeof Lock; detail: string }
> = {
  live: {
    label: "Live",
    tone: "verified",
    icon: ShieldCheck,
    detail: "The approved fingerprint still matches the live one and the window is open.",
  },
  invalidated: {
    label: "Invalidated",
    tone: "mismatch",
    icon: Ban,
    detail: "The evidence moved after approval. Release refuses until a person looks again.",
  },
  spent: {
    label: "Spent",
    tone: "spent",
    icon: Lock,
    detail:
      "Already refused at release for a changed fingerprint. Permanently dead: restoring the evidence does not bring it back.",
  },
  expired: {
    label: "Expired",
    tone: "mismatch",
    icon: Clock,
    detail: "The approval window closed before release.",
  },
  unknown: {
    label: "Unknown",
    tone: "faint",
    icon: Clock,
    detail: "The gate could not be assembled for this run, so the standing is not known.",
  },
};

export function Approvals() {
  const { data, isLoading, error } = useApprovals();
  const approvals = data?.approvals ?? [];

  return (
    <>
      <PageHeader
        title="Approvals"
        subtitle="Decisions a person made in the terminal, and whether they still hold."
      />

      <div className="min-w-0 space-y-5 p-6">
        <section className="panel overflow-hidden" aria-label="Decision totals">
          <StatRow className="grid-cols-2 sm:grid-cols-5">
            <StatCell>
              <Stat label="approvals" value={isLoading ? "—" : data?.total ?? 0} />
            </StatCell>
            <StatCell>
              <Stat
                label="live"
                value={isLoading ? "—" : data?.by_standing.live ?? 0}
                tone={data?.by_standing.live ? "verified" : "faint"}
                note="still actionable"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="spent"
                value={isLoading ? "—" : data?.by_standing.spent ?? 0}
                tone={data?.by_standing.spent ? "spent" : "faint"}
                note="permanently dead"
                title={STANDING.spent.detail}
              />
            </StatCell>
            <StatCell>
              <Stat
                label="releases"
                value={isLoading ? "—" : data?.releases ?? 0}
                note="actions carried out"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="unflagged gate refusals"
                value={isLoading ? "—" : data?.refusals ?? 0}
                tone={data?.refusals ? "refused" : undefined}
                note={
                  [
                    data?.refusal_reasons.join(", ") || null,
                    data?.refusals_flagged
                      ? `${data.refusals_flagged} flagged refusals excluded (C-012, C-025)`
                      : null,
                  ]
                    .filter(Boolean)
                    .join(" · ") || undefined
                }
              />
            </StatCell>
          </StatRow>
        </section>

        <Note>
          <Terminal className="mr-1.5 -mt-0.5 inline h-3.5 w-3.5" />
          {data?.note ??
            "Approval happens in the terminal, never here. This adapter has no write path."}
        </Note>

        {error ? <ErrorState error={error} what="the approval log" /> : null}
        {isLoading ? <SkeletonRows rows={3} /> : null}

        {!isLoading && !error && approvals.length === 0 ? (
          <Empty
            title="Nobody has approved anything yet"
            detail={
              <>
                An approval is recorded only when a person runs{" "}
                <code className="mono text-fg-muted">python3 -m agent gate approve</code> and
                types a statement. Nothing in this console can create one.
              </>
            }
          />
        ) : null}

        <div className="space-y-4">
          {approvals.map((approval) => (
            <ApprovalCard key={approval.approval_id} approval={approval} />
          ))}
        </div>
      </div>
    </>
  );
}

function ApprovalCard({ approval }: { approval: ApprovalRecord }) {
  const standing = STANDING[approval.standing];
  const Icon = standing.icon;
  const border: Record<Tone, string> = {
    neutral: "border-line",
    faint: "border-line",
    accent: "border-accent-line",
    verified: "border-verified/30",
    mismatch: "border-mismatch/30",
    refused: "border-refused/30",
    spent: "border-spent/35",
  };

  return (
    <article className={cx("panel overflow-hidden", border[standing.tone])}>
      <header
        className={cx(
          "border-line flex flex-wrap items-center gap-x-3 gap-y-2 border-b px-4 py-2.5",
          standing.tone === "spent" && "bg-spent-bg",
        )}
      >
        <Badge tone={standing.tone} title={standing.detail}>
          <Icon className="h-3 w-3" />
          {standing.label}
        </Badge>
        <code className="mono text-fg text-[12.5px]">{approval.approval_id}</code>
        <span className="text-fg-faint text-[12px]">on</span>
        <Link
          to={`/runs/${approval.run_id}`}
          className="mono text-accent text-[12px] hover:underline"
        >
          {approval.run_id}
        </Link>
        <span className="text-fg-faint mono ml-auto text-[11.5px]">{approval.at}</span>
      </header>

      {approval.permanent ? (
        <p className="text-spent border-spent/25 bg-spent-bg border-b px-4 py-2 text-[12px]">
          <strong className="font-medium">This approval can never be used again.</strong>{" "}
          {approval.restored_after_spend ? (
            <>
              It was presented at release once, the fingerprint had moved, and the gate
              refused it. <strong className="font-medium">The evidence has since been
              restored</strong> — the live fingerprint matches the approved one again and
              every cited record verifies — and this approval is still dead. Restoring the
              evidence and restoring the authorization are two different things: a signature
              is bound to the state it was given, and only a person looking again can replace
              a person looking. (CONTRACT 2.4, change C-015.)
            </>
          ) : (
            <>
              It was presented at release once, the fingerprint had moved, and the gate
              refused it. Restoring the evidence would put the fingerprint back and this
              approval would still fail — a signature is bound to the state it was given, and
              only a person looking again can replace a person looking. (CONTRACT 2.4, change
              C-015.)
            </>
          )}
        </p>
      ) : null}

      <div className="grid gap-4 p-4 md:grid-cols-[minmax(0,1fr)_280px]">
        <div className="min-w-0 space-y-3">
          <div>
            <Eyebrow>Approver</Eyebrow>
            <p className="text-fg mt-1 text-[12.5px]">
              {approval.approver ?? "not recorded"}
            </p>
          </div>
          <div>
            <Eyebrow>What they wrote</Eyebrow>
            {approval.statement ? (
              <blockquote className="well text-fg mt-1 p-3 text-[12.5px] leading-relaxed">
                {approval.statement}
              </blockquote>
            ) : (
              <p className="text-fg-faint mt-1 text-[12px] italic">
                No statement recorded with this approval.
              </p>
            )}
          </div>

          {approval.refusals.length ? (
            <div>
              <Eyebrow>
                Refused {approval.refusals.length === 1 ? "once" : `${approval.refusals.length} times`}
              </Eyebrow>
              {/*
                Every refusal, oldest first, never only the most recent. The
                two against ap-0001 give DIFFERENT reasons and the difference
                is the finding: the first names a changed fingerprint, the
                second was made after the evidence was restored -- when the
                fingerprint matched again -- and names the first refusal as
                what killed the approval. Showing only the latest would hide
                why it died; showing only the first would suggest it might
                still work now.
              */}
              <ol className="mt-1 space-y-1.5">
                {approval.refusals.map((refusal, index) => (
                  <li
                    key={`${refusal.at}-${index}`}
                    className="well flex flex-wrap items-baseline gap-x-2 gap-y-1 p-2.5 text-[12px]"
                  >
                    <span className="mono text-fg-faint text-[11.5px]">{refusal.at}</span>
                    <span className="text-fg-faint">{refusal.step}</span>
                    <code className="mono text-refused text-[12px]">{refusal.reason}</code>
                    {refusal.spent_by?.length ? (
                      <span className="text-fg-faint basis-full text-[11.5px]">
                        spent by the refusal at{" "}
                        <span className="mono">{refusal.spent_by.join(", ")}</span>
                        {" — the fingerprint matched when this one was written"}
                      </span>
                    ) : null}
                  </li>
                ))}
              </ol>
            </div>
          ) : null}
        </div>

        <dl className="space-y-2.5">
          <Row label="approved fingerprint">
            <code className="mono text-fg text-[12px]">
              {shortHash(approval.fingerprint)}
            </code>
          </Row>
          <Row label="evidence now">
            <span
              className={cx(
                "text-[12px]",
                approval.evidence_state === "moved"
                  ? "text-refused"
                  : approval.evidence_state === "matches"
                    ? "text-verified"
                    : "text-fg-faint",
              )}
            >
              {approval.evidence_state === "matches"
                ? approval.restored_after_spend
                  ? "restored — matches"
                  : "matches"
                : approval.evidence_state === "moved"
                  ? "moved"
                  : "unknown"}
            </span>
          </Row>
          {approval.permanent ? (
            <Row label="authorization">
              <span className="text-spent text-[12px]">dead, permanently</span>
            </Row>
          ) : null}
          <Row label="still matches">
            <span
              className={cx(
                "text-[12px]",
                approval.fingerprint_matches === false ? "text-refused" : "text-verified",
              )}
            >
              {approval.fingerprint_matches === null
                ? "unknown"
                : approval.fingerprint_matches
                  ? "yes"
                  : "no"}
            </span>
          </Row>
          {approval.changed.length ? (
            <Row label="what moved">
              <span className="mono text-mismatch text-[12px]">
                {approval.changed.join(", ")}
              </span>
            </Row>
          ) : null}
          <Row label="window">
            <span className="text-fg-muted text-[12px]">
              {approval.window_state ?? "unknown"}
              {approval.window_expires_at ? (
                <span className="text-fg-faint mono block text-[11px]">
                  {approval.window_expires_at}
                </span>
              ) : null}
            </span>
          </Row>
        </dl>
      </div>
    </article>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3">
      <dt className="eyebrow shrink-0">{label}</dt>
      <dd className="min-w-0 text-right">{children}</dd>
    </div>
  );
}

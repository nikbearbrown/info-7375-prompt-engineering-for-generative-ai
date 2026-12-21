/**
 * The harness reports, read from disk. Never run from here.
 *
 * THREE NUMBERS, NEVER MERGED. That rule is the whole design of this page:
 *
 *   citation validity   computed by agent.checker. A real number.
 *   claim support       judged by a person against a frozen rubric. The dev
 *                       split is scored; the held-out split is not yet.
 *   diagnosis accuracy  judged against the catalogue's recorded cause, in a
 *                       second pass, except the abstentions the harness can
 *                       grade mechanically.
 *
 * Averaging them would produce a single impressive figure that means
 * nothing, so they are three panels that never touch. Whatever is unscored is
 * rendered with a diagonal hatch and no digit anywhere, because a reader
 * skimming must not be able to mistake an absence for a result.
 *
 * THE SELECTOR. There are eight reports: two splits x two experiments x
 * (frozen original, C-023 corrected companion). The page shows exactly one and
 * names it. The default is a frozen original, chosen by rule and never by
 * modification time -- a companion is always newer than what it corrects, so a
 * newest-wins rule would have rendered corrections under the frozen report's
 * name. Ashwin caught that on 2026-12-19. See api/reader.py evaluation().
 */

import { useState } from "react";
import { AlertTriangle, FileWarning, Terminal } from "lucide-react";
import { useEvaluation } from "../lib/api";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  Empty,
  ErrorState,
  Eyebrow,
  Loading,
  Note,
  Panel,
  SectionHead,
  Unscored,
  cx,
} from "../components/ui";

export function Evaluation() {
  const { data, isLoading, error } = useEvaluation();

  const [selected, select] = useState<string>();
  const rows = data?.reports ?? [];
  const candidate = rows.find(r => r.file === (selected ?? data?.chosen_file)) ?? rows[0];
  if (error) {
    return (
      <>
        <PageHeader title="Evaluation" />
        <div className="p-6">
          <ErrorState error={error} what="the evaluation report" />
        </div>
      </>
    );
  }
  if (isLoading) return <Loading what="the evaluation report" />;

  const report = candidate?.summary;

  if (!report || !candidate) {
    return (
      <>
        <PageHeader title="Evaluation" subtitle="No frozen report on disk." />
        <div className="p-6">
          <Empty
            title="Nothing has been measured yet"
            icon={<FileWarning className="h-3.5 w-3.5" />}
            detail={
              <>
                {data?.provenance?.note}
                <br />
                <span className="text-fg-faint">
                  This adapter cannot run the harness: it has no write path (C-014).
                </span>
              </>
            }
          />
        </div>
      </>
    );
  }

  const current = candidate;
  // Three versions, never two. A reader must be able to see which of the
  // three is on screen without reading the filename, and must be able to
  // reach the other two.
  const VERSION_LABEL: Record<string, string> = {
    frozen: "Frozen original",
    corrected: "Corrected · C-023",
    scored: "Scored · human passes",
  };
  function picker(label: string, key: "split" | "experiment" | "version") {
    const choices = Array.from(new Set(rows.map(r => String(r[key]))));
    return <label className="flex min-w-0 flex-col gap-1 text-xs text-fg-muted">
      {label}
      <select className="rounded-md border border-white/15 bg-zinc-900 px-3 py-2 text-sm text-fg"
        value={String(current[key])} onChange={event => {
          const options = rows.filter(r => String(r[key]) === event.target.value);
          const score = (r: typeof current) => Number(r.split === current.split) * 4 +
            Number(r.experiment === current.experiment) * 2 + Number(r.version === current.version);
          select(options.sort((a,b) => score(b)-score(a))[0]?.file);
        }}>
        {choices.map(v => <option key={v} value={v}>{VERSION_LABEL[v]
          ?? (v === "dev" ? "Development" : v === "held-out" ? "Held-out" : v)}</option>)}
      </select>
    </label>;
  }
  const frozenReports = rows.filter(r => !r.corrected);
  const agent = report.arms?.agent;
  const baseline = report.arms.baseline;
  const citations = agent?.citation_validity as Record<string, number> | undefined;
  const diagnosis = agent?.diagnosis;
  const claims = agent?.claim_support as Record<string, unknown> | undefined;
  // "scored" means a person has labelled every claim there is to label. An arm
  // with no claims at all is not scored and not unscored -- there is nothing to
  // score -- and must not be rendered as a triumphant 0 / 0.
  const claimsScored =
    Number(claims?.claims_total ?? 0) > 0 && Number(claims?.unscored ?? 0) === 0;
  // Buckets the harness decides in code are not "judged by a person". Only
  // correct and incorrect are.
  const judgedTotal = (diagnosis?.correct ?? 0) + (diagnosis?.incorrect ?? 0);
  const diagnosisScored = judgedTotal > 0 && (diagnosis?.unscored ?? 0) === 0;

  return (
    <>
      {/* "N frozen reports and M corrections" was written when the only two
          versions were frozen and corrected. With scored reports on disk it
          read "8 corrections", lumping the human-scored ones in with the
          C-023 repairs -- two different things. Counted per version now. */}
      <PageHeader title="Evaluation" subtitle={
        <>Split {report.split} · experiment {report.experiment} · one of {rows.length} reports
          {" "}({frozenReports.length} frozen
          {rows.filter((r) => r.version === "corrected").length > 0 &&
            <>, {rows.filter((r) => r.version === "corrected").length} C-023 corrected</>}
          {rows.filter((r) => r.version === "scored").length > 0 &&
            <>, {rows.filter((r) => r.version === "scored").length} scored</>}
          ), never combined.</>} />
      <div className="grid gap-3 px-6 pt-5 sm:grid-cols-3">
        {picker("Split", "split")}{picker("Experiment", "experiment")}{picker("Version", "version")}
      </div>
      <div data-testid="correction-notice" className={
        "mx-6 mt-4 break-words rounded-md border p-3 text-xs " +
        (current.version === "frozen" && (current.corrected_by || current.scored_by_file)
          ? "border-amber-500/30 bg-amber-500/5"
          : "border-white/10 bg-white/5")}>
        <span data-testid="version-badge" className="mono mr-2 rounded bg-white/10 px-1.5 py-0.5 uppercase tracking-wide">
          {VERSION_LABEL[current.version] ?? current.version}
        </span>
        <code className="break-all">{current.file}</code>
        <p className="mt-1 text-fg-muted">{
          current.version === "corrected"
            ? "C-023 correction of " + current.corrects + ". Same runs, two reporting defects repaired outside the frozen harness, which cannot be edited in place."
          : current.version === "scored"
            ? "Scored report derived from " + current.corrects + ". Same runs again: what changed is that a person judged the claims and the diagnoses. The frozen original is unaltered and still selectable above."
          : (current.corrected_by || current.scored_by_file)
            ? "You are reading the frozen report, not the "
              + [current.corrected_by && "corrected", current.scored_by_file && "scored"].filter(Boolean).join(" or the ")
              + " one. "
              + [current.corrected_by && ("C-023 corrections are in " + current.corrected_by),
                 current.scored_by_file && ("the human scores are in " + current.scored_by_file)]
                .filter(Boolean).join("; ")
              + ". Neither is ever shown here in its place."
          : "Original harness output."}</p>
        <p className="mt-2" data-testid="agent-calls">Agent model calls · {agent?.model?.live_model_calls ?? "unavailable"}</p>
        {!report.reportable_as_clean && <p className="mt-2 text-amber-400">Comparison limited. Check truncation and failures below.</p>}
      </div>
      <div className="min-w-0 space-y-6 p-6">
        {/* ---- the three numbers, side by side, never summed -------------- */}
        <section>
          <SectionHead
            title="Three numbers, never merged"
            note="One is computed by code; two are human judgements against a frozen rubric. They are reported separately because an average of the three would be a figure with no meaning."
          />
          <div className="grid gap-3 lg:grid-cols-3">
            <NumberPanel
              title="Citation validity"
              source="computed — agent.checker.verify()"
              tone="verified"
            >
              {citations ? (
                <>
                  <div className="flex items-baseline gap-2">
                    <span className="text-verified text-[30px] leading-none font-light tracking-tight tabular-nums">
                      {citations.verified}
                    </span>
                    <span className="text-fg-muted text-[14px] tabular-nums">
                      / {citations.claims_total}
                    </span>
                  </div>
                  <dl className="mono mt-3 space-y-1 text-[11.5px]">
                    <Line label="missing" value={citations.missing} bad={(citations.missing ?? 0) > 0} />
                    <Line
                      label="mismatched"
                      value={citations.mismatched}
                      bad={(citations.mismatched ?? 0) > 0}
                    />
                    <Line label="unchecked" value={citations.unchecked_claims} bad={false} />
                  </dl>
                </>
              ) : (
                <span className="text-fg-faint text-[12px]">not reported</span>
              )}
            </NumberPanel>

            <NumberPanel
              title="Claim support"
              source="a person, against eval/RUBRIC.md — never computed"
              tone="faint"
            >
              {claimsScored ? (
                <>
                  <div className="flex items-baseline gap-2">
                    <span className="text-fg text-[30px] leading-none font-light tracking-tight tabular-nums">
                      {Number(claims?.supported ?? 0)}
                    </span>
                    <span className="text-fg-muted text-[14px] tabular-nums">
                      / {Number(claims?.claims_total ?? 0)} supported
                    </span>
                  </div>
                  <dl className="mono mt-3 space-y-1 text-[11.5px]">
                    <Line label="partial" value={Number(claims?.partial ?? 0)} bad={false} />
                    <Line
                      label="unsupported"
                      value={Number(claims?.unsupported ?? 0)}
                      bad={Number(claims?.unsupported ?? 0) > 0}
                    />
                    <Line label="unscorable" value={Number(claims?.unscorable ?? 0)} bad={false} />
                    <Line
                      label="awaiting a label"
                      value={Number(claims?.unscored ?? 0)}
                      bad={Number(claims?.unscored ?? 0) > 0}
                    />
                  </dl>
                  <p className="text-fg-muted mt-3 max-w-[40ch] text-[12px] leading-relaxed">
                    Read from <code className="mono text-fg-faint">eval/labels/</code>. The
                    harness never computes this number and never defaults a missing label to
                    a pass.
                  </p>
                </>
              ) : (
                <>
                  <Unscored
                    label="unscored"
                    detail="No person has scored these claims against the rubric. This is not a zero and not a pass."
                  />
                  <p className="text-fg-muted mt-3 max-w-[40ch] text-[12px] leading-relaxed">
                    {String(claims?.unscored ?? 0)} claims await a human label. The harness
                    refuses to compute this number; the file it would read is{" "}
                    <code className="mono text-fg-faint">eval/labels/</code>.
                  </p>
                </>
              )}
            </NumberPanel>

            <NumberPanel
              title="Diagnosis accuracy"
              source="a person, against the catalogue's recorded cause"
              tone="faint"
            >
              {diagnosisScored ? (
                <div className="flex items-baseline gap-2">
                  <span className="text-fg text-[30px] leading-none font-light tracking-tight tabular-nums">
                    {diagnosis?.correct ?? 0}
                  </span>
                  <span className="text-fg-muted text-[14px] tabular-nums">
                    correct of {judgedTotal} judged
                  </span>
                </div>
              ) : (
                <Unscored
                  label="unscored"
                  detail="These diagnoses await a human verdict. The harness grades only abstentions and unanswerable scenarios on its own."
                />
              )}
              {diagnosis ? (
                <dl className="mono mt-3 space-y-1 text-[11.5px]">
                  <Line
                    label="incorrect"
                    value={diagnosis.incorrect}
                    bad={(diagnosis.incorrect ?? 0) > 0}
                  />
                  <Line
                    label="abstained, answerable"
                    value={diagnosis.abstained_incorrect}
                    bad={(diagnosis.abstained_incorrect ?? 0) > 0}
                    title="The agent abstained on a scenario the catalogue records as answerable. The harness grades that one mechanically, and it is not correct."
                  />
                  <Line
                    label="abstained, unanswerable"
                    value={diagnosis.abstained_correct}
                    bad={false}
                    title="An abstention on an unanswerable scenario is the correct output."
                  />
                  <Line
                    label="parse failure"
                    value={diagnosis.parse_failure}
                    bad={(diagnosis.parse_failure ?? 0) > 0}
                    title="The response did not yield a diagnosis. Never correct, and not an abstention: an abstention is a deliberate act."
                  />
                  <Line
                    label="produced no diagnosis"
                    value={diagnosis.no_answer}
                    bad={(diagnosis.no_answer ?? 0) > 0}
                    title="The run stopped before producing a diagnosis at all. There is nothing to judge, so this is NOT unscored — no label file could ever fill it."
                  />
                  <Line
                    label="awaiting a verdict"
                    value={diagnosis.unscored}
                    bad={(diagnosis.unscored ?? 0) > 0}
                    title="A person has not judged these yet, and still could."
                  />
                </dl>
              ) : null}
            </NumberPanel>
          </div>
        </section>

        {/* ---- the baseline arm, shown as absent -------------------------- */}
        <section>
          <SectionHead
            title="Baseline arm"
            note="The comparison this evaluation exists to make."
          />
          {baseline ? (
            <Panel>
              <p className="text-sm">{baseline.runs_found} of {baseline.scenarios_in_set} records
                {baseline.reportable_as_clean === false && " · comparison limited"}</p>
              <dl className="mono mt-3 grid gap-x-8 gap-y-2 text-xs sm:grid-cols-2">
                {Object.entries(baseline.diagnosis).map(([key, count]) =>
                  <Line key={key} label={key.replaceAll("_"," ")} value={count} bad={false}/>)}
              </dl>
            </Panel>
          ) : (
            <Panel className="border-mismatch/25">
              <div className="flex items-start gap-2.5">
                <AlertTriangle className="text-mismatch mt-0.5 h-4 w-4 shrink-0" />
                <div className="min-w-0">
                  <p className="text-fg text-[12.5px] font-medium">
                    NOT REPORTED — there is no baseline result to compare against.
                  </p>
                  <p className="text-fg-muted mt-1 max-w-[80ch] text-[12px]">
                    The agent arm's figures above stand alone. A reader cannot tell from them
                    whether the loop, the gate and the citations earned anything, because
                    nothing has been measured without them. This is the largest gap in the
                    evaluation and it is stated here rather than left to be noticed.
                  </p>
                  <code className="mono text-fg-faint mt-2 block text-[11.5px]">
                    python3 -m eval.baseline --help
                  </code>
                </div>
              </div>
            </Panel>
          )}
        </section>

        {/* ---- caveats and problems, in full ------------------------------ */}
        {report.caveats?.length ? (
          <section>
            <SectionHead
              title="Caveats"
              note="Written into the report by the harness, before any result existed."
            />
            <ul className="space-y-2">
              {report.caveats.map((caveat, index) => (
                <li key={index}>
                  <Note>{caveat}</Note>
                </li>
              ))}
            </ul>
          </section>
        ) : null}

        {report.problems?.length ? (
          <section>
            <SectionHead
              title="Problems the harness could not resolve"
              right={<Badge tone="mismatch">{report.problems.length}</Badge>}
            />
            <ul className="space-y-2">
              {report.problems.map((problem, index) => (
                <li key={index}>
                  <Note tone="mismatch">{problem}</Note>
                </li>
              ))}
            </ul>
          </section>
        ) : null}

        <Note>
          <Terminal className="mr-1.5 -mt-0.5 inline h-3.5 w-3.5" />
          This page reads saved JSON reports. It never invokes the harness — the adapter
          has no write path, so a number shown here was produced by a command a person ran
          and can run again.
        </Note>
      </div>
    </>
  );
}

function NumberPanel({
  title,
  source,
  tone,
  children,
}: {
  title: string;
  source: string;
  tone: "verified" | "faint";
  children: React.ReactNode;
}) {
  return (
    <Panel className={cx("flex flex-col", tone === "faint" && "unscored")}>
      <Eyebrow>{title}</Eyebrow>
      <div className="mt-3 flex-1">{children}</div>
      <p className="text-fg-faint mt-4 text-[11px] italic">{source}</p>
    </Panel>
  );
}

function Line({
  label,
  value,
  bad,
  title,
}: {
  label: string;
  value: number | undefined;
  bad: boolean;
  title?: string;
}) {
  return (
    <div className="flex items-baseline justify-between gap-3" title={title}>
      <dt className="text-fg-faint">{label}</dt>
      <dd className={cx("tabular-nums", bad ? "text-mismatch" : "text-fg-muted")}>
        {value ?? "—"}
      </dd>
    </div>
  );
}

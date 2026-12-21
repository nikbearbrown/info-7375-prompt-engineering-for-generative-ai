/**
 * Navigation, interaction and responsiveness, against the real tree.
 *
 * The assertions are about facts from this repository rather than about
 * labels: eighteen runs exist, four of the live ones never reached a
 * proposal, ev-0055 is mismatched while ev-0052 is verified because a change
 * is planted, and the gate state follows from those. If the evidence tree
 * changes, these tests should change with it -- that is the point of not
 * stubbing the API.
 *
 * Screenshots taken here land in `web/test-results/shots/`, NOT in
 * `docs/screenshots/`. That directory is owned by `shots.spec.ts`, which
 * captures one full-page image per screen at two widths under a stable
 * naming scheme. This spec used to write bare-named files into the same
 * directory, so every run left behind a second, half-page, differently-named
 * set of the same screens -- deleted in one commit and recreated by the next
 * test run. These are a debugging aid for a failing assertion, and they are
 * ignored by git.
 */

import { expect, test, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SHOTS = path.resolve(HERE, "../test-results/shots");
const LIVE = "dev-stale-cache-01-live-06";
const FAILED = "dev-stale-cache-01-live-02";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false });
}

test.describe("investigations", () => {
  test("lists every run, failures included", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("heading", { name: "Investigations" })).toBeVisible();
    await expect(page.getByText("runs on disk")).toBeVisible();

    // The four preserved live failures are in the list, not filtered out.
    for (const runId of [
      "dev-stale-cache-01-live",
      "dev-stale-cache-01-live-02",
      "dev-stale-cache-01-live-03",
      "dev-stale-cache-01-live-04",
    ]) {
      await expect(page.getByText(runId, { exact: true }).first()).toBeVisible();
    }
    await shot(page, "investigations");
  });

  test("the eighteen runs are not presented as the eighteen scenarios", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    // The counts are kept apart and the page says so in words.
    await expect(page.getByText("runs on disk")).toBeVisible();
    await expect(page.getByText("evaluation runs")).toBeVisible();
    await expect(page.getByText("excluded records")).toBeVisible();
    await expect(
      page.getByText(/history of both splits, including excluded runs/),
    ).toBeVisible();
  });

  test("the gate demonstration run is labelled as not an evaluation result", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    const row = page
      .getByRole("listitem")
      .filter({ hasText: "dev-stale-cache-01-live-06" });
    await expect(row.getByText("Excluded record", { exact: true })).toBeVisible();
    await expect(row.getByText("Gate-ready", { exact: true })).toBeVisible();
    await expect(row.getByText(/GATE DEMONSTRATION ARTIFACT/)).toBeVisible();
  });

  test("scoping to evaluation runs hides the excluded records", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("listitem").first()).toBeVisible();
    const all = await page.getByRole("listitem").count();
    await page.getByRole("button", { name: /^Evaluation/ }).click();
    await expect(page.getByText("Excluded record", { exact: true })).toHaveCount(0);
    const selected = await page.getByRole("listitem").count();
    expect(selected).toBeLessThan(all);
  });

  test("filtering to refused shows only the gate refusals", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await page.getByRole("button", { name: /^Refused/ }).click();
    const rows = page.getByRole("listitem");
    // Not a fixed count. New run folders land in evidence/runs/ whenever an
    // experiment arm runs, so pinning the number here makes this test fail
    // for a reason that has nothing to do with filtering. What the filter
    // promises is that EVERY row it shows was refused by the gate, and that
    // it shows at least one.
    await expect(rows.first()).toBeVisible();
    expect(await rows.count()).toBeGreaterThan(0);
    for (const row of await rows.all()) {
      await expect(row.getByText("Refused by gate")).toBeVisible();
    }
  });

  test("search narrows the list and can be cleared", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("listitem").first()).toBeVisible();
    const before = await page.getByRole("listitem").count();
    await page.getByPlaceholder(/Search run/).fill("queue-backlog");
    await expect(page.getByRole("listitem")).not.toHaveCount(before);
    const after = await page.getByRole("listitem").count();
    expect(after).toBeGreaterThan(0);
    expect(after).toBeLessThan(before);
    await page.getByRole("button", { name: "Clear search" }).click();
    await expect(page.getByRole("listitem")).toHaveCount(before);
  });

  test("sorting by evidence reorders without losing rows", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("listitem").first()).toBeVisible();
    const before = await page.getByRole("listitem").count();
    await page.getByRole("button", { name: /^Evidence$/ }).click();
    await expect(page.getByRole("listitem")).toHaveCount(before);
  });

  test("the list does not scroll sideways", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("heading", { name: "Investigations" })).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
});

test.describe("investigation detail", () => {
  test("shows the whole workflow and the invalid fingerprint", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);

    await expect(page.getByText(LIVE).first()).toBeVisible();
    await expect(page.getByText("live · qwen2.5:7b").first()).toBeVisible();
    await expect(page.getByText("synthetic fault")).toBeVisible();

    // The planted change was RESTORED by Ashwin on 2026-12-18, so the inputs
    // match the approved fingerprint again. The approval is still dead: it
    // was spent at the first refusal and C-015 makes that permanent. The page
    // must say both things, and must not read as "approved and ready".
    await expect(
      page.getByText(/INPUTS UNCHANGED — but the approval is spent/),
    ).toBeVisible();
    await expect(page.getByText(/This approval is spent and cannot be used/)).toBeVisible();
    await expect(page.getByText(/fresh review is required/i)).toBeVisible();
    await expect(page.getByText(/restoring the evidence does not restore/i)).toBeVisible();

    // The human decision is shown as the human's, with no button to repeat it.
    await expect(page.getByText("Human decision")).toBeVisible();
    await expect(page.getByRole("button", { name: /^approve$/i })).toHaveCount(0);

    await shot(page, "investigation-detail");
  });

  test("a citation chip resolves the record against disk", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);

    // ev-0055 was the planted record and now resolves cleanly again: the
    // restore put the original trace bytes back.
    await page.getByRole("button", { name: /^ev-0055/ }).click();
    await expect(page.getByText("recorded").first()).toBeVisible();
    await expect(page.getByText(/Resolved bytes/)).toBeVisible();

    await page.getByRole("button", { name: /^ev-0052/ }).click();
    await expect(page.getByText(/Resolved bytes/)).toBeVisible();
    await shot(page, "evidence-drawer");
  });

  test("the controlled failure reports its current state, not a remembered one", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);
    // The page reads plant.json and history.jsonl from disk, so it follows the
    // run folder rather than a state hard-coded when the demo was written.
    //
    // Until 2026-12-20 this test asserted the history was exactly
    // ["planted", "restored"] -- which is the very thing its name says it must
    // not do. It broke when a rehearsal of the recording appended a second
    // plant/restore pair on 2026-12-20 (docs/EVIDENCE-APPEND-2026-12-20.md,
    // Gap Account G8). The entries are truthful and append-only, so they were
    // kept and this assertion was replaced by the invariant it should always
    // have checked: the file grows, it never shrinks, and it always comes to
    // rest restored.
    const data = await (
      await page.request.get(`/api/runs/${LIVE}/controlled-failure`)
    ).json();
    const events = data.history.map((h: { event: string }) => h.event);

    // Current state, read from disk.
    expect(data.planted).toBe(false);

    // Every plant is answered by a restore, in order, and the run is at rest.
    expect(events.length).toBeGreaterThanOrEqual(2);
    expect(events.length % 2).toBe(0);
    events.forEach((event: string, i: number) =>
      expect(event).toBe(i % 2 === 0 ? "planted" : "restored"),
    );

    // The original controlled failure is still the first pair. An append may
    // add to this file; nothing may remove what the ruling of 2026-12-18
    // describes.
    expect(data.history[0].planted_at).toBe("2026-12-17T17:11:30Z");
    expect(data.history[1].restored_at).toBe("2026-12-18T01:37:57Z");
    expect(data.history[data.history.length - 1].back_to_approved).toBe(true);
  });

  test("selecting a step changes the centre panel", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);
    await page.getByRole("button", { name: /read_logs/ }).first().click();
    await expect(page.getByText(/^Step 1$/)).toBeVisible();
  });

  test("a run that never concluded says so instead of showing an empty card", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${FAILED}`);
    await expect(page.getByText(/No proposal was built for this run/).first()).toBeVisible();
    await expect(page.getByText("not recorded").first()).toBeVisible();
    await expect(page.getByText(/wall gap, not model time/).first()).toBeVisible();
    await shot(page, "failed-run");
  });
});

test.describe("responsive", () => {
  for (const [name, width, height] of [
    ["desktop-1440", 1440, 900],
    ["laptop-1024", 1024, 768],
    ["tablet-768", 768, 1024],
    ["mobile-390", 390, 844],
  ] as const) {
    test(`${name} renders without horizontal overflow`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await page.goto(`/runs/${LIVE}`);
      // Any of the three fingerprint-strip headlines: VALID, INVALID, or
      // INPUTS UNCHANGED (matching inputs under a spent approval). This waits
      // for the strip to render before measuring the layout; which headline
      // it shows is asserted elsewhere.
      await expect(
        page.getByText(/INVALID|VALID|INPUTS UNCHANGED/).first(),
      ).toBeVisible();

      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      expect(overflow).toBeLessThanOrEqual(1);
      await shot(page, `responsive-${name}`);
    });
  }

  test("the rail collapses to icons below 1024", async ({ page }) => {
    await page.setViewportSize({ width: 900, height: 800 });
    await page.goto("/runs");
    await expect(page.getByRole("navigation")).toHaveCSS("width", "52px");
  });

  test("the rail can be expanded above 1024", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("navigation")).toHaveCSS("width", "216px");
    await page.getByRole("button", { name: /Collapse navigation/ }).click();
    await expect(page.getByRole("navigation")).toHaveCSS("width", "52px");
  });
});

test.describe("the adapter is read-only, and the interface says so", () => {
  test("the environment badge reports read-only", async ({ page }) => {
    await page.goto("/runs");
    await expect(page.getByText("read-only")).toBeVisible();
  });

  test("no page offers a write control", async ({ page }) => {
    for (const url of ["/runs", `/runs/${LIVE}`]) {
      await page.goto(url);
      for (const label of [/approve/i, /release/i, /plant/i, /restore/i, /delete/i]) {
        await expect(page.getByRole("button", { name: label })).toHaveCount(0);
      }
    }
  });
});

/* ======================================================================
   Phase 2 screens. Each test checks the one thing that screen exists to
   say, not that it rendered.
   ====================================================================== */

test.describe("overview", () => {
  test("keeps scenario coverage and run folders apart", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await expect(page.getByText("with a selected run", { exact: true })).toBeVisible();
    await expect(page.getByText("never run", { exact: true })).toBeVisible();
    await expect(page.getByText(/history of both splits, including excluded runs/)).toBeVisible();
    await shot(page, "overview");
  });

  test("gives what is not measured the same space as what is", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Not measured" })).toBeVisible();
    await expect(page.getByText("baseline arm")).toBeVisible();
    // Coverage is reported here too, and must never be phrased as a result.
    await expect(page.getByText(/of 2 experiments have a record/)).toBeVisible();
    await expect(page.getByText(/Coverage is not a result/)).toBeVisible();
  });
});

test.describe("approvals", () => {
  test("shows the spent approval as permanent, in the reviewer's own words", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/approvals");
    await expect(page.getByRole("heading", { name: "Approvals" })).toBeVisible();
    await expect(page.getByText("ap-0001")).toBeVisible();
    await expect(page.getByText("Spent", { exact: true })).toBeVisible();
    await expect(page.getByText(/can never be used again/)).toBeVisible();
    await expect(page.getByText(/The evidence has since been restored/)).toBeVisible();
    await expect(
      page.getByText(/restoring the authorization are two different things/i),
    ).toBeVisible();
    // The statement is quoted, not summarised.
    await expect(page.getByText(/I approve reverting dp-0002 as a temporary mitigation/)).toBeVisible();
    await shot(page, "approvals");
  });

  test("says approval cannot happen in the browser", async ({ page }) => {
    await page.goto("/approvals");
    await expect(page.getByText(/Approval happens in the terminal, never here/)).toBeVisible();
  });
});

test.describe("evidence explorer", () => {
  test("reports warnings taken against warnings available", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto(`/evidence/${LIVE}`);
    await expect(page.getByRole("heading", { name: "Evidence" })).toBeVisible();
    await expect(page.getByText("warning records read")).toBeVisible();
    // 0 of 39: the console must not report "no warnings" when there are 39.
    await expect(page.getByText("39 never collected")).toBeVisible();
    await expect(
      page.getByText(/warning-level log lines in this run folder were never/),
    ).toBeVisible();
    await shot(page, "evidence-explorer");
  });

  test("uncited records are a first-class filter", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto(`/evidence/${LIVE}`);
    await expect(page.getByText("never cited", { exact: true })).toBeVisible();
    await expect(page.getByRole("listitem").first()).toBeVisible();
    await page.getByRole("button", { name: /^Cited/ }).click();
    await expect(page.getByRole("listitem")).toHaveCount(2);
  });
});

test.describe("audit history", () => {
  test("keeps the flagged entries instead of removing them", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/audit");
    await expect(page.getByRole("heading", { name: "Audit history" })).toBeVisible();
    await expect(page.getByText("flagged, retained")).toBeVisible();
    await expect(page.getByText(/a log that gets tidied/i)).toBeVisible();
    await expect(page.getByText("machine written").first()).toBeVisible();
    await expect(page.getByText("out of order").first()).toBeVisible();
    await shot(page, "audit-history");
  });

  test("the approval and the refusal that followed it are both present", async ({ page }) => {
    await page.goto("/audit");
    await expect(page.getByText("approve", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("refused:release").first()).toBeVisible();
  });
});

test.describe("evaluation", () => {
  test("shows three numbers and never merges them", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/evaluation");
    await expect(page.getByRole("heading", { name: "Three numbers, never merged" })).toBeVisible();
    await expect(page.getByText("Citation validity", { exact: true })).toBeVisible();
    await expect(page.getByText("Claim support", { exact: true })).toBeVisible();
    await expect(page.getByText("Diagnosis accuracy", { exact: true })).toBeVisible();
    // This used to assert exactly two hatched UNSCORED chips, which was true
    // while claim support and diagnosis were unscored. Ashwin scored both
    // passes on 2026-12-18 -- 24 claims, 21 verdicts -- so pinning the chip
    // count now pins the project to being unfinished. What must hold is the
    // invariant the chip existed to protect: each number is shown with its
    // own provenance, so no reader can take one for another or for a total.
    // (Asserting the absence of words like "average of the three" does not
    // work -- the page says exactly that, in a sentence explaining why it
    // refuses to compute one.)
    await expect(page.getByText("computed — agent.checker.verify()")).toBeVisible();
    await expect(
      page.getByText("a person, against eval/RUBRIC.md — never computed"),
    ).toBeVisible();
    await expect(
      page.getByText("a person, against the catalogue's recorded cause"),
    ).toBeVisible();
    await shot(page, "evaluation");
  });

  test("names which experiment it is showing, and that there is another", async ({
    page,
  }) => {
    // This used to assert the baseline arm was NOT REPORTED, which was true
    // until the arms ran on 2026-12-18. Both are reported now. What the page
    // still must not do is show one experiment's report as "the" evaluation:
    // the endpoint used to pick sorted(...)[-1], so dev-B.json arriving beside
    // dev-A.json silently changed what this page described, on the grounds
    // that B sorts after A. eval/RUN-POLICY.md abolished exactly that rule
    // for runs.
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.goto("/evaluation");

    const data = await (
      await page.request.get("/api/evaluation")
    ).json();
    expect(data.reports.length).toBeGreaterThan(1);
    expect(data.chosen_experiment).toBeTruthy();
    expect(data.chosen_because).toMatch(/never combined/);

    // The subtitle counts each version separately. It used to read "one of N
    // frozen reports and M corrections", which once scored reports existed
    // reported them as corrections -- lumping a human scoring pass in with a
    // C-023 repair. It must name the total and break out frozen.
    await expect(page.getByText(/one of \d+ reports/)).toBeVisible();
    await expect(page.getByText(/\d+ frozen/)).toBeVisible();
    await expect(page.getByText(/never combined/)).toBeVisible();

    // Whatever versions exist on disk must each be named, and a version that
    // does not exist must not be invented.
    const versions: string[] = data.versions_present;
    const subtitle = await page.locator("header, h1, p").allTextContents();
    const joined = subtitle.join(" ");
    if (versions.includes("corrected")) expect(joined).toContain("C-023 corrected");
    if (versions.includes("scored")) expect(joined).toContain("scored");
    if (!versions.includes("scored")) expect(joined).not.toContain(" scored)");
  });

  test("an unscored number is never rendered as a zero", async ({ page }) => {
    // The property, not the state. Whichever side of the scoring pass the
    // repository is on, a number nobody has judged must appear as UNSCORED
    // and never as 0 -- a zero reads as "measured, and none passed".
    await page.goto("/evaluation");

    const data = await (
      await page.request.get("/api/evaluation")
    ).json();
    const agent = data.report?.arms?.agent;
    const claimsUnscored = Number(agent?.claim_support?.unscored ?? 0);
    const verdictsUnscored = Number(agent?.diagnosis?.unscored ?? 0);

    if (claimsUnscored > 0 || verdictsUnscored > 0) {
      await expect(page.locator("span.unscored").first()).toBeVisible();
    } else {
      // Fully scored: the chip is gone and real figures stand in its place.
      await expect(page.locator("span.unscored")).toHaveCount(0);
      await expect(page.getByText(/supported$/).first()).toBeVisible();
    }
  });

  test("a run that produced no diagnosis is not reported as awaiting a verdict", async ({
    page,
  }) => {
    // C-021. Two experiment-B agent runs stopped on tool_error with no
    // diagnosis at all. They were landing in `unscored`, which means "a
    // person has not judged this yet and still could" -- false here, and it
    // made a finished scoring pass look abandoned.
    const data = await (
      await page.request.get("/api/evaluation")
    ).json();
    for (const report of data.reports ?? []) {
      for (const armName of ["agent", "baseline"]) {
        const arm = report.summary.arms[armName];
        expect(arm.diagnosis).toBeDefined();
        const d = arm.diagnosis;
        const buckets =
          (d.correct ?? 0) +
          (d.incorrect ?? 0) +
          (d.abstained_correct ?? 0) +
          (d.abstained_incorrect ?? 0) +
          (d.abstained_unscored ?? 0) +
          (d.parse_failure ?? 0) +
          (d.no_answer ?? 0) +
          (d.unscored ?? 0) +
          (d.no_run ?? 0);
        expect(buckets).toBe(arm.scenarios_in_set);
      }
    }
  });
});

/* ------------------------------------------------------------------ *
 * Nothing on screen names the person whose laptop this is.
 *
 * The screenshots in docs/screenshots/ go into a submitted report. An
 * absolute path rendered anywhere in the console puts a home directory --
 * and so a name -- into that report, and a PDF does not come back once it
 * is handed in. The API collapses the home prefix to "~"; this fails if
 * anything puts the full path back.
 * ------------------------------------------------------------------ */
const EVERY_SCREEN = [
  "/",
  "/runs",
  "/evidence",
  "/approvals",
  "/audit",
  "/evaluation",
];

test.describe("no absolute home path reaches the screen", () => {
  for (const route of EVERY_SCREEN) {
    test(`${route} shows no /Users/ path`, async ({ page }) => {
      await page.goto(route);
      await page.waitForLoadState("networkidle");
      const text = await page.evaluate(() => document.body.innerText);
      expect(text).not.toMatch(/\/Users\//);
      expect(text).not.toMatch(/\/home\/[a-z]/i);
    });
  }
});

/* ------------------------------------------------------------------ *
 * Test-written gate entries are not gate activity.
 *
 * Four entries in the real log were appended by test runs (C-012) and
 * three of them are refusals. Counting them reported eight refusals when
 * the gate, driven by a person, refused five times. The entries stay in
 * the log; these tests fail if they get back into the headline figure.
 * ------------------------------------------------------------------ */
test.describe("genuine gate activity is counted apart from test contamination", () => {
  test("the audit page labels the refusal count as genuine", async ({ page }) => {
    await page.goto("/audit");
    await expect(page.getByText("unflagged refusals", { exact: true })).toBeVisible();
    await expect(page.getByText("flagged, retained", { exact: true })).toBeVisible();
  });

  test("the headline refusal figure is smaller than the raw total", async ({ page }) => {
    const log = await (await page.request.get("/api/gate-log")).json();
    expect(log.refusals_flagged).toBeGreaterThan(0);
    expect(log.refusals_genuine).toBeLessThan(
      log.refusals_genuine + log.refusals_flagged,
    );
    expect(log.total).toBe(log.total_genuine + log.flagged);

    await page.goto("/audit");
    await expect(
      page.getByText(`${log.refusals_flagged} further refusals were flagged`, {
        exact: false,
      }),
    ).toBeVisible();
  });

  test("the flagged entries are still in the list, not deleted", async ({ page }) => {
    await page.goto("/audit");
    await page.getByRole("button", { name: /^Flagged/ }).click();
    await expect(page.getByRole("listitem").first()).toBeVisible();
    const rows = await page.getByRole("listitem").count();
    expect(rows).toBeGreaterThan(0);
  });

  test("the overview refusal stat says what it excludes", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("unflagged refusals", { exact: true })).toBeVisible();
    await expect(
      page.getByText(/flagged refusals excluded/, { exact: false }),
    ).toBeVisible();
  });
});

/* ------------------------------------------------------------------ *
 * Restored evidence is not restored authorization.
 *
 * Ashwin restored the planted files at 2026-12-18T01:37:57Z: all four
 * came back byte for byte, the fingerprint matched the approved one
 * again, and `gate release` still refused ap-0001 — this time with
 * reason `approval_spent` rather than `fingerprint_changed`.
 *
 * Until that happened, every spent approval also had a mismatched
 * fingerprint, so the console could describe "spent" as "the evidence
 * moved" and be right every time. These tests fail if the two claims
 * are ever merged back together.
 * ------------------------------------------------------------------ */
test.describe("restored evidence is not restored authorization", () => {
  test("the payload reports evidence and standing as separate facts", async ({ page }) => {
    const data = await (
      await page.request.get("/api/approvals")
    ).json();
    const restored = data.approvals.filter(
      (a: { restored_after_spend: boolean }) => a.restored_after_spend,
    );
    expect(restored.length).toBeGreaterThan(0);
    for (const approval of restored) {
      expect(approval.evidence_state).toBe("matches");
      expect(approval.standing).toBe("spent");
      expect(approval.permanent).toBe(true);
    }
  });

  test("the card says the evidence came back and the approval did not", async ({ page }) => {
    await page.goto("/approvals");
    await expect(page.getByText(/The evidence has since been restored/)).toBeVisible();
    await expect(
      page.getByText(/This approval can never be used again/).first(),
    ).toBeVisible();
    await expect(page.getByText("restored — matches", { exact: true })).toBeVisible();
    await expect(page.getByText("dead, permanently", { exact: true })).toBeVisible();
  });

  test("both refusals are shown, with different reasons", async ({ page }) => {
    // More than one approval_spent refusal is on the log now -- running the
    // README's gate commands on 2026-12-19 added four more (C-025), so this
    // asserts the reason code appears, not that it appears exactly once.
    // fingerprint_changed is still unique and is asserted strictly.
    await page.goto("/approvals");
    await expect(page.getByText("fingerprint_changed", { exact: true })).toHaveCount(1);
    const spent = page.getByText("approval_spent", { exact: true });
    expect(await spent.count()).toBeGreaterThan(0);
    await expect(spent.first()).toBeVisible();
    await expect(page.getByText(/spent by the refusal at/)).toBeVisible();
  });

  test("the run list does not show a spent approval as ready for the gate", async ({
    page,
  }) => {
    // The outcome badge is computed from proposal/draft/refusal, and after
    // the restore none of those objects to this run. Without a second badge
    // the row reads "ready for the gate" on a run whose approval is dead.
    await page.goto("/runs");
    await page.getByPlaceholder(/Search/).fill("live-06");
    const row = page.getByRole("listitem").first();
    await expect(row).toBeVisible();
    await expect(row.getByText("Approval spent", { exact: true })).toBeVisible();
  });

  test("the page never says the evidence moved while it matches", async ({ page }) => {
    await page.goto("/approvals");
    const text = await page.evaluate(() => document.body.innerText);
    expect(text).not.toMatch(/The evidence moved after approval\./);
  });
});

test("the frozen report and its corrected companion are never confused", async ({
  page,
}) => {
  // C-023 writes results/<name>-corrected.json beside each frozen report. A
  // companion is always newer than what it corrects, so a most-recently-written
  // rule would have rendered corrections under the frozen report's name.
  const payload = await page
    .request.get("/api/evaluation")
    .then((r) => r.json());

  if (!payload.chosen_file) test.skip();

  expect(payload.chosen_is_corrected).toBe(false);
  expect(payload.chosen_file).not.toContain("-corrected");
  expect(payload.chosen_because).toContain("by rule, never by date");

  await page.goto("/evaluation");
  await page.waitForLoadState("networkidle");

  if (payload.chosen_corrected_by) {
    const notice = page.getByTestId("correction-notice");
    await expect(notice).toBeVisible();
    // Wording grew a third branch when the scored reports landed: with both
    // companions present it reads "not the corrected or the scored one".
    await expect(notice).toContainText("frozen report, not the");
    await expect(notice).toContainText("corrected");
    await expect(notice).toContainText(payload.chosen_corrected_by);
  }

  // Whatever is on screen, the page must never present a corrected file as the
  // thing it is rendering.
  const body = (await page.locator("body").innerText()).toLowerCase();
  if (body.includes("-corrected.json")) {
    expect(body).toContain("corrected");
  }
});

// ---------------------------------------------------------------------------
// The report selector. Added by an independent review on 2026-12-19, which
// verified all eight combinations by hand but shipped no test for them. Eight
// reports behind one dropdown is exactly the arrangement where a silent
// mis-selection goes unnoticed, so the combinations are pinned here.
// ---------------------------------------------------------------------------

test.describe("the evaluation selector reaches every report and mislabels none", () => {
  test("the API offers every split x experiment x version, and no duplicates", async ({
    page,
  }) => {
    // Was "all eight" while only frozen and corrected existed. The scored
    // reports (C-026) make it twelve, and the count is asserted against the
    // versions actually present rather than hard-coded, so adding a fourth
    // version fails loudly here instead of silently widening the dropdown.
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    const combos = payload.reports.map(
      (r: { split: string; experiment: string; version: string }) =>
        `${r.split}/${r.experiment}/${r.version}`,
    );
    const versions: string[] = payload.versions_present;
    for (const split of ["dev", "held-out"]) {
      for (const experiment of ["A", "B"]) {
        for (const version of versions) {
          expect(combos).toContain(`${split}/${experiment}/${version}`);
        }
      }
    }
    expect(new Set(combos).size).toBe(combos.length);
    expect(payload.reports).toHaveLength(4 * versions.length);
  });

  test("a file that is not a harness report is never offered as one", async ({ page }) => {
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    const files = payload.reports.map((r: { file: string }) => r.file);
    // results/ also holds results/heldout-2-sleep-audit.json, which has no
    // harness_version, no arms and no split. A dropdown that listed it would
    // be telling a small lie.
    expect(files.some((f: string) => f.includes("sleep-audit"))).toBe(false);
    expect(payload.available.some((f: string) => f.includes("sleep-audit"))).toBe(true);
  });

  test("every row carries the aggregates the page renders", async ({ page }) => {
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    for (const row of payload.reports) {
      expect(row.summary).toBeTruthy();
      expect(row.summary.split).toBe(row.split);
      expect(row.summary.experiment).toBe(row.experiment);
      for (const arm of ["agent", "baseline"]) {
        expect(row.summary.arms[arm].diagnosis).toBeDefined();
        expect(typeof row.summary.arms[arm].runs_found).toBe("number");
      }
      expect(typeof row.summary.arms.agent.claim_support.unscored).toBe("number");
      expect(typeof row.summary.arms.agent.citation_validity.verified).toBe("number");
    }
  });

  test("switching to the corrected version says so, and switching back says so", async ({
    page,
  }) => {
    await page.goto("/evaluation");
    await page.waitForLoadState("networkidle");

    const notice = page.getByTestId("correction-notice");
    await expect(notice).toContainText("frozen report, not the");

    const version = page.locator("select").nth(2);
    await version.selectOption({ label: "Corrected · C-023" });
    await expect(notice).toContainText("C-023 correction of");
    await expect(notice).toContainText("-corrected.json");
    await expect(page.getByTestId("version-badge")).toHaveText("Corrected · C-023");

    // The third version. A scored report must announce that what changed is
    // the human judgement, not the runs -- the claim the whole project rests
    // on is that nothing re-ran.
    const options = await page.locator("select").nth(2).locator("option")
      .allTextContents();
    if (options.some((o) => o.startsWith("Scored"))) {
      const scored = options.find((o) => o.startsWith("Scored")) as string;
      await version.selectOption({ label: scored });
      await expect(notice).toContainText("Scored report derived from");
      await expect(notice).toContainText("a person judged the claims");
      await expect(notice).toContainText("frozen original is unaltered");
      await expect(notice).not.toContainText("C-023 correction of");
      await expect(page.getByTestId("version-badge")).toHaveText(scored);
    }

    await version.selectOption({ label: "Frozen original" });
    await expect(notice).toContainText("frozen report, not the");
    await expect(notice).not.toContainText("C-023 correction of");
    await expect(notice).not.toContainText("Scored report derived from");
    await expect(page.getByTestId("version-badge")).toHaveText("Frozen original");
  });

  test("the payload names a version for every row, and only the three", async ({ page }) => {
    // Three versions of the same run: the frozen original, the C-023
    // corrected companion, and - once the human passes close - the scored
    // report. A row that is none of those must not appear at all.
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    for (const row of payload.reports) {
      expect(["frozen", "corrected", "scored"]).toContain(row.version);
      // The legacy flag must keep meaning "not the frozen original".
      expect(row.corrected).toBe(row.version !== "frozen");
    }
    expect(payload.versions_present.every((v: string) =>
      ["frozen", "corrected", "scored"].includes(v))).toBe(true);
    // Whatever versions exist, the default is always a frozen original.
    expect(payload.chosen_is_corrected).toBe(false);
    expect(payload.chosen_file).not.toContain("-corrected");
    expect(payload.chosen_file).not.toContain("-scored");
  });

  test("a scored report is never shown as the frozen or the corrected one", async ({ page }) => {
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    const scored = payload.scored_reports ?? [];
    if (!scored.length) {
      // None exist yet: the human passes are open. The console must still be
      // able to say so without inventing one.
      expect(payload.versions_present).not.toContain("scored");
      test.skip();
    }
    for (const row of scored) {
      expect(row.version).toBe("scored");
      expect(row.corrects).toBeTruthy();
      const parent = payload.reports.find(
        (r: { file: string }) => r.file === row.corrects,
      );
      expect(parent?.version).toBe("frozen");
      expect(parent?.scored_by_file).toBe(row.file);
    }
  });

  test("the corrected held-out reports show the live call counts C-023 fixed", async ({
    page,
  }) => {
    // The frozen harness reported 108 and 102 live model calls for held-out A
    // and B; the manifests show 42 and 41. If the selector ever renders one
    // report's numbers under another's name, this is where it shows.
    const payload = await page.request.get("/api/evaluation").then((r) => r.json());
    const calls = (file: string) =>
      payload.reports.find((r: { file: string }) => r.file === file)?.summary?.arms?.agent
        ?.model?.live_model_calls;

    expect(calls("results/held-out-A.json")).toBe(108);
    expect(calls("results/held-out-A-corrected.json")).toBe(42);
    expect(calls("results/held-out-B.json")).toBe(102);
    expect(calls("results/held-out-B-corrected.json")).toBe(41);
  });
});

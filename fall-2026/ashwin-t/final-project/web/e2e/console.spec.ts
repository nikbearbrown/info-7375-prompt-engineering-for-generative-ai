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
 * Screenshots land in `docs/screenshots/` so they can be looked at later.
 */

import { expect, test, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SHOTS = path.resolve(HERE, "../../docs/screenshots");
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
    await expect(page.getByText(/18 runs on disk/)).toBeVisible();

    // The four preserved live failures are in the table, not filtered out.
    for (const runId of [
      "dev-stale-cache-01-live",
      "dev-stale-cache-01-live-02",
      "dev-stale-cache-01-live-03",
      "dev-stale-cache-01-live-04",
    ]) {
      await expect(page.getByRole("link", { name: runId, exact: true })).toBeVisible();
    }
    await shot(page, "investigations");
  });

  test("the three outcomes are kept apart", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    const summary = await page.getByText(/18 runs on disk/).textContent();
    expect(summary).toContain("13 concluded");
    expect(summary).toContain("10 gate-ready");
    expect(summary).toContain("3 refused by the gate");
  });

  test("filtering to gate-refused shows only the refusals", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await page.getByRole("combobox").nth(1).selectOption("gate-refused");
    const rows = page.locator("tbody tr");
    await expect(rows).toHaveCount(3);
    await expect(page.getByText("action_not_grounded").first()).toBeVisible();
  });

  test("sorting by evidence reorders without losing rows", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await page.getByRole("button", { name: /Evidence/ }).click();
    await expect(page.locator("tbody tr")).toHaveCount(18);
  });
});

test.describe("investigation detail", () => {
  test("shows the whole workflow and the invalid fingerprint", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);

    await expect(page.getByText(LIVE).first()).toBeVisible();
    await expect(page.getByText("live · qwen2.5:7b").first()).toBeVisible();
    await expect(page.getByText("synthetic fault")).toBeVisible();

    // A change is planted, so the approval no longer applies.
    await expect(page.getByText(/INVALID — approval no longer applies/)).toBeVisible();
    await expect(page.getByText(/fresh review required/i)).toBeVisible();

    // The human decision is shown as the human's, with no button to repeat it.
    await expect(page.getByText("Human decision")).toBeVisible();
    await expect(page.getByRole("button", { name: /^approve$/i })).toHaveCount(0);

    await shot(page, "investigation-detail");
  });

  test("a citation chip resolves the record against disk", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);

    await page.getByRole("button", { name: /^ev-0055/ }).click();
    await expect(page.getByText("recorded").first()).toBeVisible();
    await expect(page.getByText(/not to the bytes recorded/)).toBeVisible();

    await page.getByRole("button", { name: /^ev-0052/ }).click();
    await expect(page.getByText(/Resolved bytes/)).toBeVisible();
    await shot(page, "evidence-drawer");
  });

  test("the planted change is named from plant.json", async ({ page }) => {
    await page.setViewportSize({ width: 1600, height: 1000 });
    await page.goto(`/runs/${LIVE}`);
    await expect(page.getByText(/Controlled failure is live/)).toBeVisible();
    await expect(page.getByText(/traces\/531f17a640ff5bbe\.json/)).toBeVisible();
    await expect(page.getByText(/change-demo .* --restore/)).toBeVisible();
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
      await expect(page.getByText(/INVALID|VALID/).first()).toBeVisible();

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
    await expect(page.getByRole("navigation")).toHaveCSS("width", "56px");
  });

  test("the rail can be expanded above 1024", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/runs");
    await expect(page.getByRole("navigation")).toHaveCSS("width", "224px");
    await page.getByRole("button", { name: /Collapse navigation/ }).click();
    await expect(page.getByRole("navigation")).toHaveCSS("width", "56px");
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

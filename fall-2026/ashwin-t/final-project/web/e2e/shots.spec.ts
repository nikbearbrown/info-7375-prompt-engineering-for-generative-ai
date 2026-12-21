/**
 * Full-page screenshots of every screen, at the two widths asked for.
 *
 * Separate from console.spec.ts on purpose: these assert nothing. They are a
 * recording of what the console looked like at a moment, written to
 * docs/screenshots/ so a reader of the repository can see the product
 * without starting two servers. Run them with:
 *
 *     npx playwright test e2e/shots.spec.ts
 */

import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SHOTS = path.join(HERE, "..", "..", "docs", "screenshots");

const LIVE = "dev-stale-cache-01-live-06";

const SCREENS: { name: string; url: string; settle: RegExp | string }[] = [
  { name: "overview", url: "/", settle: "Not measured" },
  { name: "investigations", url: "/runs", settle: "runs on disk" },
  // Settles on the fingerprint strip, which renders in every gate state.
  // It used to wait for "FRESH REVIEW REQUIRED", wording that only appeared
  // while the evidence was planted; after the 2026-12-18 restore the page
  // never produced it and the capture hung instead of failing usefully.
  {
    name: "investigation-detail",
    url: `/runs/${LIVE}`,
    settle: /INVALID|VALID|INPUTS UNCHANGED/,
  },
  { name: "evidence-explorer", url: `/evidence/${LIVE}`, settle: "warning records read" },
  { name: "approvals", url: "/approvals", settle: /can never be used again/ },
  { name: "audit-history", url: "/audit", settle: "flagged, retained" },
  { name: "evaluation", url: "/evaluation", settle: "Three numbers, never merged" },
];

const WIDTHS = [
  { label: "1440", width: 1440, height: 900 },
  { label: "1024", width: 1024, height: 800 },
];

for (const size of WIDTHS) {
  test.describe(`screenshots at ${size.label}px`, () => {
    for (const screen of SCREENS) {
      test(`${screen.name}`, async ({ page }) => {
        await page.setViewportSize({ width: size.width, height: size.height });
        await page.goto(screen.url);
        await expect(page.getByText(screen.settle).first()).toBeVisible();
        // Let the rail's width transition and any skeleton settle.
        await page.waitForTimeout(400);
        await page.screenshot({
          path: path.join(SHOTS, `${size.label}-${screen.name}.png`),
          fullPage: true,
        });
        // A screenshot of a page that scrolls sideways would hide the defect
        // rather than record it, so the check rides along with the capture.
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - window.innerWidth,
        );
        expect(overflow, `${screen.name} at ${size.label}px scrolls sideways`).toBeLessThanOrEqual(1);
      });
    }
  });
}

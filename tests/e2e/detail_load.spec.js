/**
 * Opening the details of a conference on a phone: the sheet keeps its size
 * and nothing moves when the full record arrives, so the layout shift score
 * stays near 0.
 */
import { expect, test } from "@playwright/test";
import { openSite } from "./helpers.js";

/** Delay of every edition record, so the loading state shows. */
const DELAY_MS = 800;

test.describe("phone details", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      window.__shifts = [];
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) window.__shifts.push({ value: entry.value, time: entry.startTime });
      }).observe({ type: "layout-shift", buffered: true });
    });
    await page.route("**/data/editions/*.json", async (route) => {
      await new Promise((done) => setTimeout(done, DELAY_MS));
      await route.continue();
    });
  });

  test("opening a conference moves nothing when its details arrive", async ({ page }) => {
    // INFOCOM is held on March 5.
    await openSite(page, "date=2027-03-05");
    const row = page.locator("#agenda .agenda-row").first();
    await expect(row).toBeVisible();
    await page.waitForTimeout(300);
    const start = await page.evaluate(() => performance.now());
    await row.click();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(detail.locator(".detail-section h3", { hasText: "Rankings" })).toBeVisible();
    await expect(detail).not.toContainText("Loading details");
    await page.waitForTimeout(DELAY_MS + 400);
    await expect(detail.locator(".rank-tile, .note").first()).toBeVisible();
    const score = await page.evaluate((from) => window.__shifts.filter((shift) => shift.time >= from).reduce((sum, shift) => sum + shift.value, 0), start);
    console.log(`CLS while opening the details: ${score.toFixed(4)}`);
    test.info().annotations.push({ type: "cls", description: score.toFixed(4) });
    expect(score).toBeLessThan(0.01);
  });
});

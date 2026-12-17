/**
 * Opening the details of a conference on a phone: the sheet keeps its size
 * and nothing on screen moves when the full record arrives.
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

  /** Sum of the layout shifts since a time. */
  const shiftSince = (page, from) => page.evaluate((start) => window.__shifts.filter((shift) => shift.time >= start).reduce((sum, shift) => sum + shift.value, 0), from);

  /** Where the sheet, the facts and the Deadlines heading are on screen. */
  const anchors = (page) => page.evaluate(() => {
    const panel = document.getElementById("detail");
    const top = (element) => (element ? Math.round(element.getBoundingClientRect().top) : null);
    const heading = [...panel.querySelectorAll(".detail-section h3")].find((element) => element.textContent.trim() === "Deadlines");
    return { sheet: top(panel), facts: top(panel.querySelector(".facts")), deadlines: top(heading) };
  });

  test("opening a conference moves nothing when its details arrive", async ({ page }) => {
    // INFOCOM is held on March 5, and more conferences run on March 9.
    await openSite(page, "date=2027-03-05");
    const shownFirst = await page.locator("#agenda [data-edition]").evaluateAll((rows) => rows.map((row) => row.dataset.edition));
    await page.locator('#phone-grid [data-day="2027-03-09"]').tap();
    await expect(page.locator("#agenda-title")).toHaveText("Tuesday, March 9");
    // A conference that was not on screen before, so it was not loaded ahead.
    const ids = await page.locator("#agenda [data-edition]").evaluateAll((rows) => rows.map((row) => row.dataset.edition));
    const id = ids.find((one) => !shownFirst.includes(one));
    expect(id).toBeTruthy();
    await page.waitForTimeout(300);
    const start = await page.evaluate(() => performance.now());
    await page.locator(`#agenda [data-edition="${id}"]`).click();
    const detail = page.locator("#detail");
    await expect(detail.getByText("Loading details")).toBeAttached();
    // The title, facts and placeholders show at once.
    await expect(detail.locator(".detail-skeleton")).toBeVisible();
    // Let the sheet finish sliding up before measuring.
    await page.waitForTimeout(450);
    const before = await anchors(page);
    await expect(detail.getByText("Loading details")).toHaveCount(0, { timeout: DELAY_MS + 3000 });
    await expect(detail.locator(".detail-section h3", { hasText: "Rankings" })).toBeVisible();
    await page.waitForTimeout(400);
    const after = await anchors(page);
    const score = await shiftSince(page, start);
    const moved = { sheet: after.sheet - before.sheet, facts: after.facts - before.facts, deadlines: after.deadlines - before.deadlines };
    console.log(`CLS while opening the details: ${score.toFixed(4)}, moved px: ${JSON.stringify(moved)}`);
    test.info().annotations.push({ type: "cls", description: `${score.toFixed(4)} ${JSON.stringify(moved)}` });
    expect(score).toBeLessThan(0.01);
    expect(moved).toEqual({ sheet: 0, facts: 0, deadlines: 0 });
  });
  test("a conference on screen is loaded ahead and opens in full at once", async ({ page }) => {
    const asked = page.waitForRequest(/\/data\/editions\/.+\.json/);
    await openSite(page, "date=2027-03-05");
    const row = page.locator("#agenda .agenda-row").first();
    const id = await row.getAttribute("data-edition");
    await asked;
    await page.waitForTimeout(DELAY_MS + 300);
    const start = await page.evaluate(() => performance.now());
    await row.click();
    const detail = page.locator("#detail");
    await expect(detail.locator(".detail-section h3", { hasText: "Rankings" })).toBeVisible();
    await expect(detail.locator(".detail-skeleton")).toHaveCount(0);
    await page.waitForTimeout(400);
    const score = await shiftSince(page, start);
    console.log(`CLS opening a conference loaded ahead: ${score.toFixed(4)}`);
    expect(score).toBeLessThan(0.01);
  });

  test("hovering an event asks for its record", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    const asked = new Set();
    page.on("request", (request) => {
      const found = /\/data\/editions\/(.+)\.json/.exec(request.url());
      if (found) asked.add(decodeURIComponent(found[1]));
    });
    await openSite(page, "date=2027-03-01");
    const event = page.locator("#calendar [data-edition]").last();
    const id = await event.getAttribute("data-edition");
    await event.hover();
    await expect.poll(() => asked.has(id), { timeout: 2000 }).toBe(true);
  });
});


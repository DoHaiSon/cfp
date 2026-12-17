/**
 * The search on a desktop and on a phone, in light and dark: the results
 * sit under the field, stay on screen and scroll inside, and a picked
 * conference moves the calendar to its first day. Screenshots of each case
 * are attached to the report.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, fakeViewport, moveViewport, openSite } from "./helpers.js";

const PHONE = { width: 390, height: 844 };
const field = (page) => page.getByRole("combobox", { name: "Search conferences" });

/**
 * Wait until the motions of the page end. The results panel pops in with a
 * small scale, and boxes read in the middle of it are each read at another
 * scale, so a row can look wider than its panel.
 */
async function settled(page) {
  await page.evaluate(() => Promise.all(document.getAnimations().map((motion) => motion.finished.catch(() => null))));
}

/** Box of an element, or fail. */
async function boxOf(locator) {
  const box = await locator.boundingBox();
  expect(box).not.toBeNull();
  return box;
}

for (const theme of ["light", "dark"]) {
  test.describe(`${theme} theme`, () => {
    test.use({ colorScheme: theme });

    test("desktop results sit under the field and stay on screen", async ({ page }, testInfo) => {
      await openSite(page, `date=${SAMPLE_MONTH}`);
      await field(page).fill("ic");
      const panel = page.locator("#search-panel");
      await expect(panel.getByRole("option").first()).toBeVisible();
      await settled(page);
      const input = await boxOf(field(page));
      const list = await boxOf(panel);
      const viewport = page.viewportSize();
      expect(list.y).toBeGreaterThanOrEqual(input.y + input.height);
      expect(list.y - (input.y + input.height)).toBeLessThan(24);
      expect(list.y + list.height).toBeLessThanOrEqual(viewport.height);
      expect(list.x).toBeGreaterThanOrEqual(0);
      expect(list.x + list.width).toBeLessThanOrEqual(viewport.width);
      // Long names are cut on their line, not wrapped out of the row.
      const row = await boxOf(panel.getByRole("option").first());
      expect(row.x + row.width).toBeLessThanOrEqual(list.x + list.width);
      await testInfo.attach(`search-desktop-${theme}`, { body: await page.screenshot(), contentType: "image/png" });
    });

    test("phone results start under the field and scroll in the sheet", async ({ page }, testInfo) => {
      await page.setViewportSize(PHONE);
      await openSite(page, `date=${SAMPLE_MONTH}`);
      await page.locator("#search-toggle").click();
      await field(page).fill("i");
      const panel = page.locator("#search-panel");
      await expect(panel.getByRole("option").first()).toBeVisible();
      await settled(page);
      const input = await boxOf(field(page));
      const list = await boxOf(panel);
      const first = await boxOf(panel.locator(".sr-group-title, .sr-row").first());
      // The first row comes right under the field, with no gap above it.
      expect(first.y - (input.y + input.height)).toBeLessThan(40);
      expect(list.y + list.height).toBeLessThanOrEqual(PHONE.height + 1);
      // The bottom bar and the header stay under the sheet.
      const hit = await page.evaluate(({ x, y }) => document.elementFromPoint(x, y)?.closest("#search-box") !== null, { x: PHONE.width / 2, y: PHONE.height - 20 });
      expect(hit).toBe(true);
      await testInfo.attach(`search-phone-${theme}`, { body: await page.screenshot(), contentType: "image/png" });
    });

    test("phone with no match shows the note near the top", async ({ page }) => {
      await page.setViewportSize(PHONE);
      await openSite(page, `date=${SAMPLE_MONTH}`);
      await page.locator("#search-toggle").click();
      await field(page).fill("zzqxv");
      const note = page.locator("#search-panel .sr-empty");
      await expect(note).toBeVisible();
      const input = await boxOf(field(page));
      const box = await boxOf(note);
      expect(box.y - (input.y + input.height)).toBeLessThan(60);
    });
  });
}

test("phone sheet keeps above the keyboard", async ({ page }) => {
  await page.setViewportSize(PHONE);
  // The sheet takes its height from the visual viewport each time it draws
  // results, so the keyboard is played there, not on the sheet's style.
  await fakeViewport(page);
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await page.locator("#search-toggle").click();
  // A keyboard takes the lower part of the visual viewport.
  await moveViewport(page, { height: 500 });
  await field(page).fill("i");
  await page.waitForFunction(() => document.getElementById("search-panel").dataset.query === "i");
  const list = await boxOf(page.locator("#search-panel"));
  expect(list.y + list.height).toBeLessThanOrEqual(501);
});

test("picking a conference jumps to its first day in the month view", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
  await field(page).fill("ICASSP");
  const row = page.locator("#search-panel").getByRole("group", { name: "Conferences" }).getByRole("option").first();
  await row.click();
  // ICASSP 2027 of the sample data starts on January 10.
  await expect(page.locator("#range-title")).toHaveText("January 2027");
  await expect(page.locator("#view-switch [data-view=month]")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-date="2027-01-10"].day-flash').first()).toBeAttached();
  await expect(page.locator("#detail #detail-title")).toContainText("ICASSP");
});

test("on a phone the pick marks the day in the grid", async ({ page }) => {
  await page.setViewportSize(PHONE);
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await page.locator("#search-toggle").click();
  await field(page).fill("ICASSP");
  await page.locator("#search-panel").getByRole("group", { name: "Conferences" }).getByRole("option").first().click();
  await expect(page.locator("#range-title")).toHaveText("January 2027");
  await expect(page.locator('[data-day="2027-01-10"]').first()).toHaveAttribute("aria-selected", "true");
});

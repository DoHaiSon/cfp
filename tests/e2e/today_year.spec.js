/**
 * Today in the year view on a wide screen: it goes to the year of today,
 * as the arrows go to another year, and scrolls only as far as shows the
 * month of today.
 */
import { expect, test } from "@playwright/test";
import { monthInSight, openYearAt, pressTodayInYear } from "./today_year.js";

test("Today in another year goes to this year and shows this month", async ({ page }) => {
  await openYearAt(page, "2027-03-15", "2025-06-01");
  await pressTodayInYear(page, "2027-03-15");
  await expect(page).not.toHaveURL(/date=/);
});

test("Today in December scrolls to the end of the year", async ({ page }) => {
  await openYearAt(page, "2026-12-17", "2027-03-01");
  // The year is taller than this window, so December starts out of sight.
  expect((await monthInSight(page, "2027-12-17")).left).toBeGreaterThan(0);
  const shown = await pressTodayInYear(page, "2026-12-17");
  expect(shown.scrolled).toBeGreaterThan(0);
  // Only the padding under the last row is left below.
  expect(shown.left).toBeLessThanOrEqual(24);
});

test("Today leaves the year where it is when this month is in sight", async ({ page }) => {
  await openYearAt(page, "2027-02-10", "2027-02-10");
  expect((await monthInSight(page, "2027-02-10")).scrolled).toBe(0);
  const shown = await pressTodayInYear(page, "2027-02-10");
  expect(shown.scrolled).toBe(0);
});

test("Today in the month view still shows the month of today", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-03-15T12:00:00Z"));
  await page.goto("./#date=2025-06-01");
  await expect(page.locator("#range-title")).toHaveText("June 2025");
  await page.locator("#nav-today").click();
  await expect(page.locator("#range-title")).toHaveText("March 2027");
});

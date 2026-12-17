/**
 * Today in the year view on an iPhone, in WebKit: it goes to the year of
 * today and scrolls the page until the month of today is above the bottom
 * bar.
 */
import { expect, test } from "@playwright/test";
import { monthInSight, openYearAt, pressTodayInYear } from "./today_year.js";

test("Today in another year goes to this year and shows this month", async ({ page }) => {
  await openYearAt(page, "2027-03-15", "2025-06-01");
  await pressTodayInYear(page, "2027-03-15");
});

test("Today in December scrolls down to December, above the bottom bar", async ({ page }) => {
  await openYearAt(page, "2026-12-17", "2027-03-01");
  expect((await monthInSight(page, "2027-12-17")).whole).toBe(false);
  const shown = await pressTodayInYear(page, "2026-12-17");
  expect(shown.scrolled).toBeGreaterThan(0);
});

test("Today scrolls back up to this month from the end of the year", async ({ page }) => {
  await openYearAt(page, "2027-02-10", "2027-02-10");
  await page.locator("#main").evaluate((main) => { main.scrollTop = main.scrollHeight; });
  expect((await monthInSight(page, "2027-02-10")).whole).toBe(false);
  await pressTodayInYear(page, "2027-02-10");
});
